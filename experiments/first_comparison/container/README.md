# Produce the synthetic comparison in a fixed Linux image

For the experiment lead. Build the runtime, generate both examples and check that the same image can replay them with the network disabled. See [how the runtime fits into the workbench](../../../ARCHITECTURE.md#portable-runtime-and-trust).

| Task | Where to continue |
| --- | --- |
| Receive a human review packet | Stop here and follow `launchers/REVIEW.md` supplied with your release. |
| Prepare a staged handoff | [Sender checklist](../send-review.md) and [local rehearsal](#rehearse-as-a-separate-reviewer) |
| Repeat the Linux and Apple silicon test | [Verified configuration and two-host procedure](LINUX-MACOS.md) |
| Add another host later | [Operator qualification](QUALIFICATION.md) with the same release and independently retained digest |

Both operator procedures automatically open the keys. Keep their materials separate from a human review.

## Run from the checkout root

Use a Linux x64 producer with Git, Python 3.11 or newer, a local Docker engine and Buildx with the Docker container driver. The host needs permission to start a temporary builder and mount the output directory. Allow access to Docker Hub, GHCR and Python package downloads during the build. No host Python packages or registry credentials are required by the script.

```sh
out="$(mktemp -d)/comparison"
python3 experiments/first_comparison/container/produce.py "$out"
```

Use a **new** path outside the checkout. Save the complete result in private storage before the temporary directory is cleared. Commit staged and unstaged edits to tracked files first. The [producer](produce.py) exports selected files at HEAD through `git archive` with automatic line-ending conversion disabled and a fixed file mode mask. Untracked files, Git history and evaluation keys stay outside the build. Use the script as the build entry point. A direct build of the working directory would bypass these controls.

The [Dockerfile](Dockerfile) pins Linux amd64 images for CPython 3.14.3 and uv 0.13.5 by digest. A temporary, pinned BuildKit builder uses the commit timestamp for layer timestamps. Installation uses the repository lock, wheels only and the dev extra for pip. The code runs from the exported source. Git substitutes the full commit in the [archive](../../../.gitattributes), so workers can record their revision offline. The exported source hash of `runs.py` therefore differs from a native checkout. Always generate fresh bundles with the image.

## What to keep

| Location under `$out` | Purpose |
| --- | --- |
| `image.tar` | Docker image archive. The script loads it locally and runs the verified digest. There is no registry push. |
| `bundles/default/` and `bundles/adversarial/` | Each directory holds only `predictions.json` and `predictions.sha256`. |
| `retained/runtime.json` | Independent record of the image, source, software and original prediction digests. Keep this under producer control. |
| `retained/retained-sha256.txt` | Separate prediction checksums relative to `bundles/`. Keep the original list alongside the manifest. |
| `producer/default/` and `producer/adversarial/` | Local execution stores with source records, tasks and original runs. Keep these private. |
| `launchers/` | Guide, shared Python helper and PowerShell and POSIX entry points from the build commit. Supply these through a trusted route. |
| `evaluation/` | Public arithmetic keys exported from that commit after the producer checks. Hold these until first impressions are saved. Only their hashes enter the build. |

## Rehearse as a separate reviewer

Keep the original release private. Use the outputs from one successful build with the staged reviewer entry point and pinned evaluation hashes. To rehearse locally, copy the pieces into a separate workspace, leaving the producer stores and keys behind.

```sh
consumer="$(mktemp -d)"
mkdir "$consumer/packet"
cp "$out/image.tar" "$consumer/packet/"
cp -R "$out/bundles" "$consumer/packet/"
cp -R "$out/launchers" "$out/retained" "$consumer/"
sh "$consumer/launchers/review.sh" replay
```

Follow the pause in the [reviewer guide](REVIEW.md). After recording the first reading, copy the keys and resume.

```sh
cp -R "$out/evaluation" "$consumer/"
sh "$consumer/launchers/review.sh" evaluate
```

For an independent rehearsal, transfer only `packet/` through the file channel. Supply exact copies of `retained/` and `launchers/` through an independently trusted channel. The manifest is unsigned. A copy from the packet cannot establish its authenticity. Send `evaluation/` separately after the pause. These synthetic keys are public and the image includes illustration code. Record prior exposure. Real references require independent custody.

The [host helper](host.py) uses Python 3.11+ without extra packages and the local Docker CLI. It checks the archive and loaded image on each invocation. The [reviewer](review.py) checks the guest, source, task, fixtures and independent seals before attempting either replay. It writes linked stores, blind reports and reply files to the only writable host mount, then saves the runtime manifest as the completion record. Evaluation mounts the committed keys read-only in a new process. It rechecks both saved evidence trails and the key hashes before writing comparisons. Neither command overwrites completed work.

Run the [offline sender check](../send-review.md#verify-a-completed-reply-offline) from a trusted checkout. For this rehearsal set `release="$out"` and `reply="$consumer/review/reply"`. Compare the runtime section in the notes with the saved manifest separately. Keep private replies outside Git.

## Runtime manifest v1

The schema is specific to this comparison. The [run and record contracts](../../../build_pack/01_contracts.md) and the existing prediction bundle shape still apply.

| Field | Meaning |
| --- | --- |
| `schema_version`, `platform` | Integer `1` and `linux/amd64`. The guest must report Linux, x86_64 and the pinned CPython version. |
| `revision`, `uv_lock_sha256` | Full Git commit and SHA-256 of that commit’s lockfile bytes. Each run also records the W0 hash of its resolved environment. |
| `image_digest` | BuildKit’s exported image manifest digest, including its `sha256:` prefix. |
| `image_id` | The image configuration digest, with prefix. This value stays the same on engines that address the image by its manifest digest. |
| `image_archive_sha256` | SHA-256 of the delivered tar bytes. Repacking can change this value even when the image itself is identical. |
| `software` | The [existing runtime inventory](../run.py#L76) including Python, the active dependency versions and the computation source hashes. |
| `predictions_sha256` | The original SHA-256 of each prediction file keyed by `default` and `adversarial`. Timestamps and new run IDs make each issuance distinct. |

Before loading the archive, both producer and reviewer check the tar checksum and verify the image manifest, configuration and ordered layer bytes against their digests. The OCI and Docker indexes must describe the same image.

The untagged export must load as one `Loaded image ID: sha256:…` line. Classic Docker can report the configuration digest. Docker Desktop with the containerd image store can report the manifest digest. For a manifest ID the inspected descriptor must identify that exact single-platform OCI image manifest. If the engine also supplies a descriptor for a configuration ID, the same check applies.

The helper inspects the reported ID and checks the platform and source revision. It runs that ID on the same local engine with pulls disabled. A tag, multiple IDs, a different digest or a conflicting descriptor stops the run, even if another copy is cached. Preserve the first error and engine version. Never substitute a tag or edit the retained digests.

## Verification and troubleshooting

The [sealer](seal.py) runs twice in separate network-disabled containers. First it writes the producer stores, seals and manifest. The second container gets only read-only bundles and retained files plus the host’s build metadata. It checks both bundles before replaying the six roles in temporary stores with the [exact verifier](../reproduce.py). No answer key or evaluated report participates. A failed check stops publication. Preserve the terminal error and use a fresh directory after resolving the cause.

Run `python3 tests/check_container_build.py` on the producer host with `sh` and `pwsh` for a local rehearsal on your existing engine. It uses two independent builders and compares the manifest and configuration digests, revision, lockfile digest and runtime inventory. Each archive and prediction file is checked against its own retained digest. The test compares the two sets of predictions, excluding only run IDs and start and finish times. Both shells consume copies of the first release. [Linux CI](../../../.github/workflows/ci.yml) additionally starts an empty engine for each shell and compares the receipts.

When upgrading Python, uv or BuildKit, confirm the replacement manifest digests and align the pins with [the locked setup](../../../README.md#running-the-w0-workbench). Repeat both builds and keep earlier materials with their original evidence.
