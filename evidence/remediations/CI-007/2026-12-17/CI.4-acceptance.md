# CI.4 verified effectiveness and permanent disposition

[PR #176](https://github.com/suraj-singh12/sentri-face-edge/pull/176) changed only the existing regular `docs/ci-efficiency/STATUS.md`. Independent review completed on `b20560a1900777a8d2e0963863afac7bc1863243`. The canonical PR checkout `108c81a1cd6080228f7f85d8557d51d918450668` and final dev `3c5f521664fdd1db2ffc3bba73785528b6564de8` each had tree `c62c252b68c0ed4f831d0c5e36ddbe0b69f78384`. Both scope jobs validated the document with the exact reviewed-documentation reason. The only assigned runner in each run was Linux scope. They produced no installer archive or QA upload because no source or packaging job applied. [Reviewed run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50009510454) · [Landed run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50009742673) · [Exact gate](ci4-reviewed-gate.json)

| Documentation change | Assigned Linux seconds | Windows seconds | macOS seconds | Elapsed seconds |
| --- | ---: | ---: | ---: | ---: |
| Hosted PR | 22 | 0 | 0 | 25 |
| Hosted landed dev | 28 | 0 | 0 | 31 |

The original policy at `d6123faa56532c9d4fd705302fc4bdc5e03f9907` routed the same change path as full/dual for PR and push in an exact source replay. This demonstrates the omitted OS lanes against the prior route and actual cheap qualification on both current events. There is no matched old hosted timing for this documentation change. Observed elapsed and compute gains for the whole source workload cannot be inferred from this pair. [Original-policy replay](ci4-baseline-replay.json) · [Reviewed route](ci4-reviewed-route.json) · [Landed route](ci4-landed-route.json)

## Campaign execution and total

Eleven workflow records, including three skipped label workflows, plus the typed attempt decisions account for **444.95 physical runner-minutes** (129.80 Linux, 276.27 Windows, 38.88 macOS). This includes 26.08 minutes of targeted requalification and 25.23 minutes from the superseded CI.2 revision. Four Windows engineering installers completed for the two reviewed full PRs and their two separate landed full runs. A fifth producer was cancelled before artifact production. Neither targeted retry built another installer. Campaign source workflow usage was **$6.278 if priced as standard private compute before allowance**. The public repository's standard hosted compute was eligible for $0. Account billing ledgers, external reviewer compute and any preexisting subscription are outside measurement. There was no provider procurement, source visibility change or admin mutation. [Raw timing](campaign-verified.json) · [By OS, workflow and job](campaign-verified-summary.json)

The forecast and official provider/approval observations are in [CI.4 effectiveness](CI.4-effectiveness.md). P1.5 #168 remained open at `7244b98973d64b5a52b6e0fd347ee0a4c153b9c5`. `main` stayed at `41198707d80dd9c66609b264a49402e012b10446`, and `release-3.0.0` stayed at `461759dbd62420e599a00ce7f2e028488594ec3f`. Publication authority and exact artifact recovery were preserved throughout.

## Outstanding conditions

The CI.4 assessment and status integration are verified. Issue #169 remains open. Native reductions need the CI.2 matched data and closed skip/coverage gaps. CI.3 trusted dev reuse requires effective owner-controlled merge protections and a bounded trust trial, while cross-run compiler reuse requires matched positive evidence and trusted cache policy. P1.5 installed/private distribution acceptance, effective private review/environment controls and a zero-spend/throughput decision remain owner-controlled.

A reviewed revert of the documents-only #176 restores the earlier status pointer. Revert #173 to remove the observer while continuing full native qualification, or #171 to restore earlier routing if there is a classifier issue. The retained Windows fresh route, first-failure evidence and formal publication recovery remain operational. [Owner preflight and rollback](private-preflight.md) · [Finding register](../../../../docs/ci-efficiency/campaign-findings.json)
