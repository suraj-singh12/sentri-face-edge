# R2 — Decisions

Nothing here is approved. Section A lists what r2 changed in the prototype. Section B lists the material decisions that need the operator.

## A. Changes made in r2 (with reason and evidence)

| # | Area | Change | Reason | Evidence |
|---|---|---|---|---|
| A1 | Shell | Sidebar collapses to icons; choice is remembered | Review requirement | d7 0:00; responsive/ |
| A2 | Shell | Original SentriFace icon file used unchanged | Review requirement | prototype/assets/img/sentriface-icon-64.png |
| A3 | Shell | Message stack matches the current behaviour: top right, four severities, close button, stacked, whole stack draggable, position remembered, "Move messages back to the top right", above dialogs | Preserve notification behaviour | d8 1:07 (proposed side); coverage/source-facts.md "Toasts" |
| A4 | Shell | Bell shows the five current notices and hides when none | r1 was wrong about the bell | d8 1:07 |
| A5 | Check a photo | Empty state is one drop area; sample photos moved to the Prototype menu; no-face and low-quality states; "Someone else" browser with profile inspection; non-biometric people are choosable without a score; Event details only on Save | Review requirement | d2 |
| A6 | Review photos | Full journey: photos or folder → group photos by Event (one / several / suggest from subfolders / move / leave out / already-saved photos excluded) → Event details → faces → relationships → finish; cancel, save and close, resume, per-Event discard, whole-session discard, stale review | Review requirement | d3 |
| A7 | People | Statistic tiles restored; grouping and sorting extended; Bin tiles not openable, Restore on the card; Removed faces matches the current rules (30 days, Restore, Erase by typing ERASE) | Functional completeness | d1 |
| A8 | Profile | Reference lifecycle (add, retire, use again, four-reference limit), photo details, set profile photo, move photo, remove face, sightings filters | Functional completeness | d1 |
| A9 | Events | Filter bar integrated; unknown values read "Time unknown", "Setting unknown" (no `null`); participant correction with three explicit modes and a required Include/Exclude decision for each new pair; Attach Media end to end | Review requirement | d5, d8 0:00 |
| A10 | World | Explore and Connections redesigned | r1 design rejected | design/world-alternatives.md; d4 |
| A11 | Settings | Section names are the current ones; Safety copy (automatic, separate drive, recovery code) separated from Backups & restore; system profile tiers low / medium / high; Data folder removed from System details; activity log controls kept | Review requirement | coverage/settings-strings.md; r1 c6 for unchanged operations |
| A12 | First launch | Owner account → face recognition → safety copy, with the current fields | r1 prototype was incomplete | d6 |
| A13 | Account | Changing your own password signs you out, as today | r1 prototype was wrong | d6 1:20 |
| A14 | Roles | Review photos hidden without `add`; Removed faces hidden without `destroy` | Found while recording d7 | d7 1:50 |

## B. Decisions needed from the operator

**D-R2-1 — "With how many individuals".**
What exists: a required whole number (minimum 0) saved on each sighting (`recognition_details.individual_count`). The source shows the controllers already prefill 0. It is not shown anywhere after saving and is not used by World, relationships or recurrence. If a caller omits it, the store falls back to the number of confirmed participants in the Event, which is a total including the person, while the label asks for others. I did not confirm the prefilled 0 in the running app.
Prototype: same label, prefilled 0, editable.
Why I did not prefill from detected faces: detected faces include discarded faces, duplicates of one person and unresolved faces, and miss people off camera; a prefilled number that looks authoritative would record wrong attendance silently.
Options: (a) keep 0, as built; (b) prefill "confirmed participants in this Event minus one" at the moment of finishing, shown as a suggestion the operator can change; (c) leave it empty and required. I recommend (b) only if the field is meant to mean "others present"; that is a domain meaning you need to confirm. No change is made without your decision.

**D-R2-2 — Check a photo is results-first.** Carried from r1; the interaction is refined in r2 (d2). Review photos stays context-first.

**D-R2-3 — World Explore layout.** Compact left rail (264 px), canvas, inspector only after a selection (320 px). Alternatives and reasons: design/world-alternatives.md.

**D-R2-4 — World Connections drilldowns.** One proof drawer with a breadcrumb instead of four nested pages; basis, method, threshold, sample and limitations are kept. Same document.

**D-R2-5 — File-date hints on the Event details step of Review photos.** New: when photos carry dates, the form shows them as a hint. It never fills the date for the operator. This is an addition, not parity.

**D-R2-6 — Merged people.** Today the merged card cannot be opened ("Merged", disabled). The prototype opens the surviving profile and says so. Addition.

**D-R2-7 — Settings for Viewer and Operator.** Today they have no Settings tab. The prototype keeps Settings with only General (theme, change password, lock) and About. Alternative: put these in the account menu only.

**D-R2-8 — Wording carried from r1.** "Watch", "Labels", "Setting", "Multiple locations" (now the current term), Connections filter names.

**D-R2-9 — Sidebar instead of top tabs.** Accepted in review; listed for completeness.

## C. Observations about the current application (not design decisions)

Found while recording; not investigated further and not fixed.

1. Moving a photo that belongs to a multi-face Event failed with "Event Relation no longer matches its participants".
2. After completing Attach Media, Review photos showed an "Attach Media draft — Retry Attach Media / Cancel Attach Media" panel together with the success message "Media attached to the existing Event". The Event had gained the photo.
3. A fresh instance took about 30 seconds to start listening because of a reverse host-name lookup at start-up on this machine.
