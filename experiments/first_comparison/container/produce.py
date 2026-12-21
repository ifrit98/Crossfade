"""Build the committed Linux runtime and seal both synthetic bundles with Python and Docker."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

if __package__:
    from . import host
else:
    import host

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = "experiments/first_comparison"
# Multi-architecture BuildKit index. The builder itself runs on the host architecture.
BUILDKIT = "moby/buildkit@sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c"
CONTEXT = (
    ".python-version",
    "pyproject.toml",
    "uv.lock",
    ":(glob)crossfade/*.py",
    "packs/__init__.py",
    ":(glob)packs/profile_fixture/*.py",
    "tasks/profile.weighted_rms_width.v0.1.yaml",
    *(
        f"{FIXTURE}/{name}"
        for name in (
            "run.py",
            "report.py",
            "reproduce.py",
            "ingest.py",
            "charter.yaml",
            "cases.yaml",
            "adversarial/cases.yaml",
            "container/Dockerfile",
            "container/seal.py",
            "container/review.py",
            "reviewer/review-record.md",
            "adversarial/illustrate.py",
            "adversarial/walkthrough.html",
        )
    ),
)


def output(*args: str) -> str:
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def source_archive(revision: str) -> bytes:
    """Export the allowlist with fixed line endings and modes, independent of local Git settings."""
    return subprocess.check_output(
        [
            "git",
            "-c",
            "core.autocrlf=false",
            "-c",
            "tar.umask=0002",
            "archive",
            revision,
            "--",
            *CONTEXT,
        ],
        cwd=ROOT,
    )


def committed(revision: str, relative: str) -> bytes:
    return subprocess.check_output(["git", "show", f"{revision}:{FIXTURE}/{relative}"], cwd=ROOT)


def build_image(directory: Path, revision: str, evaluation: dict[str, bytes]) -> dict:
    hashes = {key: hashlib.sha256(data).hexdigest() for key, data in evaluation.items()}
    context = source_archive(revision)
    timestamp = output("git", "show", "-s", "--format=%ct", revision)
    builder = output(
        "docker",
        "buildx",
        "create",
        "--driver",
        "docker-container",
        "--driver-opt",
        f"image={BUILDKIT}",
    )
    try:
        subprocess.run(
            [
                "docker",
                "buildx",
                "build",
                "--builder",
                builder,
                "--platform",
                host.PLATFORM,
                "--file",
                f"{FIXTURE}/container/Dockerfile",
                "--build-arg",
                f"REVISION={revision}",
                "--build-arg",
                f"EVALUATION_SHA256={json.dumps(hashes, sort_keys=True)}",
                "--build-arg",
                f"SOURCE_DATE_EPOCH={timestamp}",
                "--provenance=false",
                "--sbom=false",
                "--metadata-file",
                "build.json",
                "--output",
                "type=docker,dest=image.tar,rewrite-timestamp=true",
                "-",
            ],
            input=context,
            cwd=directory,
            check=True,
        )
    finally:
        subprocess.run(["docker", "buildx", "rm", builder], check=True)
    metadata = json.loads((directory / "build.json").read_bytes())
    manifest = {
        "schema_version": 1,
        "platform": host.PLATFORM,
        "revision": revision,
        "uv_lock_sha256": hashlib.sha256(
            subprocess.check_output(["git", "show", f"{revision}:uv.lock"], cwd=ROOT)
        ).hexdigest(),
        "image_digest": metadata["containerimage.digest"],
        "image_id": metadata["containerimage.config.digest"],
    }
    with (directory / "image.tar").open("rb") as image:
        manifest["image_archive_sha256"] = hashlib.file_digest(image, "sha256").hexdigest()
    return manifest


def run_stage(image: host.LoadedImage, directory: Path, stage: str) -> None:
    if stage == "verify":
        inputs = {f"/work/{name}": directory / name for name in ("bundles", "retained")}
        host.run_container(image, "seal", stage, inputs, None)
    else:
        host.run_container(image, "seal", stage, {}, ("/work", directory))


def produce(destination: Path) -> None:
    target = destination.absolute()
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    if ROOT in target.resolve().parents:
        raise ValueError("choose an output directory outside the checkout")
    revision = output("git", "rev-parse", "HEAD")
    if output("git", "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("commit staged and unstaged changes before building")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        build = Path(tmp)
        evaluation = {
            name: committed(revision, f"evaluation/{name}")
            for name in ("synthetic.yaml", "adversarial.yaml")
        }
        manifest = build_image(build, revision, evaluation)
        image = host.load_image(build / "image.tar", manifest)
        release = build / "release"
        release.mkdir()
        run_stage(image, release, "produce")
        run_stage(image, release, "verify")
        # Neither the builder nor the replay workers receive the reference bytes.
        (release / "evaluation").mkdir()
        for name, data in evaluation.items():
            (release / "evaluation" / name).write_bytes(data)
        (release / "launchers").mkdir()
        for name in ("host.py", "review.sh", "review.ps1", "REVIEW.md"):
            (release / "launchers" / name).write_bytes(committed(revision, f"container/{name}"))
        (build / "image.tar").rename(release / "image.tar")
        target.mkdir()
        release.rename(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new directory outside the checkout")
    args = parser.parse_args()
    produce(args.out)
    print(f"Verified both bundles. Keep {args.out / 'retained'} separately.")
