# Effectiveness and capacity evidence

## Measurement method

Use GitHub run-created UTC for the 30-day cohort. For each assigned job with observed completion sum the actual seconds between job start and completion, excluding unassigned, skipped and censored jobs. Across attempts exclude inherited job records identified by their per-stage execution signatures. Separately measure run creation through the final executing job and record queue/access gaps. Apply the provider's OS rate to every job after its minute ceiling. This estimates the standard private compute counterfactual from publicly hosted executions. Shared account usage, reviewed source execution by supplier services, storage invoice and exact private runner performance are outside that counterfactual. [Frozen window](../../../original/2026-12-17/window.json) · [Inherited attempt correction](../../CI-006/2026-12-17/inherited-attempt-correction.md)

The original approved files and 27 checksums remain byte-identical. The additive accounting correction removes 1,379.15 minutes of repeated job metadata. The corrected 21,767.98 physical runner-minutes and $309.11 private rate total represent 609 runs and 631 attempts. The corrected original 170.63 retry minutes do not overlap a credited optimization. Runs ending cancelled consumed 4,885.43 runner-minutes, including work useful before supersession. [Corrected per-OS and job data](../../CI-006/2026-12-17/summary.json)

## What changed on hosted dev

The original replays retain all eleven historical route decisions and recognize the new bounded documentation and synthetic-tooling cases. CI.1 #171 passed independently reviewed and landed full policy qualification. The exact first browser failure remains evidence; the successful retry physically used 17.83 Linux runner-minutes, including its roll-up, and inherited the first installer. It did not create another producer. CI.2 #173 then demonstrated an independent macOS infrastructure retry with 8.25 physical runner-minutes, also retaining its installer inside the same canonical run. The initial superseded CI.2 review revision used 25.23 runner-minutes and did not finish an installer. These records establish scoped retry and cancellation behavior. Avoided wholesale reruns are counterfactual, with no added claim of monthly savings. [CI.1 exact timing](../../CI-002/2026-12-17/CI.1-acceptance.md) · [CI.2 exact timing](../../CI-003/2026-12-17/CI.2-acceptance.md)

The comparable successful full CI.1 and CI.2 `dev` landings took 47.70 and 45.22 minutes elapsed, respectively. Windows installer completion was the critical path on each. They used 106.15 and 101.05 aggregate physical runner-minutes. The workflow revisions and hosted images differ, so the five-minute aggregate difference is descriptive rather than optimization credit. The current source policy still freshly qualifies when inputs require an installer. The docs-only route will be measured on the CI.4 status integration. A fixture-only change has static/local route proof and no matched hosted savings claim.

The campaign through CI.2 used 444.12 physical runner-minutes including 26.08 retry and 25.23 supersession minutes. Those classifications can intersect other buckets. Its private counterfactual was $6.266 before allowance. The source repository was public and standard hosted jobs were eligible for public compute pricing. [Job, lane and elapsed summary](campaign-hosted-through-ci2.json)


## Matched coverage and platform tests

Both full observations on the exact same CI.2 source tree collected 1,934 hashed node identities per OS with no collection errors or deselections. The corresponding identities and outcomes stayed stable per OS. Concurrent checkout event identities and runner images are recorded separately. Linux shifted from image `20261129.15.1` to `20261214.36.1`, and Windows from `20261213.340.1` to `20261207.335.1`. macOS used the same image. These records demonstrate successful full observations. The comparator refused activation because of the image mismatch and existing undeclared runtime skips. CI.2's policy change also did not qualify as a candidate ordinary frontend-only shadow workload. No 20-sample acceptance is claimed and there is no active native reduction. [CI.2 exact reports](../../CI-003/2026-12-17/CI.2-acceptance.md) · [Held database cases](../../CI-003/2026-12-17/CI.2-counterfactual-subset.md)

## Packaging and artifact metrics

| Reference | Locked dependencies (seconds) | Embedded backend (minutes) | Compile (minutes) | Populated lifecycle (seconds) | Compiler cache |
| --- | ---: | ---: | ---: | ---: | --- |
| CI.1 PR | 12.1 | 19.02 | 18.00 | 60.8 | 792 misses |
| CI.2 reviewed PR | 17.0 | 17.50 | 25.92 | 71.2 | 792 misses |
| P1.5 hosted engineering checkpoint `bb3cf2e` | 18.9 | 18.68 | 25.75 | 71.1 | 792 misses |

These marker phases are nested inside the Windows composite job. They describe its bottlenecks and are never added to its total runner-minutes. The isolated trial's one 19.50-minute cold/warm difference is conditional pending trusted writer boundaries and repeat evidence. Current operations keep native pipeline and the existing caches. The timing comparisons above are descriptive and unmatched.

The audit artifact sample had 98 entries, 13 engineering archives at roughly 63 MB each, and two formal archives around 279 MB. CI.1's two run footprints used about 21.4 KB sanitized QA each. CI.2's reviewed run had 403,829 bytes of QA reports including all three node observations. The added QA payload is approximately 0.38 MB per complete run. Windows candidate archives stayed near 63.16 MB each. P1.5 #168's latest independent hosted run produced a 34,240-byte source Actions engineering receipt and a fresh expensive native build. The receipt-size comparison belongs to P1.5. The current campaign credits zero runtime or storage savings to that checkpoint. [Windows gate and custody evidence](../../CI-001/2026-12-17/CI.3-assurance.md)

## Forecast current qualification

| Case | Linux priced-min | Windows priced-min | macOS priced-min | Gross compute | Above $12 Free | Archive GB-month |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Low | 3,823.20 | 5,014.44 | 914.76 | $129.80 | $117.80 | 0.876 |
| Central | 5,153.12 | 8,923.04 | 1,332.80 | $202.78 | $190.78 | 1.406 |
| High | 7,957.20 | 16,052.40 | 2,166.00 | $342.56 | $330.56 | 2.134 |

These are workload forecasts using 83/110/138 PR revisions, 69 landings, 12/10/8 lightweight qualifications, 55/91/136 engineering installers, and 1/1/2 formal releases. The 69 observed acceptances span historical integration, dev and main. The model budgets per-lane rounded units, adds retry/private runtime margins, and makes no direct before-after claim against the differently mixed 30-day census. The scenarios assume the entire shared allowance is free to this source repository. Checkpoint storage alone at the official rate and against the entire 500 MB allowance gives approximate hypothetical extras of $0.09/$0.23/$0.41. This excludes QA, Packages, cache, shipping infrastructure, third-party reviews and subscriptions. Actual GB-hours and simultaneous compute vary. [Forecast script](current_capacity.py) · [Forecast JSON](current-capacity.json) · [Provider observations](provider-observations.md)

An equivalent owner-attended 180-minute Mac lane would still leave up to $179.62 above the allowance in the central case, assuming displacement at the hosted macOS rate. No external or self-hosted capacity is currently credited, and the smallest verified architecture remains GitHub Actions with full applicable native support and fresh packaging where called for. At the forecast workload, a strict free allowance would pause required builds. Sustaining the observed pace privately requires verified additional capacity or owner-approved spending. [Private preflight](private-preflight.md)
