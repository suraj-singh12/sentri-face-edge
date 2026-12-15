# R6 — Validation and limitations

**Status: design evidence only. Not approved. No production code, schema or database change was made.**

## What was checked, and how

| Check | Method | Result |
|---|---|---|
| Operation inventory | Derived from the frontend source, API routes, `docs/FEATURES_BY_TAB.md` and the running application under five roles | 152 operations in `coverage/operation-register.md` |
| Field equivalence | Each current form read from source and compared with the prototype form | `coverage/field-register.md` |
| Comparative recordings | Scripted (Playwright): current application left, prototype right, same role, same fictional dataset | 8 chapters, 9 min 9 s, every scripted step completed on both sides; 97 of 152 operations shown |
| Prototype click-through | Scripted crawl of the prototype | 211 screens and states visited, 0 script errors |
| Prototype syntax | `node --check` on every prototype script | Pass |
| Responsive | Screenshots of six screens at narrow, 1280, 1440, 1920 and 2560 widths; horizontal-overflow check | 30 screenshots, no horizontal overflow |

## What was not checked

- **No person tested this.** No usability test, no operator session. The Check a photo sequence (results first) is argued, not measured.
- **55 operations are not in the recordings** (listed at the end of `video/INDEX.md`). They are destructive on the demonstration database, need states that cannot be produced safely (stale session, interrupted finalisation, expired licence), or are first-run steps. For these, equivalence rests on the register and the prototype only.
- **The registers are my reading of the source.** While recording World I found my own Connections entry was wrong (missing six filters, listing two that do not exist) and corrected it. Operations that were recorded were compared against the real screen; the 55 that were not recorded did not get that second check, so similar errors may remain there.
- Screen readers, keyboard-only use, Windows, the licensed build, recognition quality and real pane resizing were not evaluated.
- The prototype simulates everything. Counts, clusters and patterns in World are computed from the fictional data in the browser, not by the product's logic.
- The demonstration database was changed by the recordings (one Event added, review groups discarded). It is fictional data in a disposable workspace.

## Known differences that remain

See `design/decisions-r1.md` section B. The two that are not presentation-only: results-first Check a photo (D-CHK-6) and the Connections drilldown pages (D-WLD-5).
