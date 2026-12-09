# Final r4 UI corrections — execution checkpoint (Issue #122)

Read this first when resuming. Scope is the nine approved items in [#122](https://github.com/suraj-singh12/sentri-face-edge/issues/122), linked to #6 and implemented on PR #120. The accepted Stage A and Pass 2 record is `FINISHING-EXECUTION-STATE.md`; its master video and review ZIP (`qa-evidence/FINISHING-REVIEW.md`) are preserved and not re-recorded.

## Baseline (verified at kickoff)

- Branch `feature/issue-6-m8-integrated-acceptance`, local and remote head `b0d8b9e10dc2771800049a61743702e851ef994c`, tree `3c26f714cace7308bf363fbb2cdd517154cb0912`, clean working tree. PR #120 open, not merged. PR #121 open at `64ef1b7`, untouched.
- Frozen r4 `8bd4c8bcff903d5f40540825d64faa7582e4356a`, extracted locally and served unchanged on loopback.
- Owner inputs (evidence branch `evidence/issue-6-opus55-finishing` at `73a9acd`, `qa-evidence/operator-review/2026-12-09-final-corrections`): `fetch_models.py` fetched and verified (SHA-256 `1d0672a5…9e55` matches `SHA256SUMS.txt`; Git blob `c5c51cc`). `SentriFace-Final-UI-Corrections-Inputs.zip` returns HTTP 404 and the branch README says the binary upload is pending, so the four screenshots (SS1–SS4) are not available. Items A3–A6 follow the written descriptions; re-check the archive before publication.
- Models for A8 were fetched with the owner's script into `/projects/sandbox/_models` (outside the repository): `det_500m.onnx` 2,524,817 bytes and `w600k_r50.onnx` 174,383,860 bytes from the InsightFace v0.7 `buffalo_s.zip` / `buffalo_l.zip` releases.

## Ledger

| Item | Investigation | Implementation | Verification | Status |
| --- | --- | --- | --- | --- |
| A1 Person Connections graph | r4 `SF.views.pgraph`/`drawGraph`/`inspPerson`/`inspEdge` (world.js): radial portrait graph, weighted edges, dimming on selection, Inspector with person header and "Connections shown", connection view with evidence list. Product drew 172×114 cards with recognition and record text, a grid canvas, revision badge and hover-only details; clicking a person re-rooted the graph. | `PersonGraphView.jsx` rewritten on the same backend contract, layout util and camera: full-bleed canvas, circular portraits (root 40, others 30) with names underneath, initials fallback, grayscale dashed ring and lifecycle label for inactive people (not selectable, as in r4), Suspicious dot, edge width from `relationship_strength`, dashed edges between others when the backend supplies them, r4 zoom −/+/Fit, legend, All/Stronger only filter, Show in World, refresh. Inspector: person header and connections sorted by evidence; connection view with both portraits, evidence count, the profile's own evidence records (Events open the Event; note mentions quote the profile note only when unambiguous), first/last recorded, Open A/Open B, and "Show X's connections" to keep re-rooting. Double-click opens a profile through `graphNodeNavigation`. Narrow canvases fit to the people shown. | Paired captures 1440 light and dark, 390 compact; frontend 244/244 (graph source tests updated to the new markup); Chromium graph/profile/Find/World/merge/archive flows 24/24 (the no-clock graph test now checks the evidence row dates) | done |
| A2 Recent sightings Sighting Notes | The profile payload's `sightings` carry no note; the Overview row read a `notes` field that never arrived. The authoritative Sighting Notes are the recognition-detail notes the Event page already resolves through `_encounter_sighting_notes` (effective face assignment, then canonical identity). | Read-only `SQLiteIdentityStore.list_person_sighting_notes` reuses that helper for at most 3 Events (`RECENT_SIGHTING_NOTE_LIMIT`); `/api/person` adds `recent_sighting_notes` keyed by Event for the 3 Recent sightings rows only; the row shows the quoted note, clamped to two lines. No schema, storage or authority change. "See all" shows the sighting count as Photos does. | `test_issue122_recent_sighting_notes` 4 tests (own note only, no Event or profile note, correction moves the note, merge resolves to the survivor, bounded read); Python suite 1342 passed; paired capture of Karim Haddad matches r4 | done |
| A3 Empty Review Queue screen | The "Review Queue · 0 groups" list was QueueView's fallback branch. It appeared (1) for a moment after a reload or Continue, because the persisted batch ID was known before its groups and Events loaded (the review-edges recording shows it at 16.8 s right after the reload), and (2) whenever every face of the current Event was decided, below the Continue card. It also appeared briefly between Event phases. | Controller tracks the loaded batch and load failures; QueueView routes to: opening, failed-to-open with Try again, processing stopped with Dismiss, opening Event details, an r4 "Every face has a decision" state (decided faces, skipped faces with Review skipped now, Continue to Relations), the landing when nothing is left, and the group list only for batches saved before Event review (legacy). | `issue122-review-queue-states` 8 tests; probes after reload, Continue, regroup lost response and all-decided show no Review Queue; Chromium suites 117/117 | done |
| A4 Place Seen / Event alignment | | | | open |
| A5 World cluster Inspector | | | | open |
| A6 Supporting photograph references | | | | open |
| A7 Faces suggestion screen | | | | open |
| A8 Model admission and activation | | | | open |
| A9 Previously unseen states | | | | open |

## Next action

A5, then A6, A4, A7, A8, A9.
