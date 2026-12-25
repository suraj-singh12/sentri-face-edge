# SentriFace Edge architecture state

## Windows recognition policy in development

The build writes the edition into an isolated compiler input. The encrypted library stores an initial setup marker, a protected commitment or the configurable edition marker. Admission runs under the instance lock. First activation commits the protected value with a conditional database update after pointer publication and runtime swap. Restart rolls back a pending first pointer or completes its receipt according to that value. Restore compares policy in the staged database before the live swap. Files remain separate from portable backups.

Invalid state blocks use. An unmarked existing database requires the configurable upgrade path. This local control assumes trusted binaries and storage. A machine administrator can replace the program or erase local state. [State transitions and verification](issue-205.md)

## Local architecture

The interface sends requests to a loopback service. The service checks session, role and operation preconditions. In the Windows pilot it asks the CPU runtime for suggestions using the [library’s verified model space](../models/MODELS.md#library-model-identity).

```mermaid
flowchart TD
    UI["React interface"] <-->|Loopback HTTP| API["Python service"]
    API <-->|Local inference| CPU["ONNX Runtime"]
    API -->|Confirmed Event| DB["SQLCipher database"]
    API <-->|Managed images| Media["Encrypted media store"]
    DB -->|Evidence| Graph["Person Graph and World"]
```

Review drafts can survive a restart. Finalization writes the participants, supporting evidence and operation journal in one transaction. Both graph views read projections of that evidence. Vector indexes can be rebuilt. The database retains the embedding-space identity while the model files stay outside the backup. See the [domain model](DOMAIN_MODEL.md), [architecture rationale](ARCHITECTURE_EXPLANATION.md) and [recovery procedure](PILOT.md#recover-a-library).

The dated checkpoints below record the schema, tests and release gates at each stage. Check [release history](RELEASES.md) for current availability.

## Issue #6 M8 read paths

The full People collection keeps its existing summary, historical, count and order contract. The presentation layer can use the empty portrait state for ordinary active records when encrypted storage establishes that the library has no live portrait source. Libraries with live sources and historical records keep the existing portrait resolution. The Events controller publishes the authorized page before completing People enrichment. The full collection still provides representative portraits and the active-People options needed by Events filters and corrections.

The shared Find palette reads `GET /api/find` through the signed-in `view` gate. It returns at most seven active People, six saved Events and three places using current SQLite records. Clients may cancel the read when they disconnect. Record selection uses the existing navigation controllers. World uses the existing set-based representative photograph resolver for bounded relationship and cluster previews. Supporting Events come from in-scope Seen together evidence and retain World revision validation before navigation.

## Current World UI and QA qualification (2026-11-04)

The two implemented World interfaces are **Explore** and **Connections** (the former user-facing Current view). Following merged [PR #32](https://github.com/suraj-singh12/sentri-face-edge/pull/32), World opens in Explore and the selector reads **Explore | Connections**; both views retain their existing distinct controls. API `view=CURRENT` and omitted-view request defaults remain unchanged; this is a presentation/navigation change only. World Explore #13 merged in PR #26 and corrected-participation #22 was fixed in PR #24. Foundation #17 and Normal #19 / Moderate #20 / Advanced #21 were accepted and merged through PRs #28–#30 on hardening. Their documented photographic, platform and release limitations still apply. Issue #31 / PR #32 is merged/closed on hardening; `main` is unchanged. All authority boundaries remain unchanged; the current schema is v38 (v35 `embeddings.erased_at`, v36 `app_users.must_change_password`, v37 `persons.restore_until`, v38 `temporary_name_allocations`).

## Historical Issue #3 implementation checkpoint

Based on refreshed hardening commit `9b02eba72b155421f06cb7a4b590047380dd59eb`.
World v2 now supports opt-in Explore evidence criteria, explicitly marked weaker
direct relationships, distinct Encounter recurrence and directed Note counts,
latest-day/frequency/multiple-location discovery collections, and saved-location
suggestions. Current World retains strength 1/all-type defaults and its existing
frontend. The schema remains v34; all reads use existing corrected/canonical
Encounter and evidence authority, bounded collections and revision snapshots.

The domain contract documents request examples, scope, bounds, proof navigation,
and the precise synchronous-progress limitation. Issue #13 must use indeterminate
loading until a separately justified progress transport exists. Independent testing
and operator approval are still required; this implementation does not claim final
acceptance or change Issue #13's UI.

## Batch 3.7 source authority — schema v34

`biometric_enrollment_history` remains immutable creation/source authority: raw Person assignment, embedding ID, review/operation IDs, source media ID/path/crop, source quality and no-context declaration. `recognition_reference_revisions` is append-only active/retired history using the existing journal and SQL transaction. Absence of a revision preserves the original active source. Legacy backfill copies existing recorded source/quality and never invents a declaration or normalizes over-cap truth.

Recognition derives eligibility from active Reference sources and effective finalized Encounter face assignments, then canonical identity, quality and Person lifecycle. Equal vector storage dedup remains; one exact vector contributes once. A shared embedding with conflicting current canonical source owners contributes to neither Person's ordinary recognition. Retirement removes only its Reference source contribution. Source quality stays independent even when one embedding serves several histories. Biometric status derives from usable samples, not Reference count.

Encounter correction appends FACE_ASSIGNMENT/participant revisions without changing Reference identity. Global Move Face/Deleted Faces are guarded for Reference-backed rows. Reference source media and crops participate in the existing media registry, reference-aware cleanup, P11/live provenance checks and encrypted backup closure. Disposable restore candidates relocate physical paths while asserting all non-path history unchanged and reinstalling exact immutable guards; pre-v34 backfilled bindings can use only already authenticated source assets. No security bypass or parallel backup format exists.

Schema-v33 immutable scan-session Attach target/revision and Retry/Cancel remain unchanged. Graph/World project occurrence/relationship authority, never Reference lifecycle. No Batch 4.

Encounter revision fingerprints version semantic media identities, not physical locations. Restore relocation therefore preserves valid Attach preconditions; v34 migration converts only preconditions that matched the old authority. Source-scoped profile reads retain raw embedding ownership but select media/quality/origin from the requested Person's semantic source.

## Batch 3.6 current integrity boundary — schema v32

Write admission and read-only P11 provenance checks now share the existing media registry's independent source references, including durable multi-photo review/session membership. Observation membership cannot prove itself; saved face occurrence-media IDs must bind to their own observation. Historical sample enrollment paths are not substitutes for later occurrence media. Backup physical closure/authentication and staged relocation protections remain mandatory; rebuild and restore use the same checker.

The merge transaction retires duplicate standing Manual assertions in affected canonical pairs deterministically, preserving all raw records/IDs and retirement provenance. Current creation, profile/graph reads, retirement, rebuild and restore see one active standing assertion per resulting pair. Recognition accepted identity and badge derive from the server-staged operator decision; original inference proposals stay available as suggestions. Active-draft candidate browsing accesses the nested PersonSummary correctly.

Fresh real ONNX/encrypted/UI qualification now includes successful complex rebuild and fresh recovery-kit restore followed by normal restart. Domain/evidence/assets agree; only supported operation journals, physical-path-sensitive precondition tokens and photo tie ordering differ as documented in IMPLEMENTATION_PLAN. Full suites: 694 backend passed / 47 skipped, 120 frontend passed. No Batch 4, World algorithm, platform custody or schema change.


## Historical Batch 3.5 implementation checkpoint — schema remains v32

Effective canonical Encounter pair support now has one frame-derived interpretation across finalization, merge, corrections, current detail reads and rebuild. Historical decision/evidence generations remain append-only provenance; current reads use active/effective authority. Recognition Add Face targets are explicit Persons, not proposals; standalone confirmation completes enrollment without a sighting. Deferred SKIP is never acceptance or completion readiness.

The common frontend mutation boundary reconciles retained finalized reads and uses existing Graph/World invalidation. Archived People can open authorized historical profiles and Restore; deleted/merged and graph restrictions remain distinct. Queue progress excludes finalized/removed media from actionable work, and stale queue response generations cannot overwrite newer selection/Event context. Associated-people counts use unique canonical counterparts.

Terminal scan cancellation publishes its response after cleanup. Guarded lifecycle commands perform early admission before backup and transaction-bound revalidation afterward. Linux source recovery uses persistent encrypted, authority-bound, owner-only custody selected before the retention worker starts, plus the existing verified recovery-kit startup path. OS-vault custody and packaged policy remain unchanged. System Details distinguishes running source ONNX from unverified packaged OS isolation.

Targeted qualification and final verification are recorded in `IMPLEMENTATION_PLAN.md`. This is Batch 3.5 implementation, not the subsequent three-phase clean-room reaudit or release acceptance. World vNext and Batch 4 were unimplemented at that checkpoint; they were later delivered as World intelligence #3 and the Explore | Connections UI (#13, #31).

Final qualification: backend 676 passed / 47 skipped / 135 subtests; frontend 118 passed; build/diff check passed. Supported fresh-authority recovery/import/restore and restart preserved all compared effective domains and 34 assets/99 bindings. Completed-review path relocation is scoped to the disposable restore transaction with non-path comparison and guard reinstatement; live immutability is unchanged. Exact Event-form detachment remains unconfirmed, although stale face-selection refresh was reproduced and repaired. Full clean-room reaudit remains a separate next run.

## Batch 3 current implementation — schema v32

The current source implements Encounter Management and People Integration. Storage commands are `correct_encounter`, `create_manual_association`, and `retire_manual_association`; the existing review planner/completion accept a finalized target. FaceEngine remains the application boundary and the loopback API enforces existing capabilities. Reads require `view`; attachment/draft/finalization and manual create/retire require `add`; finalized metadata/participant/Relations correction requires `destroy`.

Migration 31→32 adds nullable target/revision fields to `photo_reviews`, a unique active-target guard, append-only `encounter_metadata_revisions` and `encounter_participant_revisions`, and the `effective_observations` compatibility view. Original observation immutability remains. Narrow insert guards authorize finalized media/participant additions only inside the appropriate STARTED journaled review/correction transaction. Existing identity corrections preserve face assignment and embedding ownership history; existing relation revisions preserve positive and negative decisions. Participant removal freezes the raw canonical component at correction time so later merges retain survivor participation.

Corrections and final attachment use `BEGIN IMMEDIATE`, authoritative revision preconditions, canonical deduplication, evidence regeneration, full graph replacement and same-transaction journal commitment. Drafts contribute no global index or graph truth. Move Face rejects changes to any Encounter with an active amendment; the older observation-correction command appends forward participant revisions so explicit presence cannot resurrect the corrected source. Encounter list reads hold one SQLite snapshot. Accepted face decisions retain server-derived `encounter_media_id` in existing JSON metadata to distinguish occurrence media from a reused embedding's enrollment image. No additional migration is needed. Manual assertions use normalized MANUAL_ASSERTION evidence, never legacy `person_associations`; separate operations for one active canonical pair reconcile to its existing assertion without advancing graph revision; retirement addresses one evidence ID. Historical person summaries now respect explicit archived/tombstoned read access rather than applying active-only lookup.

World reads use effective metadata/participation and the existing projection. No strength, clustering, recurrence-tier or World-node model changes were made. P11 checks interpret the new revisions and permit zero-face amendment reviews without weakening ordinary creation checks. Current test results and manual limits are recorded in IMPLEMENTATION_PLAN. Earlier dated checkpoint paragraphs below retain historical context and are superseded where they describe these Batch 3 features as deferred.


This document is a concise checkpoint of the stable implemented architecture. Detailed rules remain in `AGENTS.md`, `DOMAIN_MODEL.md`, and `p11/P11_INTEGRITY_MODEL.md`; phase scope remains in `IMPLEMENTATION_PLAN.md`.

## 2026-09-28 Batch 2 working-tree checkpoint

The 2026-10-01 correctness extension advances current staging to schema v31: one `excluded` field on existing `init_session_media` persists pre-grouping selection across restart. Media selection locks after grouping and never deletes historical objects. Finalized media is automatically disabled/excluded. Committed and active-draft references now rank together by canonical Person/draft key, with one combined quality policy and the shared proof-only duplicate guard. Only draft-created Persons display `Drafted`; the global index stays committed-only. Planning reloads authoritative groups before identity actions, stale selected membership clears, selected-face draft decisions are atomic, and delayed form-reset races are removed. Current-value form validation, 4.5-second default notifications, coordinate/crop-based 250×250 Peek In and a left-aligned review-header preference are implemented.

Schema v30 extends existing `photo_reviews`/`init_faces` staging for one active Encounter draft and serial pending reviews. `init_session_media` retains scan membership, including no-face supporting media; `photo_review_media` links one draft to its media. Saved Event details and per-face Person/Sighting decisions remain draft data. A deliberate Relations phase records one `INCLUDE` or `EXCLUDE` per canonical candidate pair, with shared-frame or same-Encounter-only support. Final `review.complete` uses the existing SQLite transaction and operation journal to commit Person, observation, participant, face, media, note, evidence and graph authority at once. `encounter_relation_decisions` is the sole new domain authority table because a missing positive evidence row cannot safely encode an intentional exclusion. Historical revisions retire rather than overwrite decisions. Correction consumes those decisions; merge preview refuses ambiguous pair collapse; archive/delete/merge guard active draft Person references.

Queue grouping is operator-confirmed before identity review. The current UI inspects finalized-media conflicts per photo, excludes those photos from a new grouping, accepts a bounded Encounter count, and may suggest distinct uploaded-subfolder groups when available. Scan-time identity groups are hidden until the Encounter boundary is confirmed. The active draft reuses committed matcher semantics through a transient candidate overlay; it never adds draft embeddings to the global index. The existing accepted-poor fallback and proof-only exclusion remain. Skip uses existing `init_groups.status` as temporary deferral and cannot satisfy a final face decision; remaining skipped groups return automatically when no other pending groups remain. Discard is the final `EXCLUDE` face decision. Exact media bytes are deduplicated and the encrypted physical object is reused; reimport cannot create another finalized Encounter. The frontend has one Event modal, identity resolution with a current-face box and page scroll, selected Relations controls, and final completion. Person Graph's existing canonical evidence read now reports distinct shared Encounter and directed note-reference summaries. No parallel Event, graph, media or index architecture was introduced; World scoring remains unchanged. Live authenticated UI verification is still pending.

## 2026-09-27 stabilization checkpoint

The current batch extends the existing atomic `review.complete` write: finalized `observations` own shared Encounter date/time/location/occasion/category/Event Note metadata and selected Event Note person IDs; `recognition_details` mirrors common fields for historical face presentation. Conflicting face decisions refuse completion before any journaled authority commits. Selected Event Note IDs are durable Encounter→Person provenance, searchable in read-only Events and Person Profile Events, with no Person relationship evidence or World edge. Person/Sighting Note selected IDs retain Person→Person `NOTE_REFERENCE`. Existing observation context and note subjects are reused; no parallel Encounter table was added. Canonical/effective participant reads preserve merge and lifecycle history.

Queue new-person confirmation passes rank, country, importance and added-by to existing person creation. Recognize and Queue load People for selected-ID suggestions. New/existing Sighting Notes use `RECOGNITION_DETAIL`; editable Person Notes remain in Person Profile; Event Notes remain Encounter context. Both review surfaces show one Event modal before Person/Sighting resolution and preserve Person fields with read-only Event context. Browse defaults to the existing ranked biometric gallery and offers an explicit ACTIVE `NO_FACE` list without match scores. A separate proof-only duplicate check runs only before new Person creation. Person profile requests use effective/raw view explicitly. Queue's new-to-existing draft clearing remains covered. Generated assets are rebuilt from `frontend/`.

The existing managed upload replaces >1 MB inputs with an approximately ≤1 MB JPEG as the sole retained historical media object; smaller uploads remain essentially unchanged. One tested 18,136,302-byte 6000×4000 JPEG became an 889,549-byte 1600×1066 managed JPEG. CPU ONNX detection transiently letterboxes that stored image into a 640×640 tensor (640×426 content with 107-pixel vertical padding); no second giant original or processing file is retained. Configured `max_image_edge` is currently unused; changing it requires quality/coordinate validation. Schema v29 adds `GOOD`, `POOR_ACCEPTED`, and `PROOF_ONLY` to existing embeddings and a preference field to Queue sessions. Search/index rebuilds exclude proof-only unconditionally. With GOOD available, preference ON uses GOOD and OFF adds POOR_ACCEPTED; with no GOOD, explicitly accepted poor samples are fallback references under either setting. A Person with only proof-only faces is `ENROLLED`, while one with no face is `NO_FACE`. Add Face remains independent of Encounters. Existing face-assignment and enrollment histories identify ENCOUNTER versus STANDALONE_ENROLLMENT origin; unproven legacy origin is UNKNOWN_LEGACY.

The new top-level Events and Person Profile Events surfaces are bounded, newest-first, read-only projections of finalized observations. They distinguish PRESENT, MENTIONED and BOTH; mention-only records do not claim participant media. Global Events GET uses the existing `view` capability. No Event mutation route, World node, relationship evidence or new authority table was added. The complete current UI map and role matrix are in `FEATURES_BY_TAB.md`.

## P11 integrity, rebuild, repair, revert, and recovery UI complete

P11-A through P11-E are complete and frozen. `ReadOnlyIntegrityChecker` explicitly opens current schema storage read-only/query-only, holds one deferred SQLite snapshot, runs the fixed P11 invariant registry, and returns deterministic bounded factual findings. `GlobalIdentityGraphService.rebuild_projection()` remains the explicit projection-only recovery command for `relationship_evidence → graph_connections`: it reuses normal projection semantics, refuses authoritative `ERROR`/`CRITICAL` ambiguity, replaces drift under `BEGIN IMMEDIATE`, validates before commit, advances the opaque revision only when the projection changes, journals `graph.projection.rebuild`, and runs the checker again after commit.

P11-A1 corrected and refroze `P11-NOTE-002` after R02 safely stopped on an occurrence-history contradiction. P11-C2A then completed the entire note revision → occurrence → `NOTE_REFERENCE` revision → graph audit after a second safety stop exposed the dependent evidence-history contradiction. The checker and shared graph authority now validate retired rows as immutable history, enforce current active occurrence/evidence cardinality separately, and project active evidence only. Valid repeated replacements and add/remove/re-add histories are clean; malformed retirement provenance, stale/duplicate current state, and projection drift remain detected. Wholly missing occurrence groups remain outside coverage. No normal note/evidence mutation, history, schema, API, or UI behavior changed.

P11-C implements exactly the two catalog entries; #114 retires R01 from the active catalog because archived/deleted canonical survivors are legal, keeping only historical replay. R01 accepts a typed P11-A token, restores only an otherwise-valid archived terminal survivor under `BEGIN IMMEDIATE`, preserves canonical/merge history, advances the lifecycle visibility revision once, journals atomically, refreshes the derived index, and runs full P11-A. R02 accepts a typed one-note/one-person finding token and deterministically executes one of five plans: append occurrence plus evidence, retire occurrence plus its active evidence, append missing evidence, retire-and-replace duplicate active evidence, or retire exact stale-active evidence. It never reactivates, deletes, retargets, or rewrites history. It validates shared active-only graph authority, updates only the affected directed aggregate, advances revision once for every active-evidence change including canonical collapse, and leaves revision stable for occurrence-only retirement. Every malformed, ambiguous, stale, unrelated, `P11-EVIDENCE-002`, or non-admitted `P11-EVIDENCE-001` state refuses. P11-E delegates only to these typed commands; there is still no startup hook, worker, polling, repair-all behavior, generic repair engine, or new repair.

P11-D adds one explicit whitelist entry, `identity.merge.revert`, for a deliberately narrow normalized-merge shape. Preparation requires clean untruncated P11-A, a complete `STARTED → COMMITTED` original journal and immutable merge manifest, an originally active/unmapped source, no conflict/profile/note/survivor-biometric mutation, the exact current merge post-state, and no later operation touching any manifest-affected entity. Its immutable token binds the original operation/type/status/history, affected entities, lifecycle and graph revisions, complete merge/projection fingerprints, and dependency state. Execution repeats the proof under `BEGIN IMMEDIATE`, restores only the source to a new `ACTIVE` lifecycle state, rebuilds the derived graph with normal authority, validates graph/FKs/history, appends a new committed revert operation, and appends `COMMITTED → REVERTED` to the original journal. Exact retry is idempotent. Unsupported, already-reverted, stale, changed, malformed, dependent, or ambiguous requests perform no mutation. Failed in-transaction attempts roll back source/graph/revisions/journals together and may record a separate bounded failed attempt. No merge manifest, conflict, affected item, evidence, correction, note revision, or old journal detail/history is deleted or rewritten. P11-E exposes only its prepare/execute boundary; there is no generic undo, revert-all, automatic eligibility discovery, startup hook, worker, polling, schema, or dependency change.

P11-E adds the administrator-only `/api/integrity/*` application/API boundary and an **Integrity & recovery** section under Debug/System. The application layer runs P11-A, emits a versioned bounded DTO that redacts paths, database diagnostics, note content, embeddings, and raw journal payloads, and maps only exact finding shapes to server-signed preparation references. R01, R02, and revert execution require server-generated immutable tokens; graph rebuild preparation is also token-bound while P11-B repeats its own authoritative preflight at execution. All routes explicitly require the existing `recovery` capability and remain available when recognition models are unavailable. The UI renders only backend plans/results, requires a reason plus explicit confirmation, discards stale tokens, retains operation IDs for idempotent retry, distinguishes committed post-check failure, and refreshes from the returned P11-A report. It performs no optimistic domain update, automatic check, polling, worker, scheduler, startup recovery, repair-all, or backup/restore action.

## P12 backup/restore hardening complete

P12 replaces portable format v2 as the current writer with an authority-aware format-v3 manifest. A code-owned media registry enumerates only stable schema bindings for enrollment sources/crops, initialization face sources/crops, historical recognition images, observation media, and persisted photo-review media from the completed SQLite snapshot. Manifests contain registry IDs, stable row identities, content checksums, protection/authentication facts, database/schema/journal/integrity fingerprints, and closure status; they contain no table/column/SQL authority, original filesystem paths, storage key, recovery code, passphrase, note content, or embeddings. Format v2 remains importable only when its legacy path set proves complete closure against the current server registry. Incomplete, malformed, ambiguous, future-format, newer-schema, wrong-key, unauthenticated, or semantically invalid backups are not restorable.

Restore is re-enabled only through administrator capability `database_restore` at `POST /api/backups/restore`. The request accepts backup ID, operation UUID, and bounded reason; actor identity comes from the authenticated session. One exclusive coordinator verifies the archive/manifest/key/database/media/journal/P11-A state, records live intent, creates and verifies a complete safety backup, stages database and media away from live paths, migrates only the staged database through the registered chain, rewrites media through stable registry bindings, authenticates protected media, rebuilds the untrusted graph with P11-B, and requires full P11-A before installation and after reload. The source journal is preserved; the restored timeline appends `graph.projection.rebuild` and `backup.restore`, while the safety backup preserves the displaced live timeline. Sidecar intent and durable receipts coordinate interruption only; they are not domain authority. Failure before confirmed success leaves the old state or restores the verified safety backup, records FAILED in the surviving timeline, and removes newly installed media. No authoritative repair is invoked automatically.

P12 changes no schema or dependency and adds no worker or polling loop. The existing backup/restore UI has only the compatibility changes required to consume server-owned `restorable` eligibility and stop sending `allow_incomplete`.

Safety Copy uses the recovery service's shared drive selector. Only the `recovery` capability can discover candidate drives or save a selection. The service admits destinations through OS mount metadata, derives the managed folder, and binds the selection to a volume identity. It revalidates the destination at Save and before status and automatic exports. Existing destination settings remain in place when a drive becomes unavailable. The [backup and recovery design](p12/P12_BACKUP_RESTORE_DESIGN.md) describes the filesystem boundaries.

## P13 runtime hardening complete

P13-A replaces the model-onboarding API's client-returned filesystem paths with opaque, expiring, single-use upload IDs and a server-owned `.model-authority` layout. `ModelBundleAuthority` validates bounded filename metadata, owns every upload target, and creates immutable candidate directories containing exactly `detector.onnx`, `recognizer.onnx`, `calibration.json`, `model-usage.json`, and a strict format-version-1/compatibility-version-1 manifest. Unknown fields or files, incomplete components, unsafe IDs/names, traversal, symbolic-link escape, oversized content, changed uploads, expired/reused references, duplicate bundles, and ambiguous authority refuse. Stale cleanup is bounded to recognized model-authority objects.

P13-B/C add server-owned compatibility preparation and atomic recognition-runtime activation. The signed, expiring token binds candidate and active fingerprints, format versions, calibration and usage declarations, CPU runtime facts, detector/recognizer contracts, and embedding dimension. Execution requires the exact token, a UUID operation ID, and the authenticated administrator actor. It revalidates, swaps only detector/embedder/configuration inside the stable `FaceEngine`, retains the previous known-good bundle, and writes a bounded operational filesystem receipt. Retry is idempotent, stale state refuses, failures restore runtime and active state, and explicit rollback uses the same preparation boundary. No domain journal entry or identity mutation is created.

P13-D/E/F add a cross-process instance lock; SIGINT/SIGTERM admission stop, queue cancellation, bounded drain, HTTP/database close and lock release; managed-root writability, free-space and symlink checks; recovered-key compatibility validation before vault replacement; SQLite foreign keys, busy timeout, WAL and `synchronous=FULL`; safe temporary cleanup; production INFO defaults; structured redacted events; and encrypted log rotation/retention. Logs exclude paths, secrets, keys, tokens, note contents, embeddings, SQL, and raw payloads. There is no heartbeat shutdown, restart, startup repair, silent graph rebuild, telemetry, download, scheduler, or new polling loop.

Model state remains operational filesystem state outside SQLite/domain authority and models remain proposal generators. The API exposes no model-storage paths and accepts no client paths or actor; UI-server and ONNX CLI startup resolve only the server-owned active-bundle state, with one bounded adoption path for a complete legacy local layout. Schema remains v28; P10/P11/P12 semantics, P12 backup authority/media registry, and domain journals are unchanged.

## P14 Windows packaging and licensing implemented; native-AMD64 candidate passed

P14 provides strict canonical [SFE3](p14/SFE3_CONTRACT.md) Ed25519 verification with one embedded public-key registry, a fail-closed MachineGuid-derived fingerprint v2, and bounded per-user HKCU persistence outside SQLite and domain journals. The authenticated loopback API exposes verified profile and validity plus administrator-only activation and replacement. Civilian suppresses structured Rank and Country while retaining stored values, saved decisions and encrypted recovery copies. Packaged Windows operation uses a centralized unlicensed policy that blocks ordinary product work while preserving authentication, local model prerequisites, backup/restore, P11 recovery, and support. No separate activation server, startup gate, browser heartbeat, feature flags, private signing key, or online activation exists. Unpackaged source development with licensing unenforced may simulate either profile through a launcher startup option (#242). The API applies it through the same request policy as a verified licence, reports it as `development_profile` beside `not_enforced`, refuses activation while it is active and ignores it whenever licensing is enforced.

The Windows x64 standalone/Inno design installs immutable binaries under Program Files while retaining the existing `%LOCALAPPDATA%\SentriFace` authority. It excludes model weights, never edits the database, preserves user authority on repair/upgrade/uninstall, rejects downgrade, requests P13 graceful shutdown, and installs/verifies an exact-executable outbound firewall rule. Real Windows 11 x64 development acceptance passed the source gate, Nuitka build, standalone and installed runtime, SQLCipher/keyring/native loading, unlicensed recovery, licensing refusal matrix, external-file model activation/rollback, exact firewall verification, clean install, repair, 0.9.9-to-1.0.0 upgrade, downgrade refusal, uninstall/reinstall preservation, failed-install rollback, artifact scan, checksum, inventory, and provenance. The accepted diagnostic installer SHA-256 is `4c403e3387bb178028cf6c7516c203d7a99b8535143776e79e8ce6a6c36cf074`; it is historical acceptance evidence, not the intended 2.0.0 release artifact. The 2026-09-21 hardening pass adds a product-isolated Windows source launcher and exact development reset; exercises real local ONNX prepare/activate/restart/rollback in that source profile; and produces a repeatable locked native-AMD64 pre-tag installer whose packaged SQLCipher/keyring/OpenCV/ONNX/loopback/shutdown checks and external model sessions pass without changing the pre-existing production inventory. A controlled non-exportable signing identity exists, but trust-store installation was not authorized, so the current artifact remains unsigned. Production acceptance remains pending a verified signed candidate, its disposable-Windows lifecycle and packaged model onboarding/rollback, and a clean exact `rc-v2.0.0` or `release-v2.0.0` build; a production token was not provided. Schema remains v28 and P10/P11/P12/P13 semantics remain frozen.

## Current phase

P10-F World UI and the complete P10 phase are frozen as of 2026-08-11 against the World v2 backend. World is a persistent top-level view with backend-normalized scope controls, authoritative totals/facets, ranked canonical people, revision-bound clusters and memberships, measured patterns, typed relationship pages, bounded finalized-event summaries, effective participants, independent raw provenance, exact evidence detail, and bounded supporting media references. Every semantic level performs a fresh revision/filter-bound read rather than expanding preview data. `EVIDENCE` preserves backend type/direction, raw and current-effective endpoints, source provenance, factual explanation, and explicit media availability; EVENT and EVIDENCE media share an inspection-only preview while retaining distinct origins. Collection pages are replaced rather than concatenated, retained detail is invalidated by lifecycle revision changes, and no continuous polling is used. P0 through P14 source implementation are complete; P14 historical lifecycle acceptance and the hardened native-AMD64 candidate gates pass, while signed/tagged production and current-artifact disposable-VM lifecycle acceptance remain pending; P10 through P13 remain frozen.

The final integration review found P10-FR-01 through P10-FR-04, and the bounded freeze-fix pass corrected all four. The first post-fix runtime gate then exposed one remaining P10-FR-02 validator mismatch for the frozen backend's empty `collection_not_requested` page state; the focused follow-up fixed that mismatch without changing the backend. The complete gate rerun passes focused and full automated verification, fresh empty-database World startup, same-revision deep navigation/Back restoration, direct WORLD_SCOPE → PERSON, and runtime g6 → g7 retained-hierarchy invalidation in light and dark themes. P10-FR-01, P10-FR-02, P10-FR-03, and P10-FR-04 are FIXED.

## Core principles

- The backend owns business logic and durable mutation boundaries.
- The UI renders backend state and sends operator intent; it does not own durable associations.
- The identity graph derives from authoritative relationship evidence.
- Raw identity and event history are preserved rather than rewritten or erased.
- Canonical identity provides the effective current view over raw historical records.
- Recognition results remain proposals until explicit operator finalisation.

## Domain services

- **Identity/lifecycle:** creates identified people, applies `ACTIVE`, `ARCHIVED`, `DELETED`, and `MERGED` semantics, and resolves canonical identity.
- **Observation:** owns events, media membership, immutable raw participants, effective corrected/canonical participants, and finalised co-observation history.
- **Notes:** owns Person/Sighting Notes, immutable revisions, explicit person-ID mention occurrences, and their `NOTE_REFERENCE` evidence. Event Notes and selected IDs belong to observation context and create no relationship evidence.
- **Graph:** owns normalized evidence operations, canonical projection rebuild/validation, and explainable graph reads.
- **Review finalisation:** commits completed multi-face decisions, accepted identity data, observation state, evidence, and journal history atomically.
- **Correction:** records observation identity corrections, Move Face, and Add Face with preserved provenance and affected projection rebuilds.
- **Merge:** `IdentityMergeService` provides read-only preview and normalized execution over the P8-A canonical and manifest primitives. It preserves raw provenance, applies explicit conflict strategies, updates canonical state, rebuilds the graph projection, and coordinates derived-index publication. P11-D can revert only the separately proven no-survivor-mutation/no-dependency subset; all other merge shapes refuse.
- **Intelligence:** `IntelligenceReadService` exposes deduplicated effective sightings, presence/temporal metrics, evidence-derived relationship analytics, and canonical operation-journal activity without adding an authoritative store or mutating the graph.
- **Graph reads:** `GraphReadService` exposes canonical Person Graph and World Graph read models, backend-owned filters, provenance summaries, and durable revision tokens. It reads authoritative evidence and normalized storage, not compatibility associations or frontend state.

## Mutation rules

Only backend application/domain services may mutate authoritative identity state. The UI and recognition pipeline may submit intent or proposals, but they cannot directly create graph truth.

Important mutations require a stable operation/idempotency ID and an operation-journal record. Each graph-affecting authoritative change, its evidence changes, its derived projection update, and its journal transition must commit in one SQLite transaction. Durable graph mutation crosses the `GlobalIdentityGraphService` and storage transaction boundary; React state, recognition scores, queue grouping, and legacy client graph objects are never graph inputs.

## Current authoritative data sources

| Source | Authority |
| --- | --- |
| `persons` plus lifecycle/canonical fields | Raw identity records and current canonical mapping |
| `observations`, media, raw participants, face assignments, and corrections | Event truth and preserved identity-decision history |
| `notes`, `note_revisions`, and saved mention occurrences | Note history and explicit person references |
| `relationship_evidence` | Relationship/graph truth with independent provenance |
| `operation_journal` | Important operation and status history |
| `merge_operations`, affected items, and conflict resolutions | Normalized merge history, affected-item provenance, selected strategies, and inverse data |

`Sighting`, `PresenceAnalytics`, `RelationshipAnalytics`, profile intelligence, `graph_connections`, vector indexes, canonical groupings, and UI graph layouts are derived read models or caches, not authoritative sources.

Compatibility stores are not current truth: `persons.notes` mirrors the latest normalized profile-note revision; `person_operations` is legacy history; `person_associations` is available only for explicit historical/raw reads; and `recognition_details` preserves legacy recognition/photo-detail history. Current profiles, activity, graph relationships, identity resolution, sightings, and presence metrics use normalized sources.

## P9 read behavior

- One current sighting is one finalized observation plus one effective canonical person, regardless of duplicate face detections or media count.
- Corrections determine current effective participation; immutable raw participants and correction operation IDs remain visible as provenance.
- Merge resolution aggregates source observations and embeddings into the canonical survivor without rewriting original ownership or timestamps.
- Presence metrics expose observation count, first/last seen, monthly trend buckets, observed-location counts, and a documented descriptive frequency value/label.
- Relationship analytics read active `relationship_evidence`, including independent type counts and first/last occurrence. Evidence count is reported as strength; no unsupported probability is invented.
- Profile activity comes only from `operation_journal`. No-face identities use the same read models without automatic identity or enrollment creation.
- The backend computes these values. The React People view renders them and retains `recognition_details` only for legacy face/photo-detail presentation.
- `/api/persons` supplies versioned collection statistics, presentation fields, and sort orders. `/api/person` supplies normalized profile notes/mention occurrences, relationship rows, relationship counts, and operation-journal activity. Its optional `view` query defaults to `effective` for People and recognition profile entry; the only explicit values are `effective` and `raw`. `include_archived=1` retains the historical/raw inspection behavior. The tab-based frontend has no addressable person-profile URL; a fresh direct API read uses the same default contract.
- `/api/person-relationship-graph` is the bounded, versioned subgraph read contract for the existing relationship modal. It owns graph membership, canonical endpoints, lifecycle state, evidence/counts, breadth-first depth, truncation, and revision metadata; React owns only coordinates and visual interaction state.
- Current identity mutations trigger authoritative People/profile/deleted-face reads. React does not synthesize lifecycle, canonical ownership, embeddings, activity, or aggregate intelligence after a write.

## P10-A graph read behavior

- `/api/person-graph` returns one canonical root, its evidence-derived relationships, UI-ready node state, canonical endpoints, evidence-count strength, occurrence bounds, directionality, and summarized provenance.
- `/api/world-graph` version 1 returns the complete canonical node/edge compatibility projection plus summary intelligence. Merged aliases collapse into their survivor; canonical self-edges are suppressed; archived and deleted terminal identities remain historical nodes.
- `/api/graph-revision` exposes the current opaque revision and can compare a client-supplied `current_revision`. Person and World responses carry the same revision and a generated timestamp.
- Filters are backend semantics: inclusive date occurrence bounds, exact case-insensitive observation location, canonical lifecycle/country/rank/priority facets, P9 descriptive frequency threshold, and post-scope evidence-count strength threshold.
- `relationship_evidence` remains the edge source. P10-A does not read `person_associations`, expose raw evidence rows, add layout coordinates, or cache graph responses.
- Schema v27 adds the singleton `graph_state` counter plus indexes for active evidence endpoint/time reads and finalized observation time/location reads. Revision changes share the mutation transaction; committed idempotent retries retain the prior token.

## P10-B Person Graph UI behavior

- The People profile header and association section open a full Person Graph workspace using only `/api/person-graph`.
- React renders backend nodes, endpoints, evidence counts/types, strength, occurrence bounds, provenance summary, lifecycle, biometric state, representative media, and allowed actions without reconstructing relationships.
- `personGraphLayout.js` uses only backend-provided nodes and `root_person_id` for deterministic radial multi-ring coordinates. Edges never determine membership or placement.
- The workspace supports pan, zoom, hover, node/edge selection, evidence inspection, empty graphs, and large node collections. Archived and deleted nodes remain visibly historical.
- Navigation checks backend `allowed_actions`; restricted nodes remain selectable for inspection and show the backend-derived restriction instead of opening another graph.
- Graph revision is an opaque consistency token. In the current offline single-user model, the UI validates it at lifecycle boundaries and after known graph mutations. Continuous polling is intentionally avoided.
- The opening graph read stores its token. Closing retains the read model; returning validates once through `/api/graph-revision`, reuses an unchanged model, and fully reloads a changed model. Successful merge, correction/move-face, archive, delete, restore, finalized review, queue acceptance, and graph-affecting note writes invalidate the retained model. Manual refresh fully reloads it. No mutation patches local nodes or edges.
- No World route, view, request, rendering, or layout was added.

## P10-C World Graph architecture decision

- World is a scope-first, spatial/temporal exploration of the global identity graph, not a zoomed-out Person Graph. Its purpose is to surface significant people, evidence-derived relationships, activity patterns, and their time/place context, then let the operator progressively ask for explanation.
- The initial World experience is Level 0 overview data, followed by Level 1 important people/read-model clusters, Level 2 canonical person relationships, and Level 3 evidence/finalized-event detail. Every response and expansion is bounded and revision-consistent. The backend owns membership, clustering, ranking semantics, canonical collapse, evidence aggregation, filters, totals, and truncation; the frontend owns coordinates, camera, selection, and presentation.
- Canonical people are the only current relationship nodes. Active, archived, and deleted identities remain representable; merged sources remain historical provenance but collapse into their survivor. `NO_FACE` is biometric state, not an unknown node type. `UNIDENTIFIED` is a distinct identity state exposed by World API v2.
- Finalized observations/events are secondary evidence-detail objects and appear only on explicit drill-down. Locations remain filters/facets because the current source is free-text observation metadata and has no stable location identity. Read-model clusters are ephemeral summaries for one query/revision and never authoritative organizations or associations.
- One finalized observation is already the grouped-encounter unit; sightings are derived detail records, not nodes, and no cross-observation encounter group may be inferred. Overview edges aggregate scoped person-pair relationships between summaries, Level 2 edges remain evidence-derived person relationships, and Level 3 may expose finalized-event participation. Each edge states its type and aggregation/strength basis.
- Unresolved and finalized-unknown face decisions are not participants, sightings, nodes, or relationship endpoints. Repeated unknown appearances cannot be linked from recognition similarity. Tracked unknown nodes require a future explicit operator-finalized authoritative entity/lifecycle; until then only aggregate finalized unknown/non-participant decision metadata is permissible, never draft review state.
- Backend filters must support effective date/recent scopes, location facets, lifecycle, identity/biometric state, country, rank, priority, evidence/relationship type, descriptive frequency, and scoped evidence-count strength. Responses echo resolved filters and `as_of`; the UI sends intent and does not recreate semantics.

## P10-D World Intelligence read-model decision

- World is an intelligence system over one normalized identity environment. Authoritative World entities are canonical people and finalized observations/events. Person relationships and event participation are authoritative-record projections. Clusters, patterns, salience/ranking, aggregate edges, trends, and explanations are derived, revision-bound read objects.
- Clusters are deterministic groups over the scoped evidence-derived person graph. They have an algorithm/version, parameters, member set, revision-bound ID, and evidence-based membership explanation. They are not organizations or durable entities; location/time similarity alone cannot create membership.
- The supported detail model is Level 0 `WORLD_SCOPE`, Level 1 `CLUSTER`, Level 2 `PERSON`, Level 3 `EVENT`, and Level 4 `EVIDENCE`. These are semantic backend request levels, not frontend zoom states. Events and evidence appear on focused drill-down, not in initial topology.
- Evidence, photos, notes, sightings, detections, embeddings, locations/time buckets, journal entries, proposals, and pattern cards are never topology nodes. Event-to-event edges are excluded until an authoritative event-link model exists. Cluster-to-cluster edges are explicitly aggregate counts, not assertions about every member.
- Initial intelligence is limited to deterministic activity change, relationship change, emerging evidence-based clusters, recurring time/location context, and data-quality limitations. Every pattern declares subjects, windows, baseline, metrics, thresholds, sample sufficiency, calculation version, supporting counts, and evidence expansion. Intent, affiliation, risk, sentiment, causation, demographics, prediction, identity confidence, and opaque AI summaries are prohibited.
- Structured explanations separate factual factors from derived calculations. Relationships explain evidence counts/types and occurrence bounds; clusters explain qualifying member edges and grouping rules; people separate explicit priority from computed activity/connection/recency factors; patterns show current and baseline values, windows, thresholds, and limitations.
- Backend filter order is normative: scope events/evidence; resolve canonical identities and suppress self-links; apply eligible-person state/profile filters; aggregate/threshold relationships; then compute clusters, patterns, salience, ranking, and facets. Requested and effective filters, `as_of`, missing-location policy, and semantics version are echoed.
- The minimum contract is `/api/world-graph` version 2 with level, typed focus, filters, ranking intent, limits, and revision-bound cursor/expansion tokens. A common envelope carries typed people/clusters/events/patterns/edges, explanations, scope totals/facets, algorithm versions, counts, and truncation. Separate overview/cluster/person/event routes are not justified yet.
- All responses are capped. Small scopes may return a complete bounded Level 2 graph; 10,000-person scopes start with server-aggregated Level 0/1 data and lazy expansion; 100,000-observation histories require indexed server-side aggregation and on-demand event/evidence pages. Derived caches remain optional, measured, revision-keyed, and rebuildable.

## P10-E World API v2 implementation

- `/api/world-graph?version=2` accepts the five semantic detail levels, typed focus, normalized World filters, deterministic ranking intent, hard per-object limits, `as_of`, revision, and revision-bound cursor. Version 1 remains unchanged for compatibility.
- The backend returns typed people, ephemeral evidence-connected clusters, finalized events, bounded provenance evidence, evidence-derived relationships, and qualified descriptive patterns in one revision-consistent envelope. It owns scope totals/facets, effective filters, ordering, clustering, explanations, truncation, pagination, and expansion identity.
- `WORLD_SCOPE` pages ranked people and bounded cluster/pattern summaries; `CLUSTER` expands one revision-bound component; `PERSON` returns a bounded scoped relationship neighbourhood without Person Graph layout assumptions; `EVENT` returns finalized observation detail; `EVIDENCE` returns bounded source provenance. No level is a UI zoom threshold.
- Clustering uses deterministic connected components over qualifying scoped evidence relationships and requires at least two members. Explanations expose algorithm/version, parameters, member/relationship/evidence counts, types, and occurrence bounds. The initial pattern surface is limited to measured missing-location data quality. There is no intent, affiliation, organization, risk, prediction, anomaly, or hidden-AI conclusion.
- Existing normalized persons, finalized observations/participants/corrections, active relationship evidence, notes/mentions, merge history, and operation provenance remain authoritative. World has no table or cache. SQL performs evidence/event scoping and aggregation; event/evidence detail is always bounded and lazy.
- The shared opaque revision now covers finalized events even when no relationship edge is created. Schema v28 only narrows the existing person metadata trigger so unrelated metadata does not invalidate World; it adds no World truth. Revision-bound cursors reject stale or mismatched snapshots.
- Frontend responsibility remains limited to future rendering, layout, interaction state, and request intent. No World route, view, visualization, React logic, or generated frontend asset was added.

## World scaling and compatibility assessment

- `/api/world-graph` version 1 is sufficient only for a small Level 2 person-to-person projection. It already has canonical nodes, evidence summaries, filters, revision, generation time, and counts, but returns the complete matching graph.
- Version 2 implements the P10-D object, explanation, scope, filter, hard-bound, and pagination rules. Evidence/event detail is lazy and bounded. Version 1 remains compatibility-only.
- Revision-input tests cover finalized event visibility, relationship evidence, canonical/lifecycle/profile changes, stale cursor rejection, and irrelevant draft/tag metadata writes.
- Version 1 still walks complete graph inputs and is unsuitable for medium/large World loading. Version 2 bounds serialized objects, pushes event/evidence scoping and pair aggregation into SQL, pages every selected collection, and dispatches focused person/event/evidence requests without global ranking or clustering. Global work is restricted to overview and cluster resolution.
- No cache or dependency was added. Exact-scale acceptance shows the remaining dense work is bounded, set-based, and approximately scale-driven; no cache, materialized authority, worker, index, schema change, or new dependency is required for the P10 contract.

## P10-E readiness history and 2026-08-11 freeze review

The implemented hardening correctly deduplicates `(finalized observation, terminal canonical person)` before activity, ranking, patterns, and totals. Directed relationship aggregation preserves a single consistent direction. Explanation objects state calculation scope, method, strongest factors, thresholds/samples where applicable, and limitations; ranking objects state intent, reason, scoped metrics, position, deterministic tie-break, and that values are ordering measurements rather than confidence. The 2026-08-10 freeze review reopened the correctness and contract gates described below.

Progressive reads use explicit collection intent. `WORLD_SCOPE` owns global summaries; `CLUSTER` independently pages members or relationships; `PERSON` independently pages relationships or finalized event summaries; `EVENT` independently pages effective participants, evidence, or media references; and `EVIDENCE` is a bounded provenance read. Implemented collection pages expose total/returned counts, `has_more`, a scope/revision/collection-bound cursor, and truncation reason. Raw/effective participant provenance is an explicit mapping. Focused person/event/evidence reads do not execute global ranking or clustering, and person event summaries batch their participant/evidence/media counts instead of issuing one query per event. The freeze findings below supersede the earlier claim that every unrequested child is fully lazy.

The reproducible `scripts/benchmark_world_v2.py` fixture measures single local reads; latency is measured without allocation instrumentation and Python peak allocation is measured in a separate repeated read. The fixture uses normalized finalized rows but bypasses production writes solely to seed scale. Results on 2026-08-09:

| Dataset/read | Latency | SQL reads | Peak Python allocation | Payload | Pagination |
| --- | ---: | ---: | ---: | ---: | --- |
| A: 100 people / 10,000 observations, `WORLD_SCOPE` | 24.99 ms | 7 | 0.16 MiB | 66,004 bytes | 25 people, `has_more=true` |
| A, `PERSON/EVENTS` | 3.63 ms | 13 | 0.17 MiB | 49,020 bytes | 25 events, `has_more=true` |
| A, focused `EVENT/PARTICIPANTS` | 2.16 ms | 13 | 0.02 MiB | 3,826 bytes | complete |
| B: 10,000 people / 1,000,000 observations, `WORLD_SCOPE` | 2,008.12 ms | 5 | 8.74 MiB | 66,050 bytes | 25 people, `has_more=true` |
| B, `PERSON/EVENTS` | 36.61 ms | 11 | 4.97 MiB | 49,020 bytes | 25 events, `has_more=true` |
| B, focused `EVENT/PARTICIPANTS` | 18.43 ms | 13 | 2.15 MiB | 3,826 bytes | complete |

Query restructuring removed repeated overview scans, applies sparse correction/merge adjustments to direct scoped aggregates, and reduced focused Dataset B person-event reads from the diagnostic 23.7 seconds/134 statements to about 37 ms/11 statements. The overview SQL pass combined activity and location counting, removed runtime SQL location normalization, and combined canonical/person projection reads. On 2026-08-10 an adaptive unfiltered sparse path was added: it scans the covering participant primary-key index first only when no multi-participant observation exists, while dense and filtered scopes retain observation-first traversal. In an alternating same-connection p50 comparison, the 10,000-person/1,000,000-single-participant-observation overview improved from 3,257.85 ms to 2,273.42 ms; a 100,000-observation/1,000,000-participant dense overview remained effectively unchanged at 613.86 ms versus 613.96 ms. These are diagnostic p50 results, not the required full cold/warm p50/p95 matrix.

The stabilization pass closed every recorded correctness and contract finding. World v2 reads now use one explicit SQLite snapshot beginning with the revision read. Effective evidence endpoints share correction-before-canonical resolution across projection and expansion, exact relationship predicates prevent self-edge/cross-edge leakage, and evidence counts agree with complete supporting cursor walks. The backend supplies bounded overview relationships, cluster ranking/activity, person cluster membership, exact evidence-to-media navigation, independent raw participant provenance, paged location facets, explicit unrequested children, and `NOT_LOADED` neighbour analytics. Expansion-token compatibility fields are absent from active JSON. Evidence materialization is batched: the representative 25-item EVENT page fell from 78 to 17 statements including event summaries, and the empty 1,000-person evidence read is at most 6 instead of 1,004.

The final mandatory matrix completed on 2026-08-11 in `docs/p10/benchmarks/P10_WORLD_BENCHMARK_RESULTS_POST_OPT.json` using three cold and five warm samples per read. Dataset B dense warm p50 improved from 206.09 seconds to 15.73 seconds for unfiltered overview, 111.06 seconds to 12.92 seconds for date filtering, 128.07 seconds to 11.51 seconds for location filtering, 415.76 seconds to 1.13 seconds for person events, 418.79 seconds to 1.00 second for correction-heavy person events, 209.27 seconds to 0.41 second for person relationships, and 248.93 seconds to 24.18 seconds for cluster members. The three-page location-facet walk improved from 674.42 seconds to 53.06 seconds. Corresponding Dataset A/B SQL counts remain constant, payloads and returned collections remain bounded, and every cursor walk completes exactly. Dense-B Python allocation is explicitly `NOT_PRACTICAL_DENSE_B_TRACEMALLOC_DISTORTS_RUNTIME`; product latency remains separately measured. P10-PERF-01 through P10-PERF-05 pass without a cache, materialized view, worker, dependency, index, schema, or frontend change.

## Person Graph reuse boundary

- Reuse the opaque revision token, immutable replacement model, canonical/lifecycle semantics, backend `allowed_actions`, evidence-count strength, occurrence/provenance explanations, and the rule that React owns only presentation/interaction.
- Do not reuse the person-centred radial membership model, complete-graph loading assumption, homogeneous person-node schema, client-only full-response refresh strategy, or the assumption that edge weight alone communicates importance. World requires scope-first levels, typed summary/detail objects, server-side ranking/clustering, bounded expansion, and density-aware presentation.
- P10-F1 `WORLD_SCOPE`, P10-F2 `CLUSTER`, P10-F3 `PERSON`, P10-F4 `EVENT`, and P10-F5 `EVIDENCE`/supporting media are frozen against the additive v2 contract. The final integration/adversarial gate verified the full chain without granting the frontend canonical, topology, ranking, cluster, evidence, media, filter, or truncation authority.

## Known deferred work

- P14 update delivery remains out of scope. Real-host unsigned Windows x64 acceptance passes; a clean tagged build with trusted timestamped Authenticode signatures is still required before release publication. No production token was provided during acceptance.

## Current operational notes

- A frozen/windowed Windows build displays fail-closed model, storage, license,
  runtime, and network-policy startup failures in a native error dialog in
  addition to the diagnostic console message. Startup safety behavior is unchanged.
- Destructive Windows test/support cleanup utilities are documented in
  `tools/dangerous_scripts.md`. They are outside normal uninstall, which remains
  data-preserving; the full wipe removes local authority and is irreversible.

### #115 Backup rotation

Backup publication, staged recovery proof, and automatic rotation use separate
commit points. `BackupService` owns managed snapshots and the existing staged
restore authority. `RecoveryService` owns custody, destination admission and
Safety Copy rotation. Authenticated proof is disposable local evidence. Its loss
preserves artifacts and requires reassessment. See the
[P12 backup and restore design](p12/P12_BACKUP_RESTORE_DESIGN.md).
