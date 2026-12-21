# Produce the synthetic comparison in a fixed Linux image

For the experiment lead. This step builds the runtime, generates both examples and checks that the same image can replay them with the network disabled. It leaves the [existing reviewer handoff](../send-review.md) intact. Keep using that handoff for a matching machine until the new launchers and cross-host checks are ready.

## Run from the checkout root

Use a Linux x64 producer with Git, Python 3.11 or newer, a local Docker engine and Buildx with the Docker container driver. The host needs permission to start a temporary builder and mount the output directory. Allow access to Docker Hub, GHCR and Python package downloads during the build. No host Python packages or registry credentials are required by the script.

```sh
out="$(mktemp -d)/comparison"
python3 experiments/first_comparison/container/produce.py "$out"
```

Use a **new** path outside the checkout. Commit staged and unstaged edits to tracked files first. The [producer](produce.py) exports selected files at HEAD through `git archive` with automatic line-ending conversion disabled and a fixed file mode mask. Untracked files, Git history and evaluation keys stay outside the build. Use the script as the build entry point. A direct build of the working directory would bypass these controls.

The [Dockerfile](Dockerfile) pins Linux amd64 images for CPython 3.14.3 and uv 0.13.5 by digest. A temporary, pinned BuildKit builder uses the commit timestamp for layer timestamps. Installation uses the repository lock, wheels only and the dev extra for pip. The code runs from the exported source. Git substitutes the full commit in the [archive](../../../.gitattributes), so workers can record their revision offline. The exported source hash of `runs.py` therefore differs from a native checkout. Always generate fresh bundles with the image.

## What to keep

| Location under `$out` | Purpose |
| --- | --- |
| `image.tar` | Docker image archive. The script loads it locally and runs the inspected image ID. There is no registry push. |
| `bundles/default/` and `bundles/adversarial/` | Each directory holds only `predictions.json` and `predictions.sha256`. |
| `retained/runtime.json` | Independent record of the image, source, software and original prediction digests. Keep this under producer control. |
| `retained/retained-sha256.txt` | Separate prediction checksums relative to `bundles/`. Keep the original list alongside the manifest. |
| `producer/default/` and `producer/adversarial/` | Local execution stores with source records, tasks and original runs. Keep these private. |

Do not send the entire output folder. These are producer artifacts for an engineering rehearsal. Delivery and evaluation will use a separate workflow.

## Runtime manifest v1

The schema is specific to this comparison. The [run and record contracts](../../../build_pack/01_contracts.md) and the existing prediction bundle shape still apply.

| Field | Meaning |
| --- | --- |
| `schema_version`, `platform` | Integer `1` and `linux/amd64`. The guest must report Linux, x86_64 and the pinned CPython version. |
| `revision`, `uv_lock_sha256` | Full Git commit and SHA-256 of that commit’s lockfile bytes. Each run also records the W0 hash of its resolved environment. |
| `image_digest` | BuildKit’s exported image manifest digest, including its `sha256:` prefix. |
| `image_id` | The image configuration digest, with prefix. Docker must load this exact ID with the expected platform and revision label. |
| `image_archive_sha256` | SHA-256 of the delivered tar bytes. Repacking can change this value even when the image itself is identical. |
| `software` | The [existing runtime inventory](../run.py#L76) including Python, the active dependency versions and the computation source hashes. |
| `predictions_sha256` | The original SHA-256 of each prediction file keyed by `default` and `adversarial`. Timestamps and new run IDs make each issuance distinct. |

Protect the manifest independently. It is unsigned. Before loading the archive, the producer checks the tar checksum and verifies the image manifest, configuration and ordered layer bytes against their digests. The OCI and Docker indexes must describe the same image. Inspecting a cached image alone cannot establish what was exported. A later consumer must repeat the archive checks against a trusted copy of this record, then check the loaded image ID, revision and platform before executing.

## Verification and troubleshooting

The [sealer](seal.py) runs twice in separate network-disabled containers. First it writes the producer stores, seals and manifest. The second container gets only read-only bundles and retained files plus the host’s build metadata. It checks both bundles before replaying the six roles in temporary stores with the [exact verifier](../reproduce.py). No answer key or evaluated report participates. A failed check stops publication. Preserve the terminal error and use a fresh directory after resolving the cause.

Run `python3 tests/check_container_build.py` on the producer host to repeat the [Linux CI check](../../../.github/workflows/ci.yml). It uses two independent builders and compares the image manifest digest, image ID, revision, lockfile digest and runtime inventory. Each archive and prediction file is checked against its own retained digest. The test also compares the two sets of predictions, excluding only run IDs and start and finish times. It does not qualify another host OS or verify the colleague’s experience.

When upgrading Python, uv or BuildKit, confirm the replacement manifest digests and align the pins with [the locked setup](../../../README.md#running-the-w0-workbench). Repeat both builds and keep earlier materials with their original evidence.
