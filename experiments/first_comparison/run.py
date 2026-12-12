"""Execute the engineering fixture and seal the three predictions before evaluation."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
from fractions import Fraction
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

import yaml
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

import crossfade
import packs.profile_fixture
from crossfade.packs import Operation, registered_operations
from crossfade.records import Store
from crossfade.runs import Run, execute
from crossfade.tasks import TaskSpec
from crossfade.tasks import load as load_task
from experiments.first_comparison.ingest import ROLES, Binding, Cases, Strict, ingest

HERE = Path(__file__).resolve().parent
TASK_PATH = HERE.parents[1] / "tasks" / "profile.weighted_rms_width.v0.1.yaml"


class Charter(Strict):
    scope: Literal["synthetic-engineering-v1"]
    rule: Literal["width_interval_vs_resolution_v1"]
    quantity: Literal["rms_width"]
    unit: Literal["ms"]
    operation: Literal["profile.weighted_rms_width"]
    operation_version: Literal["0.1"]
    comparison: Literal["categorical_agreement_all_roles"]


def operation_for(charter: Charter) -> Operation:
    op = registered_operations(["packs.profile_fixture"])[charter.operation]
    if op.version != charter.operation_version or op.determinism != "exact":
        raise ValueError("fixture requires the chartered operation version and exact determinism")
    return op


class Prediction(Strict):
    binding: Binding
    run: Run
    reading: Literal["resolved", "below_resolution", "indeterminate"]
    reason: str


class Bundle(Strict):
    schema_version: Literal[1]
    charter: Charter
    cases: Cases
    task: TaskSpec
    software: dict
    predictions: dict[str, Prediction]


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def case_digest(cases: Cases, role: str) -> str:
    rows = {c.role: c.model_dump() for c in cases.cases}
    evidence = [rows["A"], rows[role]] if role == "counterexample" else [rows[role]]
    return digest(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode())


def software() -> dict:
    """Identify source bytes and the active runtime dependency closure, independent of cwd."""
    versions = {}
    pending = [
        Requirement(name)
        for name in ("numpy", "xarray", "zarr", "pint", "pydantic", "pyyaml", "packaging")
    ]
    visited = set()
    while pending:
        requirement = pending.pop()
        name = canonicalize_name(requirement.name)
        key = (name, frozenset(requirement.extras))
        if key in visited:
            continue
        visited.add(key)
        dist = metadata.distribution(name)
        versions[name] = dist.version
        for spec in dist.requires or []:
            req = Requirement(spec)
            if req.marker is None or any(
                req.marker.evaluate({"extra": extra}) for extra in ("", *requirement.extras)
            ):
                pending.append(req)
    files = {"packs/__init__.py": digest(Path(packs.__file__).read_bytes())}
    for prefix, root in [
        ("crossfade", Path(crossfade.__file__).parent),
        ("packs/profile_fixture", Path(packs.profile_fixture.__file__).parent),
        ("experiments/first_comparison", HERE),
    ]:
        for p in root.glob("*.py"):
            files[f"{prefix}/{p.name}"] = digest(p.read_bytes())
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "system": platform.system(),
        "machine": platform.machine(),
        "distributions": versions,
        "source_sha256": files,
    }


def predict(run: Run, binding: Binding, charter: Charter) -> Prediction:
    if run.status != "succeeded" or run.result is None:
        raise ValueError(f"{run.run_id}: worker {run.status}: {run.error}")
    result = run.result
    q = result.quantities.get(charter.quantity)
    res, unc = binding.resolution_ms, binding.width_uncertainty_ms
    reading = "indeterminate"
    if result.answer not in ("complete", "partial") or result.applicability != "in_scope":
        reason = f"operation returned {result.answer}, applicability {result.applicability}"
    elif q is None or q.units != charter.unit or q.origin != "computed":
        reason = "requested computed width in ms unavailable"
    elif res is None or unc is None:
        reason = "resolution or width uncertainty unavailable"
    else:
        # Compare the recorded decimal values exactly at either endpoint of the interval.
        width = Fraction(str(q.value))
        uncertainty = Fraction(str(unc))
        resolution = Fraction(str(res))
        if width - uncertainty > resolution:
            reading, reason = "resolved", "width interval lies above resolution"
        elif width + uncertainty <= resolution:
            reading, reason = "below_resolution", "width interval lies at or below resolution"
        else:
            reason = "width interval overlaps resolution"
    return Prediction(binding=binding, run=run, reading=reading, reason=reason)


def build(cases_path: Path, charter_path: Path, store_path: Path, out: Path) -> str:
    cases = Cases.model_validate(yaml.safe_load(cases_path.read_text()))
    charter = Charter.model_validate(yaml.safe_load(charter_path.read_text()))
    task = load_task(TASK_PATH)
    op = operation_for(charter)
    store_path, out = store_path.resolve(), out.resolve()
    if store_path == out or store_path in out.parents or out in store_path.parents:
        raise ValueError("choose separate store and bundle directories")
    if out.exists():
        raise FileExistsError(out)
    store_path.mkdir(parents=True)
    store = Store(store_path)
    try:
        bindings = ingest(store, cases)
        predictions = {}
        for role in ROLES:
            b = bindings[role]
            attempt = execute(store, task, op, store.get(b.profile), {}, seed=0)
            predictions[role] = predict(attempt, b, charter)
            for output in attempt.result.outputs:
                store.get(output)
        bundle = Bundle(
            schema_version=1,
            charter=charter,
            cases=cases,
            task=task,
            software=software(),
            predictions=predictions,
        )
    finally:
        store.db.close()
    content = bundle.model_dump_json(indent=2).encode()
    seal = digest(content)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as staging:
        directory = Path(staging) / "bundle"
        directory.mkdir()
        (directory / "predictions.json").write_bytes(content)
        (directory / "predictions.sha256").write_text(seal + "\n")
        directory.rename(out)
    return seal


def open_bundle(directory: Path) -> tuple[Bundle, str]:
    content = (directory / "predictions.json").read_bytes()
    seal = digest(content)
    if (directory / "predictions.sha256").read_text().strip() != seal:
        raise ValueError("prediction digest mismatch")
    bundle = Bundle.model_validate_json(content)
    if set(bundle.predictions) != set(ROLES):
        raise ValueError("missing or unexpected prediction roles")
    originals = set()
    for role in ROLES:
        run_id = bundle.predictions[role].run.run_id
        if not re.fullmatch("run_[0-9a-f]{32}", run_id) or run_id in originals:
            raise ValueError(f"{role}: invalid or repeated original run ID")
        originals.add(run_id)
    return bundle, seal


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases", type=Path, default=HERE / "cases.yaml")
    p.add_argument("--charter", type=Path, default=HERE / "charter.yaml")
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    print(build(a.cases, a.charter, a.store, a.out))


if __name__ == "__main__":
    main()
