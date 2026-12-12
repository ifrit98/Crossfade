# Crossfade

A capability-aware evidence and experiment platform for wave-propagation inference. Crossfade connects sonar, HF skywave radar and RF systems through a common channel vocabulary anchored on the channel spreading function, and it measures where learned structure transfers between domains instead of assuming it.

## Documents

| Document | Audience | What it is |
| --- | --- | --- |
| [First comparison brief](docs/two-domain-comparison-brief.md) · [One-page PDF](docs/two-domain-comparison-brief.pdf) | Signals Engineer | Choose two records, a shared interpretation, and a case where the analogy breaks |
| [Current build plan](docs/superpowers/plans/2026-12-09-two-domain-comparison.md) | Experiment team | Run the frozen comparison, reproduce it, and judge the result against the native readings |
| [Synthetic comparison handoff](experiments/first_comparison/README.md) | Implementer and independent reviewer | Run two constructed profiles and a dependent control, replay from a sealed bundle, and inspect a side-by-side report |
| [Crossfade in Two Pages](docs/Crossfade-in-Two-Pages.md) | Signals experts | The physics, the choices, and how the ML and LLM pieces fit, in about 1,400 words |
| [Crossfade Technical Spec](docs/Crossfade-Technical-Spec.md) | Engineers and reviewers | v0.3 of the full specification: contracts, architecture, evaluation protocol, build slices, open questions, sources |
| [Build pack v0.3](build_pack/README.md) | Implementers | Meta-architecture, the five contracts, repo layout, evaluation protocol, slices W0 to W3, decision register, PRDs, templates |
| [Crossfade: The Mathematics in Three Pages](docs/tex/crossfade-math-brief.tex) | The signals lead, first read | LaTeX. The math edition condensed to three pages with the same nine checks; PDF alongside |
| [Crossfade: The Mathematics to Check](docs/tex/crossfade-math.tex) | The signals lead | LaTeX. Every equation the platform relies on, with nine numbered checks; two are on the critical path. Build with `make -C docs/tex` (tectonic) |
| [Architecture diagram](docs/tex/figures/architecture-standalone.pdf) | Anyone | One page: layers L0 to L7, the five record types, the three execution paths and the ledger. TikZ source in `docs/tex/figures/architecture.tikz`, also Figure 1 of the full thesis |
| [Crossfade, full thesis](docs/tex/crossfade-full.tex) | Anyone who wants the whole argument in one document | LaTeX. Motivation, the mathematics, architecture and contracts, models, uncertainty, evaluation protocol, build plan, decision register, open questions |

## Layout

```
docs/          technical spec, engineer briefs, build plans, and LaTeX sources in docs/tex/
build_pack/    build pack v0.3, the implementation record for the spec
archive/       how we got here: the transcript, the two original plans, the synthesis,
               the v0.2 review and responses, the superseded v0.2 build pack, the v0.1 spec export
crossfade/     the W0 workbench package on main
```

## Status

W0 is merged on `main`. The next milestone is one reproducible two-domain comparison selected by the Signals Engineer. The result will inform the W1 and W2 research decisions. The [internal AI tooling proposal](build_pack/prds/PRD-internal-ai-tools.md) has separate users, sponsorship, and acceptance criteria.

## Running the W0 workbench

```
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/ruff check crossfade packs tests experiments/first_comparison && .venv/bin/pytest
```

The demo sequence the tests exercise, with a store in `./store`:

```
crossfade ingest golden.zarr --manifest golden.yaml            # -> record id
crossfade assess tasks/profile.weighted_rms_width.v0.1.yaml <rec> --op profile.weighted_rms_width --params params.yaml
crossfade run    tasks/profile.weighted_rms_width.v0.1.yaml <rec> --op profile.weighted_rms_width --params params.yaml
crossfade replay <run_id>
crossfade inspect <rec>
crossfade verify
crossfade export out/
```

This is an engineering fixture, not a validated estimator. It ingests a supplied delay-power profile, computes its weighted RMS width through a registered pack operation, preserves units and lineage, replays the run, and refuses a channel task on a summary-only record. See `build_pack/prds/PRD-W0-workbench.md`.
