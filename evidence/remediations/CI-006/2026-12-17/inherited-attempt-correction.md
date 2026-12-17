# Addendum to the accepted audit · inherited job timing records

CI.0 at [86f5212](https://github.com/suraj-singh12/sentri-face-edge/commit/86f52124adf7adc13f1094cd71ce3951d8b38ac5) and its 27 checksums remain immutable. Its runner-minute aggregation deduplicated job IDs. That approach overcounted some reruns because GitHub creates new job IDs for records inherited from an earlier attempt even though the underlying work did not run again.

## Live proof and corrected baseline

On [CI.1's targeted Chromium retry](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49951379968/attempts/2), the successful Windows job originally identified as `153964098911` appeared as `153984011362` despite exactly matching its original job and step clocks (job start 01:32:18 UTC, completion 02:12:48 UTC). Five other successful jobs also received copied IDs. Only the new browser job started after the retry request. The campaign collector considers an inherited success only when the successful job and all step identities and timestamps match a prior attempt.

Applying this rule to the original sanitized job and step rows excludes **111 inherited successful records**. It leaves all 609 run IDs and 631 attempts, and 2,514 completed timed physical job rows. The correction is to measurement rather than an engineering savings claim.

| Metric | Original published estimate | Corrected execution estimate |
| --- | ---: | ---: |
| Linux runner-minutes | 4,586.37 | 4,424.73 |
| Windows runner-minutes | 16,724.75 | 15,582.75 |
| macOS runner-minutes | 1,836.02 | 1,760.50 |
| Aggregate runner-minutes | 23,147.13 | 21,767.98 |
| Additional runner-minutes on attempts after the first | 1,549.78 | 170.63 |
| Private gross compute equivalent | $327.15 | $309.11 |
| Private compute above the $12 Free inclusion | $315.15 | $297.11 |

Legacy `windows-package` remains the largest category at 8,294.70 runner-minutes and Windows backend is 4,587.48. The cancelled and failed run observations remain separate from actual retry execution. Across 69 originally attributed accepted changes, adjusted attributed execution was 19,288.56 runner-minutes. Dev contributed 1,239.22 over six accepted changes. Of those, comparable landed packaging after a same-tree paired result was an opportunity ceiling of 188.68 Windows runner-minutes on dev, and 1,970.77 across the legacy, main and dev rows. The revised #166 second attempt was **17.37 runner-minutes** of browser and roll-up execution. Its installer record did not represent another build. The [matched attribution](accepted-correction.json) distinguishes physical executions from inherited evidence.

## Reproduction

From this evidence directory, generate a filtered scratch copy and run the original audit measurement algorithm unchanged against that copy.

```sh
original=../../../original/2026-12-17
python3 correct_inherited_jobs.py "$original" /tmp/sentriface-audit-correction
python3 "$original/measure.py" /tmp/sentriface-audit-correction > /tmp/sentriface-corrected-full.json
python3 recompute_accepted.py "$original/accepted-changes.csv" /tmp/sentriface-corrected-full.json
```

The exact exclusion map and corrected aggregates are preserved alongside the correction. The original account billing ledger remains outside the evidence scope. Apply this correction to capacity and campaign comparisons, and report reuse of inherited records as carried-forward evidence rather than savings from a new optimizer.
