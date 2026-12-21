# Qualify the same release on another machine

**For test operators only.** This procedure runs both stages and opens the synthetic answer keys automatically. Keep it away from the Signals Engineer’s independent review. The [reviewer guide](REVIEW.md) preserves the human pause.

For the completed Linux and Mac test see [one Linux transfer on Linux and Apple silicon](LINUX-MACOS.md). It checks for a cold engine and uses `compare --linux-macos` to require the two target architectures. The general procedure below also accepts same-host rehearsals.

**Adding a host to an existing series?** Start at [step 2](#2-run-on-a-separate-consumer) with the verified original `transfer/` and its independently retained digest. For the Linux and Mac series, recover `Cold review é/transfer/` and use `transfer_sha256` from the original `control.json`. Keep both existing receipts for step 3.

## 1. Prepare once on the producer

Use a clean committed checkout and a [newly verified release](README.md#run-from-the-checkout-root) under `$out`. Use ordinary files and directories. The operator program refuses linked sources. From the checkout root, use a separate temporary location with space for a copy of the image.

```sh
stage="$(mktemp -d)"
python3 -I experiments/first_comparison/container/qualify.py prepare "$out" "$stage/transfer"
```

Keep the printed SHA-256 and original release together. Distribute the **same** transfer to each operator. Rebuilding or generating another pair will change the evidence.

| Item | How to supply it |
| --- | --- |
| `transfer/packet/` | Copy the image tar and both sealed bundles unchanged through the approved file channel. |
| `transfer/control/` | Use a trusted route independent of the packet. This contains the test program, launchers, original runtime evidence and two public evaluation files. |
| Printed SHA-256 | Supply independently of the packet. It covers every expected file in both directories. Authenticate the control files before executing the program. A checksum alone cannot establish the sender. |

Do not copy the producer stores, checkout, human handoff or reviewer notes. Keep only `packet/` and `control/` in the transfer. Keep the digest and returned receipts outside it. Extra files, extra directories, links and line-ending changes invalidate the transfer. Preserve the tar as a file. Each operator needs space for the transferred files, a working copy and the loaded image.

## 2. Run on a separate consumer

Use an approved machine with a local Linux container engine, Python 3.11+ and the target shell. Start with a fresh engine or check `docker image ls --all --no-trunc` before running. Both `image_id` (configuration) and `image_digest` (manifest) from `control/retained/runtime.json` must be absent for a cold run. Docker Desktop may list the untagged image only with `--all`. If either digest is present, record a warm rehearsal or choose another engine. Keep the engine version and any setup issues with the qualification record. Do not remove other users’ images.

Place `packet/` and `control/` side by side in a new `transfer/` directory. Start in its parent. Replace the digest placeholder with the independently received value. The output path must be new and outside the transfer. Use a local folder Docker can share.

**Linux x64 or Apple silicon macOS**

```sh
python3 -I transfer/control/qualify.py run 'POSIX review é' --shell sh --expected '<digest>'
```

**Windows x64 with Linux containers and PowerShell 7**

```powershell
py -3 -I transfer/control/qualify.py run 'Windows review é' --shell pwsh --expected '<digest>'
```

The operator program verifies the transferred bytes before starting a launcher. It copies the blind materials to the new workspace, runs replay, opens the evidence links and checks six distinct linked attempts. It saves an automated marker in the notes, adds the keys to the workspace, then starts evaluation as a separate process. It checks the outcomes, walkthrough, links and unchanged reply. Neither container can pull an image or use the network.

Only a completed run writes `qualification.json`. Return this file to the producer. **Do not submit the automated reply as human feedback.** On failure, keep the workspace and report the host, stage, first error and any relevant failed verification. Redact secrets and personal paths. Retry in a fresh directory after addressing the cause.

## 3. Compare the receipts

From the parent of the original `transfer/`, use the saved digest and the returned receipts. Supply the paths that actually exist.

```sh
python3 -I transfer/control/qualify.py compare --expected '<digest>' linux.json windows.json macos.json
```

The check matches each receipt to the transfer, revision, archive, image manifest and configuration. It checks both prediction seals, each original role ID and distinct new attempt IDs across receipts. No replay ID may match any of the six originals. The check rejects duplicate JSON fields and incomplete host details. The output lists the reported hosts and shells. The general command requires at least one receipt and accepts distinct attempts on the same host. Check the target platforms and launcher against your test plan. A receipt records a test run. It cannot authenticate the machine, prove that two people acted independently or validate the science.

## Evidence needed for a support claim

| Environment | Required demonstration |
| --- | --- |
| Linux x64 | [Verified at 520dcbf](LINUX-MACOS.md#verified-run-at-520dcbf) on a separate VM without producer state. |
| Windows x64 | Open. Exercise both stages with PowerShell on a local Linux engine, including drive paths, writable mounts and working links. |
| Apple silicon macOS | [Verified at 520dcbf](LINUX-MACOS.md#verified-run-at-520dcbf) with the same Linux amd64 image and the POSIX launcher. |

[CI](../../../.github/workflows/ci.yml) uses two fresh Docker engines on one ephemeral Linux runner. Each starts without images and consumes the same files after the temporary producer workspaces have closed. Two shells on one Linux runner count as one host. See the [separate Linux and Mac result](LINUX-MACOS.md#verified-run-at-520dcbf) for the qualified environments. Windows CI covers launcher startup and early refusal. Full Windows replay and the colleague's reply remain open.
