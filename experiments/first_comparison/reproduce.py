"""Rebuild the observations and rerun the frozen comparison in a fresh directory."""

from __future__ import annotations

import argparse
import json
from importlib.metadata import PackageNotFoundError
from pathlib import Path

from crossfade.records import Store
from crossfade.runs import Run, execute, load_run_task, verify_exact_result
from experiments.first_comparison.ingest import ROLES, ingest
from experiments.first_comparison.run import Bundle, open_bundle, operation_for, predict, software


def _software_differences(expected: dict, installed: dict, prefix: str = "") -> list[str]:
    differences = []
    for key in sorted(expected.keys() | installed.keys()):
        path = prefix + key
        if isinstance(expected.get(key), dict) and isinstance(installed.get(key), dict):
            differences.extend(_software_differences(expected[key], installed[key], path + "."))
        elif key not in expected or key not in installed or expected[key] != installed[key]:
            want = repr(expected[key]) if key in expected else "<absent>"
            have = repr(installed[key]) if key in installed else "<absent>"
            differences.append(f"{path}: expected {want}, installed {have}")
    return differences


def verify_software(bundle: Bundle) -> None:
    try:
        installed = software()
    except PackageNotFoundError as error:
        # Distribution discovery can stop before we have a complete inventory to compare.
        versions = bundle.software.get("distributions", {})
        name = error.name
        want = (
            repr(versions[name]) if isinstance(versions, dict) and name in versions else "<absent>"
        )
        raise ValueError(
            f"software differs: distributions.{name}: expected {want}, "
            "installed <metadata unavailable>"
        ) from error
    differences = _software_differences(bundle.software, installed)
    if differences:
        raise ValueError("software differs: " + "\n".join(differences))


def verify_attempt(store: Store, bundle: Bundle, role: str, new: Run) -> None:
    prediction = bundle.predictions[role]
    prior = prediction.run
    if new.attempt_of != prior.run_id or new.run_id == prior.run_id:
        raise ValueError(f"{role}: replay attempt has the wrong original run")
    if load_run_task(store, new) != bundle.task:
        raise ValueError(f"{role}: replay task differs from the sealed task")
    for field in (
        "task_id",
        "task_version",
        "task_hash",
        "op_id",
        "op_version",
        "inputs",
        "params",
        "seed",
        "path",
        "assumptions_used",
    ):
        if getattr(prior, field) != getattr(new, field):
            raise ValueError(f"{role}: {prior.run_id} -> {new.run_id}: {field} differs")
    verify_exact_result(store, prior, new)
    result = predict(new, prediction.binding, bundle.charter)
    if (result.reading, result.reason) != (prediction.reading, prediction.reason):
        raise ValueError(f"{role}: {prior.run_id} -> {new.run_id}: interpretation differs")


def reproduce(directory: Path, out: Path, expected_sha256: str | None = None) -> dict:
    if directory.resolve() in out.resolve().parents:
        raise ValueError("choose a reproduction directory outside the sealed bundle")
    out.mkdir(parents=True)
    check = {"verified": False, "prediction_sha256": None, "attempts": {}}
    store = None
    try:
        bundle, seal = open_bundle(directory)
        check["prediction_sha256"] = seal
        if expected_sha256 is not None and expected_sha256 != seal:
            raise ValueError("bundle differs from the independently retained prediction digest")
        verify_software(bundle)
        op = operation_for(bundle.charter)
        store = Store(out / "store")
        bindings = ingest(store, bundle.cases)
        for role in ROLES:
            prediction = bundle.predictions[role]
            prior = prediction.run
            binding = bindings[role]
            if binding != prediction.binding or prior.inputs != [binding.profile]:
                raise ValueError(f"{role}: source, input or role differs")
            if (op.op_id, op.version) != (prior.op_id, prior.op_version):
                raise ValueError(f"{role}: operation version differs")
            new = execute(
                store,
                bundle.task,
                op,
                store.get(binding.profile),
                prior.params,
                seed=prior.seed,
                attempt_of=prior.run_id,
            )
            check["attempts"][role] = {"original": prior.run_id, "replayed": new.run_id}
            verify_attempt(store, bundle, role, new)
        check["verified"] = True
    except Exception as e:
        check["error"] = str(e)
        raise
    finally:
        if store is not None:
            store.db.close()
        (out / "verification.json").write_text(json.dumps(check, indent=2) + "\n")
    return check


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--expected-sha256", help="digest retained at prediction time")
    a = p.parse_args()
    print(json.dumps(reproduce(a.bundle, a.out, a.expected_sha256), indent=2))


if __name__ == "__main__":
    main()
