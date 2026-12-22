#!/bin/sh
# Exercise the distributed instructions against the two existing rehearsal outputs.
set -eu
unset CDPATH
docs="$(cd "$(dirname "$0")/../experiments/first_comparison/reviewer" && pwd -P)"
project="$(cd "$1" && pwd -P)"
root="$(mktemp -d)"
packet="$root/reviewer packet"
mkdir "$packet"
cp "$docs/review.sh" "$docs/review-record.md" "$packet/"
git -C "$project" rev-parse HEAD > "$packet/revision.txt"
for name in default adversarial; do
    dir=$2
    if [ "$name" = adversarial ]; then dir=$3; fi
    cp -R "$dir/producer/bundle" "$packet/$name"
    printf '%s  %s/predictions.json\n' "$(cat "$dir/prediction.sha256")" "$name"
done > "$root/original"
cd "$root"
export CDPATH="$root"
check_stop() {
    expected=$1
    shift
    if sh "$packet/review.sh" "$@" > error.log 2>&1; then
        echo "Expected refusal for $*" >&2
        exit 1
    fi
    grep -F "$expected" error.log
}

check_stop usage wrong
check_stop retained-sha256 replay
head -n 1 original > retained-sha256.txt
check_stop setup replay
ln -s "$project" "$packet/Crossfade"
check_stop adversarial replay
cat original original > retained-sha256.txt
check_stop default replay
cp original retained-sha256.txt
cp "$packet/revision.txt" revision
echo wrong > "$packet/revision.txt"
check_stop revision replay
cp revision "$packet/revision.txt"
check_stop replay evaluate
test ! -e "$packet/review"
sh "$packet/review.sh" replay
cd "$packet"
for name in default adversarial; do
    grep -F '"verified": true' "review/reply/$name-verification.json"
    grep -F 'Fixture outcome — inconclusive.' "review/$name/blind.md"
    test ! -e "review/$name/comparison.md"
done
test ! -e review/adversarial/walkthrough.html
echo 'Reviewer notes' >> review/reply/review-record.md
check_stop 'already exists' replay
printf 'Damaged copy' >> review/reply/adversarial-verification.json
check_stop replay evaluate
cp review/adversarial/replay/verification.json review/reply/adversarial-verification.json
mv review/adversarial/blind.md saved.md
check_stop replay evaluate
mv saved.md review/adversarial/blind.md
printf ' ' >> review/adversarial/bundle/predictions.json
check_stop adversarial evaluate
test ! -e review/default/comparison.md
cp adversarial/predictions.json review/adversarial/bundle/predictions.json
sh review.sh evaluate
grep -F 'Fixture outcome — supported for these cases.' review/default/comparison.md
grep -F 'Fixture outcome — inconclusive.' review/adversarial/comparison.md
grep -qF "$(cat adversarial/predictions.sha256)" review/adversarial/walkthrough.html
grep -F 'Reviewer notes' review/reply/review-record.md
check_stop 'already exists' evaluate
(
    cd "$project"
    .venv/bin/python -m experiments.first_comparison.sender.verify \
        --reply "$packet/review/reply" --bundles "$packet" --checksums "$root/original"
)
