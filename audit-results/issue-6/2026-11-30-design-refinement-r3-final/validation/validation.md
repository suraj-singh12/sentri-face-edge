# R3 — Validation

Everything here is scripted or my own review. No human usability testing took place. No production test suite was run, because no production code changed.

| Check | Scope | Result |
|---|---|---|
| JavaScript syntax (`node --check`) | all six prototype scripts | pass |
| Route smoke test | 211 prototype routes and states, script errors counted | 211 visited, 0 errors |
| Responsive check | 13 screens × 6 sizes × light/dark × sidebar expanded/collapsed = 312 states; horizontal overflow and script errors | 0 issues (`../responsive/README.md`) |
| Recording scripts | e1–e5, both sides | 0 script failures in the final run of each chapter |
| Event face boxes | positions read from the page before and after: add without a face, remove, add with a face, change person, and at 1000×800, 1280×640, 1280×800 | existing boxes kept the same relative position in every case; no box for the participant without a face; the removed face became an unassigned box |
| Count field | prototype searched for the field after opening a face decision | absent; saved value equals the accepted (existing or new) faces of that photograph |
| Toast layering | DOM order with a dialog open, and after closing | messages are placed inside the dialog backdrop, beneath the dialog; they return to the page afterwards |
| Archived people in World Explore | minimum strength 1 | two archived people and one person in the Bin are drawn with role `img`, are not focusable, are not selected by a click, and a click shows an explanation (`archived-node-world-explore.png`) |
| Approved workflows | r2 scripted steps re-run on the r3 prototype: edit a note and remove a mention, create a person without a photo from a mention, read mentions; open a profile photo and set it as profile photo | 0 failures. Not re-recorded |
| Consistency measurement | 16 screens at 1440×900: heights of buttons and fields, sizes of headings | buttons 30 px (one 36 px primary call to action on the empty Check a photo screen), small buttons 26 px, icon buttons 30 px, search and select fields 32 px, toolbar title 15 px, page title 26 px, section title 15 px (the World rail uses 13 px) |
| Icon | SHA-1 of `prototype/assets/img/sentriface-icon-64.png` against `frontend/public/sentriface-icon-64.png` at the baseline | identical (`b053a690…`) |
| Earlier packages | `git status` before commit | only this directory is new or changed |

What these checks do not show: that people find the design easier to use; behaviour on Windows or in a licensed build; behaviour under real faults; screen-reader output.

Scripts are kept in the disposable workspace, not in the repository.
