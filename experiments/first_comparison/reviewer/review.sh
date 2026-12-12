#!/bin/sh
# Check the delivered bundles offline and keep reference evaluation separate.
set -eu
unset CDPATH
cd "$(dirname "$0")"
packet=$(pwd -P)
project="$packet/Crossfade"
python="$project/.venv/bin/python"
seals="$packet/../retained-sha256.txt"
export PYTHONPATH="$project"

stop() {
    echo "$*" >&2
    exit 1
}

case "$*" in
    replay|evaluate) stage=$1 ;;
    *) stop "usage: sh review.sh replay | evaluate" ;;
esac
[ -f "$seals" ] || stop "Missing retained-sha256.txt beside the packet folder."
[ -x "$python" ] || stop "Finish the checkout and locked setup in README.md."
[ "$(git -C "$project" rev-parse HEAD)" = "$(cat revision.txt)" ] ||
    stop "Wrong source revision. Repeat setup from README.md."
git -C "$project" diff --quiet HEAD -- || stop "Source edits found. Use a clean checkout."

digest() {
    awk -v path="$1/predictions.json" '{sub(/\r$/, "")} $2 == path {print $1}' "$seals"
}

# Check both independent seals before starting either stage.
for name in default adversarial; do
    if [ "$stage" = replay ]; then
        bundle=$name
        [ ! -e review ] || stop "review already exists. Preserve it and retry in a fresh folder."
    else
        bundle="review/$name/bundle"
        if [ ! -f "review/$name/blind.md" ] ||
            ! cmp -s "review/$name/replay/verification.json" "review/reply/$name-verification.json"; then
            stop "Complete replay for $name first. Preserve any failure."
        fi
        [ ! -e "review/$name/comparison.md" ] || stop "Evaluation already exists for $name."
    fi
    expected=$(digest "$name")
    actual=$(shasum -a 256 "$bundle/predictions.json")
    if [ "$expected" != "${actual%% *}" ] || [ "$expected" != "$(cat "$bundle/predictions.sha256")" ]; then
        stop "$name checksum missing, repeated or different. Stop and contact the producer."
    fi
done

if [ "$stage" = replay ]; then
    mkdir review review/reply
    cp review-record.md review/reply/
    for name in default adversarial; do
        folder="review/$name"
        mkdir "$folder"
        cp -R "$name" "$folder/bundle"
        "$python" -m experiments.first_comparison.reproduce \
            --bundle "$folder/bundle" --expected-sha256 "$(digest "$name")" --out "$folder/replay"
        "$python" -m experiments.first_comparison.report \
            --bundle "$folder/bundle" --repro "$folder/replay" --out "$folder/blind.md"
        cp "$folder/replay/verification.json" "review/reply/$name-verification.json"
    done
    echo "Both replays verified. Pause and record your first readings in review/reply/review-record.md."
else
    for name in default adversarial; do
        folder="review/$name"
        key=synthetic
        if [ "$name" = adversarial ]; then key=adversarial; fi
        "$python" -m experiments.first_comparison.report \
            --bundle "$folder/bundle" --repro "$folder/replay" \
            --reference "$project/experiments/first_comparison/evaluation/$key.yaml" \
            --out "$folder/comparison.md"
    done
    cd review/adversarial
    "$python" -m experiments.first_comparison.adversarial.illustrate
    echo "Evaluation complete. Open review/adversarial/walkthrough.html and finish the reply."
fi
