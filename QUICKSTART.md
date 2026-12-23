# Workbench quickstart

Use this guide for local development. If you received a review packet, start with the [reviewer overview](experiments/first_comparison/reviewer/overview.md) and use the instructions and revision supplied with your delivery.

Start in the repository root on macOS or Linux. Complete the [locked setup](README.md#running-the-w0-workbench). Run the blocks below in order in one POSIX shell. All data goes into a new temporary directory. Keep the printed path to inspect it later.

For the two **delay profile** examples, go straight to the [first report](README.md#running-the-w0-workbench) and [information-loss demonstration](README.md#what-does-a-width-leave-out). For a staged single example use the [manual replay](experiments/first_comparison/README.md#prepare-the-checkout).

## Ingest one upstream claim

This is the summary fixture from the [CLI acceptance test](tests/test_cli.py). A system reports a range with units and confidence. The experiment here is to see exactly what the workbench can do with that claim.

```sh
work="$(mktemp -d)"
echo "$work"
store="$work/store"
cli=.venv/bin/crossfade
py=.venv/bin/python
task=tasks/summary.compare.v0.1.yaml
cat > "$work/summary.json" <<'JSON'
{"assertions":[{"name":"range","value":12.5,"units":"km","confidence":0.7}]}
JSON
cat > "$work/summary.yaml" <<'YAML'
kind: summary
source_system: legacy
capability_label: C0
capabilities: [upstream_asserted]
YAML
"$cli" --store "$store" ingest "$work/summary.json" \
    --manifest "$work/summary.yaml" > "$work/record.json"
record=$("$py" -c 'import json, sys; print(json.load(sys.stdin)["id"])' < "$work/record.json")
echo "$record"
```

The record ID identifies the input. Each subsequent command uses this same store. The default pack configuration comes from [`crossfade.toml`](crossfade.toml) in the checkout root.

## Ask two different questions

```sh
"$cli" --store "$store" assess "$task" "$record" --op summary.import
rc=0
"$cli" --store "$store" assess tasks/profile.weighted_rms_width.v0.1.yaml \
    "$record" --op profile.weighted_rms_width > "$work/refusal.json" || rc=$?
cat "$work/refusal.json"
test "$rc" -eq 1
```

Look for `supported` on the import, then `unsupported` with `missing_coord:delay` and `missing_var:weight` on the profile assessment. A range claim cannot supply the weighted delay samples required for a width. Neither assessment executes a worker.

## Run, replay and inspect

```sh
"$cli" --store "$store" run "$task" "$record" --op summary.import > "$work/run.json"
original=$("$py" -c 'import json, sys; print(json.load(sys.stdin)["run_id"])' < "$work/run.json")
"$cli" --store "$store" replay "$original" > "$work/replay.json"
"$cli" --store "$store" inspect "$record" > "$work/inspection.json"
"$py" - "$work" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
run, replay, inspection = [
    json.loads((root / name).read_text())
    for name in ("run.json", "replay.json", "inspection.json")
]
assert run["status"] == replay["status"] == "succeeded"
assert replay["attempt_of"] == run["run_id"]
assert replay["run_id"] != run["run_id"]
assert {r["run_id"] for r in inspection["runs"]} == {run["run_id"], replay["run_id"]}
print("Original", run["run_id"], "Replay", replay["run_id"])
print(run["result"]["quantities"]["range"])
print(run["result"]["diagnostics"]["upstream_confidence"])
PY
```

Expect a new run ID with `attempt_of` pointing back to the first run. The range stays `upstream_asserted`. The supplied 0.7 confidence stays in diagnostics. The workbench has made no independent range estimate.

Check `result.answer` as well as `status`. The worker can succeed while returning only part of an answer. For example, [summary import](build_pack/prds/PRD-W0-workbench.md) omits assertions with missing units and explains the omission in `result.diagnostics.reasons`.

## Verify and export

```sh
"$cli" --store "$store" verify
"$cli" --store "$store" export "$work/export"
tar -tf "$work/export/store.tar"
```

Expect empty `mismatches`, `orphans` and `orphan_outputs`. Look for the archived task under `store/tasks/` and both attempts under `store/runs/`. This tar contains the whole local store. Keep it private.

The CLI’s `verify` inspects files in this store. To check a colleague’s three-file reply, use the [offline sender command](experiments/first_comparison/send-review.md#verify-a-completed-reply-offline) with the original bundles and independently retained evidence.

See [all CLI arguments](build_pack/02_repo_layout.md#cli), [how replay works](ARCHITECTURE.md) and [failure recovery](RUNBOOKS.md#recover-from-a-failure).
