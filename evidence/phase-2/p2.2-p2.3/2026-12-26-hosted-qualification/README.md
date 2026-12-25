# Phase 2 hosted qualification · 26 December 2026

**A · Continue independent qualification.** [Standalone HTML](SentriFace-Phase2-Hosted-Qualification.html) · [Aggregate job records](summary.json) · [Exact workflow](https://github.com/suraj-singh12/sentri-face-edge/blob/ecc289b4a7c9715daad7ab774d2c47be25afd935/.github/workflows/phase2-hosted.yml) · [Synthetic tests](https://github.com/suraj-singh12/sentri-face-edge/blob/ecc289b4a7c9715daad7ab774d2c47be25afd935/tests/hosted_phase2.py) · [Private-only replay tool](https://github.com/suraj-singh12/sentri-face-edge/blob/ecc289b4a7c9715daad7ab774d2c47be25afd935/qa-evidence/phase2/historical_replay.py).

Research branch `feature/issue-200-hosted-qualification` from #243 at d946cd94e20086e6c5addfee4b41796ba95878e3. Tested tip ecc289b4a7c9715daad7ab774d2c47be25afd935. Windows comparison checkout c00984fead5d4dbcacf1b29b383813fab08b44bc includes the #227 fix. No merges, production behavior, calibration bytes, acceptance criteria or credentials changed.

| Run | Exact revision | Recorded outcome |
| --- | --- | --- |
| [51849371735](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51849371735) | [f4335534526d764a5e962b09787b0f299196b377](https://github.com/suraj-singh12/sentri-face-edge/commit/f4335534526d764a5e962b09787b0f299196b377) | FAIL · intake collection and Queue fixture |
| [51850217561](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51850217561) | [82af2c515c91309e816dc62fd50767679f73a89a](https://github.com/suraj-singh12/sentri-face-edge/commit/82af2c515c91309e816dc62fd50767679f73a89a) | FAIL · Windows byte pin only |
| [51850557065](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51850557065) | [9b8f1ea73d0274ec92b36b8a41d5fedf561a4820](https://github.com/suraj-singh12/sentri-face-edge/commit/9b8f1ea73d0274ec92b36b8a41d5fedf561a4820) | PASS · Windows checkout and verifier |
| [51850748196](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51850748196) | [ecc289b4a7c9715daad7ab774d2c47be25afd935](https://github.com/suraj-singh12/sentri-face-edge/commit/ecc289b4a7c9715daad7ab774d2c47be25afd935) | PASS · Edge legacy batch |

### Counts and custody

Use run 1 storage, browser and lifecycle suites and its three Windows path cases. Replace the entire behavior and research selections with run 2, including the new restart case. Keep run 2's two Windows native helper tests. Replace the seven baseline verifier outcomes on Windows with run 3 and add its three checkout tests. Add the two Windows Edge tests from run 4. This yields 221 passes on each of macOS and Linux, 232 on Windows and 14 skips in total. Node reported 263 tests passed, zero failed on run 1 Linux. These are cross-run case totals, not a single green full-matrix run.

Each Windows browser matrix test contains eight combinations. Each Edge case contains four. Do not add those subcases to the pytest totals. A pass on the old Edge deep-path case requires observing the specific failure. The legacy process handles only the last link. There was no host registry change. Genuinely disconnected use, photographic inference, personal hardware, real credentials and independently qualified data remain outside the evidence.

Run 1 and 2 logs and their aggregate artifact metadata supply the counters in summary.json. The checkout job emitted the three byte comparisons to stdout. Edge included only anonymous status codes, lengths and browser version. Selected synthetic result-panel screenshots remain in run 2 artifacts until 8 January 2027 UTC, subject to repository retention. Raw logs, photographs, embeddings, model weights, credentials and real identity records are excluded. Static report checks covered tag nesting, consistent table widths and absence of script and asset dependencies. Browser checks exercised the application. Report rendering was not visually verified.

### How to reproduce the hosted checks

The exact synthetic and backend node selections and subprocess options are in [the driver](https://github.com/suraj-singh12/sentri-face-edge/blob/ecc289b4a7c9715daad7ab774d2c47be25afd935/qa-evidence/phase2/hosted_run.py). The [workflow](https://github.com/suraj-singh12/sentri-face-edge/blob/ecc289b4a7c9715daad7ab774d2c47be25afd935/.github/workflows/phase2-hosted.yml) supplies three standard hosts, runner Python 3.12, one-thread library settings, short-lived Chromium contexts and read-only checkouts. It triggers only for relevant pushes on `feature/issue-200-hosted-qualification`. No main registration or workflow_dispatch is required. A docs-only push is intentionally idle. A future approved full verification uses a regular commit touching the hosted driver (for example, a new case) without a scope prefix. Review the scope logic before selecting a partial run. Do not rerun just to refresh dates.

In a clean hosted checkout use the workflow's pinned sparse public summary under .aggregate and, on Windows, a separate .comparison checkout of dev at c00984fead5d4dbcacf1b29b383813fab08b44bc. Keep the run and artifact directories fresh. Use the Windows compiler step verbatim. The core commands in the full lane are:

```sh
python -m pip install -c requirements-release.lock ".[test,qa]" requests psutil==7.2.2
python -m pip check
python -m playwright install chromium
python qa-evidence/phase2/hosted_run.py
```

The Linux job uses `--with-deps` for Chromium, plus Node 22 and `npm ci --no-audit --no-fund` then `npm test` under frontend. The driver uses GITHUB_SHA, RUNNER_TEMP and SENTRIFACE_BROWSER_SMOKE=1, as configured by Actions. Within the synthetic tests the test vault is in memory. Never provide private input environment variables to this workflow. Windows checks in the dev copy run in a different Python process with its own imports. Only selected aggregate JSON and synthetic result-panel captures are uploaded for 14 days. Do not preserve logs, databases or raw fixture trees. The evidence branch retains the anonymous counters separately.

The focused push prefix is `[focused]`. `[windows-pins]` compares a clean checkout of 82af2c5 to current pinned files. `[edge-batch]` selects Windows and the installed Edge channel only. These are the named subsets used above. Default execution runs the cross-platform suite. Reuse the archived records when no relevant behavior changed.

## Private exploratory replay · #197, #211, #218

This procedure is for a custodian-controlled offline machine. Do not run it in Actions. Do not place inputs or outputs under Git. Do not reuse a prospective independence declaration for an already studied population. This is diagnostic analysis with the existing 0.90 candidate only. It cannot establish a new independent result or a paired baseline comparison.

1. Verify the permitted use and deletion requirements, the source of each archive, original manifest and freeze record, and the current candidate usage basis. Check the original freeze record against the custodian's retained copy. Bind the exact original manifest bytes and original lock with their SHA-256 digests. MUCT needs its private original. PICS also has a published manifest pin. Preserve the archive's relative tree under the manifest directory. If paths or bytes no longer match, stop. A rebuilt cohort requires separate registration.
2. Independently check source identities, labels, boxes and duplicate exclusions. Keep MUCT separate from PICS and keep the Aberdeen, Iranian and Pain source mapping private. Do not infer a source from pose. Stop on unresolved conflicts, including the quarantined G=77 suggestions. Record the real session limitations. Do not represent a historical cohort as previously unseen.
3. Only after review, the custodian supplies a private JSON receipt for each cohort. Fields are `cohort` (muct or pics), `manifest_sha256`, `original_lock_sha256`, a nonempty `approval_reference` and the reviewed boolean fields `private_offline_use`, `rights_current`, `labels_and_boxes_checked`, `session_limits_recorded`, `original_lock_verified` and `derivatives_reviewed`. The tool checks these assertions and file consistency. It cannot grant rights or authenticate a declaration.
4. In the pinned Python 3.12 research environment, set PRIVATE to the restricted input root. Each cohort directory contains manifest.json, original.lock, receipt.json and the original photo tree. The candidate directory contains the verified detector, recognizer, original calibration and model-usage.json. The output directory must be new. Run sequentially from the research root.

```sh
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for cohort in muct pics
do
  dir="$PRIVATE/$cohort"
  python qa-evidence/phase2/historical_replay.py "$cohort" "$dir/manifest.json" "$dir/original.lock" "$dir/receipt.json" "$PRIVATE/candidate" "$dir/exploratory-090" || break
done
```

Each command creates a new exploratory.lock before loading the model, selects validation G=97 or G=77 and disables independent inference claims. Retain the private result and failure records. Preserve old locks even on failure. Check the known and unknown stage sums against all attempts. For conditional performance exclude only unavailable references and unscored searches, using the mutually exclusive funnel stages. Report all-attempt performance alongside it. Inspect diagnostic overlaps and spare-box competition separately. No missed label proves a bad annotation. Review small cells before sharing aggregate findings. Never upload the private result.

