# 04. Slices

W0 and both [synthetic rehearsals](../experiments/first_comparison/README.md) have shipped. The [implementation order](../plans/implementation-order.md) tracks current work. Estimates and staffing below are September planning assumptions **[P]**. Timing remains open.

## Dependency map

```text
W0 ──┬──▶ Engineer-selected comparison ──▶ decision on W1 ──▶ possible W2 trial
     └──▶ W3 only with an authorized export (ADR-25)
```

The [comparison](../docs/superpowers/plans/2026-12-09-two-domain-comparison.md) tests a proposed interpretation on two supplied profiles. Its decision informs the W1 quantity and W2 design. W1 would estimate quantities from simulated time series. W2 would test a learned intervention against baselines on held-out data. The [evaluation protocol](03_evaluation_protocol.md) distinguishes the evidence each can provide.

## The slices

| Slice | Deliverable | Gate | Original estimate | Status or dependencies |
|---|---|---|---|---|
| W0 Workbench | Ingest a supplied profile, compute T0, preserve units and lineage, replay and refuse reconstruction on a summary record | W0 acceptance tests pass offline | 2 to 3 weeks, one engineer | [Merged](prds/PRD-W0-workbench.md) |
| [W1 First task](prds/PRD-W1-first-task.md) | Estimate RMS delay spread and arrival count from simulated beam time series. Evaluate cepstral and autocorrelation estimators with bootstrap uncertainty, grouped splits and leakage checks | Characterize classical error | 4 to 6 weeks, two people | Revisit after the comparison. Confirm the [W1 inputs](05_decision_register.md#inputs-that-unblock-w1) |
| [W2 Transfer charter](prds/PRD-W2-transfer-charter.md) | Test self-supervised pretraining and dense shared/private models against baselines using an independent multimode HF simulator. Preregister each descriptor trial and report typed uncertainty | A scoped claim in any direction | 8 to 12 weeks, two to three people | W1 complete, test membership frozen before pretraining, pairing basis agreed and independence documented |
| W3 Output-only adapter | Import one system's summaries for read-only comparison and flag duplicate evidence | Delivery | 2 to 3 weeks, parallel to W1 | Named system, export format and permission |
| Later: routing | Dense versus routed ablation with deploy-time features | Only after W2 shows a dense arm worth beating | Deferred | W2 result |
| Later: explanations | LLM over records; pack-metadata drafts for human approval | After W1 records are stable | Deferred | Stable `Run` and `Report` |
| Later: fusion | Numerical combination under a declared dependence model | After a use case exists | Deferred | A use case |

## What each gate refuses

- **W0:** any anonymous tensor; any record without explicit capabilities; any fabricated default for a missing unit, reference scale or convention; any assessment that coerces `unknown` to `supported`.
- **W1:** any learned-arm result without ladder arms 1 and 2; any random-window split; any oracle coordinate on the reference or learned path; any estimator without a typed uncertainty or an explicit `unavailable`.
- **W2:** any gain measured on one simulator relabeled; any missing independence statement; any pretraining before test membership is frozen; any calibration claim validated only on the training cells; any claim from an `invalid` or `incomplete` report.
- **W3:** any write to upstream processing; any duplicate evidence counted twice; any upstream confidence relabeled as a Crossfade estimate.

## Why these merges

- S00, S01 and S02 from v0.2 are tested by the same T0 demo and the v0.2 pack already says to build them together. Splitting them produced three PRDs for one fixture.
- S07 (uncertainty) is not a slice. Every estimator in W1 and W2 carries a typed uncertainty or an explicit `unavailable`; shipping one without it violates CF-08.
- S05 (SSL arm) and S06 (transfer trial) are two arms of one preregistered charter and are meaningless apart.
- S04 (bench) is inside W1 because a bench with only synthetic metric fixtures is a unit test, not a deliverable. Its synthetic fixtures are W1's first tests.

## Team

One person on packs and estimators (the sonar lead's domain), one on the core and bench, and from W2 one on models. Nothing in W0 to W3 needs more, and adding a fourth person before W2 would be spent on coordination.
