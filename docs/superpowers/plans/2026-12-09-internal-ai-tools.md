# Separate proposal · Internal AI tools implementation plan

> **Status.** This is an implementation option for a separately sponsored company pilot. Its tasks, estimates, and release gates apply if that pilot is commissioned. Crossfade's [active build plan](2026-12-09-two-domain-comparison.md) starts with the Signals Engineer's comparison.

**Goal.** Deliver a cited document assistant and a team-specific intake reviewer through the same installable harness. Demonstrate that a second engineer can ship a pack and that the resulting tools earn back their review and operating costs.

**Architecture.** A local CLI dispatches explicitly registered operations to the existing subprocess worker. The host owns the immutable ledger, task snapshots, input projection, and output publication. Packs own domain behavior, prompts, and artifact schemas. A provider adapter is optional. A separate evaluator reads held-out judgments.

**Technology.** Python 3.11+, Pydantic 2.11+, setuptools wheels, YAML/TOML, SQLite and content-addressed files. Scientific clients continue to use NumPy, xarray, Zarr, and Pint. Use the existing pytest and Ruff gates.

**Specification.** [Internal tooling PRD and acceptance criteria](../../../build_pack/prds/PRD-internal-ai-tools.md) · [Architecture review and verification evidence](../../../reviews/2026-12-09-platform-review.md) · [Merged implementation baseline](https://github.com/ifrit98/Crossfade/tree/8bb0629d4ef445177b7441d84ea94a8330661333)

## Global constraints

- Start implementation from current `origin/main`. The reviewed commit is `8bb0629`. The planning checkout is on `docs/latex-thesis`. Bring this plan, the PRD, and the review into the implementation branch together.
- Keep the W0 CLI and single-record Python call working. Preserve content IDs and old store files. Version wire or persistence changes and document each alongside its tests in `build_pack/01_contracts.md` or the affected PRD.
- Keep the offline suite runnable with synthetic inputs and a fixture provider. Trusted, explicitly configured Python packs are the pilot execution model. Worker field restrictions establish evaluation integrity for cooperating packs. They provide no isolation for hostile code.
- Keep source permissions, actual provider credentials, evaluation answers, and raw company cases out of repository fixtures. Use the data owner's approved processing and retention choices for live runs. Apply limits to the particular pilot using the resource.
- W1/W2 scientific decisions have their own gates. W3 can adopt the multi-input interface once ADR-25 has a real export. Treat ADR-26 as a decision to revisit after the field trial.

## Review focus

| Failure a user could encounter | Task and acceptance evidence |
| --- | --- |
| Task YAML or editable pack disappears between run and replay | T2 resolves the archived definition and identifies software drift. |
| Exact operation returns a different answer with identical or empty output lists | T3 compares the typed result and reports the differing field. |
| A second input is missing or a held-out field is nested in otherwise valid input | T5 refuses the incomplete binding and tests the projected worker view. |
| A model call times out after submission or returns an unresolvable citation | T7 accounts for the attempt and T8 refuses to publish an unsupported answer. |
| A pack release changes the output schema and the old reader cannot read new runs | T10 exercises rollback against copies of old and new store data. |

## Sequence, staffing, and deliverables

The ranges below are provisional engineering effort in person-days, including tests and review. They assume one platform engineer, one pack engineer or second-team author, and part-time workflow owners. They exclude time waiting for source access and observing employees. Re-estimate after the clean-wheel and model-adapter demonstrations.

| Checkpoint | Work and dependency | Lead | Planning range | Exit demonstration |
| --- | --- | --- | --- | --- |
| Establish the baseline | T0 and T1 can start together | Product owner and platform engineer | 2–4 | A fresh installation runs the offline fixture. Pilot measurement sheet is ready. |
| Trust a replay | T2 follows T1. T3 follows T2. T4 can start alongside T2. | Platform and scientific pack maintainers | 5–9 | An external task survives deletion and a changed deterministic answer is caught. |
| Author a tool | T5 follows T2–T4. T6 follows T5. | Platform engineer with pack author | 5–9 | A two-document operation sees only declared inputs and emits a text artifact. |
| Use a model | T7 follows T6. T8 follows T7. T9 starts after T7 and the starter handoff in T6. | Platform engineer, Q&A author, second-team author | 8–15 | Both pilots install and run through the same released interface. |
| Release and decide | T10 uses both pilot candidates. T11 uses T0's rubric and T10's installed releases. | Release owner and workflow owners | 3–6 plus field observation | A colleague rolls back a release. Owners record a decision for each tool and deployment mode. |

If staffing is tight, finish the portable run checkpoint first. The second-team author can prepare intake examples and a manual baseline while the platform engineer builds the public interface. Reserve a distinct person for the intake authoring exercise because it measures whether the documented interface transfers between engineers.

## Ownership of the code

Paths are relative to the implementation checkout. Paths described as new below are proposed deliverables.

| Area | Existing files and proposed additions | Owns |
| --- | --- | --- |
| Packaging and CLI | `pyproject.toml`, `crossfade/cli.py`, root `tasks/` and `crossfade.toml`, plus new `crossfade/resources/` | Installed defaults, runnable demo, named input syntax, commands and exit codes. |
| Ledger and replay | `crossfade/records.py`, `crossfade/runs.py`, `crossfade/tasks.py`, plus new `crossfade/provenance.py` | Canonical snapshots, format readers, run provenance, replay verification. SQLite remains an index. |
| Pack execution | `crossfade/packs.py`, `crossfade/runs.py`, plus new `crossfade/inputs.py` | Role binding, field access, read-only input views, and controlled output publication. |
| Pack authoring and model use | New `examples/pack_starter/`, `crossfade/model_calls.py`, `integrations/pilot_provider/` | Independently buildable pack example, small model-call contract, one chosen live adapter. |
| Employee tools | New `pilot_tools/doc_qa/` and `pilot_tools/intake_review/`, each with its own `pyproject.toml`, package, tasks, and tests | Separate distributions with their own versions, employee commands, domain logic, and owners. |
| Evaluation and release | New `evaluation/pilot/`, `docs/internal-tools/pilot-charter.md`, and `docs/internal-tools/release.md` | Rubric and scorecard, local install and rollback instructions, and owner handoff. |

## Build tasks

Use one reviewable change per task, splitting a task when its interface and migration can ship independently. For each software task, first run its named test against the prior implementation and observe the expected failure. Finish by running the named test and the common gate, then commit the implementation with its contract updates. Commands below assume the implementation checkout and its development environment are active.

### T0 — Establish the pilot baseline

- [ ] In `docs/internal-tools/pilot-charter.md`, enter the two workflow owners, users, current manual steps, permitted document sources, and release/support owner. Keep confidential case content in the approved team location and refer to opaque case IDs. Begin T1 immediately.
- [ ] Create `evaluation/pilot/cases.example.jsonl` with synthetic answerable, unanswerable, complete-intake, and missing-evidence cases. Separate deployment inputs from a reviewer-only answer key. Capture baseline timing, outcome, and correction fields from the PRD.
- [ ] Before either live trial, have its owner freeze the case selection, acceptable quality and time/cost thresholds, pricing basis, and review rubric. Record date and version. Baseline acquisition is complete when a reviewer can score a manual example and trace the elapsed time. Record unresolved provider, data, or staffing decisions with the task they actually block.

### T1 — Ship an installable offline demo

- [ ] Add `tests/test_distribution.py::test_wheel_demo_in_empty_directory`. Build a wheel, install it into a fresh environment, launch the installed executable from an unrelated directory with the source checkout absent from the import path, and assert the demo ingests, executes, replays, and verifies a clean store.
- [ ] In `pyproject.toml` and `crossfade/resources/`, package the two task YAMLs, default fixture registry, and demo inputs or a deterministic generator. Use `importlib.resources` for installed defaults. Preserve explicit `--config`, local project config, and existing task paths. Test precedence in that order, with the packaged default last. If build-time copies are needed, compare their contents with the canonical files in the wheel test.
- [ ] Add `crossfade --store DIR demo` to `crossfade/cli.py`. Print a real run ID, fixture answer, and replay outcome. Update `README.md` and the dated status section in `HANDOFF.md` to name the merged work and show the clean-install command.
- [ ] Run `python -m pytest -q tests/test_distribution.py tests/test_cli.py`. The installed demo passes with no provider access and no pre-existing files in the working directory.

### T2 — Archive the executed task and software provenance

- [ ] In new `tests/test_portable_replay.py`, run an external wheel and a TaskSpec stored under a nonstandard filename. Remove the original YAML, change to another directory, and replay. Add cases for a changed task with the same version, a missing pack revision, a corrupt snapshot, and a v1 run with incomplete provenance.
- [ ] In `crossfade/provenance.py` add `archive_task(store, task) -> str` and `load_archived_task(store, digest) -> TaskSpec` for the current scientific task. Hash canonical validated JSON, publish it atomically under its content hash, and verify on load. T6 extends the same functions to tool tasks.
- [ ] Introduce versioned run fields for the task digest, pack identity, and retrievable environment manifest. Resolve the core and pack from their executing distributions and actual files, or a source digest for editable code. Record Python/platform and resolved distribution versions. Release manifests retain wheel hashes and an installable lock or wheelhouse reference. Keep credentials and credential-bearing package URLs out of manifests. Expose missing or unverifiable provenance explicitly.
- [ ] Update `runs.execute`, `replay`, store verification, and export. Write snapshots before run publication. Prefer the archived task for every new run. For v1 history, retain inspection and the existing bundled-task lookup, label best-effort replay, and give a precise reason when a definition is unavailable. Refuse a verified replay on a missing or mismatched artifact before starting work.
- [ ] Run `python -m pytest -q tests/test_portable_replay.py tests/test_distribution.py tests/test_runs.py`. New runs replay from a relocated store with their recorded dependencies installed. Corrupt evidence fails explicitly and historical files retain their bytes.

### T3 — Define exact replay at the result boundary

- [ ] Add `tests/test_replay_semantics.py`. Assert a mismatch for a changed quantity with `outputs=[]`, a changed unit or origin, an altered answer or uncertainty state, and equal payload bytes under a different semantic record ID. Assert equivalent dictionary key ordering passes.
- [ ] In `crossfade/runs.py`, implement `compare_exact(prior: Run, candidate: Run) -> None`. Compare canonical typed result content, including quantities, ordered output record IDs, applicability, forward check, uncertainty, alternatives, and semantic diagnostics. Keep attempt IDs, timestamps, and execution telemetry on the run. Report the first differing field with both run IDs through `ReplayMismatch`.
- [ ] Record the candidate execution and comparison outcome separately so a mismatch remains inspectable. Refuse exact verification of an unsuccessful original, signal a failed candidate in the CLI exit status, and preserve retry linkage. Keep the existing explicit refusal for tolerance operations until a pack defines its comparator.
- [ ] Run `python -m pytest -q tests/test_replay_semantics.py tests/test_runs.py tests/test_cli.py`. An unchanged T0 fixture verifies, while the review's `1` to `2` case returns a mismatch.

### T4 — Resolve two W0 contract discrepancies

- [ ] Extend `tests/test_runs.py` with mixed and all-missing units on upstream assertions. In `packs/summary_fixture/ops.py` preserve the raw input, omit an unlabeled quantity, name it in diagnostics, and mark a mixed answer partial or a wholly unusable answer unsupported. An explicit dimensionless unit `"1"` stays valid. Version the changed operation.
- [ ] Proposed W0-F11 amendment for maintainer review: a descriptor-only anchor may use a structured payload of its descriptors and requires no array payload. This matches the published fixture and keeps prior IDs usable. Align `build_pack/01_contracts.md`, `build_pack/prds/PRD-W0-workbench.md`, and the anchor acceptance assertions. If a consumer needs absent payloads, scope that representation change separately.
- [ ] Run `python -m pytest -q tests/test_runs.py tests/test_records.py`. Confirm the fixture still reproduces its anchor and upstream confidence stays separate from computed uncertainty.

### T5 — Bind named inputs and enforce field projection

- [ ] Create `tests/test_input_views.py` with two records named `submission` and `checklist`. Assert both role-to-ID bindings survive inspect, export, and replay. Test reversed roles, duplicate/unknown roles, absent required inputs, explicit capability failure, shared parents, and a legacy positional input. Include a subprocess test that inspects exactly what an ordinary pack can read.
- [ ] Add `execute_inputs(store, task, op, inputs: dict[str, Record], params, ... ) -> Run`. Adapt the current `execute(..., record, ...)` through role `input`. Preserve ordered `Run.inputs` for existing consumers and persist the role mapping for new runs. Validate each role through assess, read immutable records by ID, and resolve every binding on replay. Add repeatable `--input role=RECORD_ID` to `assess` and `run`, mutually exclusive with the original positional record argument.
- [ ] In `crossfade/inputs.py` define `InputRole` with required capabilities and allowed fields annotated with availability. Normalize a v1 task into a single `input` role. Add explicit role declarations in a versioned task schema, reused by T6. Project structured fields by declared paths, including inside nested objects, and filter array variables, coordinates, attributes, and oracle regime metadata. Package the resulting views for the child. Expose the existing output-publication operation through a scoped writer without a general store reader. Test missing optional fields and the original scientific fixture's units, masks, and processing convention.
- [ ] Define a versioned pack interface for role-aware operations in `crossfade/packs.py`. Keep the v1 fixture call shape through a compatibility facade for `ctx.store.load_payload(record)` and `ctx.put(...)`. Route assessment through the same sanitized metadata policy. Code that genuinely needs unrestricted reads must use an explicitly diagnostic path with recorded provenance. Keep diagnostic attempts out of pilot quality scores. Exercise the existing worker failure, interrupted publication, and orphan-output tests.
- [ ] Run `python -m pytest -q tests/test_input_views.py tests/test_packs.py tests/test_runs.py tests/test_cli.py`. Verify a shared parent is visible through lineage, both role bindings are preserved, and the held-out marker never appears in either the ordinary worker's input or metadata.

### T6 — Ship a text artifact contract and pack starter

- [ ] Add `tests/test_tool_packs.py` and extend the distribution test. Install a starter wheel into a clean environment, register it by import path, and run it with two synthetic text inputs. The result and source references must remain inspectable after the author's files move.
- [ ] In `crossfade/tasks.py`, retain the v1 scientific schema and add a strict `ToolTaskSpec` with schema version 2, profile `tool`, task ID/version, named input roles and field availability, parameter contract, and output artifact schema reference. Dispatch on version/profile in task loading and snapshot loading. Reuse `Result.answer` and `outputs`. Store a tool artifact as versioned structured content with media type, schema ID, stable source references, and parent IDs. Give tool records a versioned contract that needs no scientific capability label. Keep v1 record hashing and parsing byte-compatible.
- [ ] Build `examples/pack_starter/` as a standalone wheel with its own operation, packaged task, explicit config example, input fixture, and conformance test. Document the minimum author steps in its README. Add `crossfade inspect RUN_ID --outputs` for reading typed artifact content from the store. Have the second-team author use the same starter that ships to users.
- [ ] Run `python -m pytest -q tests/test_tool_packs.py tests/test_distribution.py tests/test_tasks.py tests/test_records.py`. The external pack emits a cited text artifact, and unmodified v1 fixture data still pass integrity checks.

### T7 — Add one model-call adapter and accountable reruns

- [ ] In `tests/test_model_calls.py`, use a deterministic fixture adapter to exercise success, timeout, rejected input size, malformed response, redacted provider errors, and unknown usage. Assert `inspect` and a refused exact replay issue zero calls. Assert a requested rerun gets a new linked run ID.
- [ ] In `crossfade/model_calls.py` define `ModelAdapter.generate(request: ModelRequest) -> ModelResponse`. Include the versioned prompt/template digest, requested model and generation settings, declared input references, response data, reported model revision and usage when available. Store versions and billing metadata separately from artifact identity. Declare model-backed operations variable. Expose `crossfade rerun RUN_ID` for an explicit fresh invocation with archived inputs, task, and request settings.
- [ ] Put the provider-specific implementation in `integrations/pilot_provider/` after the owner chooses the approved backend. Resolve its secret at call time. Check allowed model, input size, maximum output tokens, timeout, and the owner's per-call budget before dispatch. For a monetary cap, require an approved price basis or an enforceable provider-side limit. If the outcome is uncertain after submission, persist an indeterminate billing outcome and require an explicit retry. Keep prompts, source text, and raw provider exceptions out of operational logs. Store authorized evidence under the pilot retention rules and check exports and scratch paths for credential leakage.
- [ ] Run `python -m pytest -q tests/test_model_calls.py tests/test_cli.py` with provider access disabled. Once access is available, run one authorized synthetic smoke case against the chosen adapter, inspect its model metadata and usage, and record its outcome separately.

### T8 — Release candidate for document Q&A

- [ ] In `pilot_tools/doc_qa/`, provide `cf-ask import-corpus DIRECTORY` to normalize approved local text, store a versioned corpus snapshot, and print its ID. Assign stable document and passage IDs. Start with a deterministic lexical retriever. Record the corpus ID, selected passages, retrieval settings, and prompt version. Keep a case's question and the corpus in distinct input roles and keep held-out judgments with the evaluator.
- [ ] Implement the employee command `cf-ask --corpus RECORD_ID "question"`. Ingest the question, bind it with the corpus, and use T7 to produce answer claims with passage references. Validate that every claim cites an included passage from that snapshot. Abstain on insufficient evidence or a citation that fails resolution. Show source passages and the run ID.
- [ ] Run `python -m pytest -q pilot_tools/doc_qa/tests` for an answerable case, an unsupported question, a stale passage ID, and an updated corpus. The deterministic suite checks resolution and failure behavior. A reviewer scores whether cited passages actually support the claims on held-out pilot examples.

### T9 — Independent release candidate for intake review

- [ ] Give the second-team engineer the released starter, two synthetic input examples, and the checklist rubric. Have them create `pilot_tools/intake_review/` as a standalone distribution. Record setup time, questions, copied scaffolding, and any requested core changes. If a core change is justified, test it in its own change and record its effect on both packs.
- [ ] Include documented manifest examples for ingesting a submission and checklist. Implement `cf-review --submission RECORD_ID --checklist RECORD_ID`. Return an editable draft with one entry per checklist item, a stable item ID, supporting submission passages or a missing-evidence reason, both input IDs, and a run ID. The owner edits or accepts the draft outside the source system.
- [ ] Run `python -m pytest -q pilot_tools/intake_review/tests` for complete and incomplete submissions, a revised checklist, swapped input roles, an unsupported finding, and two inputs with common provenance. Show that one colleague can install and use the wheel without editing Crossfade. Capture reviewer corrections for T11.

### T10 — Package, roll out, observe, and roll back

- [ ] In `docs/internal-tools/release.md`, record release owner, internal distribution location, compatible core/pack/model versions, checksums, dependency lock, supported platform, operator commands, and a support contact role. Package task resources, prompts, schemas, and a synthetic smoke case inside each distribution.
- [ ] Add `tests/test_release_upgrade.py` for the previous supported release and candidate wheels. Smoke-test both tools from a fresh directory. Back up and verify a real-format store copy, upgrade, read old evidence, write a new run, and roll back. Exercise the old binary against its compatible snapshot. Retain the newer store separately with its compatible reader so post-upgrade evidence remains accessible.
- [ ] Record per-attempt elapsed time, worker startup, provider latency, peak memory where supported, token usage, and failure category. Run a representative small and large case. The review's 0.600 s local median is a fixture observation. Profile the dominant cost against the pilot target before budgeting for persistent workers, indexing, batching, or a shared service.
- [ ] Run `python -m pytest -q tests/test_release_upgrade.py tests/test_distribution.py`. Stage release to the owners, then to the agreed pilot cohort after a colleague completes the install/rollback drill. On a regression, restore the previous release and store snapshot and record the affected run IDs.

### T11 — Score the pilots and choose the next investment

- [ ] Add `evaluation/pilot/score.py` and `evaluation/pilot/test_score.py`. Join run and review records by case ID, keep manual/assisted pairs together, and account for failures and retries. Test a rejected draft, missing usage/pricing, an unpaired case, and zero accepted outcomes. Run `python -m pytest -q evaluation/pilot`.
- [ ] For each tool, report paired time saved including corrections, acceptance rate and quality errors, latency distribution, total spend, cost per accepted task, and sample size. Distinguish fixture behavior from human-scored outcomes. Record the second engineer's authoring effort and the colleague's installation and rollback result.
- [ ] Owners compare the results to T0's frozen criteria and record **expand**, **revise**, or **stop** per tool. Give each failed criterion an owner and one next experiment. Record whether the existing core supported both packs and which shared abstractions earned their maintenance cost.
- [ ] Decide ADR-26. Continue local distribution if it serves the cohort. If users require shared documents, concurrent execution, or centralized access, write a separately estimated hosted milestone addressing identity, per-tool and per-record authorization, credential and store isolation, retention, durable jobs, quotas, observability, restore testing, and staged cutover. Size those features from observed usage and approved company policies.

## Common verification and handoff

Run the existing repository gate from the implementation checkout using its active development environment:

```sh
ruff check crossfade packs tests
ruff format --check crossfade packs tests
python -m pytest -q
```

As new directories land, extend the lint/format targets to them and explicitly collect the starter, provider integration, pilot pack, and evaluation tests in CI. The current pytest configuration starts in `tests/`. Run the installed-wheel test outside the repo on the supported deployment platform, retain the offline demo, and report any platform-specific skips. Retest resource-limit enforcement on a host that supports it if the release relies on that guarantee.

| PRD requirements | Owning tasks | Evidence at handoff |
| --- | --- | --- |
| IT-01, IT-02, IT-03 | T1, T2, T3, T7 | Wheel install log, portable external task, comparer regressions, archived model result and linked fresh run |
| IT-04, IT-05 | T4, T5, T6 | W0 compatibility run, two-input lineage, worker projection tests, standalone text pack |
| IT-06, IT-07, IT-08 | T7, T8, T9 | Approved adapter smoke result, cited Q&A examples, editable intake drafts, scored exceptions |
| IT-09, IT-10, IT-11 | T0, T9, T10, T11 | Independent authoring notes, release and rollback evidence, paired pilot scorecards, deployment decision |

**If commissioned, start the company pilot with T1.** Write the installed-wheel regression test against its selected baseline. T0 can proceed with the workflow owners while that change is built.
