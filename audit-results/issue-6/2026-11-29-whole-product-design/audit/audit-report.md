# D1 — Runtime audit of the current application

Baseline: `v2-hardening-followups` at `868f8046ad26614b6b7ac6c60009eb2f67cd6d75`. The frontend was built from that revision and served by the product's own loopback server on `127.0.0.1:8765`, against a disposable encrypted data directory. Nothing in this audit changed product code.

## How it was run

- **Detector seam.** No licensed recognition models are available on the audit machine, so the server was started through `tooling/multiface_server.py` (the same development seam used in runtime pass 2): each 240-pixel vertical strip of an uploaded image is reported as one face with a deterministic embedding. All storage, review, finalisation, graph and permission code is the real product code. Consequence: recognition *quality* was not evaluated; recognition *workflow* was.
- **Data.** One coherent fictional dataset was entered through the real UI (not by writing to the database): 42 active people from 26 countries (40 with photos, 2 without), 7 favourites, 3 archived/merged records, 1 person in the Bin, about 44 Events of which 20 have 2–5 people, 4 Reference Only photos, notes with linked mentions, 3 manual associations, and 5 accounts (one per role). Portraits are generated images of people who do not exist. The same cast is used by the prototype and the video.
- **Capture.** Automated Playwright sweeps of the Administrator path at 1440×900 and 1280×800, light and dark (100 states each; text outline of every captured state kept beside the image during the audit), plus one sweep per non-admin role. Images are in [`../baseline/`](../baseline/).
- **Limits.** Captured on macOS/Chromium only; Windows packaging, the native file chooser, and real model onboarding were read from source and prior evidence, not re-run. Two captures failed in every Administrator sweep for automation reasons (archived-profile locator, World Connections "Clusters" tab click intercepted by its label); those two states were then captured separately at 1440×900 light (`baseline/gaps/profile-archived.jpg`, `baseline/gaps/world-conn-clusters.jpg`). No human usability testing took place.

## Mutation check

One real Event correction was made through the UI as Administrator: the Event "Car park camera still" was retitled "Car park camera still (east entrance)". The app confirmed "Event details corrected", added an entry under "Correction and provenance history", and the new title was still shown after a full reload. Images: `baseline/correction/1-before.jpg`, `2-dialog.jpg`, `3-after.jpg`.

## What works well and must be kept

1. Review is genuinely safe: nothing reaches People, Events or World until every face is decided and the operator completes the review. Relations require an explicit Include/Exclude per pair.
2. Provenance is real and reachable: Event corrections keep history; relationships list their evidence; merge, archive and delete preserve history.
3. Role enforcement is server-side and the UI follows it (Viewer sees four destinations; destructive actions are absent rather than failing).
4. The single-window lock, forced password change and safety-copy-before-destructive-action behaviours all work as documented.
5. Photo cards in People and in Person Graph are the most legible representation of a person anywhere in the product.

## Findings from this audit (N-series)

Severity: **1** blocks or misleads a task · **2** slows or confuses · **3** polish.

| ID | Sev | Where | Observation | Baseline image | Treatment |
|---|---|---|---|---|---|
| N01 | 1 | Check a photo | Four full-width stacked actions (Accept, New Person, Skip, Clear) have equal visual weight; the destructive reset "Clear" is as prominent as the affirmative action and sits where a thumb expects "next". | `006-check-multiface-results` | D-CHK-2, D-CHK-5 |
| N02 | 1 | Check a photo / Review | The photo being judged scrolls away from, or is far smaller than, the decision controls; candidate comparison happens in a separate area from the evidence. | `006`, `008-check-face2` | D-CHK-1 |
| N03 | 2 | Check a photo | Similarity is presented with several simultaneous messages (badge, sentence, colour). | `006` | D-CHK-3 |
| N04 | 2 | Review photos | Progress through photos → Event → faces → relations is not visible as a whole; the operator cannot tell how much is left or why "Complete Review" is disabled. | `010-review-empty`, pass-2 A-04 | D-REV-1, D-REV-4 |
| N05 | 2 | Review / Event relations | Relations are a long flat list of name pairs with no faces; a 5-person Event produces 10 rows that must each be answered. | `064-event-correct-relations` | D-REV-3 |
| N06 | 2 | People | Default view is grouped by country with groups collapsed, so a 42-person library opens looking nearly empty; six statistic tiles take the top of the page. | `011-people-grid-country` | D-PPL-1, D-PPL-2 |
| N07 | 2 | People | Card menu and profile "More" menu offer different action sets; favourite and archive are each offered twice. (= A-17, A-18) | `020-people-card-more`, `047-profile-more-menu` | D-PPL-4 |
| N08 | 2 | Person profile | Seven tabs, two of which ("Sightings", "Events") overlap in meaning; "Associations" here vs "Connections"/"Relationships" in World. | `029`–`039` | D-PRF-1, D-LANG-1 |
| N09 | 2 | Events | Event detail is very tall; participants do not look interactive; filter form occupies the top third of the list. | `055-events-list`, `058-event-detail-full` | D-EVT-1, D-EVT-2 |
| N10 | 1 | World Explore | People are drawn as initials circles. Two different people share "MA"; long names are truncated. The photo — the product's primary evidence — is absent from its signature view. | `065-world-explore-initial` | D-WLD-1 |
| N11 | 2 | World Explore | System language in operator view: "Bounded pages; edges require both endpoints on the displayed member page", "qualifying relationships", "unselected evidence types". | `065`, `074-world-inspect-proof` | D-WLD-3, D-LANG-2 |
| N12 | 2 | World Connections | Generic person icons; five large statistic tiles; `backend_limit:25` shown to the operator; "No measured patterns." | `077-world-connections`, `083` | D-WLD-5 |
| N13 | 2 | World / Person Graph | Three different representations of a person (initials, icon, photo card) across three views of the same graph. | `065`, `077`, `052-person-graph` | D-WLD-1, D-SYS-3 |
| N14 | 3 | Person Graph | `Revision g155` chip; rigid cross layout; archived node drawn in warning orange although nothing is wrong. | `052-person-graph` | D-WLD-6 |
| N15 | 2 | Settings → Activity | Successful merges are listed at ERROR level; rows show raw internal identifiers. | `097-settings-activity` | D-SET-4 |
| N16 | 2 | Shell | Top tab bar plus per-view sub-tabs plus in-profile tabs give three stacked rows of navigation in some states; the same word ("Events") names two different tabs. (= A-23) | `035-profile-events` | D-SHL-1 |
| N17 | 3 | Whole app | Dates appear as ISO, as `mm/dd/yyyy` inputs and as relative text. (= A-19) | `055` | D-SYS-4 |
| N18 | 2 | Dark theme | Dark theme is a token inversion; photo-heavy views lose contrast between card and canvas, and warning chips become the brightest items on screen. | `admin-1440x900-dark/011`, `/065` | D-SYS-2 |
| N19 | 2 | 1280×800 | Review and Check panels become scroll-constrained; the primary action can be below the fold. | `admin-1280x800-light/006` | D-CHK-1, D-SYS-5 |

## Role paths

Observed in the real application by signing in as each account (images in [`../baseline/`](../baseline/) under `role-*`):

| Role | Destinations visible | Observed in the running app |
|---|---|---|
| Viewer | Check a photo, People, Events, World | Forced "Choose a new password" on first sign-in. No Review photos, no Settings. On a profile, Manage faces, Edit and Archive are shown **disabled with no explanation** (F33 still applies). Event page has no actions. Account menu: Change password, Sign out. |
| Operator | + Review photos | No Settings. Profile: Manage faces, Edit and Edit note enabled; Archive shown disabled. Event page: **Attach Media only — no corrections**. |
| Custodian | + Settings | Archive enabled. Event page: Attach Media, Correct Event, Correct Participants, Correct Relations. "Create backup now" in the header. Settings shows Licence and Backups only. |
| Technician | Check a photo, People, Events, World, Settings (no Review photos) | Profile edit controls disabled; Event page has no actions. Settings shows Licence, Backups, System details, Activity log, About. |
| Administrator | All six | All Settings sections including accounts, integrity and restore (the four Administrator sweeps). |

Two consequences for the design: Event corrections belong to Custodian and Administrator, not Operator, and the prototype follows that; and Settings is not reachable at all for Viewer and Operator today, so the prototype's personal "General" and "About" sections for those roles are a proposal (decision register, D-SET-1) that exposes no licence, backup or system information to them.

The role sweep outlines are summarised in the [coverage register](coverage-register.md). Where a role sweep could not reach a state automatically, the register says "source" rather than "runtime".

## Reconciliation with earlier findings

See [findings-reconciliation.md](findings-reconciliation.md) for F01–F40 and A-01–A-24.
