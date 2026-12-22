"""Sender checks use only transport metadata. CI also exercises both real delivery formats."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from experiments.first_comparison.container import qualify
from experiments.first_comparison.sender import verify


@pytest.fixture
def delivery(tmp_path):
    # Small stand-ins for the six links, without measurements, notes or evaluation data.
    bundles = tmp_path / "issued é"
    retained = tmp_path / "retained"
    reply = tmp_path / "private reply"
    retained.mkdir()
    reply.mkdir()
    (reply / "review-record.md").write_bytes(b"\xffPrivate notes")
    seals = {}
    revision = "d" * 40
    for i, name in enumerate(qualify.EXAMPLES):
        attempts, predictions = {}, {}
        for j, role in enumerate(("A", "B", "counterexample")):
            n = 3 * i + j
            original = f"run_{n:032x}"
            predictions[role] = {"run": {"run_id": original, "code_rev": revision}}
            attempts[role] = {"original": original, "replayed": f"run_{n + 10:032x}"}
        file = bundles / name / "predictions.json"
        file.parent.mkdir(parents=True)
        file.write_text(json.dumps({"predictions": predictions, "software": {}}))
        seals[name] = qualify.digest(file)
        check = {"verified": True, "prediction_sha256": seals[name], "attempts": attempts}
        (reply / f"{name}-verification.json").write_text(json.dumps(check))
    manifest = {
        "schema_version": 1,
        "platform": "linux/amd64",
        "revision": revision,
        "uv_lock_sha256": "0" * 64,
        "image_digest": "sha256:" + "a" * 64,
        "image_id": "sha256:" + "b" * 64,
        "image_archive_sha256": "c" * 64,
        "software": {},
        "predictions_sha256": seals,
    }
    (retained / "runtime.json").write_text(json.dumps(manifest))
    (retained / "retained-sha256.txt").write_text(
        "".join(f"{seal}  {name}/predictions.json\n" for name, seal in seals.items())
    )
    return bundles, retained, reply


def args(delivery, container=False):
    bundles, retained, reply = delivery
    source = (
        ["--retained", retained] if container else ["--checksums", retained / "retained-sha256.txt"]
    )
    return list(map(str, ["--reply", reply, "--bundles", bundles, *source]))


@pytest.mark.parametrize("container", [False, True])
def test_offline_cli_is_read_only(delivery, tmp_path, container):
    def snapshot():
        return {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}

    before = snapshot()
    result = subprocess.run(
        [sys.executable, "-S", "-m", verify.__name__, *args(delivery, container)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "six" in result.stdout and "notes" in result.stdout
    assert ("Container manifest" if container else "Native checksums") in result.stdout
    assert not result.stderr and "private" not in result.stdout
    assert snapshot() == before


def test_never_open_notes(delivery, monkeypatch):
    notes = delivery[2] / "review-record.md"
    original = Path.open

    def guard(path, *a, **kw):
        assert not path.samefile(notes)
        return original(path, *a, **kw)

    monkeypatch.setattr(Path, "open", guard)
    assert verify.main(args(delivery)) == 0
    assert verify.main(args(delivery, True)) == 0
    assert verify.main([*args(delivery)[:-1], str(notes)]) == 1


def assert_rejected(delivery, capsys):
    assert verify.main(args(delivery)) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "failed" in captured.err and "private" not in captured.err
    assert str(delivery[2].parent) not in captured.err and "run_" not in captured.err


@pytest.mark.parametrize(
    "damage",
    [
        "missing",
        "extra",
        "missing_notes",
        "linked_notes",
        "linked_json",
        "linked_bundle",
        "linked_checksums",
        "hardlinked_notes",
        "invalid_json",
        "duplicate_key",
        "wrong_bundle",
        "missing_seals",
        "missing_bundle",
    ],
)
def test_refuses_incomplete_or_ambiguous_files(delivery, damage, capsys):
    bundles, retained, reply = delivery
    file = reply / "adversarial-verification.json"
    notes = reply / "review-record.md"
    checksums = retained / "retained-sha256.txt"
    bundle = bundles / "adversarial/predictions.json"
    if damage == "missing":
        file.unlink()
    elif damage == "extra":
        (reply / "private-name").touch()
    elif damage == "missing_notes":
        notes.unlink()
    elif damage.startswith("linked_"):
        path = {
            "linked_notes": notes,
            "linked_json": file,
            "linked_bundle": bundle.parent,
            "linked_checksums": checksums,
        }[damage]
        moved = path.rename(path.parent.parent / "private-copy")
        path.symlink_to(moved)
    elif damage == "hardlinked_notes":
        notes.unlink()
        notes.hardlink_to(file)
    elif damage == "invalid_json":
        file.write_text("private-error")
    elif damage == "duplicate_key":
        file.write_text(
            file.read_text().replace('"original":', '"original":"private-id","original":')
        )
    elif damage == "wrong_bundle":
        bundle.write_bytes(bundle.read_bytes() + b" ")
    elif damage == "missing_bundle":
        bundle.unlink()
    elif damage == "missing_seals":
        for name in qualify.EXAMPLES:
            file = bundles / name / "predictions.json"
            file.with_suffix(".sha256").write_text(qualify.digest(file) + "\n")
        checksums.unlink()
    assert_rejected(delivery, capsys)


@pytest.mark.parametrize("damage", ["wrong", "duplicate", "missing", "malformed"])
def test_two_independent_seals_required(delivery, damage, capsys):
    checksums = delivery[1] / "retained-sha256.txt"
    first, second = checksums.read_text().splitlines(keepends=True)
    checksums.write_text(
        {
            "wrong": first + first.replace("default", "adversarial"),
            "duplicate": first + second + first,
            "missing": first,
            "malformed": first.replace("default", "../default") + second,
        }[damage]
    )
    assert_rejected(delivery, capsys)


@pytest.mark.parametrize(
    "damage",
    [
        "wrong_type",
        "unverified",
        "truthy",
        "extra_field",
        "wrong_seal",
        "wrong_original",
        "missing_role",
        "extra_role",
        "extra_id",
        "bad_id",
        "reused",
        "original_as_replay",
    ],
)
def test_check_both_examples_together(delivery, damage, capsys):
    reply = delivery[2]
    file = reply / "adversarial-verification.json"
    other = qualify.read_json(reply / "default-verification.json")
    check = qualify.read_json(file)
    attempts = check["attempts"]
    ids = attempts["A"]
    if damage == "wrong_type":
        check["attempts"] = list(attempts)
    elif damage == "unverified":
        check["verified"] = False
    elif damage == "truthy":
        check["verified"] = 1
    elif damage == "extra_field":
        check["error"] = "private-error"
    elif damage == "wrong_seal":
        check["prediction_sha256"] = other["prediction_sha256"]
    elif damage == "wrong_original":
        ids["original"] = attempts["B"]["original"]
    elif damage == "missing_role":
        del attempts["B"]
    elif damage == "extra_role":
        attempts["private-role"] = ids
    elif damage == "extra_id":
        ids["extra"] = "private-id"
    elif damage == "bad_id":
        ids["replayed"] = "private-id"
    elif damage == "reused":
        ids["replayed"] = other["attempts"]["B"]["replayed"]
    elif damage == "original_as_replay":
        ids["replayed"] = other["attempts"]["B"]["original"]
    file.write_text(json.dumps(check))
    assert_rejected(delivery, capsys)


@pytest.mark.parametrize("damage", ["extra_role", "bad_original"])
def test_even_sealed_originals_must_be_well_formed(delivery, damage, capsys):
    bundles, retained, reply = delivery
    file = bundles / "default/predictions.json"
    original = qualify.read_json(file)
    output = reply / "default-verification.json"
    check = qualify.read_json(output)
    if damage == "extra_role":
        original["predictions"]["unknown"] = original["predictions"]["A"]
    else:
        original["predictions"]["A"]["run"]["run_id"] = "private-id"
        check["attempts"]["A"]["original"] = "private-id"
    file.write_text(json.dumps(original))
    seals = retained / "retained-sha256.txt"
    seals.write_text(seals.read_text().replace(check["prediction_sha256"], qualify.digest(file)))
    check["prediction_sha256"] = qualify.digest(file)
    output.write_text(json.dumps(check))
    assert_rejected(delivery, capsys)


@pytest.mark.parametrize(
    "damage", ["seal", "seal_list", "revision", "software", "duplicate", "missing"]
)
def test_container_requires_matching_retained_manifest(delivery, damage, capsys):
    file = delivery[1] / "runtime.json"
    if damage == "missing":
        file.unlink()
    elif damage == "duplicate":
        file.write_text('{"software":{},' + file.read_text()[1:])
    else:
        manifest = qualify.read_json(file)
        if damage == "revision":
            manifest["revision"] = "e" * 40
        elif damage == "software":
            manifest["software"] = {"changed": True}
        elif damage == "seal_list":
            manifest["predictions_sha256"] = list(qualify.EXAMPLES)
        else:
            manifest["predictions_sha256"]["default"] = "0" * 64
        file.write_text(json.dumps(manifest))
    assert verify.main(args(delivery, True)) == 1
    captured = capsys.readouterr()
    assert not captured.out and "failed" in captured.err and str(file.parent) not in captured.err


def test_requires_one_independent_source(delivery, capsys):
    for command in (
        args(delivery)[:-2],
        args(delivery) + args(delivery, True)[-2:],
        args(delivery) + ["private-name"],
    ):
        with pytest.raises(SystemExit) as exc:
            verify.main(command)
        assert exc.value.code == 2
        assert "private-name" not in capsys.readouterr().err


@pytest.mark.parametrize("option", ["--reply", "--bundles", "--checksums", "--retained"])
@pytest.mark.parametrize("problem", ["repeated", "empty"])
def test_rejects_ambiguous_paths_before_reading_evidence(
    delivery, option, problem, capsys, monkeypatch
):
    command = args(delivery, container=option == "--retained")
    if problem == "repeated":
        command.insert(0, option + "=private-first-path")
    else:
        command[command.index(option) + 1] = ""
    monkeypatch.setattr(verify, "check_inputs", lambda *_: pytest.fail("opened evidence"))
    with pytest.raises(SystemExit) as exc:
        verify.main(command)
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out and option in captured.err and "private" not in captured.err
