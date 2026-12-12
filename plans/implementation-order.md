# Crossfade implementation order

**December 12, 2026 · [Merged baseline](https://github.com/ifrit98/Crossfade/commit/06223cc5a2a1378ab8abfe4b6c7f2b45488f67d3)**

The next decision is whether a specific judgment the Signals Engineer makes on one record can be reused on a second. Water acoustics, HF sounding and RMS delay spread are candidates. The pair, interpretation, limits and references remain open.

## What has shipped

| On main | What a reviewer can verify |
| --- | --- |
| W0 workbench · [#3](https://github.com/ifrit98/Crossfade/pull/3) including [#4](https://github.com/ifrit98/Crossfade/pull/4) and [#5](https://github.com/ifrit98/Crossfade/pull/5) | [Run the CLI demo](../README.md#w0-cli) to follow a supplied profile from ingest through a subprocess run, replay, verification and export. |
| Synthetic comparison · [#10](https://github.com/ifrit98/Crossfade/pull/10) including [#9](https://github.com/ifrit98/Crossfade/pull/9) | [Seal predictions and replay](../experiments/first_comparison/README.md) from an archived task. Compare the inline results, lineage and interpretations before releasing the arithmetic key. |
| Reproducibility and handoff · [#11](https://github.com/ifrit98/Crossfade/pull/11) | [Locked setup and CI](../.github/workflows/ci.yml) exercise a clean-directory replay. The [summary fixture](../build_pack/prds/PRD-W0-workbench.md) preserves upstream assertions and flags missing units and ambiguous names. |
| Information loss · [#12](https://github.com/ifrit98/Crossfade/pull/12) | [Reveal the profiles](../experiments/first_comparison/README.md#same-width-different-profiles) to see what equal means and widths conceal and when a reading becomes indeterminate. |

Both rehearsals use constructed samples and public answer keys. Successful replay checks the software. Independent reproduction by a colleague, useful work saved on B and scientific agreement on authorized observations remain unverified.

## Before the Signals Engineer meeting

1. **Evidence review complete.** The [field studies and source assessment](../reports/Comparing%20acoustic%20and%20HF%20delay%20profiles.md) distinguish RMS spread from duration, peak separation and physical attribution. The engineer still needs to identify the judgment worth testing.
2. **Catalog screening complete.** The [source plan](../experiments/first_comparison/source-plan.md) identifies an acoustic channel estimate and two overlapping HF releases. Internal use, file conventions, resolution, uncertainty, reference independence and the actual observations remain open. The [W2 data candidates](../build_pack/06_data_and_simulators.md#2-public-data-candidates-for-the-reality-gate) serve a separate purpose.
3. **Next, arrange an independent synthetic replay.** Have a second engineer follow the [handoff](../experiments/first_comparison/README.md#signals-engineer-handoff) using a matching platform, the same commit, the bundle and a separately retained digest. Keep the verification file and log what they reused on B, repeated or needed help with. Record time only if observed.

## At the meeting

Use the [one-page brief](../docs/two-domain-comparison-brief.md) and the offline walkthrough. Before revealing the shapes, ask what the two numbers tell the engineer and when they would withhold judgment. Then identify a native reading they trust, what could disprove its reuse and which work a colleague could carry over.

Use the [decision sheet](../output/pdf/comparison-decision.pdf) to record whether a retrospective check would help, whether an unseen target is required, or why the proposed pair needs revision. Complete the [charter worksheet](../experiments/first_comparison/charter.md) or record why the comparison needs revision or deferral. If the preferred pair is unavailable, discuss room acoustics and laboratory RF as a separate candidate. Keep the native reading for B and the expected control outcome with the custodian.

## Next experiment

Follow the [build plan](../docs/superpowers/plans/2026-12-09-two-domain-comparison.md#build-sequence) for owners and exit evidence. After approval, preserve the native observations, apply the frozen rule, seal the predictions, obtain independent replay, then release references and record a scoped decision. The engineer can repeat, revise or close the hypothesis. A pair cannot establish learned transfer.

| Conditional work | What would justify starting it |
| --- | --- |
| [W1 · Estimation from simulated time series](../build_pack/prds/PRD-W1-first-task.md) | Reconcile the case decision with the proposed task. Confirm the target, simulator, available metadata and classical baselines with the domain lead. |
| [W2 · Learned transfer](../build_pack/prds/PRD-W2-transfer-charter.md) | W1 baselines and a preregistered comparison with independent evidence, pairing rules and frozen held-out membership before pretraining. |
| [W3 · Output-only adapter](../build_pack/prds/PRD-W3-output-only-adapter.md) | Independently, identify the source system, export format and permitted use under ADR-25. |
| [Internal AI tooling](../build_pack/prds/PRD-internal-ai-tools.md) | A separate sponsor, employee workflow and acceptance criteria. The comparison makes no deployment decision. |
