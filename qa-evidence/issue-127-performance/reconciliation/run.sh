#!/usr/bin/env bash
set -euo pipefail

before=$1
after=$2
audit=$(realpath "$3")
output=$4
runner=$(realpath "$(dirname "$0")/reconcile.py")
benchmark_python=${SFE_PYTHON:-python}
mkdir -p "$output"
output=$(realpath "$output")
mkdir -p "$output"/{before,after,scratch}
if [[ ! -e "$output/phases.csv" ]]; then
  printf 'phase,arm,status,start_utc,end_utc\n' > "$output/phases.csv"
fi

run() {
  local phase=$1 arm=$2 root=$3 status=0 start
  start=$(date -u +%FT%TZ)
  (
    cd "$root"
    OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
      timeout 300s "$benchmark_python" "$runner" "$phase" --audit "$audit" \
      --out "$output/$arm" --scratch "$output/scratch"
  ) || status=$?
  printf '%s,%s,%s,%s,%s\n' "$phase" "$arm" "$status" "$start" "$(date -u +%FT%TZ)" >> "$output/phases.csv"
  return "$status"
}

if [[ ${SFE_RESUME_UI:-0} != 1 ]]; then
  run api before "$before"
  run api after "$after"
fi
run ui after "$after"
run ui before "$before"
run trace before "$before"
run trace after "$after"
run matched after "$after"
run matched before "$before"
