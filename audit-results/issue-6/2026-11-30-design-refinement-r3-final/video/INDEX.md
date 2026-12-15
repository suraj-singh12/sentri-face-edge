# Master side-by-side video index (r3, then r2, then r1)

Current application on the left, prototype on the right, 2560×920, same fictional dataset. Each step carries a banner with its operation IDs. All runs are scripted; no human usability testing took place.

**r3 adds five supplementary chapters (8:57) covering only what changed in r3 or was missing after r2.** The r2 and r1 chapters are not regenerated; their indexes are linked below and stay valid except where the *Superseded* table says otherwise.

The two operator-approved workflows (creating a Person without a photograph through an @mention; opening original photographs from profile face thumbnails) were not re-recorded. Their evidence remains r2 `d7-mentions.mp4` and r2 `d1-profile.mp4`.

## `e1-settings.mp4` — Settings and shell (r3) (2:01, signed in as Administrator; script failures: 0)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | SET-14 (r3) | System details. Proposed: Runtime limits, Matching policy, Recognition models and the data folder leave this page; the system profile stays. Read-only values move to About › Support diagnostics. |
| 0:15 | SET-15 (r3) | Change the safety-copy folder. Current: type a folder location. Proposed: browse drives and folders, make a folder, same-drive warning; then the recovery code. (Folder browsing is simulated.) |
| 0:38 | SET-16 (r3) | Activity log header. Same operations: search, level / event / time filters, pause, clear view, export, refresh, rows per page, paging, detail. |
| 1:07 | SET-01 · SET-02 (r3) | Licence. Current: licensing is not enforced in this development runtime, so activation cannot be performed. Proposed (simulated): activate, success message, then the licensed state. |
| 1:19 | SHL-03 (r3) | Notices bell. Proposed: one notice per row with a separator. |
| 1:25 | SHL-01 (r3) | Proposed only: collapsed sidebar with Settings open, light and dark. |
| 1:47 | SHL-03 (r3) messages | Messages and dialogs: the dialog stays on top; messages sit above the dimmed backdrop. |

## `e2-event-boxes.mp4` — Event participant correction: face boxes (r3) (2:21, signed in as Custodian; script failures: 0)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | EVT-03 (r3) | Open a multi-person Event with numbered face boxes. |
| 0:09 | EVT-09 (r3) add | Add someone who was there but is not in the photo. Proposed: the existing boxes do not move and no box is drawn for the added person. |
| 0:59 | EVT-09 (r3) remove | Remove a participant. Proposed: the other boxes keep their place; the removed face stays as a dashed, unassigned box. |
| 1:44 | EVT-09 (r3) add with a face | Proposed only: add someone and say which unassigned face in the photo is theirs; that face gets its box back. |
| 2:01 | EVT-09 (r3) reassign | Proposed only: change a face to a different person; the box stays on the same face. |
| 2:13 | EVT-03 (r3) sizes | Window sizes 1000, 1280×640, 1280×800: boxes stay on the faces. |

## `e3-references-check.mp4` — References and Check a photo gaps (r3) (1:48, signed in as Operator; script failures: 0)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | CHK-16 | Add a first face to a person who has no photo, start to finish. No Event or sighting is created. |
| 0:28 | REF-05 | Stage a reference photo, close, come back: the staged photo is still waiting. Then cancel the upload. |
| 1:03 | CHK-08 | Proposed only (simulated): a low-quality face that may be an existing person. Use that person, or create a new one anyway. |
| 1:21 | CHK-06 (r3) count field | 'With how many individuals' is asked today. Proposed: not asked; the app sets it to the number of accepted faces in that photo. |

## `e4-world.mp4` — World: proof, drilldowns, paging, Patterns (r3) (2:03, signed in as Custodian; script failures: 0)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | WLD-08 · WLD-09 (complete) | Explore: a person's supporting proof — one relationship's evidence and back, Events, Clusters, Relationships, then Open profile. |
| 0:37 | WLD-14 pages | Connections: every page of the people list, forward and back. Totals stay the same. |
| 0:54 | WLD-14 person | Scoped person: relationships and Events, then one relationship with basis, evidence kinds, dates and limitations. |
| 1:19 | WLD-14 cluster | Scoped cluster: members, strongest relationships, method, threshold and limitations. |
| 1:44 | WLD-14 patterns | Patterns. Current: this dataset returns no measured pattern. Proposed: a simulated pattern shows how one would read, with method, sample and limitations. |

## `e5-attach.mp4` — Attach Media: retry, stale Event, cancel (r3) (0:44, signed in as Operator; script failures: 0)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | EVT-07 retry | Attach Media that could not be prepared stays with its Event. Retry. Current: the draft panel that remained after an earlier attach (see defects list). |
| 0:10 | EVT-07 stale | Proposed only (simulated): Retry finds the Event changed. Nothing is added; retry against the current Event. |
| 0:26 | EVT-07 cancel | Cancel the attachment. The Event is not changed; nothing becomes a new batch. |

## Superseded parts of earlier chapters

| Earlier recording | Superseded by | Why |
|---|---|---|
| r2 `d5-events.mp4` 0:09–1:44 (right side: face boxes shift when a participant is added) | `e2-event-boxes.mp4` | Overlay fixed in r3 |
| r1 `c6-settings.mp4` right side (System details, safety-copy folder, activity log, licence) | `e1-settings.mp4` | Settings revised in r2 and r3 |
| r2 `d2-check.mp4`, `d3-review.mp4`, r1 `c2`/`c4` right side wherever the form shows "With how many individuals" | `e3-references-check.mp4` 1:21 and the prototype | Field removed from the proposed UI in r3 |
| r2 `d4-world.mp4` 1:11 onwards (drilldowns shown, not traversed) | `e4-world.mp4` | Traversed in r3 |
| r2 `d8-attach.mp4` 1:07 (bell without separators) | `e1-settings.mp4` 1:19 | Separators and layering added in r3 |

## Earlier indexes (unchanged)

- r2, eight chapters, 18:15: [../../2026-11-30-design-refinement-r2/video/INDEX.md](../../2026-11-30-design-refinement-r2/video/INDEX.md) — it also reproduces the r1 chapter list.
- r1, eight chapters, 9:09: [../../2026-11-29-design-refinement-r1/](../../2026-11-29-design-refinement-r1/INDEX.md)
- First package walkthrough, 3:47: [../../2026-11-29-whole-product-design/](../../2026-11-29-whole-product-design/INDEX.md)

## Notes on these recordings

- Steps marked *Proposed only* have a still current side; the reason is in the caption and in `../limitations.md`.
- `e1` licence: the development runtime does not enforce licensing, so the current side shows the status page only. The proposed activation is simulated.
- `e1` safety-copy folder: folder browsing on the proposed side is simulated; see decision D-R3-2.
- `e3` CHK-08 and `e5` stale Event are simulations on the proposed side, grounded in the source behaviour quoted in `../coverage/operation-register-r3.md`.
- `e4` Patterns: the current application returned no measured pattern for this dataset. The proposed side shows one simulated pattern and says so.
- `e5` current side: Retry answered "No new media to attach. Cancel this draft or select new occurrence media."; Cancel answered "Queue session and its pending photos were discarded". The draft panel itself is the leftover described in `../defects-observed.md`.
- The JSON file beside each video holds the same step list in machine-readable form.
