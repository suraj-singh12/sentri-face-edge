# R2 — Closure checklist

One row per item of the review. Outcome is **Done**, **Partly** (with what is missing) or **Open decision**. Videos are in `video/` (index: `video/INDEX.md`).

| # | Review item | Outcome | Evidence |
|---|---|---|---|
| 1 | Keep the accepted visual language; do not restart | Done | prototype/ |
| 2 | Sidebar collapsible | Done | d7 0:00; responsive/ |
| 3 | Original icon preserved exactly | Done | prototype/assets/img/ (file copied unchanged from the product) |
| 4 | Toast behaviour preserved | Partly — proposed side recorded; current behaviour from source, not filmed | d8 1:07; coverage/source-facts.md |
| 5 | Close the 55 unfilmed operations | Partly — 45 both sides, 7 proposed side only, 3 not recorded | coverage/operation-register-r2.md; limitations.md |
| 6 | Check a photo: empty state, no sample selector | Done | d2 0:00 |
| 7 | Check a photo: focused workspace, uncertainty, quality preference, comparison | Done | d2 |
| 8 | Check a photo: Someone else, inspect the other person's photos, non-biometric people | Done | d2 |
| 9 | Check a photo: look without saving; Event details only when saving | Done; Open decision D-R2-2 | d2 |
| 10 | "With how many others" investigated | Open decision D-R2-1 | design/decisions-r2.md |
| 11 | Check a photo: proof-only with possible existing profile | Not recorded (CHK-08) | limitations.md |
| 12 | Review photos: photos, folder, subfolders, dates, already-saved photos | Done | d3 |
| 13 | Review photos: one or several Events, suggestions, manual moves, leave out | Done | d3 |
| 14 | Review photos: Event details, faces, Peek In, notes, relationships, finish | Done | d3; r1 c4 |
| 15 | Review photos: skip, save and close, resume, discard, stale | Done (stale is simulated on the proposed side) | d3 |
| 16 | People: filters, sorting, grouping, statistics | Done | d1 |
| 17 | Non-biometric people distinguished | Done | d1; d7 |
| 18 | Recognition references: add, quality, limit, retire, restore | Partly — staged-draft resume not recorded (REF-05); invalid inputs shown in prototype only | d1 |
| 19 | Photo library: details, crop vs original, profile photo, move, remove | Done | d1 |
| 20 | Notes and mentions: select, edit, remove, create person, navigate, states | Partly — merged/archived mention states on proposed side only | d7 |
| 21 | Events: filters keep their meaning | Done | d5 |
| 22 | Events: no `null`, truthful unknowns | Done | d5 |
| 23 | Events: Correct details | Done | d5 |
| 24 | Events: Correct who is in the Event | Done (stale correction simulated) | d5 |
| 25 | Events: Attach Media to completion, duplicates, cancel | Done | d8 0:00; d5 |
| 26 | Events: Attach Media retry and stale | Partly — not reproduced on the current side | limitations.md |
| 27 | No Split/Merge UI | Done | prototype |
| 28 | World Explore redesigned | Done; Open decision D-R2-3 | design/world-alternatives.md; d4 |
| 29 | World Connections redesigned with explanation detail | Done; Open decision D-R2-4. Nested drilldowns shown, not exhaustively traversed | d4 |
| 30 | Archived people inactive in graphs | Partly — recorded in Person Graph, not World Explore | d8 0:49 |
| 31 | Settings: Safety copy vs Backups & restore | Done in prototype; not re-recorded | prototype; coverage/settings-strings.md |
| 32 | Settings: recovery code | Done | d6 |
| 33 | Settings: system profile low / medium / high; no Data folder | Done in prototype; not re-recorded | prototype |
| 34 | Settings: activity log search, level, paging | Done in prototype; r1 recording only | r1 c6 |
| 35 | First launch, models, licence | Partly — owner and safety copy both sides; model and licence proposed side only | d6 |
| 36 | Sign-in, password change, temporary password, second window | Done (second-window choice simulated on the proposed side) | d6 |
| 37 | Roles | Partly — proposed side traversed; current side Operator only | d7 1:50 |
| 38 | Notices bell | Done | d8 1:07 |
| 39 | 1280×800, 1440×900, 1920×1080, 2560, narrow; light and dark | Done (scripted overflow check plus screenshots) | responsive/ |
| 40 | Original and r1 packages untouched | Done | git history |
| 41 | Registers, decisions, limitations updated | Done | coverage/, design/decisions-r2.md, limitations.md |
| 42 | Human usability testing | Not done | — |
