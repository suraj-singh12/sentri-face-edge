# D3 — Decision register

Every entry is a **proposal awaiting operator approval**. None is implemented in the product. "Keeps" states what authority or behaviour is deliberately unchanged. "Reuse" names the existing code a future implementation would build on. "See" gives the prototype location (`prototype/index.html`, then the named place).

Rationale and alternatives for the consequential choices are in the [research synthesis](../research/research-synthesis.md) (trade-offs T1–T8).

## Shell and system

| ID | Decision | Why (finding) | Keeps | Reuse | See |
|---|---|---|---|---|---|
| D-SHL-1 | One persistent sidebar: Identify (Check a photo, Review photos), Library (People, Events), Connections (World), Settings at the bottom. Sub-destinations appear only inside their parent. | N16, A-23: up to three stacked tab rows; duplicate tab names | The six destinations, their order and internal view ids | `SentriFaceApp.jsx` view switch and Mantine `AppShell` | Sidebar |
| D-SHL-2 | Toolbar carries back/forward, a breadcrumb, and at most one primary action for the current view. | N01, N07 | All actions remain reachable (menus) | Existing controllers | Any view |
| D-SHL-3 | "Find" (⌘K / Ctrl K) jumps to a person, Event or destination. | Search exists only inside People/Events | Role visibility | People/Events list queries | Toolbar → Find |
| D-SHL-4 | Attention items (no safety-copy folder, recovery kit, unfinished review) live in the bell menu and as a small mark on Settings; each links to the exact setting. No permanent banners. | A-14, F21, F40, A-24 | Safety-copy warnings still raised | Header notifications menu (#94) in `SentriFaceApp.jsx` | Bell; Settings mark |
| D-SYS-1 | One overlay vocabulary: sheet (forms), alert (confirmation), menu, toast, photo viewer. Destructive alerts require the typed word. | Several dialog styles today | Typed confirmations for delete/restore/erase | `ConfirmDialog.jsx`, `ToastStack.jsx`, Mantine `Modal`/`Menu` | Person → More → Delete… |
| D-SYS-2 | Dark theme is designed, not inverted: photos sit on a near-black canvas, surfaces step up in lightness, status colours are desaturated. | N18 | Theme toggle and stored preference | Mantine color scheme, CSS variables | Toolbar moon icon |
| D-SYS-3 | A person is always shown the same way: photo + name, with a state word when archived, merged or in the Bin. Used in chips, lists, graphs. | N10, N13, F03 | Canonical resolution for merged records | `PersonName`, `SafeImage` in `components/Shared.jsx` | Any chip; World |
| D-SYS-4 | One date style ("28 Nov 2026"), relative words only for the last week, and "Time unknown" where no time was recorded. | N17, A-19, F01 | Unknown time is never invented | Shared formatter | Events list |
| D-SYS-5 | Layouts are specified for 1280×800 and 1440×900; decision panels keep their primary action visible without scrolling. | N19, A-24 | — | CSS grid | Resize to 1280×800 |
| D-SYS-6 | Country and place fields rank exact matches first and accept free text for places. | A-01 | Existing validation | Fix from #92 | New person sheet |
| D-SYS-7 | Every photo says where it came from: the Event and date, or "Reference only — not from an Event". | A-06, F12 | Reference Only has no Event meaning | Media provenance fields | Person → Photos; viewer caption |
| D-SYS-8 | Feedback appears next to what caused it; toasts only confirm completed actions and offer Undo where the action is reversible. | F04 | — | Mantine notifications | Archive a person |
| D-SYS-9 | Empty, no-results and loading are three distinct states with their own wording and next step. | F10, F28 | — | — | Prototype menu → Empty library; People search "zzz" |
| D-LANG-1 | One word per concept: **Event**, **Sighting** (a person in an Event), **Connection** (between two people), **Evidence** (seen together, mentioned in a note, linked by an operator). | N08, F13 | The three evidence types and their independence | Copy only | Person → Connections |
| D-LANG-2 | No system vocabulary in operator views (revision ids, limits, "qualifying", "bounded pages"). It moves to Settings → Technical details. | N11, N12, N14, A-07 | The values still exist for support | Copy only | Settings → Technical details |

## Check a photo and Review photos

| ID | Decision | Why | Keeps | Reuse | See |
|---|---|---|---|---|---|
| D-CHK-1 | Two-pane workspace: the photo with numbered face boxes stays on the left; the decision for the selected face is on the right; the footer always shows what is left and the Continue button. | N02, N19 | Serial per-face decisions | Recognition and queue controllers | Check a photo → Lobby camera still |
| D-CHK-2 | One affirmative button ("Yes, this is …"), with New person / Someone else / Skip / Not a usable face as quieter choices. Keys Y, N, B, S. | N01 | Accept, New, Browse, Defer, Exclude all remain | `RecognizeView.jsx`, `QueueView.jsx` actions | Faces step |
| D-CHK-3 | Similarity is one four-step band with one sentence, labelled "Suggestion". Never a percentage, never "match". | N03, A-03 | Proposals never write anything | Score bands from #93 | Faces step |
| D-CHK-4 | "Someone else…" lists everyone, including people recognition cannot suggest, clearly marked. | A-22 | #92 behaviour | Browse picker | Faces step → Someone else… |
| D-CHK-5 | "Clear" becomes "Discard" in the overflow menu, with confirmation; "Finish later" keeps the work in Review photos. | N01, F38 | Discard remains possible | Draft/cancel endpoints | Workspace "…" menu |
| D-REV-1 | A four-step progress line (Photos · Events · Faces · Relationships · Finish) with counts; each step says what is still needed. | N04, A-04 | Finalisation only when every face is decided | Queue group state | Review photos → Dock 7 camera export |
| D-REV-2 | Event details: title, date (required, prefilled today), time (optional → "Time unknown"), place, setting, "with about how many others" (optional, explained). | A-02, A-09, A-15 | **Date required and prefilled today** | `EncounterDetailsModal` fields | Event step |
| D-REV-3 | Relationships step shows each pair as two faces and a line, with Include / Exclude; "Include all" and "Exclude all" set every pair explicitly and each can still be changed. | N05 | Every pair still gets an explicit decision | Relations include/exclude | Relationships step |
| D-REV-4 | Finish step summarises exactly what will be saved, in one place, before the single "Finish review" action. | N04 | Atomic finalisation + journal | Complete Review command | Finish step |
| D-REV-5 | Discarding a photo, a group or a whole review asks once, names what is lost, and cannot be triggered by a mis-click next to Continue. | F14, F16 | Reference-aware cleanup | #178 confirmations | Workspace "…" menu |
| D-REV-6 | Photos from one folder are proposed as one Event; the operator can split or regroup before faces are reviewed. | F24 | One/multiple Encounter plan | Queue planning | Review photos → Events step |

## People, profile, Events

| ID | Decision | Why | Keeps | Reuse | See |
|---|---|---|---|---|---|
| D-PPL-1 | People opens as an ungrouped photo grid sorted by "Recently seen". Grouping (country, tag, role) is a choice, and groups open expanded. | N06 | All group/sort/filter options | People list query | People |
| D-PPL-2 | Statistic tiles are removed; counts appear on the sidebar collections (Favourites, No photo, Archived, Bin, Removed faces). | N06 | The same collections and counts | Collection filters | Sidebar under People |
| D-PPL-3 | Bin and Archived are separate collections; each card shows its state and, in the Bin, days left; Restore is the primary action. | F32 | Tombstone semantics, 30-day restore window | #90 recovery | People → Bin |
| D-PPL-4 | One action set per person everywhere (card context menu = profile More menu); favourite is the star only; archive/delete/merge live in More. | N07, A-17, A-18 | All actions | Existing commands | Profile "…" |
| D-PPL-5 | "Add person without a photo" explains that recognition cannot suggest them and offers the optional first mention. | F35 | NO_FACE lifecycle and Add Face entry | Add-without-photo form | People → Add person → Without a photo… |
| D-PRF-1 | Profile is a full page with five tabs: Overview, Photos, Sightings, Connections, History. The graph opens from Connections. | N08, A-16, A-23 | Every piece of content from the seven current tabs | Profile tabs/controllers | Any person |
| D-PRF-2 | Notes are on Overview with a visible Edit; typing @ offers people; only a person chosen from the list becomes a mention. | A-12, F05 | Unselected `@Name` is inert; mention is separate evidence | Notes editor from #95 | Karim Haddad → Notes → Edit |
| D-PRF-3 | Reference photos are managed in one sheet that states they are not sightings, shows the four-photo limit, and separates In use from Retired. | Reference authority rules | Cap of four, retire/restore history, acknowledgement | `RecognitionReferences.jsx` | Profile "…" → Reference photos… |
| D-PRF-4 | "Tag" is the single required label (Regular, Important, Watch) with one sentence of explanation; free-form labels are not shown beside it under the same name. | A-05 | Stored values unchanged (display wording only; "Watch" for the stored Suspicious value is an operator decision — see Open decisions) | Edit drawer | Profile → Edit |
| D-PRF-5 | Archive, Delete, Merge and Erase each state plainly what is kept and what stops, in the product's own terms. | F31 | Archive ≠ delete ≠ erase; merge keeps both records | Existing confirmations | Profile "…" |
| D-EVT-1 | Events is one list grouped by month with a search field, place filter and "more than one person"; each row shows the photo, title, date, place and the faces of who was there. | N09 | All current filters (available under Filter in implementation) | Events query | Events |
| D-EVT-2 | Event page: photo with face boxes on the left; facts, notes, people and history on the right; people are rows that open the profile. | N09 | Participants deduplicated by canonical person | `EventsView.jsx` Event detail | Events → Gate incident |
| D-EVT-3 | Setting ("Public / group") is shown as a neutral label only when known. | A-13 | Context enum | — | Events list |
| D-EVT-4 | "Add photos" on an Event opens the same review workspace, titled with the Event, and can only be finished into that Event or cancelled. | F07, F25 | Attach Media draft ownership | Attach flow | Event → Add photos |
| D-EVT-5 | Corrections (details, who is in it, relationships) are three sheets under one "Correct" menu; each asks for a reason, confirms on save, and appears in History immediately. | F36 | Correction history; other evidence untouched | `EncounterManagementModal.jsx` | Event → Correct |

## World and Person graph

| ID | Decision | Why | Keeps | Reuse | See |
|---|---|---|---|---|---|
| D-WLD-1 | Graph nodes are photos with full names; archived people are grey with a dashed ring and are not selectable. | N10, N13 | Archived = inactive node; one global graph | `WorldExploreCanvas` data | World |
| D-WLD-2 | When weaker links are hidden the canvas says how many, and offers "Show"; searching for a person with only weaker links explains why they are not shown. | A-11, F28 | **Default minimum strength 2** | Existing below-threshold counts | World hint pill; Find "Camila" |
| D-WLD-3 | Controls in plain words: "How strong a connection must be", "Kinds of evidence", "When"; changes apply immediately; "Back to standard view" resets. | N11 | Strength, evidence-type and period filters | Explore query params | World left panel |
| D-WLD-4 | Selecting a person or a line opens the inspector with the evidence list; each "seen together" item opens its Event and photo. Lines and people are keyboard-focusable. | F02 | Evidence independence | Inspector/proof endpoints | World → select a line |
| D-WLD-5 | The second World view is a readable summary: one sentence, then Groups, Connections and Repeat visits. No statistic tiles, no limits, no "measured patterns". | N12, F27, F28 | Same projection and data as today's Connections view | `WorldWorkspace` Current view | World → Overview |
| D-WLD-6 | Person graph is the person in the centre with their connections around them, the same node and inspector as World, and no revision chip. | N14 | Read-only projection | `PersonGraph` data | Profile → Connections → Open graph |

## Settings, roles, errors, onboarding

| ID | Decision | Why | Keeps | Reuse | See |
|---|---|---|---|---|---|
| D-SET-1 | Settings has its own short section list; sections a role cannot use are not shown, and a line says so. | A-20 | Capability checks | Settings tabs | Settings |
| D-SET-2 | "Safety copies": one status line, one "Make a copy" action, and a list that says when, why and by whom each copy was made. Restore is a guarded two-step flow. | F11, F37 | Encrypted backup/restore; safety copy before destructive actions; Administrator-only restore | `backup_service` UI | Settings → Safety copies |
| D-SET-3 | Accounts: one row per person, role described in a sentence, status in words; the last Administrator cannot be removed. | A-21 | Role model and server checks | Accounts tab | Settings → Accounts |
| D-SET-4 | Activity is a plain "who did what, when" list; levels and internal ids move to the exported support file. | N15 | Operation journal content | Activity query | Settings → Activity |
| D-SET-5 | Password rules are shown before typing and tick as they are met; temporary passwords force a change. | A-08, F39 | #54 forced password change | Password forms | Prototype menu → Must change password |
| D-ROLE-1 | A control a role cannot use is absent; where its absence would confuse (Viewer in Check a photo), a "View only" label explains it. Menus that mix roles show who can do it. | F06, F33, F29, F40 | Server-side authorisation | Capability flags | Prototype menu → Viewer |
| D-ROLE-2 | When access changes mid-session the operator gets a dedicated explanation and signs in again; unfinished review is kept. | F34 | Session invalidation | #54 | Prototype menu → Access changed |
| D-ERR-1 | A failed or stale action explains what changed and offers Retry or Reload in place; the error clears when the operator does something else. | F08, F09, F15 | Revision/idempotency checks | #179 | Described in handoff (not simulated) |
| D-ERR-2 | Session expiry, another window, restart-needed and recovery each have their own full-page state with one clear action. | F17, F30 | Single-window lock; recovery kit | Existing gates | Prototype menu → special states |
| D-ERR-3 | Validation messages are written for the operator; database or constraint text is never shown. | F22 | — | Error mapping | New person sheet (empty name) |
| D-ONB-1 | First launch is four named steps: Licence, Recognition, Administrator, Safety copy. | Gates today are separate screens without a sense of sequence | Offline licence, local model install, backup gate | Existing gates | Prototype menu → First launch |
| D-ONB-2 | Model install names the files in ordinary words and says what is missing; no file-system paths; non-administrators are told who can fix it. | F19, F29 | Local onboarding only, nothing downloaded | Model gate | Prototype menu → Recognition models missing |

## Open decisions for the operator

1. **World's second view name.** Proposed "Overview". Today it is "Connections" (PR #32). The profile also uses "Associations". The prototype uses *Connection* for a link between two people and *Overview* for the view. Keeping "Connections" for the view is possible but collides with that wording.
2. **"Watch" as the display word for the stored "Suspicious" tag.** Display-only. If not approved, the prototype wording reverts to "Suspicious" with no other change.
3. **"Safety copy" for "backup".** Display-only; "Backups" can be kept.
4. **Removing People statistic tiles** (D-PPL-2) rather than moving them.
5. **Five profile tabs** (D-PRF-1): merges Sightings+Events and moves Activity into History and Graph into Connections.
6. **Sidebar instead of top tabs** (D-SHL-1). The largest structural change; everything else can be adopted without it.
