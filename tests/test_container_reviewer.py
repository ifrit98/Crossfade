"""Exercise both launchers and the real staged review without a local Docker dependency."""

import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from crossfade import runs
from experiments.first_comparison import run
from experiments.first_comparison.container import host, qualify, review, seal

HERE = Path(host.__file__).parent


def metadata():
    return {
        "schema_version": 1,
        "platform": "linux/amd64",
        "revision": runs._code_rev(),
        "uv_lock_sha256": run.digest((seal.ROOT / "uv.lock").read_bytes()),
        "image_digest": "sha256:" + "a" * 64,
        "image_id": "sha256:" + "b" * 64,
        "image_archive_sha256": "c" * 64,
    }


@pytest.fixture
def packet(tmp_path):
    root = tmp_path / "replay é"
    (root / "packet/bundles").mkdir(parents=True)
    retained = root / "retained"
    retained.mkdir()
    seals = {name: run.digest(name.encode()) for name in seal.CASES}
    manifest = dict(
        metadata(), revision="d" * 40, software=run.software(), predictions_sha256=seals
    )
    (retained / "runtime.json").write_text(json.dumps(manifest))
    (retained / "retained-sha256.txt").write_text(seal.retained_text(seals))
    return root


@pytest.mark.parametrize("stage", ["replay", "evaluate"])
@pytest.mark.parametrize("key", ["image_id", "image_digest"])
def test_only_evaluation_mounts_keys_and_only_review_is_writable(packet, monkeypatch, stage, key):
    if stage == "evaluate":
        (packet / "review").mkdir()
        shutil.copyfile(packet / "retained/runtime.json", packet / "review/runtime.json")
    (packet / "evaluation").mkdir()
    build = host.checked_manifest(packet / "retained")
    load = Mock(return_value=host.LoadedImage(["docker"], build[key], build))
    command = Mock()
    monkeypatch.setattr(host, "load_image", load)
    monkeypatch.setattr(host.subprocess, "run", command)
    host.review(packet, stage)
    load.assert_called_once_with(packet / "packet/image.tar", build)
    args = command.call_args.args[0]
    assert command.call_args.kwargs["check"]
    assert args[-4:-1] == [
        build[key],
        "experiments.first_comparison.container.review",
        stage,
    ]
    assert json.loads(args[-1]) == build
    assert {
        "--network=none",
        "--read-only",
        "--pull=never",
        "--cap-drop=ALL",
        "linux/amd64",
    } <= set(args)
    mounts = [args[i + 1] for i, token in enumerate(args) if token == "--mount"]
    assert [m for m in mounts if not m.endswith(",readonly")] == [
        f"type=bind,src={packet}/review,dst=/work/review"
    ]
    assert any("dst=/work/retained,readonly" in m for m in mounts)
    assert any("dst=/work/bundles,readonly" in m for m in mounts)
    assert any("/evaluation" in m for m in mounts) == (stage == "evaluate")


@pytest.mark.parametrize(
    "damage",
    [
        "platform",
        "schema_version",
        "revision",
        "image_id",
        "uv_lock_sha256",
        "missing",
        "repeated",
        "wrong",
        "duplicate",
        "extra",
        "linked",
        "linked_archive",
        "nested_link",
        "comma",
        "existing",
        "premature",
        "key",
    ],
)
def test_refuse_before_docker(packet, monkeypatch, damage):
    retained = packet / "retained"
    manifest = retained / "runtime.json"
    seals = retained / "retained-sha256.txt"
    stage = "replay"
    if damage == "missing":
        seals.unlink()
    elif damage == "repeated":
        seals.write_bytes(seals.read_bytes() * 2)
    elif damage == "wrong":
        seals.write_text(seals.read_text().replace("default", "other"))
    elif damage == "duplicate":
        manifest.write_text('{"revision":"other",' + manifest.read_text()[1:])
    elif damage == "extra":
        (retained / "answer.yaml").touch()
    elif damage == "linked":
        (packet / "review").symlink_to(retained, target_is_directory=True)
    elif damage == "linked_archive":
        (packet / "packet/image.tar").symlink_to(manifest)
    elif damage == "nested_link":
        (packet / "packet/bundles/linked").symlink_to(manifest)
    elif damage == "comma":
        packet = packet.rename(packet.with_name("review,folder"))
    elif damage == "existing":
        (packet / "review").mkdir()
    elif damage == "premature":
        stage = "evaluate"
    elif damage == "key":
        stage = "evaluate"
        (packet / "review").mkdir()
        (packet / "review/runtime.json").touch()
    else:
        value = json.loads(manifest.read_bytes())
        value[damage] = True if damage == "schema_version" else "wrong"
        manifest.write_text(json.dumps(value))
    monkeypatch.setattr(host, "load_image", Mock(side_effect=AssertionError))
    with pytest.raises((ValueError, FileExistsError)):
        host.review(packet, stage)


@pytest.mark.parametrize(
    "endpoint", ["unix:///var/run/docker.sock", "npipe:////./pipe/docker_engine"]
)
def test_pin_local_docker_endpoint(monkeypatch, endpoint):
    monkeypatch.setattr(host.subprocess, "check_output", Mock(return_value=endpoint + "\n"))
    assert host.local_docker() == ["docker", "--host", endpoint]


@pytest.mark.parametrize("endpoint", ["ssh://remote", "tcp://remote:2376", "npipe:////host/pipe/x"])
def test_no_image_transfer_to_remote_engine(monkeypatch, endpoint, tmp_path):
    monkeypatch.setattr(host, "verify_archive", Mock())
    monkeypatch.setattr(host.subprocess, "check_output", Mock(return_value=endpoint))
    monkeypatch.setattr(host.subprocess, "run", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError, match="local Docker"):
        host.load_image(tmp_path / "image.tar", {})


@pytest.mark.parametrize("shell", ["sh", "pwsh"])
def test_launchers_find_their_own_helper_and_propagate_errors(packet, shell):
    if not shutil.which(shell):
        pytest.skip(f"{shell} unavailable. Linux CI exercises both launchers")
    launchers = packet / "launchers"
    shutil.copytree(HERE, launchers, ignore=shutil.ignore_patterns("__pycache__"))
    script = (
        [shell, launchers / "review.sh"]
        if shell == "sh"
        else [shell, "-NoProfile", "-File", launchers / "review.ps1"]
    )
    for stage, expected in [
        ("other", "invalid choice"),
        ("evaluate", "complete replay first"),
        ("replay", "image.tar"),
    ]:
        result = subprocess.run([*script, stage], cwd=packet.parent, capture_output=True, text=True)
        assert result.returncode != 0
        assert expected in result.stderr
    assert not (packet / "review").exists()


@pytest.fixture(scope="module")
def completed(tmp_path_factory):
    # Use the actual host for calculations. The Linux job separately checks the guest identity.
    root = tmp_path_factory.mktemp("review")
    build = metadata()
    keys = root / "evaluation"
    hashes = root / "evaluation-sha256.json"
    source = run.HERE / "evaluation"
    hashes.write_text(
        json.dumps({k: run.digest((source / k).read_bytes()) for k in review.KEYS.values()})
    )
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(seal, "runtime", lambda build: {**build, "software": run.software()})
        mp.setattr(review, "EVALUATION", keys)
        mp.setattr(review, "HASHES", hashes)
        seal.produce(root, build)
        (root / "review").mkdir()
        review.replay(root, build)
        yield root, build


@pytest.fixture
def staged(tmp_path, completed, monkeypatch):
    root, build = completed
    for name in ("retained", "bundles", "review"):
        shutil.copytree(root / name, tmp_path / name)
    keys = tmp_path / "evaluation"
    shutil.copytree(run.HERE / "evaluation", keys)
    monkeypatch.setattr(review, "EVALUATION", keys)
    monkeypatch.setattr(review.illustrate, "REFERENCE", keys / "adversarial.yaml")
    return tmp_path, build


@pytest.mark.parametrize("key", ["image_id", "image_digest"])
def test_qualification_requires_both_image_digests_in_the_reply(staged, key):
    work, _ = staged
    root = work / "review"
    manifest = qualify.read_json(work / "retained/runtime.json")
    notes = root / "reply/review-record.md"
    notes.write_text(notes.read_text().replace(manifest[key], ""))
    with pytest.raises(ValueError, match="runtime receipt"):
        qualify.check_blind(root, manifest)


def test_resume_with_saved_evidence_and_preserve_first_reading(staged):
    work, build = staged
    root = work / "review"
    notes = root / "reply/review-record.md"
    assert build["image_id"] in notes.read_text() and build["revision"] in notes.read_text()
    assert build["image_digest"] in notes.read_text()
    for name in seal.CASES:
        assert not (root / name / "comparison.md").exists()
        assert "No evaluation file supplied" in (root / name / "blind.md").read_text()
    with pytest.raises(ValueError, match="empty review"):
        review.replay(work, build)
    notes.write_bytes(notes.read_bytes() + b"First impressions.\r\n")
    first = notes.read_bytes()
    review.evaluate(work, build)
    assert notes.read_bytes() == first
    assert "supported for these cases" in (root / "default/comparison.md").read_text()
    assert "inconclusive" in (root / "adversarial/comparison.md").read_text()
    page = root / "adversarial/walkthrough.html"
    assert (root / "adversarial/bundle/predictions.sha256").read_text().strip() in page.read_text()
    with pytest.raises(FileExistsError, match="already exists"):
        review.evaluate(work, build)


@pytest.mark.parametrize(
    "damaged",
    [
        "runtime.json",
        "reply/review-record.md",
        "reply/adversarial-verification.json",
        "adversarial/blind.md",
        "adversarial/bundle/predictions.json",
        "adversarial/replay/store/index.sqlite",
        "adversarial/replay/verification.json",
        "key",
        "partial",
        "attempt",
        "code_rev",
        "env_lock_hash",
    ],
)
def test_bad_second_example_never_releases_first_comparison(staged, damaged):
    work, build = staged
    root = work / "review"
    if damaged == "key":
        keys = work / "evaluation"
        shutil.copyfile(keys / "synthetic.yaml", keys / "adversarial.yaml")
    elif damaged == "partial":
        (root / "adversarial/comparison.md").write_text("existing")
    elif damaged in ("code_rev", "env_lock_hash"):
        replay = root / "adversarial/replay"
        check = json.loads((replay / "verification.json").read_bytes())
        path = replay / "store/runs" / (check["attempts"]["B"]["replayed"] + ".json")
        attempt = json.loads(path.read_bytes())
        attempt[damaged] = "changed"
        path.write_text(json.dumps(attempt))
    elif damaged == "attempt":
        check = root / "adversarial/replay/verification.json"
        data = json.loads(check.read_bytes())
        data["attempts"]["B"]["original"] = data["attempts"]["A"]["original"]
        check.write_text(json.dumps(data))
        shutil.copyfile(check, root / "reply/adversarial-verification.json")
    elif damaged.endswith((".md", ".sqlite")):
        (root / damaged).unlink()
    else:
        path = root / damaged
        path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises((ValueError, FileNotFoundError, FileExistsError)):
        review.evaluate(work, build)
    assert not (root / "default/comparison.md").exists()
    assert not (root / "adversarial/walkthrough.html").exists()


def test_partial_replay_preserves_failed_attempt_without_completion(
    completed, tmp_path, monkeypatch
):
    source, build = completed
    for name in ("retained", "bundles"):
        shutil.copytree(source / name, tmp_path / name)
    root = tmp_path / "review"
    root.mkdir()
    monkeypatch.setattr(review.reproduce, "execute", Mock(side_effect=ValueError("stopped")))
    with pytest.raises(ValueError, match="stopped"):
        review.replay(tmp_path, build)
    assert not json.loads((root / "default/replay/verification.json").read_bytes())["verified"]
    assert not (root / "runtime.json").exists()
    with pytest.raises(ValueError, match="empty review"):
        review.replay(tmp_path, build)
