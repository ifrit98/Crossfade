#!/bin/sh
# Exercise only the named public arithmetic fixtures. Keep the two stores separate.
set -eu
unset CDPATH
project=$(cd "$(dirname "$0")/../.." && pwd -P)
python_bin="$project/.venv/bin/python"
export PYTHONPATH="$project"

fixture="$project/experiments/first_comparison"
if [ "$#" -eq 1 ]; then
    cases="$fixture/cases.yaml"
    key="$fixture/evaluation/synthetic.yaml"
elif [ "$#" -eq 2 ] && [ "$2" = adversarial ]; then
    cases="$fixture/adversarial/cases.yaml"
    key="$fixture/evaluation/adversarial.yaml"
else
    echo "usage: sh experiments/first_comparison/rehearse.sh NEW_DIRECTORY [adversarial]" >&2
    exit 2
fi
work=${1:?provide a new directory}
case "$work" in
    /*) ;;
    *) work="$PWD/$work" ;;
esac
mkdir -- "$work"
cd "$work"
mkdir producer review
seal=$("$python_bin" -m experiments.first_comparison.run \
    --cases "$cases" --store producer/execution --out producer/bundle)
printf '%s\n' "$seal" > prediction.sha256
cp -R producer/bundle review/bundle

cd review
"$python_bin" -m experiments.first_comparison.reproduce \
    --bundle bundle --expected-sha256 "$seal" --out replay
"$python_bin" -m experiments.first_comparison.report \
    --bundle bundle --repro replay --out blind.md
"$python_bin" -m experiments.first_comparison.report \
    --bundle bundle --repro replay --out comparison.md \
    --reference "$key"
if [ "$#" -eq 2 ]; then
    "$python_bin" -m experiments.first_comparison.adversarial.illustrate
fi
