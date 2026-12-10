# Internal AI tooling pilot

**Separate company proposal · December 9, 2026.** A business sponsor may commission two employee workflows using applicable Crossfade components. That decision needs its own owner, inputs, budget, and productivity case. Crossfade's current milestone is the Signals Engineer's two-domain comparison. [Current experiment](../../docs/superpowers/plans/2026-12-09-two-domain-comparison.md) · [Conditional tooling implementation plan](../../docs/superpowers/plans/2026-12-09-internal-ai-tools.md)

## Who should be able to do what

| Person | Outcome that counts |
| --- | --- |
| Employee | Ask a question about approved internal documents, open the cited passage, and recognize when the tool lacks evidence. |
| Workflow owner | Compare an intake submission with a versioned checklist. Inspect supporting passages and missing information, edit a draft, and make the final decision. |
| Pack author from a second team | Start from the documented example, add the intake workflow as an independent Python distribution, and hand a wheel and one invocation to a colleague. Measure help needed, onboarding time, and core changes. |
| Tool maintainer | Identify what ran, inspect or reproduce its results, compare a candidate with the current release, distribute an update, and restore a working release and its data. |

## Baseline and scope

The reviewed default branch contains W0, including the local CLI, explicit registry, immutable records, subprocess worker, and two fixture packs. The review found 78 passing tests, two macOS memory-limit skips, an externally supplied task that lost its replay path, and an exact replay that accepted a changed inline quantity. W1 and W2 are scientific work. W3 can reuse named inputs and lineage once its owner supplies a system and export format. These dependencies permit the company pilot to proceed independently. [Reviewed revision](https://github.com/ifrit98/Crossfade/commit/8bb0629d4ef445177b7441d84ea94a8330661333) · [Scientific roadmap](../04_slices.md)

Start with a versioned CLI and a private store per user. One operator runs one trusted pack against explicitly supplied evidence. Deliver answers and editable review drafts as structured artifacts. Preserve the existing distinction between a worker succeeding and an answer being complete, partial, abstained, or unsupported. The scientific LLM authority rule still applies to numerical quantities and promotion verdicts. Any new authority to write to a business system needs its own use case and release decision. [Decision register](../05_decision_register.md)

## Functional acceptance

The identifiers below apply to this pilot. **[G]** marks behavior to verify before release, **[P]** marks a reversible design choice, and **[H]** marks an outcome to measure.

| ID | Requirement | Evidence for acceptance |
| --- | --- | --- |
| IT-01 [G] | Install and run from outside a source checkout. | In a clean environment a colleague installs wheels, runs the bundled offline demo, and registers an external pack using an explicit config. |
| IT-02 [G] | Preserve the exact task, software identity, parameters, inputs, and environment used. | Deleting the original YAML or changing the working directory leaves a new run reproducible with its recorded software. Inspection explains missing historical provenance. |
| IT-03 [G] | Distinguish exact replay, a new model invocation, and inspection of an archived answer. | Changes to an inline quantity, its unit, an answer state, or an output record identity fail exact comparison. Inspecting a model run makes zero provider calls. An explicit fresh invocation gets its own linked run. |
| IT-04 [G] | Restrict execution inputs to declared roles and prediction-time fields. | An operation receives both IDs for a two-document comparison. Held-out text, labels, and oracle metadata are absent from the normal worker interface. Evaluation can read the answer key separately. |
| IT-05 [G] | Support text artifacts alongside scientific evidence. | Text packs declare only information pertinent to their tasks. Legacy data retain their IDs and semantics. Missing units remain identifiable, and the descriptor-only fixture has one agreed representation. |
| IT-06 [G] | Record model invocations with bounded resource use and attributable failures. | The owner can inspect model, prompt version, configuration, usage when available, and failure category. A budget refusal or provider failure has a visible outcome. A credential never appears in exported run evidence. |
| IT-07 [G] | Return a grounded document answer or abstain. | Each substantive answer claim links to a passage in the exact approved corpus version. Unanswerable or unsupported requests return an explicit abstention. A reader verifies that the passage supports the claim. |
| IT-08 [G] | Draft a checklist review from a submission and checklist. | Each checklist entry identifies supporting text or missing evidence. Both immutable input versions are inspectable. The owner makes the final decision. |
| IT-09 [G] | Another team can distribute, evaluate, and roll back a pack. | A second engineer ships the intake pack using the public interfaces. A colleague installs and rolls back the release, reopens prior evidence, and records any platform-team intervention. |
| IT-10 [H] | Each pilot produces enough value to justify its operating cost. | A paired pilot report shows quality, human time including corrections, latency, failures, and cost per accepted task. Owners record expand, revise, or stop for each tool. |
| IT-11 [P] | Local installation is sufficient for the first users. | Record adoption and operating friction. Decide whether to continue local delivery or scope a shared endpoint after observing an actual need. |

## Pilot decisions and evidence

| Owner role | Decision and timing |
| --- | --- |
| Product sponsor and workflow owners | Before live evaluation, name the users and workflows, agree on sufficient case coverage and quality, maximum acceptable review time, latency and spend, and minimum useful time saving. Version these choices before scoring the candidate. |
| Data owner | Before using internal content, choose the allowed corpus and checklist, readers, approved processing location, and retention for source material, outputs, logs, and exports. For the local pilot, distribute a snapshot only to employees permitted to read every included document. Create a separate snapshot for a different audience. Use a sanitized fixture while this is open. |
| Platform lead | Before a live model call, select an already approved provider or local model and access mechanism. Before distribution, select the existing internal release channel and name the support and rollback owner. |
| Second-team author and independent reviewer | Before acceptance, run the onboarding and installation exercises and score the held-out cases. Keep author effort, reviewer corrections, and unassisted installation results in the pilot report. |

Pair manual and assisted runs on comparable cases. Record case ID, task and pack versions, input snapshot, accepted outcome, correction and review time, failure class, end-to-end latency, model usage and price basis. For each tool report time saved per case and accepted results divided by attempted cases. Divide total spend including failed calls and retries by accepted results. Report missing pricing or a zero denominator as unavailable. Include citation support and abstention correctness for Q&A, and missed requirements and unsupported findings for intake. Keep held-out judgments outside the execution inputs. Publish aggregates appropriate for the participating team.

Expand a tool when its preregistered quality, time, and cost criteria pass and the install and rollback drills succeed. Revise on a diagnosable miss and re-evaluate on fresh held-out cases. Stop or retain it as experimental when the benefit does not justify the cost. A critical data-handling failure pauses the affected live pilot. An engineering demonstration alone qualifies only as a delivery result.
