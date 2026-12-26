# SentriFace Edge — Product Studio and UI/UX design authority

## Windows editions review, unreleased (#205)

The shared r4 setup gate and System details keep the same rows, status indicators, warnings and confirmation dialog. Edge explains permanence before confirmation. A protected library omits the change and rollback rows and dialogs from both the visual and keyboard paths. A paused library requests the original files and settings. Flex retains the administrator flows and compatibility checks. The role and usage restrictions apply to both editions.

Windows browser acceptance with synthetic data covered keyboard file choice and confirmation, invalid-file retry, Settings readiness, protected repair, replacement and rollback. Captures use the combined source application with #204 at 1440 and 390 CSS pixels. Final combined and installed review remains open. [Comparison and contact sheet](https://github.com/suraj-singh12/sentri-face-edge/tree/66364d5130189dfb20fb4d4417e93ca5539ae9da/evidence/issue-205/screens)

## Design authority

**Status:** The operator approved the operating charter on 2026-11-04 and subsequently froze r4 as the design authority for Issue #6. Implementation proceeds by separately authorized milestone.
**Source baseline:** `release-v2.0.0-hardening` at `0c5d451424f56ca236f921c08e3e4d6e09236458`.
**Durable work:** [#6 UI/UX refinement](https://github.com/suraj-singh12/sentri-face-edge/issues/6) records the approved r4 design and milestone authorization for work leading to [#5 release acceptance](https://github.com/suraj-singh12/sentri-face-edge/issues/5). [#4 Encounter Split/Merge](https://github.com/suraj-singh12/sentri-face-edge/issues/4) is deferred beyond v2.0.0.
**Complementary authority:** [FEATURES_BY_TAB.md](FEATURES_BY_TAB.md) owns implemented user features and permission boundaries; [DOMAIN_MODEL.md](DOMAIN_MODEL.md) owns identity/evidence semantics; [AGENTS.md](../AGENTS.md) owns contributor rules. This document is the **one canonical home for design process, accepted UI decisions, design coverage, and UI review evidence**, not a second issue tracker or source of domain truth.

## Final r4 corrections (#122, #6 M8)

The notification close icon has the accessible name **Dismiss notification**. It dismisses the individual message. The separate position reset applies to the stack.

The Person **Connections graph** follows r4's portrait graph: circular portraits with names, weighted edges, inactive people shown grey and not selectable, zoom/Fit and a person or connection Inspector whose evidence list opens the Event. Each **Recent sightings** row quotes that person's own Sighting Note. The **World cluster Inspector** follows r4's drill: three metric cards, a collapsed factual explanation, collection tabs with counts and compact rows; its activity figure is labelled **Event appearances** because a person counts once per Event. Supporting and Event **photographs** show the date, Event, place and a plain evidence sentence, never record identifiers.

**Review photos** never shows an empty queue: it says when a batch is opening, offers Try again when it cannot be read, opens Event details, then the next undecided face in photo order. A decided face shows **You chose: …** with Change; a skipped face shows **Left for later** with Decide now. Suggestions use r4's four **similarity bands** (strong, moderate, weak, very weak) mapped from the calibrated server tiers without numeric scores, with r4's decision stack and visible key hints. Paired form fields place hints under their inputs so they line up.

**Model setup** uses the shared admission gate and setup steps. Preserve safe selections after a failed check. A replacement requires administrator access, an eligible configuration and explicit confirmation. The current files stay active during preparation.

## Approved follow-up (#123, #6 M8)

The **comparison sheet** (A10) uses r4's `.insp-grid` proportions: a 150 px 4:5 face, a fixed 340 px photo stage (250 px in short windows, 215 px compact), a 230 px facts column and actions on the right. **Existing-person decisions** (A11) are inline in the face workspace, as in r4: identity with Change, optional Sighting note with selected mentions and the low-quality choice, then **Next face**. Production stages the decision on Next face rather than on "This is …", so the face strip shows the face decided only after Next face. **Use previous files…** (A13, unreleased wording) sits in System details → Face recognition and uses r4's caution confirmation. The **cluster Inspector** (A14) has r4's Members, Relationships, Evidence and Event contributions tabs. Two recorded deviations: Event rows open the saved Event through the existing contextual return instead of r4's in-drawer Event level, and pages hold 25 rows (the existing Members page size) instead of r4's 6. **Temporary names** (B1) use r4's confirmation copy and the r4 no-photo form hierarchy (title **Add a person without a photo**, Name before Rank, Event or occasion, Place seen, **Add person**). The **diagnostic report** (B2) keeps the existing About & support row and adds no screen. Final operator corrections: About & support uses r4's two Support captions word for word (A15), and the Review photos **Options** row is r4's row, **Prefer good-quality photos for recognition** with its caption on the left and a 34 × 20 switch on the right (A16). The Safety Copy drive selector keeps its approved difference from r4's folder browser ([#6 decision](https://github.com/suraj-singh12/sentri-face-edge/issues/6#issuecomment-7474994966)).

## Global Find and evidence wording (#6 M8)

**Find** in the shared toolbar opens a focused search palette from signed-in, eligible destinations. **Ctrl+Space** is the approved shortcut. The arrow keys move the selection, Enter opens it, and Escape closes the palette and returns focus to the opener. Results open a Person profile, a saved Event, or Events filtered by a place. Account, licence, model and protected dialog gates still apply. Back and Forward preserve the originating destination and its available context.

The toolbar groups navigation, context, Find, appearance and Notifications. In narrow World windows, the workspace selector stays with navigation and the shared actions use a second row with the Find shortcut visible. Contextual Retry handles a connection failure. Backups & restore in Settings and **Back up** in the backup recommendation are the shared backup entry points.

World Connections presents the applied scope, summary counts and concise collection rows. World previews share the representative photograph authority. The relationship Inspector shows a bounded list of actual, in-scope Source Events that support **Seen together** evidence. Evidence describes the recorded finding and shows originally recorded people alongside people after corrections. Note mentions retain their direction. Source records and photographs remain available through proof. On narrow windows the four collection choices wrap and stay visible. The evidence shortcut focuses Supporting photographs so keyboard users can continue to the viewer and return to the same photograph.

Connections relationship proof shares the Source Events list with the Explore Inspector. It opens the saved Event and restores focus to its original control when the operator returns to the same World scope.

Restoring a backup uses two steps. The first explains which records are replaced and requires explicit acknowledgment. The second requires exact `RESTORE` before submitting. Cancel at either step returns to Backups & restore. Check a photo retains **Quality** in the detected-face sort control (CHK-15). Developer recognition metrics are outside this operator workflow.

Person Graph and photo details share explicit record, recognition, evidence and quality wording. Contextual Back controls identify a linked workspace while the profile keeps its own return control.

[Terminology and paired comparison decision](https://github.com/suraj-singh12/sentri-face-edge/issues/6#issuecomment-7478972454) · [World and shell decision](https://github.com/suraj-singh12/sentri-face-edge/issues/6#issuecomment-7479614977) · [Find and toolbar decision](https://github.com/suraj-singh12/sentri-face-edge/issues/6#issuecomment-7479682114)

## Settings and application gates (#6 M7)

License & activation uses the same r4 field and action patterns for initial activation and administrator replacement. It displays the verified profile, type and validity. Civilian omits Rank and Country from the existing forms and advanced filters, preserving the rest of the r4 flow. In unenforced source development a simulated profile (#242) adds one **Profile** row under *Activation is not required* and one entry in the existing Notifications list. Neither presents a licence, ID, edition or validity.

In Edit face decision, a Defence operator can fill Rank and Country on either face of a shared new-person draft. Both faces retain their notes, mentions and quality decisions. The existing draft name and tag stay fixed while the faces share that identity.

Settings opens to General for signed-in roles. An installation awaiting licence activation opens to License & activation for accounts with access to that section. Section navigation exposes the operations allowed by each account's capabilities and becomes a horizontal rail in narrow layouts. General groups theme and session, with privacy and a lock action for accounts that have access to operational Settings. Backups & restore links to Safety Copy in System details where that section is available. Technical users retain diagnostic report and support package export in About & support.

First-run Safety Copy and Settings → System details share the D-R3-2 drive selector. An Administrator opens the selector, chooses an eligible connected drive, reads its managed `SentriFace Backup` destination and explicitly saves. Refresh checks for newly connected drives. Cancel preserves the current configuration and recovery code. Successful configuration presents the one-time recovery code and the same-drive warning when applicable. Owner setup, sign-in, required password change, recovery and model setup share the gate surface and theme tokens. See the [approved r4 design](https://github.com/suraj-singh12/sentri-face-edge/tree/8bd4c8bcff903d5f40540825d64faa7582e4356a/audit-results/issue-6/2026-11-30-design-final-amendments-r4) and the [approved Safety Copy decision](https://github.com/suraj-singh12/sentri-face-edge/issues/6#issuecomment-7474994966).

**Recognition setup (#202 and #207, unreleased).** The r4 gate leads with finding people and confirming matches. **Choose models…** opens a multiple-file picker. One file reveals **Add file…**. Two replace the instructions with a selection summary. Mark the selected purpose and licence with a filled circle. Show required fields before optional information. Keep the optional settings collapsed, restore secondary and help available. **Check files** prepares a pair for explicit confirmation. Cancel returns focus to **Check again**. Activation advances to Safety Copy when required.

Show readiness once in System details and preserve the research warning. Edge protection and Flex eligibility come from the edition backend. **Switch back?** uses the shared confirmation with Cancel focused. Return focus to the original action, or to Refresh after an uncertain outcome. Fixed instructions protect alerts, notifications, activity details and exports. Keep required notices and operator-authored records.

## World investigation (#6 M6)

Explore opens with Clusters. Its canvas shows the first ranked eligible cluster, with independently bounded member and relationship pages. Discovery selection and the Inspector begin empty. The rail distinguishes the applied evidence criteria from pending edits. The graph's weaker-link switch affects visibility. The Inspector shows authoritative counts, historical states and the evidence behind the selected item.

Explore keeps keyboard focus on the active discovery, member or relationship paging control while its request runs. Connections and relationship proof use the same focus retention. At either end of a collection, focus moves to the available direction in the same pager.

Explore and Connections retain independent scope. Both use a proof drawer with breadcrumb navigation, scrollable detail and a dedicated supporting-media route. Narrow windows use a dialog. A typed co-observation or finalized Sighting Note can lead to the saved Event. Back returns to the originating World workspace.

## Identification and review (#6 M3)

The Faces stage can return to Event details in Check a photo and Review photos. Reopening the form uses the saved metadata and retains every face decision. An edit to the occasion, location, time or context requires fresh relationship confirmation. Attach Media shows the finalized target Event and uses its existing correction route.

When a proof-only duplicate check finds a possible existing profile, its dialog takes focus above the new-person form. Escape or **Back to person details** returns to the entered details. The operator can use the existing profile or explicitly continue creating a Person.

Review photos provides **Back to grouping** before face review begins. The editor opens the current allocation. Allocation and Leave out / Restore edits remain local until **Confirm Event grouping**. Cancel returns to the previous draft. Confirmation commits membership, selection and Event-local identity groups together using the stored face vectors. Unchanged photograph sets retain their drafts and Event details even when reordered. Changed sets return to Event details for confirmation. Details can be retained from one overlapping draft, with an explicit source choice when entered details conflict. Each source can be used once. The editor identifies entered details that confirmation will remove. Changed drafts receive new IDs to reject delayed writes. The batch revision and operation receipt protect concurrent requests and retry after a lost response. Once any face decision, deferral or rejection starts, or an Event is finalized or closed, **View grouping** shows the allocation with its locking reason. Attach Media retains its targeted workflow. Face review, Relationships and completion continue serially through the existing per-Event authority.

Check a photo, Review photos and Attach Media share the notification dock. If the saved position would cover a visible control or the review progress indicator, the stack uses reserved space in the active workspace. A drag slides past protected controls and is saved only if the resulting position is clear. The temporary dock preserves the saved preference. It holds the stack steady through scrolling and checks the saved position again when the workspace, step or window size changes, or when a new stack opens. While the operator is hovering or focusing a docked message, return to the saved position waits until that interaction ends.

In compact grouping and Event-detail reconfirmation, notifications always reserve space below the step indicator and above the scrollable grouping content. The stack can scroll when several messages are active. Dragging is unavailable in this workspace, and resizing into it cancels a drag in progress. When the workspace closes or returns to desktop width, the saved position applies again if clear.

Known-person suggestions show the match tier, available sighting history and profile actions. The comparison sheet keeps the incoming face and saved reference at the same zoom. Switching between eligible suggestions updates the comparison before any decision is staged.

The Check a photo receipt recovers a committed Event after an interrupted completion response. All three Event review flows allow Back to faces before completion. The face editor opens the staged decision. Cancel returns to that decision. Save applies one revision-checked replacement. Changing the Person requires a fresh review of the Sighting Note and mentions. Relationships affected by that change require confirmation again. Relationship and finish screens pair the source photograph with the participant portraits, Event details and pair decisions. The photograph, numbered face strip and action footer stay in view while the inspector scrolls. The default notification stack reserves space above the photograph, or beside it in a compact stacked layout with sufficient width. Operators can still move the stack or consult notification history. Browse People uses compact profile rows, a selected-face thumbnail and separate inspection and selection actions. The new Person sheet retains the incoming face beside the name and rank. The inspection sheet opens the full People profile, with the current photo review retained. Saved Event receipts open the Event or a recorded Person. Check a photo also links to the unfinished Review photos count for operators with queue access.

Browse People on Check a photo results opens an inspection-only profile picker. Event registration reuses the Event review identity, pair decisions and completion transaction. Check and finish shows the staged details for one Event, including accepted and excluded faces, People and relationship decisions. A review with no applicable pairs goes directly to this summary.

Check a photo shows the selected face, possible identities and quality before Event entry. Save as an Event opens the existing Event form. Review photos shows preparation progress and cancellation in a focused sheet, then presents grouping, Event details, face decisions, Relationships and completion. Attach Media identifies the Event before upload, displays preparation progress and previews the actual new and conflicting photos. Review faces enters the same review at face decisions and retains its targeted recovery actions. Browser modification dates are informational. Reopened batches show dates as unavailable once the browser files are gone.

## Product aim and design rules

Make SentriFace **calm, professional, attractive, legible, efficient, reachable, predictable and dependable**. Common tasks should be effortless, advanced controls accessible when relevant, and the learning curve small. A clean interface is not one that hides capabilities or historical evidence.

1. **Extend existing work.** Inspect real running screens and repository sources; reuse existing React/Mantine components, navigation, controllers, backend commands, state, design tokens and correction/graph/provenance machinery before proposing anything new. Prefer to refine or relocate over duplicate. New surfaces require a justified user task and no viable existing owner.
2. **Optimize workflows.** Make the primary action and next step clear, use concise task-language labels, useful defaults, strong information hierarchy, appropriate density, stable placement, immediate feedback, and progressive disclosure. Never trade away recoverability, permissions or evidence to make a screenshot look minimal.
3. **One coherent system.** Use consistent hierarchy, spacing, typography, control anatomy, states, focus behavior and navigation across People, Review, Recognition, Events, World, Settings and onboarding. Treat macOS and Windows with equal care; use platform conventions where relevant rather than copying Apple visuals blindly.
4. **Accessible by design.** Keyboard traversal, visible focus, screen-reader labels, contrast, zoom, reduced motion, resizable windows and realistic laptop dimensions are part of design—not late QA.
5. **Preserve trust.** Clearly distinguish suggestions from decisions, drafts from final authority, original history from corrected state, view-only controls from mutations, and reversible from destructive operations. The application is offline and security/authority boundaries stay unchanged unless separately approved.
6. **Make completeness inspectable.** Every entry point, command, nested state and failure mode gets an explicit preserve/refine/move/defer decision and a test or justified gap. No silent disappearance of features, permission-based paths or secondary recovery controls.
7. **Implement within the approved design.** New designs and material deviations require approval. Routine refinements and regression fixes follow the decision boundaries in the [repository instructions](../AGENTS.md#decision-boundaries). #6 sets common UI language and inventories safe future entry points for #4. #4 separately owns Split/Merge domain policy and implementation and requires operator authorization to resume.

**Event times are never invented (#56).** Show an Event's date and time only as recorded, through the shared Event time formatter: unknown times read `Time unknown`, approximate times read `About HH:MM`, a missing date reads `Date unknown`, and summary dates show the date only. Never run a date-only value through a clock conversion or substitute a record's creation time. Genuine system timestamps keep their clock time.

**Reference principles:** Apple's [design principles](https://developer.apple.com/design/human-interface-guidelines/design-principles/), [macOS guidance](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos/), [menus](https://developer.apple.com/design/human-interface-guidelines/menus), and [layout](https://developer.apple.com/design/human-interface-guidelines/layout). Adapt familiarity, agency, purpose, simplicity, platform fit, craftsmanship and safe recovery—not visual imitation.

## Product Studio: roles and accountability

This is an **operating model of review disciplines, not a claim that actual Apple employees or continuously running independent agents exist**. A single assistant/Codex run may perform several documented perspectives; independence must be earned with separately stated evidence, counterexamples and failure tests, not eight fictional votes.

| Responsibility | Owns the review question | Required evidence |
| --- | --- | --- |
| **Operator / product owner (human)** | Are purpose, scope, priorities and final design right? | Explicit approval of each bounded screen/interaction design and its material tradeoffs |
| **Product and engineering lead (coordinator)** | Is there one coherent product, complete scope and a traceable decision? | User-journey inventory, conflict resolution, approved issue scope, issue/PR gates |
| **Product/interaction design** | Are tasks discoverable, flows clear, controls correctly placed? | Current-vs-proposed flow, navigation hierarchy, user task steps, exception paths |
| **Visual/interface design** | Are typography, density, contrast, rhythm and states coherent? | Screen variants, existing token/component reuse, visual comparisons |
| **Accessibility/usability** | Can every operator understand and reach it without a mouse or visual guesswork? | Keyboard/focus/label/contrast/zoom, realistic laptop and role-state cases |
| **Frontend/platform engineering** | Can existing components/state deliver it reliably across Windows/macOS? | Source-backed reuse map, responsiveness, rendering, persistence, performance |
| **Domain/data architect** | Does it respect canonical identity, Encounter, evidence, corrections, journaling and provenance? | Authority map, read/write separation, cross-feature effects, rebuild/restart risks |
| **Privacy/security engineering** | Are destructive actions, permissions, offline data and recovery safe? | Capabilities, threats, least privilege, confirmation and failure boundaries |
| **QA/red team** | What breaks under real users, long data, stale state, errors, conflicting operations or recovery? | Independent counterexamples, test matrix, actual-run screenshots/traces, regressions |

**Operating constraints:** The coordinator consolidates findings; the operator makes product decisions; Codex inspects/implements only an approved scope; QA challenges claims before acceptance. Roles do not independently alter GitHub, merge code or silently approve one another. For consequential domain and security changes, apply explicit adversarial review and record the evidence that could falsify the proposal. Prefer a small number of strong reviews over process theater.

## Decision and delivery gates

| Gate | Evidence/outcome | Stop condition |
| --- | --- | --- |
| **0 — Baseline** | Latest hardening SHA, canonical docs, existing screens/components/controller graph, relevant issue | Cannot identify current implementation or safe source authority |
| **1 — Complete inventory** | All routes, nested surfaces, actions, roles, states and cross-feature journeys mapped to source + real screenshot | Unmapped feature, permission path or consequential missing state |
| **2 — Multi-role design** | Coherent IA, Apple-inspired patterns, actual-screen-first editable Figcraft proposal, reuse map and #4 placement | An unreviewed policy, duplicative interface or unsafe consequence |
| **3 — Red team + decision** | Accessibility, domain, security, engineering and QA critique; disagreements and scope/alternatives resolved | Material risk unresolved; no operator approval |
| **4 — Operator approval** | Signed-off design and interaction scope in #6 or #4. Record accepted material changes here. | New design or material deviation lacks approval |
| **5 — Implementation** | Issue branch from latest hardening, one coherent PR, tests, docs, self-review, no accidental scope creep | Diff deviates from approved design/authority |
| **6 — Actual application acceptance** | Source-run/macOS/Windows as relevant, laptop screenshots, role/state/journey checks, CI and risk matrix | Feature orphaned, evidence obscured, state/performance/accessibility regression |
| **7 — Merge/release** | Explicit operator permission for PR merge; #5 qualifies the final integrated release | No automatic merge, release, tag or `main` change |

Each issue stays the **only task/work-status authority**. This page contains reusable design rules, approved decisions, evidence links and coverage—not a duplicate backlog. Codex updates existing canonical docs only when a decision changes; version only conceptual changes.

## Source-mapped UI inventory v0.1 — #6

This first pass inspected tracked source and [FEATURES_BY_TAB.md](FEATURES_BY_TAB.md) at the source SHA above. **It does not certify runtime completeness or visual quality.** Labels below describe implemented code paths, not approved redesign. Every row remains **runtime/role/state audit pending**, and any `Candidate` treatment is only a question to review.

| ID | Existing surface / task | Source owner and known paths | Preserve/consider in #6 | Audit state |
| --- | --- | --- | --- | --- |
| UX-00 | Startup, account sign-in, model admission, backup-readiness gate, license restriction | `SentriFaceApp.jsx`, `AuthGate.jsx`, `ModelGate.jsx`, `RecoveryGate.jsx` | Preserve safety barriers, blocked/ready/error/retry and primary next action | Source mapped; synthetic Linux runtime observed (#35); roles/platforms pending; one sign-in and one window: a new sign-in ends the old window ("You signed in from another window"), a second window shows "SentriFace is open in another window" with **Use this window** (reloading the active tab keeps its window: the tab names the window it replaces, and the first load re-checks for about 3 seconds behind "Opening the local vault..." before showing that screen, #72), and an Administrator-set password must be replaced on "Choose a new password" before the app opens (#54) |
| UX-01 | Global shell and navigation, Find, appearance, account menu, change password, sign out, notifications | `SentriFaceApp.jsx`, `FindPalette.jsx`, `constants.js` | Keep contextual recovery and the authorized backup pathways reachable | Frozen r4 and approved M8 toolbar decision |
| UX-02 | **Check a photo**: input, face choice, quality, identity accept/new/browse, defer/discard, finish, gallery | `RecognizeView.jsx`, `RecognitionFollowupForm.jsx` | Preserve proposal-vs-confirmed authority, image/face correspondence and follow-up states | Source mapped; synthetic Linux runtime observed (#35); roles/platforms pending |
| UX-03 | **Review photos**: image/folder sessions, progress, group selection, removed/finalized media, one/multiple Encounter plan | `QueueView.jsx`, queue controller | Simplify task progression without hiding consent, exclusions or resume | Source mapped; synthetic Linux runtime observed (#35); roles/platforms pending; nested-folder suggestions (picker and drop) use the server-reported uploaded subfolder (#53); Person Notes expose contextual Add/Edit actions while preserving the existing drawer and mentions (#6 A-12) |
| UX-04 | **Review photos** continued: Event form, per-face compare/resolve/defer, Relations include/exclude, complete/cancel, Attach retry/cancel | `QueueView.jsx`, `EncounterDetailsModal.jsx` | Preserve serial draft, independent decisions and atomic finalization | Source mapped; synthetic Linux runtime observed (#35); roles/platforms pending; Attach retry/cancel survive repeated failed retries with the real reason shown (#53); recognition review uses one same-size decision card with exact/strong/likely/possible badges, concise score evidence and distinct weak/no-match/manual states (#6 A-03) |
| UX-05 | **People library**: All People, Favorites, With photos, No photo, Archived, Bin and Removed faces | `PeopleView.jsx` | Search, priority/last-seen/country filters, grouping, saved sort, grid/list and incremental browsing in the current result set | M4 uses the r4 library hierarchy. Bin defaults to recoverable profiles. Expired profiles remain historical and cannot be restored. Event Deleted Profiles is empty pending #89. |
| UX-06 | **People profile**: Overview, Photos, Sightings, Connections and History, with entry points to Person Graph and World | `PeopleView.jsx`, `PersonGraphView.jsx` | Preserve cross-feature drilldown and return context. Sightings includes All, Present only, Mentioned only and Present + Mentioned, using the bounded Event read. Use separate keyboard controls for the Event and selected Sighting Note mentions. | M4 uses five r4 tabs and retains the staged originating workflow. |
| UX-07 | **People mutations**: create without photo, edit, Person Notes, favorites, reference-only enrollment/retire/restore, move/delete/restore faces | `PeopleView.jsx`, `RecognitionReferences.jsx` | Unify patterns and verify action/capability availability and originals | Source mapped; runtime pending |
| UX-08 | **People identity/lifecycle**: archive, restore, tombstone, canonical merge, conflict navigation, standing associations | `PeopleView.jsx`, `PersonGraphView.jsx` | Preserve confirmations, evidence lineage, historical read paths and recovery | Source mapped; runtime pending; Delete Person moves to Bin and Restore returns the person to Active; delete copy no longer says permanently (#47); independent deletion now carries a 30-day recovery deadline with remaining time and deadline-aware refresh while Bin is open, expired profiles cannot be restored, and a refused stale Restore refreshes the Bin (#90) |
| UX-09 | **Events** library, month groups, attributed photographs, viewer, Notes, Relations, history and Attach Media | `EventsView.jsx`, `EventPhotograph.jsx`, `AttachMediaButton.jsx` | Preserve applied filters, cursor, scroll and focus. Show exact collection, match, page and month counts. Verify source-specific geometry and distinguish attendance correction, sample removal and erasure. Keep the full-screen photograph viewer dark in both app themes and verify text, controls and keyboard focus against the rendered surfaces. | Frozen r4, M5 |
| UX-10 | **Events correction**: metadata, participant reassignment/add/remove, Relations INCLUDE/EXCLUDE | `EncounterManagementModal.jsx`, `EventsView.jsx` | Reuse existing correction forms; coordinate safe #4 entry point, not new policy | Source mapped; runtime pending |
| UX-11 | **World > Explore**: Discover, Canvas, Inspector, evidence criteria, period, weaker links, clusters, proof/selection | `WorldWorkspace.jsx`, `WorldExploreView.jsx`, `WorldExploreCanvas.jsx` | Retain Explore default and focused canvas/inspector controls | Source mapped; synthetic Linux runtime observed (#35); roles/platforms pending; Inspector counts are explicitly qualifying-only, focused People can show exact hidden-relationship reasons, and the visual-only control is **Weaker links in view** without changing graph semantics (#6 A-11) |
| UX-12 | **World > Connections**: original Current UI, Overview/Clusters/Relationships/Patterns, scopes/facets, nested Person/Event/Evidence and media views | `WorldWorkspace.jsx`, `WorldView.jsx`, `World*DrilldownView.jsx` | Keep full original functionality, separate UI/API default semantics | Source mapped; synthetic Linux runtime observed (#35); roles/platforms pending |
| UX-13 | **Settings**: License & activation, Backups & restore, User accounts, Integrity & recovery, System details, Activity log, About & support | `DebugView.jsx`, settings panels | Keep every capability-gated secondary destination; no false “all” view | Source mapped; synthetic Linux runtime observed (#35); roles/platforms pending; User accounts rows show a **Must change password** badge until an Administrator-set password is replaced (#54) |
| UX-14 | **Support dialogs/overlays**: backup confirmation, corrections, recognition/Reference, media preview, deletion, gallery, tooltip/popover | Shared components, `SentriFaceApp.jsx`, tab views and CSS | Audit overlay placement, focus trap/return, clipping, escapes, stacking | Source mapped; partially observed (#35); confirmations unified in one shared dialog (#57); runtime pending; toasts stack top right below the header, drag as one stack by any toast, stay in a browser-local saved spot, reset with the back arrow beside each toast's close button, and move clear of an open dialog (never drawn above it) (#58); non-blocking application warnings use a header notification button/popover, while connection and license-blocking states remain inline (#6 A-14) |
| UX-15 | **Cross-feature transitions**: Person → Graph/Events, Event → Person, World → proof/Event/Person, Attach → Review, Settings → recovery | Shell/People/World/Queue controllers | Keep state, back path, permissions, unsaved edits and refresh/restart behavior | Source mapped; runtime pending |

**Top-level navigation verified in source:** `recognize`, `queue` (requires `add`), `people`, `encounters`, `world`, `debug` (permission or license-gated). `world` opens Explore, then offers **Explore | Connections**; internal World API `view=CURRENT` remains the omitted-view default, not the UI default. `debug` Settings contains separately gated sections. The profile's implemented sub-tabs and action authority are listed in [FEATURES_BY_TAB.md](FEATURES_BY_TAB.md). This map is a **coarse register**; it must be expanded into a complete command/state ledger against the running application before Gate 1 is passed.

## Required coverage ledger for each ID (Gate 1 still open)

For every control, submenu, dialog, panel and journey record: **UI ID → task → entry point/back path → existing code/component → required capability → source data/authority → normal/empty/loading/disabled/error/success/stale/recovery state → role/laptop/theme/keyboard case → current screenshot → design decision (preserve/refine/move/defer, with rationale) → proposed Figcraft frame → implementation test → actual acceptance evidence**.

Must enumerate and test at least:
- Role variations: viewer/operator/admin capabilities, unavailable commands, license restrictions, model-not-ready, safety-copy requirements, disconnected/offline state, archived/deleted Persons and pending drafts.
- Layout/input variations: representative 1280×800, 1366×768 and 1440×900 laptop viewport (plus narrower resizable), light/dark, long names/notes/lists, keyboard-only, focus return, dialogs/popovers, scroll and zoom. Treat actual host/window size separately from CSS viewport size.
- Task variations: create/accept/cancel, repeat or retry, stale revision, conflict, restart/refresh, pending operation, destructive confirmation, source evidence, undo/repair when supported. Never promise undo where domain history does not support it.
- Cross-feature proof: identity corrections affect effective reads/World/Events/Person Graph without rewriting source history; Reference Only never creates an occurrence; Event note mentions do not imply presence; Attach does not invent a new Encounter.
- Live screenshot proof: default/selected/empty/dense/overlay states. Both Windows and macOS; note any unavailable environment or genuine data. Do not use a mock screenshot as acceptance evidence.

**Source findings, not approved design changes:** `PeopleView.jsx` is a large surface with multiple profile modes; `QueueView.jsx` contains nested multi-step review; `WorldView.jsx` has advanced filters in a popover; `WorldExploreView.jsx` has Discover/Canvas/Inspector and supporting proof; `DebugView.jsx` gates sections by capabilities; `sentriface-interface.css` includes multiple responsive breakpoints. These warrant review for information density, overlap, focus and consistency; source alone does **not** prove defects.

### Open verification gaps (must not be marked complete)

1. No fresh in-session runtime screenshot traversal of every UX-00…UX-15 state on Windows/macOS is evidenced by this design audit. The previous World screenshots cover only that narrow view.
2. Deep-link behavior for World was not independently tested in #31 and is not inferred here.
3. Accessibility keyboard/screen reader/zoom and small/large desktop acceptance are not yet systematically audited across all controls.
4. Exact per-role control coverage and failure/recovery journey enumeration require running the app and reviewing executable acceptance evidence.
5. #4 split/merge UI and domain semantics are **not implemented**; current Event correction and Queue grouping are the reusable starting points. No design of new mutations is approved.

### Synthetic runtime observations — takeover audit (#35, 2026-11-22)

Evidence was collected on `release-v2.0.0-hardening` at `b457f0a`, running `./run.sh dev` on Linux:
- synthetic whole-image detector and hash embedder;
- disposable authority, single administrator;
- Chromium at 1100×724 and 390×844, Day and Night.

This is runtime observation, not Gate 1 completion or acceptance. Not exercised: ONNX, real photographs, Windows/macOS, other roles, UX-07/08/10/15. Defects are tracked in [#36](https://github.com/suraj-singh12/sentri-face-edge/issues/36); none of the items below is an approved design.

| ID | Observed behaviour |
| --- | --- |
| UX-00 | Owner creation, safety-copy gate and recovery code worked. A folder on the system volume was accepted despite the "not on this computer's main drive" copy. The backup placeholder is a macOS path on Linux. Password show/hide toggles are not keyboard reachable. |
| UX-01 | The demo label is always visible. At 390 px the title overlaps the header icons and the tabs wrap. Lockout after five failures holds the sole administrator for 15 minutes. |
| UX-02 | Check a photo works end to end. **Complete Review stays disabled when every face is skipped or discarded.** The internal upload path is shown as the subtitle. Raw person IDs are shown. The Accept follow-up form opens below the fold. |
| UX-03 | Duplicate finalized media is excluded automatically. Photos are listed by hash filename, and the session by raw UUID. Unknown groups are titled "New Person" before any decision. |
| UX-04 | The Event details modal opens on the first group with no Cancel, and Escape does not close it. **With one drafted group and one skipped group, the deferred group is hidden and Continue to Relations stays disabled.** Group discard has a clear confirmation. |
| UX-05/06 | Library and profile render. The profile header has six actions; "Date & Time" shows `& -` when time is empty; Activity is empty after create and sighting; the Latest Sighting card has no focus ring. |
| UX-09 | Events list and detail render. Counts show "1 participants"; casing is mixed (UNKNOWN/unknown). A typed "Pune" was saved beside the existing "Pune HQ". |
| UX-11 | The Explore canvas and Inspector work. "Min. evidence strength" sits next to "Evidence · 1/3" and reads as conflicting. |
| UX-12 | Connections renders, but its copy uses developer terms ("revision-bound hierarchy", "Canonical people ordered by the backend"). |
| UX-13 | Integrity check passed and a manual backup was created. Copy says "ask P11-D". System details lists `detector.onnx`/`recognizer.onnx` while synthetic components are active. Validation failures are logged at ERROR level. |
| UX-14 | Native browser "Please fill out this field" bubbles are mixed with app banners. Discard actions with different scopes sit close together. |

## Shared confirmation dialog (#57)

Every destructive or important confirmation uses `frontend/src/components/ConfirmDialog.jsx`. Forms and required choices stay outside it: Merge, Move photo, Add person without photo, Event details and corrections, accounts, Change password, Browse People, previews, Unlock encrypted backup, and **Possible existing profile** (a required choice with no Escape).

Merge keeps its provenance warning and decision buttons visible while the review scrolls at desktop sizes. In a very short or narrow viewport, the dialog body scrolls so operators can reach the warning and both actions.

- **Anatomy:** a question title, one concise consequence line (about 1.5 lines), an optional item card (name and real date only), an optional note, an optional typed word, then **Back** (flow dialogs only, bottom-left), **Cancel** and the action (right). Labels are sentence case, verb plus object, matching the title.
- **Color has one meaning and is never the only signal:** red removes data or cannot be undone; orange is caution, reversible, or proceeds despite a warning; teal is safe (restore, create, activate); gray is Cancel, Back, Keep draft, Keep as proof only and neutral notes.
- **Closing:** Cancel, Escape or the top-right ×. Clicking outside never closes it.
- **Keyboard and focus:** focus starts on Cancel, or on the typed field. Enter runs the action only once the exact word matches (`DELETE`, `ERASE`, or the prepared recovery plan's phrase). Mantine traps focus and returns it to the opener.
- **While running:** the dialog stays open, the action shows a spinner, and Cancel, Escape, × and the typed field are disabled. Success closes it and keeps the existing toast. Failure keeps it open with the reason and **Try again**; "Nothing changed" is said only where the server guarantees it, and a timed-out request says the result is unknown.
- **Converted:** Delete person (list and profile), Restore from Bin, Archive, Restore, Remove face, Erase face, Discard session, Discard group, Cancel Attach Media (new confirmation with the current photo count), Create backup, Restore backup, Import anyway, Delete backup (replaces the browser prompt and the raw backup ID with the readable name, whether another verified backup remains, and typed `DELETE`), the prepared recovery action, Activate model, Use face despite a quality warning, and Add to a person the face resembles less. Server requests, operation IDs, revalidation, approved retention removals, plan tokens and stale-plan refusal are unchanged. Model activation still closes on refusal, because a refused plan cannot be retried.

The approved [#101](https://github.com/suraj-singh12/sentri-face-edge/issues/101) Move photo flow keeps the existing target selector. When Event Relations require a choice, the same dialog shows the affected Events with an unselected Include/Exclude control for each unresolved pair. Back returns to target selection. An expired review offers a fresh preview.

## Screen wording (#59)

- **Event** is the only on-screen name for a finalized occurrence and its draft (Discard Event, Correct Event, Group photos by Event, Event 1 of 2, Open Event). `Encounter` remains the internal, API and storage name. Some server error messages shown in the app still say "Encounter" and are not reworded yet.
- **Skip for now** postpones a face or group, and the item then shows as **Skipped** ("3 skipped", **Review skipped now (3)**). "Defer" is not used on screen. Recovery's "Skip the safety copy" means not making a backup, so it keeps its wording.
- **Restore** is for people. A backup row restores with the restore icon, whose tooltip is **Restore from Backup…** and whose accessible name adds the backup's date. Unavailable backups keep the tooltip that explains why.
- `frontend/tests/issue59-wording.test.mjs` fails if frontend source outside comments says "Encounter" or "Defer".

## Historical initial multidisciplinary review and proposal brief

- **Interaction:** Start with a feature-and-role inventory, top frequent tasks and information hierarchy; prevent an overdecorated redesign. Candidate: fewer competing primary actions per step. Must show how every existing action remains discoverable.
- **Visual:** Evaluate component tokens, hierarchy, compact density, responsive views and overlay anatomy against current screenshots. Candidate: align surfaces; do not impose a wholesale Apple clone.
- **Accessibility:** Audit keyboard, focus, headings and reduced window sizes before accepting hover/overlay designs. State evidence is missing today.
- **Frontend/platform:** Preserve React/Mantine shell, shared controllers, state retention and macOS/Windows source-development behavior; avoid duplicated graph/filter authorities.
- **Domain/security:** Do not redesign evidence meaning, biometric consent, rollback, permission gates or Split/Merge policy by inference.
- **QA red team:** Challenge “minimal” proposals that strand recovery, history, permission states or advanced graph controls; check long data and failure transitions.

**Original proposal brief:** current laptop screenshots and a *complete expanded UX-00…UX-15 control/state ledger*, priority-by-impact UX findings, an architecture/component reuse map, a Figcraft-first coherent proposal, red-team results and operator decision points. The original brief required stopping before implementation and a separate domain correction policy and UI interaction approval for #4. See above for the approved #6 design and #4 deferral.

### #115 safety status

The existing Backups & restore and Safety Copy surfaces consume backend
recoverability and maintenance outcomes. The existing typed deletion dialog
uses a current proof lookup to describe remaining managed recovery availability.
Duplicate import remains explicit and repeats consent if the planned removal
identities change. #115 adds no navigation or destination picker. Reconcile
these status messages with the restricted local-drive selector after M8.

P1.3 exposes **Restore from a backup…** to administrators from the existing
model setup gate when recognition is paused. It uses the same acknowledgment
and typed confirmation as Backups & restore. In the unreleased build, **Verify original files…**
keeps the two verification fields in their existing order. Both mask the values.
Recording the identity requires independent matching codes and an evidence reference.

## 3.1.0 pilot confirmations

**Activate this model?** explains that a library with saved embeddings requires the original detector and recognizer in the same embedding space. In **Delete this backup?**, a verified alternative still carries a caution because its content can be empty or older. Check the date and contents first. Both messages reuse the existing confirmation dialog. See the [operator guide](PILOT.md).

## 18 December 2026 · Pilot photo corrections (unreleased)

The Check a photo drop area forwards clicks to the single-photo picker through one handler. The existing button remains the keyboard target. Review photos uses a directory input without an image filter and a separate multiple-image button. During Faces in a multi-photo batch Event, More review actions opens Discard photo. The standard destructive confirmation shows the selected photograph, permits a different choice and blocks removing the last detected face. Face and group confirmations explain retained photographs. Attach Media retains its separate cancellation flow.

Settings → System details → Face recognition uses the shared Settings row surface around the Installed models definition list. Labels align with the action rows. Thin dividers separate entries. At pane widths up to 480 px, values sit below labels and actions below descriptions. Each role sees the fields supplied by its existing model status.
