"""Reconstruct the synthetic operator transfer on a clean Linux or macOS consumer."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import host, qualify

HERE = Path(__file__).resolve().parent


def record(transfer: Path) -> dict:
    """Return the producer evidence for the channel independent of the packet."""
    expected = qualify.identity(transfer)
    retained = transfer / "control/retained"
    host.checked_manifest(retained)
    return {
        "transfer_sha256": expected,
        "runtime": (retained / "runtime.json").read_bytes().decode(),
        "checksums": (retained / "retained-sha256.txt").read_bytes().decode(),
    }


def restore(packet: Path, trusted: Path, transfer: Path) -> str:
    """Only the five data files come from the packet. Never run code from it."""
    qualify.check_tree(packet, qualify.PACKET, exact=True)
    data = qualify.read_json(trusted)
    qualify.require(
        set(data) == {"transfer_sha256", "runtime", "checksums"}
        and all(isinstance(value, str) for value in data.values()),
        "unexpected producer record",
    )
    expected = data["transfer_sha256"]
    transfer.mkdir()
    qualify.copy_files(packet, transfer / "packet", qualify.PACKET)
    control = transfer / "control"
    retained = control / "retained"
    retained.mkdir(parents=True)
    (retained / "runtime.json").write_bytes(data["runtime"].encode())
    (retained / "retained-sha256.txt").write_bytes(data["checksums"].encode())
    for name in qualify.CONTROL:
        target = control / name
        if target.parent == retained:
            continue
        target.parent.mkdir(exist_ok=True)
        source = HERE / target.name if target.parent.name == "launchers" else HERE.parent / name
        shutil.copyfile(source, target)
    shutil.copyfile(HERE / "qualify.py", control / "qualify.py")
    qualify.require(
        qualify.identity(transfer) == expected, "transfer differs from the producer digest"
    )
    return expected


def run(packet: Path, trusted: Path, workspace: Path) -> None:
    qualify.require(
        not workspace.resolve().is_relative_to(packet.resolve()), "choose output outside packet"
    )
    workspace.mkdir()
    transfer = workspace / "transfer"
    expected = restore(packet, trusted, transfer)
    build = host.checked_manifest(transfer / "control/retained")
    docker = host.local_docker()
    images = subprocess.check_output(
        [*docker, "image", "ls", "--all", "--no-trunc", "--quiet"], text=True
    ).splitlines()
    qualify.require(
        not {build["image_id"], build["image_digest"]}.intersection(images),
        "image already present on this engine, choose a cold consumer",
    )
    version = subprocess.check_output(
        [*docker, "version", "--format", "{{.Server.Version}}"], text=True
    ).strip()
    print(f"Docker {version} · both image IDs absent · transfer {expected}", flush=True)
    # Pin the same local endpoint for both launcher invocations.
    env = dict(os.environ, DOCKER_HOST=docker[-1])
    env.pop("DOCKER_CONTEXT", None)
    subprocess.run(
        [
            sys.executable,
            "-I",
            transfer / "control/qualify.py",
            "run",
            workspace / "consumer",
            "--shell",
            "sh",
            "--expected",
            expected,
        ],
        check=True,
        env=env,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    producer = commands.add_parser("record")
    producer.add_argument("transfer", type=Path)
    consumer = commands.add_parser("run")
    consumer.add_argument("packet", type=Path)
    consumer.add_argument("trusted", type=Path)
    consumer.add_argument("workspace", type=Path)
    args = parser.parse_args()
    if args.command == "record":
        print(json.dumps(record(args.transfer), separators=(",", ":")))
    else:
        run(args.packet, args.trusted, args.workspace)
