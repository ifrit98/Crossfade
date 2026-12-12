"""Acceptance checks for the pre-meeting engineering fixture."""

import hashlib
import json
import re
import shutil
import sys
from urllib.parse import unquote

import pytest
import yaml
from pydantic import ValidationError

import packs
from crossfade import runs
from crossfade.packs import RegistryError
from crossfade.runs import ReplayMismatch
from experiments.first_comparison import ingest, report, reproduce, run

HERE = run.HERE


def cases_data():
    return yaml.safe_load((HERE / "cases.yaml").read_text())


@pytest.fixture
def fixture_charter():
    return run.Charter.model_validate(yaml.safe_load((HERE / "charter.yaml").read_text()))


def test_fixture_obeys_pack_registry(tmp_path, monkeypatch):
    monkeypatch.setattr(packs.profile_fixture, "CORE_API_VERSION", -1)
    with pytest.raises(RegistryError, match="CORE_API_VERSION"):
        run.build(HERE / "cases.yaml", HERE / "charter.yaml", tmp_path / "store", tmp_path / "out")
    assert not (tmp_path / "store").exists()


@pytest.mark.parametrize(("field", "value"), [("version", "other"), ("determinism", "tolerance")])
def test_fixture_requires_frozen_exact_operation(fixture_charter, monkeypatch, field, value):
    monkeypatch.setattr(run.operation_for(fixture_charter), field, value)
    with pytest.raises(ValueError, match="chartered operation version and exact determinism"):
        run.operation_for(fixture_charter)


def test_fixture_ingest_units_convention_and_lineage(store):
    data = cases_data()
    profiles = ingest.ingest(store, ingest.Cases.model_validate(data))
    a, b, control = (profiles[role] for role in ingest.ROLES)
    assert a.source != b.source and control.source == a.source
    assert a.profile in store.get(control.profile).parents
    ds = store.load_payload(store.get(b.profile))
    assert ds.delay.attrs["units"] == "ms"
    assert list(ds.delay.values) == [0, 6]
    assert list(ds.weight.values) == [1, 1]
    for key, value in [("convention", "log"), ("time_unit", ""), ("bin_widths", None)]:
        bad = cases_data()
        bad["cases"][1][key] = value
        with pytest.raises(ValidationError):
            ingest.Cases.model_validate(bad)
    data["cases"][1] = data["cases"][0]
    with pytest.raises(ValidationError, match="roles"):
        ingest.Cases.model_validate(data)


def test_control_with_unknown_resolution_preserves_the_source(store):
    data = cases_data()
    del data["cases"][2]["resolution"]
    bindings = ingest.ingest(store, ingest.Cases.model_validate(data))
    control = bindings["counterexample"]
    assert control.source == bindings["A"].source
    assert control.resolution_ms is None


def test_density_profiles_in_seconds_and_milliseconds_give_same_width(store, fixture_charter):
    data = cases_data()
    b = data["cases"][1]
    b["width_uncertainty"] = 0.0001
    seconds = ingest.ingest(store, ingest.Cases.model_validate(data))["B"]
    b.update(
        time_unit="ms",
        delay=[0, 6],
        bin_widths=[2, 4],
        weight=[0.5, 0.25],
        weight_unit="1/ms",
        resolution=1,
        width_uncertainty=0.1,
    )
    millis = ingest.ingest(store, ingest.Cases.model_validate(data))["B"]
    assert seconds.source != millis.source
    assert seconds.resolution_ms == millis.resolution_ms == 1
    assert seconds.width_uncertainty_ms == millis.width_uncertainty_ms == 0.1
    task = run.load_task(run.TASK_PATH)
    for binding in (seconds, millis):
        attempt = runs.execute(
            store, task, run.operation_for(fixture_charter), store.get(binding.profile), {}
        )
        width = attempt.result.quantities["rms_width"]
        assert width.value == 3 and width.units == "ms"


@pytest.mark.parametrize("field", ["resolution", "width_uncertainty"])
def test_absent_measurement_metadata_leaves_reading_indeterminate(store, field, fixture_charter):
    data = cases_data()
    del data["cases"][1][field]
    binding = ingest.ingest(store, ingest.Cases.model_validate(data))["B"]
    task = run.load_task(run.TASK_PATH)
    attempt = runs.execute(
        store, task, run.operation_for(fixture_charter), store.get(binding.profile), {}
    )
    assert "rms_width" in attempt.result.quantities
    assert run.predict(attempt, binding, fixture_charter).reading == "indeterminate"


@pytest.fixture(scope="module")
def handoff(tmp_path_factory):
    root = tmp_path_factory.mktemp("comparison")
    bundle = root / "bundle"
    work = runs._work
    observed = []

    def inspect_worker_input(job, wall_seconds):
        assert "CUSTODIAN_FIXTURE_ONLY" not in json.dumps(job)
        assert job["store"] == str(root / "execution")
        observed.append(job["record"]["id"])
        return work(job, wall_seconds)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(runs, "_work", inspect_worker_input)
        mp.setattr(sys, "argv", ["run", "--store", str(root / "execution"), "--out", str(bundle)])
        run.main()
    sealed, _ = run.open_bundle(bundle)
    assert observed == [sealed.predictions[r].binding.profile for r in ingest.ROLES]
    moved = root / "handoff" / "bundle"
    moved.parent.mkdir()
    shutil.copytree(bundle, moved)
    return root, moved


def test_fixture_clean_replay_and_unblinding(handoff, tmp_path, monkeypatch):
    root, moved = handoff
    monkeypatch.chdir(tmp_path)
    marker = "CUSTODIAN_FIXTURE_ONLY"
    for folder in [root / "execution", moved]:
        assert all(marker.encode() not in p.read_bytes() for p in folder.rglob("*") if p.is_file())
    monkeypatch.setattr(run, "TASK_PATH", tmp_path / "missing.yaml")
    seal = (root / "bundle" / "predictions.sha256").read_text().strip()
    monkeypatch.setattr(
        sys,
        "argv",
        ["reproduce", "--bundle", str(moved), "--out", "repro", "--expected-sha256", seal],
    )
    reproduce.main()
    check = json.loads((tmp_path / "repro" / "verification.json").read_text())
    assert check["verified"] and len(check["attempts"]) == 3
    for attempt in check["attempts"].values():
        assert attempt["original"] != attempt["replayed"]
    ref = HERE / "evaluation" / "synthetic.yaml"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "report",
            "--bundle",
            str(moved),
            "--repro",
            "repro",
            "--reference",
            str(ref),
            "--out",
            "report.md",
        ],
    )
    report.main()
    text = (tmp_path / "report.md").read_text()
    links = re.findall(r"\]\(([^)]+)\)", text)
    assert links and all((tmp_path / unquote(link)).is_file() for link in links)
    samples = [tmp_path / unquote(link) for link in links if "/blobs/" in link]
    assert [json.loads(p.read_text())["role"] for p in samples] == ["A", "B", "A"]
    assert "supported for these cases" in text and marker in text
    assert "profile shape" in text and "independent observation" in text
    assert "Reference uncertainty" in text
    assert "inconclusive" in report.render(moved, tmp_path / "repro", None)
    data = yaml.safe_load(ref.read_text())
    changed = tmp_path / "changed.yaml"
    data["readings"]["B"]["uncertainty_ms"] = 0
    changed.write_text(yaml.safe_dump(data))
    assert "Reference uncertainty ±0 ms" in report.render(moved, tmp_path / "repro", changed)
    data["readings"]["B"].pop("uncertainty_ms")
    data["readings"]["B"]["reading"] = "below_resolution"
    changed.write_text(yaml.safe_dump(data))
    assert "contradicted for these cases" in report.render(moved, tmp_path / "repro", changed)
    for basis in (None, "  "):
        data["readings"]["B"]["basis"] = basis
        changed.write_text(yaml.safe_dump(data))
        unsubstantiated = report.render(moved, tmp_path / "repro", changed)
        assert "Fixture outcome — inconclusive" in unsubstantiated
        assert "basis unavailable" in unsubstantiated
    data["readings"]["B"]["case_sha256"] = "0" * 64
    changed.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError, match="different input"):
        report.render(moved, tmp_path / "repro", changed)
    data["reference_exposed_during_execution"] = True
    changed.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError, match="exposure"):
        report.render(moved, tmp_path / "repro", changed)


def test_report_retains_precision_at_the_resolution_boundary(tmp_path):
    data = cases_data()
    data["cases"][0]["resolution"] = 0.9999999
    cases = tmp_path / "cases.yaml"
    cases.write_text(yaml.safe_dump(data))
    bundle = tmp_path / "bundle"
    run.build(cases, HERE / "charter.yaml", tmp_path / "store", bundle)
    repro = tmp_path / "replay"
    reproduce.reproduce(bundle, repro)
    text = report.render(bundle, repro, None)
    a = next(line for line in text.splitlines() if line.startswith("| A |"))
    assert "0.9999999 ms" in a and "resolved" in a


def test_fixture_failure_persists_attempt_without_seal(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "_work", lambda *args: (None, "fixture worker failed"))
    directory = tmp_path / "execution"
    with pytest.raises(ValueError, match="fixture worker failed"):
        run.build(HERE / "cases.yaml", HERE / "charter.yaml", directory, tmp_path / "bundle")
    assert not (tmp_path / "bundle").exists()
    (failed,) = (directory / "runs").glob("*.json")
    assert json.loads(failed.read_text())["status"] == "failed"


@pytest.mark.parametrize("custodian", ["", "   "])
def test_reference_requires_a_named_custodian(custodian):
    data = yaml.safe_load((HERE / "evaluation" / "synthetic.yaml").read_text())
    data["custodian"] = custodian
    with pytest.raises(ValidationError, match="custodian"):
        report.Evaluation.model_validate(data)


@pytest.mark.parametrize(
    ("width", "uncertainty", "resolution", "reading"),
    [
        (0.4, 0.3, 0.1, "indeterminate"),
        (0.1, 0.2, 0.3, "below_resolution"),
    ],
)
def test_fixture_interval_touching_resolution(handoff, width, uncertainty, resolution, reading):
    bundle, _ = run.open_bundle(handoff[1])
    p = bundle.predictions["A"]
    p.run.result.quantities["rms_width"].value = width
    p.binding.resolution_ms = resolution
    p.binding.width_uncertainty_ms = uncertainty
    assert run.predict(p.run, p.binding, bundle.charter).reading == reading


def test_fixture_indeterminate_preserves_reason(handoff):
    bundle, _ = run.open_bundle(handoff[1])
    p = bundle.predictions["A"]
    assert (
        run.predict(
            p.run, p.binding.model_copy(update={"resolution_ms": None}), bundle.charter
        ).reading
        == "indeterminate"
    )
    assert (
        "overlaps"
        in run.predict(
            p.run, p.binding.model_copy(update={"width_uncertainty_ms": 1}), bundle.charter
        ).reason
    )
    p.run.result.quantities.clear()
    assert "unavailable" in run.predict(p.run, p.binding, bundle.charter).reason


def test_fixture_semantic_replay_differences_block_report(handoff, tmp_path):
    bundle = tmp_path / "bundle"
    shutil.copytree(handoff[1], bundle)
    path = bundle / "predictions.json"
    data = json.loads(path.read_text())
    data["predictions"]["A"]["run"]["result"]["quantities"]["rms_width"]["units"] = "s"
    path.write_text(json.dumps(data))
    (bundle / "predictions.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="independently retained"):
        reproduce.reproduce(bundle, tmp_path / "wrong-seal", "0" * 64)
    repro = tmp_path / "repro"
    with pytest.raises(ReplayMismatch, match="quantities"):
        reproduce.reproduce(bundle, repro)
    failure = json.loads((repro / "verification.json").read_text())
    assert not failure["verified"] and failure["attempts"]["A"]["replayed"] in failure["error"]
    with pytest.raises(ValueError, match="successful reproduction"):
        report.render(bundle, repro, None)


def test_fixture_requires_matching_software(handoff, tmp_path, monkeypatch):
    installed = run.software()
    expected_python = installed["python"]
    installed["python"] = "other"
    packages = installed["distributions"]
    expected_numpy = packages["numpy"]
    packages["numpy"] = "changed"
    missing = packages.pop("xarray")
    sources = installed["source_sha256"]
    original = sources["crossfade/runs.py"]
    modified = "0" * 64
    sources["crossfade/runs.py"] = modified
    sources["crossfade/added.py"] = "1" * 64
    monkeypatch.setattr(reproduce, "software", lambda: installed)

    out = tmp_path / "repro"
    with pytest.raises(ValueError, match="software differs") as error:
        reproduce.reproduce(handoff[1], out)
    check = json.loads((out / "verification.json").read_text())
    assert not check["verified"] and check["attempts"] == {}
    assert not (out / "store").exists()
    message = check["error"]
    assert message == str(error.value)
    assert f"python: expected {expected_python!r}, installed 'other'" in message
    assert f"distributions.numpy: expected {expected_numpy!r}, installed 'changed'" in message
    assert f"distributions.xarray: expected {missing!r}, installed <absent>" in message
    assert (
        f"source_sha256.crossfade/runs.py: expected {original!r}, installed {modified!r}" in message
    )
    assert "source_sha256.crossfade/added.py: expected <absent>, installed" in message
    assert "crossfade/records.py" not in message
    with pytest.raises(ValueError, match="software differs") as report_error:
        report.render(handoff[1], out, None)
    assert str(report_error.value) == message


def test_missing_distribution_metadata_stops_replay_before_execution(
    handoff, tmp_path, monkeypatch
):
    bundle, _ = run.open_bundle(handoff[1])
    expected = bundle.software["distributions"]["packaging"]
    distribution = run.metadata.distribution

    def missing_metadata(name):
        if name == "packaging":
            raise run.metadata.PackageNotFoundError(name)
        return distribution(name)

    monkeypatch.setattr(run.metadata, "distribution", missing_metadata)
    out = tmp_path / "repro"
    with pytest.raises(ValueError, match="software differs") as error:
        reproduce.reproduce(handoff[1], out)
    assert (
        f"distributions.packaging: expected {expected!r}, installed <metadata unavailable>"
        in str(error.value)
    )
    check = json.loads((out / "verification.json").read_text())
    assert not check["verified"] and check["attempts"] == {} and not (out / "store").exists()
    assert check["error"] == str(error.value)


def test_software_identifies_pack_initializer(tmp_path, monkeypatch):
    before = run.software()
    changed = tmp_path / "__init__.py"
    changed.write_text("# changed parent package")
    monkeypatch.setattr(packs, "__file__", str(changed))
    assert run.software()["source_sha256"] != before["source_sha256"]


def test_fixture_rejects_shared_original_run_id(handoff, tmp_path):
    bundle = tmp_path / "bundle"
    shutil.copytree(handoff[1], bundle)
    path = bundle / "predictions.json"
    data = json.loads(path.read_text())
    original = data["predictions"]["A"]["run"]["run_id"]
    data["predictions"]["B"]["run"]["run_id"] = original
    path.write_text(json.dumps(data))
    (bundle / "predictions.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="B:.*original run"):
        reproduce.reproduce(bundle, tmp_path / "repro")


def test_report_requires_intact_replay_task(handoff, tmp_path):
    bundle = handoff[1]
    replay_dir = tmp_path / "repro"
    reproduce.reproduce(bundle, replay_dir)
    (task,) = (replay_dir / "store" / "tasks").glob("*.json")
    task.write_text("{}")
    with pytest.raises(ReplayMismatch, match="task digest"):
        report.render(bundle, replay_dir, HERE / "evaluation" / "synthetic.yaml")


def test_fixture_tampered_seal_and_role(handoff, tmp_path):
    _, moved = handoff
    bundle = tmp_path / "bundle"
    shutil.copytree(moved, bundle)
    path = bundle / "predictions.json"
    data = json.loads(path.read_text())
    predictions = data["predictions"]
    predictions["A"], predictions["B"] = predictions["B"], predictions["A"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="digest"):
        reproduce.reproduce(bundle, tmp_path / "bad")
    (bundle / "predictions.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="A: source, input or role differs"):
        reproduce.reproduce(bundle, tmp_path / "swapped")
