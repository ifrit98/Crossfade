# Qualify one Linux transfer on Linux and Apple silicon

**Operator only.** This automatic test opens both answer keys. Keep the test packet, control record, receipts and notes separate from the [human handoff](../send-review.md). Leave Windows for a separate run.

The target is one Linux x64 producer, a different Linux x64 consumer and an Apple silicon Mac running Linux amd64 containers. Both consumers use a trusted checkout of the producer commit and a local Docker engine. Use Python 3.11+ and a POSIX shell. Allow space for the packet, two copies and the loaded image. Keep workspaces outside Git in Docker-shareable directories. Start from the checkout root.

## Verified run at 520dcbf

The [December 2026 run](https://github.com/ifrit98/Crossfade/actions/runs/50716154095) used a one-time pre-merge trigger with both Linux jobs pinned to [520dcbf](https://github.com/ifrit98/Crossfade/commit/520dcbf543614ec3c7853d9d9ab1211dec55dab6). The producer and consumer had distinct hosted runner IDs. A Mac then consumed the same five files. Both consumers started without either image ID and used the POSIX launcher.

| Consumer | Host Python | Docker Engine | Verified load identity |
| --- | --- | --- | --- |
| Ubuntu x64 | 3.12.3 | 28.0.4 | Configuration digest |
| macOS 15.7.1 arm64 | 3.15.1 | 29.3.1 | OCI manifest digest |

The comparison accepted both receipts for transfer `f679510983198a15cfbaa5b8ddbdd4b2a79e917277f1fb07b43bdb39f8ec132c`. The two consumers produced twelve distinct replay attempts linked to the same six originals. Both passed the blind pause, evaluation, report link, walkthrough and reply preservation checks. The public run covers the Linux jobs. The Mac receipt and comparison are retained privately.

This evidence applies to that release and these environments. Use a fresh series for a different release. Windows and the independent human review remain open.

## Choose the transfer route

### Private operator transfer

On the Linux producer use a clean committed revision and the [producer prerequisites](README.md#run-from-the-checkout-root). Preserve the original release and its control record privately.

```sh
stage="$(mktemp -d)"
tools=experiments/first_comparison/container
git rev-parse HEAD
python3 "$tools/produce.py" "$stage/release"
python3 -I "$tools/qualify.py" prepare "$stage/release" "$stage/transfer"
python3 -m experiments.first_comparison.container.cross_host record \
  "$stage/transfer" > "$stage/control.json"
```

Give both operators the same five files under `transfer/packet/` using the approved file channel. Supply `control.json` and the full trusted Git revision independently. The record contains the producer digest and exact retained runtime and prediction checksum text. The operators recover the launchers, qualifier and public evaluation files from the trusted checkout. Neither operator needs the producer stores.

### Optional public synthetic workflow

Use [the manual workflow](../../../.github/workflows/qualify-linux-macos.yml) **only with approval for public distribution**. Ordinary pushes and PRs publish nothing. Select a reviewed revision in Actions and explicitly enable `publish`. The packet and Linux receipt are [downloadable by repository readers](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) for one day. The synthetic control record and hashes remain in the run logs under the repository's log retention policy. Never use this route for human replies, private data or private keys.

The producer uploads only the five packet files. A fresh Ubuntu job downloads that packet, receives the control record through a job output and runs the Linux consumer. It uploads only `qualification.json`. Use a successful run with both jobs completed. For a fresh issuance rerun **all** jobs. Keep the run URL, revision, attempt and engine versions.

On the Mac, verify the repository, reviewed commit and workflow run in Actions. Use that exact trusted checkout. Download the matching artifacts and retrieve the control record separately from the verified producer job log. The commands below use GitHub CLI and jq for a normal manual dispatch. Set `run` to the approved run ID. Work in a fresh POSIX shell from the trusted checkout. The commands use the attempt number from the completed run. The historical pre-merge trigger used a different workflow commit and explicitly pinned both checkouts.

```sh
set -eu
repo=ifrit98/Crossfade
work="$(mktemp -d)"
gh run view "$run" -R "$repo" --json headSha,conclusion,jobs,attempt > "$work/run.json"
test "$(jq -r .headSha "$work/run.json")" = "$(git rev-parse HEAD)"
jq -e '.conclusion == "success" and ([.jobs[] | select(.conclusion == "success") | .name] | sort) == ["linux-consumer","producer"]' "$work/run.json" >/dev/null
attempt=$(jq -er '.attempt' "$work/run.json")
consumer=$(jq -r '.jobs[] | select(.name == "linux-consumer") | .databaseId' "$work/run.json")
producer=$(jq -r '.jobs[] | select(.name == "producer") | .databaseId' "$work/run.json")
gh run view -R "$repo" --job "$producer" --log > "$work/producer.log"
sed -n 's/^.*CF_CONTROL=\({.*}\)$/\1/p' "$work/producer.log" > "$work/control.json"
test "$(wc -l < "$work/control.json")" -eq 1
gh run download "$run" -R "$repo" -n "synthetic-packet-$attempt" -D "$work/packet"
gh run download "$run" -R "$repo" -n "linux-receipt-$attempt" -D "$work/linux"
gh run view -R "$repo" --job "$consumer" --log > "$work/linux.log"
```

Check the Linux receipt against the digest printed by the consumer’s `sha256sum` step. Require exactly one matching log entry. Stop on any error.

```sh
python3 - "$work" <<'PY'
import hashlib, re, sys
from pathlib import Path
root = Path(sys.argv[1])
log = (root / "linux.log").read_text()
entries = re.findall(r" ([0-9a-f]{64})  /[^\n]*/Linux review é/consumer/qualification\.json$", log, re.M)
digest = hashlib.sha256((root / "linux/qualification.json").read_bytes()).hexdigest()
if entries != [digest]:
    raise SystemExit("Missing, ambiguous or mismatched Linux receipt digest")
print("Verified Linux receipt", digest)
PY
```

Preserve the packet and independent control record before expiry. The producer log and trusted checkout supply the control files separately from the packet. This still depends on trusting the repository and authenticated workflow. No signature authenticates the operator.

## Cold consumer run

For private transfers, set `work` to a local folder containing `packet/` and the independently authenticated `control.json`. On each consumer, confirm that `git rev-parse HEAD` matches the full commit supplied by the producer and that the checkout is clean. The transfer digest covers the files in `transfer/`. The `cross_host.py` program itself comes from the trusted checkout. Run on both target machines. With the workflow route the Linux step has already run.

```sh
python3 -m experiments.first_comparison.container.cross_host run \
  "$work/packet" "$work/control.json" "$work/Cold review é"
```

The helper reconstructs and verifies the complete [transfer](QUALIFICATION.md) before calling Docker. It stops if either image digest is present. Choose a fresh engine if needed. Save the engine version, cold-start log and `Cold review é/consumer/qualification.json` or the first error. Preserve failures and retry in a new directory. Keep the original packet unchanged.

## Compare both receipts

On the Mac place the verified Linux receipt at `$work/linux/qualification.json`. Compare it with the local result using the same transfer.

```sh
expected=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["transfer_sha256"])' "$work/control.json")
python3 -I "$work/Cold review é/transfer/control/qualify.py" compare \
  --linux-macos --expected "$expected" "$work/linux/qualification.json" \
  "$work/Cold review é/consumer/qualification.json"
```

Require exactly one reported `Linux x86_64` and one `Darwin arm64` host, matching seals and twelve distinct replay attempts linked to the same six originals. Keep independent host evidence with the receipts. The comparison cannot prove machine identity, a cold start or a human judgment. A second shell or a rebuilt packet does not complete this test.
