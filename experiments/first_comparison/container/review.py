"""Persistent, two-command synthetic review inside the fixed Linux image."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from experiments.first_comparison import report, reproduce, run
from experiments.first_comparison.adversarial import illustrate
from experiments.first_comparison.container import seal

KEYS = {"default": "synthetic.yaml", "adversarial": "adversarial.yaml"}
EVALUATION = run.HERE / "evaluation"
HASHES = Path(__file__).with_name("evaluation-sha256.json")


def write_new(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8") as out:
        out.write(text)


def replay(work: Path, build: dict) -> None:
    root = work / "review"
    if EVALUATION.exists() or any(root.iterdir()):
        raise ValueError("replay needs an empty review directory and no evaluation mount")
    seals = seal.preflight(work, build)
    reply = root / "reply"
    reply.mkdir()
    template = (
        (run.HERE / "reviewer/review-record.md")
        .read_text()
        .replace("Source commit from `revision.txt`", "Source commit from the runtime record below")
    )
    receipt = (
        f"\n## Verified replay runtime\n\n"
        f"- Platform `{build['platform']}`, CPython `{run.software()['python']}`\n"
        f"- Source `{build['revision']}`\n"
        f"- Image manifest digest `{build['image_digest']}`\n"
        f"- Image configuration digest `{build['image_id']}`\n"
    )
    write_new(reply / "review-record.md", template + receipt)
    for name, digest in seals.items():
        folder = root / name
        bundle, store = folder / "bundle", folder / "replay"
        # Relative report links must still work outside Docker.
        shutil.copytree(work / "bundles" / name, bundle, copy_function=shutil.copyfile)
        reproduce.reproduce(bundle, store, digest)
        write_new(
            folder / "blind.md", report.render(bundle, store, None, base=folder, same_runtime=True)
        )
        shutil.copyfile(store / "verification.json", reply / f"{name}-verification.json")
    # Only a complete replay may resume. Keep partial stores and failures for diagnosis.
    shutil.copyfile(work / "retained/runtime.json", root / "runtime.json")
    print(
        "Both replays verified. Pause and record first impressions in review/reply/review-record.md"
    )


def evaluate(work: Path, build: dict) -> None:
    root = work / "review"
    reply = root / "reply"
    seals = seal.preflight(work, build)
    if (root / "runtime.json").read_bytes() != (work / "retained/runtime.json").read_bytes():
        raise ValueError("review belongs to a different release")
    if not (reply / "review-record.md").is_file():
        raise ValueError("missing review notes")
    page = root / "adversarial/walkthrough.html"
    if page.exists() or any((root / name / "comparison.md").exists() for name in seals):
        raise FileExistsError("evaluation already exists. Preserve the review.")
    # Check both blind reports and their underlying evidence before reading either key.
    for name in seals:
        folder = root / name
        bundle, store = folder / "bundle", folder / "replay"
        for file in ("predictions.json", "predictions.sha256"):
            if (bundle / file).read_bytes() != (work / "bundles" / name / file).read_bytes():
                raise ValueError(f"{name}: saved bundle differs")
        if (store / "verification.json").read_bytes() != (
            reply / f"{name}-verification.json"
        ).read_bytes():
            raise ValueError(f"{name}: verification copy differs")
        if (folder / "blind.md").read_bytes() != report.render(
            bundle, store, None, base=folder, same_runtime=True
        ).encode():
            raise ValueError(f"{name}: blind report differs")

    expected = json.loads(HASHES.read_bytes())
    if {key: run.digest((EVALUATION / key).read_bytes()) for key in KEYS.values()} != expected:
        raise ValueError("evaluation keys differ from the image revision")
    comparisons = {}
    for name, key in KEYS.items():
        folder = root / name
        comparisons[folder] = report.render(
            folder / "bundle", folder / "replay", EVALUATION / key, base=folder, same_runtime=True
        )
    for folder, text in comparisons.items():
        write_new(folder / "comparison.md", text)
    write_new(page, illustrate.render(page.parent))
    print("Evaluation complete. Open review/adversarial/walkthrough.html and finish your reply.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["replay", "evaluate"])
    parser.add_argument("build", type=json.loads)
    args = parser.parse_args()
    (replay if args.stage == "replay" else evaluate)(Path("/work"), args.build)
