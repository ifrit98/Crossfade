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
from pydantic import Field

from crossfade.records import Store
from crossfade.runs import load_run
from experiments.first_comparison.ingest import ROLES, Nonnegative, Profile, Strict
from experiments.first_comparison.reproduce import verify_attempt, verify_software
from experiments.first_comparison.run import case_digest, digest, open_bundle


class Reference(Strict):
    case_sha256: str
    reading: Literal["resolved", "below_resolution", "insufficient"]
    basis: str | None = None
    uncertainty_ms: Nonnegative | None = None


class Evaluation(Strict):
    scope: Literal["synthetic-engineering-v1"]
    custodian: str = Field(pattern=r"\S")
    reference_exposed_during_execution: bool
    readings: dict[Literal["A", "B", "counterexample"], Reference]


def _cell(text: str) -> str:
    return text.replace("|", r"\|").replace("\n", " ")


def _measurement(value: float | None, units: str = "ms", *, uncertainty: bool = False) -> str:
    """Keep distinct values visible when a reading is near the decision boundary."""
    if value is None:
        return "unavailable"
    number = str(value).removesuffix(".0")
    return f"{'±' if uncertainty else ''}{number} {units}"


def render(
    directory: Path,
    repro: Path,
    reference: Path | None,
    *,
    base: Path | None = None,
    same_runtime: bool = False,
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
    sources = {}
    try:
        for role in ROLES:
            p = bundle.predictions[role]
            ids = check["attempts"][role]
            if ids["original"] != p.run.run_id or not re.fullmatch(
                "run_[0-9a-f]{32}", ids["replayed"]
            ):
                raise ValueError(f"invalid evaluation: {role} attempt mismatch")
            new = load_run(store, ids["replayed"])
            if same_runtime and (
                new.code_rev != p.run.code_rev or new.env_lock_hash != p.run.env_lock_hash
            ):
                raise ValueError(f"invalid evaluation: {role} replay runtime differs")
            sources[role] = store.get(p.binding.source)
            for record_id in {p.binding.profile, *p.binding.parents} - {p.binding.source}:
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
        result = _measurement(q.value, q.units) if q else "unavailable"
        resolution = _measurement(res)
        uncertainty = _measurement(unc, uncertainty=True)
        native = "unavailable"
        if ref:
            native = f"{ref.reading.replace('_', ' ')}. {_cell(basis) or 'basis unavailable'}"
            reference_uncertainty = _measurement(ref.uncertainty_ms, uncertainty=True)
            native += f" Reference uncertainty {reference_uncertainty}."
        rows.append(
            f"| {role} | {result} ({p.run.result.answer}) | {resolution} | {uncertainty} "
            f"| {p.reading.replace('_', ' ')} ({p.reason}) | {native} | {verdict} |"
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
        "Does the same rule give the expected reading on B and on a second view of A? "
        "This rehearsal checks arithmetic on two constructed profiles. The reference readings "
        "use those same samples.",
        "",
        "The fixture calls the width resolved when its entire uncertainty interval lies above "
        "the declared resolution. An interval at or below that limit gives a below-resolution "
        "reading. Overlap or missing evidence leaves the reading indeterminate.",
        "",
        "| Case | Computed width (W0 answer) | Resolution | Assumed width uncertainty "
        "| Reading before evaluation | Native fixture reading and basis | Agreement |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *rows,
        "",
        "## What the samples establish",
        "",
        "RMS width describes how far the supplied point weights spread around their mean delay. "
        "Different profiles can have the same width. Recovering the profile shape requires the "
        "original samples. The physical cause of the spread remains open.",
        "",
        "The counterexample reuses A’s samples with a separate resolution setting. "
        "It adds no independent observation. The fixture omits the reference time for "
        "normalized width, so W0 can report a partial answer with a usable RMS width.",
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
        records = [("source", p.binding.source), ("profile", p.binding.profile)]
        records.extend(("output", output) for output in p.run.result.outputs)
        evidence = [link("original samples", root / sources[role].payload_ref)]
        evidence.extend(
            link(f"{label} {record_id}", root / "records" / f"{record_id}.json")
            for label, record_id in records
        )
        lines.append(
            f"- {role} · original `{p.run.run_id}` · "
            + link(f"replay {replayed}", root / "runs" / f"{replayed}.json")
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
