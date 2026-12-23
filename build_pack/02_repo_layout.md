# 02. Repository layout

This guide covers the W0 workbench, synthetic comparisons and reviewer handoff on `main`. The [roadmap](../plans/implementation-order.md) tracks merged changes and remaining decisions. The [original proposed layout](https://github.com/ifrit98/Crossfade/blob/06223cc5a2a1378ab8abfe4b6c7f2b45488f67d3/build_pack/02_repo_layout.md) also describes later slices.

## Tree

```text
crossfade/
├── pyproject.toml                 package, dependencies, pytest and Ruff
├── .python-version                shared rehearsal interpreter
├── uv.lock                        dependency lock
├── crossfade.toml                 explicit pack list
├── crossfade/                     local W0 workbench
├── packs/                         profile_fixture/ and summary_fixture/
├── tasks/                         profile.weighted_rms_width.v0.1.yaml and summary.compare.v0.1.yaml
├── fixtures/t0_golden.json        W0 reference examples
├── experiments/first_comparison/  synthetic cases, rules, separate keys, scripts and handoff
├── tests/                         workbench, comparison, packet and runtime checks
└── .github/workflows/
    ├── ci.yml                     Linux rehearsals and builds, Windows launcher checks
    └── qualify-linux-macos.yml    opt-in public synthetic transfer for operators
```

## Module responsibilities

| Module | Implemented responsibility |
| --- | --- |
| [records.py](../crossfade/records.py) | Validate units, store arrays and structured payloads, track lineage and verify integrity |
| [tasks.py](../crossfade/tasks.py) | Load task specifications and classify field availability |
| [packs.py](../crossfade/packs.py) | Define the operation protocol, load explicitly registered packs and assess eligibility |
| [runs.py](../crossfade/runs.py) | Execute a single operation in a subprocess, archive the task, publish a run and compare replay results |
| [db.py](../crossfade/db.py) | Set up the SQLite index |
| [cli.py](../crossfade/cli.py) | Parse commands, read input files and print results |

The local store defaults to `store/`. Look under `blobs/` for Zarr or JSON payloads, `records/` for manifests, `tasks/` for archived task snapshots and `runs/` for run records. The index is `index.sqlite`. The [synthetic handoff](../experiments/first_comparison/README.md) uses separate execution and replay stores. Its Markdown reports and optional HTML walkthrough live in the review directory.

## CLI

After the [locked setup](../README.md#running-the-w0-workbench), run `.venv/bin/crossfade --help` from the checkout root. Set optional `--store PATH` and `--config FILE` before the subcommand. The following arguments match the W0 parser.

```text
ingest   --manifest MANIFEST payload
inspect  id
assess   --op OP [--params PARAMS] [--seed SEED] task record
run      --op OP [--params PARAMS] [--seed SEED] task record
replay   run_id
verify
export   out_dir
```

- `ingest` reads JSON or a Zarr directory and a YAML manifest. `inspect` accepts a run ID or a record ID. For a record it also lists consuming runs.
- `assess` and `run` take a task YAML path, a record ID and a registered operation ID. Parameters come from a YAML file. Only execution uses the seed.
- `verify` checks the store for mismatches and orphans. A mismatch gives a nonzero exit status. `export` writes `out_dir/store.tar`. Choose a directory outside the store.

The [CLI acceptance test](../tests/test_cli.py) creates its inputs in a temporary directory and exercises all seven commands. Try the [CLI quickstart](../QUICKSTART.md) to inspect a real store, a refusal and a replay.

## Packs and experiments

The [registry](../crossfade.toml) lists two fixture packs. Each has an initializer and an `ops.py` implementation.

- [profile_fixture](../packs/profile_fixture/) computes weighted RMS width on supplied point weights.
- [summary_fixture](../packs/summary_fixture/) imports uniquely named upstream quantities with explicit units. See [W0](prds/PRD-W0-workbench.md) for handling of missing units, duplicate names and confidence.

The [comparison scripts](../experiments/first_comparison/) handle conversions, role assignments, sealing, reproduction and reporting for the two fixtures. The proposed general bench, core report commands, simulators and learned models remain design work in [W1](prds/PRD-W1-first-task.md) and [W2](prds/PRD-W2-transfer-charter.md). A named upstream export is still needed for [W3](prds/PRD-W3-output-only-adapter.md).

### Independent review

The [overview](../experiments/first_comparison/reviewer/overview.md) is safe to read before replay. The native [reviewer helper](../experiments/first_comparison/reviewer/review.sh) and the portable launchers below produce the same three reply files. The sender runs [`python3 -m experiments.first_comparison.sender.verify`](../experiments/first_comparison/sender/verify.py) from a trusted checkout with the [original evidence for that delivery](../experiments/first_comparison/send-review.md#verify-a-completed-reply-offline). This separate command uses the Python standard library and requires no installed workbench or Docker engine.

### Portable replay

The [architecture guide](../ARCHITECTURE.md) traces the [native experiment](../experiments/first_comparison/README.md) through the container boundary. Under [`experiments/first_comparison/container/`](../experiments/first_comparison/container/) the responsibilities split by stage.

| Stage | Files |
| --- | --- |
| Build and seal | `produce.py` exports the committed sources and builds the `Dockerfile`. `seal.py` creates and verifies the paired release. |
| Review | `review.sh` and `review.ps1` start `host.py` for local checks and Docker. `review.py` runs the two stages inside the guest. |
| Qualify | `qualify.py` prepares a transfer, runs the automated review and compares receipts. `cross_host.py` records or reconstructs controls and checks for a cold engine. |

## Development workflow

[pyproject.toml](../pyproject.toml) declares runtime and development dependencies. Use [uv.lock](../uv.lock) for the shared rehearsal. Run the [repository gate](../AGENTS.md) locally. [CI](../.github/workflows/ci.yml) checks dependencies, lint, formatting, tests and both handoffs on pull requests and pushes to `main`. See the [runbooks](../RUNBOOKS.md) for the separate public workflow and release evidence.

W0 acceptance IDs map to tests such as `test_w0_at20_demo_sequence`. See [pack checks](../tests/test_packs.py), [replay checks](../tests/test_runs.py), [comparison checks](../tests/test_first_comparison.py) and [information-loss checks](../tests/test_adversarial_comparison.py).

The Python suite includes [independent arithmetic and reference checks](../tests/test_comparison_checks.py) and [reply verification tests](../tests/test_sender.py). CI exercises the sender command in the [native packet test](../tests/test_reviewer_packet.sh) and after both Linux launcher runs. [Run the native checks locally](../experiments/first_comparison/rehearsal-checks.md#reproduce-the-checks) when changing the [reviewer templates](../experiments/first_comparison/reviewer/) or the handoff.

[Producer](../tests/test_container_producer.py), [reviewer](../tests/test_container_reviewer.py) and [qualification](../tests/test_container_qualification.py) tests cover the portable workflow. The [two-build rehearsal](../tests/check_container_build.py) runs separately from pytest.
