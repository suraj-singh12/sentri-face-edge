# CI implementation status

CI.0 was accepted at the [original audit commit](https://github.com/suraj-singh12/sentri-face-edge/commit/86f52124adf7adc13f1094cd71ce3951d8b38ac5). Follow the [campaign tracker](https://github.com/suraj-singh12/sentri-face-edge/issues/169) and [living scorecard](https://github.com/suraj-singh12/sentri-face-edge/blob/evidence/ci-efficiency/docs/ci-efficiency/CAMPAIGN-scorecard.md) for exact revisions, measured qualification and remaining decisions.

| Milestone | Disposition |
| --- | --- |
| CI.1 | Routing and retry evidence verified in [#170](https://github.com/suraj-singh12/sentri-face-edge/issues/170) and [#171](https://github.com/suraj-singh12/sentri-face-edge/pull/171). The audit's overlapping retry records were corrected in an additive evidence entry. |
| CI.2 | Full node-level native observation verified in [#172](https://github.com/suraj-singh12/sentri-face-edge/issues/172) and [#173](https://github.com/suraj-singh12/sentri-face-edge/pull/173). Smaller native lanes require representative matched evidence, skip disposition, and coverage proof. |
| CI.3 | Windows trust, build phases and artifact custody assessed in [#174](https://github.com/suraj-singh12/sentri-face-edge/issues/174). Dev uses fresh Windows qualification wherever required. Formal release and private distribution retain their separate approval path. |
| CI.4 | Effectiveness and private capacity evaluated in [#175](https://github.com/suraj-singh12/sentri-face-edge/issues/175). GitHub Actions remains the primary orchestrator. Sustaining the forecast private workload exceeds the recurring free compute allowance. |

The [machine-readable findings](https://github.com/suraj-singh12/sentri-face-edge/blob/evidence/ci-efficiency/docs/ci-efficiency/campaign-findings.json) and [private transition preflight](https://github.com/suraj-singh12/sentri-face-edge/blob/evidence/ci-efficiency/evidence/remediations/CI-007/2026-12-17/private-preflight.md) are on the independent evidence branch.

## Documentation routing · 19 December 2026

[PR #186](https://github.com/suraj-singh12/sentri-face-edge/pull/186) changed 16 Markdown files and ten images. The [original scope log](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50487202077/job/155781720662) selected full engineering and dual Windows scope. The old dev exception covered two paths. Root README alone also selected full engineering. Main and merge groups lacked a documentation route.

Local replay used PR head `19d72965960ba9df441149ba17916dbc53d6d9ec`, merge `74336847fa2d6206b7ca2962a8d46de266a29285` and tree `27875113ea2aa37e2818b58e6b88d1796b5a1a01`. Dev `ec0dd186d381d2fcf38b0b8ae96d8423c0b425a6` and main `1a4b7a16e06e5153a20e26884818c04d971cfc1d` share the baseline tree. The main replay used a local merge object with the same tested tree and main as first parent. For each base, the PR, landed push and merge group selected `docs`, `mode=none`, `formal=false` and `rehearsal=false`. These outputs skip all application jobs and allocate zero Windows and macOS runners.

Run `python -m pytest -q tests/test_ci_plan.py tests/test_ci_packaging_acceptance.py` for classification, committed modes, large diffs, labels, mixed changes, release cuts and fallback behavior. Record actual hosted jobs, revisions and remaining gates under [#169](https://github.com/suraj-singh12/sentri-face-edge/issues/169). Verify the implementation PR itself receives full engineering CI before checking a documentation-only revision.

After [#187](https://github.com/suraj-singh12/sentri-face-edge/pull/187) landed,
the [hosted documentation check](https://github.com/suraj-singh12/sentri-face-edge/pull/186/checks?check_run_id=155814396948)
classified all 26 changes against `ead28a6` as documentation. Only the Ubuntu
router ran. GitHub skipped the required Windows context, application tests and
packaging. Review of the main promotion added regression cases for Windows
filename restrictions and refreshed candidates based on newer main commits.

## Layer-based routing · 20 December 2026 (#208)

Owner-approved policy: documentation only retains the scope gate; UI-only runs
frontend/build/browser; backend-only runs the backend platform matrix; both
runs both. Release-coordinator-only changes run dedicated offline tests.
Formal release, protected build/installed/security inputs, explicit acceptance,
CI-policy changes and uncertain scope retain their existing qualification.

Prepared against dev `2c75ce7383e539ad48340a53df2e626d7b574d5e` (tree
`d1815741f234d857e2068af324312d4d74f4f1a2`). Local qualification:
`PYTHONPATH=src:. python -m pytest -q tests/test_ci_plan.py tests/test_ci_packaging_acceptance.py tests/test_ci_release_checkpoints.py tests/test_ci_native_shadow.py tests/test_ci_reuse.py`
passed 383 tests (pinned Markdown parser available in the local environment).
Workflow YAML and changed Markdown links/sections validated; diff whitespace
checks passed. New cases cover verified PR/push/merge-group routes, mixed
changes, protected inputs, unsafe paths and file modes, and workflow conditions.

PR #203 at `7e9f51c4c6bb21073aaf1c845614dabc2bd41d96` has four changed
paths. Direct replay of those paths selects `release-tooling`, `mode=none`,
`rehearsal=false`. Its exact hash-verified coordinator and test source passed
all eight offline unittest cases via the proposed job command. This is a
path-classification and source test replay, not a qualified merged tree;
one retrieved documentation blob did not match its advertised hash.
No hosted results or real deployment claimed. The policy PR itself must
receive full hosted qualification before owner integration; then observe
the first representative landed scopes without redundant build triggers.

### #210 corrective qualification

The first [hosted run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50615257271) at head `5cfa75c08f75724f51f8a4061964479587554d14` failed the same workflow-publication regression in all three backend jobs and installer acceptance: the new isolated coordinator job adds a fourth Python 3.12 setup, while the previous invariant expected three. The frontend, browser and scope jobs passed. Preserve that failure record.

Addressed the two review findings on the same PR: explicitly classify protected secure-file I/O, authentication, encrypted form drafts, backup/recovery, embedding-space compatibility, database integrity and storage-schema modules as dual acceptance; require the full engineering lane for non-document acceptance-labeled PRs independently of Windows producer deduplication. Confirmed separate main and differing-tree dev candidates retain independent installer handling. Updated the reporting invariant to recognize exactly the new offline job, while retaining publication and credential restrictions.

Reconstructed the original exact candidate tree `1fc160b74c78574fafad2cc6d645452617bf22bd` before edits. Local Linux Python 3.12 qualification with the runtime lock and Markdown parser:
`PYTHONPATH=src:. python -m pytest -q tests/test_ci_plan.py tests/test_ci_packaging_acceptance.py tests/test_ci_reporting.py tests/test_ci_release_checkpoints.py tests/test_ci_native_shadow.py tests/test_ci_reuse.py`.
497 passed. Initial local setup lacked runtime dependencies; installed them in an isolated target and reran successfully. A fresh hosted run is necessary because the policy and regressions changed; no prior failing job is treated as qualified. No production action.

### Release CLI rehearsal under explicit acceptance · #208

At `72e116a5a5b9bbd229c1bd10e9fcea4657fadbc3`, promoting engineering coverage to full removed the workflow's only signal for the [release rehearsal](https://github.com/suraj-singh12/sentri-face-edge/pull/210#discussion_r4992801887). The planner now records verified tooling scope in `release-cli` before applying labels. The scope step uses it to run release validation with synthetic destinations and the pipeline and checkpoint tests. The existing `rehearsal` flag controls Windows packaging separately.

Windows Python 3.12 reproduced the lost signal and passed the focused correction with both acceptance labels, matching and differing merge trees, dev synthetic fixtures and legacy orchestration. Run `python -m pytest -q tests/test_ci_reporting.py tests/test_ci_packaging_acceptance.py tests/test_ci_plan.py -k "reporting or acceptance or label or tooling or fixture or workflow"` with the source and test dependencies. 235 passed, one skipped, 232 deselected. The 497-test result above covers the earlier correction.

Record final candidate and landed tree identities and hosted run links on [#208](https://github.com/suraj-singh12/sentri-face-edge/issues/208). Observe the first organic examples of each narrow route and labeled tooling scope, including the standalone CLI step and installer producer selection. A full policy build alone cannot demonstrate those paths.
