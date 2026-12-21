"""Producer boundaries. The separate Linux CI job exercises the real container engine."""

import io
import json
import shutil
import subprocess
import sys
import tarfile
from unittest.mock import Mock

import pytest

from crossfade import runs
from experiments.first_comparison import run
from experiments.first_comparison.container import host, produce, seal


def test_context_is_committed_and_offline_run_has_revision(tmp_path, monkeypatch):
    if not (produce.ROOT / ".git").exists():
        pytest.skip("source archive without git metadata")
    revision = produce.output("git", "rev-parse", "HEAD")
    archive = produce.source_archive(revision)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.autocrlf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")
    monkeypatch.setenv("GIT_CONFIG_KEY_1", "tar.umask")
    monkeypatch.setenv("GIT_CONFIG_VALUE_1", "0077")
    assert archive == produce.source_archive(revision)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        names = {p.name for p in tar if p.isfile()}
        assert {p for p in names if p.endswith(".yaml")} == {
            "tasks/profile.weighted_rms_width.v0.1.yaml",
            "experiments/first_comparison/charter.yaml",
            "experiments/first_comparison/cases.yaml",
            "experiments/first_comparison/adversarial/cases.yaml",
        }
        assert {p for p in names if p.endswith(".py")} == {
            *run.software()["source_sha256"],
            "experiments/first_comparison/container/seal.py",
            "experiments/first_comparison/container/review.py",
            "experiments/first_comparison/adversarial/illustrate.py",
        }
        assert "experiments/first_comparison/adversarial/walkthrough.html" in names
        assert "experiments/first_comparison/reviewer/review-record.md" in names
        assert not any("/evaluation/" in name for name in names)
        tar.extractall(tmp_path, filter="data")
    assert not (tmp_path / ".git").exists()
    actual = subprocess.check_output(
        [sys.executable, "-c", "from crossfade.runs import _code_rev; print(_code_rev())"],
        cwd=tmp_path,
        text=True,
    )
    assert actual.strip() == revision


def test_unexpanded_source_without_git_has_no_revision(monkeypatch, tmp_path):
    monkeypatch.setattr(runs, "__file__", str(tmp_path / "crossfade/runs.py"))
    monkeypatch.setattr(runs, "_ARCHIVE_REVISION", "$Format:%H$")
    assert runs._code_rev() == "unknown"


def test_production_refuses_existing_or_internal_targets(tmp_path):
    with pytest.raises(FileExistsError):
        produce.produce(tmp_path)
    with pytest.raises(ValueError, match="outside"):
        produce.produce(produce.ROOT / "not-a-release")


@pytest.mark.parametrize("staged", [False, True])
def test_tracked_edits_stop_before_build(tmp_path, monkeypatch, staged):
    repo = tmp_path / "source"
    repo.mkdir()
    monkeypatch.setattr(produce, "ROOT", repo)
    monkeypatch.setattr(produce, "build_image", Mock(side_effect=AssertionError))
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    path = repo / "input"
    path.write_text("original")
    subprocess.run(["git", "add", "input"], cwd=repo, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "test",
            "--no-gpg-sign",
        ],
        cwd=repo,
        check=True,
    )
    path.write_text("changed")
    if staged:
        # Comparing HEAD with the working copy alone would miss the staged edit.
        subprocess.run(["git", "add", "input"], cwd=repo, check=True)
        path.write_text("original")
    with pytest.raises(ValueError, match="commit staged"):
        produce.produce(tmp_path / "release")


def test_failed_verification_never_publishes(monkeypatch, tmp_path):
    monkeypatch.setattr(produce, "output", Mock(side_effect=["revision", ""]))
    monkeypatch.setattr(produce.subprocess, "run", Mock())
    monkeypatch.setattr(produce, "build_image", Mock(return_value={}))
    monkeypatch.setattr(produce, "committed", Mock(return_value=b""))
    monkeypatch.setattr(host, "load_image", Mock())
    stage = Mock(side_effect=[None, ValueError("verification failed")])
    monkeypatch.setattr(produce, "run_stage", stage)
    with pytest.raises(ValueError, match="verification failed"):
        produce.produce(tmp_path / "release")
    assert [c.args[-1] for c in stage.call_args_list] == ["produce", "verify"]
    assert list(tmp_path.iterdir()) == []


def image_archive(tmp_path, damage):
    """Small BuildKit-style archive with one config and one layer, for file integrity tests."""

    def blob(data):
        return "sha256:" + run.digest(data)

    def path(digest):
        return "blobs/sha256/" + digest.split(":")[1]

    config, layer = b"{}", b"test layer"
    image_id = blob(config)
    image = json.dumps(
        {"config": {"digest": image_id}, "layers": [{"digest": blob(layer)}]}
    ).encode()
    image_digest = blob(image)
    if damage == "malformed":
        image_digest = "sha256:short"
    docker = {"Config": path(image_id), "Layers": [path(blob(layer))]}
    if damage == "docker":
        docker["Layers"] = []
    files = {
        "index.json": json.dumps({"manifests": [{"digest": image_digest}]}).encode(),
        "manifest.json": json.dumps([docker]).encode(),
        path(image_digest): image,
        path(image_id): config,
        path(blob(layer)): b"changed" if damage == "layer" else layer,
    }
    if damage == "missing":
        del files[path(image_id)]
    archive = tmp_path / "image.tar"
    with tarfile.open(archive, "w") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
            if damage == "duplicate" and name == "index.json":
                tar.addfile(info, io.BytesIO(data))
    metadata = {
        "image_id": image_id,
        "image_digest": image_digest,
        "image_archive_sha256": run.digest(archive.read_bytes()),
    }
    if damage in metadata:
        metadata[damage] = blob(b"other image")
    return archive, metadata


def test_archive_matches_both_image_indexes(tmp_path):
    host.verify_archive(*image_archive(tmp_path, None))


@pytest.mark.parametrize(
    "damage",
    [
        "image_id",
        "image_digest",
        "image_archive_sha256",
        "layer",
        "docker",
        "missing",
        "malformed",
        "duplicate",
    ],
)
def test_wrong_export_is_refused_before_loading_even_if_image_is_cached(
    tmp_path, monkeypatch, damage
):
    archive, metadata = image_archive(tmp_path, damage)
    monkeypatch.setattr(host, "local_docker", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError, match="differs|disagree|missing|invalid|duplicate"):
        host.load_image(archive, metadata)


def inspected_image(build, key):
    image = {
        "Id": build[key],
        "Architecture": "amd64",
        "Os": "linux",
        "Config": {"Labels": {"org.opencontainers.image.revision": build["revision"]}},
    }
    if key == "image_digest":
        image["Descriptor"] = {
            "mediaType": "application/vnd.oci.image.manifest.v1+json",
            "digest": build[key],
        }
    return image


def simulate_docker(monkeypatch, loaded, image):
    """Only the local Docker CLI is simulated. Use a real tar and build metadata."""
    docker = ["docker", "--host", "unix:///local.sock"]
    switched = ["docker", "--host", "unix:///other.sock"]

    def output(cmd, **kwargs):
        if cmd[:5] == [*docker, "image", "load"]:
            return loaded
        assert cmd[:5] == [*docker, "image", "inspect"]
        assert cmd[5:] == [loaded.removeprefix("Loaded image ID: ").strip()]
        return json.dumps([image])

    monkeypatch.setattr(host, "local_docker", Mock(side_effect=[docker, switched, switched]))
    monkeypatch.setattr(host.subprocess, "check_output", output)
    commands = Mock()
    monkeypatch.setattr(host.subprocess, "run", commands)
    return commands


@pytest.mark.parametrize("key", ["image_id", "image_digest"])
def test_producer_runs_both_stages_with_the_verified_loaded_id(tmp_path, monkeypatch, capsys, key):
    archive, build = image_archive(tmp_path, None)
    build["revision"] = "c" * 40
    ref = build[key]

    def build_image(directory, revision, evaluation):
        archive.rename(directory / "image.tar")
        return build.copy()

    monkeypatch.setattr(produce, "output", Mock(side_effect=[build["revision"], ""]))
    monkeypatch.setattr(produce, "build_image", build_image)
    monkeypatch.setattr(produce, "committed", Mock(return_value=b""))
    commands = simulate_docker(
        monkeypatch, f"Loaded image ID: {ref}\n", inspected_image(build, key)
    )
    produce.produce(tmp_path / "release")
    assert ref in capsys.readouterr().out
    calls = [call.args[0] for call in commands.call_args_list]
    assert [cmd[-2] for cmd in calls] == ["produce", "verify"]
    for cmd in calls:
        assert cmd[:4] == ["docker", "--host", "unix:///local.sock", "run"]
        assert cmd[-4] == ref
        assert json.loads(cmd[-1]) == build


@pytest.mark.parametrize("bad", ["unrelated", "tag", "multiple", "empty"])
def test_refuse_unexpected_load_even_with_a_matching_cached_image(tmp_path, monkeypatch, bad):
    archive, build = image_archive(tmp_path, None)
    build["revision"] = "c" * 40
    lines = {
        "unrelated": "Loaded image ID: sha256:" + "0" * 64,
        "tag": "Loaded image: example:latest",
        "multiple": "\n".join(f"Loaded image ID: {build[k]}" for k in ("image_id", "image_digest")),
        "empty": "",
    }
    simulate_docker(monkeypatch, lines[bad], inspected_image(build, "image_id"))
    with pytest.raises(ValueError, match="loaded image"):
        host.load_image(archive, build)


@pytest.mark.parametrize("key", ["image_id", "image_digest"])
@pytest.mark.parametrize("field", ["Id", "Architecture", "Os", "revision", "digest", "index"])
def test_rejects_wrong_loaded_image(monkeypatch, tmp_path, key, field):
    archive, build = image_archive(tmp_path, None)
    build["revision"] = "c" * 40
    image = inspected_image(build, key)
    if field == "revision":
        image["Config"]["Labels"]["org.opencontainers.image.revision"] = "other"
    elif field in ("digest", "index"):
        image["Descriptor"] = inspected_image(build, "image_digest")["Descriptor"]
        if field == "digest":
            image["Descriptor"]["digest"] = build["image_id"]
        else:
            image["Descriptor"]["mediaType"] = "application/vnd.oci.image.index.v1+json"
    elif field == "Id":
        image["Id"] = build["image_digest" if key == "image_id" else "image_id"]
    else:
        image[field] = "other"
    simulate_docker(monkeypatch, f"Loaded image ID: {build[key]}\n", image)
    with pytest.raises(ValueError, match="loaded image"):
        host.load_image(archive, build)


def test_manifest_id_requires_a_descriptor(tmp_path, monkeypatch):
    archive, build = image_archive(tmp_path, None)
    build["revision"] = "c" * 40
    image = inspected_image(build, "image_digest")
    del image["Descriptor"]
    simulate_docker(monkeypatch, f"Loaded image ID: {build['image_digest']}\n", image)
    with pytest.raises(ValueError, match="loaded image"):
        host.load_image(archive, build)


@pytest.mark.parametrize("field", ["revision", "uv_lock_sha256", "platform", "machine", "python"])
def test_runtime_rejects_drift_before_sealing(monkeypatch, tmp_path, field):
    build = {
        "revision": "a" * 40,
        "platform": "linux/amd64",
        "uv_lock_sha256": run.digest((seal.ROOT / "uv.lock").read_bytes()),
    }
    sw = dict(run.software(), system="Linux", machine="x86_64")
    monkeypatch.setattr(seal, "_code_rev", Mock(return_value=build["revision"]))
    monkeypatch.setattr(run, "software", Mock(return_value=sw))
    (build if field in build else sw)[field] = "changed"
    with pytest.raises(ValueError, match="differs|unexpected"):
        seal.produce(tmp_path, build)
    assert not list(tmp_path.iterdir())


@pytest.fixture(scope="module")
def sealed_pair(tmp_path_factory):
    work = tmp_path_factory.mktemp("producer")
    # Exercise the current host's real calculation. Linux identity is tested separately.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(seal, "runtime", lambda build: {**build, "software": run.software()})
        build = {"revision": runs._code_rev(), "platform": run.software()["system"]}
        seal.produce(work, build)
        yield work, build


@pytest.mark.parametrize(
    "damage", ["manifest", "retained", "extra", "seal", "revision", "missing", "mislabelled"]
)
def test_preflight_refuses_damage_before_any_replay(sealed_pair, tmp_path, monkeypatch, damage):
    source, build = sealed_pair
    for sub in ("retained", "bundles"):
        shutil.copytree(source / sub, tmp_path / sub)
    retained = tmp_path / "retained"
    adversarial = tmp_path / "bundles/adversarial"
    if damage == "manifest":
        build = dict(build, platform="other")
    elif damage == "retained":
        checks = retained / "retained-sha256.txt"
        checks.write_bytes(checks.read_bytes() * 2)
    elif damage == "extra":
        (adversarial / "answer.yaml").touch()
    elif damage == "missing":
        adversarial.rename(tmp_path / "wrong")
    elif damage == "mislabelled":
        # A self-consistent copy of the default fixture cannot stand in for adversarial.
        shutil.copytree(source / "bundles/default", adversarial, dirs_exist_ok=True)
        path = retained / "runtime.json"
        data = json.loads(path.read_bytes())
        seals = data["predictions_sha256"]
        seals["adversarial"] = seals["default"]
        path.write_text(json.dumps(data))
        (retained / "retained-sha256.txt").write_text(seal.retained_text(seals))
    elif damage == "seal":
        payload = adversarial / "predictions.json"
        payload.write_bytes(payload.read_bytes() + b" ")
        (adversarial / "predictions.sha256").write_text(run.digest(payload.read_bytes()))
    else:
        path = retained / "runtime.json"
        data = json.loads(path.read_bytes())
        data["revision"] = "other"
        build = dict(build, revision="other")
        path.write_text(json.dumps(data))
    monkeypatch.setattr(seal.reproduce, "reproduce", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError, match="differs|differ|unexpected"):
        seal.verify(tmp_path, build)
