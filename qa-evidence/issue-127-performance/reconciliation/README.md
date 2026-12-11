# PR #128 reconciliation and qualification

The performance branch retains the three original #127 commits and incorporates the current hardening baseline. The baseline includes M8 via #120, the #115 backup-retention integration, and the corrected SFE3 implementation via #129. The earlier [#127 measurements and disposition table](../README.md) and the [#125 audit](https://github.com/suraj-singh12/sentri-face-edge/blob/8f3e97bf46df5a7d728a1c6af0e2faf6da750875/qa-evidence/issue-125-performance/README.md) retain their original revisions and scope. [Implementation authorization](https://github.com/suraj-singh12/sentri-face-edge/issues/127) · [Parent issue #6](https://github.com/suraj-singh12/sentri-face-edge/issues/6)

| Revision | Commit | Tree |
| --- | --- | --- |
| Hardening baseline | `e5f4495202dd3a467f9a64f55ef7956597f4665a` | `a3bac50b8d410b5b2d5622f3666fde77677ae587` |
| Original performance branch tip | `210fed78dface53a87fc1b0d7b2126698b2fcf81` | `d821f913f03fd629fc3deb1bfb88b3655d6beb6d` |
| Reconciled product under test | `4e4878c3a9685c54e8fb8a9d59c8193951b5fa57` | `f65e84a9e60d8fa71f5fd13bb7ffd1f48f0c5631` |

The only Git conflict was the generated frontend index. The merged sources built with Vite using the hardening lockfile and Node 22. The second build reproduced the committed assets byte for byte. The baseline and candidate source diff has the original #127 application changes, the associated docs and regressions, and three generated asset changes. The licensing, authorization, form-draft encryption, backup and recovery service files and CI definitions match the hardening baseline. The reconciliation candidate uses the same storage schema and model capabilities.

## Matched Linux measurements

Both fixtures have 250 synthetic People, 500 finalized single-participant Events and the same seed. The mixed fixture adds 25 live portrait sources with opaque vectors and generated color tiles. The isolated loopback service uses real SQLCipher, the repository's in-memory keyring seam and authenticated reads. Chromium opens a fresh browser context for each Events trial. The first usable measurement begins at a trusted Events click and ends at the first visible Event row. Each trial then checks the full Event count, enrichment readiness, Event detail and keyboard focus on return.

All values below are milliseconds. The API medians and p95 values use 21 samples per fixture/arm after two warm-ups and the contract preflight. The UI medians use seven trials after one warm-up. The OS cache follows normal host operation. Tracing ran separately on five measured trial requests per route and fixture, after one warm-up.

| Operation | Portrait fixture | Median before → after | p95 before → after |
| --- | --- | ---: | ---: |
| People API | None | 2,848.4 → 56.0 | 4,017.9 → 138.1 |
| People API | 25 live sources | 3,559.7 → 3,214.9 | 4,386.0 → 3,754.9 |
| First usable Events row | None | 2,735.7 → 233.0 | — |
| First usable Events row | 25 live sources | 3,433.0 → 175.6 | — |
| Direct first Events API page | None | 19.4 → 26.3 | 30.2 → 40.2 |
| Direct first Events API page | 25 live sources | 32.1 → 16.2 | 57.4 → 22.2 |

People API latency fell **98.03%** on the no-source fixture. First usable Events latency fell **91.48%** without portrait sources and **94.88%** with live sources. The mixed People median moved 3,559.7 → 3,214.9 ms. Its existing lookup path and SQL call counts make the endpoint variation unsuitable as evidence of a mixed-source People optimization. Direct first-page Events times remained below 60 ms at p95. [Raw browser data](raw/) · [Phase exits](raw/phases.csv)

The complete People JSON matched per fixture, with temporary path prefixes normalized. Both arms reported all 250 rows, the same 25 portrait entries in the mixed fixture, the same first 25 Event IDs and a collection total of 500 Events. One protected portrait per mixed arm returned a PNG with authentication and HTTP 401 without it. [Raw API samples](raw/) · [Comparison CSV](comparison.csv)

| People API fixture | SQLCipher connections | SQL statements | Process CPU per API block | Kernel write bytes per API block | Peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 754 → 5 | 4,024 → 29 | 69.05 s → 1.70 s | 568.4 MB → 3.8 MB | 140.8 MiB → 141.1 MiB |
| 25 live sources | 754 → 754 | 18,174 → 18,174 | 81.48 s → 75.37 s | 568.3 MB → 568.3 MB | 143.4 MiB → 143.3 MiB |

SQL counts are medians from the separately instrumented requests. Blocks include the same warm-ups in both arms. [Resource CSV](resources.csv)

| Backup block | First-wave readers, reader-only before → after | First-wave readers, loaded before → after | All loaded readers before → after | Backup completion before → after |
| --- | ---: | ---: | ---: | ---: |
| 1 | 8,679.0 → 114.3 | 9,463.1 → 402.6 | 7,818.5 → 107.1 | 2,287.5 → 307.4 |
| 2 | 7,930.2 → 105.7 | 10,676.2 → 434.8 | 8,029.7 → 142.7 | 2,407.2 → 367.2 |

All 72 timed reads and all four managed backups completed across the two revisions. [Backup-load CSV](matched.csv)

The initial candidate UI pilot stopped when Playwright matched two elements for Participant. The final two UI arms use the combobox role to select that control. The pilot data is excluded from the comparison and retained with its phase exit. [Pilot rows](raw/pilot-ui-after.jsonl)

Resource counters cover the server process and report process CPU, peak resident memory and kernel-accounted I/O. The backup workload pairs three readers and one managed backup writer on a fresh no-portrait library, alternates reader-only and loaded order, and retains each of the two blocks per arm. Timings apply to source Linux, Chromium and the specified fixtures.

## Regression evidence

- Backend focused run passed **240 tests and 89 subtests**, with five skips. Coverage included People payloads and proof-only photos, Events amendments, authorization, SFE3 verification and shared-draft completion, #115 backup retention, encrypted backup/restore and diagnostics.
- Frontend passed **266 tests**. ESLint reported zero errors and 1,086 warnings across the repository. The three touched production frontend files had the same 89 warnings as the baseline. The production build and byte-for-byte asset regeneration check passed.
- Chromium passed **24 of 25** cases in the initial batch. The World Connections → source Event → Back to World case returned to the correct proof but missed focus once. It passed in isolated runs on both the hardening baseline and candidate. The batch passed both #128 regressions (held People response with Retry, and stale People response after a newer mutation), Events query supersession, both SFE3 draft transitions, People filters and reveal, role navigation, and all six #124 Skip cases.
- The current scope retains the existing complete People API and the #124 Skip operation. The historical report remains the evidence for its wider controls and deferred work. See the [PR qualification update](https://github.com/suraj-singh12/sentri-face-edge/pull/128) for the exact published head and normal hosted CI.

## Reproduction

Use detached checkouts of the hardening and product SHAs above, the [#125 audit harness at `8f3e97b`](https://github.com/suraj-singh12/sentri-face-edge/tree/8f3e97bf46df5a7d728a1c6af0e2faf6da750875/qa-evidence/issue-125-performance), a clean output directory, and the same dependency versions in the environment manifests. Install the baseline's locked test dependencies with `python -m pip install -c requirements-release.lock '.[test,qa,lint]' playwright==1.65.3` in a disposable Python 3.12 environment. Use Node 22 and a compatible Chromium executable. Run both arms on the same quiet host. The driver alternates revision order by phase and uses isolated encrypted databases and OS-assigned loopback ports.

```bash
export SFE_PYTHON=/path/to/venv/bin/python
export AUDIT_CHROMIUM=/usr/bin/chromium
bash "$reconciliation/run.sh" "$baseline_checkout" "$product_checkout" "$audit_directory" "$results"
"$SFE_PYTHON" "$reconciliation/../compare.py" "$results/before" "$results/after" "$results"
```

[Runner](reconcile.py) · [Phase exits](raw/phases.csv) · [Baseline environment](raw/before/environment.json) · [Candidate environment](raw/after/environment.json) · [Failures](failures.json)
