# CrossFade implementation order

Next after merged W0: [the first two-domain comparison](../docs/superpowers/plans/2026-12-09-two-domain-comparison.md). Use the [one-page brief](../docs/two-domain-comparison-brief.md) to choose the question before committing to a descriptor or dataset.

| ID | Merged work | Base |
| --- | --- | --- |
| w0-01 | [W0 workbench](https://github.com/ifrit98/Crossfade/pull/3) | `main` |
| w0-02 | [Subprocess worker](https://github.com/ifrit98/Crossfade/pull/4) | `w0-workbench` |
| w0-03 | [W0 review fixes](https://github.com/ifrit98/Crossfade/pull/5) | `w0-workbench` |

## Next experiment

| Order | Milestone | Ready when |
| --- | --- | --- |
| E0 | Signals Engineer chooses A, B, a quantity, a reference check, and a misleading case | Brief ready for discussion |
| E1 | Ingest and describe both approved records | E0 fixes the cases and their meaning |
| E2 | Apply the frozen rule and seal the outputs | E1 supplies traceable inputs |
| E3 | A second engineer reproduces the comparison | E2 supplies the run bundle |
| E4 | Release references, evaluate the claim, and decide what to repeat or change | E2 predictions sealed and E3 verified |

The E4 decision informs W1 and W2. W3 remains conditional on ADR-25. The [company tooling pilot](../build_pack/prds/PRD-internal-ai-tools.md) has a separate execution decision.
