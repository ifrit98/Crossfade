"""Integration check for two independent producer builds on a Linux Docker host."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

PRODUCER = "experiments/first_comparison/container/produce.py"


def inspect_release(release: Path) -> tuple[dict, dict]:
    subprocess.run([sys.executable, PRODUCER, release], check=True)
    manifest = json.loads((release / "retained/runtime.json").read_bytes())
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    assert manifest["revision"] == revision
    assert manifest["platform"] == "linux/amd64"
    assert manifest["schema_version"] == 1
    assert manifest["uv_lock_sha256"] == hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest()
    with (release / "image.tar").open("rb") as archive:
        assert (
            manifest.pop("image_archive_sha256")
            == hashlib.file_digest(archive, "sha256").hexdigest()
        )
    seals = manifest.pop("predictions_sha256")
    assert set(seals) == {"default", "adversarial"}
    examples = {}
    for example, seal in seals.items():
        data = (release / "bundles" / example / "predictions.json").read_bytes()
        assert hashlib.sha256(data).hexdigest() == seal
        bundle = json.loads(data)
        assert bundle["software"] == manifest["software"]
        for prediction in bundle["predictions"].values():
            for key in ("run_id", "started_at", "finished_at"):
                del prediction["run"][key]
        examples[example] = bundle
    print(release.name, manifest["image_digest"], manifest["image_id"], flush=True)
    return manifest, examples


def check_links(path: Path) -> None:
    links = re.findall(r"\]\(([^)]+)\)", path.read_text())
    assert links
    for link in links:
        target = (path.parent / unquote(link)).resolve()
        assert target.is_relative_to(path.parent) and target.exists(), link


def rehearse(release: Path, shell: str) -> None:
    # Use the same release twice. No checkout, keys or producer stores in the replay folder.
    root = release.parent / f"{shell} review é"
    packet = root / "packet"
    packet.mkdir(parents=True)
    shutil.copyfile(release / "image.tar", packet / "image.tar")
    shutil.copytree(release / "bundles", packet / "bundles")
    for name in ("launchers", "retained"):
        shutil.copytree(release / name, root / name)
    command = (
        ["sh", "launchers/review.sh"]
        if shell == "sh"
        else ["pwsh", "-NoProfile", "-File", "launchers/review.ps1"]
    )
    subprocess.run([*command, "replay"], cwd=root, check=True)
    review = root / "review"
    reply = review / "reply"
    assert {path.name for path in reply.iterdir()} == {
        "review-record.md",
        "default-verification.json",
        "adversarial-verification.json",
    }
    manifest = json.loads((release / "retained/runtime.json").read_bytes())
    assert json.loads((review / "runtime.json").read_bytes()) == manifest
    attempts = set()
    for name, digest in manifest["predictions_sha256"].items():
        folder = review / name
        check_links(folder / "blind.md")
        assert "No evaluation file supplied" in (folder / "blind.md").read_text()
        assert not (folder / "comparison.md").exists()
        original = json.loads((packet / "bundles" / name / "predictions.json").read_bytes())
        check = json.loads((reply / f"{name}-verification.json").read_bytes())
        assert check["verified"] is True and check["prediction_sha256"] == digest
        for role, ids in check["attempts"].items():
            assert ids["original"] == original["predictions"][role]["run"]["run_id"]
            assert ids["replayed"] != ids["original"]
            attempts.add(ids["replayed"])
    assert len(attempts) == 6
    page = review / "adversarial/walkthrough.html"
    assert not page.exists()
    notes = reply / "review-record.md"
    assert manifest["image_id"] in notes.read_text()
    notes.write_bytes(notes.read_bytes() + b"First reading saved.\r\n")
    saved = {p.name: p.read_bytes() for p in reply.iterdir()}
    shutil.copytree(release / "evaluation", root / "evaluation")
    subprocess.run([*command, "evaluate"], cwd=root, check=True)
    assert saved == {p.name: p.read_bytes() for p in reply.iterdir()}
    for name, outcome in (
        ("default", "supported for these cases"),
        ("adversarial", "inconclusive"),
    ):
        path = review / name / "comparison.md"
        assert f"Fixture outcome — {outcome}." in path.read_text()
        check_links(path)
    assert manifest["predictions_sha256"]["adversarial"] in page.read_text()
    print(shell, "verified both stages and all six linked attempts", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        first, before = inspect_release(Path(tmp) / "first release")
        second, after = inspect_release(Path(tmp) / "second release")
        assert first == second, "independent image builds differ"
        assert before == after, "prediction content differs across builds"
        for shell in ("sh", "pwsh"):
            rehearse(Path(tmp) / "first release", shell)
