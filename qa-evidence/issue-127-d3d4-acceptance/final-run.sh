#!/usr/bin/env bash
# Run in the clean worktree for the compact-focus correction.
set -euo pipefail
harness=$(cd "$(dirname "$0")" && pwd)
result=${1:?Supply a new output directory}
expected=${2:?Supply the exact measured product commit}
python_bin=${AUDIT_PY:-python3}
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export SENTRIFACE_QUALIFICATION_HARNESS=${SENTRIFACE_QUALIFICATION_HARNESS:-"$harness/../issue-127-d3d4-qualification"}
mkdir -p "$result"
result=$(cd "$result" && pwd)
test "$(git rev-parse HEAD)" = "$expected"
test -z "$(git status --porcelain)"
test ! -e "$result/phase-exits.csv"
printf '%s\n' 'phase,people,exit,start_utc,end_utc' > "$result/phase-exits.csv"

phase() {
    local name=$1 scale=$2 seconds=$3 status=0 start scratch
    start=$(date -u +%FT%TZ)
    scratch=$(mktemp -d "$result/.run-$name-$scale.XXXXXX")
    printf 'Running %s at %s People\n' "$name" "$scale"
    timeout --kill-after=20 "$seconds" "$python_bin" "$harness/compare.py" "$name" --scale "$scale" \
        --expected "$expected" --out "$result" --scratch "$scratch" > "$result/$name-$scale.log" 2>&1 || status=$?
    printf '%s,%s,%s,%s,%s\n' "$name" "$scale" "$status" "$start" "$(date -u +%FT%TZ)" >> "$result/phase-exits.csv"
    rm -rf -- "$scratch"
    test -z "$(git status --porcelain)"
}
phase focus 250 800
for scale in 250 1000 5000 10000; do phase people-ui "$scale" 420; done
phase picker 250 145
phase stable-review 1000 170
phase contend 250 180
phase interactions 250 110
phase secondary-extra 5000 150
phase sustained 250 515
awk -F, 'NR > 1 && $3 != 0 {bad=1} END {exit bad}' "$result/phase-exits.csv"
