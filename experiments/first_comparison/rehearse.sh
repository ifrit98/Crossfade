#!/bin/sh
# Exercise the public synthetic fixture only. Keep the two stores separate.
set -eu
unset CDPATH
project=$(cd "$(dirname "$0")/../.." && pwd -P)
python_bin="$project/.venv/bin/python"
export PYTHONPATH="$project"

work=${1:?usage: sh experiments/first_comparison/rehearse.sh NEW_DIRECTORY}
case "$work" in
    /*) ;;
    *) work="$PWD/$work" ;;
esac
mkdir -- "$work"
cd "$work"
mkdir producer review
seal=$("$python_bin" -m experiments.first_comparison.run \
    --store producer/execution --out producer/bundle)
printf '%s\n' "$seal" > prediction.sha256
cp -R producer/bundle review/bundle

cd review
"$python_bin" -m experiments.first_comparison.reproduce \
    --bundle bundle --expected-sha256 "$seal" --out replay
"$python_bin" -m experiments.first_comparison.report \
    --bundle bundle --repro replay --out blind.md
"$python_bin" -m experiments.first_comparison.report \
    --bundle bundle --repro replay --out comparison.md \
    --reference "$project/experiments/first_comparison/evaluation/synthetic.yaml"
