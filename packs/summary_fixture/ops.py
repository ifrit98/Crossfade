"""summary.import: return upstream assertions as upstream_asserted quantities."""

from __future__ import annotations

from collections import Counter

from pydantic import BaseModel, ConfigDict

from crossfade.packs import Assessment
from crossfade.runs import ForwardCheck, Quantity, Result, Uncertainty


class Params(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ImportSummary:
    op_id = "summary.import"
    version = "0.3"
    preconditions = ["upstream_asserted"]
    params_model = Params
    transform_class = "none"
    determinism = "exact"
    tolerance = None
    is_model = False

    def assess(self, task, record, params) -> Assessment:
        if record.kind != "summary" or record.payload_kind != "structured":
            return Assessment(status="unsupported", reasons=["kind:not a structured summary"])
        return Assessment(status="supported")

    def run(self, task, record, params, ctx) -> Result:
        assertions = ctx.store.load_payload(record).get("assertions", [])
        # Both output maps are keyed by name. A repeated name cannot identify a source row.
        counts = Counter(a["name"] for a in assertions)
        reasons = [f"duplicate_name:{name}" for name, count in counts.items() if count > 1]
        q, conf = {}, {}
        for a in assertions:
            name = a["name"]
            units = a.get("units")
            has_units = isinstance(units, str) and bool(units.strip())
            if not has_units:
                reasons.append(f"missing_units:{name}")
            if counts[name] > 1:
                continue
            if "confidence" in a:
                conf[name] = a["confidence"]
            if has_units:
                q[name] = Quantity(value=float(a["value"]), units=units, origin="upstream_asserted")

        if not q:
            answer = "unsupported"
            if not reasons:
                reasons.append("no_assertions")
        else:
            answer = "partial" if reasons else "complete"
        return Result(
            quantities=q,
            answer=answer,
            uncertainty=Uncertainty(kind="not_applicable"),
            forward_check=ForwardCheck(status="not_applicable"),
            diagnostics={"upstream_confidence": conf, "reasons": reasons},
        )
