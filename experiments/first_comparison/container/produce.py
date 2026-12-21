"""Build the committed Linux runtime and seal both synthetic bundles with Python and Docker."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tarfile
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


def build_image(directory: Path, revision: str) -> dict:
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


def verify_archive(archive: Path, manifest: dict) -> None:
    """Check both image indexes and exported bytes before consulting Docker's cache."""
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != manifest["image_archive_sha256"]:
            raise ValueError("image archive checksum differs")

    with tarfile.open(archive, "r:") as tar:
        members = {member.name: member for member in tar}
        if len(members) != len(tar.getmembers()):
            raise ValueError("duplicate image archive entry")

        def read(name: str):
            if name not in members or not members[name].isfile():
                raise ValueError(f"missing image file: {name}")
            return tar.extractfile(members[name])

        def read_json(name: str):
            with read(name) as stream:
                return json.load(stream)

        def check_blob(digest: str) -> str:
            if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
                raise ValueError("invalid image digest")
            expected = digest.removeprefix("sha256:")
            name = f"blobs/sha256/{expected}"
            with read(name) as blob:
                if hashlib.file_digest(blob, "sha256").hexdigest() != expected:
                    raise ValueError(f"image blob checksum differs: {name}")
            return name

        # BuildKit's single-platform Docker export has OCI and Docker-compatible indexes.
        (entry,) = read_json("index.json")["manifests"]
        if entry["digest"] != manifest["image_digest"]:
            raise ValueError("archive image digest differs from build metadata")
        image = read_json(check_blob(entry["digest"]))
        if image["config"]["digest"] != manifest["image_id"]:
            raise ValueError("archive image ID differs from build metadata")
        config = check_blob(manifest["image_id"])
        layers = [check_blob(layer["digest"]) for layer in image["layers"]]
        (docker,) = read_json("manifest.json")
        if docker["Config"] != config or docker["Layers"] != layers:
            raise ValueError("Docker and OCI image indexes disagree")


def load_image(archive: Path, manifest: dict) -> None:
    verify_archive(archive, manifest)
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
    if output("git", "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("commit staged and unstaged changes before building")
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
