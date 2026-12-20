# #198 · Initial suggestion and mandatory human review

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
