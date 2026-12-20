# Issue #124 evidence: Skip for now guard in Review photos

Starting head `cc29518a2e09038d454a91af8946266ee944e98c`. The requirement-by-requirement record is
in [FOLLOWUP-EXECUTION-STATE.md](../../docs/historical/FOLLOWUP-EXECUTION-STATE.md) § Issue #124.

## Before and after

[`unfixed-vs-fixed.json`](unfixed-vs-fixed.json): on Face 1 of 3, two Skip clicks, New person and
the S and N keys were dispatched in one browser task, with the skip requests held.

| | Unfixed (`cc29518`) | Fixed |
| --- | --- | --- |
| Skip requests sent | 3 (answered 200, 400, 400) | 1 (200) |
| New person opened while the skip was pending | yes | no |
| New person still open after the skip completed | no (cleared by the late completion) | not opened |

## Regression tests

Frontend unit tests (`frontend/tests/issue124-decision-guard.test.mjs`, the controller boundary):
a second dispatch before render is refused; batches are independent; a stale completion or
`finally` cannot release or settle a newer operation; a decision is released only by a read that
started after it settled; only answered refusals count as definite failures.

Chromium tests (`tests/test_browser_operator_flows.py`, responses held and released explicitly).
"First candidate" is the first #124 commit before the independent review fixes.

| Test | Final | First candidate | Unfixed `cc29518` |
| --- | --- | --- | --- |
| `test_issue124_skip_refuses_conflicting_decisions_until_it_settles` | passed | passed | failed: New person opened during the pending skip |
| `test_issue124_refused_skip_keeps_the_face_and_can_be_retried` | passed | passed | passed (the old code already kept the face on a refusal) |
| `test_issue124_lost_skip_responses_are_read_back_before_deciding` | passed | passed | failed: no read-back after a lost answer |
| `test_issue124_saved_skip_with_a_failed_read_uses_the_existing_recovery` | passed | failed: faces could still be opened over the recovery state | failed: no recovery state after a failed read |
| `test_issue124_late_skip_completion_leaves_a_newer_face_and_batch_alone` | passed | failed: a late response during a batch switch read the old batch | failed: decisions stayed enabled during the pending skip |
| `test_issue124_read_back_never_reuses_a_read_started_before_the_skip_finished` | passed | failed: the read-back reused an earlier in-flight read | failed |

## Recording

[`SentriFace-Edge-Issue-124-Skip-Guard.mp4`](SentriFace-Edge-Issue-124-Skip-Guard.mp4), 0:44 with
12 chapters ([`VIDEO-CHAPTERS.md`](VIDEO-CHAPTERS.md)), recorded on the final build. Running
application only, synthetic data; r4 has no asynchronous state to compare. It shows the held
skip, the refused N and S keys, the success path, a lost request, a saved skip whose answer is
lost, and a failed read with Try again. Produced by [`record_issue124.py`](record_issue124.py).
