# Implementation handoff (for use only after design approval)

Nothing in this document has been built in the product. It describes how the approved parts of the design could be delivered on the existing React 19 + Mantine frontend without changing the backend, schema, authority rules or API.

## Boundaries that do not move

- No change to `src/sentriface/` (engine, storage, API, backup, licensing). Every proposed screen reads and writes through the existing loopback endpoints and controllers.
- No new durable state in React. World and Person graph stay read projections; relationships stay derived from evidence.
- Recognition suggestions stay proposals. Finalisation stays one atomic operation with its journal entry.
- World Explore default minimum strength stays 2. Event date stays required and prefilled with today. "Time unknown" stays.
- Archive, delete (Bin), merge and erase keep their current semantics and confirmations.
- Role checks stay server-side; the UI only decides what to show.
- `src/sentriface/ui_static/` is rebuilt from `frontend/`, never edited by hand.
- Issues #4, #89 and #99 stay out of scope. The Event page reserves no UI for split/merge.

## What can be reused as it is

| Existing code (baseline `868f804`) | Used for |
|---|---|
| `hooks/useRecognizeController.js`, `useQueueController.js`, `useFileUploads.js` | Check a photo and Review photos workspace (data and commands unchanged) |
| `hooks/usePeopleController.js`, `useAppData.js` | People, profile, Events |
| `hooks/useWorldController.js`, `useWorldExplore.js`, `useWorldEvidenceController.js` | World Explore, Overview, inspector |
| `components/EncounterDetailsModal.jsx`, `EncounterManagementModal.jsx` | Event step fields; correction sheets |
| `components/ConfirmDialog.jsx`, `ToastStack.jsx` | Alert and toast vocabulary |
| `components/CountrySelect.jsx`, `SavedLocationInput.jsx` | Country and place fields (ranking from #92) |
| `components/AuthGate.jsx`, `ModelGate.jsx`, `RecoveryGate.jsx` | Gates (restyled, same logic) |
| `views/RecognitionReferences.jsx` | Reference photos sheet |
| `views/AccountsPanel.jsx`, `LicensePanel.jsx`, `RecoveryPanel.jsx`, `MachineProfilePanel.jsx`, `AboutSupportPanel.jsx` | Settings sections |
| `views/WorldExploreCanvas.jsx`, `WorldRelationshipProof.jsx` | Graph data and evidence list |

## New shared pieces to build once

1. **Design tokens** — the CSS variables in `prototype/css/app.css` (colour, type, radius, spacing, light and dark) mapped onto the Mantine theme.
2. **App shell** — sidebar, toolbar with back/forward and breadcrumb, attention menu, Find.
3. **Person chip / person tile / person node** — one component family (photo, name, state) for lists, chips and graphs.
4. **Photo with face boxes** — used by the review workspace, Event page and photo viewer.
5. **Review workspace** — two-pane layout, step line and footer, driven by the existing controllers.
6. **Evidence list** — one renderer for seen-together / mentioned / linked items, used in profile Connections, World inspector and Person graph.
7. **Sheet, alert (typed confirmation), menu, toast** wrappers.
8. **Date formatter** and **state wording** helpers.

## Proposed work packages (each is a separate issue, PR and approval)

| # | Package | Decisions | Depends on | Main risk |
|---|---|---|---|---|
| 1 | Tokens, dark theme, date/wording helpers | D-SYS-2, D-SYS-4, D-LANG-1/2 | — | Wording changes ripple into tests that match text |
| 2 | Shared person chip/tile and overlay wrappers | D-SYS-1, D-SYS-3 | 1 | Low |
| 3 | App shell (sidebar, toolbar, attention menu, Find) | D-SHL-1..4 | 1, 2 | Largest structural change; can be deferred while 4–9 proceed inside the current tab bar |
| 4 | People gallery and collections | D-PPL-1..5 | 2 | `PeopleView.jsx` is 2,569 lines; split before restyling |
| 5 | Person profile | D-PRF-1..5 | 2, 4 | Tab merge must keep every existing control reachable |
| 6 | Review workspace for Check a photo and Review photos | D-CHK-1..5, D-REV-1..6 | 2 | Highest-value and highest-risk flow; `QueueView.jsx` is 1,414 lines; finalisation tests must pass unchanged |
| 7 | Events list, Event page, corrections | D-EVT-1..5 | 2 | Low |
| 8 | World Explore, Overview, Person graph | D-WLD-1..6 | 2 | Photo nodes at scale: cap visible nodes, keep existing paging |
| 9 | Settings and role wording | D-SET-1..5, D-ROLE-1..2 | 1 | Showing General/About to Viewer and Operator is new exposure of a tab; needs explicit approval |
| 10 | Gates and exceptional states | D-ONB-1..2, D-ERR-1..3 | 1 | Must be verified on Windows packaging |

Each package: bounded issue review → operator agreement → branch from `release-v2.0.0-hardening` → `npm --prefix frontend test`, `npm --prefix frontend run build`, `python -m pytest -q` → update `docs/UI_UX_DESIGN.md` and `docs/FEATURES_BY_TAB.md` → runtime acceptance against the coverage register.

## Things the prototype simplifies

- Recognition, storage, backup, licence and model install are simulated. Timings, failure rates and large-library performance are not represented.
- The graph layout is a small deterministic layout for about 50 people; the product's paged Explore data needs its own layout limits.
- Fault states that need a real failure (stale revision, import retry, restart during review) are designed in words (D-ERR-1) and not simulated.
- Event delete/restore, Manage faces and Integrity checks are shown in reduced form.
- The prototype is plain HTML/CSS/JS for review only. None of its code is intended to ship.

## Decisions needed from the operator before any package starts

See "Open decisions" in the [decision register](../design/decision-register.md): sidebar vs. tabs, "Overview" vs. "Connections", "Watch" and "Safety copy" wording, removal of People statistic tiles, five profile tabs, and whether Viewer/Operator get a personal Settings page.
