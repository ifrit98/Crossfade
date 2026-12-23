# Crossfade

Crossfade is a local Python workbench for testing which judgments carry from one wave-propagation measurement to another. The first question is whether an engineer who interprets delay spread in underwater acoustics could use the same reasoning in high-frequency (HF) radio. **The working examples use synthetic profiles.** Validation on real measurements remains open.

> **Reviewing a delivery? Stop here.** Read the [one-page Signals Engineer overview](output/pdf/signals-engineer.pdf) or its [text version](experiments/first_comparison/reviewer/overview.md). Follow `README.md` in the extracted ZIP or `launchers/REVIEW.md` supplied with the container. Save first impressions before evaluation. The rest of this page and the developer commands include answers.

## Start here

| If you want to… | Start with… |
| --- | --- |
| Try the workbench | [Run a comparison](#running-the-w0-workbench) or [follow one record through the CLI](QUICKSTART.md) |
| Understand the implementation | [Status](#status) · [How it works](#how-it-works) · [Architecture and evidence flow](ARCHITECTURE.md) · [Modules and commands](build_pack/02_repo_layout.md) |
| Prepare a human review or check a reply | [Staged handoff](#independent-review) · [Sender checklist and messages](experiments/first_comparison/send-review.md) · [Offline reply check](experiments/first_comparison/send-review.md#verify-a-completed-reply-offline) |
| Build, test or troubleshoot a release | [Portable replay](#portable-replay) · [Runbooks](RUNBOOKS.md) · [Failure recovery](RUNBOOKS.md#recover-from-a-failure) |
| Decide what to test next | [Signals Engineer discussion](#documents) · [Comparison plan](docs/superpowers/plans/2026-12-09-two-domain-comparison.md) · [Roadmap](plans/implementation-order.md) |
| Review the science or design | [Technical references and PDFs](#design-references) · [Requirements and open decisions](#requirements-and-open-decisions) · [Project history](#project-history) |
| Resume development | [Current handoff](HANDOFF.md) · [Contributing and verification](#contributing-and-verification) · [Repository layout](#layout) |

## Status

The local workbench (W0) runs two synthetic comparisons. The sender can stage an independent replay and check the reply offline. **Development is paused until the Signals Engineer gives feedback or reports a blocker.** The [roadmap](plans/implementation-order.md#what-has-shipped) tracks delivery. The [build sequence](docs/superpowers/plans/2026-12-09-two-domain-comparison.md#build-sequence) defines the decisions and evidence needed for a real comparison.

The acoustic and HF records, instrument limits, reference readings and acceptance criteria are still open. A successful replay shows that the calculation repeats. The engineer’s review will tell us which judgments carried over to the second profile and what took extra work. Estimating a channel from raw recordings, identifying sources and testing learned transfer remain research questions. [Internal company AI tooling](#internal-ai-tooling) has its own proposal.

## How it works

A **delay profile** assigns weights to delays. Its root-mean-square (RMS) width measures spread around the weighted mean delay. If the instrument cannot resolve that spread, what interpretation should an analyst withhold?

1. **Preserve the inputs.** Each example supplies profiles A and B. A third case reuses A’s samples with a different declared resolution. This gives three runs from two observations. [Ingestion](experiments/first_comparison/ingest.py) keeps the original samples and units, checks the weighting convention and derives point weights.
2. **Compute and interpret.** A registered operation runs on one record in a child process. The [profile task](tasks/profile.weighted_rms_width.v0.1.yaml) specifies the quantities. A separate [fixture rule](experiments/first_comparison/charter.yaml) compares the width interval with the declared resolution. A partial answer can include the requested width even when normalization is unavailable.
3. **Seal and replay.** The producer bundles the inputs, task, software inventory and predictions. The sender retains a separate checksum. The reviewer verifies the bundle, reruns each example in its own fresh store and checks the results against the originals. Each attempt gets a new ID.
4. **Evaluate separately.** Each `blind.md` shows the predicted readings and withholds the arithmetic key. After the reviewer saves their notes, `comparison.md` adds the reference readings. The keys use the same synthetic samples. Real evidence needs an independent reference plan.

The [architecture guide](ARCHITECTURE.md) explains the local files, SQLite index, trusted packs and subprocess limits. The [experiment guide](experiments/first_comparison/README.md) walks through one bundle by hand, including [what the fixture tests](experiments/first_comparison/README.md#what-the-fixture-tests).

## Running the W0 workbench

Start in the root of a fresh Git checkout on macOS or Linux with [uv](https://docs.astral.sh/uv/getting-started/installation/). CI uses uv 0.13.5. The [package](pyproject.toml) declares Python 3.11 or later. [`.python-version`](.python-version) and [`uv.lock`](uv.lock) pin the rehearsal to managed CPython 3.14.3 and locked dependencies. The first sync may download them.

```sh
uv sync --locked --managed-python --extra dev
.venv/bin/python -m pip check
```

**Developer rehearsal.** The [script](experiments/first_comparison/rehearse.sh) automatically evaluates the example. Use a new directory each time. The commands print the location of the saved evidence.

```sh
work="$(mktemp -d)/comparison"
sh experiments/first_comparison/rehearse.sh "$work"
echo "$work"
cat "$work/review/replay/verification.json"
cat "$work/review/comparison.md"
```

Look for `verified` set to true and three original/replay pairs. Keep `review/` together so the evidence links work. For setup or replay failures, [diagnose the first mismatch](experiments/first_comparison/README.md#recover-from-a-mismatch) before trying again.

### What does a width leave out?

Run the second example and open the printed HTML path in a browser. The walkthrough works offline.

```sh
work="$(mktemp -d)/contrast"
sh experiments/first_comparison/rehearse.sh "$work" adversarial
echo "$work/review/walkthrough.html"
```

<details>
<summary>Expected results and fixture sources · contains answers</summary>

- **Default.** The [first example](experiments/first_comparison/cases.yaml) uses different weight conventions. The blind report is inconclusive. With the [matching key](experiments/first_comparison/evaluation/synthetic.yaml), the report supports the rule for these constructed cases.
- **Adversarial.** In the [second example](experiments/first_comparison/adversarial/cases.yaml), both profiles have a 2 ms mean and 1 ms RMS width. One has no weight at the mean, the other has 75%. The second view of A straddles the resolution limit. The [comparison stays inconclusive](experiments/first_comparison/README.md#same-width-different-profiles) even with the [matching key](experiments/first_comparison/evaluation/adversarial.yaml).
- The [independent checks](experiments/first_comparison/rehearsal-checks.md) recompute the arithmetic by a different method and exercise broken seals and swapped references. The [HTML template](experiments/first_comparison/adversarial/walkthrough.html) needs the [generator](experiments/first_comparison/adversarial/illustrate.py) and verified evidence. Open the generated page from the command above.

</details>

### W0 CLI

The [CLI quickstart](QUICKSTART.md) follows an upstream range claim through `ingest`, `assess`, `run`, `replay`, `inspect`, `verify` and `export`. It shows why the [summary task](tasks/summary.compare.v0.1.yaml) can import the claim while the profile operation must refuse it. Inspect `result.answer` as well as execution status. [Command arguments](build_pack/02_repo_layout.md#cli) · [W0 acceptance tests](build_pack/prds/PRD-W0-workbench.md#acceptance-tests)

## Independent review

Use the [sender checklist](experiments/first_comparison/send-review.md#before-sending) to confirm the reviewer’s OS, processor and approved tools. Choose one release. Keep the [overview](output/pdf/signals-engineer.pdf) outside the packet and provide the matching checks through a separate trusted channel.

| Route | What the reviewer uses | How evaluation starts |
| --- | --- | --- |
| [Native ZIP guide](experiments/first_comparison/reviewer/README.md) | Matching macOS or Linux host, pinned checkout, Git, uv, shasum and setup downloads. The original Mac ZIP requires `Darwin arm64`. | The pinned checkout includes the public keys. Wait until both replays verify and the first notes are saved. |
| [Container guide](experiments/first_comparison/container/REVIEW.md) | Local Docker with Linux/amd64 support, host Python 3.11+, an approved shell, the packet, trusted launchers and retained evidence. | Supply the matching `evaluation/` folder only after both replays verify and the reviewer saves their notes. |

A completed reply contains only three files from `review/reply/` — [`review-record.md`](experiments/first_comparison/reviewer/review-record.md), `default-verification.json` and `adversarial-verification.json`. The [offline sender check](experiments/first_comparison/send-review.md#verify-a-completed-reply-offline) compares both seals and six replay links with the original delivery. Read the notes separately. The CLI’s `verify` command checks a local store.

Keep replies private. A blocker report with the step, platform and first redacted error is useful on its own. Preserve the attempt and hold back the discussion materials until the independent review is complete.

## Portable replay

The [same Linux-built transfer](experiments/first_comparison/container/LINUX-MACOS.md#verified-run-at-520dcbf) passed automated replay and evaluation on a separate Linux x64 machine and an Apple silicon Mac using the POSIX launcher. Windows CI checks PowerShell startup and early refusal. Full Windows replay remains open.

- **Produce a new release.** The [producer guide](experiments/first_comparison/container/README.md) covers the pinned Linux image, manifest, bundles, retained checks and local rehearsal.
- **Test the same release on another host.** Follow the [qualification procedure](experiments/first_comparison/container/QUALIFICATION.md) or the [Linux and Mac runbook](experiments/first_comparison/container/LINUX-MACOS.md). A rebuild starts a new series. Operator tests open both keys automatically. Keep controls, receipts and automated notes out of the human handoff.
- **Understand the automation.** [Regular CI](.github/workflows/ci.yml) tests two fresh engines on one Linux runner. The [manual public transfer workflow](.github/workflows/qualify-linux-macos.yml) requires explicit distribution approval for each run. See the [release runbook](RUNBOOKS.md#qualify-one-portable-release).

## Documents

### After the independent review

Start with the engineer’s own example. Which judgment would they reuse on B, what would make them withhold it, and who could independently check it? Record rework and time only when observed.

| Question | Reading and decision |
| --- | --- |
| What prompted this experiment? | [Signals Engineer intent](reviews/2026-12-09-signals-engineer-intent.md) connects the original conversation to measurement resolution, lost detail and physical interpretation. |
| Which claim should we test? | Use the [decision brief](docs/two-domain-comparison-brief.md) ([one-page PDF](docs/two-domain-comparison-brief.pdf)) and [fillable decision sheet](output/pdf/comparison-decision.pdf) to choose or replace the quantity, pair and counterexample. |
| Can we use the proposed sources? | The [literature review](reports/Comparing%20acoustic%20and%20HF%20delay%20profiles.md) and [source plan](experiments/first_comparison/source-plan.md) distinguish catalog evidence, retrospective checks and predictions on unseen cases. No observations have been approved. |
| What would justify proceeding? | Complete the [comparison charter](experiments/first_comparison/charter.md) privately or record a revision or deferral. The [implementation plan](docs/superpowers/plans/2026-12-09-two-domain-comparison.md) covers the rule, custody of references, replay and decision criteria. |

### Design references

These documents explain the broader research proposal. For the software available today, use the [implemented architecture](ARCHITECTURE.md).

| Read | Focus |
| --- | --- |
| [Crossfade in Two Pages](docs/Crossfade-in-Two-Pages.md) | Physical motivation, the proposed shared representation and the role of learning |
| [Technical specification v0.3](docs/Crossfade-Technical-Spec.md) | Contracts, evaluation, proposed milestones and open questions |
| [The Mathematics in Three Pages](docs/tex/crossfade-math-brief.pdf) · [LaTeX](docs/tex/crossfade-math-brief.tex) | Condensed mathematical review |
| [The Mathematics to Check](docs/tex/crossfade-math.pdf) · [LaTeX](docs/tex/crossfade-math.tex) | Nine checks covering representations, estimators, simulation and transfer |
| [Proposed architecture diagram](docs/tex/figures/architecture-standalone.pdf) · [TikZ](docs/tex/figures/architecture.tikz) · [LaTeX](docs/tex/figures/architecture-standalone.tex) | Proposed layers, execution paths and evidence ledger |
| [Full thesis](docs/tex/crossfade-full.pdf) · [LaTeX](docs/tex/crossfade-full.tex) | Complete argument, mathematical assumptions, methods and research plan |

### Requirements and open decisions

The [build pack v0.3](build_pack/README.md) distinguishes guarantees to test (**G**), provisional design choices (**P**) and hypotheses to measure (**H**).

- **System design.** [Architecture constraints](build_pack/00_meta_architecture.md) · [Contracts and invariants](build_pack/01_contracts.md) · [Repository layout](build_pack/02_repo_layout.md)
- **Research design.** [Evaluation protocol](build_pack/03_evaluation_protocol.md) · [Data and simulators](build_pack/06_data_and_simulators.md) · [Sources and review scope](build_pack/sources.md)
- **Planning.** [Milestones and dependencies](build_pack/04_slices.md) · [Decision register](build_pack/05_decision_register.md) · [Current implementation order](plans/implementation-order.md)

| Requirements | Scope and status |
| --- | --- |
| [W0 · Local workbench](build_pack/prds/PRD-W0-workbench.md) | Implemented. Compute on supplied profiles, preserve upstream assertions, replay and refuse unsupported work. |
| [W1 · First estimation task](build_pack/prds/PRD-W1-first-task.md) | Proposed. Choose the target and classical baselines before estimating from simulated time series. |
| [W2 · Transfer trial](build_pack/prds/PRD-W2-transfer-charter.md) | Proposed. Test learned transfer against baselines on independent, held-out cases. |
| [W3 · Output-only adapter](build_pack/prds/PRD-W3-output-only-adapter.md) | Conditional on a named upstream system, export format and permitted use. |

<details>
<summary>Templates for specifying a new task, pack or study</summary>

- [Requirements checklist](build_pack/templates/prd_checklist.md) · [Research charter](build_pack/templates/research_charter.md)
- [Data manifest](build_pack/templates/data_manifest.md) · [Simulator independence statement](build_pack/templates/independence_statement.md)
- [Example task specification](build_pack/templates/task_spec.example.yaml) · [Example pack manifest](build_pack/templates/pack_manifest.example.toml). These examples describe proposed work. Use [the active tasks](tasks/) and [pack registry](crossfade.toml) to run W0.

</details>

### Internal AI tooling

The [company pilot proposal](build_pack/prds/PRD-internal-ai-tools.md) covers document questions and intake review. The [platform review](reviews/2026-12-09-platform-review.md) examines reusable components at an earlier revision. The [conditional implementation plan](docs/superpowers/plans/2026-12-09-internal-ai-tools.md) needs a separate sponsor, workflow and acceptance criteria.

## Contributing and verification

- Follow the [repository rules](AGENTS.md), [maintenance conventions](HANDOFF.md#8-conventions-to-keep) and [local gate](RUNBOOKS.md#change-and-verify-the-workbench). Test new behavior and record contract changes in the contracts or relevant requirements. Keep unknown data, thresholds and results open.
- For changes to handoff instructions, [exercise both bundles](experiments/first_comparison/rehearsal-checks.md#reproduce-the-checks) from a clean checkout. For container changes, [compare two builds](experiments/first_comparison/container/README.md#verification-and-troubleshooting).
- For the research PDFs, run `make -C docs/tex` with Tectonic installed. See the [Makefile](docs/tex/Makefile), [shared mathematics](docs/tex/math-core.tex), [macros](docs/tex/macros.tex) and [bibliography](docs/tex/crossfade.bib). The shared specification and explainer have a separate export process in the maintenance conventions.

## Layout

| Location | Contents |
| --- | --- |
| [`crossfade/`](crossfade/) · [`packs/`](packs/) · [`tasks/`](tasks/) | Workbench code, registered operations and executable task specifications |
| [`fixtures/`](fixtures/) · [`tests/`](tests/) | Reference cases, acceptance tests and release checks |
| [`experiments/first_comparison/`](experiments/first_comparison/) | Synthetic inputs, comparison scripts, reviewer guides and portable runtime |
| [`plans/`](plans/) · [`build_pack/`](build_pack/) | Roadmap, contracts, decisions and proposed work |
| [`docs/`](docs/) · [`output/pdf/`](output/pdf/) | Specification, build plans, LaTeX sources and handouts |
| [`reports/`](reports/) · [`reviews/`](reviews/) · [`archive/`](archive/) | Evidence reviews, design assessments and historical material |

## Project history

The [original conversation](archive/context.md) led to [plan 1](archive/plan1.md), [plan 2](archive/plan2.md), a [synthesis](archive/synthesis.md) and the [first specification](archive/Spec.md) ([PDF](archive/Spec.pdf)). The [portability review](reviews/replay-portability.md) records the options considered before the container implementation. Follow the [current handoff](HANDOFF.md) for active decisions.

<details>
<summary>Earlier reviews and superseded v0.2 build pack</summary>

- **Review sequence.** [Architecture review](archive/review/01_architecture_review.md) · [Contract amendments](archive/review/02_contract_amendments.md) · [Referee response](archive/review/03_referee_response.md) · [Build pack assessment](archive/review/04_build_pack_assessment.md)
- **[v0.2 overview](archive/crossfade_build_pack_v0_2/README.md).** [Architecture](archive/crossfade_build_pack_v0_2/01_architecture_review.md) · [Contracts](archive/crossfade_build_pack_v0_2/02_contract_amendments.md) · [Slice plan](archive/crossfade_build_pack_v0_2/03_slice_plan.md) · [Evaluation](archive/crossfade_build_pack_v0_2/04_evaluation_protocol.md) · [Decisions](archive/crossfade_build_pack_v0_2/05_decision_register.md)
- **Earlier requirements.** [Task and fixture](archive/crossfade_build_pack_v0_2/prds/PRD-S00-task-and-fixture.md) · [Evidence and replay](archive/crossfade_build_pack_v0_2/prds/PRD-S01-evidence-and-replay.md) · [Pack and preflight](archive/crossfade_build_pack_v0_2/prds/PRD-S02-pack-and-preflight.md) · [Benchmark and atlas](archive/crossfade_build_pack_v0_2/prds/PRD-S04-benchmark-and-atlas.md)
- **Supporting material.** [Requirements template](archive/crossfade_build_pack_v0_2/prd_template.md) · [Sources](archive/crossfade_build_pack_v0_2/sources.md) · [Source manifest](archive/crossfade_build_pack_v0_2/source_manifest.json)

</details>
