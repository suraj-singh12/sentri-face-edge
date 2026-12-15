# SentriFace Edge performance acceptance

Issue #127 implements the approved generic loading improvements on top of PR #120 and its #124 Skip correction. The source baseline is `7b30210c1c92e56fb7225b1a59a55f9cc1258ba4`, tree `c013ea16f013774fcdd7fac9fd893013161e12c6`. [#127](https://github.com/suraj-singh12/sentri-face-edge/issues/127) · [#6](https://github.com/suraj-singh12/sentri-face-edge/issues/6) · [#125 audit](https://github.com/suraj-singh12/sentri-face-edge/blob/8f3e97bf46df5a7d728a1c6af0e2faf6da750875/qa-evidence/issue-125-performance/README.md)

**Ready for independent owner review.** The full People response at 250 synthetic records fell from **2,033.4 ms to 30.8 ms** median, a **98.5% reduction (66.0×)**. The first usable Events page at 500 Events fell from **1,950.1 ms to 113.5 ms**, a **94.2% reduction (17.2×)**. The generic People work also fell sharply under matched backup load. The People response still supplies complete display and picker data. Portrait selection in libraries with live sources and the #124 Skip reconciliation retain their existing rules. The product candidate measured here is `885b3554c092b7daa9f28b0e90d1a69c1a229bfe`, tree `3aa81e3afe5f5f3bf92e8c9b1bdefb022cb1db11`. The PR tip adds the report and reproduction tooling to that tested source. [Baseline environment](raw/before/environment.json) · [Candidate environment](raw/after/environment.json)

## What changed

**People collection.** The API builds the existing complete lists and counts. Previously, even a library without a live sample opened a separate portrait read path for each active record, including canonical and existence reads and an empty source lookup. A single encrypted-store existence check now establishes when no live portrait source is possible anywhere in the library. The serializer can then use its existing empty portrait presentation for ordinary active rows. Libraries with any live sample use the existing resolver with its source and preference rules. Historical rows keep the existing path and its lifecycle/canonical validation. The storage check reads existence only and uses the current SQLCipher connection setup. It has no effect on the contents, retrieval, eligibility or use of a sample. [Serializer](../../src/sentriface/api_payloads.py) · [Storage](../../src/sentriface/storage/sqlite_store.py)

People still reveals the first 24 records and another 24 per **Show more people** action. Full collection consumers include the sidebar counts and lifecycle views, People filtering and grouping, Review and Check-a-photo pickers, note mentions, and Events participant filtering and amendments. Sending only the visible slice would silently hide options or alter counts and order. A separate revision-aware presentation slice would need additional contract work and mixed-media verification. The measured change leaves the API body, broad lookup behavior and rendering limits in place.

**Events.** Initial loading previously awaited the full People collection before asking for the first page. The Events request now finishes and publishes its authorized rows, counts, location filters and participant labels first. The full People response still enriches portraits and supplies complete filter and correction options. The controls that require that response stay disabled while it is unavailable. Ordinary Event navigation, search, pagination and detail use their own results. The initial shell retains its Retry action and leaves an already available Events page visible if enrichment fails. A superseded People response cannot replace a more recent result, for example after an operator updates a favorite. [Controller](../../frontend/src/hooks/useAppData.js) · [Events view](../../frontend/src/views/EventsView.jsx)

Existing write authorization, lifecycle authority, schemas, journaling, media access, backup and recovery paths remain the delivery boundary. The application uses the same r4 controls. The comparison uses the real encrypted local store and representative generic data, with an empty candidate adapter for Skip.

## Paired measurements

All durations are in milliseconds. Positive percentages indicate lower median latency. Short-repeat p95 values use nearest rank with at least 20 samples. The CSV includes sample dispersion, maxima, failures, bytes, feedback, server spans and individual expensive trials. [Full comparison](comparison.csv) · [Before raw samples](raw/before/) · [After raw samples](raw/after/) · [Failures](failures.json)

| Operation | Fixture | Before p50 | After p50 | Before p95 | After p95 | Improvement / speedup | Samples before / after | Result |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Full People API | 0 People / 0 Events | 9.9 | 9.8 | 12.5 | 11.5 | +0.5% / 1.0× | 21 / 21 | Control |
| Full People API | 40 / 80 | 334.1 | 14.9 | 363.7 | 47.9 | +95.5% / 22.47× | 21 / 21 | Improved |
| Full People API | 250 / 500 | 2,033.4 | 30.8 | 2,433.7 | 48.0 | +98.5% / 66.01× | 21 / 21 | Improved |
| Full People API | 1,000 / 2,000 | 7,544.1 | 108.3 | — | — | +98.6% / 69.65× | 4 / 4 | Improved |
| Full People API | 2,500 / 5,000 | 19,412.2 | 261.7 | — | — | +98.7% / 74.17× | 2 / 2 | Improved |
| First Events API page | 0 People / 0 Events | 7.1 | 7.8 | 11.7 | 9.4 | -9.8% / 0.91× | 21 / 21 | Control |
| First Events API page | 40 / 80 | 9.5 | 10.8 | 15.6 | 13.7 | -13.6% / 0.88× | 21 / 21 | Control |
| First Events API page | 250 / 500 | 16.9 | 13.9 | 28.3 | 20.0 | +17.5% / 1.21× | 21 / 21 | Control |
| First Events API page | 1,000 / 2,000 | 23.8 | 25.1 | 25.6 | 37.1 | -5.2% / 0.95× | 21 / 21 | Control |
| First Events API page | 2,500 / 5,000 | 34.0 | 44.0 | 46.4 | 60.0 | -29.5% / 0.77× | 21 / 21 | Control |
| Open People | 40 / 80 | 459.1 | 268.6 | — | — | +41.5% / 1.71× | 7 / 7 | Improved |
| Open People | 250 / 500 | 1,987.1 | 226.2 | — | — | +88.6% / 8.78× | 7 / 7 | Improved |
| Open Events | 0 People / 0 Events | 89.9 | 67.2 | — | — | +25.2% / 1.34× | 7 / 7 | Improved |
| Open Events | 40 / 80 | 506.0 | 120.2 | — | — | +76.2% / 4.21× | 7 / 7 | Improved |
| Open Events | 250 / 500 | 1,950.1 | 113.5 | — | — | +94.2% / 17.18× | 7 / 7 | Improved |
| Show more People | 40 / 80 | 125.9 | 148.5 | — | — | -17.9% / 0.85× | 7 / 7 | Existing slice |
| Show more People | 250 / 500 | 173.8 | 159.5 | — | — | +8.2% / 1.09× | 7 / 7 | Existing slice |
| Sign in before Events | 250 / 500 | 231.5 | 243.5 | — | — | -5.2% / 0.95× | 7 / 7 | Control |
| Open Settings | 250 / 500 | 187.8 | 225.4 | — | — | -20.0% / 0.83× | 7 / 7 | Control |
| Skip to next usable face | 4 staged groups | 288.2 | 224.9 | — | — | +22.0% / 1.28× | 7 / 7 | No Skip code change |
| Skip to next usable face | 16 staged groups | 722.9 | 282.7 | — | — | +60.9% / 2.56× | 7 / 7 | No Skip code change |
| Process to sign-in form | Empty | 1,261.0 | 1,376.1 | — | — | -9.1% / 0.92× | 6 / 6 | Control |
| Process to sign-in form | 250 / 500 | 1,351.7 | 1,276.8 | — | — | +5.5% / 1.06× | 6 / 6 | Control |
| Find input to results | 40 / 80 | 203.1 | 210.9 | — | — | -3.8% / 0.96× | 7 / 7 | Intentional debounce |

### Attribution and resource costs

The medium People body remained 286,849 bytes. Five traced requests per arm counted **754 → 5 SQLCipher connections** and **4,024 → 29 SQL statements**, including connection setup. Traced server wall medians were 1,937.3 → 35.1 ms. The sidebar count and Events page retained their existing query paths. The medium Events trace counted three connections and 263 statements in each arm. [Before trace](raw/before/profile.jsonl) · [After trace](raw/after/profile.jsonl)

In the medium browser recordings, the baseline starts the People request before the Events request. The candidate starts Events first and publishes the page while the People request is allowed to settle. The Events toolbar feedback median moved from 36.3 to 29.4 ms. The larger change is the time for actual Event rows to become usable. In the held-response regression, the page stays navigable through a People failure and restores participant filter choices after Retry. [Before browser traces](raw/before/ui.jsonl) · [After browser traces](raw/after/ui.jsonl) · [Candidate screenshot with People held](events-ready.png)

For the medium API block, total process CPU fell from 49.5 to 3.7 seconds and kernel-accounted write bytes fell from 597.2 to 32.7 MB. This block includes the same list, archive and integrity mix in both arms. Process-wide cumulative peak RSS was about 130 and 131 MiB. The process counters include loopback and database support work, and kernel write accounting includes sidecars. Physical device throughput was outside the collector. [Resource counters](resources.csv)

### Backup load and required work

| Matched block | First wave, readers before → after | First wave with backup before → after | All reads with backup before → after | Backup completion before → after |
| --- | ---: | ---: | ---: | ---: |
| 1 | 7,212.8 → 118.8 | 4,784.9 → 130.5 | 6,095.2 → 157.1 | 5,139.8 → 472.2 |
| 2 | 6,311.6 → 127.2 | 8,001.0 → 94.2 | 6,928.0 → 134.7 | 2,326.5 → 379.9 |
| 3 | 5,897.7 → 108.7 | 8,741.3 → 790.0 | 6,987.0 → 151.2 | 1,983.1 → 668.2 |
| 4 | 7,684.4 → 125.7 | 8,845.5 → 128.1 | 6,784.6 → 128.9 | 1,887.7 → 450.8 |

Each arm used three readers with three requests per worker. The loaded arm released one managed backup writer on the same barrier as the first readers. All four backups completed in each arm, and all readers returned success. Candidate backup intervals still overlap some readers. Block 3 reached a 790 ms first-wave median under load against 109 ms for its reader-only control. The reduced foreground work explains the large change in overall capacity. The remaining spread leaves scheduler and lock attribution open. [Matched details](matched.csv)

| Required operation | Fixture | Before ms | After ms |
| --- | --- | ---: | ---: |
| Create managed backup | 250 / 500 | 482.8 | 280.4 |
| Export encrypted archive | 250 / 500 | 328.7 | 227.2 |
| Import encrypted archive | 250 / 500 | 395.9 | 386.8 |
| Restore with safety backup | 250 / 500 | 531.1 | 661.3 |
| Read-only integrity | 250 / 500 | 42.2, 42.8, 38.3 | 29.5, 35.9, 71.7 |
| Diagnostic ZIP | 250 / 500 | 104.1, 103.9, 78.9 | 91.8, 145.5, 80.9 |

The candidate medium diagnostic ZIPs were 15,500–15,651 bytes. All package checks passed, including checksums, synthetic-marker checks and the strict size bound. All six medium integrity checks passed. The restore times are individual captures on disposable data.

Managed backup at the 40-record browser fixture completed in 249.1 → 235.5 ms, with visible feedback in 10.1 → 10.6 ms.
Support download at the 40-record browser fixture completed in 86.1 → 87.9 ms, with visible feedback in 7.3 → 6.9 ms.

### Current Skip behavior

With 16 mock groups, the pending control appeared in 23.3 → 17.7 ms median and the confirmed toast at 159.4 → 69.6 ms. The 282.7 ms candidate next-face median is an observation with the generic change present. The Skip operations themselves are unchanged. Its network sequence still shows the POST and authorized group/snapshot read-back. The experiment did not isolate the part of the transition saved by lighter cold-open activity. [Skip before](raw/before/skip.jsonl) · [Skip after](raw/after/skip.jsonl)

All measured phases completed. There were 661 raw rows per arm, including warm-ups, fixtures, timings and traces, and zero unexpected sample failures. The baseline and candidate arms ran in sequence. Small control differences, for example the first Events API page at stress and the Settings transition, are retained in the matrix and can include host variation. The direct Events API and Settings medians remained within the provisional ordinary-interaction band. [Phase exits before](raw/before/phases.csv) · [Phase exits after](raw/after/phases.csv)

## Verification

The generated frontend assets came from the normal Vite build. The 262 frontend tests passed. Targeted lint completed with zero errors and the same 86 warnings on the baseline and candidate. The new serialization and two browser regressions passed. The focused backend suite passed 171 tests and 78 subtests, with five skips. Coverage includes auth roles, Encounter amendments, proof-only portrait fallback, encrypted backup and restore, independent-copy retention, and diagnostic export. [Backend regression](../../tests/test_ui.py) · [Browser regressions](../../tests/test_browser_operator_flows.py)

The focused browser suite passed 21 existing cases, in addition to the two new browser regressions. It exercised Events stale responses, focus and return, correction history, People filtering and Show more, role navigation, staged sighting notes, and the #124 conflict, lost-response and read-back recovery cases.

The local run reviewed the rendered Events list while its People response was held, verified keyboard opening and focus return, and checked compact Event behavior. The Evidence CSVs regenerated byte for byte from the included raw JSONL. Issue #125 remains the baseline record for the wider whole-product scope.

The existing normal CI workflow accepts PRs targeting `main`, `release-*` or `v2-hardening-followups`. The authorized stacked base is `feature/issue-6-m8-integrated-acceptance`. Its separate release-validation workflow requires an installer-validation label. Hosted checks for the stacked base were therefore unavailable under the existing CI policy. [CI configuration](../../.github/workflows/ci.yml) · [Release-validation configuration](../../.github/workflows/pr-release-validation.yml) · [GitHub Actions for the branch](https://github.com/suraj-singh12/sentri-face-edge/actions?query=branch%3Afix%2Fissue-127-performance)

## Disposition

| Requirement or #125 finding | Final disposition | Evidence and scope |
| --- | --- | --- |
| A / 1. Generic People collection | Optimized | Library-wide absence check cuts required generic reads on the synthetic no-source workloads. Exact empty, populated and archived payload equality is covered by the focused test. Complete collection metadata, server-side totals and existing 24-row reveal behavior remain available to every consumer. |
| A / 1. Bounded collection slice | Deferred | Pagination at the API would require an explicit full-data contract for the current filters, sorting, grouping, navigation, note mentions and other pickers. The existing 24-row client slice remained responsive in the measured Show more cases. |
| A / 1. Mixed-source portraits | Excluded | Live-source resolution and eligibility are used as before. Timings characterize the no-source branch. The existing proof-only and normal representative-photo tests cover the populated path. |
| B / 2. Events startup dependency | Optimized | The first authorized page is usable before People enrichment. Browser traces capture order, rows and feedback. Retry, focus, complete person selections and stale-response behavior have focused regression coverage. |
| B. Events SQL | Already acceptable | The medium first page ran in 13.9 ms on the candidate. Stress p50 was 44.0 ms and p95 was 60.0 ms. Existing query, totals, revision and cursor semantics remain in use. |
| C / 3. Skip reconciliation | No justified safe change | The rebaseline shows #124 already supplied pending feedback around 20 ms. Next-face reconciliation remains necessary. The 16-group candidate completed in 282.7 ms median on the synthetic fixture. Lost-response, repeated input, newer batch and failed-read recovery coverage exercises the same synchronization rules. |
| D. Backup contention | Optimized through Stage A | Matched reads and archive completion improved together after foreground work fell. The loaded first-wave spread remains visible. Further scheduling changes would need separate lock/gate attribution and evidence at larger protected-media sizes. |
| E / 4. Archives, restore and integrity | No justified safe change | Archive operations completed, restore retained its safety copy, and medium integrity checks passed. UI feedback was measured separately. The archive safety, proof, encryption, locking and retention policies remained outside the optimization. |
| E / 4. Diagnostic export processing | No justified safe change | The medium ZIPs met redaction-marker, checksum and strict size checks. Log/history-heavy collector competition remains a separate hypothesis from #125. |
| E. Sign-in, startup and Settings | No justified safe change | The control rows retain the variation and individual startup observations. Argon2 verification, licence checks and the runtime admission path remain in place. |
| E. Find and intentional transitions | Already acceptable | Find results were visible in 210.9 ms median with the existing debounce. Existing intentional timing and controls remain in use. |
| Lower-priority record detail / World | Deferred or excluded | Record detail attribution did not establish an independent generic change worth including. Identity resolution, biometric retrieval, matching and tracking/relationship workloads are outside implementation scope. |
| Native and hosted qualification | Blocked by the selected platforms and workflow filters | The campaign tested source Linux and Chromium. The configured stacked-PR target falls outside the normal hosted CI trigger and native Windows remains unverified. |

## Reproduction

Use two detached worktrees for the measured product commits and a third checkout for the report. Keep the reported runtime dependencies and Chromium version. Use dedicated loopback processes and disposable data directories, and run the arms sequentially on the same idle host. `--audit` points to the evidence directory from the pinned #125 commit `8f3e97bf46df5a7d728a1c6af0e2faf6da750875`. `perf_report` points to this directory. The Python environment installs the candidate's runtime requirements and pytest, with Playwright 1.65.3 for Chromium samples.

```sh
scratch=$(mktemp -d /tmp/sf127.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
# Set perf_report and audit to the absolute evidence directories.
# Run this block from each measured product root with arm set to before or after.
mkdir -p "$scratch/$arm" "$scratch/fixtures"
timeout 750s bash -s -- "$scratch" "$arm" "$perf_report" "$audit" <<'RUN'
scratch=$1
arm=$2
perf_report=$3
audit=$4
printf 'phase,exit_code,start_utc,end_utc\n' > "$scratch/$arm/phases.csv"
for phase in api ui profile matched skip startup controls; do
  start=$(date -u +%FT%TZ)
  timeout 220s python "$perf_report/measure.py" "$phase" --audit "$audit" \
    --out "$scratch/$arm" --scratch "$scratch/fixtures"
  result=$?
  printf '%s,%s,%s,%s\n' "$phase" "$result" "$start" "$(date -u +%FT%TZ)" >> "$scratch/$arm/phases.csv"
done
RUN
python "$perf_report/compare.py" "$scratch/before" "$scratch/after" "$scratch/comparison"
```

Local product checks use `npm --prefix frontend run build`, `npm --prefix frontend test`, and the following focused Python commands. Browser tests use system Chromium through the repository's opt-in test seam.

```sh
python -m pytest -q tests/test_ui.py tests/test_auth_api.py \
  tests/test_encounter_management_api.py tests/test_recognition_references.py \
  tests/test_backup_service.py tests/test_backup_api.py tests/test_p11e_recovery_api.py \
  tests/test_issue115_backup_retention.py tests/test_issue122_diagnostics.py
SENTRIFACE_BROWSER_SMOKE=1 SENTRIFACE_QA_CHROMIUM=/usr/bin/chromium \
  python -m pytest -q tests/test_browser_operator_flows.py \
  -k 'issue124 or events_search_ignores or compact_event_facts or event_return or people_show_more or people_filters or roles_limit_navigation or encounter_correction or issue122_existing_person_sighting or events_are_usable or older_people_collection'
```

The API ladder covers 0, 40, 250, 1,000 and 2,500 opaque People records, with twice as many Events. The encrypted fixture snapshots give the exact bytes, journal rows, participant counts and staged metadata. The API phase uses two warm-ups and 21 samples per short case. The full People list uses one warm-up and four samples at 1,000, and one warm-up and two samples at 2,500. Archive actions record individual durations. The browser uses a new context per trial with one warm-up excluded. Browser frame marks approximate visible feedback and usable content. For empty People, the selector measures the visible search control. Show more confirms the card count exceeds 24 before the completion mark is read. Skip separates the already implemented pending control and confirmed toast from the usable next face. Startup measures a new process with normal OS caching. The API opens a new loopback HTTP connection each trial. OS disk cache state follows normal host operation.

Campaign caps use the #125 harness with at most four active clients, one backup writer, 40,000 generated rows per fixture, 512 MiB per fixture, a 4 GiB scratch cap, and 5 GiB disk and 2 GiB memory headroom. HTTP and browser operations use 20-second observation limits. A paired trace uses five requests after one warm-up per case and reports server time and SQL separately from untraced RTT. Archive completion includes application validation. Process resource counters include kernel IO accounting rather than disk-device measurements. All timing samples come from hosted Linux and Chromium. Real biometric, person-tracking workloads and native installed Windows performance are outside the measured scope.
