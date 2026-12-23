# Crossfade implementation order

**December 22, 2026 · [Current handoff](../HANDOFF.md) · [Original roadmap](https://github.com/ifrit98/Crossfade/pull/13) · [Source pinned in the December 12 reviewer packet](https://github.com/ifrit98/Crossfade/commit/06223cc5a2a1378ab8abfe4b6c7f2b45488f67d3)**

**Development paused pending the Signals Engineer’s reply or blocker.** For the independent exercise, send the [overview without results](../output/pdf/signals-engineer.pdf) alongside the [appropriate delivery](../experiments/first_comparison/send-review.md#before-sending). Save this roadmap for later.

The next decision is whether a specific judgment the Signals Engineer makes on one record can be reused on a second. Water acoustics, HF sounding and RMS delay spread are candidates. The pair, interpretation, limits and references remain open.

## What has shipped

| On main | What a reviewer can verify |
| --- | --- |
| W0 workbench · [#3](https://github.com/ifrit98/Crossfade/pull/3) including [#4](https://github.com/ifrit98/Crossfade/pull/4) and [#5](https://github.com/ifrit98/Crossfade/pull/5) | [Run the CLI quickstart](../QUICKSTART.md) to follow an upstream summary from ingest through a subprocess run, replay, verification and export. |
| Synthetic comparison · [#10](https://github.com/ifrit98/Crossfade/pull/10) including [#9](https://github.com/ifrit98/Crossfade/pull/9) | [Seal predictions and replay](../experiments/first_comparison/README.md) from an archived task. Compare the inline results, lineage and interpretations before releasing the arithmetic key. |
| Reproducibility and handoff · [#11](https://github.com/ifrit98/Crossfade/pull/11) | [Locked setup and CI](../.github/workflows/ci.yml) exercise a clean-directory replay. The [summary fixture](../build_pack/prds/PRD-W0-workbench.md) preserves upstream assertions and flags missing units and ambiguous names. |
| Information loss · [#12](https://github.com/ifrit98/Crossfade/pull/12) | [Reveal the profiles](../experiments/first_comparison/README.md#same-width-different-profiles) to see what equal means and widths conceal and when a reading becomes indeterminate. |
| Source assessment · [#14](https://github.com/ifrit98/Crossfade/pull/14) | Trace the [candidate measurements](../experiments/first_comparison/source-plan.md) to their public descriptions and identify what the engineer and custodian still need to establish. |
| Reviewer packet · [#15](https://github.com/ifrit98/Crossfade/pull/15) | Follow the [staged replay](../experiments/first_comparison/reviewer/README.md) through the pause for first impressions and the three-file reply. |
| Arithmetic and reference checks · [#16](https://github.com/ifrit98/Crossfade/pull/16) | [Reproduce the checks](../experiments/first_comparison/rehearsal-checks.md#reproduce-the-checks) for both examples, including a swapped reference and a broken seal. |
| Handoff guidance · [#17](https://github.com/ifrit98/Crossfade/pull/17) | Follow the [sender checklist](../experiments/first_comparison/send-review.md) for packet identity, release order and reply checks. |
| Fixed Linux runtime · [#18](https://github.com/ifrit98/Crossfade/pull/18) | [Build the image and seal both examples](../experiments/first_comparison/container/README.md) with separate runtime evidence. |
| Offline reviewer · [#19](https://github.com/ifrit98/Crossfade/pull/19) | [Replay, pause and evaluate](../experiments/first_comparison/container/REVIEW.md) using PowerShell or a POSIX shell. |
| Qualification tooling · [#20](https://github.com/ifrit98/Crossfade/pull/20) | [Compare operator receipts](../experiments/first_comparison/container/QUALIFICATION.md) for one unchanged transfer. CI checks two empty image stores on one Linux runner. |
| Docker Desktop · [#21](https://github.com/ifrit98/Crossfade/pull/21) | Verify the loaded configuration or manifest digest. Both launchers and a cold POSIX run passed on a Mac with a local build. |
| Cross-host replay · [#22](https://github.com/ifrit98/Crossfade/pull/22) | [One Linux-produced transfer](../experiments/first_comparison/container/LINUX-MACOS.md#verified-run-at-520dcbf) passed on a separate Linux x64 VM and an Apple silicon Mac. |
| Operator documentation · [#23](https://github.com/ifrit98/Crossfade/pull/23) | Trace the [implemented architecture](../ARCHITECTURE.md), follow the [quickstart](../QUICKSTART.md) and choose a [runbook](../RUNBOOKS.md). |
| Offline reply verification · [#24](https://github.com/ifrit98/Crossfade/pull/24) | [Check both digests and six replay links](../experiments/first_comparison/send-review.md#verify-a-completed-reply-offline) against the exact ZIP or container issuance. Read the notes separately. |

Both rehearsals use constructed samples and public answer keys. Successful replay checks the software. Independent reproduction by a colleague, useful work saved on B and scientific agreement on authorized observations remain unverified.

## Before the Signals Engineer meeting

1. **Evidence review complete.** The [field studies and source assessment](../reports/Comparing%20acoustic%20and%20HF%20delay%20profiles.md) distinguish RMS spread from duration, peak separation and physical attribution. The engineer still needs to identify the judgment worth testing.
2. **Catalog screening complete.** The [source plan](../experiments/first_comparison/source-plan.md) identifies an acoustic channel estimate and two overlapping HF releases. Internal use, file conventions, resolution, uncertainty, reference independence and the actual observations remain open. The [W2 data candidates](../build_pack/06_data_and_simulators.md#2-public-data-candidates-for-the-reality-gate) serve a separate purpose.
3. **Independent replay pending.** Use the [sender checklist](../experiments/first_comparison/send-review.md) and the guide for the chosen delivery. Keep both verification files, the first reading and the account of reuse, rework and clarification on B. Record time only if observed. Local rehearsals cannot supply this evidence.

## Evidence to preserve while awaiting the reply

The [pre-replay checks](../experiments/first_comparison/rehearsal-checks.md) are complete for the synthetic examples and public catalog descriptions. Keep the issued packet, source revision and digests fixed. An independent review is still pending.

| Check | Finding | Next decision |
| --- | --- | --- |
| Independent arithmetic | The [regression tests](../tests/test_comparison_checks.py) compare all six role entries with exact raw moments and check a change of delay origin and weight scale. Both controls reuse A. | Ask which inference the reviewer trusts and which requires the original samples. |
| Source matching | The HF archives overlap in dates. The example and RMS product times differ. No unique join or independent reference was established. | Obtain the exact sounding and processing lineage from the custodian before matching a reference. |
| Reference custody | Both fixtures reject swapped target references, declared exposure and broken seals. The [failure rehearsal](../experiments/first_comparison/rehearsal-checks.md#failure-rehearsal) records what to preserve and when to start over. | Confirm actual readers, exposure and release timing with the custodian. |

**Portable replay.** Confirm the recipient's environment and the exact release before issuing a separate staged handoff. [Preserve the tested Linux transfer](../RUNBOOKS.md#qualify-one-portable-release) for a later Windows run. A rebuild starts a new series. The two regular CI engines share a host. For an unqualified target, use the [matching-host procedure](../experiments/first_comparison/send-review.md#reissue-on-a-different-host) where supported.

Wait for the reply before attributing any time savings. Wait for E0 before selecting records, defining physical thresholds, admitting real data or changing the measurement method.

## At the meeting

Start with the engineer’s saved first reading. Evaluation generates a walkthrough. Ask whether they opened it and what they had seen before recording their notes. Discuss what the summary alone justified, which samples or instrument details mattered and when they would withhold judgment. Use the [decision brief](../docs/two-domain-comparison-brief.md) to identify a native reading they trust, what could disprove its reuse and which work a colleague could carry over.

Use the [decision sheet](../output/pdf/comparison-decision.pdf) to record whether a retrospective check would help, whether an unseen target is required, or why the proposed pair needs revision. Complete the [charter worksheet](../experiments/first_comparison/charter.md) or record why the comparison needs revision or deferral. If the preferred pair is unavailable, discuss room acoustics and laboratory RF as a separate candidate. Keep the native reading for B and the expected control outcome with the custodian.

## Next experiment

Follow the [build plan](../docs/superpowers/plans/2026-12-09-two-domain-comparison.md#build-sequence) for owners and exit evidence. After approval, preserve the native observations, apply the frozen rule, seal the predictions, obtain independent replay, then release references and record a scoped decision. The engineer can repeat, revise or close the hypothesis. A pair cannot establish learned transfer.

| Conditional work | What would justify starting it |
| --- | --- |
| [W1 · Estimation from simulated time series](../build_pack/prds/PRD-W1-first-task.md) | Reconcile the case decision with the proposed task. Confirm the target, simulator, available metadata and classical baselines with the domain lead. |
| [W2 · Learned transfer](../build_pack/prds/PRD-W2-transfer-charter.md) | W1 baselines and a preregistered comparison with independent evidence, pairing rules and frozen held-out membership before pretraining. |
| [W3 · Output-only adapter](../build_pack/prds/PRD-W3-output-only-adapter.md) | Independently, identify the source system, export format and permitted use under ADR-25. |
| [Internal AI tooling](../build_pack/prds/PRD-internal-ai-tools.md) | A separate sponsor, employee workflow and acceptance criteria. The comparison makes no deployment decision. |
