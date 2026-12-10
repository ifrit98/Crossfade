"""Join verified fixture predictions to a separately supplied reference file."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Literal
from urllib.parse import quote

import yaml

from crossfade.records import Store
from crossfade.runs import load_run
from experiments.first_comparison.ingest import ROLES, Profile, Strict
from experiments.first_comparison.reproduce import verify_attempt, verify_software
from experiments.first_comparison.run import case_digest, digest, open_bundle


class Reference(Strict):
    case_sha256: str
    reading: Literal["resolved", "below_resolution", "insufficient"]
    basis: str | None = None


class Evaluation(Strict):
    scope: Literal["synthetic-engineering-v1"]
    custodian: str
    reference_exposed_during_execution: bool
    readings: dict[Literal["A", "B", "counterexample"], Reference]


def _cell(text: str) -> str:
    return text.replace("|", r"\|").replace("\n", " ")


def render(
    directory: Path, repro: Path, reference: Path | None, *, base: Path | None = None
) -> str:
    bundle, seal = open_bundle(directory)
    verify_software(bundle)
    check = json.loads((repro / "verification.json").read_text())
    if (
        check.get("verified") is not True
        or check.get("prediction_sha256") != seal
        or set(check.get("attempts", {})) != set(ROLES)
    ):
        raise ValueError("invalid evaluation: successful reproduction of this seal required")
    root = repro / "store"
    if not (root / "index.sqlite").is_file():
        raise ValueError("invalid evaluation: reproduction store unavailable")
    store = Store(root)
    try:
        for role in ROLES:
            p = bundle.predictions[role]
            ids = check["attempts"][role]
            if ids["original"] != p.run.run_id or not re.fullmatch(
                "run_[0-9a-f]{32}", ids["replayed"]
            ):
                raise ValueError(f"invalid evaluation: {role} attempt mismatch")
            new = load_run(store, ids["replayed"])
            for record_id in [p.binding.profile, *p.binding.parents]:
                store.get(record_id)
            verify_attempt(store, bundle, role, new)
    finally:
        store.db.close()

    refs = {}
    provenance = "No evaluation file supplied."
    if reference is not None:
        content = reference.read_bytes()
        evaluation = Evaluation.model_validate(yaml.safe_load(content))
        if evaluation.reference_exposed_during_execution:
            raise ValueError("invalid evaluation: reference exposure reported")
        refs = evaluation.readings
        provenance = (
            f"Reference custodian {evaluation.custodian}. Reference SHA-256 `{digest(content)}`."
        )

    def link(label: str, path: Path) -> str:
        return f"[{label}]({quote(os.path.relpath(path, base or Path.cwd()))})"

    rows = []
    outcomes = []
    for role in ROLES:
        p = bundle.predictions[role]
        ref = refs.get(role)
        if ref and ref.case_sha256 != case_digest(bundle.cases, role):
            raise ValueError(f"invalid evaluation: reference for {role} belongs to different input")
        basis = (ref.basis or "").strip() if ref else ""
        if (
            ref is None
            or not basis
            or ref.reading == "insufficient"
            or p.reading == "indeterminate"
        ):
            verdict = "inconclusive"
        elif ref.reading == p.reading:
            verdict = "agrees"
        else:
            verdict = "conflicts"
        outcomes.append(verdict)
        q = p.run.result.quantities.get(bundle.charter.quantity)
        res, unc = p.binding.resolution_ms, p.binding.width_uncertainty_ms
        result = f"{q.value:g} {q.units}" if q else "unavailable"
        resolution = f"{res:g} ms" if res is not None else "unavailable"
        uncertainty = f"±{unc:g} ms" if unc is not None else "unavailable"
        native = f"{ref.reading}. {_cell(basis) or 'basis unavailable'}" if ref else "unavailable"
        rows.append(
            f"| {role} | {result} ({p.run.result.answer}) | {resolution} | {uncertainty} "
            f"| {p.reading}. {p.reason} | {native} | {verdict} |"
        )
    outcome = (
        "contradicted for these cases"
        if "conflicts" in outcomes
        else "inconclusive"
        if "inconclusive" in outcomes
        else "supported for these cases"
    )
    lines = [
        "# Synthetic comparison report",
        "",
        f"**Fixture outcome — {outcome}.**",
        "",
        "Two constructed observations and one dependent view exercise the handoff. "
        "Any agreement is with a fixture reading of those samples. Independent measurements, "
        "measurement uncertainty and field applicability remain open.",
        "",
        "| Case | Computed width (W0 answer) | Resolution | Assumed width uncertainty "
        "| Reading before evaluation | Native fixture reading and basis | Agreement |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *rows,
        "",
        "A and its counterexample share all samples. The alternate resolution illustrates "
        "why the same width can support a different reading. W0 reports a partial answer "
        "when normalized width has no supplied reference time.",
        "",
        "## Evidence",
        "",
        f"Prediction SHA-256 `{seal}`. "
        + link("Sealed inputs and original runs", directory / "predictions.json")
        + " · "
        + link("Replay attempts", repro / "verification.json"),
        "",
        provenance,
        "",
    ]
    for role in ROLES:
        p = bundle.predictions[role]
        replayed = check["attempts"][role]["replayed"]
        evidence = [
            link(r, root / "records" / f"{r}.json")
            for r in [p.binding.source, p.binding.profile, *p.run.result.outputs]
        ]
        lines.append(
            f"- {role} · original `{p.run.run_id}` · "
            + link(replayed, root / "runs" / f"{replayed}.json")
            + " · "
            + " · ".join(evidence)
        )
    lines.extend(
        [
            "",
            "## Work reused on B",
            "",
            "Both cases used the same width operation, interpretation and replay checks.",
        ]
    )
    for case in bundle.cases.cases:
        if isinstance(case, Profile):
            method = (
                "multiplied density by each native bin width"
                if case.bin_widths is not None
                else "used the supplied per-bin weights"
            )
            lines.append(f"Case {case.role} {method} and supplied delay in {case.time_unit}.")
    lines.extend(
        [
            "Human effort, the choice of a useful domain pair and the scientific decision "
            "await review.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--repro", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    text = render(a.bundle, a.repro, a.reference, base=a.out.parent)
    with a.out.open("x") as f:
        f.write(text)
    print(a.out)


if __name__ == "__main__":
    main()
