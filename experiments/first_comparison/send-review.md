# Sender checklist for the independent replay

Use this for the two public synthetic examples. Keep the discussion materials, evaluation keys and your own results out of the initial handoff. The project README and experiment guide contain answers. This is a staged exercise with public keys, so record any prior exposure.

## Before sending

1. Confirm the reviewer's `uname -sm` matches `platform.txt`. The December 12 packet was produced on `Darwin arm64` at [06223cc](https://github.com/ifrit98/Crossfade/tree/06223cc5a2a1378ab8abfe4b6c7f2b45488f67d3). If the host differs, regenerate both bundles on a matching platform. The runner checks the actual Python implementation, architecture, OS, dependency versions and source hashes.
2. Keep the exact issued ZIP, source revision and original prediction digests together in your own records. Supply `crossfade-review.zip` through the agreed channel. Supply `retained-sha256.txt` separately through a trusted channel. The adjacent checksums inside a bundle only detect accidental changes. The independent digests cover the prediction files. Use a trusted delivery route for the guide and helper as well.
3. Ask the reviewer to try it without a walkthrough first. Save any questions, manual fixes and time they actually observe. A local rehearsal, including one run by the producer on a clean checkout, leaves the independent check open.

## Suggested note

> Could you try reproducing two small synthetic comparisons? You can start with just Git, uv, a matching machine and network access for setup. I’ll give you the checksums separately. Extract the ZIP, open README.md in the extracted folder and follow it through the pause before evaluation. Please save the meeting materials for later. I’m interested in what you could reuse, what you would hesitate to infer and where the instructions slowed you down. Return the three files inside review/reply. If anything blocks you, the step and first relevant error are enough to start.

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

The downloadable December 12 packet also includes an offline HTML rendering of the same guide. The Markdown guide is sufficient for a reissue. Keep the fresh digests paired with the new bundles. A fresh run has new run IDs even when arithmetic is unchanged.

## When the reply arrives

For a completed review, expect `review-record.md`, `default-verification.json` and `adversarial-verification.json` from `review/reply/`. Use your saved copy of the same packet and the separately retained checksums. A new local run will have different run IDs.

| Check | What to do |
| --- | --- |
| Identity | Match each returned `prediction_sha256` to the retained digest for that example. For each role (`A`, `B`, `counterexample`), compare `attempts.<role>.original` in the reply with `predictions.<role>.run.run_id` in that example's `predictions.json`. |
| Completeness | Look for `verified` set to true in both files and a new replay ID for every role. A missing file, mismatch or error needs investigation. Preserve the attempt and ask for a fresh replay after resolving the cause. |
| Interpretation | Compare the unchanged first notes with the later explanation. Record any prior exposure. Separate reproducibility issues, confusing instructions and disagreements about the scientific interpretation. |
| Reuse | Capture what carried over to B, the rework and clarification, and any observed time. One person's account cannot establish a general productivity gain. |

Treat the returned JSON as the reviewer's record of the run. It cannot prove who ran the software or independently certify the science. Store the reply in the agreed location. Keep names, personal paths and private correspondence out of the repository.
