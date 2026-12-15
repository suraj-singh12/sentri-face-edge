# M8 follow-up execution ledger (#115 integration, A10–A14, B1, B2)

Tracked by issue #123 on branch `feature/issue-6-m8-integrated-acceptance`
(PR #120), starting head `46c4cae826296e32894f6b3d48fa56e2dedb0ddb`. Design
authority: the frozen r4 prototype at `8bd4c8bc…`. Coverage inventory: the
reconstructed 92-group register in `qa-evidence/m8/operation-register.md`. The
original 152-operation register is unavailable and is not claimed.

Local test counts are focused runs on the commit named in the row. Broad suites
(all backend platforms, the full Chromium suite, Windows packaging) run in
hosted CI on the final head; see "Delivery" below.

| Requirement | Implementation | Commit | Verification | Evidence | Outstanding limitation |
|---|---|---|---|---|---|
| Stage 1: integrate #115 | `--no-ff` merge of `64ef1b7`. M8 admission, tokens and held directory carry #115 staging, no-clobber publication, read-back proof, anchors and owned-only deletion. Single lock order. Code kept on drive change. r4 UI carries recoverability, background check and Show recovery code. | `08c2c3f` | Focused backend 192 passed / 1 skipped; frontend 255/255; Chromium recovery flows 9 passed; new `test_selected_drive_proof_survives_device_change_and_drive_switch` (limits 1 and 3, restores into fresh installs) | `docs/ISSUE_115_EXECUTION.md` § Integration outcome | Native Windows qualification of the integrated tree is separate from hosted CI |
| CI finding: `\\server\share` admitted on POSIX | Integration regression. `configure()` refuses non-absolute, `..`, `\\` and `//` paths before admission, backup lock, settings or destination access. | `d64fee6`, `9885bcf` | Reproduced on `08c2c3f`, refused on `46c4cae`, `64ef1b7` and the fix. `test_recovery_rejects_network_share_before_access` runs from a temporary cwd, four path forms, asserts no access | `docs/ISSUE_115_EXECUTION.md` item 5 | None known |
| CI finding: macOS network mount | Outdated fixture. macOS firmlinks give `/private/var` a synthetic volume copied from the Data volume; the fixture now marks the backing store remote by identity with control assertions. Product refusal unchanged. | `9885bcf`, Windows correction (see next row) | `test_network_mounted_destination_is_rejected_before_access` (all platforms, native volume table) and new `test_macos_firmlinked_network_store_is_rejected_before_access` (simulated darwin on Linux; also runs on macOS) | `docs/ISSUE_115_EXECUTION.md` item 5 | Real macOS result depends on a hosted macOS runner |
| CI finding: simulated darwin test on Windows | Test-platform mismatch, not a product defect. Windows pathlib makes `/private/var` drive-less and not absolute, so `configure()` refused it before the simulated branch; the control assertion caught it. The simulation is POSIX-only, like the file's existing simulated-mount test. Product checks unchanged. | Windows correction commit | Run 48469645828: Windows 1 failed / 1,400 passed, only this test; Ubuntu and macOS passed it. Native Windows network refusal tests passed in that run | `docs/ISSUE_115_EXECUTION.md` item 6 | None known |
| A10 comparison sheet | r4 `.insp-grid`: 150 px 4:5 face, 340 px photo stage (250 px short, 215 px compact), 230 px facts, actions right, short reference ID, explicit focus return. | `e4d226c` | `test_profile_inspect_sheet_keeps_r4_proportions_and_keyboard_return`; full Chromium suite 120 passed on that commit | r4/product pairs at 1440×900, 1280×640, 390×844 and multi-face (review package `a10/`) | None known |
| A11 inline existing-person sighting | `ExistingSightingPanel` and `SightingNoteField` in Review photos and Check a photo; draft-backed note, mentions and quality; staged on Next face / Done; Browse Choose decides directly; New person form unchanged. | `1c41304` | `test_issue122_existing_person_sighting_is_inline_and_survives_reload_and_retry`, `test_issue122_check_photo_records_an_existing_sighting_inline`; review subset 43 passed | r4/product pair at 1440 (package `a11/`) | Deviation: the face strip marks a face decided after Next face, not on "This is …" |
| A12 safe model errors | `model_errors.py` stable codes and plain messages; `ModelBundleAlreadyPresent` returns `candidate_bundle`; routes use `_model_route_error`; sanitized detail only in activity event `model-setup-refused` (not in B2). | `c4ef85f` | `tests/test_issue122_model_errors.py` 16 passed (includes real-model cancel, reselect, Check again, activate); model suites 23 passed; frontend model-onboarding tests | Test output | Production model qualification is separate |
| A13 Use previous model files | Administrator row in System details → Face recognition using `/api/models/rollback/prepare` and `/execute`, r4 caution confirmation; stale, expired or failed results close the dialog with the reason. | `dd2cf31` | `test_issue122_use_previous_model_files_from_system_details`, `…_is_unavailable_without_an_earlier_pair` (fake runtime factory, runs on hosted CI) | Light 1440 and dark 390 captures (package `a13/`) | Real-model rollback on Windows is part of native qualification |
| A14 cluster Evidence and Event contributions | Read-only CLUSTER collections `EVIDENCE` (pair-key focus, newest first, total = `evidence_basis.evidence_count`) and `EVENTS` (distinct finalized CO_OBSERVED Events). Inspector tabs with backend counts. | `576676d`, review fixes | `tests/test_issue122_cluster_contributions.py` 11 passed; World backend 120 passed; `test_issue122_cluster_evidence_and_event_contributions_open_records_and_return` | r4 and product captures (package `a14/`) | Deviations: Event rows open the saved Event through the existing contextual return, not r4's in-drawer level; 25 rows per page, not r4's 6 |
| B1 temporary names | Schema v38 `temporary_name_allocations` (append-only, seeded baseline, no recycling); `GET /api/temporary-names/next`, `POST /api/temporary-names/reserve` with `expected_name` (409 `temporary_name_changed` with `proposed`); hook and r4 dialog in all creation paths; r4 no-photo form. | `055300c`, review fixes | `tests/test_issue122_temporary_names.py` 14 passed (concurrency, collisions, no recycling, v37 upgrade, restore); `test_issue122_temporary_names_in_the_no_photo_form`, `…_for_a_new_person_in_review_survives_reload_and_finalizes`; people subset 49 passed | r4/product pairs light 1440 and dark 390 (package `b1/`) | Reservation semantics: a confirmed reservation is bound to its request ID; an abandoned reservation leaves a gap, as approved |
| B2 diagnostic package | `diagnostics.py`, ten collectors with per-collector byte/row/time budgets (about 62 MB plus 4 MB reserve), size checked before compression and again on the archive, newest first with Today/Yesterday/Earlier, START-HERE, manifest, SHA-256 sums, read-only, timeout gives NOT_RUN. | `043ef6a`, `5cf98bb` (truncation statement), review fixes | `tests/test_issue122_diagnostics.py` 9 passed; `test_support_package` 2 passed; synthetic measurement below | `qa-evidence/issue-122-followup/b2-measurement.json`; START-HERE capture (package `b2/`) | Measured on synthetic data only; real Windows library sizes are not measured |

## B2 measurement (synthetic fixture)

`scripts/b2_diagnostics_measure.py` built 96,333,727 bytes of encrypted logs
(7 files, 315,000 records), 30,000 journal rows and 25,000 audit rows, then
exported through the product code path.

- Archive: 3,459,016 bytes, strictly below 100,000,000. Uncompressed:
  43,873,787 bytes. Export time: 7.7 s. Measured on the final product code
  after the review fixes below.
- Logs: 200,000 records exported newest first, from 2026-12-10T07:00:00Z back
  to 2026-12-01T09:40:04Z (the fixture writes records relative to the
  measurement time); the row cap is stated as truncation.
- Checksums verified; no secret names, account name or data-directory path in
  the archive.
- Statuses: environment, history-world, models and performance PASSED.
  Database and journal FAILED: the fixture inserts journal rows directly, one
  in 500 marked failed, so the journal collector and the P11-JOURNAL-001
  invariant report them. Storage, security and logs PARTIAL. Backups-recovery
  NOT_RUN because the fixture has no proven backup.
- The integrity check listed its first 2,000 findings. A review of the first
  measurement found that this cap was recorded only inside the database facts;
  the database collector now marks itself truncated and START-HERE states it
  (`test_capped_integrity_findings_are_stated_as_truncated`).

## Independent review of the follow-up

Devin Review skipped head `31c5e8b` ("diff exceeds the size limit"), and its
earlier findings on this PR are all resolved. An independent behavioural review
of the product diff `08c2c3f..10cf2c1` (excluding generated assets) reported
five findings. All five were confirmed. They are fixed in one commit together
with a related sixth found while checking the first. Each fix has a regression
test that fails without it.

| Finding | Severity | Fix | Regression |
|---|---|---|---|
| Editing a staged `Somebody N` draft (Change → Edit face decision) asked for and reserved the next number, renaming the draft | Medium | The edit sheet passes the draft's confirmed name to the hook; an unchanged or blank name keeps it | `test_issue122_temporary_name_for_a_new_person_in_review_survives_reload_and_finalizes` now edits the staged draft's Rank and asserts the same name and one allocation |
| `POST /api/temporary-names/reserve` allocated without `expected_name` | Low | `expected_name` is required (refused before allocation) | `test_api_reserve_requires_the_confirmed_name` |
| A reloaded draft's dialog previewed the next number before the server returned the draft's own reservation | Low (found while checking the first finding) | `GET /api/temporary-names/next?request_id=` previews the request's existing reservation, read-only | `test_a_request_previews_its_own_reservation_without_allocating` |
| A collector that set PARTIAL hid a FAILED check from its subsystem status | Low | A FAILED check always sets the subsystem to FAILED | `test_a_failed_check_sets_its_subsystem_status_even_when_partial` |
| The P11 checker kept running after the export stopped waiting | Low | A SQLite progress handler interrupts the abandoned checker; its late report is discarded | `test_an_abandoned_integrity_check_is_interrupted_and_not_claimed` |
| Cluster Evidence and Events included listed below-threshold pairs, so totals could exceed the evidence basis | Low (no current screen sends that request) | Only cluster-forming relationships contribute, as in `_world_clusters` | `test_listed_below_threshold_pairs_are_not_cluster_evidence` |

The review also stated that a sighting note is lost on reload before Next
face. That is not the case: the follow-up draft is persisted, and
`test_issue122_existing_person_sighting_is_inline_and_survives_reload_and_retry`
reloads before Next face and finds the note and mention.

## Finding outside #123 (fixed under #124)

In Review photos, **Skip for now** left the decision buttons enabled during
its round trip (about 0.7 s on the recording host). A New person form opened in
that window closed when the skip completed, because the skip cleared the
pending decision. `queueSkipGroup` predated #123 (#59 and earlier) and was
not changed by #123; the #123 recorder waited for the next face before
deciding. The owner opened #124 for it; see "Issue #124" below.

## Delivery

| Item | State |
|---|---|
| Docs | `FEATURES_BY_TAB.md`, `UI_UX_DESIGN.md`, `DOMAIN_MODEL.md` (v38, A14 contract), `ISSUE_115_EXECUTION.md` (CI findings) and schema mentions updated |
| Last application commit | `e3331e6` (B2 summary wording). The review fixes are in `9e48708` |
| Hosted CI, `31c5e8b` | [CI run 48469645828](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/48469645828) and [validation run 48469645696](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/48469645696): Windows backend 1 failed / 1,400 passed (the simulated darwin test above), so both Windows installer jobs stopped at their backend stage. All other jobs passed |
| Hosted CI, `9e48708` | [CI run 48492134374](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/48492134374): frontend, lint and Chromium browser suite, backend on Ubuntu, macOS (runner acquired) and Windows, packaging scope `dual`, and `windows-package` with both variants all passed. [Validation run 48492134253](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/48492134253) (`validate`) passed |
| Hosted CI, final head | Runs on the head that removes the package; its results are in the PR #120 update. It differs from `9e48708` only by `e3331e6`, the recording tools and evidence |
| Video | 27:36, 260 chapters, 26 groups, all recorded on `bd84e68` (application code of `e3331e6`); frozen r4 left, product right |
| Coverage | 87 of the 92 reconstructed register rows have chapters; the 5 without are native-only checks (Ctrl+Space, installer lifecycle, screen reader), Event deletion boundaries verified by tests, and the approved split/merge deferral |
| Review package | `qa-evidence/FOLLOWUP-123-REVIEW.md`: 79,986,883 bytes, SHA-256 `a220f4d73e7e185aed0f5ca0bedb1c1b3909116ac3c1669c2d2560fb8498fc44`, committed at `d16120c` |
| Separate gates | Native Windows qualification of this tree, production model and entitlement qualification, and physical removable-media behaviour |

## Issue #124: Skip for now guard

Starting head `cc29518a2e09038d454a91af8946266ee944e98c` (tree `66b89739`). Two
frontend commits on this branch (the fix and its review fixes); no backend,
schema or design change. Evidence:
`qa-evidence/issue-124/`.

**Cause.** `queueSkipGroup` awaited `POST /api/queue-skip` and then
`loadQueueGroups` with no guard, then cleared whatever face was selected.
Before the next render, a second click, the S key or New person reached their
handlers. On the unfixed build one burst (two clicks, New person, S and N in one
task) sent three skip requests (200, 400, 400) and opened New person, which the
late completion then closed. A late completion could also clear a face the
operator had moved to, and its `loadQueueGroups(<old batch>)` reopened the old
batch over a newly opened one.

| Requirement | Implementation | Verification |
|---|---|---|
| A. Immediate guard | `frontend/src/queueDecisionGuard.js`: one operation per batch, taken synchronously in `queueSkipGroup` before the request. Every conflicting handler checks it (`queueNewPerson`, `queueAcceptExisting`, `queueDiscard`, `discardQueueGroup`, `queueRejectSuggestedMatch`, `queueResumeSkipped`, `confirmQueueFollowup`, `editQueueFace`, face toggles) | Burst test: two clicks, New person, S and N dispatched in the same task while the buttons are still enabled in the DOM send one request and open nothing |
| B. Conflicting decisions blocked, navigation kept | Skip shows Mantine `loading`; New person, Browse People, Discard, Not this person, Change, Decide now, Review skipped now, Continue to Relations, Event details, grouping and More are disabled for that batch. Face strip, Batches, other tabs and other batches stay available. The next face does not auto-open from an out-of-date list | Browser tests assert `disabled` and `data-loading`, a real N/S keypress after render, enabled strip and Batches |
| C. Ownership | Each operation records batch, Event review, group and an ID. Only the current owner releases it or changes the screen; a completion leaves only the face it skipped, in its own batch; a response for a batch that is no longer open changes nothing and reads nothing | Unit tests for per-batch ownership and a stale `finally` after a newer operation; browser test moves to face 3, opens a second batch and skips there before the first batch's response, then switches batches with the switch still loading when a late response arrives |
| D. Success | Review applied, batch read back through `loadQueueGroups`; the first successful read that started after the request settles the operation and opens the next face | Burst and navigation tests |
| E. Definite refusal | Only answered refusals (`invalid_input`, `data_conflict`, `engine_busy`, 401/403) count. Nothing is changed, the existing error toast shows, Skip is available again | 400 refusal test: same face and selection, retry succeeds |
| F. Lost answer, failed read | No answer, timeouts and other server errors read the batch back before release; a failed read clears only the skipped face so the existing **This batch could not be opened · Try again** state shows, and the guard holds until a later read succeeds. The request is never repeated automatically | Aborted-before-server test (face kept, caution toast, one request), saved-then-aborted test (advances once), saved-then-read-failure test (recovery state, no decision or face can be opened, Try again opens the next face), and a test where the read-back must not reuse a read that started before the skip finished |
| G. Preserved behaviour | Skip/defer/resume semantics, notes, mentions, temporary-name reservations, draft restoration, permissions and finalization unchanged. Skip never runs while a face form is open | Burst test opens New person after the skip and keeps its `Somebody 1` placeholder and Rank through network idle; both Chromium files (`test_browser_smoke.py`, `test_browser_operator_flows.py`) 132 passed locally on the first candidate; on the final tree a Review photos subset of both files (55 tests, including the six #124 tests) passed |

**Independent review of the first candidate** (`eaca088`, not pushed). Six
findings; the three medium ones and one low one are fixed in the following
commit, each with a browser regression that fails on `eaca088`:

| Finding | Fix |
|---|---|
| A late response during a batch switch counted as current, because `queueSessionIdRef` is reset by every render until the new batch loads; its read-back reopened the old batch | `openingSessionRef` records the batch being opened at every switch; ownership and face clearing use it |
| After a failed read-back, the photo and strip could open a face from the out-of-date list over the recovery state, leaving locked controls and no Try again | The recovery state stays in front while that decision waits; the photo and strip are disabled |
| The read-back could reuse a deduplicated GET that started before the skip finished | Reads of a batch whose decision waits for a read-back bypass the in-flight GET cache |
| Some controls stayed enabled but did nothing (group Select all/Clear, the older list's Discard and Review skipped now) | Disabled while the decision is pending |

Not changed: `invalid_input` is still treated as a refusal before any write.
That is the server's contract for `/api/queue-skip` (its `ValueError`s are
raised before `mark_init_group_status`). E requires the face to stay as it was,
so a stale-state refusal shows its message rather than reloading. When an
uncertain skip of the last pending group is read back, the server has already
brought the skipped groups back. The read finds the face still pending and says
so, which is accurate, but it does not mention the groups that came back.

Local checks on the final tree: frontend unit tests 262/262 (5 new), lint 0
errors, build reproducible; the six #124 Chromium tests pass, five of them fail
on the unfixed application (`qa-evidence/issue-124/README.md`). Hosted CI on the
#124 head is reported in the #124 and PR #120 comments.

## A15 and A16: final operator corrections

Recorded under #123 after the owner's whole-application video review. Starting
head `7b30210c1c92e56fb7225b1a59a55f9cc1258ba4` (tree `c013ea16`). One frontend
commit; no backend, schema, security, licensing, storage, backup, recovery or
performance change. Evidence: `qa-evidence/issue-122-followup/a15-a16/`.

| Item | Change | Verification | Evidence |
|---|---|---|---|
| A15 About & support captions | `AboutSupportPanel.jsx`: the email caption is r4's "Email is the only part of support that leaves this computer, and only when you send it." and the Diagnostic report caption is r4's "Version, settings and recent errors. No photos, faces, names or database contents." The email address, Copy email, Copy report, Save support file…, the Technician/Administrator permission and the B2 package are unchanged | `frontend/tests/a15-a16-r4-rows.test.mjs`; Chromium captions equal r4's text at 1440 and 390, light and dark | `A15-about-support-pair-1440.png`, `measurements.json` |
| A16 Review photos Options row | `QueueView.jsx` and `identify.css`: r4's row anatomy. Title "Prefer good-quality photos for recognition" and r4's caption on the left; a 34 × 20 switch with a 16 px thumb on the right. Name and description reach the switch through `aria-labelledby`/`aria-describedby`. The checked state, change handler, persistence and the off warning are unchanged | Rendered test (text before the switch, labelling, warning); `test_a16_review_photos_quality_switch_sits_right_of_its_text_and_still_works` (position, size, Space and a click toggle it, reload keeps the choice); both fail on `7b30210`. Chromium measurements match r4 at 1440 and 390, light and dark: 10 × 14 px padding, 12 px gap, 14/20 title, 12/16 caption, text 14 px from the left, switch 14 px from the right, no clipping or page overflow | `A16-review-photos-options-pair-1440.png`, `measurements.json` |

The Safety Copy selector keeps its approved difference from r4's folder browser
([#6 decision](https://github.com/suraj-singh12/sentri-face-edge/issues/6#issuecomment-7474994966)).
PR #128 (`fix/issue-127-performance`) was not modified.

Local checks: frontend unit tests 264/264, lint 0 errors, build reproducible;
Chromium: the browser smoke file and the A16, Settings and Review photos
landing tests (26) passed. Hosted CI on the resulting head is reported in the
PR #120 and #123 comments.
