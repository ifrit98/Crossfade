"""Operator-only qualification of a single synthetic release on independent hosts."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import unquote

EXAMPLES = ("default", "adversarial")
IMAGE_FIELDS = ("revision", "image_digest", "image_id", "image_archive_sha256")
PACKET = (
    "image.tar",
    *(
        f"bundles/{name}/{file}"
        for name in EXAMPLES
        for file in ("predictions.json", "predictions.sha256")
    ),
)
CONTROL = (
    "launchers/host.py",
    "launchers/review.ps1",
    "launchers/review.sh",
    "launchers/REVIEW.md",
    "retained/runtime.json",
    "retained/retained-sha256.txt",
    "evaluation/synthetic.yaml",
    "evaluation/adversarial.yaml",
)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def digest(file: Path) -> str:
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def copy_files(source: Path, target: Path, paths: tuple[str, ...]) -> None:
    for name in paths:
        file = target / name
        file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, file)


def identity(transfer: Path) -> str:
    """Use fixed POSIX names and raw bytes including the launchers and control files."""
    hashes = {}
    for group, files in (("packet", PACKET), ("control", (*CONTROL, "qualify.py"))):
        folder = transfer / group
        require(folder.is_dir() and not folder.is_symlink(), f"missing or linked {group}")
        for path in folder.rglob("*"):
            require(not path.is_symlink(), f"linked file in {group}")
            if not path.is_dir():
                name = path.relative_to(folder).as_posix()
                require(name in files and path.is_file(), f"unexpected {group} file: {name}")
        for name in files:
            hashes[f"{group}/{name}"] = digest(folder / name)
    return hashlib.sha256(
        json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def prepare(release: Path, transfer: Path) -> str:
    transfer.mkdir()
    copy_files(release, transfer / "packet", PACKET)
    copy_files(release, transfer / "control", CONTROL)
    shutil.copyfile(__file__, transfer / "control/qualify.py")
    return identity(transfer)


def check_links(path: Path) -> None:
    links = re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8"))
    require(bool(links), f"missing evidence links in {path.name}")
    for link in links:
        relative = Path(unquote(link))
        target = (path.parent / relative).resolve()
        require(
            not relative.is_absolute()
            and target.is_relative_to(path.parent.resolve())
            and target.exists(),
            f"invalid evidence link in {path.name}",
        )


def check_attempts(check: dict, original: Path, seal: str, seen: set[str]) -> None:
    require(digest(original) == seal, "saved predictions differ")
    predictions = json.loads(original.read_bytes())["predictions"]
    require(check["verified"] is True and check["prediction_sha256"] == seal, "unverified")
    require(set(check["attempts"]) == {"A", "B", "counterexample"}, "missing role")
    for role, ids in check["attempts"].items():
        replay = ids["replayed"]
        require(
            ids["original"] == predictions[role]["run"]["run_id"]
            and replay != ids["original"]
            and re.fullmatch("run_[0-9a-f]{32}", replay) is not None,
            "attempt mismatch",
        )
        require(replay not in seen, "repeated replay attempt")
        seen.add(replay)


def check_blind(review: Path, manifest: dict) -> dict:
    reply = review / "reply"
    require(
        {p.name for p in reply.iterdir()}
        == {"review-record.md", "default-verification.json", "adversarial-verification.json"},
        "expected the three reply files",
    )
    require(json.loads((review / "runtime.json").read_bytes()) == manifest, "runtime differs")
    require(
        manifest["image_id"] in (reply / "review-record.md").read_text(encoding="utf-8"),
        "runtime receipt missing",
    )
    require(not (review / "adversarial/walkthrough.html").exists(), "early walkthrough")
    checks = {}
    replayed = set()
    for name in EXAMPLES:
        folder = review / name
        blind = folder / "blind.md"
        check_links(blind)
        require(
            "No evaluation file supplied" in blind.read_text(encoding="utf-8")
            and not (folder / "comparison.md").exists(),
            "expected a blind report",
        )
        original = folder / "bundle/predictions.json"
        seal = manifest["predictions_sha256"][name]
        check = json.loads((reply / f"{name}-verification.json").read_bytes())
        check_attempts(check, original, seal, replayed)
        checks[name] = check
    return checks


def rehearse(transfer: Path, root: Path, shell: str, manifest: dict) -> dict:
    control = transfer / "control"
    copy_files(transfer / "packet", root / "packet", PACKET)
    for name in ("launchers", "retained"):
        shutil.copytree(control / name, root / name)
    command = (
        ["sh", "launchers/review.sh"]
        if shell == "sh"
        else ["pwsh", "-NoProfile", "-File", "launchers/review.ps1"]
    )
    subprocess.run([*command, "replay"], cwd=root, check=True)
    review = root / "review"
    checks = check_blind(review, manifest)
    reply = review / "reply"
    notes = reply / "review-record.md"
    with notes.open("ab") as stream:
        stream.write(b"Automated qualification only. No human reading.\r\n")
    saved = {p.name: p.read_bytes() for p in reply.iterdir()}
    shutil.copytree(control / "evaluation", root / "evaluation")
    subprocess.run([*command, "evaluate"], cwd=root, check=True)
    require(saved == {p.name: p.read_bytes() for p in reply.iterdir()}, "reply changed")
    for name, outcome in (
        ("default", "supported for these cases"),
        ("adversarial", "inconclusive"),
    ):
        path = review / name / "comparison.md"
        require(
            f"Fixture outcome — {outcome}." in path.read_text(encoding="utf-8"),
            f"{name}: unexpected outcome",
        )
        check_links(path)
    page = review / "adversarial/walkthrough.html"
    require(
        manifest["predictions_sha256"]["adversarial"] in page.read_text(encoding="utf-8"),
        "walkthrough seal differs",
    )
    return checks


def qualify(transfer: Path, root: Path, expected: str, shell: str) -> dict:
    require(identity(transfer) == expected, "transfer differs from the producer digest")
    manifest = json.loads((transfer / "control/retained/runtime.json").read_bytes())
    root.mkdir()
    checks = rehearse(transfer, root, shell, manifest)
    result = {
        "transfer_sha256": expected,
        "host": {
            "system": platform.system(),
            "machine": platform.machine(),
            "release": platform.release(),
            "python": platform.python_version(),
            "shell": shell,
        },
        **{field: manifest[field] for field in IMAGE_FIELDS},
        "verifications": checks,
    }
    (root / "qualification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def compare(transfer: Path, expected: str, receipts: list[Path]) -> list[dict]:
    require(identity(transfer) == expected, "transfer differs from the producer digest")
    manifest = json.loads((transfer / "control/retained/runtime.json").read_bytes())
    seen = set()
    hosts = []
    for path in receipts:
        receipt = json.loads(path.read_bytes())
        require(receipt["transfer_sha256"] == expected, "different transfer")
        require(all(receipt[k] == manifest[k] for k in IMAGE_FIELDS), "different runtime")
        checks = receipt["verifications"]
        require(set(checks) == set(EXAMPLES), "expected both examples")
        for name in EXAMPLES:
            original = transfer / "packet/bundles" / name / "predictions.json"
            check_attempts(checks[name], original, manifest["predictions_sha256"][name], seen)
        hosts.append(receipt["host"])
    return hosts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stage = commands.add_parser("prepare")
    stage.add_argument("release", type=Path)
    stage.add_argument("transfer", type=Path)
    consume = commands.add_parser("run")
    consume.add_argument("out", type=Path)
    consume.add_argument("--expected", required=True)
    consume.add_argument("--shell", choices=("sh", "pwsh"), required=True)
    check = commands.add_parser("compare")
    check.add_argument("--expected", required=True)
    check.add_argument("receipts", type=Path, nargs="+")
    args = parser.parse_args()
    transfer = Path(__file__).resolve().parents[1]
    if args.command == "prepare":
        print(prepare(args.release, args.transfer))
    elif args.command == "compare":
        print(json.dumps(compare(transfer, args.expected, args.receipts), indent=2))
    else:
        result = qualify(transfer, args.out.resolve(), args.expected, args.shell)
        print(
            args.shell,
            "verified both stages and all six linked attempts",
            result["transfer_sha256"],
        )
