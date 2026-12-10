# Independent reproduction of the #125 performance audit

This addendum checks the largest findings from the original audit and fills its matched-concurrency and staged-cancellation gaps. The primary campaign contains the full workload matrix, pilot failures, and ranked backlog. The recheck ran the unchanged schema-v38 candidate `cc29518a2e09038d454a91af8946266ee944e98c` with tree `66b8973959ad471a7aa47c2cb68ba7c1085c05b0` from a detached worktree. The live M8 branch and PR #120 head resolved separately to `7b30210c1c92e56fb7225b1a59a55f9cc1258ba4` at 15:46 UTC on December 10, 2026. [Primary report](../README.md) · [Ranked backlog](../findings.md) · [Issue #125](https://github.com/suraj-singh12/sentri-face-edge/issues/125) · [Parent issue #6](https://github.com/suraj-singh12/sentri-face-edge/issues/6) · [PR #120](https://github.com/suraj-singh12/sentri-face-edge/pull/120)

## Reproduced scaling and attribution

API round trips in milliseconds. Cells show the median with the number of completed measured samples. Dispersion, nearest-rank p95 where supported, response bytes, individual completion values and expected refusals are in the [statistics CSV](latency.csv).

| People / Events | Full People list | People sidebar counts | First Events page |
| --- | ---: | ---: | ---: |
| 0 / 0 | 11.5 (21) | 8.6 (21) | 8.2 (21) |
| 40 / 80 | 325.7 (21) | 9.8 (21) | 13.8 (21) |
| 250 / 500 | 2,279.3 (21) | 8.5 (21) | 13.9 (21) |
| 1,000 / 2,000 | 7,702.7 (3) | 11.9 (21) | 26.3 (21) |
| 2,500 / 5,000 | 17,542.8 (2) | 15.5 (21) | 46.2 (21) |

The stress People warm-up hit the 20-second HTTP timeout. The 180-second phase limit ended the ladder after two measured People responses of 17,700 and 17,385 ms. The completed full campaign in the primary matrix contains 21 measurements at that scale. The narrow stress follow-through times the count and Events page with a fresh authority at the same size. [Ladder samples](raw/ladder.jsonl) · [Fast stress reads](raw/stress_reads.jsonl) · [Primary matrix](../matrix.md)

The 250-record full response occupied 286,849 bytes. Five paired controls took 1,873 ms median RTT before five traced requests took 2,088 ms median RTT. The trace counted 754 SQLCipher connections and 4,024 traced statements, including connection setup. Server wall time was 2,086 ms, with 2,048 ms inclusive in per-record presentation, 1,649 ms in cursor execution and 1.8 ms in JSON encoding. The spans overlap. The sidebar opened three connections, and its traced JSON encoding took about 0.014 ms. The full list's control-to-traced RTT increased by 11.4% in this run. The phases were ordered, so that difference includes time-varying host effects. The connection and statement counts reproduced exactly from the original medium trace. [Trace rows](raw/paired_profile.jsonl) · [People collection payload](../../../src/sentriface/api_payloads.py#L127)

Five completed medium Events openings showed the Events request starting within 8 ms after the People response ended. The toolbar appeared at a median of 31.0 ms. The list became usable at a median of 2,109 ms. The recheck's fresh People open took 2,172 ms median across five trials. The 140-second browser phase cap ended the remaining medium trials. This dependency supports keeping the first two proposals in their published order. [Browser rows](raw/browser.jsonl) · [Controller](../../../frontend/src/hooks/useAppData.js#L123)

The recheck captured 970 raw rows across 34 encrypted fixture snapshots. The ladder databases occupied 667,648, 770,048, 1,048,576, 2,043,904 and 3,981,312 bytes across the five ladder sizes. The medium read-only integrity checks passed in 50.8, 38.0 and 37.2 ms. Each medium diagnostic package completed in 64.6–71.9 ms and was at most 15,650 bytes with zero checksum failures. [Ladder snapshots and samples](raw/ladder.jsonl)

| Additional operation | Completed samples | Median ms | Max ms |
| --- | ---: | ---: | ---: |
| Fresh process to sign-in form, new authority | 6 | 1,221.5 | 1,355.1 |
| Fresh process to sign-in form, existing medium authority | 6 | 1,104.1 | 1,136.4 |
| Skip feedback and next face, 4 mock groups | 7 | 322.7 | 352.6 |
| Skip feedback and next face, 16 mock groups | 7 | 652.3 | 812.0 |
| Cancel a staged review | 7 | 25.2 | 31.0 |
| Discard one of four staged groups | 7 | 55.2 | 58.1 |
| Discard last staged group | 7 | 53.6 | 138.1 |
| Switch to dark theme, first frame | 21 | 16.7 | 22.2 |
| Switch to light theme, first frame | 21 | 15.9 | 27.9 |
| Dismiss a timed notification with Enter, until removal | 11 | 260.5 | 268.3 |

The median Skip notification and next-face visibility times were within 0.1 ms on both fixtures. The two missing draft/session refusals returned HTTP 400 in 10.3 and 11.1 ms. Theme tests used the empty library at a 1,440 × 1,000 viewport. Notification dismissal uses the frame in which the toast is removed, including its exit transition. [Startup samples](raw/startup.jsonl) · [Skip samples](raw/skip-ui.jsonl) · [Staged cancellation samples](raw/metadata_cancel.jsonl) · [Shell samples](raw/ui_shell.jsonl)

## Matched concurrency

All four blocks returned nine successful reads per arm. The first wave consists of the first request from each of the three workers. Values below are medians in milliseconds. The backup column shows one completion per loaded arm.

| Block | First wave, readers | First wave with backup | All reads, readers | All reads with backup | Backup completion | Reads overlapping backup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 5,964 | 8,386 | 5,964 | 5,921 | 2,032 | 4 |
| 2 | 5,739 | 8,523 | 5,739 | 5,964 | 2,170 | 4 |
| 3 | 6,009 | 8,105 | 6,009 | 6,347 | 2,244 | 4 |
| 4 | 7,121 | 6,903 | 6,585 | 6,489 | 288 | 3 |

The first-wave median rose by 2.1–2.8 seconds in the three blocks whose backup took over 2 seconds. The fourth block's first wave was 0.2 seconds faster and its backup completed in 288 ms. Whole-block read medians ranged from a 96 ms decrease to a 338 ms increase. The active backup overlapped three or four of the nine read intervals, so the whole-block median has limited sensitivity to that short overlap. The four same-host idle backups took 458, 328, 1,122 and 270 ms. Three loaded completions exceeded all four of those idle observations. Keep the same worker count and report first-wave tails and backup completion in follow-up acceptance. The four-block comparison measures interference on this synthetic workload. Attribution among lock waits and individual scheduling decisions remains open. [Block statistics](matched.csv) · [Idle backup samples](raw/idle_backup.jsonl)

## Measurement boundaries

The recheck used the same opaque seed, SQLCipher, development runtime, real authorization and repository in-memory keyring seam. The host ran Debian 13 with a four-CPU cgroup quota and a 16 GiB memory limit on overlay storage. The browser used headless Chromium with the candidate's tracked build. The shell used a mock password-error response to stage a notification. Timing starts with the trusted keyboard dismissal and excludes that setup request. Draft cancellation and Skip ran against generated color tiles and stubbed empty candidate lists. Regrouping was stubbed out. Native installed performance, biometric identification and person tracking remain outside these measurements. [Environment](environment.json) · [Raw samples and fixture snapshots](raw/)

Each fixture used an isolated data path and OS-assigned loopback port. New HTTP connections were used per API trial with ordinary OS cache behavior. Startup used a fresh process and local development authority. Browser loops used fresh contexts except for the warm appearance and dismissal trials. The OS managed the disk cache throughout. The three reviewed API cases use two excluded warm-ups and 21 trials per scale, with three planned full People samples at large and stress. The pooled API summary reports p95 with at least 20 observations. Browser cases report sample counts and maxima. Shortened phases retain all completed trials. [Phase exits](phase-exits.csv) · [Failure ledger](failures.json)

Each matched block starts a new identical encrypted authority per arm with 250 People, 500 Events and no generated media or draft groups. Each arm warms one full People request. Three readers issue three sequential reads per worker, with the first read in each worker started on a barrier. The loaded arm releases one managed backup writer on that barrier. Arm order alternates by block. Overlap uses same-process client request intervals. Reads within a block share an authority and a scheduler, so the table shows each block separately. Four additional idle backups on independent authorities with the same seed and warm-up give a same-host reference for backup completion. Both comparisons use minimally instrumented HTTP timings. [Matched raw samples](raw/matched.jsonl) · [Matched summary](matched.csv)

## Reproduce the recheck

Use a disposable clone of the audit branch. From its root, prepare the detached worktree and an independent interpreter environment. Keep the phases sequential.

```sh
report="$(git rev-parse --show-toplevel)/qa-evidence/issue-125-performance"
scratch=$(mktemp -d /tmp/sf125-recheck.XXXXXX)
git worktree add --detach "$scratch/candidate" cc29518a2e09038d454a91af8946266ee944e98c
cd "$scratch/candidate"
python3.12 -m venv "$scratch/venv"
py="$scratch/venv/bin/python"
"$py" -m pip install -r requirements-runtime.txt 'pytest==9.2.0' 'playwright==1.65.3'
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run="$scratch/raw"
data="$scratch/fixtures"
mkdir -p "$run"
timeout 720s bash -s -- "$py" "$report" "$data" "$run" <<'SH'
py=$1
report=$2
data=$3
run=$4
phase() {
    start=$(date -u +%FT%TZ)
    timeout "$1" "$py" "$report/$2" "$3" --scratch "$data" --out "$run"
    status=$?
    printf '%s,%s,%s,%s\n' "$3" "$status" "$start" "$(date -u +%FT%TZ)" >> "$run/../phase-exits.csv"
}
echo 'phase,exit_code,start_utc,end_utc' > "$run/../phase-exits.csv"
phase 60s audit.py smoke
phase 140s audit.py browser
for name in ladder paired_profile matched; do phase 180s recheck/run.py "$name"; done
for name in startup skip-ui; do phase 100s audit.py "$name"; done
for name in metadata_cancel ui_shell; do phase 80s recheck/run.py "$name"; done
if ! grep -q '"fixture":"stress","case":"events-first"' "$run/ladder.jsonl"; then
    phase 30s recheck/run.py stress_reads
fi
phase 30s recheck/run.py idle_backup
SH
"$py" "$report/recheck/summarize_recheck.py" "$run" "$scratch/summary"
"$py" "$report/coverage.py" "$report/raw" "$scratch/coverage.csv" --additional-raw "$run"
```

Use the [original limits](../limits.md) for fixture size and available headroom. The recheck allowed at most one server and four driven clients at a time. It imposed the indicated phase deadlines, 20 seconds per request as in the original harness, and a 12-minute cap on timed execution. Run the original and recheck campaigns separately.
