# Crossfade Build Pack v0.3

**September 18, 2026 design** · [Implemented architecture](../ARCHITECTURE.md) · [Quickstart](../QUICKSTART.md) · [Runbooks](../RUNBOOKS.md)

[W0](prds/PRD-W0-workbench.md), the [two synthetic comparisons](../experiments/first_comparison/README.md) and [portable replay tools](../experiments/first_comparison/container/README.md) are on `main`. Start with the [roadmap](../plans/implementation-order.md) for current work and the [comparison plan](../docs/superpowers/plans/2026-12-09-two-domain-comparison.md) for decisions that need the Signals Engineer.

## What this pack is

The pack records contracts, architecture, evaluation rules, proposed slices and their acceptance criteria. See the [repository layout](02_repo_layout.md) for the implemented commands and modules. The general benchmark and transfer protocol describe planned research. The rehearsal's Markdown output is specific to this comparison. The general `Report` contract belongs to W1.

## Architecture

Crossfade uses one local Python package, explicitly registered packs, files and a SQLite index. The [architecture decision](00_meta_architecture.md) sets constraints and review budgets. Keep work in data models, functions and tests where possible.

## Contents

| File | Purpose |
|---|---|
| [`00_meta_architecture.md`](00_meta_architecture.md) | The decision, the rejected alternatives, the size budgets, the three-tag rule |
| [`01_contracts.md`](01_contracts.md) | The five record types, every field, every state enum, the invariants |
| [`02_repo_layout.md`](02_repo_layout.md) | Package layout, module responsibilities, dependencies, CLI, test layout |
| [`03_evaluation_protocol.md`](03_evaluation_protocol.md) | Firewall, splits, pairing, budgets, hypotheses, gates, decision rule |
| [`04_slices.md`](04_slices.md) | W0 delivery, conditional research and adapter work, deferred proposals |
| [`05_decision_register.md`](05_decision_register.md) | ADRs with status and what each blocks |
| [`06_data_and_simulators.md`](06_data_and_simulators.md) | Simulator candidates, data candidates, independence statement, data manifest, what is open |
| [`prds/PRD-W0-workbench.md`](prds/PRD-W0-workbench.md) | Ingest, compute T0, replay, refuse. One demo, one test suite |
| [`prds/PRD-W1-first-task.md`](prds/PRD-W1-first-task.md) | RMS delay spread and arrival count from simulated beam time series, classical estimators, benchmark |
| [`prds/PRD-W2-transfer-charter.md`](prds/PRD-W2-transfer-charter.md) | HF pack, SSL arm, preregistered transfer trial, typed uncertainty |
| [`prds/PRD-W3-output-only-adapter.md`](prds/PRD-W3-output-only-adapter.md) | Read-only import of an existing system's summaries, comparison, duplicate warnings |
| [Signals Engineer comparison brief](../docs/two-domain-comparison-brief.md) | Decision requested from the engineer and [current build sequence](../docs/superpowers/plans/2026-12-09-two-domain-comparison.md) |
| [Separate company AI tooling proposal](prds/PRD-internal-ai-tools.md) | Candidate employee workflows and their [conditional implementation plan](../docs/superpowers/plans/2026-12-09-internal-ai-tools.md) |
| [`templates/`](templates/) | PRD checklist, research charter, task spec YAML, pack manifest, data manifest, independence statement |
| [`sources.md`](sources.md) | What was read and what was checked |

## How to read the requirements

Every requirement carries one of three tags. **[G]** specifies a guarantee to test when the relevant slice ships. A violation is a bug. **[P]** is a provisional choice, replaceable without changing contracts. **[H]** is a hypothesis to measure. A negative finding is a valid result.

"MUST" describes a proposed implementation contract. It does not establish that any hypothesis is true. No dataset, simulator, threshold, or model result has been invented; where one is needed and not yet available, it is listed as open with the slice it blocks.

## Design history

The September design supersedes the [v0.2 pack](../archive/crossfade_build_pack_v0_2/) and draws on the v0.2 technical spec, [synthesis](../archive/synthesis.md), [reviews](../archive/review/) and [transcript](../archive/context.md). The [original September sequence](https://github.com/ifrit98/Crossfade/blob/06223cc5a2a1378ab8abfe4b6c7f2b45488f67d3/build_pack/README.md#original-september-slice-sequence) predates the Signals Engineer comparison plan.
