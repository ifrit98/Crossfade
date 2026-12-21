# Crossfade runbooks

For senders, test operators and maintainers. **If you are reviewing a delivery, stop here and use the guide supplied with it.** Automated rehearsals open the answers.

| Job | Entry point | Evidence to keep |
| --- | --- | --- |
| Learn the workbench | [CLI quickstart](QUICKSTART.md) or [both profile examples](README.md#running-the-w0-workbench) | A local store or a complete review directory |
| Replay a single native bundle by hand | [Prepare, seal, replay and pause](experiments/first_comparison/README.md#prepare-the-checkout) | Original digest, linked attempts and first reading |
| Ask for an independent review | [Choose a delivery and send it](experiments/first_comparison/send-review.md) | Original release, separate seals and the private three-file reply or blocker |
| Test one release across hosts | [Operator procedure below](#qualify-one-portable-release) | Unchanged transfer, independent controls, cold-start evidence and receipts |
| Change the code or documentation | [Development checks](#change-and-verify-the-workbench) | Revision, tests, affected rehearsals and remaining limits |

## Stage a human review

1. Check whether the colleague already has a packet or has returned feedback. Confirm the OS, CPU and approved tools before choosing a route. Keep the original release and its digests together privately. A new build or a new pair of bundles starts a different series.
2. Use the [sender checklist](experiments/first_comparison/send-review.md#before-sending) for the exact files and suggested message. Verify the delivery on a separate copy. Keep operator controls, answer keys, meeting materials and your conclusions out of the initial delivery.
3. Wait for both blind reports and saved first impressions before evaluation. Preserve the first notes even if the reviewer changes their mind. Check the [returned digests and run IDs](experiments/first_comparison/send-review.md#when-the-reply-arrives) against that issuance.
4. After the exercise, bring the [brief](docs/two-domain-comparison-brief.md) and [decision sheet](output/pdf/comparison-decision.pdf) to the Signals Engineer. Capture the judgment to reuse, a case that would disprove it, rework on B and any observed time. [Record the decision](experiments/first_comparison/charter.md) to proceed, revise or defer. Unobserved effort and scientific thresholds stay open.

## Qualify one portable release

This is an automated engineering check. For the completed Linux x64 and Apple silicon series, start with the [pinned result](experiments/first_comparison/container/LINUX-MACOS.md#verified-run-at-520dcbf). Recover the retained packet, independently supplied control record, source revision and both receipts before adding a host. **Do not rebuild to extend that series.**

1. **Choose the test.** For a fresh Linux and Mac pair follow the [two-host procedure](experiments/first_comparison/container/LINUX-MACOS.md#choose-the-transfer-route). Prefer private transfer. The optional public workflow needs explicit distribution approval for that run. Ordinary CI publishes no packet.
2. **Preserve identity.** For other host combinations use [prepare once](experiments/first_comparison/container/QUALIFICATION.md#1-prepare-once-on-the-producer). Keep the original `transfer/packet/`, `transfer/control/` and independently recorded transfer digest. For a transfer reconstructed from the Linux workflow, the successful consumer workspace contains the same two directories under `transfer/`. Check against the original `transfer_sha256` in `control.json`.
3. **Start cold.** Save host OS, CPU, Python and Docker versions and the image listing before running. Neither image ID may already be present for a cold claim. [Run the correct launcher](experiments/first_comparison/container/QUALIFICATION.md#2-run-on-a-separate-consumer) in a new shared folder. Keep the log and `qualification.json`, or preserve the failed workspace.
4. **Compare.** Use [`compare --linux-macos`](experiments/first_comparison/container/LINUX-MACOS.md#compare-both-receipts) for exactly that pair. For a later Windows run use the [general comparison](experiments/first_comparison/container/QUALIFICATION.md#3-compare-the-receipts) with all three receipts and the original digest. Check the reported machines and shells against independent host records. A second shell on Linux does not exercise Windows.

Keep originals and evidence outside Git in approved storage. Temporary paths in these procedures are workspaces. Save the release, controls, logs and results before cleanup or artifact expiry. Do not publish human replies, private paths, credentials or producer stores.

## Recover from a failure

Stop at the first failure. Save the stage, revision, expected digest, redacted error, attempted IDs and verification file if present. Preserve the failed directory and use a new one when a fresh attempt is needed.

| Symptom | Next action |
| --- | --- |
| Locked sync or imports fail | Use the issued revision and [locked setup](README.md#running-the-w0-workbench) in a fresh checkout. Check dependency health with `.venv/bin/python -m pip check`. Keep any environment you still need. |
| Assessment refuses an input | Inspect the record, validation notes, parameter errors and required fields. Resolve missing units or capabilities with the source owner. Never invent them. |
| Store verification reports differences | Confirm `--store` points to the original store. Inspect the named records, blobs and archived tasks against a preserved copy. Mismatches cause a nonzero exit. Inspect orphan lists even after exit zero. |
| A checksum or software check fails | Compare with the independently retained original and [diagnose the named difference](experiments/first_comparison/README.md#recover-from-a-mismatch). Recover original bytes or reissue the complete pair. Do not regenerate a checksum to accept edited inputs. |
| Docker cannot load or mount the release | Check local Linux containers, guest architecture, path sharing and the [verified image identity](experiments/first_comparison/container/README.md#runtime-manifest-v1). Preserve the engine version and first error. Never substitute a tag. |
| Replay succeeded but evaluation has not started | Save first impressions and resume evaluation in the original review folder. For a partial container evaluation, preserve it and [restart in a fresh folder](experiments/first_comparison/container/REVIEW.md#if-blocked). |
| Wrong key, prior exposure or unexpected judgment | Follow the [release failure checks](experiments/first_comparison/rehearsal-checks.md#failure-rehearsal). Record what was seen and when. Repeating an exposed example cannot restore blindness. An inconclusive result may be correct. |

## Change and verify the workbench

Start from a clean checkout with the [locked environment](README.md#running-the-w0-workbench). The [repository gate](AGENTS.md) uses the main checkout’s environment even in a linked worktree. Run at the root of the tree under test.

```sh
V="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin"
"$V/ruff" check crossfade packs tests experiments/first_comparison &&
"$V/ruff" format --check crossfade packs tests experiments/first_comparison &&
"$V/python" -m pytest -q
```

- Exercise every new behavior. Record contract changes in [the contracts](build_pack/01_contracts.md) or the relevant [slice PRD](build_pack/prds/). Follow the [maintenance conventions](HANDOFF.md#8-conventions-to-keep) for shared documents and LaTeX.
- For intentional dependency changes run `uv lock --managed-python`, review the lockfile diff, repeat the locked sync and verify the [producer pins](experiments/first_comparison/container/README.md#verification-and-troubleshooting).
- For native changes or handoff instructions, run the [paired shell check](experiments/first_comparison/rehearsal-checks.md#reproduce-the-checks) on the committed tree. Those scripts expect a local `.venv` at the checkout root.
- For portable changes, [compare two builds](experiments/first_comparison/container/README.md#verification-and-troubleshooting) on Linux x64. [CI](.github/workflows/ci.yml) tests both launchers on one Linux host and Windows startup separately. Scope release claims to actual host evidence.
