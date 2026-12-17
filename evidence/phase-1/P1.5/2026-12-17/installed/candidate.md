# #160 candidate and CI return · 17 December 2026

**Hold promotion.** [PR #168](https://github.com/suraj-singh12/sentri-face-edge/pull/168) head 7244b98973d64b5a52b6e0fd347ee0a4c153b9c5 incorporates [#171](https://github.com/suraj-singh12/sentri-face-edge/pull/171) on dev 78849f8484a886ccb4332a8d4501d20c9c847ebd. GitHub preview cbc04175b9f0d7a7e5769f7a327fb79329b8abfd and head share tree eaeebb25210fe54ccf0aa17e22efb42d0dc6ce61. Recheck refs before merge. A subsequent dev change requires a fresh applicability decision.

The local temporary Git index used this head with only src/sentriface/_version.py changed from APP_VERSION 2.0.0 to 3.1.0. The LF blob 779686743c33c63ae905b6dd315d9feab07e7b34 produced tree e25b79d2fab9556b2721e99ee1292a58d42c8988. validate_release_ref accepted the simulated branch, version and single changed path. No release ref created. The superseded 7fdf5da on d6123fa gave 7e0947b3aad232d8b3414eb7e3bd78c5f6f3915e before #171.

## Checks and consumption

The combined tree passed 252 Windows tests with three skips across test_ci_plan, test_ci_release_checkpoints, test_ci_reporting, test_ci_installer and test_release_pipeline with pytest. The ci_plan rendered link and section validator passed 22 documents including both CI guides. The last product diff since bb3cf2e consists of operator and campaign documentation and landed CI changes. No Windows payload change in this delta. Preserve the [prior limitations](README.md).

[Final run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49962400871) passed all eight applicable Actions checks plus Devin Review. Commercial job 154000830212 and Windows package 154024161553 passed. Formal release, validate and decide skipped. No manual reruns. The PR qualifies the development version. Corrected v3.1.0 installed bytes and formal manifest remain outstanding.

| PR revision | CI run recovered from job reports | Passed / skipped checks including review | Commercial job reported |
| --- | --- | --- | --- |
| 4908309 | Scope-only snapshot, job 153404966385 | 1 / 8 | skipped |
| 3e82bca | 49874386102 | 9 / 3 | passed |
| 179d492 | 49883791849 | 4 / 8 | skipped |
| 1d0aeda | 49887070154 | 7 / 5 | skipped |
| 39c7404 | 49891705604 | 9 / 3 | passed |
| aa3c259 | 49943566831 | 6 / 6 | skipped |
| bb3cf2e | 49947122150 | 9 / 3 | passed |
| 7fdf5da | 49959359904 | 7 / 5 | superseded during Windows job |
| 7244b98 | 49962400871 | 9 / 3 | passed |

These are terminal commit check snapshots. Skipped buckets can include cancelled work. Four successful hosted Commercial jobs, one local 3.1.0 engineering installer to date. No billing-minute estimate. #171 changed both the workflow and reporting during the previous run, requiring the combined tree check. No changes to CI-efficiency evidence.

All 432 delta pins verified. Controlled startup17.py SHA-256 22a965cda8f8da8b54c0e0d08188b483b852141299a3dd503e1315bf895ee7ff extracts launch from memory15.py with absolute-deadline sleep and explicit cadence rejection. Syntax checked only. Require a loaded validation and existing measurement rules before use. Do not grant any limit from collector-only tests.

## Remaining gates

Retain [all finding dispositions](../../2026-12-16/findings.md). Secure original guest continuity, evaluation coverage, approved matching runtime inputs, authorized installed fixtures and independently restorable boots. Require corrected authorized bytes and finish the open installed, performance, security, recovery, accessibility and documentation matrix. Keep strict proof failure and optional native discrepancy visible. Physical testing and signing remain deferred for this unsigned pilot. Live Worker verification awaits the owner. Require exact merge authorization, subsequent landed checks, separate main promotion authority, formal private write preflight and qualification, then explicit manifest publication and customer access approval. Verify both slots against their independent pins and archive results before closing.
