#!/usr/bin/env bash
# Run from the clean, detached product checkout. This script never calls CI.
set -euo pipefail
harness_root=$(cd "$(dirname "$0")" && pwd)
py=${AUDIT_PY:-python3}
result=${1:?Supply a new output directory for the raw measurements}
mkdir -p "$result"
result=$(cd "$result" && pwd)
if compgen -G "$result/*.jsonl" >/dev/null; then
    printf '%s\n' 'The result directory already contains samples.' >&2
    exit 1
fi
test "$(git rev-parse HEAD)" = 82a044b1484bfdbde4b663ccf30fe83f218ba3e7
test "$(git rev-parse 'HEAD^{tree}')" = b256684d9111113cd2f847e29c67ab3117d877f0
test -z "$(git status --porcelain)"
test -f "$harness_root/qa-evidence/issue-125-performance/audit.py"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
printf '%s\n' 'phase,requested_people,exit_code,start_utc,end_utc' > "$result/phase-exits.csv"
phase() {
    local seconds=$1 script=$2 name=$3 scale=${4:-250} status=0
    local start temporary
    start=$(date -u +%FT%TZ)
    temporary=$(mktemp -d "$result/.scratch-$name-$scale.XXXXXX")
    timeout --kill-after=20 "$seconds" "$py" "$harness_root/$script" "$name" --scale "$scale" --out "$result" --scratch "$temporary" > "$result/$name-$scale.log" 2>&1 || status=$?
    printf '%s,%s,%s,%s,%s\n' "$name" "$scale" "$status" "$start" "$(date -u +%FT%TZ)" >> "$result/phase-exits.csv"
    rm -rf -- "$temporary"
}
phase 300 qualify.py control
for scale in 250 1000 5000 10000; do phase 390 qualify.py ladder "$scale"; done
for scale in 250 1000 5000 10000; do
    phase 430 browser_qualify.py people-cold "$scale"
    phase 240 browser_qualify.py breadth "$scale"
done
phase 150 browser_qualify.py review-draft 250
phase 160 browser_qualify.py startup 1000
phase 190 browser_qualify.py focus 250
phase 190 browser_qualify.py focus-hold 250
phase 190 qualify.py contend 250
phase 515 browser_qualify.py sustained 250
phase 150 browser_qualify.py interactions 250
phase 175 browser_qualify.py dense-world 1000
phase 150 qualify.py diagnose 250
phase 90 browser_qualify.py archive-ui 250
phase 120 qualify.py metadata-cancel 250
phase 140 browser_qualify.py event-enrichment 250
"$py" "$harness_root/summarize.py" "$result" "$result/summary"
