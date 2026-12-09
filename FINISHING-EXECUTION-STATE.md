# Issue #6 finishing — Stage A corrections and bounded Pass 2

Durable checkpoint for the owner's Opus 5.5 finishing assignment (`qa-evidence/operator-review/SentriFace-Opus55-Finishing-Prompt.md` on the reference-only `evidence/issue-6-opus55-finishing` branch, commit `9c4ed1150a070656d2e349a6c490c6644bb3e978`). Read this file first when resuming. It supersedes the interim statements in `PASS1-EXECUTION-STATE.md`; that file is retained as Pass 1 history.

## Baseline verified at kickoff (8 Dec 2026)

- Branch `feature/issue-6-m8-integrated-acceptance`, PR #120 open, head `9cbaa75043a27ef01e371de87c5c69f9dcd44b56`, full tree `2349da609fcc3a5ee09db3339f0b258b7dc4d1f0`. Integration base `v2-hardening-followups` at `e7d22d2207ec77ae4c2efce9fcf82df0c949f6ad`. PR label `release-validation` is applied.
- PR #121 (`feature/issue-115-proof-gated-backup-retention`) head `64ef1b74d2f732b831dbcecaa845aefb8810a003`, open, read-only for this task.
- Frozen r4 `8bd4c8bcff903d5f40540825d64faa7582e4356a` extracted locally and served unchanged on loopback for comparison.
- Pass 1 review ZIP fetched from `c031408`; SHA-256 `9db172a3d4fd85fe529800b4f4cc0b41074c381f38250f0a4a4833c6c4278f6e` matched. Its recorder and fixture are identical to `scripts/m8_*`.
- **Screenshot bundle unavailable.** `SentriFace-Opus55-Handoff.zip` (expected SHA-256 `0cdb4b15…a034`) returns HTTP 404. The evidence branch README states the binary upload is pending. The SS01–SS35 dispositions in this record are derived from the written assignment, frozen r4 and reproduction of the running application. The 35 owner images have not been inspected.

## Working method

- Local workbench runs frozen r4 and a disposable development server in one process with the in-memory test keyring and the 44-person synthetic r4 fixture (`scripts/m8_acceptance_fixture.py`). Paired 1440×900 captures are compared before each change.
- Generated assets come only from `npm --prefix frontend run build`.

## Stage A ledger

Columns: finding → r4 reference/state → implementation → focused verification → master-video timestamps (`SentriFace-Edge-Finishing-Master.mp4`) → status.

| ID | r4 reference | Implementation | Verification | Video | Status |
| --- | --- | --- | --- | --- | --- |
| SS01 | `library.js` participant/relationship rows (`pchip`, `.conn`), `mentionLine` | Neutral `PersonChip`/`PersonFace` for Event People rows, Seen together pairs and note mentions (Event and profile). Profile Connections and Closest connections rows use 600-weight names with inline neutral tags. World inspector rows: single inline evidence count, last-recorded caption. | Paired captures of Event detail, profile Overview/Connections, World Connections person inspector; frontend 236/236 | 16:10, 16:27, 16:34, 14:33 | implemented, recorded |
| SS02 | `identify.js` `lowChoice` | `ConfirmDialog` `choice` tone with two equal actions: “Keep as proof only” / “Also use for recognition”, both explained. | Browser low-quality flows updated and passing | 09:25, 09:32 | implemented, recorded |
| SS03 | `settings.js` `panes.activity` | Plain-language rows (`utils/activityLog.js`), summary bar, filters, row detail dialog with Technical details disclosure; detached Log Summary removed; raw JSONL export kept. | Paired Settings › Activity log captures; m7 settings tests | 17:41, 03:08, 13:38 | implemented, recorded |
| SS04 | `library.js` Events list `.search` | Enter applies search, Search button removed, selects/dates apply immediately, neutral Clear, icon cover fallback. | Events browser flows; paired Events capture | 16:04 | implemented, recorded |
| SS05 | `settings.js` `panes.backups` | r4 status line, Create/Automatic/Import rows, catalog actions in a “…” menu (Export, Restore, Copy reference, Delete). | p12 restore tests, browser restore via menu | 02:33, 17:30, 00:37 | implemented, recorded |
| SS06 | `settings.js` `SF.gates.license` | Activation-required composition inside the restricted Settings shell (no startup gate, per existing contract). | survey4 license states (required/invalid/activated/expired) with test-only authority | 06:09, 06:15 | implemented, recorded |
| SS07 | `settings.js` `ownerGate`, `pwForm`, `steps` | `AdmissionGate` with setup steps and the real password rule (12–256 characters, differs from account name). | Paired gate captures; smoke sign-up flows | 00:00, 01:36 | implemented, recorded |
| SS08 | `settings.js` `pickFolder` | Drive picker limited to server-listed drives and the managed `SentriFace Backup` folder; no typed or network paths; truthful “checks the drive again when you save”. | survey3 synthetic drive; browser Safety Copy flows | 01:47, 01:52, 01:57, 01:05 | implemented, recorded |
| SS09 | `settings.js` recovery-code sheet | `RecoveryCodeDialog` r4 sheet. | Paired capture | 02:04 | implemented, recorded |
| SS10 | `settings.js` `panes.technical` Safety copy | Compact Safety copy facts with truthful recoverability. | Paired System details capture | 02:59, 02:09 | implemented, recorded |
| SS11 | `identify.js` `stFaces` | IDENTITIES phase auto-opens the next pending group; footer “Back to review queue” removed; skipped faces return when nothing else is pending. | Smoke review flow updated and passing | 07:45, 08:12, 07:03 | implemented, recorded |
| SS12 | `identify.js` Recently finished | r4 rows: check icon, neutral title, location · finish date caption, chevron; accessible name = occasion. | Paired Review landing capture | 15:56 | implemented, recorded |
| SS13 | `identify.js` `stPhotos` | r4 `sf-seg` switch with How many inline; sr-only label kept; “Suggest from N subfolders”. Regression introduced by Pass 1 `830e6f0`. | Smoke folder upload test | 07:33, 07:28 | implemented, recorded |
| SS14 | `library.js` merge sheet | “Merge with another person”: search plus candidate listbox, compare figures, provenance note, caution “Review merge”/“Merge people”. Survivor/field decisions and safeguards unchanged. | Browser merge flows updated and passing | 12:22, 12:27 | implemented, recorded |
| SS15 | `library.js` correction relations | Segmented Include/Exclude switch per pair (`role=group`, `aria-pressed`); undecided pairs stay undecided with a “Choose” tag. | Browser relation correction flow | 12:39, 08:58 | implemented, recorded |
| SS16 | `settings.js` delete-copy `confirm()` | r4 confirm anatomy, exact `DELETE` retained, danger action. | Browser delete-backup flow | 12:52 | implemented, recorded |
| SS17 | `library.js` profile History | Card view removed; filtered list retained. | `issue36-followups` regression test | 10:05, 11:10 | implemented, recorded |
| SS18 | `library.js` archive `confirm()` | r4 wording and caution action (no orange). | Browser archive flows | 10:10 | implemented, recorded |
| SS19 | `library.js` Reference photos sheet | One modal: “In use (n of 4)”, Retire/Use again, Retired (n). | `recognition-references` tests; survey6 | 11:21 | implemented, recorded |
| SS20 | `library.js` add reference sheet | Add view “Add a reference photo”, “Choose cropped image…”, “Back to reference photos”. | survey6 paired captures | 11:26 | implemented, recorded |
| SS21 | `library.js` add reference selected | “Choose a different image…” (cancels then prepares), “Cancel upload”, “Confirm Reference Only”. | survey6; browser reference flows | 11:32 | implemented, recorded |
| SS22 | `library.js` populated Reference photos | Populated list with quality and eligibility facts preserved. | survey6 paired captures | 11:38, 11:44, 11:50 | implemented, recorded |
| SS23 | as SS12 | Same Recently finished rows in the second state. | Paired capture | 15:56 | implemented, recorded |
| SS24 | `identify.js` steps vs content | Event form shown directly in the EVENT phase (controller seeds the draft); exits via nav. Regression from M3 `3277d34`. | Smoke Event step | 07:39, 08:27 | implemented, recorded |
| SS25 | `identify.js` Review photos landing | Return to landing only when the server no longer lists the session and nothing remains. | Browser review dead-end tests | 15:56 | implemented, recorded |
| SS26 | `identify.js` `eventForm` Date/Time | Date/Time segmented row (`useId`), `cancelLabel` prop. | `issue56-event-times` | 06:58, 07:56 | implemented, recorded |
| SS27 | `settings.js` `panes.accounts` | Accounts table, role checkboxes (role unions kept), actions menu, inline success notice (no toast obstruction), neutral “Must choose a password”. | Browser account flows updated | 03:53, 17:56, 02:42 | implemented, recorded |
| SS28 | as SS05 | Backups empty/loading/populated states (`backupsLoaded`). | Paired captures | 02:33, 00:37 | implemented, recorded |
| SS29 | `settings.js` `restoreFlow` 1 | Restore step 1 on r4 confirm anatomy. | p12 tests; browser restore | 00:42 | implemented, recorded |
| SS30 | `settings.js` `restoreFlow` 2 | Step 2 with exact `RESTORE` (lowercase rejected). | Browser restore negative case | 00:48, 00:54 | implemented, recorded |
| SS31 | as SS27 | Administrator and Viewer views of Accounts. | Role-scope browser tests | 04:49, 04:59, 17:56 | implemented, recorded |
| SS32 | `settings.js` `panes.licence` | Real activated state verified with a test-only Ed25519 authority; no prototype values copied. | survey4 | 06:20 | implemented, recorded |
| SS33 | `settings.js` `panes.technical` | System details rows on r4 key/value anatomy. | Paired capture | 02:59 | implemented, recorded |
| SS34 | `settings.js` `panes.about` | Support rows; implemented shortcuts incl. Ctrl+Space. | `issue59-wording`, m7 settings tests | 03:17 | implemented, recorded |
| SS35 | `world.js` clusters | Wide cluster cards (`minmax(300px,1fr)`), counts, 28px portraits, “+N more”, evidence basis, “Connected by evidence. Not an affiliation.”; inspector metrics inline; sentence-case labels. | `world.test`; paired World captures | 14:28, 14:33 | implemented, recorded |

## Stage A verification (local, 8 Dec 2026)

- Frontend contract suite (`npm run test:ci`): 236/236 passing. ESLint: 0 errors (warnings are report-only, as in CI).
- Python suite (`pytest -q`): 1338 passed, 179 skipped (browser and platform-gated tests skip without their flags).
- Chromium browser suites (`SENTRIFACE_BROWSER_SMOKE=1 pytest tests/test_browser_smoke.py tests/test_browser_operator_flows.py`): 117/117 passing in 959 s. These cover the inherited requirements: notifications (read, dismiss, focus), lock with server-side session revocation, forced password change and expired-session gates, Find with `Ctrl+Space`, pagination, Viewer/Operator/Custodian/Technician and combined-role scopes, Administrator-only restricted Safety Copy, exact `DELETE`/`RESTORE` with lowercase `restore` rejected.
- Visual sweep: paired r4/app captures at 1440×900 (light), 390×844 (light and dark) and 320×700; app-only dialog reachability at 500×352 (light) and 390×320 (dark) for Find, New account, Activity detail, Merge, Archive, Reference photos, Edit person and the three Event corrections. Every dialog keeps its final action reachable.
- Fixes made during the sweep: profile note clamps to three lines with a measured “Read full note” toggle; compact profile toolbar keeps Back, Edit and More on one line; Accounts “New account” no longer wraps; relation rows reuse the Event face crop so archived participants keep their portrait; World inspector metrics read as one inline count; People statistics use sentence case.

## Regressions traced in Git

- SS13 (How many on its own row): introduced by Pass 1 commit `830e6f0`.
- SS24 (Event step gated behind an extra action): introduced by M3 commit `3277d34`.

## Observation (not changed)

- The profile Connections list can show one person twice when a co-observation and a note mention are separate relationships. This is the backend relationship projection, which Stage A does not change.

## Stage A commit

- Local commit `d3d45e3b15a3320010d9d5b14b4a0a0526812599`, tree `9497b6d7473e6dce19a92782dccb4ac0c8104e89` (parent `9cbaa75`). Not yet pushed.

## Pass 2 (bounded polish, separate commit)

Whole-product inventory against r4 at 1440×900 light/dark and compact widths. Minor refinements only:

- Event page: Attach Media is a neutral toolbar button with an icon; the context line has its icon; the Correct menu and dialogs use r4 wording (“Event details…”, “Who is in it…”, “Relationships…”; “Correct Event details”, “Correct who is in this Event”, “Correct relationships in this Event”) with truthful sub-lines.
- Events list: archived participants keep their portrait in row avatars.
- Profile header: priority tag (Important/Suspicious, from the stored importance) and lifecycle tag sit beside the name, as in r4. Previously the profile never showed the priority because the profile record has no summary presentation.
- Toasts: r4 toast anatomy (surface card, hairline border, 3px tone edge, 13px copy).
- Acceptance fixture: Events carry their r4 context (Public / group, Ordinary / small) so comparisons show the same tags.
- Verification: frontend 236/236; focused Chromium run of the affected flows 18/18 (Event corrections, toasts, archive/restore, Event returns, Events search).

Second Pass 2 batch (found while recording the comparison):

- Focus: dialogs opened from row menus (backup actions, account actions, profile Reference photos) return focus to the menu button on Cancel or Escape. Before, focus fell to the page body because the menu item had already been removed. Shared helper `utils/menuFocus.js`.
- Activity log: entries without a plain-language summary show their short sanitized values, so paged rows stay distinguishable.
- Profile Connections: one row per connected person with combined evidence (for example “Seen together 2 times · Mentioned in a note”), matching r4 and World. The count, Closest connections and the “Why are they connected?” dialog use the merged rows; the dialog lists every evidence source. This removes the duplicate-person observation recorded in Stage A.
- Acceptance fixture: r4 member notes are seeded as Sighting Notes (the review form always sends the sighting detail), so Event People rows show them as in r4.
- Recorder: OpenCV caption bar instead of FFmpeg drawtext; selectors updated; new `finishing` group for SS states and unique dialogs.
- Verification: frontend 236/236; focused Chromium runs 23/23 and 33/33 (connections, backups, restore, accounts, activity, roles, People, notes, Settings, Safety Copy, license, integrity).

Third Pass 2 batch:

- Profile Edit details and Edit notes are centered r4 sheets instead of side drawers; Edit details lists Name first, explains the Suspicious tag and calls the free labels “Labels (optional)”.
- Profile photo viewer: its toolbar buttons keep the dark viewer styling (the shell's light default-button surface had made them white-on-white).
- Acceptance fixture: r4 tags map to the product's importance values (watch → Suspicious), so Edit details shows the stored tag.
- Verification: frontend 236/236; focused Chromium run of edit, note and viewer flows 10/10.

Known limitation (not changed): r4 shows each person’s sighting note under Recent sightings on the profile. The product’s sighting payload has no per-person note field, so the note is shown on the Event page only. Adding it needs a payload change outside Pass 2’s minor scope.

## Master comparison recording

- Recorded production source `8af969a` (tree `2d7efc598634f1bda3bdab7548182bd24cca6809`) for 19 groups. The `management` group (Add Person, merge, Event corrections, backup deletion) was re-recorded at `175446e` after the merge-dialog fix below; `175446e` differs from `8af969a` only in `frontend/src/views/PeopleView.jsx`, `frontend/src/people.css` and the regenerated `ui_static`.
- 20 paired groups recorded in Chromium at 1440×900 (dwell 1.2) with `scripts/m8_record_acceptance.py`, frozen r4 left and the running application right, then joined losslessly by `scripts/m8_finishing_master.py` into `SentriFace-Edge-Finishing-Master.mp4`: 18:07, 179 chapters, H.264 2896×956 at 12 fps.
- Indexes: `MASTER-CHAPTERS.md` (every chapter with its master timestamp), `SS-DISPOSITIONS.md` (SS01–SS35 with timestamps and a paired PNG per finding taken from the master), `OPERATION-COVERAGE.md` (87 of the 92 reconstructed operation groups mapped; the five unmapped are native Ctrl+Space, Event deletion, installer/tray, screen-reader audio and the deferred Encounter split/merge).
- Reference-side limits: the prototype cannot reach a few states (for example its Event step refuses to continue without typed details), so those chapters show the product state beside the nearest r4 state. The development detector produces synthetic face boxes.

## Final local verification (exact revision `8af969a` product, before publication)

- Frontend `npm run test:ci` 236/236; build reproduces the committed `ui_static` (empty diff); ESLint 0 errors.
- Python `pytest -q` 1338 passed, 179 skipped.
- Chromium browser suites 117/117 (941 s).

## Hosted CI finding and fix

- First push `ac2ef8c` (PR #120 run 48210436470): every job passed except `lint-and-browser-smoke`, where `test_newly_merged_card_opens_the_survivor_and_explains_the_alias[light|dark]` failed at 900×700. The Merge with another person actions sat inside the scrolling content, which was 12 px taller than the dialog, so the hosted runner's fonts left the button centres clipped. Locally the centres were still visible, which is why the local 117/117 run passed.
- Fix `175446e`: the actions sit below the scrolling area and the consequences note scrolls into view after Review merge. Local merge tests 2/2; frontend 236/236.
- The superseded first review ZIP at `5445d86` (SHA-256 `7858c0c0…0a91`) predates this fix and is replaced by the archive below.

- Second push `c4d0b0e` (run 48215475666): the 900×700 assertions passed; the same test then measured the consequences note at 90% inside a 320×220 window (`to_be_in_viewport(ratio=1)`). Locally the note box was 146 px in a 130 px scroll area, but its text still fitted with the narrower local fonts, so the local run passed. Fix `6cf4d57`: lighter header, body padding and note text at heights or widths up to 500 px (note 112 px in a 154 px area). Local merge and compact browser tests 16/16; frontend 236/236. This change does not affect the 1440×900 recordings, so the published archive stays valid; the in-tree index records it.

## Publication

- Review ZIP committed at `c232bfccc8e8e7713a10442358393e82db493a3e` (`qa-evidence/finishing-bundles/SentriFace-Edge-Finishing-Review.zip`) and removed from the tree in the following commit; index in `qa-evidence/FINISHING-REVIEW.md`. SHA-256 `a695fb109c467ac70f5c683b70617255866b35e041e4c2128e4924c6a643d27b`, 79,982,409 bytes, 155 checksummed files. Master video 18:03, 179 chapters.

## Next action

Monitor PR #120 CI on the final head (required checks and both unsigned Windows engineering variants); record the results in the PR #120 description and comments and in issue #6, then give the final report. Do not merge.
