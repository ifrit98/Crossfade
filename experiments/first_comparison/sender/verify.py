"""Check a paired synthetic reply against sender evidence without opening the review notes."""

import argparse
import re
import sys
from pathlib import Path

from experiments.first_comparison.container import host, qualify

ROLES = {"A", "B", "counterexample"}
NOTES = "review-record.md"
REPORTS = {name: f"{name}-verification.json" for name in qualify.EXAMPLES}
PREDICTIONS = {name: f"{name}/predictions.json" for name in qualify.EXAMPLES}


class _EvidencePath(argparse.Action):
    """Reject a second selection or an empty shell variable before resolving any paths."""

    def __call__(self, parser, namespace, values, option_string=None):
        if not values or getattr(namespace, self.dest) is not None:
            parser.error(f"supply {option_string} once with a nonempty path")
        setattr(namespace, self.dest, Path(values))


def native_seals(path: Path) -> dict[str, str]:
    """Accept exactly the two named entries. Never use paths supplied by the checksum file."""
    seals = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (default|adversarial)/predictions\.json", line)
        if not match or match[2] in seals:
            raise ValueError("unexpected checksum entry")
        seals[match[2]] = match[1]
    if seals.keys() != REPORTS.keys():
        raise ValueError("missing checksum entry")
    return seals


def read_check(path: Path) -> dict:
    check = qualify.read_json(path)
    if not isinstance(check, dict) or check.keys() != {"verified", "prediction_sha256", "attempts"}:
        raise ValueError("unexpected verification fields")
    attempts = check["attempts"]
    if not isinstance(attempts, dict) or attempts.keys() != ROLES:
        raise ValueError("unexpected roles")
    for ids in attempts.values():
        if not isinstance(ids, dict) or ids.keys() != {"original", "replayed"}:
            raise ValueError("unexpected attempt fields")
        if not re.fullmatch("run_[0-9a-f]{32}", ids["original"]):
            raise ValueError("invalid original ID")
    return check


def check_inputs(reply: Path, bundles: Path, checksums: Path | None, retained: Path | None) -> None:
    qualify.check_tree(reply, (NOTES, *REPORTS.values()), exact=True)
    qualify.check_tree(bundles, tuple(PREDICTIONS.values()), exact=False)
    inputs = [reply / file for file in REPORTS.values()]
    inputs.extend(bundles / file for file in PREDICTIONS.values())
    if retained is not None:
        names = ("retained-sha256.txt", "runtime.json")
        qualify.check_tree(retained, names, exact=True)
        inputs.extend(retained / file for file in names)
    elif checksums is not None:
        qualify.check_tree(checksums.parent, (checksums.name,), exact=False)
        inputs.append(checksums)
    if any(path.samefile(reply / NOTES) for path in inputs):
        raise ValueError("notes cannot be evidence")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--reply", action=_EvidencePath, required=True, help="three returned files")
    parser.add_argument(
        "--bundles",
        action=_EvidencePath,
        required=True,
        help="sender's default and adversarial parent",
    )
    evidence = parser.add_mutually_exclusive_group(required=True)
    evidence.add_argument(
        "--checksums", action=_EvidencePath, help="native ZIP's independently kept checksum list"
    )
    evidence.add_argument(
        "--retained", action=_EvidencePath, help="container release's retained directory"
    )
    args, unexpected = parser.parse_known_args(argv)
    if unexpected:
        parser.error("unexpected arguments (quote paths that contain spaces)")

    # Report the stage only. Parser exceptions can contain private paths and arbitrary reply text.
    problem = "Check the three reply files, saved bundles and independent evidence paths."
    try:
        check_inputs(args.reply, args.bundles, args.checksums, args.retained)
        files = {name: args.bundles / file for name, file in PREDICTIONS.items()}
        if args.retained is None:
            problem = "Check the two entries in the independently retained checksum list."
            manifest = {"predictions_sha256": native_seals(args.checksums)}
        else:
            problem = "Check the retained container manifest and checksum list."
            manifest = qualify.read_json(args.retained / "runtime.json")
            if not isinstance(manifest["predictions_sha256"], dict):
                raise ValueError("expected named prediction digests")
            host.checked_manifest(args.retained)

        checks = {}
        for name, file in files.items():
            problem = f"Check the saved {name} predictions against the retained release."
            bundle = qualify.read_json(file)
            predictions = bundle["predictions"]
            if not isinstance(predictions, dict) or predictions.keys() != ROLES:
                raise ValueError("unexpected sealed roles")
            if args.retained is not None and (
                bundle["software"] != manifest["software"]
                or any(p["run"]["code_rev"] != manifest["revision"] for p in predictions.values())
            ):
                raise ValueError("different runtime")
            problem = f"Check the fields in {REPORTS[name]}."
            checks[name] = read_check(args.reply / REPORTS[name])

        problem = "Check both digests, verification flags and all six original and replay IDs."
        qualify.check_attempts(checks, files, manifest, set())
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print(f"Reply check failed. {problem}", file=sys.stderr)
        return 1
    source = "Container manifest and checksums" if args.retained else "Native checksums"
    print(f"{source} match both predictions and six replay links. Review the notes separately.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
