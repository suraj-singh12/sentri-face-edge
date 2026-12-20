# Isolated Phase 2 validation · #197 and #198

## M0 · 20 December 2026

Work on `feature/phase2-197-198-validation` only. Parent and draft target
`feature/issue-177-empirical-calibration` at ec93a0000450244a4503c508d89dc893316d71fc
(open #195, base 1591852b0b72a3576ece02ec69e34350cd0793cd). Audited #177 including
the memory correction, #197, #198, PR review and N41. No competing validation branch
or follow-up PR found. Newer dev 2c75ce7383e539ad48340a53df2e626d7b574d5e
and evidence 55d6c0975bafbfc07585bea2f91f9d68fcfaf787 have separate work.
[Revision 2](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2)
verified 7/7. Retain its separate-process measurements and engine disposal.
No fresh authorized multi-session inventory or local baseline quartet supplied.
Existing MAPIR participants are ineligible for independent validation.

1. M1 trace engine, API, primary suggestion, browse, queue and finalization.
   Check neighboring scores, ties, distinct owners, duplicates and restart.
2. M2 decompose historical .90 and .80 at the same conservative policy.
   Check geometry and preprocessing with pinned weights and existing fictional r4
   inputs only. Stop after isolating confidence, without another photographic sweep.
3. M3 freeze a reproducible paired protocol, screening and reporting procedure.
   No fitting or final access without authority and independently held subjects.
4. M4 run focused Linux regressions and browser checks. Archive safe aggregates,
   decision table and offline report separately. Keep human confirmation, product
   settings, InsightFace and all release paths unchanged. Roll back by discarding
   the isolated experiment and disposable libraries.

Provisional goals awaiting owner decision are detection ≥99%, FNIR ≤5%,
one-sided 95% FPIR upper bound ≤0.1% and mandatory review. Commercial use
and redistribution remain on hold. No product instructions or README change.

## M1 · Which suggestion reaches the operator?

[Regression](../../tests/test_phase2_parity.py) · [Evaluator](../../qa-evidence/phase2/operating_points.py)
· [Engine](../../src/sentriface/engine.py) · [API](../../src/sentriface/api_server.py)
· [Check](../../frontend/src/views/RecognizeView.jsx) · [Queue](../../frontend/src/views/QueueView.jsx)

The expected app contract has two levels. `_search_unique_people` expands retrieval,
checks eligible current owners and ranks their maximum cosine. A second sample
from the winner cannot set the gap. `_decide` returns unknown below Likely,
ambiguous up to Strong, then strong. Separately, `_match_policy` marks each
candidate known from Possible, with duplicate precedence at ≥.9999. Check
requires both gates for the initial comparison. A secondary list can include
even very weak matches. Queue uses the known flag on group scores, which may
include drafts and exclusions. Neither screen applies the evaluator margin.
Default top-k is three, compared with five in the benchmark.

| Synthetic input (conservative unless marked) | Expected API tier | Check primary / Queue eligibility | Evaluator | Difference |
|---|---|---|---|---|
| No candidate | none | none / no | unscored | keep acquisition failures separate |
| .469, .10 | unknown | none / no | reject | secondary browse still available |
| .47, .10 | possible | none / yes | possible | Check is secondary only |
| .52, missing second | likely | yes / yes | defer | single-person gallery |
| .57, .57 | strong | yes / yes | defer | tied people |
| .72 and .71 same owner, other .70 | strong | yes / yes | defer | gap .02, not .01 |
| .60, computed gap just below .21 | strong | yes / yes | defer | research safeguard only |
| .60, gap exactly .21 or just above | strong | yes / yes | strong | same prompt |
| .9999, .91 | duplicate | yes / yes | defer | no duplicate bypass of research guard |
| 1.00, .50 | duplicate | yes / yes | duplicate | R2 evaluator used Strong |
| InsightFace .40 / .50 / .60, no second | possible / likely / strong | no / yes / yes respectively, all Queue eligible | same tiers | Check suppresses Possible |

The API and engine tests use adjacent binary floats on both sides of every
tier and the evaluator margin. Use the actual unrounded difference. The
Chromium test injects only ranked scores for the .469, .47, .52, tied .57
and .9999 cases. Other Check outcomes follow the same tested gates. Queue
eligibility is traced in source, without assuming identical group scores.
An extra test stages a close pair in encrypted SQLite, confirms the first or
chooses the second, or cancels. Only Complete Review creates an occurrence.
Reopening checks the selected person, status and sample count.

Keep the gap evaluator-only. It could suppress every suggestion in a
one-person gallery and conflict with duplicate review. An app change needs
owner direction on weak suggestions, duplicates and missing runners, plus
independent error and workload measurements. Preserve confirmation even for
duplicates. Correct only the research tier label after deferral, reject
repeated owners in benchmark ranks and split dispositions by role. R2 stays
immutable. The duplicate label correction does not change acceptance.
