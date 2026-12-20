"""Build the committed Linux runtime and seal both synthetic bundles with Python and Docker."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = "experiments/first_comparison"
PLATFORM = "linux/amd64"
# Multi-architecture BuildKit index. The builder itself runs on the host architecture.
BUILDKIT = "moby/buildkit@sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c"
CONTEXT = (
    ".python-version",
    "pyproject.toml",
    "uv.lock",
    "crossfade/*.py",
    "packs/__init__.py",
    "packs/profile_fixture/*.py",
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
        )
    ),
)


def output(*args: str) -> str:
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def build_image(directory: Path, revision: str) -> dict:
    # Never send a local checkout, credentials, evaluation keys or private files to BuildKit.
    context = subprocess.check_output(["git", "archive", revision, "--", *CONTEXT], cwd=ROOT)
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
                PLATFORM,
                "--file",
                f"{FIXTURE}/container/Dockerfile",
                "--build-arg",
                f"REVISION={revision}",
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
        "platform": PLATFORM,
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


def load_image(archive: Path, manifest: dict) -> None:
    for field in ("image_digest", "image_id"):
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", manifest[field]):
            raise ValueError(f"invalid {field}")
    subprocess.run(["docker", "image", "load", "--input", archive], check=True)
    (image,) = json.loads(output("docker", "image", "inspect", manifest["image_id"]))
    if (
        image["Id"] != manifest["image_id"]
        or f"{image['Os']}/{image['Architecture']}" != PLATFORM
        or image["Config"]["Labels"]["org.opencontainers.image.revision"] != manifest["revision"]
    ):
        raise ValueError("loaded image does not match build metadata")


def run_stage(build: dict, directory: Path, stage: str) -> None:
    mounts = ["--mount", f"type=bind,src={directory},dst=/work"]
    if stage == "verify":
        # A fresh process sees only the bundles and separately retained evidence.
        mounts = []
        for name in ("bundles", "retained"):
            mounts.extend(
                ["--mount", f"type=bind,src={directory / name},dst=/work/{name},readonly"]
            )
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--platform",
            PLATFORM,
            "--network=none",
            "--read-only",
            "--tmpfs",
            "/tmp",
            "--cap-drop=ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            f"{os.getuid()}:{os.getgid()}",
            *mounts,
            build["image_id"],
            "experiments.first_comparison.container.seal",
            stage,
            json.dumps(build),
        ],
        check=True,
    )


def produce(destination: Path) -> None:
    target = destination.absolute()
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    if ROOT in target.resolve().parents:
        raise ValueError("choose an output directory outside the checkout")
    revision = output("git", "rev-parse", "HEAD")
    subprocess.run(["git", "diff", "--exit-code", "--stat", revision, "--"], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        build = Path(tmp)
        manifest = build_image(build, revision)
        load_image(build / "image.tar", manifest)
        release = build / "release"
        release.mkdir()
        run_stage(manifest, release, "produce")
        run_stage(manifest, release, "verify")
        (build / "image.tar").rename(release / "image.tar")
        target.mkdir()
        release.rename(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new directory outside the checkout")
    args = parser.parse_args()
    produce(args.out)
    print(f"Verified both bundles. Keep {args.out / 'retained'} separately.")
