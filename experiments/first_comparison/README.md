# Reproduce the synthetic comparison

**Received a delivery?** Stop here. Read the [Signals Engineer overview](reviewer/overview.md) and use `README.md` inside the extracted ZIP or `launchers/REVIEW.md` supplied separately for the container. The rest of this page includes the fixture answers.

| Goal | Procedure |
| --- | --- |
| Try the examples locally | [Default report](../../README.md#running-the-w0-workbench) · [Different shapes with the same width](#same-width-different-profiles) |
| Follow one native bundle step by step | [Prepare the checkout](#prepare-the-checkout) and continue below |
| Send both examples for human review | [Choose a packet and release the files in stages](send-review.md) |
| Run an automated test on multiple hosts | [Qualify an unchanged container transfer](container/LINUX-MACOS.md) |
| Trace the calculation and its limits | [Architecture](../../ARCHITECTURE.md) · [Independent checks](rehearsal-checks.md) |

This rehearsal exercises the handoff the Signals Engineer will review. A and B are constructed delay profiles. The counterexample reuses A's samples with a different declared resolution. Two observations produce three runs.

## Prepare the checkout

For a native replay, both participants start at the root of a clean checkout of the same commit. Follow the [locked setup](../../README.md#running-the-w0-workbench) on matching operating systems and CPU architectures. CI checks a Linux rehearsal. Generate a fresh bundle for a rehearsal on a different platform.

```sh
uv sync --locked --managed-python --extra dev
.venv/bin/python -m pip check
git rev-parse HEAD
project="$(pwd -P)"
python_bin="$project/.venv/bin/python"
export PYTHONPATH="$project"
```

For a local end-to-end check, use the [default rehearsal command](../../README.md#running-the-w0-workbench). The script keeps the digest in `prediction.sha256`, copies only the bundle into `review/` and produces both `review/blind.md` and `review/comparison.md`. To [exercise the paired packet locally](rehearsal-checks.md#reproduce-the-checks), run the shell test. The manual steps below cover a single bundle.

## Same width, different profiles

Run this alternative from the checkout root after setup. The original rehearsal remains the default.

```sh
work="$(mktemp -d)/contrast"
sh experiments/first_comparison/rehearse.sh "$work" adversarial
echo "$work/review/walkthrough.html"
```

Open the printed path in a browser. Select **Hide the profiles** before asking a colleague how much weight lies at the mean. Reveal the two shapes, expand the arithmetic and compare A with its second view. The page links to the evaluated Markdown report, sealed inputs and replay attempts. It is a teaching aid produced **after** evaluation. The blind prediction step never receives the answer key.

| Constructed example | Weights at 0, 1, 2, 3, 4 ms | Weight at the mean | What to check |
| --- | --- | --- | --- |
| A | 0, 4, 0, 4, 0 | 0% | All weight lies 1 ms from the mean. |
| B | 1, 0, 6, 0, 1 | 75% | One quarter of the weight lies 2 ms from the mean. |
| Second view of A | Reuses A's samples | 0% | Only the declared resolution changes. |

**Lost detail.** Both profiles are symmetric about 2 ms. Both have variance 1 ms² because 1 × 1² = ¼ × 2². The resulting 1 ms RMS width and the mean cannot recover either shape. The workbench retains distinct source and output records even when the inline quantities match. A count of nonzero weights alone establishes no physical arrival count.

**Withholding a reading.** The [constructed inputs](adversarial/cases.yaml) assume ±0.1 ms absolute width uncertainty. The interval from 0.9 to 1.1 ms clears the 0.5 ms resolution on both profiles and straddles 1 ms on the second view. The rule returns `indeterminate` for that view. The [separate arithmetic key](evaluation/adversarial.yaml) records insufficient evidence, so the three-role comparison stays **inconclusive** even after a successful replay. All numbers here are arithmetic examples. Instrument limits, real observations and scientific acceptance criteria remain open.

For a separate reviewer, follow the steps below with `--cases "$project/experiments/first_comparison/adversarial/cases.yaml"` on the producer's run. After verifying the retained digest, use `evaluation/adversarial.yaml` in place of `evaluation/synthetic.yaml` on the report command. From the review directory with `bundle/`, `replay/` and `comparison.md`, run `"$python_bin" -m experiments.first_comparison.adversarial.illustrate`. Keep the full directory with the page. The sealed software inventory covers the computation and replay. The optional illustration is a separate presentation of the verified result.

## Make and seal the predictions

The producer uses a fresh directory. For a local simulation, keep this shell open through the remaining steps.

```sh
work="$(mktemp -d)"
cd "$work"
seal="$("$python_bin" -m experiments.first_comparison.run --store execution --out bundle)"
bundle_path="$work/bundle"
echo "$seal"
```

Retain the printed SHA-256 with the experiment notes before releasing any reference. The two bundle files contain the validated task, fixture samples, resolution and uncertainty assumptions, rule version, role-to-record bindings, original runs, code hashes, Python version and resolved runtime package versions. The adjacent checksum detects damage in transit. A separately retained checksum also detects replacement of both files.

## Replay in a clean directory

Give the reviewer the bundle, the commit ID and the independently retained checksum. The reviewer needs no original store or task and case YAML files. After preparing their checkout, the reviewer sets `bundle_path` to the delivered directory and `seal` to the retained checksum. For a local simulation both variables are already set.

```sh
review="$(mktemp -d)"
cp -R "${bundle_path:?set the delivered bundle path}" "$review/bundle"
cd "$review"
"$python_bin" -m experiments.first_comparison.reproduce \
    --bundle bundle --expected-sha256 "${seal:?set the retained checksum}" --out replay
```

Read `replay/verification.json` for the original and new run ID for each role. The fresh store contains the rebuilt observations, profiles, derived outputs, executed task snapshots and replay attempts. A failed comparison exits nonzero and retains the available attempt IDs and difference. A version or source mismatch stops the replay before the workers run.

### Recover from a mismatch

Compare the expected and installed values in `verification.json`. Keep the failed attempt, start in a new review directory and reuse the original checksum. Editing the seal or bundle invalidates the check.

- For a Python or package difference, use the producer's commit and repeat the locked sync in a fresh environment. Missing distribution metadata stops the inventory at the first affected package. If Python cannot import a required module, it may stop before creating a verification file. Check the terminal output and repeat the setup and dependency check above.
- For a `source_sha256` difference, check the named files against that commit, including any added or missing modules. A dirty producer checkout may require recovering the exact source bytes from the producer.
- A system or machine difference requires a matching host.

## Record a first reading before evaluation

After a successful replay, run this in the review directory for either example.

```sh
"$python_bin" -m experiments.first_comparison.report \
    --bundle bundle --repro replay --out blind.md
```

Open `blind.md`. With no key, the overall outcome should be inconclusive. Check the original samples under Evidence and record which judgments you would carry over to B or withhold. Note any results you saw in advance. If replay failed, preserve the attempt and resolve the discrepancy before continuing.

## Release the fixture reference and render the report

Use the matching key. The command below is for the default example. For the other example, replace `synthetic.yaml` with `adversarial.yaml`.

```sh
"$python_bin" -m experiments.first_comparison.report \
    --bundle bundle --repro replay \
    --reference "$project/experiments/first_comparison/evaluation/synthetic.yaml" \
    --out comparison.md
```

Open `comparison.md` for the readings, resolution limits and evidence. Follow the original sample links for A and the counterexample to see which values they share. A missing reference or a reading without a stated basis leaves that case inconclusive. Omit `--reference` to exercise the missing-reference outcome. A declared exposure, a reference for another input, a broken seal or an unverified reproduction prevents adjudication.

## What the fixture tests

- In the default rehearsal, A supplies linear per-bin weights. B supplies piecewise-constant densities and bin widths in the same time unit. Ingestion multiplies each density by its bin width and assigns the resulting mass to the supplied delay coordinate. The adversarial rehearsal supplies linear per-bin weights for both profiles. The operation computes a point-weight RMS width across all supplied bins. Ambiguous conventions, logarithmic displays and missing units are refused.
- The fixture rule calls the width **resolved** when its lower bound exceeds the declared resolution. It calls it **below resolution** when its upper bound is at or below that resolution. An overlapping interval, missing metadata or unavailable computed width gives **indeterminate**. The interval uses the supplied absolute width uncertainty. The comparison uses the decimal values recorded in milliseconds so equality at either endpoint follows the stated rule. Zero uncertainty is an arithmetic fixture assumption.
- The report compares categorical readings on each case. One comparable conflict contradicts the fixture claim. With no conflict, missing or indeterminate evidence leaves it inconclusive. Agreement on all three roles supports the fixture claim. The alternate view contributes no independent observation.
- The optional evaluation field `uncertainty_ms` describes the reference width's absolute uncertainty. The report displays it alongside its basis and labels an absent value unavailable. Only the candidate's `width_uncertainty` enters the frozen reading rule. The supplied answer key checks arithmetic on the same samples.
- The trusted operation receives the execution store, task and permitted profile. The runner accepts no reference file. Reference custody for a real trial requires separate control over the evaluation material. This checkout contains the public answer key for the rehearsal.

See the [independent arithmetic, source matching and custody checks](rehearsal-checks.md) for the calculation, limits of the catalog evidence and recovery after a failed release.

## Signals Engineer handoff

Before replay, send only the [overview and staged delivery](send-review.md#before-sending). After the independent exercise, use the [comparison brief](../../docs/two-domain-comparison-brief.md), [source plan](source-plan.md), [decision sheet](../../output/pdf/comparison-decision.pdf) and [charter worksheet](charter.md) to choose the claim, native baselines, two authorized observations, effective resolution, uncertainty and a misleading case before admitting real data.

For a [paired review](send-review.md#when-the-reply-arrives), keep the completed [review record](reviewer/review-record.md) and both verification files. For a single bundle, keep the following notes with its verification file.

| Reviewer records | Evidence |
| --- | --- |
| Setup | Date, reviewer, commit, platform, setup commands and any manual fixes |
| Replay | Retained digest, command, verification file with attempt IDs, outcome and discrepancies |
| Reuse on B | Steps reused, work repeated and clarification required |
| Effort | Observed time for setup and review, if captured. Leave unobserved values open. |
