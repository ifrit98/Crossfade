"""Make an offline walkthrough of the evaluated adversarial fixture only."""

from decimal import Decimal
from pathlib import Path
from string import Template

import yaml

from experiments.first_comparison import report, run
from experiments.first_comparison.ingest import Profile

REFERENCE = run.HERE / "evaluation/adversarial.yaml"


def _bars(profile: Profile) -> str:
    total = sum(profile.weight)
    bars = []
    for delay, weight in zip(profile.delay, profile.weight, strict=True):
        share = weight * 100 / total
        bars.append(
            f'<li data-share="{share:g}" style="--share:{share:g}%">'
            f'<span class="track"><b>{share:g}%</b></span>'
            f"<span>{delay:g} ms</span></li>"
        )
    return "".join(bars)


def render(review: Path) -> str:
    directory = review / "bundle"
    bundle, seal = run.open_bundle(directory)
    # The general report accepts incomplete and conflicting references. The illustrated
    # explanation only applies to the specific readings in this arithmetic example.
    text = report.render(directory, review / "replay", REFERENCE, base=review)
    if (review / "comparison.md").read_text() != text or seal not in text:
        raise ValueError("walkthrough requires the matching verified comparison report")
    key = report.Evaluation.model_validate(yaml.safe_load(REFERENCE.read_text()))
    readings = {r: ref.reading for r, ref in key.readings.items() if (ref.basis or "").strip()}
    first, second, control = (bundle.predictions[r] for r in ("A", "B", "counterexample"))
    if readings != {"A": "resolved", "B": "resolved", "counterexample": "insufficient"} or (
        first.reading,
        second.reading,
        control.reading,
    ) != ("resolved", "resolved", "indeterminate"):
        raise ValueError(
            "walkthrough requires the complete adversarial arithmetic key and readings"
        )
    profiles = {p.role: p for p in bundle.cases.cases if isinstance(p, Profile)}
    a, b = profiles["A"], profiles["B"]
    q = first.run.result.quantities
    mean = q["mean_delay"].value
    width = Decimal(str(q["rms_width"].value))
    uncertainty = Decimal(str(first.binding.width_uncertainty_ms))
    center = a.delay.index(mean)
    template = Template(Path(__file__).with_name("walkthrough.html").read_text())
    return template.substitute(
        seal=seal,
        mean=f"{mean:g}",
        width=f"{width:g}",
        lower=width - uncertainty,
        upper=width + uncertainty,
        limit_a=first.binding.resolution_ms,
        limit_b=second.binding.resolution_ms,
        control_limit=control.binding.resolution_ms,
        first=first.reading,
        second=second.reading,
        control=control.reading,
        profile_a=_bars(a),
        profile_b=_bars(b),
        center_a=f"{100 * a.weight[center] / sum(a.weight):g}",
        center_b=f"{100 * b.weight[center] / sum(b.weight):g}",
    )


if __name__ == "__main__":
    page = render(Path.cwd())
    with Path("walkthrough.html").open("x") as out:
        out.write(page)
    print("walkthrough.html")
