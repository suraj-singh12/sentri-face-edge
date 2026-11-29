# R5 — Comparative video index

Every chapter shows the **current application on the left** and the **refined prototype on the right**, at 1280×800 each, with the same fictional dataset, the same role and the same task. A caption bar names the operation IDs and the task. Left recordings are the real application running from source (`868f804`); right recordings are the HTML prototype in this package.

The recordings are scripted (Playwright); no person operated them and they are not usability evidence.

## c1-check-viewer.mp4 — Check a photo — Viewer lookup (Viewer, 0:18)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:05 | CHK-01 · CHK-18 | Viewer uploads one photograph to see whether the people in it are already known. |
| 0:05–0:11 | CHK-02 · CHK-18 · decision R2-1 | Current: Event details must be confirmed before any result is usable. Proposed: results first; nothing is saved. |
| 0:11–0:15 | CHK-03 · CHK-18 | Inspect the suggestion. Viewer cannot save in either design (capability: recognize, not add). |
| 0:15–0:18 | CHK-13 | Leave the photo. Nothing was written in either design. |

## c2-check-operator.mp4 — Check a photo — Operator saves an Event (Operator, 1:05)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:05 | CHK-01 | Operator uploads one photograph. |
| 0:05–0:17 | CHK-02 · MEN-01 · decision R2-1 | Event details with an Event Note mention (@Kar → pick Karim Haddad). Current: before results. Proposed: after results, on Save. |
| 0:17–0:21 | CHK-03 | Inspect the suggestion for Face 1 before deciding. |
| 0:21–0:31 | CHK-04 · MEN-02 | Accept the suggested person; required 'with how many'; Sighting Note with a selected mention. |
| 0:31–0:43 | CHK-05 | Choose a different existing person for Face 2 (browse / search People). |
| 0:43–0:53 | CHK-06 | Create a new person from Face 3: Rank, Name, Country, Tag, count. |
| 0:53–1:05 | CHK-12 · REV-10 | Complete the review. Every face has a decision; the Event, sightings and connections are written together. |

## c3-people-profile.mp4 — People and Person profile (Administrator, 1:39)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:10 | PPL-01 · PPL-03 · PPL-04 | Browse People: scopes, grouping, filter and view density. |
| 0:10–0:30 | PPL-07 · MEN-04 | Add a person without a photo: Rank, Name, Country, Tag, Date, Time, Place, count, Event and a Person Note with a selected mention. |
| 0:30–0:46 | PPL-02 · PPL-06 · PRF-01 · PRF-04 · PRF-09 · PRF-11 · PRF-14 | Search, open a profile and walk every tab. |
| 0:46–0:56 | PRF-03 · MEN-03 · MEN-05 | Edit the Person Note: select @Leyla Demir (becomes a mention); literal '@Nobody' stays plain text. |
| 0:56–1:02 | PRF-02 | Edit profile details: Rank, Name, Country, Tag, Tags. |
| 1:02–1:10 | PRF-16 · REF-01 · REF-02 | Recognition references: Reference Only, 4 active at most, add / retire / restore. |
| 1:10–1:19 | PRF-15 | Open this person's connections graph. |
| 1:19–1:39 | PPL-13 · PRF-17 · PRF-18 · PRF-19 · PRF-20 | More actions (Copy ID, Merge, Delete), then Archive and Restore. |

## c4-events.mp4 — Events and corrections (Administrator, 1:15)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:09 | EVT-01 · EVT-02 | Browse and filter Events: date range and participant (all seven current filters are kept). |
| 0:09–0:15 | EVT-03 · EVT-04 | Open an Event: details, participants, Event Note and its selected mentions, media. |
| 0:15–0:57 | EVT-08 · MEN-01 | Correct Event details: Context, and an Event Note with a selected mention. Same fields; no 'reason' field. |
| 0:57–1:04 | EVT-09 | Correct participants: wrong person → correct person, remove, add. |
| 1:04–1:11 | EVT-10 | Correct relations between the participants (Include / Exclude per pair). |
| 1:11–1:15 | EVT-07 · REV-16 | Attach more photographs to this Event. |

## c5-world.mp4 — World: Explore and Connections (Viewer, 0:54)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:05 | WLD-01 | Open World. Explore is the default in both; default criteria are Seen together only, minimum strength 2, weaker links on. |
| 0:05–0:17 | WLD-02 · WLD-03 | Discovery collections: Frequent, Multiple locations, Recently seen, Clusters; period 7/30/90 days where it applies. |
| 0:17–0:26 | WLD-08 · WLD-09 | Pick a person: their neighbourhood is drawn and can be inspected. |
| 0:26–0:40 | WLD-04 … WLD-07 | Graph criteria are a draft: evidence kinds, minimum strength, weaker links — then Apply or Reset. |
| 0:40–0:54 | WLD-13 · WLD-14 · WLD-15 | Connections: scope filters and More filters, order, then Overview / Clusters / Relationships / Patterns, and Refresh. |

## c6-settings.mp4 — Settings (Administrator, 1:23)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:06 | SET-01 · SET-02 | Licence and activation: Machine ID, licence details, offline signed-licence activation. |
| 0:06–0:24 | SET-03 … SET-07 | Safety copies (Backups): create, export with a passphrase, restore, import. |
| 0:24–0:36 | SET-08 … SET-11 | Accounts: add an account, change role, reset password, disable. |
| 0:36–0:50 | SET-12 · SET-13 | Integrity check, findings, merge history and deliberate recovery actions. |
| 0:50–1:03 | SET-14 · SET-15 | System details and changing the safety-copy folder. |
| 1:03–1:17 | SET-16 | Activity log: search, level / event / time filters, pause, clear view, export, paging, detail. |
| 1:17–1:23 | SET-17 | About and support: email, diagnostic report, support package. |

## c7-review.mp4 — Review photos — batch review (Operator, 1:27)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:16 | REV-01 | Operator adds several photographs for batch review. |
| 0:16–0:29 | REV-03 · REV-04 · REV-05 | Say whether the photos are one Event or several; leave a photo out or restore it. |
| 0:29–0:42 | REV-06 · MEN-01 | Event details come first in Review photos in both designs (context-first is retained here). |
| 0:42–0:47 | REV-07 · REV-09 | Look at the photo and compare before deciding. |
| 0:47–1:00 | REV-08 | Decide a face: choose an existing person; 'with how many' is required. |
| 1:00–1:19 | REV-08 (discard) | Discard individual faces that are not usable. Every face must end with a decision. |
| 1:19–1:27 | REV-10 · REV-11 | Relations, then Complete Review: one atomic save. |

## c8-shell-lifecycle.mp4 — Shell, lifecycle collections, Event media, canvas (Administrator, 1:04)

| Time | Operation / decision IDs | Task shown |
|---|---|---|
| 0:00–0:12 | SHL-02 · SHL-03 · SHL-04 · SHL-05 | Shell: appearance, notifications, refresh, and (proposed) Find. |
| 0:12–0:25 | PPL-05 · PPL-08 · PPL-14 | People: sort, mark and unmark a favourite, refresh. |
| 0:25–0:36 | PPL-09 · PPL-10 · PPL-12 | Lifecycle collections: Archived, Bin with days left, Deleted (Removed) faces. |
| 0:36–0:48 | EVT-06 · EVT-12 | Event: media at full size and the correction history. |
| 0:48–1:04 | WLD-11 | World canvas: select a cluster, zoom, fit, reset. |

## Coverage of the operation register

- Total running time: 9:09 across 8 chapters.
- Operations in the register: 152. Shown in a comparative chapter: 97.
- Not shown in video (55): ONB-01, ONB-02, ONB-03, ONB-04, AUT-01, AUT-02, AUT-03, AUT-04, AUT-05, AUT-06, AUT-07, SHL-01, CHK-07, CHK-08, CHK-09, CHK-10, CHK-11, CHK-14, CHK-15, CHK-16, CHK-17, REV-02, REV-12, REV-13, REV-14, REV-15, REV-17, PPL-11, PRF-05, PRF-06, PRF-07, PRF-08, PRF-10, PRF-12, PRF-13, PRF-21, PRF-22, REF-03, REF-04, REF-05, EVT-05, EVT-11, EVT-13, WLD-10, WLD-12, WLD-16, WLD-17, SET-18, MEN-06, MEN-07, MEN-08, MEN-09, MEN-10, MEN-11, MEN-12.

Operations not shown in video are covered in the operation register and, where the register says so, in the prototype. They were left out of the recordings because they are destructive on the real demonstration database (delete, merge, restore from backup, recovery actions), need a state that cannot be staged safely side by side (first-run onboarding, licence gate, stale sessions), or repeat an interaction already shown.
