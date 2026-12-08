# Final Product Finishing — Pass 1

> Superseded: this is Pass 1 history. The current execution record is `FINISHING-EXECUTION-STATE.md`.

Baseline `ebe7ba5604cfdcca0cbbd6edc38968eaf048b87b`, tree `8e1c66b2c935d990d8ec550432555509c433fa44`. Live named branch and PR #120 agreed at kickoff. Integration base `e7d22d2207ec77ae4c2efce9fcf82df0c949f6ad`. Frozen executable r4 `8bd4c8bcff903d5f40540825d64faa7582e4356a`. PR #121 was inspected read-only at `64ef1b7`.

Baseline ZIP hash verified (`7ae0f4ce16422e6af429d1e305b48c72c8740fac4299a0f578f25f7e1fb107e8`). Decoded all seven recordings and reviewed representative paired screens. Extracted recordings and contact sheets are under `/workspace/scratch/pass1-before*`. The prior 92-group reconstructed operation register is `qa-evidence/m8/operation-register.md`. The original 152-operation register was previously inaccessible.

| ID | Baseline finding and r4 reference | Status |
| --- | --- | --- |
| P1-01 | Recorded activation banners duplicated Settings context; shell bell lacks read/dismiss. r4 toolbar notifications | Bell read state, dismiss and action, plus contextual blocking connection and license. Compact Chromium read, dismiss, focus and action passed. |
| P1-02 | Generic Settings layout and density. r4 Settings destinations | Settings navigation, cards, inputs and diagnostic disclosure. All eight sections walked side by side. Viewer, Operator, Custodian and Technician scopes walked separately. |
| P1-03 | Account forms and controls need consistent Settings treatment. r4 accounts and add account | Create and manage dialogs, inline failures, roles preserved. Existing Administrator, disabled-account and role navigation case passed. Create and Manage were captured. |
| P1-04 | Repeated generic admission forms. r4 first run, sign-in, account and session prompts | Shared admission card layout and sign-in/locked state. Takeover, required password, own-password and expired-session Chromium paths exercised. |
| P1-05 | Duplicated activation language and notices. r4 activation and licence | Contextual activation/status and detail disclosure. Restriction, malformed token, ephemeral signed subscription and expiry exercised. |
| P1-06 | Backup controls and dialogs need r4 hierarchy. r4 Backup & Restore | Aligned backup summary, removed duplicate three-item teaser, left encrypted import/export and two-step restore in place. Encrypted restore, exact guard, cancellation and safety backup case passed. |
| P1-07 | Saturated, visually mismatched grouping buttons. r4 review grouping | Unified grouping mode controls. Regroup cancellation, retry, reload, rejection and read-only Chromium cases passed. See intake-events and review-edges. |
| P1-08 | Event detail has flat action-heavy header. r4 opened Event | Matched the r4 Event split, with the photo on the left and title and metadata on the right. Compact layouts put the heading first. Framed media and added a sparse state. Populated Event, attachments, photo evidence, corrections and historical continuation exercised. See intake-events and management. |
| P1-09 | Placeholder treatment differs from r4 library | r4-style initials, real photo and lifecycle states retained. People Show More browser case passed. |
| P1-10 | Flat, oversized header and incomplete hierarchy/counts. r4 Profile header | Rebalanced heading, photo and facts. Existing persisted and projected counts remain the authority. High-volume counts pending. |
| P1-11 | Generic empty tabs. r4 Profile tabs | Shared empty states for Photos, Sightings, Connections and History. Sparse and populated profiles captured with all five tabs. Record history includes profile notes, finalization and lifecycle. |
| P1-12 | Oversized red Skip action wrapper. r4 Safety Copy | Compact warning and acknowledgment, existing restricted selector and drive readiness. First-run recording exercises absent drive, refresh, revalidation, encrypted Save and Settings. Skip is recorded separately. |
| P1-13 | Large technical dialog in place of r4 Reference Photos | Centered r4-width Reference Photos dialog and square active/retired cards. Admission and quality semantics retained. Captured real preparation, confirmation, retirement and restoration. |
| P1-14 | Generic modal in place of r4 Find palette | r4-style selection, category and destination icons. Existing keyboard, mouse, Retry, shortcut and focus case passed. |
| P1-15 | Settings hides lock for some roles and sign-out clears locally after failed revoke. r4 General | Lock calls existing logout authority and requires server confirmation. Chromium verified request failure, successful revocation, stale credentials receiving 401 and valid reauthentication. |
| P1-16 | Two-column horizontal cluster grid differs from r4 cards | Responsive cluster cards with authoritative metrics and member photos. World browse tests passed. |
| P1-17 | Baseline Margaret Whitfield and archived Piotr Zielinski cards wrap unevenly. r4 cluster members | Three fixed member lines with accessible full text and separate status. Final cluster footage shows photographic and archived rows with consistent geometry. |
| P1-18 | Explanation collapsed initially. r4 expanded relationship Inspector | Expanded keyed relationship summary by default. Relationship proof, Source Event and return exercised. Preserves native disclosure behavior. |
| P1-19 | Technical strings in evidence media. r4 evidence media | Evidence media record identifiers moved into disclosure. Evidence-to-Event workflow and disclosure captured on the exact application. |
| P1-20 | Some World drill-downs show only forward continuation. Inventory and boundary verification pending | Bidirectional cursor paths in World drill-downs and bounded continuation in Event history. Verified Events, Sightings, history, World cluster, World Person/Event/media and Activity later records. See the inventory for remaining boundary cases. |

Reconcile #115 during the later combined candidate by retaining its proof/receipt versus destination readiness distinction, retained recovery credentials and interrupted setup rules, archive verification and recovery lock order. Carry forward M8 restricted selector, mount revalidation and held destination. Shared frontend touchpoints are the shell, recovery gate, Settings and Safety Copy panel. Keep Pass 1 presentation separate from recovery authority.

## Verification and next action

- First focused Chromium run passed 9 cases (Find, grouping, People Show More, bounded World and compact toolbar). The log is at `/workspace/shared/downloads/pass1/focused-browser.log`.
- Local Vite build passed. Production candidate `f906f0d43910c277fb51b5ffb055f032ae5b5f4c`, tree `95cf56e96e5a26e89e6a059be19b8638b5b8e220`, generated assets tree `987426b6957f6f8f3746e35a8f95ce17b0745214`. The generated tree identifies the application across the subsequent test, recording and evidence commits. ESLint ran without errors and reported repository-wide warnings.
- Implementation and test edits are in the selected checkout. No candidate pushed. A second focused run passed six Chromium cases for lock, notifications, real cluster paging, role navigation, activation restriction and restore. Log `/workspace/shared/downloads/pass1/focused-shell-recovery.log`. Five more focused Chromium cases passed for five-role World read, Safety Copy drive selection, backup import retry, password change and active-window takeover. Event/Sightings/history boundary case passed. Nine selected Node World pagination contracts passed. One final source adjustment follows visual measurement of the Event split and Reference Photos grid. Final exact candidate recordings are under `/workspace/shared/downloads/pass1/candidate`. Earlier recordings in `final` and `recordings` are retained as diagnostics only. Next: verify the final ZIP and its GitHub download, push once, observe exact hosted CI, then publish the Issue #6 and PR #120 checkpoint.

## Collection inventory in progress

| Surface | Backend and presentation | Disposition |
| --- | --- | --- |
| People library | Existing authorized People read model; opens in groups of 24 with Show More | Existing Show More case passed. Recorded continuation with more than 24 actual People. Group expansion tested. Other filters, sort orders and view modes are in prior coverage. |
| Events and Profile Sightings | `/api/encounters` opaque cursor, default 25 and server maximum 50, independent filter sets | Tested 27 finalized Events in both destinations. Verified distinct final-page records, Event return and Sightings filtering back to page one. |
| Person Overview | Three recent sightings, five connections and four photos are previews | Full tabs hold photos and connections. Sightings uses bounded Events continuation. Recent previews open their source record. |
| Person Photos, Connections and History | Profile read returns the existing authorized photos, relationships and history lists. Photos and Connections render their filtered records. History list renders all filtered operations and History card view navigates individually. | Walked populated and sparse variants. No new collection authority. |
| Review Photos | Queue session list, up to three cover images per session; actual media and review detail behind open | Folder and file ingestion, grouping, review entry and draft resume recorded. |
| Find | Authorized bounded quick results for People (7), Events (6) and places (3) | Keyboard and direct navigation verified. Projections are intentional. Find opens authorized profiles, Events and location filters. The regular People and Events destinations can browse beyond the quick results. |
| World Explore, Connections, clusters, patterns and relationships | Revision-bound cursors. Connections requests People 25, clusters 10, relationships 50 and patterns 10 per collection. Source Event previews show five and link into proof. | Existing current-snapshot navigation, repeated keyboard page turns, first/final focus and proof paging passed in Chromium. |
| World cluster, Person, Event and Evidence detail | Per-collection cursors. Cluster members 25 and relationships 50. Person Events 25 and relationships 50. Event participants 25, provenance 100, evidence 25, media 25. Individual evidence media 25. | Each has bidirectional replacement and restored cursor history. The 26-member cluster verified next, previous and focus. Separate Chromium data exceeded Person Events, Event participants and Event media defaults. It verified distinct later records, independent collection positions and return. Large-volume nested provenance and individual-evidence media remain unverified. |
| User accounts | Existing authorized list in Settings | Existing list has no data cap. Horizontal table scroll retains all columns in a narrow window. |
| Backups | Existing retained local catalog in Settings, all returned records in table | Default retention is 10. The table renders all records returned by the service, including safety/imported records. Created, imported, restored and deleted in Chromium. |
| Activity and diagnostics | `/api/events` returns latest 80 session entries, table filters and pages locally. System details renders its authorized summary, and integrity renders the bounded report | Recent-window limit is explicit. Fixture exceeded 80, then visited all four pages and reset filters. A truncated integrity report explicitly disables preparation. |
| Event correction history | Event detail currently indicates latest 100 operations and has no continuation | Existing protected read now serves older entries via a bounded cursor. Browser verified first/last and return with 101 journal operations. |

## Design authority and evidence

- Shell and Find follow r4 `core.js`. r4 `settings.js` governs General, accounts, activation, recovery and admission. r4 `identify.js` governs grouping. r4 `library.js` governs People, profiles, reference photos and Event detail. r4 `world.js` governs Connections, clusters and the relationship Inspector.
- The verified baseline ZIP supplies the before frames. The final review package matches screenshot names where the same state is available and includes the recording chapter timestamps.
- Exact candidate Chromium verification passed for Event viewer zoom, Event/Sightings/history continuation, connection evidence return, World Explore/Connections/proof keyboard paging and superseded Events search. The three Reference Photos frontend tests passed.
- Earlier extra fixtures and preliminary captures are retained locally for investigation. Only the `candidate` recordings use assets tree `987426b6957f6f8f3746e35a8f95ce17b0745214`.
- Outstanding checks will be listed next to the corresponding operation in the review index. Installed Windows, authorized production models and the unavailable original operation register are separate qualification boundaries. No Pass 2 started.

| Requirements | Before and after review pointers |
| --- | --- |
| P1-01 to P1-06 | `system-settings`, `account-settings`, `admission-edges`, `authorization`, `error-recovery`, `shell-recovery`, `management`. Prior ZIP supplied the activation and restore frames. |
| P1-07 to P1-11 | `intake-events`, `review-edges`, `grouped-face`, `people`, `photo-authority`, `management`. Compare the matched Grouping, Event, People, profile and Photos frames. |
| P1-12 to P1-15 | `first-run-drive`, `shell-recovery`, `photo-authority`, `check-edges`, `system-settings`, `admission-edges`. Compare paired Safety Copy, reference, Find and lock states. |
| P1-16 to P1-20 | `world`, `collection-pages`, `collection-audit`, `management`. Compare matched cluster, relationship, supporting-media and paging frames. The current cluster activity total counts members represented in scoped Events, including historical members. Lifecycle badges describe their current Person state. |

The package also preserves exact scope and revision checks, focused browser results and the code/asset verification checksums. Existing bounded recovery and production authorization continue to govern every operation.

Publication checkpoint. The review archive is retained at commit `c031408ad79c4fe1bf380cca9fe3be850ece55ed` and indexed by `qa-evidence/PASS1-REVIEW.md`. SHA-256 `9db172a3d4fd85fe529800b4f4cc0b41074c381f38250f0a4a4833c6c4278f6e`. The branch tip omits the archive blob and preserves the recorded production assets. The next action is to verify the remote HEAD and download, then wait for the automatic exact-candidate checks and post the Issue #6 and PR #120 checkpoint.

The first hosted run found a frontend assertion pinned to the superseded People card font weight. The revised assertion uses the approved weight and retains focus and badge checks. All three tests in that contract file passed locally. Git diff confirms the repair changes test and ledger content only. The pushed review ZIP and generated asset identity still apply.

The next hosted attempt exposed legacy assertions about role-independent Lock, the new notification component and the contextual activation message. The affected Settings and shell contract test files now verify the approved presentation and preserve their capability assertions. All 16 tests in those files plus the People name contract passed as a focused set. The production tree and review ZIP remain unchanged. Remote readback verified all 142 members. Issue and PR comments already hold the download link and will receive the exact hosted results.

The exact hosted Chromium job reported failure with only a generic annotation. Its detailed log redirected to storage outside the Cloud allowlist. A local replay passed all 20 smoke tests and reproduced a stale photo-filter empty-state assertion in the operator suite. The browser test now expects the current label and retains the filter state and focus checks. No recorded product code or asset changed. The remaining operator cases were replayed in focused diagnostic groups before requalification.
