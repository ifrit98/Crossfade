"""The operator transfers exactly one release without producer or reviewer workspaces."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from experiments.first_comparison.container import cross_host, qualify


@pytest.fixture
def release(tmp_path):
    # These bytes test transport only. Linux CI supplies the real image and bundles.
    source = tmp_path / "producer"
    for name in (*qualify.PACKET, *qualify.CONTROL, "producer/run", "review/reply/notes"):
        path = source / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(name.encode() + b"\n")
    (source / "retained/runtime.json").write_bytes(b"{}\n")
    return source


def test_prepare_is_allowlisted_and_platform_independent(release, tmp_path):
    transfer = tmp_path / "transfer"
    expected = qualify.prepare(release, transfer)
    assert {p.relative_to(transfer).as_posix() for p in transfer.rglob("*") if p.is_file()} == {
        *(f"packet/{p}" for p in qualify.PACKET),
        *(f"control/{p}" for p in qualify.CONTROL),
        "control/qualify.py",
    }
    assert not any("evaluation" in p.parts for p in (transfer / "packet").rglob("*"))
    moved = tmp_path / "independent consumer é"
    shutil.copytree(transfer, moved)
    assert qualify.identity(moved) == expected
    with pytest.raises(FileExistsError):
        qualify.prepare(release, transfer)
    with pytest.raises(FileExistsError):
        qualify.qualify(moved, transfer, expected, "sh")


@pytest.fixture
def split_transfer(release, tmp_path):
    # Use the actual committed-file layout. Only the image and predictions are stand-ins.
    source = Path(qualify.__file__).parent
    for name in qualify.CONTROL:
        if name.startswith("launchers/"):
            shutil.copyfile(source / Path(name).name, release / name)
        if name.startswith("evaluation/"):
            shutil.copyfile(source.parent / name, release / name)
    manifest = {
        "schema_version": 1,
        "platform": "linux/amd64",
        "revision": "1" * 40,
        "uv_lock_sha256": "2" * 64,
        "image_id": "sha256:" + "3" * 64,
        "image_digest": "sha256:" + "4" * 64,
        "image_archive_sha256": qualify.digest(release / "image.tar"),
        "software": {},
        "predictions_sha256": {
            name: qualify.digest(release / "bundles" / name / "predictions.json")
            for name in qualify.EXAMPLES
        },
    }
    retained = release / "retained"
    (retained / "runtime.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (retained / "retained-sha256.txt").write_text(
        "".join(
            f"{digest}  {name}/predictions.json\n"
            for name, digest in manifest["predictions_sha256"].items()
        )
    )
    transfer = tmp_path / "source"
    expected = qualify.prepare(release, transfer)
    return transfer, expected, manifest


def test_reassemble_exact_transfer_from_packet_and_trusted_checkout(split_transfer, tmp_path):
    transfer, expected, _ = split_transfer
    command = [sys.executable, "-m", "experiments.first_comparison.container.cross_host"]
    record = subprocess.check_output([*command, "record", transfer])
    assert len(record.splitlines()) == 1
    data = json.loads(record)
    assert set(data) == {"transfer_sha256", "runtime", "checksums"}
    assert data["transfer_sha256"] == expected
    trusted = tmp_path / "control.json"
    trusted.write_bytes(record)
    packet = transfer / "packet"
    shutil.rmtree(transfer / "control")
    target = tmp_path / "review é"
    assert cross_host.restore(packet, trusted, target) == expected
    assert qualify.identity(target) == expected
    with pytest.raises(FileExistsError):
        cross_host.restore(packet, trusted, target)


@pytest.mark.parametrize(
    "damage", ["packet", "extra", "link", "control", "digest", "duplicate", "unknown", "checkout"]
)
def test_invalid_transfer_stops_before_docker(split_transfer, tmp_path, monkeypatch, damage):
    transfer, _, _ = split_transfer
    data = cross_host.record(transfer)
    packet = transfer / "packet"
    if damage == "packet":
        (packet / "image.tar").write_bytes(b"unrelated image")
    elif damage == "extra":
        (packet / "qualify.py").touch()
    elif damage == "link":
        packet = tmp_path / "link"
        packet.symlink_to(transfer / "packet", target_is_directory=True)
    elif damage == "control":
        data["runtime"] += "\n"
    elif damage == "digest":
        data["transfer_sha256"] = "0" * 64
    elif damage == "unknown":
        data["extra"] = "ambiguous control input"
    elif damage == "checkout":
        (transfer / "control/launchers/host.py").write_text("different trusted revision")
        data = cross_host.record(transfer)
    trusted = tmp_path / "control.json"
    text = json.dumps(data)
    if damage == "duplicate":
        text = '{"runtime":"",' + text[1:]
    trusted.write_text(text)
    monkeypatch.setattr(cross_host.host, "local_docker", Mock(side_effect=AssertionError))
    out = tmp_path / "consumer"
    with pytest.raises(ValueError):
        cross_host.run(packet, trusted, out)
    assert not (out / "consumer/qualification.json").exists()


def test_cold_workspace_cannot_modify_the_incoming_packet(split_transfer, tmp_path):
    transfer, expected, _ = split_transfer
    packet = transfer / "packet"
    trusted = tmp_path / "control.json"
    trusted.write_text(json.dumps(cross_host.record(transfer)))
    with pytest.raises(ValueError, match="outside"):
        cross_host.run(packet, trusted, packet / "workspace")
    assert qualify.identity(transfer) == expected


@pytest.mark.parametrize("cached", ["image_id", "image_digest", None])
def test_cold_run_checks_both_ids_before_the_launcher(
    split_transfer, tmp_path, monkeypatch, cached
):
    transfer, expected, manifest = split_transfer
    trusted = tmp_path / "control.json"
    trusted.write_text(json.dumps(cross_host.record(transfer)))
    monkeypatch.setattr(
        cross_host.host, "local_docker", lambda: ["docker", "--host", "unix:///local"]
    )

    def output(command, **kwargs):
        if "version" in command:
            return "test-engine"
        assert {"image", "ls", "--all", "--no-trunc", "--quiet"} <= set(command)
        return "unrelated\n" + (manifest[cached] + "\n" if cached else "")

    monkeypatch.setattr(subprocess, "check_output", output)
    launch = Mock()
    monkeypatch.setattr(subprocess, "run", launch)
    out = tmp_path / "consumer"
    if cached:
        with pytest.raises(ValueError, match="already present"):
            cross_host.run(transfer / "packet", trusted, out)
        launch.assert_not_called()
    else:
        cross_host.run(transfer / "packet", trusted, out)
        args = launch.call_args.args[0]
        assert args[1:4] == ["-I", out / "transfer/control/qualify.py", "run"]
        assert args[args.index("--expected") + 1] == expected
        assert launch.call_args.kwargs["env"]["DOCKER_HOST"] == "unix:///local"
        assert "DOCKER_CONTEXT" not in launch.call_args.kwargs["env"]
        assert launch.call_args.kwargs["check"]


@pytest.mark.parametrize("link", ["image.tar", "bundles/default", "launchers/host.py"])
def test_prepare_does_not_follow_source_links(release, tmp_path, link):
    source = release / link
    elsewhere = source.rename(release / "producer/private")
    source.symlink_to(elsewhere, target_is_directory=elsewhere.is_dir())
    transfer = tmp_path / "transfer"
    with pytest.raises(ValueError, match="linked"):
        qualify.prepare(release, transfer)
    assert not transfer.exists()


def test_output_cannot_be_inside_transfer(release, tmp_path, monkeypatch):
    transfer = tmp_path / "transfer"
    expected = qualify.prepare(release, transfer)
    monkeypatch.setattr(qualify, "rehearse", Mock(side_effect=AssertionError))
    output = transfer / "control/launchers/workspace"
    with pytest.raises(ValueError, match="outside"):
        qualify.qualify(transfer, output, expected, "sh")
    assert not output.exists()


def test_unknown_machine_stops_before_replay(release, tmp_path, monkeypatch):
    transfer = tmp_path / "transfer"
    expected = qualify.prepare(release, transfer)
    monkeypatch.setattr(qualify.platform, "machine", lambda: "")
    with pytest.raises(ValueError, match="host metadata"):
        qualify.qualify(transfer, tmp_path / "review", expected, "sh")
    assert not (tmp_path / "review").exists()


def test_windows_reparse_point_is_not_a_transfer_source(release, tmp_path, monkeypatch):
    original = qualify.Path.lstat

    def lstat(path):
        info = original(path)
        if path == release / "bundles":
            return Mock(
                st_mode=info.st_mode, st_file_attributes=qualify.stat.FILE_ATTRIBUTE_REPARSE_POINT
            )
        return info

    monkeypatch.setattr(qualify.Path, "lstat", lstat)
    with pytest.raises(ValueError, match="linked"):
        qualify.prepare(release, tmp_path / "transfer")


@pytest.mark.parametrize(
    "file",
    [
        "packet/image.tar",
        "packet/bundles/default/predictions.sha256",
        "packet/bundles/adversarial/predictions.json",
        "control/launchers/review.ps1",
        "control/launchers/review.sh",
        "control/launchers/host.py",
        "control/retained/runtime.json",
        "control/evaluation/adversarial.yaml",
        "control/qualify.py",
        "extra",
        "extra_root",
        "extra_directory",
        "wrong_type",
        "missing",
        "linked",
    ],
)
def test_changed_transfer_stops_before_starting_a_consumer(release, tmp_path, monkeypatch, file):
    transfer = tmp_path / "transfer"
    expected = qualify.prepare(release, transfer)
    out = tmp_path / "review"
    if file == "extra":
        (transfer / "packet/extra").touch()
    elif file == "extra_root":
        (transfer / "producer-notes").touch()
    elif file == "extra_directory":
        (transfer / "control/launchers/unexpected").mkdir()
    elif file == "wrong_type":
        image = transfer / "packet/image.tar"
        image.unlink()
        image.mkdir()
    elif file == "missing":
        (transfer / "control/retained/runtime.json").unlink()
    elif file == "linked":
        image = transfer / "packet/image.tar"
        image.unlink()
        image.symlink_to(release / "image.tar")
    else:
        path = transfer / file
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    monkeypatch.setattr(qualify, "rehearse", Mock(side_effect=AssertionError))
    with pytest.raises((ValueError, FileNotFoundError)):
        qualify.qualify(transfer, out, expected, "sh")
    assert not out.exists()


def test_independent_digest_required_from_outside_checkout(release, tmp_path):
    transfer = tmp_path / "transfer"
    qualify.prepare(release, transfer)
    out = tmp_path / "review"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            transfer / "control/qualify.py",
            "run",
            out,
            "--expected",
            "mismatched",
            "--shell",
            "pwsh",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode
    assert "differs from the producer digest" in result.stderr
    assert not out.exists()


def test_failed_rehearsal_keeps_evidence_without_recording_success(release, tmp_path, monkeypatch):
    transfer = tmp_path / "transfer"
    expected = qualify.prepare(release, transfer)
    out = tmp_path / "review"
    monkeypatch.setattr(
        qualify.subprocess, "run", Mock(side_effect=subprocess.CalledProcessError(1, "replay"))
    )
    with pytest.raises(subprocess.CalledProcessError):
        qualify.qualify(transfer, out, expected, "sh")
    assert (out / "packet/image.tar").exists()
    assert not (out / "evaluation").exists()
    assert not (out / "qualification.json").exists()


@pytest.mark.parametrize("link", ["../outside", "missing", ""])
def test_report_links_must_resolve_inside_the_export(tmp_path, link):
    report = tmp_path / "export/blind.md"
    report.parent.mkdir()
    (tmp_path / "outside").touch()
    report.write_text(f"[evidence]({link})")
    with pytest.raises(ValueError, match="link"):
        qualify.check_links(report)


def test_receipt_records_observed_host_and_original_artifact(release, tmp_path, monkeypatch):
    manifest = {
        key: key for key in ("image_id", "image_digest", "image_archive_sha256", "revision")
    }
    (release / "retained/runtime.json").write_text(json.dumps(manifest))
    transfer = tmp_path / "transfer"
    expected = qualify.prepare(release, transfer)
    out = tmp_path / "run"
    monkeypatch.setattr(qualify, "rehearse", Mock(return_value={"test": "verification"}))
    receipt = qualify.qualify(transfer, out, expected, "pwsh")
    assert receipt == json.loads((out / "qualification.json").read_bytes())
    assert receipt["transfer_sha256"] == expected
    assert receipt["host"]["shell"] == "pwsh"
    assert receipt["host"]["system"] == qualify.platform.system()
    assert receipt["verifications"] == {"test": "verification"}
    assert all(receipt[k] == v for k, v in manifest.items())


@pytest.fixture
def linux_receipt(release, tmp_path):
    manifest = {key: key for key in qualify.IMAGE_FIELDS}
    checks, seals = {}, {}
    for i, name in enumerate(qualify.EXAMPLES):
        roles = ("A", "B", "counterexample")
        attempts = {
            role: {"original": f"run_{10 + i * 3 + j:032x}", "replayed": f"run_{i * 3 + j:032x}"}
            for j, role in enumerate(roles)
        }
        payload = release / "bundles" / name / "predictions.json"
        predictions = {role: {"run": {"run_id": ids["original"]}} for role, ids in attempts.items()}
        payload.write_text(json.dumps({"predictions": predictions}))
        seals[name] = qualify.digest(payload)
        checks[name] = {"verified": True, "prediction_sha256": seals[name], "attempts": attempts}
    (release / "retained/runtime.json").write_text(
        json.dumps(dict(manifest, predictions_sha256=seals))
    )
    transfer = tmp_path / "transfer"
    expected = qualify.prepare(release, transfer)
    host = {
        "system": "Linux",
        "machine": "x86_64",
        "release": "test",
        "python": "3.11",
        "shell": "sh",
    }
    return transfer, dict(manifest, transfer_sha256=expected, verifications=checks, host=host)


@pytest.mark.parametrize(
    "system,machine",
    [("Darwin", "arm64"), ("Linux", "x86_64"), ("Darwin", "x86_64"), ("Windows", "AMD64")],
)
def test_linux_macos_pair_requires_two_target_platforms(linux_receipt, tmp_path, system, machine):
    transfer, receipt = linux_receipt
    first = tmp_path / "linux.json"
    first.write_text(json.dumps(receipt))
    receipt["host"].update(system=system, machine=machine)
    for i, check in enumerate(receipt["verifications"].values()):
        for j, ids in enumerate(check["attempts"].values()):
            ids["replayed"] = f"run_{30 + i * 3 + j:032x}"
    second = tmp_path / "second.json"
    second.write_text(json.dumps(receipt))
    args = [
        sys.executable,
        "-I",
        transfer / "control/qualify.py",
        "compare",
        "--expected",
        receipt["transfer_sha256"],
        "--linux-macos",
    ]
    result = subprocess.run([*args, second, first], capture_output=True, text=True)
    if (system, machine) == ("Darwin", "arm64"):
        assert result.returncode == 0, result.stderr
        assert [h["system"] for h in json.loads(result.stdout)] == ["Darwin", "Linux"]
        # Different OS labels must never excuse reuse of a replay ID.
        receipt["verifications"]["default"]["attempts"]["A"]["replayed"] = f"run_{0:032x}"
        second.write_text(json.dumps(receipt))
        with pytest.raises(ValueError, match="repeated replay"):
            qualify.compare(transfer, receipt["transfer_sha256"], [first, second], linux_macos=True)
    else:
        assert result.returncode and "Linux x64" in result.stderr
    with pytest.raises(ValueError, match="Linux x64"):
        qualify.compare(transfer, receipt["transfer_sha256"], [first], linux_macos=True)


@pytest.mark.parametrize(
    "damage",
    [
        "mixed",
        "runtime",
        "missing",
        "duplicate",
        "seal",
        "role",
        "attempt",
        "other_original",
        "other_fixture",
        "duplicate_key",
        "host",
        "shell",
        "blank",
    ],
)
def test_compare_rejects_mixed_or_reused_evidence(linux_receipt, tmp_path, damage):
    transfer, receipt = linux_receipt
    expected, checks = receipt["transfer_sha256"], receipt["verifications"]
    first = tmp_path / "first.json"
    first.write_text(json.dumps(receipt))
    assert qualify.compare(transfer, expected, [first]) == [receipt["host"]]
    if damage == "mixed":
        receipt["transfer_sha256"] = "different"
    elif damage == "runtime":
        receipt["revision"] = "different"
    elif damage == "missing":
        del checks["adversarial"]
    elif damage == "seal":
        checks["default"]["prediction_sha256"] = "changed"
    elif damage == "role":
        del checks["default"]["attempts"]["counterexample"]
    elif damage == "attempt":
        checks["default"]["attempts"]["B"]["original"] = "wrong"
    elif damage in ("other_original", "other_fixture"):
        source = "default" if damage == "other_original" else "adversarial"
        checks["default"]["attempts"]["B"]["replayed"] = checks[source]["attempts"]["A"]["original"]
    elif damage == "host":
        del receipt["host"]["system"]
    elif damage == "shell":
        receipt["host"]["shell"] = "unsupported"
    elif damage == "blank":
        receipt["host"]["machine"] = " "
    first.write_text(json.dumps(receipt))
    if damage == "duplicate_key":
        first.write_text(
            first.read_text().replace('"verified": true', '"verified": false, "verified": true')
        )
    with pytest.raises(ValueError):
        qualify.compare(transfer, expected, [first, first] if damage == "duplicate" else [first])
