# Crossfade

**Received a reviewer ZIP?** Open `README.md` in the extracted folder and follow its [packet guide](experiments/first_comparison/reviewer/README.md). Use the commit in `revision.txt`. Stop here until you have recorded your first impressions. The results below contain answers.

Crossfade asks when an interpretation from one wave-propagation measurement carries over to another. The current workbench preserves supplied profiles, computes a shared descriptor, and lets a colleague replay the result and inspect the evidence. Learned transfer is a research question for a later trial.

## Status

The local W0 workbench and two synthetic rehearsals are on `main`. Both start from supplied profiles. Estimating a channel from raw recordings and attributing arrivals to sources remain open. **[Resuming the project? Start with the current handoff.](HANDOFF.md)**

| [Run a rehearsal](#running-the-w0-workbench) | What to inspect | Outcome after releasing the arithmetic key |
| --- | --- | --- |
| Default | A supplies bin energies. B supplies densities and bin widths. A second view of A changes only the declared resolution. | Supported for these constructed cases |
| [Adversarial](#what-does-a-width-leave-out) | Both means are 2 ms and both RMS widths are 1 ms. A has 0% of its weight at the mean and B has 75%. On the second view of A, the width interval straddles the declared resolution. | Inconclusive even with exact replay |

Without the key, both reports are inconclusive. Each rehearsal uses two constructed observations and one dependent control. The next scientific decision is for the Signals Engineer to choose a useful interpretation, authorized records and a case that could disprove it.

**[Roadmap and meeting preparation](plans/implementation-order.md)** · [Charter worksheet](experiments/first_comparison/charter.md) · [Separate internal AI tooling proposal](build_pack/prds/PRD-internal-ai-tools.md)

## Documents

| Document | Audience | What it is |
| --- | --- | --- |
| [Sender checklist](experiments/first_comparison/send-review.md) · [Reviewer guide](experiments/first_comparison/reviewer/README.md) | Producer and colleague | Check the host, deliver two sealed examples and separate checksums, pause before evaluation and return three files |
| [First comparison brief](docs/two-domain-comparison-brief.md) · [One-page PDF](docs/two-domain-comparison-brief.pdf) | Signals Engineer | Choose two records, a shared interpretation, and a case where the analogy breaks |
| [Literature and source review](reports/Comparing%20acoustic%20and%20HF%20delay%20profiles.md) | Signals Engineer and domain contributors | Compare the measured evidence, candidate records and limits of RMS delay spread |
| [Source plan](experiments/first_comparison/source-plan.md) · [Fillable decision sheet](output/pdf/comparison-decision.pdf) | Experiment lead and reference custodian | Choose a retrospective or held-out check, revise the question, or defer selection |
| [Current build plan](docs/superpowers/plans/2026-12-09-two-domain-comparison.md) | Experiment team | See what the rehearsals cover and what still needs approval, independent replay and native evidence |
| [Synthetic comparison commands](experiments/first_comparison/README.md) | Implementer | Run an individual example, replay from a sealed bundle and inspect a side-by-side report |

The [rehearsal checks](experiments/first_comparison/rehearsal-checks.md) show how to verify the arithmetic independently, assess possible duplicate observations and handle a broken seal or exposed reference.

### Design references

The specification, explainers and diagrams describe a broader proposed system. See the [implemented layout and CLI](build_pack/02_repo_layout.md) for what runs today.

| Document | Audience | What it covers |
| --- | --- | --- |
| [Crossfade in Two Pages](docs/Crossfade-in-Two-Pages.md) | Signals experts | The physics, the choices, and how the ML and LLM pieces fit, in about 1,400 words |
| [Crossfade Technical Spec](docs/Crossfade-Technical-Spec.md) | Engineers and reviewers | v0.3 contracts, architecture, evaluation protocol, proposed slices, open questions and sources |
| [Build pack v0.3](build_pack/README.md) | Implementers | Meta-architecture, the five contracts, repo layout, evaluation protocol, slices W0 to W3, decision register, PRDs, templates |
| [Crossfade: The Mathematics in Three Pages](docs/tex/crossfade-math-brief.tex) | The signals lead, first read | LaTeX. The math edition condensed to three pages with the same nine checks; PDF alongside |
| [Crossfade: The Mathematics to Check](docs/tex/crossfade-math.tex) | The signals lead | LaTeX. Every equation the platform relies on, with nine numbered checks; two are on the critical path. Build with `make -C docs/tex` (tectonic) |
| [Architecture diagram](docs/tex/figures/architecture-standalone.pdf) | Anyone | One page: layers L0 to L7, the five record types, the three execution paths and the ledger. TikZ source in `docs/tex/figures/architecture.tikz`, also Figure 1 of the full thesis |
| [Crossfade, full thesis](docs/tex/crossfade-full.tex) | Anyone who wants the whole argument in one document | LaTeX. Motivation, the mathematics, architecture and contracts, models, uncertainty, evaluation protocol, build plan, decision register, open questions |

## Layout

```
docs/          technical spec, engineer briefs, build plans, and LaTeX sources in docs/tex/
build_pack/    build pack v0.3, contracts, implementation notes and proposed work
archive/       how we got here: the transcript, the two original plans, the synthesis,
               the v0.2 review and responses, the superseded v0.2 build pack, the v0.1 spec export
crossfade/     the W0 workbench package on main
packs/         registered profile and summary fixtures
plans/         current implementation order
experiments/   the synthetic comparison and Signals Engineer handoff
```

## Running the W0 workbench

Use [uv](https://docs.astral.sh/uv/getting-started/installation/) from the checkout root. CI uses uv 0.13.5. The shared rehearsal environment uses managed CPython 3.14.3 from [`.python-version`](.python-version) and the versions in [`uv.lock`](uv.lock). The package itself still declares Python 3.11 or later.

```sh
uv sync --locked --managed-python --extra dev
.venv/bin/python -m pip check
.venv/bin/ruff check crossfade packs tests experiments/first_comparison
.venv/bin/ruff format --check crossfade packs tests experiments/first_comparison
.venv/bin/python -m pytest -q
```

The first sync may download Python and packages. Start with a fresh checkout or move an existing `.venv` aside if you need to keep it. This also recovers from a broken interpreter link. The locked sync refuses a stale lockfile. When intentionally changing dependencies, run `uv lock --managed-python`, review the diff and repeat the checks. Keep the lockfile and source revision together.

Run the same synthetic handoff as CI in a fresh directory on macOS or Linux.

```sh
work="$(mktemp -d)/comparison"
sh experiments/first_comparison/rehearse.sh "$work"
cat "$work/review/comparison.md"
```

The [handoff guide](experiments/first_comparison/README.md) explains how a second engineer can replay a sealed bundle and investigate software differences. The example uses the same samples twice to show how changing the declared resolution can change the reading.

**Rehearsing a portable handoff?** The [container producer](experiments/first_comparison/container/README.md) builds a pinned Linux x64 runtime and seals both examples. The [PowerShell and POSIX launchers](experiments/first_comparison/container/REVIEW.md) use host Python 3.11+ and Docker for staged offline review. [Linux x64 and Apple silicon macOS](experiments/first_comparison/container/LINUX-MACOS.md#verified-run-at-520dcbf) completed both stages on one unchanged transfer. The [operator procedure](experiments/first_comparison/container/QUALIFICATION.md) opens the answers automatically. Full Windows replay remains open. The existing human reviewer packet still uses its original platform and commit.

### What does a width leave out?

The [adversarial rehearsal](experiments/first_comparison/README.md#same-width-different-profiles) shows how two different profiles can share a mean and RMS width. A second view of one profile tests when the rule should withhold a reading.

```sh
work="$(mktemp -d)/comparison"
sh experiments/first_comparison/rehearse.sh "$work" adversarial
echo "$work/review/walkthrough.html"
```

Open the printed path in a browser. The walkthrough works offline. Keep the review directory together for the evidence links. An **inconclusive** comparison is the expected result for this constructed example.

### W0 CLI

For a self-contained CLI demonstration, run the acceptance test from the repository root. It creates the example inputs and store in a temporary directory, then exercises ingest, assessment, execution, replay, inspection, verification and export.

```
.venv/bin/python -m pytest -q tests/test_cli.py::test_w0_at20_demo_sequence
```

The [W0 requirements](build_pack/prds/PRD-W0-workbench.md) describe the other fixture checks.
