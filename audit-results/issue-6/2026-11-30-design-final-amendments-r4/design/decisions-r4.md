# Final decision register (r4)

Operator decisions of 30 Nov 2026 on Issue #6. The overall design is accepted subject to the two amendments in section A. Production implementation remains unauthorized. Earlier registers (first package, r1, r2, r3) are kept unchanged; where they differ, this file is the current one.

## A. Amendments made in the r4 prototype

| # | Amendment | Result |
|---|---|---|
| A1 | Remove Support diagnostics from About & support | Removed. Runtime limits, Matching policy, Recognition models and Data folder appear nowhere in Settings. Support contact and the diagnostic report export are kept. Model setup at start-up is unchanged. |
| A2 | Profile photograph after Reference Only enrollment | Prototype follows the production rule in `../findings.md` section 1. People with photographs are unaffected. |

## B. Approved decisions

| ID | Decision | State in the r4 prototype |
|---|---|---|
| D-R3-1 | `individual_count`: count accepted faces per photograph, including several faces of one Person; keep the value recorded at finalization; no rewrite after corrections; keep the API response field | No field in the UI; value derived at save. Contract: `individual-count-contract.md` |
| D-R3-2 | Folder browsing for the safety copy; prefer a native folder picker at implementation planning | Simulated browser with typed fallback, unchanged from r3 |
| D-R3-3 | Data folder removed from the normal UI | Not shown anywhere |
| D-R3-4 | Open the Event record from World supporting evidence, for future implementation; keep scope, permissions and provenance | Present, unchanged from r3 |
| D-R3-5 | Keep the verified participant corrections; no new mutation without separate approval | Face-assignment choice removed; add, remove, reassign kept. Finding: `../findings.md` section 2 |
| r2 | Results-first Check a photo | Unchanged |
| r2 | File-date hints are informational and never set the Event date | Unchanged |
| r2 | Open the surviving profile from a merged Person, keeping permissions and provenance | Unchanged |
| r2 | Limited personal Settings for Viewer and Operator | Unchanged |
| r2 | "Suspicious", not "Watch" | Changed in r4: tag menus, filters, World priority filter, help text |
| r2 | "Labels" for free-form tags | Unchanged |
| r2 | "Context", not "Setting" | Changed in r4: Event details, correction form, "Context unknown" |
| r2 | Collapsible sidebar | Unchanged |

## C. Left for implementation planning

- Which native folder picker to use, and the loopback API it needs (D-R3-2).
- "Open Event record" depends on the evidence navigation the current application reserves for P10-F5 (D-R3-4).
- How a removed participant's face is presented on the Event photograph (`../findings.md`, end of section 2).
- The limits in the r3 `limitations.md` still apply: no human usability testing; Windows, a licensed build, real fault injection and screen readers were not evaluated.
