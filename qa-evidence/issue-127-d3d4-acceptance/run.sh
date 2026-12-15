#!/usr/bin/env bash
set -euo pipefail
source_root=$(pwd)
harness=$(cd "$(dirname "$0")" && pwd)
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export SENTRIFACE_QUALIFICATION_HARNESS=${SENTRIFACE_QUALIFICATION_HARNESS:-"$harness/../issue-127-d3d4-qualification"}
python_bin=${AUDIT_PY:-python3}
results=${1:?Supply a new result directory}
expected=${2:?Supply the exact candidate commit}
mkdir -p "$results"
results=$(cd "$results" && pwd)
test "$(git rev-parse HEAD)" = "$expected"
test -z "$(git status --porcelain)"
test ! -e "$results/phase-exits.csv"
printf '%s\n' 'phase,people,exit,start_utc,end_utc' > "$results/phase-exits.csv"
phase() {
    local name=$1 scale=$2 seconds=$3 status=0 start scratch
    shift 3
    start=$(date -u +%FT%TZ)
    scratch=$(mktemp -d "$results/.run-$name-$scale.XXXXXX")
    printf 'Running %s at %s People\n' "$name" "$scale"
    timeout --kill-after=20 "$seconds" "$python_bin" "$harness/compare.py" "$name" --scale "$scale" \
        --expected "$expected" --out "$results" --scratch "$scratch" "$@" > "$results/$name-$scale.log" 2>&1 || status=$?
    printf '%s,%s,%s,%s,%s\n' "$name" "$scale" "$status" "$start" "$(date -u +%FT%TZ)" >> "$results/phase-exits.csv"
    rm -rf -- "$scratch"
    test -z "$(git -C "$source_root" status --porcelain)"
}
phase payload 250 190
for scale in 250 1000 5000 10000; do phase api "$scale" 350; done
for scale in 250 1000 5000 10000; do phase people-ui "$scale" 420; done
phase picker 250 140
phase secondary 250 160
phase review-ui 250 130
for scale in 1000 5000 10000; do phase breadth "$scale" 180; done
for scale in 250 1000; do phase archives "$scale" 150; done
phase contend 250 180
phase interactions 250 110
phase focus 250 720
phase sustained 250 515
phase secondary-extra 5000 150 --samples 14
phase stable-review 1000 145
awk -F, 'NR > 1 && $3 != 0 {bad=1} END {exit bad}' "$results/phase-exits.csv"
