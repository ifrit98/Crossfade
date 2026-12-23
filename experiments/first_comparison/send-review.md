# Sender checklist for the independent replay

Use this for the two public synthetic examples. Share the [one-page introduction](../../output/pdf/signals-engineer.pdf) as a standalone file outside the delivery folders. The [text version](reviewer/overview.md) has the same content. Both explain the system and the request without giving the results. Keep the project pages, discussion materials and your own conclusions back. Record prior exposure to the public keys.

## Before sending

Check which release, if any, the reviewer already has. If they have started, preserve that attempt. Confirm their setup before sending files.

> Which OS and processor would you use? Can you use Git, uv and shasum with setup downloads, or run local Linux containers with Docker and Python 3.11 or newer? If neither works, just tell me what’s available.

Choose **one** route. Keep your original release, full commit, digests and handoff history together privately. Never mix files across releases.

| Stage | Native ZIP | Portable container |
| --- | --- | --- |
| Choose when | macOS or Linux matches `platform.txt`. Git, uv, shasum and setup network access are available. | The intended host can run the verified Linux amd64 image locally with Docker, Python 3.11+ and an approved shell. Check [tested environments](container/LINUX-MACOS.md#verified-run-at-520dcbf) first. |
| Send now | `crossfade-review.zip` through a trusted channel, including the [guide](reviewer/README.md) and helper | `packet/` containing only `image.tar` and the two `bundles/` subdirectories |
| Supply independently | `retained-sha256.txt` from the same issuance | Trusted `launchers/` including [REVIEW.md](container/REVIEW.md) and `retained/` including the runtime manifest and checksums |
| After first notes | Ask the reviewer to run `evaluate`. The public keys are already in the pinned checkout. | Supply the matching `evaluation/` directory separately, then ask the reviewer to run `evaluate`. |
| Keep private | Producer stores, original release and correspondence | Producer stores, original release, operator `control/` files, receipts and automated notes |

The December 12 ZIP is tied to `Darwin arm64` at [06223cc](https://github.com/ifrit98/Crossfade/tree/06223cc5a2a1378ab8abfe4b6c7f2b45488f67d3). Check `uname -sm` against `platform.txt`. For another native target [reissue on a matching host](#reissue-on-a-different-host). The runtime checks Python, architecture, OS, dependency versions and source hashes.

For a container delivery, follow the [producer guide](container/README.md) to stage and check a separate copy. Keep the operator test workspace out of the handoff. The archive and adjacent checksums alone cannot authenticate the release. Full Windows replay is still pending.

Ask for an unaided first try. Each `blind.md` shows the workbench’s prediction and withholds the arithmetic key. The reviewer is assessing a visible prediction. An independent native reading for a future experiment would need to be recorded before showing that prediction. Capture manual fixes, questions and any observed time.

## Suggested note

**Native ZIP**

> Could you try these two synthetic examples on your own? The attached page explains what we’re testing. Extract the ZIP, open README.md inside and use the checksums I send separately. Save your first impressions before evaluation. I’d like to know what you could reuse on B and where you’d hesitate. Afterwards, return just the three files in review/reply/. If blocked, stop and send the step and first error with private details removed.

**Container**

> Could you try these two synthetic examples on your own? The attached page explains what we’re testing. I’ll supply the launchers and retained checks separately. Follow launchers/REVIEW.md through replay. Save your first impressions before asking me for the evaluation folder. What carried over to B, and where did you need help? After evaluation, return just the three files in review/reply/. If blocked, stop and send the step and first error with private details removed.

## Reissue on a different host

For a new packet, choose a clean, published commit the reviewer can fetch. Use the [locked setup](../../README.md#running-the-w0-workbench). The command below records that checkout's commit in `revision.txt`. Keep the original packet and its checksums together if you reissue.

Current `main` includes the [reviewer templates](reviewer/). The original December 12 source commit predates them. If you need to produce a packet at that commit, copy the template directory from `main` to a location outside the producer checkout and set `templates` to its absolute path in the same shell.

Run from the producer checkout root on a supported macOS or Linux host with Git, uv, zip, unzip and shasum. This writes the ZIP and the independently retained checksum file under a fresh temporary root. Preserve both before closing the handoff.

```sh
(
    set -eu
    test -z "$(git status --porcelain)"
    templates="${templates:-$PWD/experiments/first_comparison/reviewer}"
    out="$(mktemp -d)"
    echo "$out"
    packet="$out/crossfade-review"
    mkdir "$packet"
    cp "$templates/README.md" "$templates/review.sh" "$templates/review-record.md" "$packet/"
    git rev-parse HEAD > "$packet/revision.txt"
    uname -sm > "$packet/platform.txt"
    for name in default adversarial; do
        run="$out/$name"
        if [ "$name" = default ]; then
            sh experiments/first_comparison/rehearse.sh "$run"
        else
            sh experiments/first_comparison/rehearse.sh "$run" adversarial
        fi
        cp -R "$run/producer/bundle" "$packet/$name"
        printf '%s  %s/predictions.json\n' "$(cat "$run/prediction.sha256")" "$name" >> "$out/retained-sha256.txt"
    done
    cd "$packet"
    shasum -a 256 -c ../retained-sha256.txt
    cd "$out"
    zip -qr crossfade-review.zip crossfade-review
    unzip -tq crossfade-review.zip
)
```

The original December 12 packet also includes an offline HTML rendering of the same guide. The Markdown guide is sufficient for a reissue. Keep the fresh digests paired with the new bundles. A fresh run has new run IDs even when arithmetic is unchanged.

## When the reply arrives

For a completed review, expect `review-record.md`, `default-verification.json` and `adversarial-verification.json` from `review/reply/`. Check the sender’s saved copy of that issuance before using it to look up run IDs. A fresh run produces different IDs.

### Verify a completed reply offline

Use Python 3.11+ from the root of a trusted checkout containing [the sender command](sender/verify.py). The reviewer stays on the issued revision. No setup, Docker, network, keys, producer store or image is needed for this check.

Set `reply` to the directory containing **only** the three returned files. Use ordinary files and directories without symlinks. Keep the originals outside Git. Choose the command for your delivery and give each option one nonempty path. Use the saved predictions and separate checksums from your own records. A checksum returned by the reviewer or bundled beside the prediction cannot establish which release you sent.

**Native ZIP.** Set `issued` to the parent of the extracted `crossfade-review/` and your original `retained-sha256.txt`. This also works with the December 12 ZIP.

```sh
python3 -m experiments.first_comparison.sender.verify \
    --reply "$reply" --bundles "$issued/crossfade-review" \
    --checksums "$issued/retained-sha256.txt"
```

**Container.** Set `release` to the original producer output. This route also checks the retained manifest against the checksum list, the bundled software inventory and the source revision recorded in each original run.

```sh
python3 -m experiments.first_comparison.sender.verify \
    --reply "$reply" --bundles "$release/bundles" \
    --retained "$release/retained"
```

Exit zero means both digests and six replay links are consistent with your records. The command checks that `review-record.md` is present without opening it. Read the notes separately, including the runtime details for a container reply. A valid set of IDs cannot establish who ran the review, whether evaluation took place or what the reviewer concluded.

If the check fails, preserve the reply and compare the named stage with the original delivery. Exit 1 indicates missing, unreadable or inconsistent evidence. Exit 2 indicates a usage error. Never edit the reply or replace a retained digest to obtain a pass. Handle a blocker report separately, even if no verification file exists.

### Inspect the evidence manually

From the extracted `crossfade-review/` for a ZIP, or `bundles/` in the original container release, run the following on the sender’s machine. On Linux with GNU Coreutils, `sha256sum` also works in place of `shasum -a 256`.

```sh
shasum -a 256 default/predictions.json adversarial/predictions.json
```

Match **both** printed lines to the independently retained `retained-sha256.txt` for that delivery. For a container reply, also match the digests to `predictions_sha256` and the runtime details in the notes to the saved `retained/runtime.json`. Stop on any discrepancy and preserve the original files.

| Check | What to do |
| --- | --- |
| Identity | Match each returned `prediction_sha256` to the retained digest for that example. For each role (`A`, `B`, `counterexample`), compare `attempts.<role>.original` in the reply with `predictions.<role>.run.run_id` in that example's `predictions.json`. |
| Completeness | Require `verified` set to true and exactly the three expected roles in each file. The six `attempts.<role>.replayed` IDs must be distinct, each with `run_` followed by 32 lowercase hexadecimal characters. Check that none matches any original ID. A missing file, mismatch or error needs investigation. Preserve the attempt and ask for a fresh replay after resolving the cause. |
| Interpretation | Compare the unchanged first notes with the later explanation. Record any prior exposure. Separate reproducibility issues, confusing instructions and disagreements about the scientific interpretation. |
| Reuse | Capture what carried over to B, the rework and clarification, and any observed time. One person's account cannot establish a general productivity gain. |

Treat the returned JSON as the reviewer's record of the run. It cannot prove who ran the software or independently certify the science. Store the reply in the agreed location. Keep names, personal paths and private correspondence out of the repository.

## After the independent review

Ask for the engineer’s example first. Then share the [decision brief](../../docs/two-domain-comparison-brief.pdf) and [blank worksheet](../../output/pdf/comparison-decision.pdf). The source proposals, evaluated walkthrough and [architecture](../../ARCHITECTURE.md) are optional background. If the reviewer is blocked, resolve the blocker before showing results.

> Which judgment from your own work would you want to carry from A to B? What change in the measurement would make you withhold it? What independent check would you trust, and who could hold the reference until we’ve fixed the rule?

Use the [charter worksheet](charter.md) together to proceed, revise the proposal or defer. Keep private measurements and the target reading out of the reply.
