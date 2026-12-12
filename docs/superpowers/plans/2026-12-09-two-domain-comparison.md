# First two-domain comparison implementation plan

**Draft for Signals Engineer review · December 9, 2026 · Updated December 12 · [Delivered work](../../../plans/implementation-order.md#what-has-shipped)**

**Goal.** Take one interpretation the engineer trusts on an acoustic channel record, apply it to a second domain under a rule fixed in advance, and identify where that interpretation holds or breaks. The deliverable is a side-by-side case report that a colleague can reproduce and challenge. [One-page comparison brief](../../two-domain-comparison-brief.md) · [Transcript review](../../../reviews/2026-12-09-signals-engineer-intent.md)

**Architecture.** Use W0's local store, single-record operations, typed results, and explicit registry. Run each approved observation separately. A small experiment script binds the roles A, B, and counterexample to immutable input and run IDs. A separate evaluation step joins the sealed predictions to the reference readings. This fits the existing Python, Pydantic, xarray/Zarr, SQLite, pytest, and Ruff stack.

**Current decision.** The real comparison awaits the engineer's approval at E0. The [literature review](../../../reports/Comparing%20acoustic%20and%20HF%20delay%20profiles.md) and [source plan](../../../experiments/first_comparison/source-plan.md) identify provisional sources. The [roadmap](../../../plans/implementation-order.md#before-the-signals-engineer-meeting) tracks the independent rehearsal. The [W0 workbench](../../../build_pack/prds/PRD-W0-workbench.md) computes a weighted width on supplied point weights. Estimating a profile from a raw recording requires a separate method and validation.

## Engineering rehearsal status

Both [rehearsals](../../../experiments/first_comparison/README.md) use public arithmetic examples. The [case parser](../../../experiments/first_comparison/ingest.py) and [frozen rule](../../../experiments/first_comparison/charter.yaml) are scoped to `synthetic-engineering-v1`. The control reuses A with a different declared resolution. Keep these fixtures intact. An approved real comparison needs its own dated charter, authorized inputs and tests for the agreed conventions.

| Implemented step | What the software demonstrates |
| --- | --- |
| E0 · [Worksheet](../../../experiments/first_comparison/charter.md) and example rule | The fixture compares the width interval with the declared resolution. Its numbers and decision rule have no scientific approval. |
| E1 · [Ingestion](../../../experiments/first_comparison/ingest.py) | Preserve native samples and lineage. Convert supported densities using bin widths and reject missing units and ambiguous conventions. |
| E2 · [Execution](../../../experiments/first_comparison/run.py) | Bind A, B and the dependent control to separate runs. Seal the inputs, task, predictions and software inventory without the answer key. |
| E3 · [Reproduction](../../../experiments/first_comparison/reproduce.py) | Check the retained digest with `--expected-sha256`, verify the software and compare exact results including inline values. Keep attempt IDs and discrepancies. |
| E4 · [Report](../../../experiments/first_comparison/report.py) | Without the key, both reports are inconclusive. With the key, the default supports the fixture claim. The [equal-width case](../../../experiments/first_comparison/README.md#same-width-different-profiles) stays inconclusive because the control cannot be resolved with confidence. |

## Experiment design

| Choice | Proposal to take to the engineer |
| --- | --- |
| Question and direction | Can the definition of RMS delay spread and the rule used to interpret it on A give a defensible reading on B at B's effective resolution? Start with a water-acoustic channel profile on A and an HF channel-sounding profile on B. If the engineer replaces the descriptor or pair, revise the brief and scoring rule before opening the target reference. |
| Evidence | One approved source per domain with its native output, units, processing conventions, resolution, and provenance. Also select a misleading example. It may be an existing record or a documented alternate view of an input. A derived view retains its parent ID and counts as the same observation. The archived alternative is room acoustics and laboratory RF. Results apply to the pair actually used. [Alternative testbed](../../../archive/plan2.md#L428) |
| Baseline and reference | Preserve each domain's ordinary reading and how it was obtained. Use the acoustic evidence to state the candidate rule. Collect the HF native reading before revealing the cross-domain output. Record whether the check is an independent measurement, simulator truth, or expert interpretation, and whether it shares data or processing with the candidate. |
| What is fixed | Quantity definition and units, admissible weights and masks, interpretation rule, minimum metadata, resolution/uncertainty treatment, reference comparison rule, and expected behavior on the misleading case. The engineer sets any numerical bounds from the actual measurement. Record these in a dated charter before viewing held-out answers. |
| Success criteria | A second engineer reproduces the observations, computed quantities, decision and evidence trail. The scientific report gives a reason for support, contradiction or an inconclusive finding on these cases. Also record what work carried over to B. A negative or inconclusive finding can complete the experiment. |

A pair of records tests the applicability of one interpretation. Testing a learned representation's benefit would require a subsequent study with independent cases, held-out data, and a domain-only baseline. Equality of the two width values has no special significance.

## Build sequence

E0–E4 here are workflow steps for one comparison. The [evaluation protocol](../../../build_pack/03_evaluation_protocol.md#1-three-levels-of-demonstration) uses E0–E2 for evidence levels. Completing all five steps on a synthetic fixture still gives only contract-level evidence.

| Task | Depends on | Owner role | Exit evidence |
| --- | --- | --- | --- |
| E0 · Select the claim and cases | One-page brief | Signals Engineer and experiment lead | Dated charter, two case references, counterexample, reference custodian, and comparison rule |
| E1 · Preserve the observations | E0 for real cases | Domain contributors and workbench engineer | Verified immutable records with units, processing histories, and per-case resolution |
| E2 · Freeze and run the comparison | E1 plus frozen E0 rule | Workbench engineer | A and B run IDs, counterexample result, and sealed outputs with no reference-only fields |
| E3 · Verify and reproduce | E2 | Second engineer | Reproduction from a clean directory, with semantic differences and provenance gaps visible |
| E4 · Unblind, interpret, decide | E2, recorded E3 verification | Signals Engineer and reference custodian | Side-by-side report, scoped outcome, reusable steps, and next decision |

### E0 · Choose a claim the engineer would use

- [ ] Use the [brief](../../two-domain-comparison-brief.md) to capture the engineer's interpretation of A in their own terms. Identify a disconfirming observation, a misleading case and a reusable judgment or processing step on B. Revise or defer the proposal if it lacks value.
- [ ] Use the [meeting sheet](../../../output/pdf/comparison-decision.pdf) to choose a retrospective consistency check or a held-out test. Match each reference to the exact observation. Account for overlapping releases and shared processing. If the question calls for an unseen target, keep the public HF examples for preparation.
- [ ] Complete a dated copy of the [worksheet](../../../experiments/first_comparison/charter.md). Record permission and opaque source locators. Fix the rule, abstention conditions and criteria for support, contradiction and insufficient evidence before viewing B's answer. Keep unresolved bounds open.
- [ ] Have the custodian separately version B's native reading and the expected control outcome. Record prior exposure, readers and release timing. Prior knowledge of B makes the exercise retrospective. A blind study would need fresh evidence.

### E1 · Preserve the approved observations

- [ ] Confirm native units, processing history, measurement or simulation basis, sampling, window, mask, effective resolution and known uncertainty. Record source IDs and any common parents. An alternate view remains the same observation.
- [ ] Test the smallest ingest change justified by the approved sources. Preserve the originals through the W0 store and record each conversion. Require the appropriate bin widths for densities. Refuse uncalibrated images or ambiguous logarithmic displays. Return to E0 if only raw time series are available.

### E2 · Apply the frozen rule and seal the outputs

- [ ] Test role bindings, input eligibility and unavailable quantities against the approved design. Use `profile.weighted_rms_width` only on point weights. If normalized width is omitted for lack of a reference time, preserve the partial answer and assess the requested physical width separately. A different quantity needs a specified unit and native baseline.
- [ ] Keep only permitted inputs and metadata in the execution store. Check that reference-only fields cannot enter the worker or bundle. Record inputs, run and output IDs, task, rule, parameters, code, pack and dependency versions. Retain the prediction digest separately before release. A worker failure stops evaluation.

### E3 · Check the meaning of replay

- [ ] Have a second engineer work from the sealed bundle, independently retained digest, matching software and authorized inputs in a clean directory. Record commands, attempt IDs and discrepancies. Check role assignments, inline values, units, origins, answer and applicability states, output identity and the frozen interpretation.
- [ ] Resolve any mismatch before unblinding. Keep exact replay checks separate from the scientific agreement criterion. Record steps reused on B, rework, clarification and any observed effort using the [handoff record](../../../experiments/first_comparison/README.md#signals-engineer-handoff).

### E4 · Unblind and produce the decision record

- [ ] After verification, have the custodian release the versioned readings. Show A, B and the control side by side with native methods, shared-rule predictions, units, resolution, uncertainty, ambiguity and links to source and run IDs. Record how independent each check was. Agreement with one expert is scoped to that expert.
- [ ] Apply the frozen rubric. Record **supported for these cases** when B meets the agreed criterion and the control behaves as predicted. Record **contradicted for these cases** for a comparable conflict, including unwarranted confidence on the control. Record **inconclusive** when missing evidence, resolution or reference quality prevents adjudication. A broken seal, failed replay or leaked reference invalidates the evaluation and requires engineering review.
- [ ] Keep the charter, source locators, prediction digest, replay record and report in an approved location. The Signals Engineer decides whether to repeat on independent observations, revise the claim or stop. Reconcile that decision with the [conditional work on the roadmap](../../../plans/implementation-order.md#next-experiment).

## Verification for the implementer

Follow the [locked setup](../../../README.md#running-the-w0-workbench). From the checkout root, run the focused checks and then the [repository gate](../../../AGENTS.md).

```sh
.venv/bin/python -m pytest -q tests/test_first_comparison.py tests/test_adversarial_comparison.py tests/test_comparison_checks.py tests/test_runs.py tests/test_cli.py
```

For handoff changes, also [exercise both bundles through the reviewer helper](../../../experiments/first_comparison/rehearsal-checks.md#reproduce-the-checks). The shell test runs separately from pytest in CI. Keep the colleague's original packet and reply separate from these local checks.

Test each new behavior. Record any change to shared records, tasks, runs, results or CF rules in the [contracts](../../../build_pack/01_contracts.md) or the relevant slice PRD.
