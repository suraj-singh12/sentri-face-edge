# Final Product Finishing — Pass 1

Baseline `ebe7ba5604cfdcca0cbbd6edc38968eaf048b87b`, tree `8e1c66b2c935d990d8ec550432555509c433fa44`. Live named branch and PR #120 agreed at kickoff. Integration base `e7d22d2207ec77ae4c2efce9fcf82df0c949f6ad`. Frozen executable r4 `8bd4c8bcff903d5f40540825d64faa7582e4356a`. PR #121 was inspected read-only at `64ef1b7`.

Baseline ZIP hash verified (`7ae0f4ce16422e6af429d1e305b48c72c8740fac4299a0f578f25f7e1fb107e8`). Decoded all seven recordings and reviewed representative paired screens. Extracted recordings and contact sheets are under `/workspace/scratch/pass1-before*`. The prior 92-group reconstructed operation register is `qa-evidence/m8/operation-register.md`. The original 152-operation register was previously inaccessible.

| ID | Baseline finding and r4 reference | Status |
| --- | --- | --- |
| P1-01 | Recorded activation banners duplicated Settings context; shell bell lacks read/dismiss. r4 toolbar notifications | Bell read state, dismiss and action, plus contextual blocking connection and license. Compact Chromium read, dismiss, focus and action passed. |
| P1-02 | Generic Settings layout and density. r4 Settings destinations | Settings navigation, cards, inputs and diagnostic disclosure. All-section visual walk pending. |
| P1-03 | Account forms and controls need consistent Settings treatment. r4 accounts and add account | Create and manage dialogs, inline failures, roles preserved. Existing Administrator, disabled-account and role navigation case passed. |
| P1-04 | Repeated generic admission forms. r4 first run, sign-in, account and session prompts | Shared admission card layout and sign-in/locked state. Takeover and password cases pending. |
| P1-05 | Duplicated activation language and notices. r4 activation and licence | Contextual activation/status and detail disclosure. Signed activation/expiry walkthrough pending. |
| P1-06 | Backup controls and dialogs need r4 hierarchy. r4 Backup & Restore | Aligned backup summary, removed duplicate three-item teaser, left encrypted import/export and two-step restore in place. Encrypted restore, exact guard, cancellation and safety backup case passed. |
| P1-07 | Saturated, visually mismatched grouping buttons. r4 review grouping | Unified grouping mode controls. Regroup cancel, retry, reload and read-only browser case passed. |
| P1-08 | Event detail has flat action-heavy header. r4 opened Event | Matched the r4 Event split, with the photo on the left and title and metadata on the right. Compact layouts put the heading first. Framed media and added a sparse state. Detailed walkthrough pending. |
| P1-09 | Placeholder treatment differs from r4 library | r4-style initials, real photo and lifecycle states retained. People Show More browser case passed. |
| P1-10 | Flat, oversized header and incomplete hierarchy/counts. r4 Profile header | Rebalanced heading, photo and facts. Existing persisted and projected counts remain the authority. High-volume counts pending. |
| P1-11 | Generic empty tabs. r4 Profile tabs | Shared empty states for Photos, Sightings, Connections and History. Populated profile walkthrough pending. |
| P1-12 | Oversized red Skip action wrapper. r4 Safety Copy | Compact warning and acknowledgment, existing restricted selector and drive readiness. First-run setup and Settings walkthrough pending. |
| P1-13 | Large technical dialog in place of r4 Reference Photos | Centered r4-width Reference Photos dialog and square active/retired cards. Admission and quality semantics retained. Lifecycle walkthrough pending. |
| P1-14 | Generic modal in place of r4 Find palette | r4-style selection, category and destination icons. Existing keyboard, mouse, Retry, shortcut and focus case passed. |
| P1-15 | Settings hides lock for some roles and sign-out clears locally after failed revoke. r4 General | Lock calls existing logout authority and requires server confirmation. Chromium verified request failure, successful revocation, stale credentials receiving 401 and valid reauthentication. |
| P1-16 | Two-column horizontal cluster grid differs from r4 cards | Responsive cluster cards with authoritative metrics and member photos. World browse tests passed. |
| P1-17 | Verified Margaret Whitfield and archived Piotr Zielinski cards wrap unevenly. r4 cluster members | Three fixed member lines with accessible full text and separate status. Long-name and archived fixture checks pending. |
| P1-18 | Explanation collapsed initially. r4 expanded relationship Inspector | Expanded keyed relationship summary by default. Validate collapse and return. |
| P1-19 | Technical strings in evidence media. r4 evidence media | Evidence media record identifiers moved into disclosure. Evidence-to-Event workflow passed; verify disclosure. |
| P1-20 | Some World drill-downs show only forward continuation. Inventory and boundary verification pending | Bidirectional cursor paths in World drill-downs, including restored hierarchy. Inventory below. Full boundary evidence pending. |

Reconcile #115 during the later combined candidate by retaining its proof/receipt versus destination readiness distinction, retained recovery credentials and interrupted setup rules, archive verification and recovery lock order. Carry forward M8 restricted selector, mount revalidation and held destination. Shared frontend touchpoints are the shell, recovery gate, Settings and Safety Copy panel. Keep Pass 1 presentation separate from recovery authority.

## Verification and next action

- First focused Chromium run passed 9 cases (Find, grouping, People Show More, bounded World and compact toolbar). The log is at `/workspace/shared/downloads/pass1/focused-browser.log`.
- Local Vite build passed. Production candidate `f906f0d43910c277fb51b5ffb055f032ae5b5f4c`, tree `95cf56e96e5a26e89e6a059be19b8638b5b8e220`, generated assets tree `987426b6957f6f8f3746e35a8f95ce17b0745214`. Local only. Remote baseline unchanged. ESLint ran without errors and reported repository-wide warnings.
- Implementation and test edits are in the selected checkout. No candidate pushed. A second focused run passed six Chromium cases for lock, notifications, real cluster paging, role navigation, activation restriction and restore. Log `/workspace/shared/downloads/pass1/focused-shell-recovery.log`. Five more focused Chromium cases passed for five-role World read, Safety Copy drive selection, backup import retry, password change and active-window takeover. Event/Sightings/history boundary case passed. Nine selected Node World pagination contracts passed. One final source adjustment follows visual measurement of the Event split and Reference Photos grid. Final exact candidate recordings are under `/workspace/shared/downloads/pass1/candidate`. Earlier recordings in `final` and `recordings` are retained as diagnostics only. Next: validate final chapter logs, relaunch the recorder where scripts fail, index coverage and publish alongside exact hosted verification.

## Collection inventory in progress

| Surface | Backend and presentation | Disposition |
| --- | --- | --- |
| People library | Existing authorized People read model; opens in groups of 24 with Show More | Existing Show More case passed. Verify all filters, grouping, sorting and large data. |
| Events and Profile Sightings | `/api/encounters` opaque cursor, default 25 and server maximum 50, independent filter sets | Tested 27 finalized Events in both destinations. Verified distinct final-page records, Event return and Sightings filtering back to page one. |
| Person Overview | Three recent sightings, five connections and four photos are previews | Full tabs supply continuation; verify populated navigation. |
| Person Photos, Connections and History | Profile read feeds rendered tabs; investigate capped sources, raw history and role authority | Pending. |
| Review Photos | Queue session list, up to three cover images per session; actual media and review detail behind open | Pending fixture and navigation. |
| Find | Authorized bounded quick results for People (7), Events (6) and places (3) | Keyboard and direct navigation verified. Verify caps and complete-library routes. |
| World Explore, Connections and proof | Existing controllers use revision-bound pages for graph projections and evidence | Baseline later-page tests passed. Verify all collections and relationship proof. |
| World cluster, Person, Event and Evidence detail | Independent revision-bound collection pages; previous controls added with cursor history | Real 26-member cluster passed default-limit next/previous and keyboard focus. Need other detail collections and compact coverage. |
| User accounts | Existing authorized list in Settings | Verify list includes more than one screen and scroll through it. |
| Backups | Existing retained local catalog in Settings, all returned records in table | Removed duplicate latest-three summary. Verify viewing all retained records and operational access. |
| Activity and diagnostics | `/api/events` returns latest 80 session entries, table filters and pages locally. System details and integrity diagnostics need inventory | Make recent-window limit explicit and verify later rows. |
| Event correction history | Event detail currently indicates latest 100 operations and has no continuation | Existing protected read now serves older entries via a bounded cursor. Browser verified first/last and return with 101 journal operations. |

No Pass 2 started.
