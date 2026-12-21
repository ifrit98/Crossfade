"""Operator-only qualification of a single synthetic release on independent hosts."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import stat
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
TRANSFER = (
    *(f"packet/{name}" for name in PACKET),
    *(f"control/{name}" for name in CONTROL),
    "control/qualify.py",
)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def digest(file: Path) -> str:
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(file: Path) -> dict:
    def unique(pairs: list[tuple]) -> dict:
        data = dict(pairs)
        require(len(data) == len(pairs), f"duplicate field in {file.name}")
        return data

    return json.loads(file.read_bytes(), object_pairs_hook=unique)


def check_tree(root: Path, names: tuple[str, ...], *, exact: bool) -> None:
    """Reject links, including directory redirects, before copying or hashing any input."""
    files = {root / name for name in names}
    directories = {root / parent for name in names for parent in Path(name).parents}
    for path in sorted(directories | files):
        info = path.lstat()
        attributes = getattr(info, "st_file_attributes", 0)
        require(
            not stat.S_ISLNK(info.st_mode) and not attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f"linked input: {path.name}",
        )
        check = stat.S_ISDIR if path in directories else stat.S_ISREG
        require(check(info.st_mode), f"unexpected file type: {path.name}")
    if exact:
        actual = {child for folder in directories for child in folder.iterdir()}
        require(actual == files | (directories - {root}), "unexpected transfer contents")


def copy_files(source: Path, target: Path, paths: tuple[str, ...]) -> None:
    for name in paths:
        file = target / name
        file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, file)


def identity(transfer: Path) -> str:
    """Use fixed POSIX names and raw bytes including the launchers and control files."""
    check_tree(transfer, TRANSFER, exact=True)
    hashes = {name: digest(transfer / name) for name in TRANSFER}
    return hashlib.sha256(
        json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def prepare(release: Path, transfer: Path) -> str:
    check_tree(release, PACKET + CONTROL, exact=False)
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


def check_attempts(checks: dict, files: dict[str, Path], manifest: dict, seen: set[str]) -> None:
    require(set(checks) == set(EXAMPLES), "expected both examples")
    originals = set()
    for name in EXAMPLES:
        check = checks[name]
        seal = manifest["predictions_sha256"][name]
        require(digest(files[name]) == seal, "saved predictions differ")
        predictions = read_json(files[name])["predictions"]
        require(check["verified"] is True and check["prediction_sha256"] == seal, "unverified")
        require(set(check["attempts"]) == {"A", "B", "counterexample"}, "missing role")
        for role, ids in check["attempts"].items():
            replay = ids["replayed"]
            require(
                ids["original"] == predictions[role]["run"]["run_id"]
                and re.fullmatch("run_[0-9a-f]{32}", replay) is not None,
                "attempt mismatch",
            )
            originals.add(ids["original"])
            require(replay not in seen, "repeated replay attempt")
            seen.add(replay)
    require(len(originals) == 6 and originals.isdisjoint(seen), "expected six fresh replay IDs")


def check_blind(review: Path, manifest: dict) -> dict:
    reply = review / "reply"
    require(
        {p.name for p in reply.iterdir()}
        == {"review-record.md", "default-verification.json", "adversarial-verification.json"},
        "expected the three reply files",
    )
    require(read_json(review / "runtime.json") == manifest, "runtime differs")
    notes = (reply / "review-record.md").read_text(encoding="utf-8")
    require(
        manifest["image_id"] in notes and manifest["image_digest"] in notes,
        "runtime receipt missing",
    )
    require(not (review / "adversarial/walkthrough.html").exists(), "early walkthrough")
    checks = {}
    files = {}
    for name in EXAMPLES:
        folder = review / name
        blind = folder / "blind.md"
        check_links(blind)
        require(
            "No evaluation file supplied" in blind.read_text(encoding="utf-8")
            and not (folder / "comparison.md").exists(),
            "expected a blind report",
        )
        files[name] = folder / "bundle/predictions.json"
        checks[name] = read_json(reply / f"{name}-verification.json")
    check_attempts(checks, files, manifest, set())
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


def check_host(host: dict) -> None:
    require(
        isinstance(host, dict)
        and set(host) == {"system", "machine", "release", "python", "shell"}
        and all(isinstance(value, str) and value.strip() for value in host.values())
        and host["shell"] in ("sh", "pwsh"),
        "invalid host metadata",
    )


def qualify(transfer: Path, root: Path, expected: str, shell: str) -> dict:
    require(not root.resolve().is_relative_to(transfer.resolve()), "choose output outside transfer")
    require(identity(transfer) == expected, "transfer differs from the producer digest")
    manifest = read_json(transfer / "control/retained/runtime.json")
    host = {
        "system": platform.system(),
        "machine": platform.machine(),
        "release": platform.release(),
        "python": platform.python_version(),
        "shell": shell,
    }
    check_host(host)
    root.mkdir()
    checks = rehearse(transfer, root, shell, manifest)
    result = {
        "transfer_sha256": expected,
        "host": host,
        **{field: manifest[field] for field in IMAGE_FIELDS},
        "verifications": checks,
    }
    (root / "qualification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def compare(
    transfer: Path, expected: str, receipts: list[Path], *, linux_macos: bool = False
) -> list[dict]:
    require(identity(transfer) == expected, "transfer differs from the producer digest")
    manifest = read_json(transfer / "control/retained/runtime.json")
    files = {name: transfer / "packet/bundles" / name / "predictions.json" for name in EXAMPLES}
    seen = set()
    hosts = []
    for path in receipts:
        receipt = read_json(path)
        require(receipt["transfer_sha256"] == expected, "different transfer")
        require(all(receipt[k] == manifest[k] for k in IMAGE_FIELDS), "different runtime")
        host = receipt.get("host")
        check_host(host)
        check_attempts(receipt["verifications"], files, manifest, seen)
        hosts.append(host)
    if linux_macos:
        require(
            sorted((h["system"], h["machine"]) for h in hosts)
            == [("Darwin", "arm64"), ("Linux", "x86_64")],
            "expected one Linux x64 and one Apple silicon macOS receipt",
        )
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
    check.add_argument("--linux-macos", action="store_true", help="require both target hosts")
    check.add_argument("receipts", type=Path, nargs="+")
    args = parser.parse_args()
    transfer = Path(__file__).resolve().parents[1]
    if args.command == "prepare":
        print(prepare(args.release, args.transfer))
    elif args.command == "compare":
        hosts = compare(transfer, args.expected, args.receipts, linux_macos=args.linux_macos)
        print(json.dumps(hosts, indent=2))
    else:
        result = qualify(transfer, args.out.absolute(), args.expected, args.shell)
        print(
            args.shell,
            "verified both stages and all six linked attempts",
            result["transfer_sha256"],
        )
