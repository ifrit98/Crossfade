# How Crossfade runs today

The local Python workbench (W0) runs one registered operation against one record. The first comparison adds a specific question, two sets of constructed inputs and a staged handoff. The container packages that same calculation for other hosts. No service, model training or general workflow engine is needed.

[Try the CLI](QUICKSTART.md) · [Find a module](build_pack/02_repo_layout.md) · [Read the contracts](build_pack/01_contracts.md) · [Operate a release](RUNBOOKS.md)

## Follow one comparison

```mermaid
flowchart TD
    A["A and B samples + alternate resolution for A"] --> I["Validate units and convert to point weights"]
    I --> W["W0 profile operation in producer store"]
    T["Task and fixture charter"] --> W
    W --> S["Seal three predictions with inputs and software inventory"]
    S --> B["Deliver bundle"]
    S --> H["Retain SHA-256 independently"]
    B --> R["Verify and rerun in a fresh store"]
    H --> R
    R --> V["Verification and blind report"]
    V --> N["Human records first impressions"]
    N --> E["Evaluate the verified replay"]
    K["Matching arithmetic key after pause"] --> E
    E --> F["Comparison and reply"]
```

Each example has three roles and only two observations. The counterexample reuses A. With both examples the reviewer checks six original runs. A successful replay can still produce an inconclusive comparison.

## Workbench boundaries

| Component | Responsibility |
| --- | --- |
| [CLI](crossfade/cli.py) and [tasks](crossfade/tasks.py) | Read a manifest, payload or task. Select an explicit store and operation. The CLI defaults to `store/` and `crossfade.toml` relative to the working directory. |
| [Records](crossfade/records.py) and [index](crossfade/db.py) | Preserve payload bytes, validation state, manifests and parent links. Index records and runs in SQLite. |
| [Registry and assessment](crossfade/packs.py) | Import the trusted packs in [the configuration](crossfade.toml). Validate parameters, eligibility and explicit capabilities before calling the operation’s assessment. A label such as C0 alone grants no capability. |
| [Execution](crossfade/runs.py) | Refuse unsupported or unknown requests before creating a run. For eligible work, archive the validated task, invoke a child process and persist the result or worker failure. |
| [Profile](packs/profile_fixture/ops.py) and [summary](packs/summary_fixture/ops.py) packs | Compute weighted RMS width from a supplied representation, or import upstream assertions with their provenance. Neither pack infers a channel from raw samples. |

A pack is trusted Python with store access. The subprocess supports wall-time and platform-dependent address-space limits. It provides no isolation from hostile code. Use reviewed packs and configuration. The comparison [selects the profile pack explicitly](experiments/first_comparison/run.py) and checks the chartered version and exact determinism.

### What survives a run

```text
store/
  index.sqlite      records, runs and a reserved reports table
  blobs/            hashed Zarr directories and JSON payloads
  records/          record manifests and lineage
  tasks/            validated task snapshots named by hash
  runs/             per-attempt JSON including failed workers
  tmp/              worker scratch space
  reports/          reserved for the proposed general report contract
```

A new v2 run records its input, task hash, operation and version, parameters, seed, execution path and provenance. The W0 `env_lock_hash` hashes `pip freeze` output, falling back to the Python version string if that command fails. The container manifest separately hashes the actual `uv.lock` file. Keep both with the corresponding revision.

**In-store replay** resolves the archived v2 task and checks operation version and determinism. It assigns a new run ID linked by `attempt_of`. For an original success, it compares the complete typed result including ordered output identities. Replaying a failed run is a retry. A successful retry cannot establish equality to a failed result.

## From a prediction to a judgment

1. [Ingestion](experiments/first_comparison/ingest.py) preserves the source and derives a representation. Density requires a width per bin in the declared time unit. Multiplying the two gives mass at the supplied delay. The [fixture rules](experiments/first_comparison/README.md#what-the-fixture-tests) describe the limits of this convention.
2. [Prediction](experiments/first_comparison/run.py) applies the [charter](experiments/first_comparison/charter.yaml) to the width interval and declared resolution. It accepts no key. The bundle contains `predictions.json` and its adjacent SHA-256. The sender keeps the original digest independently.
3. **Fresh-store reproduction** [checks the seal and software](experiments/first_comparison/reproduce.py), rebuilds inputs from the bundle and verifies the role bindings, task, runs, results, readings and reasons. `replay/verification.json` links attempts to originals. No producer store travels with the bundle.
4. [Reporting](experiments/first_comparison/report.py) uses the verified evidence. The blind report withholds adjudication. Later the matching arithmetic key allows a comparison. The [adversarial walkthrough](experiments/first_comparison/adversarial/illustrate.py) presents the evaluated example. These files live beside the replay store.

The synthetic keys are public. The pause protects the sequence of a human exercise through procedure. Record prior exposure. A real trial needs independently controlled references, approved observations and a claim chosen with the Signals Engineer.

## Portable runtime and trust

The [Linux producer](experiments/first_comparison/container/produce.py) exports selected committed files, builds a pinned Linux amd64 image and [seals and rechecks](experiments/first_comparison/container/seal.py) both examples offline. Git substitutes the revision during export. Native and exported source hashes can therefore differ. Generate bundles inside their intended runtime.

| Evidence | What it identifies |
| --- | --- |
| `image_archive_sha256` | Exact delivered tar bytes |
| `image_digest` and `image_id` | OCI image manifest and image configuration respectively |
| `predictions_sha256` | Each original prediction file for this issuance |
| `transfer_sha256` in the operator record | The packet and corresponding operator controls together |

The [host helper](experiments/first_comparison/container/host.py) checks the archive against independently supplied runtime information, verifies its contents, then inspects the identity returned by the local Docker engine. It runs the verified ID on that engine with pulls and networking disabled. The [guest](experiments/first_comparison/container/review.py) checks the pinned runtime and inputs and writes to the review mount. Evaluation is a separate invocation that verifies the existing evidence and matching keys.

Two paths share the launchers. **Human review** pauses for notes and returns three files. **Operator qualification** [automates both stages](experiments/first_comparison/container/qualify.py), inserts a test marker and produces a machine receipt. The [cross-host helper](experiments/first_comparison/container/cross_host.py) reconstructs controls from a trusted checkout and independent record and checks the cold start. Receipt comparison checks consistency across reported hosts. Operator records cannot authenticate a person or establish a scientific result.

See the [verified host combination](experiments/first_comparison/container/LINUX-MACOS.md#verified-run-at-520dcbf) for the limits of current evidence. The [design decisions](build_pack/00_meta_architecture.md) and [future slices](build_pack/04_slices.md) cover proposed extensions.
