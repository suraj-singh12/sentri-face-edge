# Master side-by-side video index (r2, then r1)

Current application on the left, r2 prototype on the right, 2560×800, same fictional dataset. Each step has a caption banner with its operation IDs. Scripted runs; every chapter finished with 0 script failures. Total 18:15.

Known labelling error: in `d8-attach.mp4` the last banner reads SHL-02; the operation is SHL-03 (notifications).

## `d1-profile.mp4` — Person profile: photos, faces, associations, references, Bin, merged (3:19, signed in as Administrator)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | PRF-05 · PRF-06 | Profile photos: read one photo's details, then make it the profile photo. |
| 0:18 | PRF-07 | Move a face to another person: choose the person and confirm. |
| 0:45 | PRF-08 · PPL-12 | Remove a face, find it under Deleted (Removed) faces and restore it. |
| 1:19 | PRF-10 | A person's sightings with filters. |
| 1:40 | PRF-12 · PRF-13 | Add a manual association with a reason, then remove it. |
| 2:08 | REF-03 · REF-04 | Recognition references: retire a reference, then restore it. |
| 2:30 | PRF-17 · PPL-11 | Delete a person (typed confirmation), find them in the Bin, and restore them. A person in the Bin cannot be opened. |
| 3:05 | PRF-21 | A merged record. Current app: listed under Archived but cannot be opened. Proposed: opening it leads to the surviving person. |

## `d2-check.mp4` — Check a photo: no faces, low quality, browse, skip, discard, reset (1:36, signed in as Operator)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | CHK-17 | A photo with no faces. Nothing is saved. |
| 0:11 | CHK-14 | The quality preference: off, then on again. |
| 0:16 | CHK-01 · CHK-15 · decision R2-1 | A photo with three faces. Current: Event details are required before results. Proposed: results first, compare without saving. |
| 0:33 | CHK-05 · r2 Browse People | Browse People for a different person, including people without a recognisable photo; inspect before choosing. |
| 0:50 | CHK-06 · CHK-07 | Create a person from a low-quality face. The quality decision is explicit. |
| 1:12 | CHK-09 · CHK-10 · CHK-11 | Skip one face, discard another, then change a decision. |
| 1:28 | CHK-13 | Leave without saving: reset and start again. No Event is written. |

## `d3-review.mp4` — Review photos: cancel, discard, resume, stale (2:07, signed in as Operator)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | REV-02 | Cancel processing while photos are being read. |
| 0:08 | REV-01 · r2 folder grouping | Start a review. Proposed: a folder with subfolders; grouping is suggested from the subfolders; a photo already in a finished Event is left out. |
| 0:34 | REV-08 (discard) | Discard one face group. Saved people stay. |
| 0:40 | REV-12 | Discard one Event draft. Current: dialog shown, then kept (single-Event session). Proposed: one of three Events is discarded. |
| 0:49 | REV-14 · AUT-04 · AUT-01 | Sign out, sign in again: the unfinished review is still there with its session ID. |
| 1:10 | REV-15 | Stale review. Current: not reproducible in one window (see register). Proposed: controlled simulation, Reload review. |
| 1:53 | REV-13 | Discard the whole session. |

## `d4-world.mp4` — World: Explore and Connections (r2 redesign) (2:08, signed in as Viewer)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | WLD-01 · WLD-02 · WLD-03 (r2 redesign) | Explore opens by default. Collections and the 7/30/90-day period. Proposed: compact left rail, canvas has priority. |
| 0:14 | WLD-04 … WLD-07 (r2 redesign) | Graph criteria: evidence kinds, minimum strength 2, weaker links on; Apply and Reset. |
| 0:28 | WLD-08 · WLD-09 | Select a person, inspect supporting proof, open one relationship's evidence, then the person's Events. |
| 0:45 | WLD-10 | Select a cluster: members, then its supporting proof. |
| 0:59 | WLD-17 | Empty collection: Recently seen with a 7-day period. |
| 1:11 | WLD-13 · WLD-14 · WLD-15 (r2 redesign) | Connections: scope filters, More filters, Overview / Clusters / Relationships / Patterns, totals and paging. |
| 1:32 | WLD-15 drilldowns | Nested drilldowns: person → relationship → basis, method, threshold, sample and limitations; a pattern. |
| 1:54 | WLD-12 | Narrow window (940 px). Current: Discover / Canvas / Details switch. Proposed: rail stays, inspector overlays. |

## `d5-events.mp4` — Events: participants, Attach Media, stale correction (2:49, signed in as Custodian)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | EVT-03 · EVT-04 | Open a multi-person Event. Missing time reads 'Time unknown'; no 'null' or technical placeholders. |
| 0:09 | EVT-09 · EVT-12 | Correct participants — add someone who was left out. Every new pair needs Include or Exclude before Save. |
| 0:59 | EVT-09 · EVT-13 | Correct participants — remove the wrong participant again. History keeps both corrections. |
| 1:44 | EVT-07 · REV-16 | Attach Media: choose photos, cancel; then (proposed) review the new faces and finish. Event details are not re-asked. |
| 2:20 | EVT-07 duplicate media | Exact media that is already in a finished Event is left out; nothing new to attach. |
| 2:34 | EVT-11 | Stale correction: the Event changed elsewhere. Proposed side is a simulated fault; current side not reproduced. |

## `d6-setup.mp4` — First launch, setup and sign-in states (2:34, signed in as Administrator)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | ONB-01 | First launch: create the owner (Administrator) account. Same four fields and rules. |
| 0:13 | ONB-02 | Set up face recognition. Current side: the development runtime has no model gate, so it is not shown. Proposed: full form, wrong-pair error, review, Activate. |
| 0:35 | ONB-03 | Set up a safety copy: folder, same-drive warning, recovery code shown once. (Skip needs the acknowledgment.) |
| 0:52 | ONB-04 | Offline licence activation. Current side: not reachable in the development runtime. Proposed: Machine ID, paste, invalid text, Activate. |
| 1:06 | AUT-03 | Change own password from the account menu: current, new (12+), confirm. |
| 1:27 | AUT-02 | Temporary password: an Administrator creates an account; that person must choose a new password at first sign-in. |
| 2:02 | AUT-05 | Session ended / signed in from another window: sign in again, 'Use this window'. Proposed side is simulated. |
| 2:18 | AUT-06 · AUT-07 | Access changed, and restart needed. Proposed side simulated; current side not reproduced. |

## `d7-mentions.mp4` — Navigation, mentions and roles (2:20, signed in as Operator)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | SHL-01 · SET-18 | Move between destinations as an Operator: the current app shows no Settings tab. Proposed (open decision): Settings stays, holding only personal General items. Sidebar collapses to icons and remembers it. |
| 0:17 | MEN-06 · MEN-07 | Edit a Person Note: remove one mention, edit the text around the others, save. |
| 0:48 | MEN-08 | Mention someone with no profile: offer to create them without a photo, then mention them. |
| 1:15 | MEN-09 · MEN-10 · EVT-05 | Read mentions; note evidence in connections; open a participant from an Event. |
| 1:25 | MEN-11 · MEN-12 | '@' in search fields does nothing. Merged person resolves to the surviving profile (proposed side). |
| 1:46 | PRF-22 | Manage faces: header shortcut today; the Photos tab in the proposal. |
| 2:01 | REV-17 · SET-18 | Roles: Viewer and Technician have no Review photos; Proposed: Viewer and Operator see only General (personal) in Settings. Proposed side switches role in the Prototype menu; current side stays Operator. |

## `d8-attach.mp4` — Attach Media to completion, archived graph nodes, notices (1:18, signed in as Operator)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | EVT-13 (1) | Attach Media: choose photos for a saved Event; Event details are not asked again; decide the first face. |
| 0:29 | EVT-13 (2) | Attach Media: remaining faces, relationship decisions, finish. The Event gains the photos atomically. |
| 0:49 | WLD-16 | Archived people stay in the graph but are inactive and cannot be opened from it. |
| 1:07 | SHL-03 | Notices bell. Proposed side also shows the message stack: severities, drag to move, 'Move messages back to the top right'. |

# R1 chapters (unchanged, in `../../2026-11-29-design-refinement-r1/video/`)

Where an r2 chapter covers the same operation, the r2 chapter is the valid comparison (the r1 prototype differed). In particular `c5-world` shows the rejected World design and `c6-settings` shows r1 Settings wording.

## `c1-check-viewer.mp4` — Check a photo — Viewer lookup (0:18)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | CHK-01 · CHK-18 | Viewer uploads one photograph to see whether the people in it are already known. |
| 0:05 | CHK-02 · CHK-18 · decision R2-1 | Current: Event details must be confirmed before any result is usable. Proposed: results first; nothing is saved. |
| 0:11 | CHK-03 · CHK-18 | Inspect the suggestion. Viewer cannot save in either design (capability: recognize, not add). |
| 0:15 | CHK-13 | Leave the photo. Nothing was written in either design. |

## `c2-check-operator.mp4` — Check a photo — Operator saves an Event (1:05)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | CHK-01 | Operator uploads one photograph. |
| 0:05 | CHK-02 · MEN-01 · decision R2-1 | Event details with an Event Note mention (@Kar → pick Karim Haddad). Current: before results. Proposed: after results, on Save. |
| 0:17 | CHK-03 | Inspect the suggestion for Face 1 before deciding. |
| 0:21 | CHK-04 · MEN-02 | Accept the suggested person; required 'with how many'; Sighting Note with a selected mention. |
| 0:31 | CHK-05 | Choose a different existing person for Face 2 (browse / search People). |
| 0:43 | CHK-06 | Create a new person from Face 3: Rank, Name, Country, Tag, count. |
| 0:53 | CHK-12 · REV-10 | Complete the review. Every face has a decision; the Event, sightings and connections are written together. |

## `c3-people-profile.mp4` — People and Person profile (1:39)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | PPL-01 · PPL-03 · PPL-04 | Browse People: scopes, grouping, filter and view density. |
| 0:10 | PPL-07 · MEN-04 | Add a person without a photo: Rank, Name, Country, Tag, Date, Time, Place, count, Event and a Person Note with a selected mention. |
| 0:30 | PPL-02 · PPL-06 · PRF-01 · PRF-04 · PRF-09 · PRF-11 · PRF-14 | Search, open a profile and walk every tab. |
| 0:46 | PRF-03 · MEN-03 · MEN-05 | Edit the Person Note: select @Leyla Demir (becomes a mention); literal '@Nobody' stays plain text. |
| 0:56 | PRF-02 | Edit profile details: Rank, Name, Country, Tag, Tags. |
| 1:02 | PRF-16 · REF-01 · REF-02 | Recognition references: Reference Only, 4 active at most, add / retire / restore. |
| 1:10 | PRF-15 | Open this person's connections graph. |
| 1:19 | PPL-13 · PRF-17 · PRF-18 · PRF-19 · PRF-20 | More actions (Copy ID, Merge, Delete), then Archive and Restore. |

## `c4-events.mp4` — Events and corrections (1:15)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | EVT-01 · EVT-02 | Browse and filter Events: date range and participant (all seven current filters are kept). |
| 0:09 | EVT-03 · EVT-04 | Open an Event: details, participants, Event Note and its selected mentions, media. |
| 0:15 | EVT-08 · MEN-01 | Correct Event details: Context, and an Event Note with a selected mention. Same fields; no 'reason' field. |
| 0:57 | EVT-09 | Correct participants: wrong person → correct person, remove, add. |
| 1:04 | EVT-10 | Correct relations between the participants (Include / Exclude per pair). |
| 1:11 | EVT-07 · REV-16 | Attach more photographs to this Event. |

## `c5-world.mp4` — World: Explore and Connections (0:54)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | WLD-01 | Open World. Explore is the default in both; default criteria are Seen together only, minimum strength 2, weaker links on. |
| 0:05 | WLD-02 · WLD-03 | Discovery collections: Frequent, Multiple locations, Recently seen, Clusters; period 7/30/90 days where it applies. |
| 0:17 | WLD-08 · WLD-09 | Pick a person: their neighbourhood is drawn and can be inspected. |
| 0:26 | WLD-04 … WLD-07 | Graph criteria are a draft: evidence kinds, minimum strength, weaker links — then Apply or Reset. |
| 0:40 | WLD-13 · WLD-14 · WLD-15 | Connections: scope filters and More filters, order, then Overview / Clusters / Relationships / Patterns, and Refresh. |

## `c6-settings.mp4` — Settings (1:23)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | SET-01 · SET-02 | Licence and activation: Machine ID, licence details, offline signed-licence activation. |
| 0:06 | SET-03 … SET-07 | Safety copies (Backups): create, export with a passphrase, restore, import. |
| 0:24 | SET-08 … SET-11 | Accounts: add an account, change role, reset password, disable. |
| 0:36 | SET-12 · SET-13 | Integrity check, findings, merge history and deliberate recovery actions. |
| 0:50 | SET-14 · SET-15 | System details and changing the safety-copy folder. |
| 1:03 | SET-16 | Activity log: search, level / event / time filters, pause, clear view, export, paging, detail. |
| 1:17 | SET-17 | About and support: email, diagnostic report, support package. |

## `c7-review.mp4` — Review photos — batch review (1:27)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | REV-01 | Operator adds several photographs for batch review. |
| 0:16 | REV-03 · REV-04 · REV-05 | Say whether the photos are one Event or several; leave a photo out or restore it. |
| 0:29 | REV-06 · MEN-01 | Event details come first in Review photos in both designs (context-first is retained here). |
| 0:42 | REV-07 · REV-09 | Look at the photo and compare before deciding. |
| 0:47 | REV-08 | Decide a face: choose an existing person; 'with how many' is required. |
| 1:00 | REV-08 (discard) | Discard individual faces that are not usable. Every face must end with a decision. |
| 1:19 | REV-10 · REV-11 | Relations, then Complete Review: one atomic save. |

## `c8-shell-lifecycle.mp4` — Shell, lifecycle collections, Event media, canvas (1:04)

| Time | Operations | What is shown |
|---|---|---|
| 0:00 | SHL-02 · SHL-03 · SHL-04 · SHL-05 | Shell: appearance, notifications, refresh, and (proposed) Find. |
| 0:12 | PPL-05 · PPL-08 · PPL-14 | People: sort, mark and unmark a favourite, refresh. |
| 0:25 | PPL-09 · PPL-10 · PPL-12 | Lifecycle collections: Archived, Bin with days left, Deleted (Removed) faces. |
| 0:36 | EVT-06 · EVT-12 | Event: media at full size and the correction history. |
| 0:48 | WLD-11 | World canvas: select a cluster, zoom, fit, reset. |
