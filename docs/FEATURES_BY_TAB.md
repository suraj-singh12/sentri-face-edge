# SentriFace Edge features by tab

The application sidebar groups Check a photo and Review photos under Identify, People and Events under Library, and World under Connections. Settings and the account menu sit at the foot of the sidebar. Each destination retains its existing capability and licensing requirements.

## Shared toolbar and Find

Use **Dismiss notification** to close a message. **Move messages back to the top right** resets the position of the notification stack.

Find and Ctrl+Space search active People and finalized Events available to the signed-in account. Places are distinct locations recorded on finalized Events. Opening a place applies its location filter in Events. The loopback read uses the normal view, licence and model gates. It returns up to seven People, six Events and three places per query. Names, Event details and available photos come from the existing local records and media authorization.

Contextual Retry is available after a connection failure. Authorized accounts can create a backup in Settings → Backups & restore or through the Back up action in a backup recommendation.

Back and Forward retain workspace context. Links from a profile, saved Event or World identify the return destination. Profile-level navigation keeps its own return control. Narrow World windows show Find, appearance and Notifications on a second toolbar row.

## Current World navigation and QA status (2026-11-04)

World Explore (#13 / PR #26) and the original World view are implemented. The World selector since merged PR #32 is **Explore | Connections**, opening in Explore by default. **Connections** is only the new user-visible name for Current; its controls and backend `view=CURRENT` semantics are preserved. Foundation #17, Normal #19, Moderate #20 and Advanced #21 are operator-accepted and merged within their explicitly bounded tests; no full photographic-volume, production signing or current-artifact Windows lifecycle qualification is implied. Issue #31 / PR #32 is completed and merged into hardening. Authority boundaries are unchanged; the current schema is v37 (v35 `embeddings.erased_at`, v36 `app_users.must_change_password`, v37 `persons.restore_until`).

**Design ownership:** This document remains the implemented feature/permission map. The approved Product Studio charter, source-mapped UI inventory, screen decisions, cross-feature journey coverage and design evidence live in [UI_UX_DESIGN.md](UI_UX_DESIGN.md). UI redesign proposals must preserve every feature and capability listed here; do not mistake planned #4 Split/Merge for implemented functionality.

## Batch 3.7 operator flows

The Review photos sidebar count includes unresolved individual faces in unfinished batches, including Events waiting their turn. Removing a photograph or deferring a group excludes its faces. Resuming a group counts its unresolved faces again. Relationship decisions may still be outstanding when the badge disappears. The Review photos workspace provides batch previews, per-Event progress and recent completions. Check a photo, Review photos and Attach Media each require an explicit final confirmation for the current Event.

**People:** NO_FACE exposes prominent Add Face. ENROLLED exposes secondary Manage Recognition References, without prominent generic Add Face. Both open the same Recognition References modal and backend mutation. Management shows active/retired sources, quality, Reference Only labels, count /4, Retire/Restore and shared-sample warnings. Upload explains cropped single-person and Encounter-first rules; explicit no-context acknowledgment and exactly-one-face detection precede confirmation. Zero/multiple faces reject without a picker. Proof-only can leave Add Face visible while still consuming a slot. Photos visibly identify Reference Only origin; timed Deleted Faces/global transfer controls are disabled for Reference-backed samples. **Erase from live library** (and the automatic 30-day Deleted Faces cleanup) removes the face's biometric vector, face crop and legacy sightings. A face that an Event face list or correction history still references keeps a small "face removed" stub (schema v35 `embeddings.erased_at`) with only its ID and owner, so history stays valid; the shared Event photo is kept. Erased faces leave Deleted Faces and cannot be restored; Event reviews report `face_erased`. Unreferenced faces are deleted outright, as before.

**Review keyboard controls:** With focus in a face workspace, Left and Right move between face thumbnails. N opens New person, B opens Browse People, and Enter activates an available suggested identity. S defers the current face when the operation affects only that face. Text fields, dialogs and focused buttons retain their normal keyboard behavior.

**Review Photos / Events:** exact Reference media is rejected with instruction to upload the original occurrence/scene image. Independent Encounter photos retain normal participants/evidence. Attach uploads remain targeted until success or explicit Cancel; rejection exposes Retry/Cancel and survives restart without general queue leakage.

**Settings:** existing encrypted recovery/export/import restores Reference source ownership, quality and lifecycle along with normal authority. Compact backup-card sizing preserves pointer access without redesign. World remains an occurrence/relationship read model, with no Reference Only lifecycle inputs; Batch 4 is not implemented.

## Batch 3.6 current user-facing integrity

If Check a photo reloads after completion commits but before the response arrives, it opens the saved Event receipt with its recorded People. Check a photo displays the saved accepted Person or staged new identity, including after refresh/restart. The model's candidate list remains a proposal; an accepted new Person cannot open a committed profile before completion. Deferred faces remain Deferred. Browse People during an active Encounter now correctly includes committed profiles alongside draft candidates. The profile browser keeps the selected face next to the search field. Operators can inspect profile photographs and return to their previous search. The Person details sheet shows the face and can be cancelled before confirming. The inspection sheet opens the full People profile, with the current photo review retained. Saved Event receipts open the Event or a recorded Person. Check a photo also links to the unfinished Review photos count for operators with queue access.

Associations shows one active standing Manual Association after aliases merge. Redundant raw assertions remain inspectable history with merge-linked retirement; removing the surviving assertion preserves independent Encounter/note support. Settings backup/import/Restore Safely and supported graph rebuild accept valid multi-photo provenance while preserving strict validation. Actual complex fresh restore and normal restart are qualified in IMPLEMENTATION_PLAN; physical file relocation is not a new occurrence or identity decision.


## Batch 3.5 behavior clarifications

- **Check a photo:** Skip for now displays Skipped and stays unresolved across refresh/restart; Discard is final negative; accepted-existing/new are final positive. Only final decisions permit completion, with at least one accepted participant. Add Face uses the explicitly chosen existing Person and the standalone enrollment command, preserves quality/origin, and creates no Encounter.
- **Review photos:** “remaining” is actionable pending groups, excluding removed or already-finalized media. Background restoration/group refresh cannot replace newer selection/Event editing. A skipped group (“Skip for now”) remains distinct from accepted/discarded work.
- **People:** Archived cards open their historical profile when `VIEW_HISTORY` permits it. Bin defaults to Recoverable Profiles with time remaining and Restore. Permanently Deleted Profiles retain their history and cannot be restored through People after 30 days. Event Deleted Profiles is empty pending #89. **Delete Person** (available directly on active people, typed `DELETE`, safety backup first) is a soft delete: the person moves to **Bin**, listed below Archived, with photos, sightings, relationships and history retained. Archived shows only ARCHIVED people; Bin shows only DELETED people. Bin cards never open a profile but offer **Restore**, which returns the person to Active like restoring from Archived (`identity.restore` journals the previous status). Restore remains restricted by existing backend capability. Merged cards and historical graph nodes remain distinct. Deleted Faces is the separate face-level 30-day retention collection. Associated people counts unique effective counterparts, not evidence/direction groups.
- **Events / People / Graph / World:** successful domain mutations reconcile retained current read models from the backend; raw correction and alias history remains provenance. Shared frame support comes from effective Encounter media, not row order.
- **Settings:** admitted source ONNX running status and packaged OS-boundary verification are separate facts. Explicit eligible Linux source development can configure normal encrypted recovery without an OS keyring; production and macOS/Windows custody are unchanged.

This is the current user-facing map. `DOMAIN_MODEL.md` defines authority and `ARCHITECTURE_EXPLANATION.md` explains implementation. **Implemented** means present in the current source; Batch 3 finalized Encounter management and normalized Manual Association controls are implemented; World intelligence is implemented, with the **Explore | Connections** UI (#13, #31); Encounter Split/Merge (#4) remains deferred. Every tab reads the same local identity store through the authenticated loopback API.

Check a photo exposes **Finish enrollment** only for a staged explicit Person target, allowing an interrupted/lost completion response to retry the existing operation. Successful automatic completion still returns to People. Backups & restore supports fresh Linux source authority recovery with the normal recovery kit, encrypted import and safe restore; it does not package source custody secrets inside backups.

## Access

| Role | Existing capabilities | Current tabs |
| --- | --- | --- |
| Viewer | `view`, `recognize` | Check a photo, People, Events, World; read-only settings entry if license recovery requires it |
| Operator | Viewer + `add` | Also Review photos and authorized review/Person writes |
| Custodian | Operator + `destroy`, `backups`, `backup_delete` | Also lifecycle and backup controls |
| Technician | Viewer + `backups`, `technical` | Also technical Settings sections; no review finalization |
| Administrator | All listed capabilities | All tabs and Settings sections, including accounts, restore, integrity/recovery, and license administration |

`Events` GET uses `view` for all five roles. Attach Media uses `add`; finalized metadata/participant/Relations correction uses `destroy`; Manual Association create/retire uses `add`. Review writes require `add`. The server enforces capabilities even for direct URLs. Settings section visibility follows its more specific capabilities. A restricted license can replace ordinary tabs with the recovery Settings shell.

## Check a photo (`recognize`)

Click anywhere on the drop area, activate **Choose a photo** with the keyboard or drop a single image.

**Meaning and purpose:** upload local media, ask which existing Person each detected face might be, then make an explicit operator decision. **Implemented:** local face detection, quality assessment, candidate ranking, face comparison, Browse People, results before registration, New/Existing Person resolution, Sighting Notes, selected-ID mentions, quality warning, and complete review. The preference **Prefer quality photos for recognition** controls stored candidate references; it does not judge or store the incoming face. Normal Browse defaults to **Biometric Available Profiles**, preserving backend rank and percentage; **No Biometric Profiles** deliberately lists only ACTIVE `NO_FACE` people, with no invented score. On Create New Person, a separate proof-only duplicate check can suggest an existing Person; using one or creating anyway remains an operator decision.

**Authority:** pending recognition and review are proposals. Completion atomically writes one finalized observation/Encounter, accepted participants, managed media, embeddings, Sighting Notes, any Person creation/update, permitted evidence, and the journal. Viewer and Technician checks return inspection results without creating an editable draft. Cancelling an in-flight check dismisses its progress panel and releases its staging when the server responds. An operator with add permission opens Event details through **Save as an Event…** after inspecting the results. The Event date defaults to today. A browser file modification date appears as an informational hint only. Confirmed Event metadata is inherited read-only by Person resolution. **Boundary:** a match or duplicate hint alone creates no Person, participant, note evidence, or graph edge. Poor faces remain historical even when `PROOF_ONLY` excludes normal matching. Access: recognition for all roles; finalized changes require `add`.

## Review photos (`queue`)

**Choose a folder** includes nested photographs with their relative paths. Use **Choose photos** if directory selection is unavailable. **Skip for now** preserves photo membership and leaves identities pending. **Discard selected** applies to faces. To exclude a whole photograph during Faces, follow the [photo discard procedure](PILOT.md#review-photographs).

When Check a photo or Review photos suggests a Person, **Compare photos** opens the incoming face beside the reference image. Zoom in, Zoom out and Fit apply to both images. Open profile leads to the Person, and Reference gallery opens their other saved images. Inspecting or zooming photographs leaves the staged decision intact. The comparison sheet follows r4's proportions (#122 A10): a 4:5 face beside a fixed photo stage, the facts column and actions on the right, with a short reference ID. Short and compact windows reduce the photo stage so faces stay uncropped and actions stay reachable. Closing returns focus to the control that opened it.

**Existing-person sightings (#122 A11).** In Check a photo and Review photos, choosing an existing Person shows the decision inline instead of a separate Record sighting dialog: the chosen identity with **Change**, the optional Sighting note with selected `@` mentions, and the low-quality choice when the face is small or blurred. The decision is staged only when the operator chooses **Next face** (or **Done** on the last face), so the note can be edited first; the face strip marks the face decided at that point. Note text, mentions and quality choice persist in the review draft through navigation, reload and retry, and the existing completion transaction still writes them. Browse People → Choose decides directly. The separate New person form is unchanged.

From Faces in Check a photo or an ordinary batch, **Event details** opens the active draft’s date, location, occasion, context and Event Note. Cancel discards just the form edit. Confirm Event saves the revision and returns to the faces. Editing the shared occasion, location, time or context requires the operator to review the pairs again.

**Back to grouping** reopens an ordinary batch while every Event is unfinished and face review has yet to begin. Moving photographs and Leave out / Restore are local edits until confirmation. Cancel preserves the saved allocation, selection and open form. A partially entered form follows its chosen overlapping Event as a local draft, including when that Event waits behind another. When editing already confirmed details, confirm or cancel that edit before regrouping. Confirmation atomically reconciles photograph and face membership and reclusters stored vectors within each Event. Original detections, vectors, crops and photograph ownership persist. Exact photograph sets retain their draft and details through reordering. Changed sets require Event-detail confirmation and can retain details from a distinct overlapping draft. Combining entered details requires choosing the source, and the editor identifies details being removed. Stale requests are rejected. Lost-response retries reuse the operation ID. **View grouping** becomes read-only with a reason after face decisions, deferral, rejection or any Event completion. Attach Media uses its targeted review. Per-Event serial completion remains authoritative.

In Check a photo, Review photos and Attach Media, notifications temporarily dock when their saved position would cover a control or the review progress indicator. Dragging keeps controls clear, and temporary docking preserves the saved position for when it is safe again. Compact grouping and reconfirmation always dock below the step indicator and suspend dragging.

Unfinished batch cards show decided faces out of total faces and the number skipped for now. Preview shows each face decision beside its photograph. Opening a face selects only that face. The group selection disclosure allows an explicit multi-face decision. Recently finished entries open the saved Event. Review photos and Attach Media can reopen the active Event's faces before saving. Previously saved Events in a batch retain their own completion and history. Before face review, the attachment sheet identifies the target Event and shows the prepared photos, face counts and any exact photos left out. An attachment that needs recovery identifies its target Event and provides Retry and Cancel. The Relationships and Finish steps keep cancellation in More review actions.

The 2026-10-01 correction persists Remove/Restore selection across restart before grouping. After initial confirmation the operator can change selection and allocation together in Back to grouping until face review begins. Cancel restores the last confirmed grouping. Already-finalized photos show a muted red excluded state with no removal action required. The recognition preference, **Prefer good-quality photos for recognition** under Options on the Review photos landing, has its text on the left and its switch on the right as in r4 (A16), and applies to committed plus accepted active-draft references as one canonical Person set. ON prefers GOOD; when none exists POOR_ACCEPTED is fallback, while OFF admits both. PROOF_ONLY is never ordinary recognition; the shared Create New Person guard can suggest committed or draft proof-only-only identities. Only draft-created Persons show `Drafted`. Each incoming face card has Peek In, a 250×250 transient crop/coordinate preview with close control. New-Person validation uses current Name/Rank/Country/Tag/Added by values; individual count and Sighting Notes remain. Ordinary notifications default to 4.5 seconds; explicit decisions remain modal. Notifications stack at the top right, below the header, in red (failed), orange (caution), teal (done) or gray (neutral). Drag any notification to move the whole stack; narrow windows move it up and down only. This browser remembers the spot until the operator clicks the back arrow beside a notification's close button. An open dialog is always drawn above notifications, and the stack moves clear of it when there is room (#58).

**Meaning and purpose:** group imported media into real-world Encounters, then review people and their co-presence. **Current flow:** upload → inspect browser modification dates and per-photo finalized-media conflicts → confirm one or multiple Encounter buckets → enter Event details once → resolve or temporarily defer each identity group → decide every effective participant pair in Relations → Complete Review. One Encounter draft is active at a time and resumes after restart. Multiple Encounters requires a bounded count; distinct uploaded subfolders (including nested ones such as `Trip/Day1` and `Trip/Day2`) can suggest, but never confirm, a grouping; the server reports each photo's uploaded subfolder because identical uploads are stored once by content. A rejected Attach Media draft with work to retry keeps Retry and Cancel, showing the real reason on failure. An older draft whose selected photos are all already on its target Event explains that state and offers confirmed **Dismiss draft**. Dismiss removes just that queue session and its unreferenced staging files (#102). **Cancel Attach Media** asks first and names how many photos will not be added; **Keep draft** leaves it untouched (#57). When no such local hint exists, the suggestion control explains why it is unavailable. Already-finalized photos are highlighted and excluded so unrelated photos can continue; the same retained bytes cannot create another independent occurrence. Skip means defer and automatically return after other pending groups; Discard/`EXCLUDE` is final. While **Skip for now** is being saved and the batch read back, the button shows progress and the batch's other decisions (New person, Browse People, Discard, Change, Decide now, the N/B/S shortcuts, Event details and grouping) wait; moving between faces and leaving the batch stay available (#124). A refused skip keeps the face as it was. If the answer is lost or the read fails, the batch is read back (or the existing **This batch could not be opened · Try again** state is shown) before another decision; the skip is never repeated automatically. The current source photo marks the face being reviewed. The shared proof-only duplicate check guards face-based Create New Person in Recognize and Review Photos. Relations INCLUDE/EXCLUDE has visible selected state. **Authority:** drafts remain nonauthoritative; final completion uses one existing observation/Person/media/embedding/note/evidence/graph/journal transaction. Draft recognition never enters the global index. Access: `add`. Authenticated synthetic-media development UI was exercised in the 2026-10-01 correction; production-model and full-role walkthroughs remain separate verification limits.

## People (`people`)

The verified Defence profile shows Rank and Country. The Civilian profile omits both from ordinary entry, details and search, and preserves retained values in data and backups. This policy also applies to review, Find and graph views.

Check a photo and Review photos keep unfinished follow-up forms through expiry and renewal. Civilian operators can continue editing ordinary fields. Restoring Defence access recovers the protected entries for the same draft. Cancelling or replacing a draft clears its protected entries.

**Meaning and purpose:** manage real Persons, including people who have no enrolled face. **Implemented:** browse/search, create without photo, metadata edit, canonical/lifecycle views, selected-ID Person Notes, Add Face, correction/merge controls as permitted, and Person Profile. `NO_FACE` means no usable ordinary-recognition sample; it does not mean unknown/deleted. A Person with only PROOF_ONLY or conflicted samples may remain NO_FACE. Standalone **Add Face** uses the shared Reference Only operation for an existing Person and records `STANDALONE_ENROLLMENT`; it creates no Encounter, sighting, participant, or co-observation.

**Temporary names (#122 B1).** Every person-creation form (no-photo, Check a photo and Review photos New person) keeps the Name field, shows the next `Somebody N` as its placeholder and says **Leave blank to use a temporary name.** A blank name, or an entered `Somebody N`, asks **Save with a temporary name?** with the exact name that will be saved; **Edit name** returns to the form and **Use temporary name** reserves that number and saves. If another save took the number meanwhile, the dialog shows the next number instead of saving a different one silently. Opening or cancelling a form consumes nothing; a confirmed reservation stays with its request through retries and restart, and editing a staged person's other details keeps their temporary name. Numbers are never reused after rename, archive, merge or delete. **Add a person without a photo** follows r4's form: Name before Rank, then Event or occasion and Place seen, and **Add person**.

The library combines priority, last-seen and country filters with search and the active collection. Grid and list share the same results. **Show more people** extends the current results in place, and the library retains the selected sort across restarts.

Person Profile sub-tabs are:

| Sub-tab | What it shows/does | Authority boundary |
| --- | --- | --- |
| Overview | Person identity, metadata, lifecycle, presence and note controls | General editable `PERSON_NOTE`; Person changes use authorized commands |
| Photos | Effective face/media gallery, recognition quality and origin | `ENCOUNTER`, `STANDALONE_ENROLLMENT`, or `UNKNOWN_LEGACY` are durable provenance reads; a photo does not by itself imply a new Encounter |
| Sightings | Newest-first Events with All, Present only, Mentioned only, and Present + Mentioned filters. Rows open shared Event detail. Selected Sighting Note mentions open the active canonical Person through a separate control in Sightings and Event detail. | Effective participation determines confirmed sightings. Selected Event Note mentions are searchable and never imply attendance or observed photos. Literal @names remain text and historical targets have no profile action here. |
| Connections | Evidence-backed relationships with Person Graph and World entry points | Reads independent evidence. Add Association and per-assertion removal use existing commands. Show in World resolves against the current authorized scope. |
| History | Existing journaled Person changes and lifecycle records | Historical read of Person changes |

Archive, tombstone delete, and merge retain raw historical IDs; effective reads resolve the canonical survivor. Access to reads uses `view`; create/edit/Add Face uses `add`; destructive lifecycle actions use `destroy` where exposed. Historical summary reads now include named tombstones; deleted identities remain inactive and unavailable to active selection/recognition.

### Profile surfaces and actions (implemented now)

Photos distinguishes reference-face enrollment from accepted Encounter photos; it uses managed references and unique image tiles, not copied assets. A reused embedding does not substitute its original reference photo for the accepted Encounter photo. Read uses `view`; Add Face uses `add`; Move Face/delete use `destroy`. Face origin is displayed once with understandable labels. Mention-only Events supply no observed photos.

**Browse photos** contains gallery search, details filters, sorting and layout controls. After a successful face removal, **Undo** calls the existing restore operation for that sample when it is still eligible in Removed faces.

Move photo stays in the People profile. It applies supported Event Relation decisions automatically and asks for explicit Include or Exclude choices only for unresolved pairs. The review lists affected Events and shows conflicting decisions. If Event authority changes during review, refresh the preview before saving.

Sightings uses the existing bounded Events query for search, date, location, context and status. All includes present and mentioned Events. Confirmed participation and Person-specific Sighting Notes remain tied to the underlying sighting.

Connections explains independent evidence and opens Person Graph. Add Association chooses a distinct active Person and creates one standing manual assertion under `add`. Another request for the same active canonical pair reuses it. Remove manual association uses `add` and retires only that assertion. Encounter and note evidence can keep the relationship visible. A blocked identity merge offers Open conflicting Encounter, where `destroy` permits explicit Relation correction before retry.

## Events (`encounters`)

The library groups finalized Events by recorded month and groups undated records under Date unknown. Search covers occasion, place and effective participant name. Exact matching and collection totals cover every page. The month headings count matches in that month. The footer counts the current page. Location, date range, Context, Participant and Mentioned Person can be combined.

Open a thumbnail to inspect that exact retained photograph. The viewer supports arrows, fit, 2× zoom, label visibility and Escape. A numbered label uses an accepted face from that photograph. A participant removed by correction can still appear in the original with **Removed from attendance**. A removed facial sample hides its box until restored. A permanently erased facial sample keeps its historical indicator. An Event with unverified attribution retains its available photos, attendance and history.

Schema v37 keeps new source-specific face coordinates as sensitive identity-linked history inside the immutable completed review. Face removal and permanent erasure suppress display as applicable but do not physically delete those historical coordinates. Full encrypted database backups retain them. M5 enforces the disclosure rules when it reads the database. Its Event display checks the assignment, media membership, source bytes, frame and sample status, and its generic review responses and ordinary exports suppress the reserved geometry.

Unmodified older builds lack those checks. A downgrade experiment confirmed that M4 could open the same v37 database and return the retained coordinates through generic review reads after permanent face erasure. The release downgrade decision must account for older builds reading M5 data, including restores of M5 backups and same-version build swaps. The Windows installer refuses a lower recorded product version, which alone does not cover those paths. The supported downgrade policy is unchanged.

**Meaning and purpose:** read finalized real-world occurrences, distinct from the technical Activity log. **Implemented:** newest-first bounded pages; occasion, date/range, location, context, participant, and mentioned-Person filters; Event detail with participants, all supporting media, Event Note selected IDs, and Sighting Notes. A selected Event Note ID is structured `Encounter → Person` mention provenance. It is searchable in Events and Person Profile Events, but does not imply attendance or produce Person relationship evidence. Literal unselected `@Name` is inert. An Event with unknown legacy metadata remains unknown. Detail includes explicit Relations, support and bounded human-readable correction history. Attach Media (`add`) reuses Review Photos, skips duplicate finalized media and keeps the same occurrence. Correct metadata/selected mentions, reassign/remove/add participants and revise Relations require `destroy`. Changed Encounters require reload; competing attachment drafts must finish or be discarded. Encounter Split/Merge remains deferred.

## World (`world`)

Explore starts with the first backend-ranked cluster and discloses how much of its membership and relationships are on screen. Use Discover to choose another cluster or Person. Use the page controls to inspect additional members and edges. Select a node or relationship for its Inspector. Both modes share proof navigation through cluster, Person, direct relationship, Event, evidence and supporting media. **Open Event** opens the finalized Events record when its source establishes that link. On short, narrow windows, Explore reduces the Discover panel height to leave room for graph controls. Connections keeps its collection choices visible at compact widths. The proof’s **View supporting media** shortcut focuses Supporting photographs. After closing the viewer, the originating photograph regains focus.

**Cluster contributions (#122 A14).** The cluster Inspector adds **Evidence** and **Event contributions** tabs beside Members and Relationships. Evidence lists the current evidence records behind the cluster-forming member relationships, newest first, and its total equals the cluster's evidence count. Event contributions lists the distinct finalized Events whose co-observation connects members. Both are read-only, revision-bound and paged 25 at a time with later pages reachable. An evidence row opens its proof; an Event row opens the saved Event with a return to the cluster.

**Meaning and purpose:** inspect backend-derived Person-to-Person intelligence from the one global evidence graph. **Implemented:** scoped World overview, deterministic evidence-component clusters, Person/Event/Evidence drilldowns, revision-bound bounded collections, explanations, filters, and read-only media inspection. Event drilldown is an evidence/history view; Events are not World graph nodes. Current relationship strength is an explained evidence count, not a probability or a designed recurrence tier. Current connected-component clustering can join groups through a qualifying bridge. The locked future direction seeks independently supported group-forming relationships without invented thresholds; see `ARCHITECTURE_EXPLANATION.md`. Event Note mentions do not change World edges, recurrence, clusters, strength, or group membership. An empty later Connections page says the results are on earlier pages and offers **Back to first page**, which keeps the applied scope (#51). Access: `view`.

**Rename conflicts (#51):** saving an unknown person under a name another unknown person already has shows "Another unknown person is already called “X”. Choose a different name. Nothing was saved." under the Name field. Any other database conflict shows "This change conflicts with existing data. Nothing was saved."; the technical text goes only to the log.

**Event dates and times (#56):** every Event date/time uses one shared format and shows only what was recorded: `2026-11-22 · 10:00–11:00`, `2026-11-22 · About 10:00`, `2026-11-22 · Time unknown`, or `Date unknown` when no date was saved. This applies to Events, People profile Events and Sightings, World Connections/Explore Event rows, Event and Evidence headers, media previews, Review's finalized-Encounter note and Person Graph. Summary dates (Last seen, First/Last occurrence, Latest shared Encounter, Seen N days ago) show the date only, skip Events with no date and show `Date unknown` when none is dated; a record's creation time is never shown as an Event time. Real system times (backups, recovery, World "as of", Finalized, note/manual-link save times, profile history) keep their clock time. Date filters and sort order still place an undated Event by its creation time.

**Names at decision points (#52):** People cards (all collections), the deleted-face list, associations, Check a photo and Review candidate cards keep each name on one line ending in "…" when it does not fit. The full name shows on hover or touch, on keyboard focus of a People card, and in the profile header. Status badges sit on their own line so they are never clipped.

## Settings (`debug`)

**About & support (unreleased).** The email link and **Copy email** use `support@sentriface.in`. **Copy report** puts a summary on the clipboard. **Save support file…** downloads a ZIP locally. To share diagnostics, paste the summary or attach the ZIP to an email and send it yourself.

**M7 section access.** Every signed-in user can open General (appearance, own account and reauthenticated password change) and About & support (application version and developer contact). Viewer and Operator have these personal sections. Custodian adds licence status and ordinary backups. Technician also sees System details, Activity log and support exports. Administrator adds User accounts, Integrity & recovery, licence activation and backup import/restore. General also shows the lock action and privacy summary for Custodian, Technician and Administrator. Combined roles use their existing capability union. System details retains the machine profile, offline and storage protection status and Safety Copy readiness. Runtime limits, matching settings, model details and local data paths are omitted from ordinary Settings. Authorized support export and model setup use their existing routes.

**Windows editions in development (#205).** Setup requires an administrator to confirm the checked files and declaration. On Edge, success removes change and previous-file actions from System details. If recognition pauses, the setup gate offers the original-file repair and existing backup recovery paths. Flex retains the administrator controls below. Both editions keep usage restrictions visible and require an operator to confirm proposed matches.

**Face recognition (#122).** System details shows whether recognition is ready, the installed Face finder and Face comparer, their use and licence record, when they were activated and whether the earlier pair is kept. On the configurable pilot and Flex, an Administrator on the ONNX runtime can choose **Show install screen** to replace the files through the same upload, check and confirmation as first-run setup; nothing is downloaded and the current files stay active until the new pair is confirmed. The development runtime says that development components are in use. In the 3.1.0 pilot, administrators choose a legal basis and can supply an optional recognizer-bound calibration. Confirmation resets when the files or declaration change. System details shows who declared use to administrators, and retains the use restriction for all roles.

**Use previous model files (#122 A13).** Settings distinguishes retained files from an available rollback. When the earlier pair passes verification and is compatible with the library, an Administrator can choose **Use previous model files…** in System details. It uses the existing verified rollback preparation and execution and asks for confirmation; the current files stay active until the rollback succeeds. An unavailable, stale, expired or failed preparation closes the confirmation and explains why. Model setup errors (#122 A12) return stable codes and plain messages, never runtime text or file paths. An identical pair already present returns a structured candidate that the setup screen offers to check again or activate. Sanitized technical detail goes only to the Activity log entry `model-setup-refused`.

**Diagnostic report (#122 B2).** Technician and Administrator can **Copy report** or **Save support file…** in About & support. The ZIP is checked to be strictly under 100,000,000 bytes. It opens with a readable `START-HERE.html`, then one file per area (build and environment, database and integrity, storage, operation journal, history and World, models, backups and Safety Copy, sign-in and security, performance, application log), a manifest and SHA-256 checksums. Each check is marked Passed, Failed, Not run, Unavailable or Partial; a collector that fails or times out leaves the rest of the package intact. Records are newest first and grouped Today, Yesterday and Earlier in local time, with each area's collection time, actual range and any truncation stated. Photos, faces, embeddings, names, notes, database contents, secrets, recovery codes and full local paths are excluded. The export only reads; it never repairs, rebuilds or restores.

**Safety Copy.** System details shows the destination for automatic encrypted backups. During first-run setup, choose **Browse drives**. In Settings → System details, choose **Change safety-copy folder**. Select a connected drive, confirm the read-only `SentriFace Backup` destination, then choose **Save safety copy**. If the drive is missing, connect it and choose **Refresh drives**. Save requires the Administrator's `recovery` capability. Keep the one-time recovery code separately from the computer and the backup drive. Cancel leaves the current Safety Copy as it was. Backups & restore handles ordinary backups. The drive may be formatted as NTFS, exFAT or FAT32. A FAT32 drive cannot hold a single file over 4 GB, so a larger backup is refused there with a message to use an exFAT or NTFS drive; the drive is never reformatted. A Safety Copy does not contain the model files. After recovering onto a fresh installation, sign in and choose both model files again before recognition works; the bring-your-own-model rules and licence record apply as on first setup.

For an eligible backup, an Administrator chooses **Restore from Backup…**, acknowledges that newer records will be replaced, and then types `RESTORE`. Cancel at either step keeps the current data. The restore validates the encrypted data, creates a backup of the current state first, and reloads the application when it succeeds.

If recognition pauses after restoring a library with an unknown or different model identity, **Restore from a backup…** remains available to an Administrator in **Set up face recognition**. A legacy library with verified origin can use **Verify original model files…** to record that identity. Recognition stays paused while the library and model identity are incompatible. See the [model identity procedure](../models/MODELS.md#library-model-identity).

Backup/restore uses the portable authority closure. Integrity & recovery exposes the guarded P11 commands. Activity log shows operational records. **One operator, one window (#54):** a new sign-in ends every other session. A second window is blocked until **Use this window**, and a window silent for 45 seconds counts as closed. Reload preserves the active tab's identity within the same sign-in (#72). Administrator-created accounts and accounts with administrator-reset passwords show **Must change password** and must choose their own password before continuing. The owner account and command-line emergency reset are exempt. Backup rows show why the backup was made, mark imported copies with their original date, and provide **Copy reference for support**. Duplicate imports require confirmation and show any retention removal. A changed retention list reopens the confirmation (#51). **Delete backup** names the backup, says whether another verified backup remains, and requires typing `DELETE` (#57).

## Terms that prevent mistaken authority

| Term | Meaning and boundary |
| --- | --- |
| Attach Media | Review additional photographs as evidence of the existing Encounter. Requires `add`; finalization preserves the occurrence ID and does not increment recurrence. |
| Correct Event | Revise occurrence metadata and selected Event Note IDs; requires `destroy`. Original values remain history. |
| Participant Correction | Reassign, remove or add effective attendance under `destroy`. Original assignments remain; newly affected pairs require explicit Relations. |
| Relation Correction | Deliberately revise INCLUDE/EXCLUDE under `destroy`; evidence and graph update atomically without changing attendance. |
| Manual Association | Standing independent Person↔Person assertion; create/retire requires `add`, not merely view access. It is neither attendance nor a note reference. |
| Historical / effective value | Originally saved or earlier revision / current interpretation after explicit corrections and canonical resolution. |
| Person / canonical Person | Stable raw identity / effective merged survivor. Merge retains raw history. |
| Encounter / Sighting | Finalized observation / one effective participant in it. Media count is not Encounter recurrence. |
| `EVENT_NOTE` / `SIGHTING_NOTE` / `PERSON_NOTE` | Encounter context / Person in one Encounter / general editable Person information. All support selected-ID mentions, but only Person-owned Sighting/Person Notes produce Person→Person `NOTE_REFERENCE`. |
| `CO_OBSERVED` / `NOTE_REFERENCE` / `MANUAL_ASSOCIATION` | Distinct co-presence / selected Person-owned note reference / explicit standing association evidence. Coexistence does not create extra Encounters. |
| `GOOD` / `POOR_ACCEPTED` / `PROOF_ONLY` | Embedding search eligibility, independent of face origin and Person biometric state. Proof-only is never an ordinary recognition reference. |
| `NO_FACE` / `ENROLLED` | Person has no / at least one usable ordinary-recognition sample, according to current source authority and quality. |
| Recognition / proof-only duplicate check | Ordinary candidate proposal / exceptional pre-creation hint for profiles with only proof-only faces. Neither is identity authority. |
| Recurrence / Activity / Cluster | Distinct independent Encounter support / recent ongoing behavior / derived group of evidence-connected people. Current World does not implement the locked future recurrence tiers. |
| Add Face / Review photos | Standalone biometric enrollment of an existing Person / staged multi-photo Encounter review. Add Face creates no Event; Review photos can finalize one. |
| Archive / Delete / Merge | Inactive but restorable identity / tombstoned historical identity / canonical survivor with source history retained. None physically erases old Encounter evidence. |
| Person Graph / World | Identity-centered / scoped intelligence projections of the same evidence graph. Neither owns relationship authority. |
| Face origin / recognition eligibility | How an embedding entered history / whether it may influence matching. They are separate, even after Move Face or merge. |

Every implementation batch must update this map and all affected canonical docs before claiming completion. Planned features must be labelled as planned, and frozen phase records remain historical acceptance evidence.

### World Explore (#13)

World opens in **Explore** when no view has been explicitly selected. The original
scope interface remains available as **Connections** (formerly the user-facing
**Current** tab). The **Explore | Connections** switch retains each view's independent
controls and selections while switching. Internal `view=CURRENT`/`view=EXPLORE`
API contracts and omitted-view defaults do not change. Explore uses a separate instance of the existing
World controller with explicit `CO_OBSERVED`, strength 2 defaults; it does not own
graph, identity, evidence, location or theme authority.

Explore provides draft/Apply relationship criteria, reset, a visual-only weaker-edge
toggle, bounded discoveries, authoritative cluster focus and a Person canvas with
selection, pan, zoom and fit. Frequent and Multiple Locations alone use the local
7/30/90-day Period. Recent displays the latest observed finalized UTC date; clusters,
relationships and proof remain independent of Period. Person focus resolves the
backend's `cluster_memberships`, or displays that Person alone. Cluster member and
relationship pages remain bounded; an edge is rendered only when both canonical
endpoints are on the displayed member page. Layout never determines membership.

The inspector labels Person and cluster counts as **Qualifying relationships** and
**Qualifying evidence** because they measure evidence passing the applied criteria,
not absolute historical totals. For a focused Person, backend-owned relationship
visibility metadata can add one compact exact reason line: relationships below the
minimum strength, relationships using unselected evidence types, or **No
relationships in current scope**. These messages never derive totals from bounded
relationship pages and do not change clustering, evidence semantics, defaults or
the weaker-edge rule. The weaker-edge control is labelled **Weaker links in view**;
it still shows only below-threshold relationships whose endpoints are already in
the displayed canvas scope.

The inspector opens bounded supporting evidence, source Encounters and existing
Person/Cluster/Event/Evidence/Media drilldowns in a viewport-contained overlay.
Desktop has Discover / Canvas / Inspector; compact windows use a panel selector.
Both themes inherit the existing Mantine provider and SentriFace surface tokens.
Loading is indeterminate. Saved-location autocomplete starts after three normalized
characters and pages the existing `LOCATION_SUGGESTIONS` collection. Typing and
cancellation never register locations; existing successful Encounter transactions
remain the sole write path.

World Explore's approved UI refinement v2 consolidates draft evidence selection in
an **Evidence · n/3** keyboard-accessible popover. **Weaker links ON/OFF** is a
pressed-state button that changes only canvas visibility. Discover uses paired,
equal-width controls for Frequent / Multiple locations and Recently seen / Clusters;
the compact day selector remains local to the first group. In compact windows the
two groups sit alongside each other to preserve result-list space.

The Inspector prioritizes the selected subject, one authoritative finding, secondary
facts, context and a fixed **Inspect supporting proof** action. Person activity uses
loaded finalized Encounter totals (unloaded activity stays explicitly unavailable),
cluster findings use total membership rather than preview size, and direct
relationships use selected evidence strength with backend qualification/support.
Compact layouts place subject and finding beside each other. Secondary details
scroll within the panel. The relationship Inspector previews up to five in-scope
Source Events for people seen together. Opening one checks the World revision,
and returning reopens the originating context. Proof retains separate meanings
for Event co-presence, a mention in a note, and an operator link.

**Backup recoverability (#115).** Backups & restore reports whether a managed
copy has passed recovery verification. System details shows the Safety Copy
result separately from archive count, and reports an unavailable drive, failed
verification, storage pressure or paused cleanup. An over-limit collection can
include protected or unconfirmed copies. Keep the existing recovery code when
moving Safety Copy to a different drive. The previous kit and archive stay
available with their original code.

## 3.1.0 pilot confirmations

**Activate this model?** explains that a library with saved embeddings requires the original detector and recognizer in the same embedding space. In **Delete this backup?**, a verified alternative still carries a caution because its content can be empty or older. Check the date and contents first. Both messages reuse the existing confirmation dialog. See the [operator guide](PILOT.md).
