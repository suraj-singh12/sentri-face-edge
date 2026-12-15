# R3 — Decision register

r3 is a targeted closure pass. The r2 register (`../../2026-11-30-design-refinement-r2/design/decisions-r2.md`) still applies; the overall design, including World, was accepted in the r2 review. This file records what r3 changed and what still needs your decision.

## A. Changes made in r3 (as instructed)

| # | Item | What changed | Evidence |
|---|---|---|---|
| A1 | With how many individuals | Removed from every form. The application sets it to the number of accepted faces in that photograph, the person included. Closes D-R2-1. | `individual-count-contract.md`; e3 1:21 |
| A2 | Event participant correction | Each face keeps a fixed slot, so boxes do not move when participants change. No box for a participant without a face. A removed face stays as a dashed unassigned box. | e2 |
| A3 | Safety copy setup | No `null`; folder browser first, typing optional; same-drive warning and recovery code kept; still separate from Backups & restore. | e1 0:15 |
| A4 | Licence activation | Success message (production wording), then "Activated just now". | e1 1:07 |
| A5 | System details | Runtime limits, Matching policy, Recognition models moved to About & support › Support diagnostics. Data folder not shown. System profile kept. | e1 0:00 |
| A6 | Collapsed sidebar | Layout fixed; Settings sections intact in both states, six window sizes, light and dark. | e1 1:25; `../responsive/` |
| A7 | Activity log | One header and one filter row; every operation kept. | e1 0:38 |
| A8 | Notifications | Separators in the bell menu; messages below an open dialog, above its backdrop. | e1 1:19, 1:47 |
| A9 | Reference draft | A staged reference photo is kept until confirmed or cancelled and can be resumed (parity with the current application). | e3 0:28 |
| A10 | Attach Media | Failed attachment: Retry, Cancel, stale-Event message. | e5 |

Nothing else in the accepted design was changed. The two approved workflows were not touched.

## B. Decisions needed from you

**D-R3-1 — `individual_count`: three points for implementation review.** The contract is written; these three choices change stored values and should be yours.
1. Two accepted faces in one photograph that resolve to the same person: count faces (2) or people (1). Recommendation: faces, because that is what you specified.
2. After a participant correction: keep the value written at save, or recompute for that photograph. Recommendation: recompute for the affected photograph only, and journal the old and new value with the correction.
3. Keep the key in API responses after the field leaves the UI. Recommendation: keep it, read-only, for one compatibility release.
The prototype shows nothing either way; the value is not displayed.

**D-R3-2 — Folder selection for the safety copy.** The current application offers detected destinations as cards plus a typed location; the source has no folder-browsing endpoint. The proposed browser therefore needs new loopback capability (list drives and folders, create a folder) or a native dialog from the desktop shell. Recommendation: accept the browser as the design and decide the mechanism at implementation review; until then the existing cards plus typed location remain a complete fallback and the prototype keeps "Type a location instead".

**D-R3-3 — Data folder.** You asked for it to leave System details. The prototype does not show it anywhere, including Support diagnostics. If support staff need the path, the least exposed place is the exported diagnostics file rather than a screen. Recommendation: export only.

**D-R3-4 — "Open Event record" from World evidence.** In the current application, relationship evidence inside Connections states "Evidence navigation remains reserved for P10-F5". The prototype's proof drawer lets an evidence row open its Event record. This is a read-only navigation addition, not parity. Recommendation: keep it in the design and schedule it with P10-F5; drop the button if P10-F5 is not planned.

**D-R3-5 — Assigning an unassigned face when adding a participant.** The current correction adds an omitted participant without reference to a face. The prototype additionally lets the operator say which unassigned face is theirs, only when a removal has left one. Whether production can do this depends on whether a correction may re-assign an existing face observation; I did not verify that in the source. Recommendation: treat as optional; "not in the photo" alone is full parity.

**Carried over from r2, still open unless you have already ruled on them in Issue #6:** D-R2-2 (results-first Check a photo), D-R2-5 (file-date hints), D-R2-6 (opening the surviving profile from a merged card), D-R2-7 (personal Settings for Viewer and Operator), D-R2-8 (wording).

## C. Observations about the current application

Moved to `../defects-observed.md`.
