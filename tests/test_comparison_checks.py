"""Independent arithmetic and reference custody checks on the two public rehearsals."""

import hashlib
import json
import shutil
import sys
from fractions import Fraction

import pytest
import yaml

from experiments.first_comparison import report, reproduce, run

CASES = {
    "synthetic": run.HERE / "cases.yaml",
    "adversarial": run.HERE / "adversarial" / "cases.yaml",
}
KEYS = run.HERE / "evaluation"


@pytest.fixture(scope="module", params=CASES)
def sealed(request, tmp_path_factory):
    root = tmp_path_factory.mktemp(request.param)
    bundle = root / "bundle"
    seal = run.build(CASES[request.param], run.HERE / "charter.yaml", root / "store", bundle)
    return request.param, bundle, seal


def raw_moments(row):
    """Use native decimal inputs and E[t²] - E[t]², independently of the pack."""
    scale = {"ms": 1, "s": 1000}[row["time_unit"]]
    times = [scale * Fraction(t) for t in row["delay"]]
    mass = [Fraction(w) for w in row["weight"]]
    if row["convention"] == "density_per_time":
        mass = [w * Fraction(dt) for w, dt in zip(mass, row["bin_widths"], strict=True)]
    total = sum(mass)
    mean = sum(w * t for w, t in zip(mass, times, strict=True)) / total
    second = sum(w * t**2 for w, t in zip(mass, times, strict=True)) / total
    return mean, second - mean**2


def test_sealed_moments_match_native_profiles(sealed):
    name, directory, seal = sealed
    bundle, actual = run.open_bundle(directory)
    assert actual == seal
    # BaseLoader keeps the YAML number spellings for exact rational conversion.
    native = yaml.load(CASES[name].read_text(), Loader=yaml.BaseLoader)
    rows = {row["role"]: row for row in native["cases"]}
    assert rows["counterexample"]["parent"] == "A"
    for role in ("A", "B", "counterexample"):
        mean, variance = raw_moments(rows["A" if role == "counterexample" else role])
        q = bundle.predictions[role].run.result.quantities
        assert q["mean_delay"].units == q["rms_width"].units == "ms"
        assert Fraction(q["mean_delay"].value) == mean
        width = Fraction(q["rms_width"].value)
        assert width >= 0 and width**2 == variance


@pytest.mark.parametrize("change", ["shift", "scale"])
def test_shift_origin_or_rescale_weights(sealed, change, tmp_path):
    name, directory, _ = sealed
    original, _ = run.open_bundle(directory)
    native = yaml.safe_load(CASES[name].read_text())
    # These are changes of coordinates or normalization, never instrument bounds.
    for row in native["cases"]:
        if row["role"] == "counterexample":
            continue
        if change == "shift":
            delta = {"ms": 2, "s": 0.002}[row["time_unit"]]
            row["delay"] = [t + delta for t in row["delay"]]
        else:
            row["weight"] = [w * 2 for w in row["weight"]]
    cases = tmp_path / "cases.yaml"
    cases.write_text(yaml.safe_dump(native))
    out = tmp_path / "bundle"
    run.build(cases, run.HERE / "charter.yaml", tmp_path / "store", out)
    changed, _ = run.open_bundle(out)
    for role, before in original.predictions.items():
        after = changed.predictions[role]
        assert before.binding.source != after.binding.source
        old = before.run.result.quantities
        new = after.run.result.quantities
        assert old["mean_delay"].units == new["mean_delay"].units == "ms"
        assert new["mean_delay"].value == old["mean_delay"].value + (2 if change == "shift" else 0)
        assert new["rms_width"] == old["rms_width"]
        assert after.reading == before.reading


def test_reference_custody(sealed, tmp_path, monkeypatch):
    name, directory, seal = sealed
    bundle = shutil.copytree(directory, tmp_path / "bundle")
    assert {p.name for p in bundle.iterdir()} == {"predictions.json", "predictions.sha256"}
    payload = (bundle / "predictions.json").read_text()
    for key in KEYS.glob("*.yaml"):
        assert yaml.safe_load(key.read_text())["custodian"] not in payload

    # The reviewer can verify and write a blind report without a reference.
    replay = tmp_path / "replay"
    assert reproduce.reproduce(bundle, replay, seal)["verified"]
    blind = report.render(bundle, replay, None)
    assert "No evaluation file supplied." in blind
    assert "Fixture outcome — inconclusive." in blind

    # Exercise the actual report command with one release fault at a time.
    key = KEYS / f"{name}.yaml"
    other = "synthetic" if name == "adversarial" else "adversarial"
    reference = tmp_path / "released.yaml"
    output = tmp_path / "comparison.md"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "report",
            "--bundle",
            "bundle",
            "--repro",
            "replay",
            "--reference",
            reference.name,
            "--out",
            output.name,
        ],
    )
    wrong = yaml.safe_load(key.read_text())
    wrong["readings"]["B"] = yaml.safe_load((KEYS / f"{other}.yaml").read_text())["readings"]["B"]
    reference.write_text(yaml.safe_dump(wrong))
    with pytest.raises(ValueError, match="reference for B belongs to different input"):
        report.main()
    assert not output.exists()

    exposed = yaml.safe_load(key.read_text())
    exposed["reference_exposed_during_execution"] = True
    reference.write_text(yaml.safe_dump(exposed))
    with pytest.raises(ValueError, match="reference exposure reported"):
        report.main()
    assert not output.exists()


@pytest.mark.parametrize("replace_checksum", [False, True])
def test_broken_seal_records_failure_before_execution(sealed, tmp_path, replace_checksum):
    _, directory, seal = sealed
    copy = shutil.copytree(directory, tmp_path / "bundle")
    payload = copy / "predictions.json"
    payload.write_bytes(payload.read_bytes() + b"\n")
    message = "prediction digest mismatch"
    if replace_checksum:
        (copy / "predictions.sha256").write_text(hashlib.sha256(payload.read_bytes()).hexdigest())
        message = "bundle differs from the independently retained prediction digest"

    replay = tmp_path / "failed"
    with pytest.raises(ValueError, match=message):
        reproduce.reproduce(copy, replay, seal)
    failure = json.loads((replay / "verification.json").read_text())
    assert failure["verified"] is False and failure["attempts"] == {}
    assert failure["error"] == message
    assert not (replay / "store").exists()
    with pytest.raises(ValueError, match="successful reproduction"):
        report.render(directory, replay, None)
