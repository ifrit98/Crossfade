"""Integration check for two independent producer builds on a Linux Docker host."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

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


def stage(transfer: Path) -> str:
    # Retire the producer workspaces before either launcher runs.
    with TemporaryDirectory() as tmp:
        release = Path(tmp) / "first release"
        first, before = inspect_release(release)
        second, after = inspect_release(Path(tmp) / "second release")
        assert first == second, "independent image builds differ"
        assert before == after, "prediction content differs across builds"
        qualifier = Path(PRODUCER).with_name("qualify.py")
        return subprocess.check_output(
            [sys.executable, "-I", qualifier, "prepare", release, transfer], text=True
        ).strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage", type=Path, help="prepare a fresh directory for separate consumers"
    )
    args = parser.parse_args()
    if args.stage:
        args.stage.mkdir()
        expected = stage(args.stage / "transfer")
        (args.stage / "expected.txt").write_text(expected + "\n")
    else:
        with TemporaryDirectory() as tmp:
            transfer = Path(tmp) / "transfer"
            expected = stage(transfer)
            for shell in ("sh", "pwsh"):
                subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        transfer / "control/qualify.py",
                        "run",
                        Path(tmp) / f"{shell} review é",
                        "--shell",
                        shell,
                        "--expected",
                        expected,
                    ],
                    check=True,
                )
