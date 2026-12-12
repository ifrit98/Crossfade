# Reproduce the synthetic comparison

This rehearsal exercises the handoff the Signals Engineer will review. A and B are constructed delay profiles. The counterexample reuses A's samples with a different declared resolution. Two observations produce three runs.

## Make and seal the predictions

From the repository root, use a Python environment with the project's dependencies installed. The experiment modules run from the source checkout. Choose new store, bundle, reproduction and report paths for each rehearsal.

```sh
project="$(pwd -P)"
python_bin="$(python -c 'import sys; print(sys.executable)')"
export PYTHONPATH="$project${PYTHONPATH:+:$PYTHONPATH}"
work="$(mktemp -d)"
cd "$work"
seal="$("$python_bin" -m experiments.first_comparison.run --store execution --out bundle)"
echo "$seal"
```

Retain the printed SHA-256 with the experiment notes before releasing any reference. The two bundle files contain the validated task, fixture samples, resolution and uncertainty assumptions, rule version, role-to-record bindings, original runs, code hashes, Python version and resolved runtime package versions. The adjacent checksum detects damage in transit. A separately retained checksum also detects replacement of both files.

## Replay in a clean directory

Give the reviewer the bundle, the retained checksum and a checkout of the matching software. The original store and the original task and case YAML files are unnecessary for this step. Run with the Python, platform and dependency versions recorded in the bundle's `software` field. The following commands simulate the exchange locally.

```sh
review="$(mktemp -d)"
cp -R "$work/bundle" "$review/bundle"
cd "$review"
"$python_bin" -m experiments.first_comparison.reproduce \
    --bundle bundle --expected-sha256 "$seal" --out replay
```

Read `replay/verification.json` for the original and new run ID for each role. The fresh store contains the rebuilt observations, profiles, derived outputs, executed task snapshots and replay attempts. A failed comparison exits nonzero and retains the available attempt IDs and difference. A version or source mismatch stops the replay before the workers run.

## Release the fixture reference and render the report

```sh
"$python_bin" -m experiments.first_comparison.report \
    --bundle bundle --repro replay \
    --reference "$project/experiments/first_comparison/evaluation/synthetic.yaml" \
    --out comparison.md
```

Open `comparison.md` for the readings, resolution limits and evidence. Follow the original sample links for A and the counterexample to see which values they share. A missing reference or a reading without a stated basis leaves that case inconclusive. Omit `--reference` to exercise the missing-reference outcome. A declared exposure, a reference for another input, a broken seal or an unverified reproduction prevents adjudication.

## What the fixture tests

- A supplies linear per-bin weights. B supplies piecewise-constant densities and bin widths in the same time unit. Ingestion multiplies each density by its bin width and assigns the resulting mass to the supplied delay coordinate. The operation computes a point-weight RMS width across all supplied bins. Ambiguous conventions, logarithmic displays and missing units are refused.
- The fixture rule calls the width **resolved** when its lower bound exceeds the declared resolution. It calls it **below resolution** when its upper bound is at or below that resolution. An overlapping interval, missing metadata or unavailable computed width gives **indeterminate**. The interval uses the supplied absolute width uncertainty. The comparison uses the decimal values recorded in milliseconds so equality at either endpoint follows the stated rule. Zero uncertainty is an arithmetic fixture assumption.
- The report compares categorical readings on each case. One comparable conflict contradicts the fixture claim. With no conflict, missing or indeterminate evidence leaves it inconclusive. Agreement on all three roles supports the fixture claim. The alternate view contributes no independent observation.
- The optional evaluation field `uncertainty_ms` describes the reference width's absolute uncertainty. The report displays it alongside its basis and labels an absent value unavailable. Only the candidate's `width_uncertainty` enters the frozen reading rule. The supplied answer key checks arithmetic on the same samples.
- The trusted operation receives the execution store, task and permitted profile. The runner accepts no reference file. Reference custody for a real trial requires separate control over the evaluation material. This checkout contains the public answer key for the rehearsal.

## Signals Engineer handoff

Use the [comparison brief](../../docs/two-domain-comparison-brief.md) and [charter worksheet](charter.md) to choose the claim, native baselines, two authorized observations, effective resolution, uncertainty and a misleading case before admitting real data. Ask a second engineer to record what they reused on B, what they had to redo, and any clarification or time required.
