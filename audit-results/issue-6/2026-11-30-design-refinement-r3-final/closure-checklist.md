# R3 — Final closure checklist

One row per item of the r3 review brief. Outcome is **Done**, **Done (simulated)** where the proposed side is a disclosed simulation, **Partly** with what is missing, or **Decision needed**. Videos are in `video/` (index: `video/INDEX.md`).

## 1. Required refinements

| # | Item | Outcome | Evidence |
|---|---|---|---|
| 1.1 | "With how many individuals" removed from the operator-facing UI | Done | e3 1:21; prototype (scripted check: field absent) |
| 1.2 | Value equals accepted faces in that photograph, person included; skipped, unresolved, detected-only faces not counted | Done in the prototype's saved data; production contract written | `design/individual-count-contract.md` §2–§4 |
| 1.3 | Historical values preserved; correction and provenance documented | Done (document only; no code or schema change) · Decision needed D-R3-1 | same, §6–§8 |
| 1.4 | Event correction: boxes do not shift when a participant is added | Done | e2 0:09 |
| 1.5 | Overlay accurate across image and window sizes and corrections | Done | e2 0:59–2:20 (remove, add with a face, change person, three window sizes) |
| 1.6 | No fabricated box for a participant without a face | Done | e2 0:09 |
| 1.7 | Safety copy: no literal `null` | Done | e1 0:15; prototype |
| 1.8 | Safety copy: browse and select a folder; mechanism verified | Done (simulated) · Decision needed D-R3-2. Verified: production has destination cards plus a typed location and no folder-browsing endpoint | e1 0:15; `design/decisions-r3.md` |
| 1.9 | Safety copy distinct from Backups & restore | Done | e1 0:00, 0:15 |
| 1.10 | Licence: success feedback, then licensed state | Done (simulated; the development runtime does not enforce licensing) | e1 1:07 |
| 1.11 | System details: Runtime limits, Matching policy, Recognition models, Data folder removed; system profile kept | Done · Decision needed D-R3-3 (Data folder) | e1 0:00 |
| 1.12 | No management or support capability lost | Done — the three read-only groups are under About & support › Support diagnostics for the same role | e1 0:00 |
| 1.13 | Collapsed sidebar fixed, Settings secondary navigation intact | Done | e1 1:25 |
| 1.14 | Expanded and collapsed stable across sizes and both appearances | Done — 312 states checked by script with 0 overflow or script errors | `responsive/README.md` |
| 1.15 | Activity log header reorganised; all operations kept | Done | e1 0:38 |
| 1.16 | Separators between bell notifications | Done | e1 1:19 |
| 1.17 | Toast functionality preserved; dialogs above toasts | Done | e1 1:47; r2 d8 1:07 |

## 2. Approved workflows

| # | Item | Outcome | Evidence |
|---|---|---|---|
| 2.1 | Person without a photograph through @mention — preserved, not re-recorded | Done | r2 d7; r3 scripted re-run of the same steps on the r3 prototype, 0 failures (`validation/validation.md`) |
| 2.2 | Original photographs from profile face thumbnails — preserved, not re-recorded | Done | r2 d1; photo viewer code identical to r2 (file comparison); r3 scripted re-run of the profile photo step, 0 failures |

## 3. Remaining verification

| # | Item | Outcome | Evidence |
|---|---|---|---|
| 3.1 | CHK-08 proof-only duplicate suggestion | Done (simulated); current side not reproducible | e3 1:03 |
| 3.2 | CHK-16 complete connected workflow | Done, both sides | e3 0:00 |
| 3.3 | REF-05 resume staged reference | Done, both sides | e3 0:28 |
| 3.4 | Revised Settings screens and changed interactions | Done | e1 |
| 3.5 | World supporting-proof navigation | Done, both sides | e4 0:00 |
| 3.6 | World scoped drilldowns and analytical explanations | Done, both sides | e4 0:54, 1:19 |
| 3.7 | World pagination | Done for the people list, both sides | e4 0:37 |
| 3.8 | World Patterns | Partly — the current application returned no measured pattern; the proposed pattern is simulated | e4 1:44 |
| 3.9 | Archived-node behaviour in World | Done by scripted check and screenshot; recording exists for the Person Graph only | `validation/archived-node-world-explore.png`; r2 d8 0:49 |
| 3.10 | Attach Media retry | Partly — current side used the leftover draft panel, not a fresh failure | e5 0:00 |
| 3.11 | Attach Media cancellation | Done, both sides | e5 0:26 |
| 3.12 | Attach Media stale state | Done (simulated) | e5 0:10 |
| 3.13 | Seven proposed-only r2 states | Unchanged; disclosed with reasons | `coverage/operation-register-r3.md` §C |
| 3.14 | Every capability, field, filter, grouping, lifecycle operation and permission preserved | Done — 152 operations, none removed; one field removed on instruction (1.1) | `coverage/` |

## 4. Consistency pass

| # | Item | Outcome | Evidence |
|---|---|---|---|
| 4.1 | Padding, alignment, typography, headings, button and field sizes | Done — measured uniform on 16 screens (buttons 30 px, small 26 px, fields 32 px, page title 26 px, section title 15 px) | `validation/validation.md` |
| 4.2 | Dialog layout and control placement | Partly — reviewed in the recordings, not measured | limitations.md 9 |
| 4.3 | Responsive behaviour | Done | `responsive/` |
| 4.4 | Original SentriFace icon unchanged | Done — file hash equals `frontend/public/sentriface-icon-64.png` | `validation/validation.md` |
| 4.5 | No new product features or silent semantic changes | Two additions are flagged for decision: D-R3-4, D-R3-5 | `design/decisions-r3.md` |

## 5. Current-application defects

| # | Item | Outcome | Evidence |
|---|---|---|---|
| 5.1 | Three observations preserved separately, not fixed | Done | `defects-observed.md` |

## 6. Deliverables and boundaries

| # | Item | Outcome | Evidence |
|---|---|---|---|
| 6.1 | Final offline prototype | Done | `prototype/index.html` |
| 6.2 | Supplementary recordings, changed and missing workflows only | Done — five chapters, 8:57 | `video/` |
| 6.3 | Master video index | Done | `video/INDEX.md` |
| 6.4 | Operation, field, decision registers | Done | `coverage/`, `design/decisions-r3.md` |
| 6.5 | Limitations and decisions | Done | `limitations.md` |
| 6.6 | Original, r1, r2 packages unchanged | Done | git history: r3 commit touches only this directory |
| 6.7 | No production code, schema, merge or release change | Done | same |
| 6.8 | Human usability testing | Not done | — |
