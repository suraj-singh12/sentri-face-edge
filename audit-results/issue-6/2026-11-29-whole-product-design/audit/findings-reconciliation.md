# Reconciliation of earlier findings (F01–F40, A-01–A-24)

Sources: `audit-results/issue-6/findings.md` and `2026-11-26-runtime-pass-2/audit-report.md` on branch `audit/issue-6-current-experience`, with `operator-decisions.md` as authority.

Status vocabulary — **Fixed**: addressed by a merged PR named in the prior record. **Seen**: re-observed in this audit's runtime. **Not re-verified / Not re-run**: the state was not specifically checked or not reproduced in this audit (usually because it needs a fault to be injected); the earlier record stands and the design treats it. **Withdrawn**: operator decision; behaviour is intentional and preserved.

"Treatment" points to the [decision register](../design/decision-register.md). "—" means no design change is proposed (functional defect outside a design package, or intentional behaviour).

## A-series (runtime pass 2)

| ID | Topic | Status | Treatment |
|---|---|---|---|
| A-01 | Country/location autocomplete ranking | Fixed (#92) | Kept; D-SYS-6 keeps exact-match-first |
| A-02 | Mandatory unexplained "With how many individuals" | Fixed (#92) | D-REV-2 (optional, explained) |
| A-03 | Redundant match-status messaging | Fixed (#93); residual density Seen (N03) | D-CHK-3 |
| A-04 | Disabled unexplained primary action in group review | Fixed (#92); underlying "what is left?" Seen (N04) | D-REV-1, D-REV-4 |
| A-05 | Tag vs Tags naming collision | Seen | D-PRF-4 |
| A-06 | Photo "Added" shows Event date | Label now reads "Added from Event" (improved) | D-SYS-7 |
| A-07 | "WARN" badge, "Peek In" jargon | Not re-verified in review; "WARN" seen only as a Settings level | D-LANG-2 |
| A-08 | Password length rule revealed only by error | Not re-verified | D-SET-5 |
| A-09 | Event date required, prefilled today | **Withdrawn** | Preserved exactly (D-REV-2) |
| A-10 | (not listed in the pass-2 summary table) | — | — |
| A-11 | World Explore default strength 2 | Default **Withdrawn**; wording Fixed (#96); below-threshold explanation Seen | Default preserved; D-WLD-2 |
| A-12 | Notes have no visible affordance | Fixed (#95) | D-PRF-2 keeps Notes on Overview |
| A-13 | Green "Unknown" context chip | Chip present; colour not re-verified | D-EVT-3 |
| A-14 | Permanent banner stack | Fixed (#94) | D-SHL-4 |
| A-15 | Context silently defaults to Unknown | Not re-verified | D-REV-2 |
| A-16 | Activity tab drops header row | Not seen (Edit/More header present on Activity) | D-PRF-1 |
| A-17 | Card menu differs from profile menu | Seen (N07) | D-PPL-4 |
| A-18 | Duplicate Archive/Favourite affordances | Seen (N07) | D-PPL-4 |
| A-19 | Mixed date formats | Seen (N17) | D-SYS-4 |
| A-20 | Settings sidebar truncates a label | Not re-verified | D-SET-1 |
| A-21 | Username repeated in accounts list | Not seen (shown once with "current account") | D-SET-3 |
| A-22 | Browse picker excluded ineligible people | Fixed (#92) | D-CHK-4 keeps them, marked |
| A-23 | Duplicate accessible names for "Events" | Seen (N16) | D-SHL-1, D-PRF-1 |
| A-24 | Narrow-width banner truncation, toast overlap | Not re-verified | D-SHL-4, D-SYS-5 |

## F-series (first audit)

| ID | Topic | Status | Treatment |
|---|---|---|---|
| F01 | Time precision | Seen ("Time unknown" is honest; preserved) | D-SYS-4 |
| F02 | Keyboard edge inspection in graphs | Not re-verified | D-WLD-4 |
| F03 | Identity disambiguation | Seen (N10: two "MA" nodes) | D-WLD-1, D-SYS-3 |
| F04 | Feedback placement | Not re-verified | D-SYS-8 |
| F05 | Full Note access | Fixed (#95) | D-PRF-2 |
| F06 | Capability affordance | Not re-verified | D-ROLE-1 |
| F07 | Attach context | Not re-verified | D-EVT-4 |
| F08 | Stale recovery | Not re-run | D-ERR-1 |
| F09 | Import retry | Not re-run | D-ERR-1 |
| F10 | Loading versus empty | Not re-verified | D-SYS-9 |
| F11 | Backup identification | Not re-verified | D-SET-2 |
| F12 | Sighting media context | Not re-verified | D-SYS-7 |
| F13 | Cross-feature language and density | Seen (N08, N11, N12) | D-LANG-1, D-LANG-2 |
| F14 | Group discard prerequisite | Not re-run | D-REV-5 |
| F15 | Stale correction error survives changed action | Not re-run | D-ERR-1 |
| F16 | Pending Encounter discard has no confirmation | Not re-verified | D-REV-5 |
| F17 | Recovery setup error requires reload | Not re-run | D-ERR-2 |
| F18 | Permanent erase fails after ownership corrections | Not re-run — functional defect | — |
| F19 | Model preparation exposes low-level path | Not re-run (no models on audit machine) | D-ONB-2 |
| F20 | Empty Person Note retains mention link | Not re-run — functional defect | — |
| F21 | Safety warning opens generic Settings | Not re-verified | D-SHL-4 |
| F22 | Duplicate placeholder rename shows raw constraint | Not re-run | D-ERR-3 |
| F23 | Preferred profile photo not initially shown | Not seen | — |
| F24 | Nested-folder grouping suggestion unavailable | Not re-run | D-REV-6 |
| F25 | Reference attachment retry loses targeted controls | Not re-run — functional | D-EVT-4 |
| F26 | Note-driven Person creation error boundary | Not reproduced | — |
| F27 | World location summary pairs different measures | Seen (N12) | D-WLD-5 |
| F28 | Connections page two misleading empty claim | Seen | D-WLD-5 |
| F29 | Non-owner model gate gives unavailable instruction | Not re-run | D-ONB-2, D-ROLE-1 |
| F30 | Restarted service shown as unavailable when session expired | Not re-run | D-ERR-2 |
| F31 | Delete wording contradicts tombstone semantics | Delete dialog now says "moves to Bin … can be restored for 30 days" (improved) | D-PRF-5 |
| F32 | Deleted people filed under Archived and dead-end | Bin collection observed with the deleted person | D-PPL-3 |
| F33 | Role-restricted controls do not explain themselves | Seen as Viewer | D-ROLE-1 |
| F34 | Access changes leave stale sessions | Not re-run | D-ROLE-2 |
| F35 | Required initial sighting of no-photo Person not surfaced | Not re-verified | D-PPL-5 |
| F36 | Encounter corrections save silently | Improved: saving a correction now shows "Event details corrected" and adds a history entry (`baseline/correction/3-after.jpg`) | D-EVT-5 |
| F37 | Backup list duplicates imports, mislabels origin | Not re-run | D-SET-2 |
| F38 | Clear discards review decisions | Seen (N01) | D-CHK-5 |
| F39 | Temporary passwords are not temporary | Forced password change observed on first sign-in of new accounts | D-SET-5 |
| F40 | Safety-copy banner is role-unaware | Partly fixed (#94) | D-SHL-4, D-ROLE-1 |
