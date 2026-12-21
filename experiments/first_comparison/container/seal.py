"""Produce or independently replay the two synthetic fixtures inside the fixed image."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from crossfade.runs import _code_rev
from crossfade.tasks import load as load_task
from experiments.first_comparison import reproduce, run
from experiments.first_comparison.ingest import Cases

ROOT = run.HERE.parents[1]
CASES = {"default": run.HERE / "cases.yaml", "adversarial": run.HERE / "adversarial/cases.yaml"}


def runtime(build: dict) -> dict:
    revision = _code_rev()
    software = run.software()
    if not re.fullmatch("[0-9a-f]{40}", revision) or revision != build["revision"]:
        raise ValueError("source revision differs from the image build")
    if build["uv_lock_sha256"] != run.digest((ROOT / "uv.lock").read_bytes()):
        raise ValueError("lockfile differs from the image build")
    if (
        build["platform"] != "linux/amd64"
        or software["system"] != "Linux"
        or software["machine"] != "x86_64"
        or software["implementation"] != "CPython"
        or software["python"] != (ROOT / ".python-version").read_text().strip()
    ):
        raise ValueError("unexpected execution platform or interpreter")
    return {**build, "software": software}


def retained_text(seals: dict[str, str]) -> str:
    return "".join(f"{seals[name]}  {name}/predictions.json\n" for name in CASES)


def produce(work: Path, build: dict) -> None:
    manifest = runtime(build)
    retained = work / "retained"
    retained.mkdir()
    seals = {}
    for name, cases in CASES.items():
        seals[name] = run.build(
            cases, run.HERE / "charter.yaml", work / "producer" / name, work / "bundles" / name
        )
    manifest["predictions_sha256"] = seals
    (retained / "runtime.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (retained / "retained-sha256.txt").write_text(retained_text(seals))


def preflight(work: Path, build: dict) -> dict[str, str]:
    retained = work / "retained"
    manifest = json.loads((retained / "runtime.json").read_bytes())
    seals = manifest.pop("predictions_sha256")
    if manifest != runtime(build) or set(seals) != set(CASES):
        raise ValueError("runtime manifest differs from the build or fixture set")
    if (retained / "retained-sha256.txt").read_text() != retained_text(seals):
        raise ValueError("retained digests differ from the manifest")
    bundles = work / "bundles"
    if {p.name for p in bundles.iterdir()} != set(CASES):
        raise ValueError("unexpected bundle set")
    charter = run.Charter.model_validate(yaml.safe_load((run.HERE / "charter.yaml").read_bytes()))
    task = load_task(run.TASK_PATH)
    for name, cases in CASES.items():
        folder = bundles / name
        if {p.name for p in folder.iterdir()} != {"predictions.json", "predictions.sha256"}:
            raise ValueError(f"{name}: unexpected bundle contents")
        bundle, digest = run.open_bundle(folder)
        if digest != seals[name] or any(
            pred.run.code_rev != manifest["revision"] for pred in bundle.predictions.values()
        ):
            raise ValueError(f"{name}: prediction digest or source revision differs")
        if (
            bundle.cases != Cases.model_validate(yaml.safe_load(cases.read_bytes()))
            or bundle.charter != charter
            or bundle.task != task
            or bundle.software != manifest["software"]
        ):
            raise ValueError(f"{name}: sealed fixture, rule, task or software differs from image")
    return seals


def verify(work: Path, build: dict) -> None:
    seals = preflight(work, build)
    bundles = work / "bundles"
    with TemporaryDirectory() as tmp:
        for name in CASES:
            reproduce.reproduce(bundles / name, Path(tmp) / name, seals[name])
            print(f"{name}: exact replay verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["produce", "verify"])
    parser.add_argument("build", type=json.loads)
    args = parser.parse_args()
    (produce if args.stage == "produce" else verify)(Path("/work"), args.build)
