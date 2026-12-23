# Crossfade

**Synthetic engineering exercise.** The workbench demonstrates reproducibility. Validation on real measurements is still open.

**Reviewing a delivery?** Start with the [one-page overview for the Signals Engineer](output/pdf/signals-engineer.pdf) or its [text version](experiments/first_comparison/reviewer/overview.md). For commands use `README.md` in your extracted ZIP or `launchers/REVIEW.md` beside the container packet. Save the rest of this page until after evaluation. It includes answers.

Crossfade asks which judgments an analyst can carry from one wave-propagation measurement to another. The workbench measures the spread of supplied delay profiles, keeps the samples available and tests when a change in resolution should make the analyst withhold a reading.

| I want to… | Start here |
| --- | --- |
| Run a local example | [Locked setup and first report](#running-the-w0-workbench) |
| Follow one record through the CLI | [Workbench quickstart](QUICKSTART.md) |
| Understand what runs today | [Architecture and evidence flow](ARCHITECTURE.md) · [Modules and commands](build_pack/02_repo_layout.md) |
| Prepare a colleague’s review or check a reply | [Sender checklist and suggested messages](experiments/first_comparison/send-review.md) · [Offline reply check](experiments/first_comparison/send-review.md#verify-a-completed-reply-offline) |
| Test a release, troubleshoot or change the code | [Runbooks](RUNBOOKS.md) |
| Resume the project or plan the next decision | [Current handoff](HANDOFF.md) · [Roadmap](plans/implementation-order.md) |

## Status

The local workbench (W0), two synthetic comparisons and staged reviewer tools are implemented. The [same Linux-built packet](experiments/first_comparison/container/LINUX-MACOS.md#verified-run-at-520dcbf) passed automated replay and evaluation on Linux x64 and Apple silicon macOS using the POSIX launcher. Windows CI checks launcher startup and an early error. Full Windows replay and the independent human review remain open.

Exact replay checks the calculation. Only the Signals Engineer can tell us which interpretation is useful, what work carries over to B and what example would disprove the analogy. Real observations, instrument limits and scientific acceptance criteria remain open. Estimation from raw recordings, source attribution and learned transfer are future research. [Company AI tooling](build_pack/prds/PRD-internal-ai-tools.md) is a separate proposal.

## Running the W0 workbench

Start at the root of a fresh Git checkout on macOS or Linux with [uv](https://docs.astral.sh/uv/getting-started/installation/) (CI uses 0.13.5). The first sync may download managed CPython 3.14.3 and packages. [`.python-version`](.python-version) and [`uv.lock`](uv.lock) pin the rehearsal environment. The package declares Python 3.11 or later.

```sh
uv sync --locked --managed-python --extra dev
.venv/bin/python -m pip check
```

For a **developer rehearsal**, run the following in the same checkout. This automatically opens the arithmetic key. Use the [sender procedure](experiments/first_comparison/send-review.md) for a staged human review.

```sh
work="$(mktemp -d)/comparison"
sh experiments/first_comparison/rehearse.sh "$work"
echo "$work"
cat "$work/review/replay/verification.json"
cat "$work/review/comparison.md"
```

Look for `verified` set to true and three original/replay pairs. A and B are constructed observations. The third run reuses A’s samples with a different declared resolution. Compare `review/blind.md` (inconclusive) with `review/comparison.md` (supported for these constructed cases). Keep `review/` together so the evidence links work.

### What does a width leave out?

Run the second example in a fresh directory. Open the printed path in a browser. The walkthrough works offline.

```sh
work="$(mktemp -d)/contrast"
sh experiments/first_comparison/rehearse.sh "$work" adversarial
echo "$work/review/walkthrough.html"
```

Both profiles have a 2 ms mean and 1 ms RMS width. One has no weight at the mean, the other has 75%. The second view of A straddles the resolution limit. The [comparison stays inconclusive](experiments/first_comparison/README.md#same-width-different-profiles) even after successful replay and evaluation.

### W0 CLI

[Ingest a summary, assess it, run and replay the operation, then inspect, verify and export the store](QUICKSTART.md). The [W0 requirements](build_pack/prds/PRD-W0-workbench.md) describe the acceptance tests. To run the repository checks, follow the [maintenance runbook](RUNBOOKS.md#change-and-verify-the-workbench).

## Documents

**After the independent review**, ask which judgment was worth reusing and which observation would change it. Use the brief and worksheet for that discussion. The source review and technical documents are optional background.

| Document | Audience | What it is |
| --- | --- | --- |
| [Charter worksheet](experiments/first_comparison/charter.md) | Experiment lead and Signals Engineer | Record the claim, a counterexample and the decision to proceed, revise or defer |
| [Decision brief](docs/two-domain-comparison-brief.md) · [One-page PDF](docs/two-domain-comparison-brief.pdf) | Signals Engineer | After evaluation, propose or replace the pair of records, interpretation and misleading case |
| [Literature and source review](reports/Comparing%20acoustic%20and%20HF%20delay%20profiles.md) | Signals Engineer and domain contributors | Compare the measured evidence, candidate records and limits of RMS delay spread |
| [Source plan](experiments/first_comparison/source-plan.md) · [Fillable decision sheet](output/pdf/comparison-decision.pdf) | Experiment lead and reference custodian | Choose a retrospective or held-out check, revise the question, or defer selection |
| [Current build plan](docs/superpowers/plans/2026-12-09-two-domain-comparison.md) | Experiment team | See what the rehearsals cover and what still needs approval, independent replay and native evidence |
| [Synthetic comparison commands](experiments/first_comparison/README.md) | Implementer | Run an individual example, replay from a sealed bundle and inspect a side-by-side report |

The [rehearsal checks](experiments/first_comparison/rehearsal-checks.md) show how to verify the arithmetic independently, assess possible duplicate observations and handle a broken seal or exposed reference.

### Design references

The specification, explainers and diagrams below describe the broader proposal. See the [implemented architecture](ARCHITECTURE.md) for the current system.

| Document | Audience | What it covers |
| --- | --- | --- |
| [Crossfade in Two Pages](docs/Crossfade-in-Two-Pages.md) | Signals experts | The physics, the choices, and how the ML and LLM pieces fit, in about 1,400 words |
| [Crossfade Technical Spec](docs/Crossfade-Technical-Spec.md) | Engineers and reviewers | v0.3 contracts, architecture, evaluation protocol, proposed slices, open questions and sources |
| [Build pack v0.3](build_pack/README.md) | Implementers | Meta-architecture, the five contracts, repo layout, evaluation protocol, slices W0 to W3, decision register, PRDs, templates |
| [Crossfade: The Mathematics in Three Pages](docs/tex/crossfade-math-brief.tex) | Signals lead reviewing the proposal | LaTeX. The math edition condensed to three pages with the same nine checks and a PDF alongside |
| [Crossfade: The Mathematics to Check](docs/tex/crossfade-math.tex) | The signals lead | LaTeX. Every equation the platform relies on, with nine numbered checks. Two are on the critical path. Build with `make -C docs/tex` (tectonic) |
| [Proposed architecture diagram](docs/tex/figures/architecture-standalone.pdf) | Anyone | One page covering layers L0 to L7, the five record types, the three execution paths and the ledger. TikZ source in `docs/tex/figures/architecture.tikz`, also Figure 1 of the full thesis |
| [Crossfade, full thesis](docs/tex/crossfade-full.tex) | Anyone who wants the whole argument in one document | LaTeX. Motivation, the mathematics, architecture and contracts, models, uncertainty, evaluation protocol, build plan, decision register, open questions |

## Layout

```
docs/          technical spec, engineer briefs, build plans, and LaTeX sources in docs/tex/
build_pack/    build pack v0.3, contracts, implementation notes and proposed work
archive/       the transcript, the two original plans, the synthesis,
               the v0.2 review and responses, the superseded v0.2 build pack, the v0.1 spec export
crossfade/     the W0 workbench package on main
packs/         registered profile and summary fixtures
tasks/         task specifications for the CLI
tests/         acceptance, comparison and handoff checks
plans/         current implementation order
experiments/   the synthetic comparison and Signals Engineer handoff
output/pdf/    the pre-replay overview and post-review decision worksheet
reports/       literature review and candidate sources
reviews/       intent, architecture and portability assessments
```
