# D1 — Coverage register

One row per surface of the current application. **Evidence** says how the row was established in this audit:

- **Runtime** — captured in the running app; the number is the image in `baseline/admin-1440x900-light/` (the same number exists in the other three Administrator sets).
- **Role** — captured in `baseline/role-*/`.
- **Source** — read from the frontend source and `docs/FEATURES_BY_TAB.md` at the baseline revision; not exercised.
- **Prior** — taken from earlier audit evidence on `audit/issue-6-current-experience`; not re-run.

**Proto** says whether the proposed treatment can be operated in the prototype (**Yes**), is shown but only partly simulated (**Part**), or is described in the handoff only (**Doc**).

## Shell

| Surface | Purpose / decision supported | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| Top tab bar (6 destinations) | Move between jobs | Always | Runtime 001 | Works; competes with sub-tabs | D-SHL-1 | Yes |
| Notifications menu | See what needs attention | Bell | Runtime 002 | Good after #94 | D-SHL-4 | Yes |
| Account menu (Change password, Sign out) | Session control | Avatar | Runtime 003; Role 40 | Fine | D-SHL-2 | Yes |
| "Create backup now" header action | Make a safety copy | Header (Custodian, Administrator) | Runtime 004 | Useful; permanent header weight | D-SHL-4, D-SET-2 | Yes |
| Theme toggle | Light/dark | Header | Runtime (dark sets) | Works; dark is an inversion | D-SYS-2 | Yes |
| Refresh | Reload data | Header | Runtime 001 | Operator should not need it | D-SHL-2 (removed; views stay current) | Doc |
| "Demo mode · Test results only" mark | Honesty about the dev runtime | Header | Runtime 001 | Keep for non-production runtimes | — | Part (prototype pill) |
| Keyboard navigation, focus order | Operate without a pointer | — | Source; Prior F02 | Tabs reachable; graph edges not | D-WLD-4, D-SHL-3 | Yes |

## Check a photo

| Surface | Purpose | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| Empty drop zone + quality switch | Start a check | Tab | Runtime 001 | Clear; four disabled buttons beside it | D-CHK-1 | Yes |
| Event details dialog | Record when/where | After upload | Runtime 005 | Works; modal before seeing faces | D-REV-2 | Yes |
| Results: faces, suggestion, actions | Decide who each face is | After details | Runtime 006, 008 | N01–N03 | D-CHK-1..3 | Yes |
| Browse People picker | Choose someone not suggested | "Browse" | Runtime 007 | Works (A-22 fixed) | D-CHK-4 | Yes |
| New Person form | Create from a face | "New Person" | Source; Prior | Long form | D-CHK-2 | Yes |
| Existing Person Sighting form | Confirm + note | Accept | Prior pass 2 | Works | D-CHK-2 | Part (note field omitted) |
| Clear | Abandon | Button | Runtime 009 | N01, F38 | D-CHK-5 | Yes |
| Viewer read-only state | Look up without saving | Viewer | Role viewer 10 | Buttons disabled, unexplained | D-ROLE-1 | Yes |
| No face / low quality / unsupported file | Recover from bad input | Upload | Source; Prior | Messages exist | D-SYS-9 | Part (sample "Blurred still") |

## Review photos

| Surface | Purpose | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| Empty state / upload | Start a batch | Tab | Runtime 010 | Clear | D-REV-1 | Yes |
| Group photos by Event (one / multiple, leave out) | Decide Event boundaries | After upload | Source; Prior; used while seeding data | Powerful, dense | D-REV-6 | Yes |
| Face-group queue, Review (exact) | Decide each face | After grouping | Source; used while seeding | Order not left-to-right; progress unclear | D-REV-1, D-CHK-1 | Yes |
| Relations (Include/Exclude per pair) | Decide which shared frames count | "Continue to Relations" | Source; used while seeding; Runtime 064 (same control) | N05 | D-REV-3 | Yes |
| Complete Review | Atomic save | Relations | Used while seeding | Works; no summary first | D-REV-4 | Yes |
| Unfinished session resume | Continue later | Tab | Prior; Role 41 | Works | D-CHK-5 | Yes |
| Discard face / photo / group / session | Remove from review | Queue | Source; Prior F14, F16 | Confirmations added (#178 branch) | D-REV-5 | Part (session-level) |
| Import retry / stale revision | Recover | Fault | Prior F08, F09, F15 | Not re-run | D-ERR-1 | Doc |

## People

| Surface | Purpose | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| Grid grouped by country | Browse | Tab | Runtime 011–012 | N06 | D-PPL-1 | Yes |
| Filter / Group / Sort menus | Narrow | Toolbar | Runtime 013–015 | Complete | D-PPL-1 | Yes |
| Ungrouped grid, list view | Browse densely | Menus | Runtime 016–019 | Good cards | D-PPL-1 | Yes |
| Card "more" menu | Act on one person | Card | Runtime 020 | N07 | D-PPL-4 | Yes |
| Search, no results | Find | Field | Runtime 021–022 | Works | D-SYS-9 | Yes |
| Collections: Favourites, No photos, Archived, Bin, Deleted faces | Lifecycle views | Statistic tiles | Runtime 023–027 | Tiles double as navigation | D-PPL-2, D-PPL-3 | Yes |
| Add person without photo | Record a known name | Add | Runtime 028 | F35 | D-PPL-5 | Yes |

## Person profile

| Surface | Purpose | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| Overview | Who is this | Card | Runtime 029–030 | Dense but useful | D-PRF-1, D-PRF-2 | Yes |
| Photos, photo viewer | See evidence | Tab | Runtime 031–032, 041 | Good | D-SYS-7 | Yes |
| Sightings / Events tabs | When and where | Tabs | Runtime 033–036 | Overlap (N08) | D-PRF-1 | Yes |
| Associations, Add association | Who they are linked to and why | Tab | Runtime 037–038, 051 | Evidence present, wording differs from World | D-LANG-1 | Yes |
| Activity | What was changed | Tab | Runtime 039–040 | Fine | D-PRF-1 (History) | Yes |
| Manage faces | Remove/restore face records | Header | Runtime 042 | Technical wording | D-PRF-3 | Part |
| Edit profile, Edit notes (@mentions) | Correct details | Edit menu | Runtime 043–045 | A-05 | D-PRF-2, D-PRF-4 | Yes |
| Manage Recognition References | Reference Only photos | Header | Runtime 046 | Correct rules, heavy wording | D-PRF-3 | Yes |
| More menu; Archive, Delete, Merge dialogs | Lifecycle | Header | Runtime 047–050 | Wording improved; duplicates (N07) | D-PPL-4, D-PRF-5 | Yes |
| Person Graph | See connections | Header | Runtime 052–053 | N14 | D-WLD-6 | Yes |
| No-photo profile, Add Face | Enrol later | People | Runtime 054 | Works | D-PPL-5 | Yes |
| Archived / merged / Bin profile | History and Restore | Collections | Runtime `baseline/gaps/profile-archived.jpg` (archived only); Runtime 026 (Bin list) | Restore is the header action; merged and Bin profiles not opened | D-PPL-3 | Yes |
| Role variants | — | — | Role 20–22 | Disabled, unexplained for Viewer/Technician | D-ROLE-1 | Yes |

## Events

| Surface | Purpose | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| List + filters | Find an Event | Tab | Runtime 055–056 | N09 | D-EVT-1 | Yes |
| Event detail | What happened, who was there | Row | Runtime 057–058 | N09 | D-EVT-2 | Yes |
| Correction and provenance history | Trust | Detail | Runtime 059; `baseline/correction/` | Good content | D-EVT-5 | Yes |
| Photo viewer | Inspect | Media | Runtime 060 | Fine | D-SYS-7 | Yes |
| Attach Media | Add photos to an Event | Detail | Runtime 061 | F07 | D-EVT-4 | Yes |
| Correct Event / Participants / Relations | Fix mistakes | Detail (Custodian, Administrator) | Runtime 062–064; mutation check | Three separate buttons | D-EVT-5 | Yes |
| Event delete / restore | Lifecycle | — | Source | Not exercised | D-EVT-5 | Part |

## World

| Surface | Purpose | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| Explore canvas, default strength 2 | See who is connected | Tab | Runtime 065 | N10, N11 | D-WLD-1..3 | Yes |
| Discover a person; discovery lists | Find a starting point | Left panel | Runtime 066–071 | Useful; jargon | D-WLD-3 | Part (Find + groups) |
| Evidence-type menu | Filter by kind of evidence | Panel | Runtime 068 | Works | D-WLD-3 | Yes |
| Strength 1 | Show weaker links | Panel | Runtime 072–073 | Works | D-WLD-2 | Yes |
| Inspector / proof | Why are they connected | Select | Runtime 074–075 | Good content | D-WLD-4 | Yes |
| Reset | Back to default | Panel | Runtime 076 | Works | D-WLD-3 | Yes |
| Connections view: summary, Clusters, Relationships, Patterns, More filters, person selected | Overview | Selector | Runtime 077–086 and `baseline/gaps/world-conn-clusters.jpg` | N12 | D-WLD-5 | Yes |
| Zoom, pan, fit | Navigate canvas | Canvas | Source | Present | D-WLD-1 | Yes |

## Settings

| Surface | Purpose | Reached from | Evidence | Assessment | Treatment | Proto |
|---|---|---|---|---|---|---|
| Licence & activation | Entitlement | Settings | Runtime 087–088 | Source runtime: not enforced | D-SET-1 | Part |
| Backups & restore; restore, delete, import dialogs; safety folder | Protect data | Settings | Runtime 089–090, 103–105, 110 | F11 | D-SET-2 | Yes (simulated) |
| User accounts; add, manage | Who can do what | Settings | Runtime 091–092, 101–102 | Clear | D-SET-3 | Yes |
| Integrity & recovery; run check; merge history | Health | Settings | Runtime 093–094, 106–109 | Technical | D-SET-1 | Part |
| System details | Support | Settings | Runtime 095–096 | Appropriate for Technician | D-LANG-2 | Yes |
| Activity log | Audit | Settings | Runtime 097–098 | N15 | D-SET-4 | Yes |
| About & support | Version | Settings | Runtime 099–100 | Fine | — | Yes |
| Role variants | — | — | Role custodian/technician 41 | Section lists differ by role | D-SET-1 | Yes |

## Gates and exceptional states

| Surface | Evidence | Treatment | Proto |
|---|---|---|---|
| Sign in | Role 01 | D-ERR-2 | Yes |
| Forced password change | Role 02 | D-SET-5 | Yes |
| "Your session ended — signed in from another window" | Runtime (seen during audit) | D-ERR-2 | Yes |
| "Use this window" single-window takeover | Runtime (seen during audit) | D-ERR-2 | Yes |
| First-run owner creation, backup gate | Runtime while creating the audit data | D-ONB-1 | Yes |
| Licence gate, model onboarding gate | Source; Prior F19, F29 | D-ONB-1, D-ONB-2 | Yes |
| Session expired, access changed, restart required | Source; Prior F30, F34 | D-ROLE-2, D-ERR-2 | Yes |
| Recovery mode / recovery kit | Source; Prior F17 | D-ERR-2 | Part |
| Auto-lock | Source | D-ERR-2 | Yes |
| Windows-specific installer, tray and file dialogs | Not covered | — | — |

## Not covered

Real recognition quality; Windows runtime; licensed-build licence enforcement; fault-injected recovery paths (listed as Prior above); screen-reader testing with assistive technology; any testing with human participants.
