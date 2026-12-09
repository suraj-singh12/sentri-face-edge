# D2 — Research synthesis and design strategy

Status: design evidence only. Nothing here is implemented. Sources are public guidance; each is applied to a concrete SentriFace surface observed in the D1 runtime audit (`../audit/`). Where a source is paraphrased from memory rather than quoted, that is stated in [sources.md](sources.md).

## 1. What SentriFace Edge is, in one paragraph

A single-operator, offline desktop tool for **deciding who is in a photograph and recording what that means**. The operator's work is a loop: bring in photos → look at each face → decide (existing Person, new Person, discard, later) → confirm the occasion (Event) → confirm which co-appearances count as relationships → later, look someone up, read their history, and understand who they are connected to and why. Every durable fact is an explicit operator decision; recognition only proposes. The cost of a wrong decision is high (a mistaken identity or relationship persists in the graph) and the operator may be non-technical and interrupted.

That makes it closer to Photos + Contacts + a case file than to an analytics dashboard. The design language follows from that.

## 2. Research findings, each tied to an observed surface

### 2.1 Apple Human Interface Guidelines (macOS)

| Guidance | What it says (short) | Observed in the current app | Applied as |
| --- | --- | --- | --- |
| Sidebars | Use a sidebar for top-level navigation among peer areas and collections; keep it persistent and collapsible. | Top tab strip *plus* a second left rail inside People and Settings; World has a third, different selector (Explore/Connections segmented control). Three navigation idioms for the same job. | One window sidebar holds destinations and their collections (People → Favourites, Archived, Bin…). Tabs are no longer used for primary navigation. |
| Toolbars | The toolbar holds the title, the few most-used actions for the current view, and search. Controls are grouped, not coloured. | Profile header has six actions in four visual styles (outlined, filled green, filled orange, text link, dropdown). Check a photo ends in four full-width coloured bars. | One toolbar per view: title + scope on the left, at most one primary action, a small set of secondary icon+label actions, the rest under a single "More" menu. |
| Split views / inspectors | Use list–detail–inspector for browsing collections and showing details of the selection without leaving context. | World Explore already has Discover / Canvas / Inspector. People and Events navigate away to a full page and lose the list. | List–detail kept where it helps comparison (Review, World, Events); People keeps a full-width gallery with a full-page profile, because the photo is the content. An inspector is used consistently for "what is selected". |
| Sheets and alerts | Use a sheet for a self-contained task attached to the window; alerts only for decisions with consequences; destructive button is labelled with the verb and is not the default. | Good base: typed `DELETE`, verb-labelled buttons ("Archive person", "Delete person"). But Event details, Browse People, Add account, Edit notes use four different overlay shapes (centre modal, right drawer, inline page). | Three overlay types only: **sheet** (a task), **alert** (a consequence), **popover/menu** (a choice). Existing confirmation semantics and typed confirmations are preserved exactly. |
| Colour | Use colour to communicate status and interactivity sparingly; never as the only signal; support Dark Mode with semantic colours. | Green is brand, primary action, selected tab, success, link, "Included" and country headers at once. Red is "Clear", "Discard", "Suspicious" and errors. | One accent for interactivity. Status has its own small semantic set with an icon or word each. Destructive colour reserved for destructive confirmation. |
| Typography | Use a small set of text styles with clear roles; prefer weight and size over colour for hierarchy. | Event detail is almost unstyled; People cards are dense with 5 text styles; uppercase chips everywhere. | Seven text styles (§4.3). Sentence case throughout; uppercase removed from chips. |
| Keyboard and focus | Everything reachable by keyboard; standard shortcuts; visible focus. | Tabs and buttons are focusable; no visible shortcuts; face decisions need the mouse. | ⌘1–⌘6 destinations, ⌘F search, arrow keys in galleries and face strips, Return = primary, Esc = cancel; a focus ring that survives both themes. |
| Feedback | Show status where the user is looking; prefer inline status to transient alerts for things that matter. | Toasts for "Identity decision saved to Event draft"; unfinished work is only visible on the tab that owns it. | Inline, persistent status for drafts ("3 of 4 faces decided"), sidebar badge for unfinished review; toasts only for confirmations that need no action. |

### 2.2 Nielsen Norman Group — complex applications and core heuristics

| Finding | Observed | Applied as |
| --- | --- | --- |
| *Visibility of system status* — users must always know where they are in a multi-step task. | Review photos has a three-step "Flow" card, but the real flow has five steps (upload, group by Event, decide faces, relations, complete) and the card does not say which decisions remain. | A step header in the Review workspace: Photos → Events → Faces → Relations → Finish, each with a count of what is left. |
| *Recognition rather than recall.* | Relations step lists pairs as text ("A ↔ B, Shared frame") with no faces; the operator must remember who is who. Event detail lists participants as plain text. | Every Person reference anywhere is a **Person chip**: face thumbnail + name + state. Relations are shown as two faces joined by a line, over the photo they share. |
| *Error prevention* over error messages; *help users recover*. | Strong: nothing is written before "Complete Review"; Bin with 30-day restore; safety copy before destructive actions. Weak: "Clear" (discard all work) sits beside "Accept" at the same size and weight. | Keep the authority model. Move session-level discard away from per-face actions and behind a confirmation that states what is lost. |
| *Aesthetic and minimalist design* — every extra unit of information competes with the relevant ones. | Six statistic tiles above the People gallery ("Added today 43"); raw UUIDs and JSON in the Activity log; ISO dates next to "Nov 29, 2026". | Remove tiles (counts live in the sidebar). One date format. Technical detail is one disclosure away, never the default. |
| *Consistency and standards.* | The same object opens differently by entry point: Person from People (page), from Check a photo ("View profile"), from World (inspector), from Person Graph (button). | One Person chip, one profile, one way back (window back button + breadcrumb). |
| Complex-app guideline: *support interruption and resumption; let users defer*. | "Skip for now" exists; drafts survive reload. But there is no single place that says "you have unfinished work". | Sidebar badge + a "Continue where you left off" row at the top of Review. |
| Complex-app guideline: *reduce clutter without removing capability (staged disclosure)*. | World Connections exposes ~12 filter controls at once; Explore exposes strength, evidence types, period, four discovery modes and a toggle before anything is drawn. | Defaults produce a useful picture immediately; filters collapse into one filter bar with a summary of what is applied. Strength default stays 2. |
| Complex-app guideline: *explain system reasoning in the user's terms*. | "0 qualifying relationships · 5 relationships below minimum strength · 1 relationship uses unselected evidence types" — accurate, but reads as a system message. | Plain sentence plus a one-click remedy: "Karim has 5 weaker links that are hidden. Show weaker links". |

### 2.3 Accessibility (WCAG 2.2 AA, applied to a desktop tool)

| Criterion | Observed | Applied as |
| --- | --- | --- |
| 1.4.1 Use of colour | Face boxes and Face 01–04 labels are distinguished by colour only; "Included/Excluded" by colour + word (good). | Face markers carry a number as well as a colour; every status has a word or icon. |
| 1.4.3 / 1.4.11 Contrast | Mint text on white (selected tab, country headers, "Open profile") and orange chip text are light. Measured values are recorded in the validation package. | Accent and text tokens chosen to meet 4.5:1 for text and 3:1 for control boundaries in both themes. |
| 2.1.1 Keyboard, 2.4.3 Focus order, 2.4.7 Focus visible | Reachable, but overlays differ in focus return, and the graph canvases are pointer-only. | Every graph has an equivalent list (already true for Associations; made explicit for World). Focus returns to the invoking control when an overlay closes. |
| 2.5.8 Target size | Card "…" and star targets are small and overlap truncated names. | Minimum 28×28 pt targets with spacing; the star moves into the card's action row. |
| 3.3.1–3.3.4 Errors | Field errors are inline and specific ("Country is required"). | Preserved; plus the form scrolls to and focuses the first error. |
| 2.3.3 / reduced motion | Minimal motion today. | Motion limited to 120–200 ms fades/slides; disabled under `prefers-reduced-motion`. |

### 2.4 Professional desktop applications used as references

Chosen because each solves a problem SentriFace has; none is copied wholesale.

| Reference | Problem it solves well | What is borrowed | What is deliberately not borrowed |
| --- | --- | --- | --- |
| Apple Photos (People & Pets, Review) | Confirming faces quickly; a library where the photo is the interface. | Edge-to-edge square face tiles, large confirm/deny, "review more" as a flow, calm chrome. | Automatic merging; SentriFace must never apply a proposal without a decision. |
| Apple Contacts / Notes | A person as a readable card; list–detail. | Profile as a calm document: identity, then notes, then history. | Free-form editing in place of audited corrections. |
| Finder | Sidebar collections, view switch (icons/list), path bar, Quick Look. | Sidebar + view switch + path bar; Space to preview a photo anywhere. | — |
| Apple Mail | Triage of a queue with a preview and clear per-item decisions. | Review photos as a triage list with progress and keyboard decisions. | Swipe gestures. |
| Lightroom Classic (Library, People view) | Dense photo grids, filmstrip, compare candidate vs. source. | Filmstrip of faces; side-by-side "this face / candidate" comparison at equal size. | Panel overload. |
| Linear / Things | Quiet typography, command palette, one accent. | ⌘K "Go to Person, Event or place"; restraint. | Web-app keyboard maximalism. |
| Maltego / i2 Analyst's Notebook / Obsidian graph | Link analysis: an edge must be explainable. | Selecting an edge lists the evidence behind it; node size and edge weight mean one thing each. | Free-form canvas editing — World stays a read projection. |
| macOS System Settings | Many administrative sections, mixed roles. | Sidebar of sections, grouped rows, status at the top of each pane. | — |

## 3. SentriFace design philosophy

Five principles, each with the test that tells us whether a screen follows it.

1. **The photograph is the evidence; show it large and keep it in view.** Test: on any screen where a decision is made about a face, the face and the photo it came from are both visible without scrolling at 1280×800.
2. **Suggest, never decide.** Recognition output is always phrased and drawn as a suggestion (candidate, similarity band), visually distinct from a recorded decision. Test: a screenshot of any state lets a stranger tell which identities are confirmed and which are proposed.
3. **One thing is asked at a time, and it is obvious what "done" means.** Test: each step has exactly one primary action, and a visible count of what remains.
4. **Every statement can be traced to its source.** Relationship → evidence → Event → photo, in at most three clicks, always the same way. Test: from any edge in World or Person Graph, reach the supporting photo in ≤3 clicks.
5. **Calm by default, complete on demand.** Rare, technical and destructive controls are present for the roles that hold them, but one deliberate step away. Test: the default view of each destination has ≤1 filled button and no red.

Plus one constraint that outranks the five: **nothing in the design changes what is authoritative** (identity, evidence, graph, permissions, licensing, encryption, offline). The design changes where things are and how they read, not what they do.

## 4. Strategy

### 4.1 Information architecture

Current: six top tabs — Check a photo, Review photos, People, Events, World, Settings — with secondary rails inside People and Settings, a view selector inside World, and Person Graph reachable only from a profile.

Proposed: one window with a sidebar.

```
SentriFace Edge
├─ Identify
│   ├─ Check a photo          (one photo, immediate answer)
│   └─ Review photos   ●3     (batches; badge = unfinished work)
├─ Library
│   ├─ People                 (All · Favourites · No photo · Archived · Bin · Removed faces)
│   └─ Events
├─ Connections
│   └─ World                  (Explore | Overview)   ← "Connections" view renamed in the UI only
└─ Settings                   (pinned to the bottom; sections by role)
```

- The six destinations and their order are unchanged; they are grouped by intent (identify → library → connections). No capability moves between destinations.
- People's collections move from an inner rail into the sidebar (visible when People is selected), removing the nested rail.
- Person Graph stays a view of a Person (profile → Connections tab → "Open full graph"), and is also reachable from any Person chip's menu. It is not promoted to a destination because it is a projection *of a Person*.
- World keeps Explore as the default and the strength-2 default. The second view's label is the one open naming question (see §5, T4).

### 4.2 Interaction language

| Element | Rule |
| --- | --- |
| Person chip | Face + name (+ state: archived / in Bin / merged / no photo). Click = open profile. Hover/Space = quick look. Archived and deleted chips are visibly inactive in graphs but still open the historical profile for roles allowed to restore, as today. |
| Photo | Click = viewer (zoom, face boxes on/off, "Open Event"). Same viewer everywhere. |
| Event chip | Occasion · date · place. Click = Event. |
| Suggestion | Dashed outline + similarity band word ("Strong / Moderate / Possible / Weak similarity"). Never a tick. Bands are similarity thresholds, not probabilities (the app already says so in System details; the design repeats it where the band is shown). |
| Decision | Solid outline + tick + who/when. Reversible only through the existing correction flows. |
| Primary action | One per view, accent-filled, bottom-right of a sheet or right of the toolbar. |
| Destructive action | Never in a default view. In a menu as plain text; in the alert as a red verb button; typed confirmation where it exists today. |
| Unfinished work | A persistent bar inside the task ("2 faces still need a decision") and a badge in the sidebar. |
| Empty / loading / error | Each destination has a designed version of all three; errors say what happened, what was not changed, and what to do. |

### 4.3 Visual system (summary; tokens in the D3 specification)

- **Type**: system UI font stack (`-apple-system, "Segoe UI", …`) — the product ships on Windows and macOS and must not bundle network fonts. Seven styles: Large title 26/32 semibold, Title 20/26 semibold, Headline 15/20 semibold, Body 14/20, Callout 13/18, Caption 12/16, Label 11/14 medium.
- **Colour**: neutral surfaces; one accent (a deeper teal derived from the existing brand green so that it passes contrast as text); semantic status (positive, caution, critical, info) used only with a word or icon.
- **Shape and depth**: 8 px control radius, 12 px card/sheet radius, hairline borders, one shadow level for overlays only.
- **Spacing**: 4 px base; 8/12/16/24/32 steps; content max-width for reading surfaces.
- **Density**: comfortable by default; galleries scale tile size (S/M/L) rather than changing layout.

### 4.4 What is reused

Existing Mantine 9 components, controllers and endpoints are the implementation substrate; the proposal is deliberately expressible as a Mantine theme plus recomposed views (see the implementation handoff). No new backend capability is assumed anywhere in the prototype.

## 5. Consequential choices, alternatives and trade-offs

| # | Choice | Alternatives considered | Decision and why | Cost accepted |
| --- | --- | --- | --- | --- |
| T1 | Primary navigation | (a) Keep top tabs, restyle. (b) Sidebar. (c) Sidebar + tabs inside destinations. | **(b)**. Six destinations plus People collections plus Settings sections is exactly the sidebar case; it removes the nested rails and frees ~50 px of height at 1280×800 for photos. | Largest structural change to the shell; operators relearn where the six names are (names and order are kept to limit this). |
| T2 | Profile as page vs. inspector | (a) Split view with profile in an inspector. (b) Full page. | **(b)** with a path bar and Back. A profile has photos, notes, sightings, connections, history — too much for a 320 px inspector, and the gallery wants full width. Quick look covers the "just peek" case. | Loses list context; mitigated by Back restoring scroll, filter and selection. |
| T3 | Face decisions: per-face action bar vs. inline on the candidate | (a) Keep global coloured bars. (b) Decide on the face card itself. | **(b)**. The action sits next to the evidence it applies to, so "Accept" can never be read as applying to the wrong face. | Needs a compact card; long candidate lists go to the Browse sheet as today. |
| T4 | Name of World's second view | (a) Keep "Connections". (b) "Overview". (c) "All connections". | **Recommend (b) "Overview"**, flagged for operator decision: PR #32 chose "Connections" deliberately, and the profile also has an "Associations" tab, which makes "Connections" ambiguous. The prototype shows (b) and labels it as a proposal. | Renames a recently chosen label; purely a UI string, internal identifiers unchanged. |
| T5 | Relations step | (a) Keep pair list with Include/Exclude. (b) Default-include with exceptions. (c) Pair list with faces and "Include all". | **(c)**. Every pair still needs an explicit decision (authority rule), but faces are shown and one explicit "Include all shown" action exists. (b) is rejected: a default would be an undeclared decision. | Still n(n−1)/2 rows for large groups; mitigated by grouping per photo. |
| T6 | Statistic tiles on People | Keep / remove / move. | **Remove**; counts already exist per collection. | Loses "Seen in last 7 days" as a number — kept as a filter. |
| T7 | Dark theme | Derive automatically / design explicitly. | **Design explicitly** with the same semantic tokens; photos sit on a near-black surface. | Two palettes to maintain. |
| T8 | Graph rendering | New layout engine / keep current projection and restyle. | **Keep the projection and its data contract**; restyle nodes (faces), edges (weight = evidence count), and fix single-node over-zoom. | Layout quality remains bounded by the existing engine. |

## 6. What this research does not establish

- No usability testing with real operators was performed. All findings come from inspection of the running application, the canonical documents and published guidance.
- Contrast and target-size statements are verified by measurement only where the validation package says so.
- The references in §2.4 are used as pattern sources from general knowledge of those products, not from a structured competitive study.
