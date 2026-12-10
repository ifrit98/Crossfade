# First two-domain comparison implementation plan

**Current Crossfade build priority · Draft for Signals Engineer review · December 9, 2026**

**Goal.** Take one interpretation the engineer trusts on an acoustic channel record, apply it to a second domain under a rule fixed in advance, and identify where that interpretation holds or breaks. The deliverable is a side-by-side case report that a colleague can reproduce and challenge. [One-page comparison brief](../../two-domain-comparison-brief.md) · [Transcript review](../../../reviews/2026-12-09-signals-engineer-intent.md)

**Architecture.** Use W0's local store, single-record operations, typed results, and explicit registry. Run each approved observation separately. A small experiment script binds the roles A, B, and counterexample to immutable input and run IDs. A separate evaluation step joins the sealed predictions to the reference readings. This fits the existing Python, Pydantic, xarray/Zarr, SQLite, pytest, and Ruff stack.

**Starting point.** W0 is merged on `main`. It can compute a weighted width on a supplied point-weight profile. It does not turn a raw recording into a validated channel estimate. Start implementation from merged `main` and record the revision used. The planning checkout is a documentation branch. [Reviewed implementation](https://github.com/ifrit98/Crossfade/tree/8bb0629d4ef445177b7441d84ea94a8330661333) · [W0 requirements](../../../build_pack/prds/PRD-W0-workbench.md)

## Engineering rehearsal status

The synthetic rehearsal exercises ingestion, sealing, exact replay and reporting. Its two constructed profiles and one dependent control test the software. The checkboxes below track the full comparison, including scientific acceptance on the real pair.

| Stage | Available for review | Still needs a person or real observations |
| --- | --- | --- |
| E0 | Charter worksheet and an executable fixture rule | The Signals Engineer selects the claim, authorized cases, limits and reference custodian. |
| E1–E2 | Verified native and derived records, explicit role bindings and sealed predictions | Domain contributors establish the native conventions, resolution and uncertainty for the real inputs. |
| E3 | Clean-directory replay with a recorded attempt per role and an integrity check | A second engineer follows the handoff and records what they reused, redid or needed help with. |
| E4 | A fixture report exercises agreement, conflict, inconclusive evidence and invalid evaluation | The custodian releases the real readings and the Signals Engineer decides whether to repeat, revise or stop. |

The [handoff instructions](../../../experiments/first_comparison/README.md) reproduce the engineering rehearsal. The E1–E4 acceptance tests share `tests/test_first_comparison.py`; run `python -m pytest -q tests/test_first_comparison.py tests/test_runs.py tests/test_cli.py` for the experiment and its W0 integration.

## Experiment design

| Choice | Proposal to take to the engineer |
| --- | --- |
| Question and direction | Can the definition of RMS delay spread and the rule used to interpret it on A give a defensible reading on B at B's effective resolution? Start with a water-acoustic channel profile on A and an HF channel-sounding profile on B. If the engineer replaces the descriptor or pair, revise the brief and scoring rule before opening the target reference. |
| Evidence | One approved source per domain with its native output, units, processing conventions, resolution, and provenance. Also select a misleading example. It may be an existing record or a documented alternate view of an input. A derived view retains its parent ID and counts as the same observation. The archived alternative is room acoustics and laboratory RF. Results apply to the pair actually used. [Alternative testbed](../../../archive/plan2.md#L428) |
| Baseline and reference | Preserve each domain's ordinary reading and how it was obtained. Use the acoustic evidence to state the candidate rule. Collect the HF native reading before revealing the cross-domain output. Record whether the check is an independent measurement, simulator truth, or expert interpretation, and whether it shares data or processing with the candidate. |
| What is fixed | Quantity definition and units, admissible weights and masks, interpretation rule, minimum metadata, resolution/uncertainty treatment, reference comparison rule, and expected behavior on the misleading case. The engineer sets any numerical bounds from the actual measurement. Record these in a dated charter before viewing held-out answers. |
| Success criteria | **Engineering:** a second engineer reproduces the observations, computed quantities, decision, and evidence trail. **Scientific:** report supported for these cases, contradicted for these cases, or inconclusive, with a reason. Also record what work carried over to B. A negative or inconclusive finding can complete the experiment. |

A pair of records tests the applicability of one interpretation. Testing a learned representation's benefit would require a subsequent study with independent cases, held-out data, and a domain-only baseline. Equality of the two width values has no special significance.

## Build sequence

Proposed paths below are relative to the implementation checkout. E0 is the first task. Synthetic fixtures can exercise E1–E3 while records or expert input are pending. Only the engineer-selected pair can answer the scientific question.

| Task | Depends on | Owner role | Exit evidence |
| --- | --- | --- | --- |
| E0 · Select the claim and cases | One-page brief | Signals Engineer and experiment lead | Dated charter, two case references, counterexample, reference custodian, and comparison rule |
| E1 · Preserve the observations | E0 for real cases | Domain contributors and workbench engineer | Verified immutable records with units, processing histories, and per-case resolution |
| E2 · Freeze and run the comparison | E1 plus frozen E0 rule | Workbench engineer | A and B run IDs, counterexample result, and sealed outputs with no reference-only fields |
| E3 · Verify and reproduce | E2 | Second engineer | Reproduction from a clean directory, with semantic differences and provenance gaps visible |
| E4 · Unblind, interpret, decide | E2, recorded E3 verification | Signals Engineer and reference custodian | Side-by-side report, scoped outcome, reusable steps, and next decision |

### E0 · Choose a claim the engineer would use

- [ ] Use the [brief](../../two-domain-comparison-brief.md) to select the pair, direction, quantity, and counterexample. Capture the engineer's interpretation of A in their own terms. Ask what observation would change it. If the proposed comparison has little value, substitute a better one here.
- [ ] Create `experiments/first_comparison/charter.md` and `cases.yaml`. The charter specifies one primary claim, decision rule, applicability limits, comparison criterion for each reference type, and the intended productivity observation. The case manifest records role, source locator, permission to use it, and reference custodian. Use opaque locators for private material.
- [ ] Have the custodian record and version B's native reading and the expected handling of the counterexample separately from execution inputs. Define who sees each and when it can be unblinded. If the analyst already knows B's reference, record that exposure and call the exercise retrospective. A future blind trial needs fresh evidence.
- [ ] **Gate:** A reviewer can tell what would support, contradict, or leave the claim inconclusive without seeing either computed answer. Missing data and unresolved thresholds stay explicit. If no suitable pair is available, report the data dependency and continue only with the labeled engineering fixture.

### E1 · Make two inspectable scientific records

- [ ] Create `experiments/first_comparison/ingest.py` and `tests/test_first_comparison.py`. Use `Store.put` and `Store.get` to retain each native artifact and produce a derived record when a conversion is necessary. Record domain, source and parent IDs, original and canonical units, weight convention, window or acquisition settings, effective delay resolution, and known uncertainty. Label simulated and measured cases.
- [ ] For the proposed descriptor, accept a supplied delay profile only when its delay axis and weights are interpretable. Distinguish linear energy per bin, density per unit delay, and logarithmic displays. Convert only with sufficient metadata and a recorded transformation. Missing bin widths for a density or an image with no axis calibration gets an explicit limitation. If only raw time series are available, return to E0 to select a trusted native profile or separately scope its derivation.
- [ ] Test a physically equivalent profile expressed in two time units, an unknown weight convention, a missing unit, and a counterexample derived from A. Assert equivalent physical width in the first case, explicit refusal where the definition is unavailable, and preserved common lineage in the last case. `python -m pytest -q tests/test_first_comparison.py` should pass against synthetic fixtures.

### E2 · Apply the frozen rule and seal the outputs

- [ ] Create `experiments/first_comparison/run.py` with a single invocation for the experiment, `python -m experiments.first_comparison.run --cases CASES --charter CHARTER --store STORE --out BUNDLE`. It resolves the case records, runs the chosen task on each eligible case, and writes a manifest assigning roles to input IDs, run IDs, and source parents. Validate missing or repeated roles. Retain legitimate shared parents and flag dependence.
- [ ] Use the existing `profile.weighted_rms_width` operation only for the point-weight convention it supports. For the RMS candidate, use its typed `rms_width` with its time unit. If no reference time was supplied, W0 may report a partial answer because normalized width was omitted. Record that status and assess the availability of the requested quantity separately. Keep physical spread, measurement resolution, and reference uncertainty as distinct fields. If E0 selects another descriptor, add an operation only after the engineer specifies its ordinary baseline and unit.
- [ ] Give the worker an execution-only store containing the allowlisted source records and permitted metadata. Keep reviewer interpretations, generating truth, and expected outcomes in the custodian's separate evaluation files. Archive the canonical task, rule and parameters, input and output identities, executing pack and code identity, and the resolved dependency manifest beside the run bundle. Seal the prediction manifest with a digest before unblinding.
- [ ] Add `tests/test_first_comparison.py`. Put a distinctive reference-only marker in the evaluation fixture and assert it is absent from worker inputs, store, and sealed output. Test role binding, an unavailable requested quantity, and propagation of a worker failure. `python -m pytest -q tests/test_first_comparison.py` should pass. A failed run is a delivery issue to repair or report separately from a scientific result.

### E3 · Check the meaning of replay

- [ ] Create `experiments/first_comparison/reproduce.py` and `tests/test_first_comparison.py`. Offer `python -m experiments.first_comparison.reproduce --bundle BUNDLE --out REPRO`. Rehydrate the captured task and input records through the existing runner, in a fresh directory with the recorded software available. Resolve the task from the bundle, independent of its original filename. Verify the stored digests and fail explicitly if a dependency or source is unavailable.
- [ ] Compare the requested inline quantities, units, origins, answer and applicability states, output record identities, case assignments, and frozen interpretation. Check the semantic payload of the comparison even if an operation produced zero output records. Preserve the replay attempt IDs and differences. An agreed numerical tolerance for judging the science belongs to E4. For this deterministic, pinned software replay use the exact contract.
- [ ] Test moving the bundle and removing the original YAML, a changed inline value with identical output lists, and a unit or semantic manifest change with identical payload bytes. A second engineer follows `experiments/first_comparison/README.md` using only the bundle, the declared software, and authorized inputs. Record the command and outcome. `python -m pytest -q tests/test_first_comparison.py` should accept the unchanged case and identify each injected discrepancy.
- [ ] Limit any core change to a defect these checks exercise. Cover a shared fix in `tests/test_runs.py` and update `build_pack/01_contracts.md` if the contract changes. The experiment bundle can supply a portable task and two independent input runs without introducing a new public framework.

### E4 · Unblind and produce the decision record

- [ ] Add `experiments/first_comparison/report.py` and `tests/test_first_comparison.py`. Combine the sealed outputs and the separately released references. Show A, B, and the counterexample side by side. Give each case its native reading and basis, shared-rule result and units, resolution, uncertainty, ambiguity, and links to run and source IDs. Describe what a domain expert could infer from each observation before seeing the reference.
- [ ] Apply the E0 rubric. Record **supported for these cases** when the B interpretation meets its reference criterion and the misleading case is handled as predicted. Record **contradicted for these cases** when adequate, comparable evidence conflicts with the frozen prediction, including a spurious confident reading on the misleading case. Record **inconclusive** when resolution, missing metadata, or reference quality prevents adjudication. An expert reading can establish agreement with that expert. Record the strength of that evidence in the conclusion. A broken replay or leaked reference makes the evaluation invalid and sends it back to E2/E3.
- [ ] Test each outcome on synthetic evaluation records, including a missing reference and a tampered prediction digest. Ask the second engineer what they reused, redid, or had to ask about on B. Record observed steps or elapsed effort if available. Publish the scoped result in the approved location, with shareable metadata in the repository.
- [ ] **Decision:** the Signals Engineer chooses whether to repeat on independent records, change the quantity or conditions, or close the hypothesis. Reconcile the finding with the existing [W1 first-task PRD](../../../build_pack/prds/PRD-W1-first-task.md) and [W2 transfer charter](../../../build_pack/prds/PRD-W2-transfer-charter.md) before expanding either. W3 retains its independent requirement for a named export. Keep the [company AI tooling proposal](../../../build_pack/prds/PRD-internal-ai-tools.md) on its own sponsorship and acceptance path.

## Verification for the implementer

Run the focused tests as each task lands, then run the repository gate against the merged implementation. Include the new experiment scripts in the lint and format targets.

```sh
ruff check crossfade packs tests experiments/first_comparison
ruff format --check crossfade packs tests experiments/first_comparison
python -m pytest -q
```

Retain the signed-off charter revision, authorized source locators, sealed prediction digest, clean-directory replay record, and adjudicated report together. The **first action** is the two-record discussion with the Signals Engineer. The first engineering change is the smallest ingest test that discussion justifies.
