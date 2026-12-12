"""Information a shared width cannot recover from two constructed point profiles."""

import re
import shutil

import pytest
import yaml

from experiments.first_comparison import report, reproduce, run
from experiments.first_comparison.adversarial import illustrate

CASES = run.HERE / "adversarial" / "cases.yaml"
REFERENCE = run.HERE / "evaluation" / "adversarial.yaml"


@pytest.fixture(scope="module")
def adversarial(tmp_path_factory):
    root = tmp_path_factory.mktemp("adversarial")
    original = root / "producer" / "bundle"
    seal = run.build(CASES, run.HERE / "charter.yaml", root / "execution", original)
    moved = shutil.copytree(original, root / "review" / "bundle")
    replay = moved.parent / "replay"
    check = reproduce.reproduce(moved, replay, seal)
    assert check["verified"] and set(check["attempts"]) == {"A", "B", "counterexample"}
    return moved, replay


def test_equal_moments_hide_different_weight_at_the_mean(adversarial):
    directory, _ = adversarial
    bundle, _ = run.open_bundle(directory)
    a, b = (bundle.predictions[role] for role in ("A", "B"))
    assert a.binding.source != b.binding.source and a.binding.profile != b.binding.profile
    native = {row.role: row for row in bundle.cases.cases}
    for role, prediction in (("A", a), ("B", b)):
        sample = native[role]
        assert sample.time_unit == "ms" and sample.convention == "linear_bin_energy"
        assert sample.delay == [0, 1, 2, 3, 4] and sum(sample.weight) == 8
        q = prediction.run.result.quantities
        assert (q["mean_delay"].value, q["mean_delay"].units) == (2, "ms")
        assert (q["rms_width"].value, q["rms_width"].units) == (1, "ms")
        assert prediction.reading == "resolved"
    assert native["A"].weight == [0, 4, 0, 4, 0]
    assert native["B"].weight == [1, 0, 6, 0, 1]
    assert a.run.result.quantities == b.run.result.quantities
    assert a.run.result.outputs != b.run.result.outputs


def test_same_samples_require_abstention_when_interval_straddles_resolution(adversarial):
    directory, replay = adversarial
    bundle, _ = run.open_bundle(directory)
    a = bundle.predictions["A"]
    control = bundle.predictions["counterexample"]
    assert control.binding.source == a.binding.source
    assert a.binding.profile in control.binding.parents
    assert control.run.result.quantities == a.run.result.quantities
    assert control.binding.width_uncertainty_ms == a.binding.width_uncertainty_ms == 0.1
    assert a.binding.resolution_ms == 0.5 and control.binding.resolution_ms == 1
    assert control.reading == "indeterminate" and "overlaps" in control.reason
    blind = report.render(directory, replay, None)
    assert "ADVERSARIAL_FIXTURE_ONLY" not in blind
    assert "ADVERSARIAL_FIXTURE_ONLY" not in (directory / "predictions.json").read_text()
    text = report.render(directory, replay, REFERENCE)
    assert "ADVERSARIAL_FIXTURE_ONLY" in text
    assert "Fixture outcome — inconclusive." in text
    assert text.count("| agrees |") == 2
    assert "insufficient" in text and "| inconclusive |" in text
    with pytest.raises(ValueError, match="different input"):
        report.render(directory, replay, run.HERE / "evaluation" / "synthetic.yaml")


def test_walkthrough_uses_verified_evidence_and_refuses_a_different_report(adversarial, tmp_path):
    directory, replay = adversarial
    review = tmp_path / "review"
    shutil.copytree(directory.parent, review)
    comparison = review / "comparison.md"
    comparison.write_text(report.render(directory, replay, REFERENCE, base=directory.parent))
    html = illustrate.render(review)
    _, seal = run.open_bundle(directory)
    assert seal in html
    assert re.findall(r'data-share="([\d.]+)"', html) == [
        "0",
        "50",
        "0",
        "50",
        "0",
        "12.5",
        "0",
        "75",
        "0",
        "12.5",
    ]
    assert "0.9" in html and "1.1" in html and "indeterminate" in html
    assert "inconclusive" in html
    links = re.findall(r'<a href="([^"]+)"', html)
    assert {"comparison.md", "bundle/predictions.json", "replay/verification.json"} <= set(links)
    assert all((review / link).is_file() for link in links)
    comparison.write_text("unverified")
    with pytest.raises(ValueError, match="report"):
        illustrate.render(review)
    (review / "replay" / "verification.json").write_text("{}")
    with pytest.raises(ValueError, match="successful reproduction"):
        illustrate.render(review)


@pytest.mark.parametrize("fault", ["conflict", "missing", "no basis"])
def test_walkthrough_rejects_other_evaluations_even_with_matching_report(
    adversarial, tmp_path, monkeypatch, fault
):
    directory, replay = adversarial
    review = tmp_path / "review"
    shutil.copytree(directory.parent, review)
    key = yaml.safe_load(REFERENCE.read_text())
    if fault == "conflict":
        key["readings"]["B"]["reading"] = "below_resolution"
    elif fault == "missing":
        del key["readings"]["A"]
    else:
        key["readings"]["counterexample"]["basis"] = " "
    changed = tmp_path / "other.yaml"
    changed.write_text(yaml.safe_dump(key))
    monkeypatch.setattr(illustrate, "REFERENCE", changed)
    text = report.render(directory, replay, changed, base=directory.parent)
    (review / "comparison.md").write_text(text)
    with pytest.raises(ValueError, match="arithmetic key"):
        illustrate.render(review)
