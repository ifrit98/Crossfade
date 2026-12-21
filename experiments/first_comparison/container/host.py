"""Trusted, stdlib-only Docker entry point. Also used by the Linux producer."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import NamedTuple

PLATFORM = "linux/amd64"
EXAMPLES = ("default", "adversarial")
BUILD_FIELDS = (
    "schema_version",
    "platform",
    "revision",
    "uv_lock_sha256",
    "image_digest",
    "image_id",
    "image_archive_sha256",
)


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


def local_docker() -> list[str]:
    """Do not send an archive or host bind paths to a selected remote engine."""
    endpoint = subprocess.check_output(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], text=True
    ).strip()
    if not endpoint.startswith(("unix:///", "npipe:////./pipe/")):
        raise ValueError("select a local Docker socket or named pipe")
    return ["docker", "--host", endpoint]


class LoadedImage(NamedTuple):
    docker: list[str]
    reference: str
    build: dict


def load_image(archive: Path, manifest: dict) -> LoadedImage:
    verify_archive(archive, manifest)
    docker = local_docker()
    # The untagged export loads by config ID on classic Docker and by manifest
    # digest on Desktop. Probing the cache for either could select a stale image.
    loaded = subprocess.check_output([*docker, "image", "load", "--input", archive], text=True)
    match = re.fullmatch(r"Loaded image ID: (sha256:[0-9a-f]{64})", loaded.strip())
    if not match or match[1] not in (manifest["image_id"], manifest["image_digest"]):
        raise ValueError("expected one untagged loaded image matching the verified archive")
    reference = match[1]
    (image,) = json.loads(subprocess.check_output([*docker, "image", "inspect", reference]))
    descriptor = image.get("Descriptor")
    if reference == manifest["image_digest"] or descriptor is not None:
        if (
            not isinstance(descriptor, dict)
            or descriptor.get("digest") != manifest["image_digest"]
            or descriptor.get("mediaType") != "application/vnd.oci.image.manifest.v1+json"
        ):
            raise ValueError("loaded image descriptor does not match the verified manifest")
    if (
        image["Id"] != reference
        or f"{image['Os']}/{image['Architecture']}" != PLATFORM
        or image["Config"]["Labels"]["org.opencontainers.image.revision"] != manifest["revision"]
    ):
        raise ValueError("loaded image does not match build metadata")
    print(f"Verified Docker image {reference}", flush=True)
    return LoadedImage(docker, reference, manifest)


def run_container(
    image: LoadedImage,
    module: str,
    stage: str,
    inputs: dict[str, Path],
    output: tuple[str, Path] | None,
) -> None:
    # Docker Desktop maps bind permissions. Keep the image's non-root user on Windows.
    args = [
        *image.docker,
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
    ]
    if os.name == "posix" and os.getuid() != 0:
        args.extend(["--user", f"{os.getuid()}:{os.getgid()}"])
    for dest, path in inputs.items():
        args.extend(["--mount", f"type=bind,src={path},dst={dest},readonly"])
    if output:
        dest, path = output
        args.extend(["--mount", f"type=bind,src={path},dst={dest}"])
    subprocess.run(
        [
            *args,
            image.reference,
            f"experiments.first_comparison.container.{module}",
            stage,
            json.dumps(image.build),
        ],
        check=True,
    )


def unique_fields(pairs: list[tuple]) -> dict:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate field in retained runtime manifest")
    return data


def checked_manifest(retained: Path) -> dict:
    manifest = json.loads((retained / "runtime.json").read_bytes(), object_pairs_hook=unique_fields)
    if (
        set(manifest) != {*BUILD_FIELDS, "software", "predictions_sha256"}
        or type(manifest["schema_version"]) is not int
        or manifest["schema_version"] != 1
        or manifest["platform"] != PLATFORM
        or not re.fullmatch("[0-9a-f]{40}", manifest["revision"])
        or not isinstance(manifest["software"], dict)
        or set(manifest["predictions_sha256"]) != set(EXAMPLES)
    ):
        raise ValueError("invalid retained runtime manifest")
    for key in ("image_digest", "image_id"):
        if not re.fullmatch("sha256:[0-9a-f]{64}", manifest[key]):
            raise ValueError(f"invalid {key}")
    seals = manifest["predictions_sha256"]
    for digest in (manifest["uv_lock_sha256"], manifest["image_archive_sha256"], *seals.values()):
        if not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("invalid retained digest")
    expected = "".join(f"{seals[name]}  {name}/predictions.json\n" for name in EXAMPLES)
    if (retained / "retained-sha256.txt").read_text(encoding="utf-8") != expected:
        raise ValueError("missing, repeated or different retained prediction checksum")
    return {field: manifest[field] for field in BUILD_FIELDS}


def review(root: Path, stage: str) -> None:
    packet, retained, review = root / "packet", root / "retained", root / "review"
    if any(char in str(root) for char in ',"\n\r'):
        raise ValueError("choose a directory without commas, quotes or line breaks for Docker")
    if packet.is_symlink() or (packet / "image.tar").is_symlink() or review.is_symlink():
        raise ValueError("refusing a linked packet or review directory")
    if stage == "replay":
        if review.exists():
            raise FileExistsError("review already exists. Preserve it and use a fresh folder.")
    elif stage != "evaluate" or not (review / "runtime.json").is_file():
        raise ValueError("complete replay first")
    inputs = {"/work/bundles": packet / "bundles", "/work/retained": retained}
    if stage == "evaluate":
        inputs["/app/experiments/first_comparison/evaluation"] = root / "evaluation"
    for path in inputs.values():
        if not path.is_dir() or path.is_symlink():
            raise ValueError(f"missing or linked input directory: {path.name}")
    if {p.name for p in retained.iterdir()} != {"runtime.json", "retained-sha256.txt"}:
        raise ValueError("retained must contain only runtime.json and retained-sha256.txt")
    # Keep host links from resolving differently under a container mount.
    for folder in [*inputs.values(), review]:
        if any(path.is_symlink() for path in folder.rglob("*")):
            raise ValueError(f"unexpected symbolic link in {folder.name}")
    build = checked_manifest(retained)
    image = load_image(packet / "image.tar", build)
    if stage == "replay":
        review.mkdir()
    run_container(image, "review", stage, inputs, ("/work/review", review))


if __name__ == "__main__":
    if not hasattr(hashlib, "file_digest"):
        sys.exit("Install an approved Python 3.11 or newer.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("replay", "evaluate"))
    args = parser.parse_args()
    try:
        review(Path(__file__).resolve().parents[1], args.stage)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        tarfile.TarError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit(f"Review stopped. Preserve the folder and first error. {exc}")
