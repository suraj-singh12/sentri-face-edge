# P12 backup and restore design

Status: **Implemented.** P12 hardens portable backup creation, validation, staged migration, and guarded restore without changing schema, dependencies, the P11 repair/revert whitelist, or the offline security model.

## Authority boundaries

The encrypted SQLite database remains authoritative for persons, enrollment provenance, observations/participants, normalized notes and mention history, relationship evidence, corrections, merges, and the immutable operation journal. Durable referenced media is authority/provenance that must close over the database snapshot. `graph_connections`, graph revision value, vector indexes, World/graph projections, analytics, and layouts are derived. A backup manifest is signed-by-content evidence describing an archive; it is never domain authority and cannot choose a mutation target.

P12 uses four distinct protections:

1. SQLCipher keeps the database encrypted with the source installation master key.
2. Protected media keeps its existing authenticated-encryption contract.
3. The outer portable export is independently authenticated by the export passphrase.
4. The recovery kit separately transports the source master key for another installation.

Portable restore is therefore not key-independent. Format v3 stores only a non-secret SHA-256-derived key identifier. A missing or wrong source recovery-kit key fails during manifest verification, before staged mutation. Keys, recovery codes, passphrases, plaintext media, note content, embeddings, raw journal payloads, SQL, and stack traces never enter the manifest, restore receipt, journal result, or API response.

## Batch 3.6 multi-media qualification

Registry-owned review/session media also supply shared write-admission/P11 source provenance. Every retained photograph can support completed authority even when no new embedding is created; accepted occurrence-media pointers remain observation-scoped. The backup pipeline retains its exact registry bindings, file hashes/authentication, closure and staged/final P11 checks. Complex encrypted export/import/restore into a supported fresh Linux source authority and normal restart are qualified in IMPLEMENTATION_PLAN. Immutable old failed-validation fingerprints are not silently rewritten; create a new verified backup after repair.

## Server-owned media registry

`src/sentriface/media_registry.py` is the only authority for durable media binding enumeration and rewrite. Each fixed entry owns its table, stable identity columns, path column, media class, protection expectation, and `RELOCATE` behavior:

| Registry ID | Stable identity | Media class |
| --- | --- | --- |
| `embeddings.source_image` | `embedding_id` | enrollment/face source |
| `embeddings.crop_path` | `embedding_id` | enrollment/face crop |
| `pending_additions.source_image` | `pending_id` | staged enrollment source |
| `pending_additions.crop_path` | `pending_id` | staged enrollment crop |
| `init_faces.source_image` | `init_face_id` | durable initialization source |
| `init_faces.crop_path` | `init_face_id` | durable initialization crop |
| `recognition_details.image_path` | `detail_id` | historical recognition media |
| `observation_media.media_path` | `observation_id`, `media_id` | finalized observation media |
| `photo_reviews.media_path` | `review_id` | persisted review media |

Archived, deleted, merged, corrected, repaired, reverted, and restored histories need no separate entries because they retain the same stable referenced rows. Initialization-session `source_path` is a scan provenance container that may be a directory rather than a media object; after restore it is derived by server code from the restored initialization-face sources. The manifest cannot supply a table, column, SQL fragment, or destination path.

## Portable manifest version 3

The current writer emits `format_version = manifest_version = 3`. The bounded manifest includes:

- backup ID, creation time, application/schema compatibility facts;
- database archive name, size, and SHA-256;
- non-secret storage-key identifier;
- people/enrollment counts;
- journal structural fingerprint and operation/history counts;
- P11-A status, finding invariant IDs, and report fingerprint;
- content-addressed media objects with archive path, ciphertext checksum/size, protection flag, and authenticated plaintext size;
- one stored or missing registry binding for every non-empty durable media reference in the snapshot;
- reference/file/missing counts, completeness, media-closure status, and computed restore eligibility;
- a canonical manifest fingerprint covering every other field.

Verification rejects future or malformed versions, unsafe/archive-traversal paths, extra or duplicate archive entries, duplicate/ambiguous stable bindings, unknown registry IDs, malformed stable identities, absent database rows, path-fingerprint mismatch, missing assets, checksum/size/authentication mismatch, closure/count mismatch, database/schema/FK failure, journal-fingerprint mismatch, P11-A mismatch, or false restore eligibility.

Legacy format v2 may still be imported/exported only when its complete declared original-path set exactly equals the current registry-derived path set in its database. It cannot guess newly registered references. Format v1 remains database-only and non-portable.

## Coherent backup creation

Operators create authorized backups from **Settings → Backups & restore** or the contextual **Back up** notification. Administrators select a Safety Copy destination from the detected removable drives. Refresh rediscovers the available drives and Save explicitly commits the selection.

The API operation gate gives backup creation exclusive application access against graph/media-changing requests and the existing maintenance cleanup. The service completes an encrypted SQLite backup first, then enumerates all durable bindings from that immutable snapshot. Each distinct source path is resolved server-side, copied into managed protected storage, content-addressed, authenticated, and compared with its pre-copy device, inode, size, and modification time. Deduplicated media retains every stable row binding.

Missing media is recorded factually, never fabricated. A missing or concurrently replaced/truncated file makes `media_closure_status = INCOMPLETE`, `complete = false`, and `restorable = false`. The directory can remain a verified diagnostic backup, but restore has no override. Final metadata is written and re-verified only after database, journal, P11-A, assets, bindings, and closure agree.

## Authoritative validation path

`BackupService.verify_backup()` is the one archive-directory validation path used by create, list, export, import, safety backup, and restore. For format v3 it proves:

1. manifest version/canonical fingerprint and source-key compatibility;
2. database checksum, SQLite integrity, foreign keys, schema/count facts;
3. journal structural fingerprint;
4. safe unique media objects and authenticated protected contents;
5. exact server-registry stable-binding closure;
6. completeness and restore-eligibility truth;
7. P11-A semantic fingerprint.

A clean P11-A report is required except isolated `P11-GRAPH-001` projection drift. That one state may be archived as `PROJECTION_DRIFT` and restore-eligible because the imported projection is never trusted and must be rebuilt. Any authoritative error/critical finding or truncated report makes the backup non-restorable.

## Guarded staged restore

`restore_backup()` is serialized by the service lock and the exclusive API operation gate. Its order is:

1. validate backup ID, UUID operation identity, archive/manifest/key/schema/closure and free space;
2. reject conflicting operation identity or return the durable committed receipt/idempotent journal result;
3. append a live `backup.restore` STARTED intent with bounded facts and write a versioned sidecar;
4. create, verify, and protect a complete restorable safety backup of current live database and media;
5. copy the candidate database/media to unique non-live staging locations;
6. migrate only the staged database through the contiguous registered migration chain;
7. rewrite every media reference by registry ID and stable row identity;
8. authenticate staged media and verify closure;
9. run P11-B on the staged database with a restore-derived operation UUID;
10. require clean staged P11-A and closure again;
11. append and commit `backup.restore` in the staged source timeline;
12. install unique media, atomically replace the database, and reload the store/vector cache;
13. require final P11-A and live media closure;
14. publish the durable result receipt and remove intent.

### Recorded integrity versus current eligibility (#114)

The manifest `integrity` block and `restorable` flag are historical facts recorded when the backup was made and are never rewritten. Verification authenticates the recorded block by exact recomputation from the authenticated database under the current P11-A contract or, only when that differs, under the exact pre-#114 active-only survivor contract. Restore eligibility is then decided under the current contract. Reassessment applies only to a complete, untruncated, self-fingerprinted `BLOCKED` report whose blocker list is exactly `["P11-IDENTITY-003"]` at the manifest's schema, with the manifest fingerprint, storage key and database SHA-256 authenticating. For the current schema the block must also equal the exact legacy recomputation and the current P11-A must be clean; an older schema is eligible pending the mandatory staged migration and P11-A. Empty, missing, malformed, duplicated, truncated, mixed or inconsistent blocker metadata is never promoted, and a clean recorded report is listed only if it is well formed and agrees with the manifest. Listing, import, verification and restore share one evaluator. A malformed manifest affects only its own entry, and restore reads only the selected backup. Listing memoizes per backup keyed on the parsed manifest content and the database SHA-256 (never mtime or a self-declared fingerprint), drops the entry on any failure, and does not cache a result if the database digest changes during evaluation; import and restore always recompute. The API reports current `restorable`/`integrity_status` plus `recorded_restorable`/`recorded_integrity_status`.

Managed manifests written by creation and import are serialized compactly, refused before publication if they would exceed `MAX_MANIFEST_BYTES`, and read back through the bounded reader before the backup is published, so an accepted import (including its added import fields) is always listable. Local snapshots (including restore safety and pre-migration backups) need only fit the bounded reader, so recovery and upgrades are never blocked by import headroom. Export reserves headroom for the bounded import fields (longest generated backup ID, provenance ID and timestamp), so every archive it produces can be imported; a manifest without that headroom is refused explicitly at export instead of producing an archive whose recovery import would fail. Automatic disaster-recovery backups create their snapshot with an explicit `require_export_headroom` option, so a snapshot that export would refuse is refused before publication and before local retention runs; repeated maintenance attempts therefore never displace existing restore points or external archives. Serialization does not affect `manifest_fingerprint`, which hashes the canonical parsed object.

The staged migration validator accepts projection drift only because P11-B immediately follows; foreign keys, lifecycle/canonical state, relationship evidence, and all other domain validation remain strict. Newer schemas and missing/failed migration steps refuse. The imported archive is never modified.

## Graph and history

Imported `graph_connections` and graph revision are not authority. P11-B replaces the projection from active relationship evidence under its existing transactional/journal/revision rules. P11-A must then report `P11-GRAPH-001` clean. Vector indexes are reloaded afterward as derived caches; recognition models are not required for backup, validation, or restore.

The source database's existing journal rows and status history are preserved. The restored timeline appends the P11-B rebuild and one `backup.restore` STARTED-to-COMMITTED operation. The displaced live timeline is not merged into it; the complete safety backup preserves it. If installation does not succeed, the surviving old/safety timeline transitions its STARTED restore to FAILED. Journal and receipt facts are bounded to backup/manifest/schema/safety/database/media/graph/integrity/result identifiers and fingerprints.

## Crash and rollback coordination

Media is installed first into a new unique path that the live database does not yet reference. Only a fully verified staged database is then atomically moved over the live database. Thus a process interruption yields either the old database referencing old media or the committed candidate referencing fully installed new media.

The sidecar records coordination state, operation and backup IDs, a manifest fingerprint, the restore token, the safety-backup ID, and the unique final media root. Recovery matches those fields to the surviving journal and derives the owned media path from the token. Startup retains unresolved intents regardless of age. Automatic managed rotation preserves the backups named by an unresolved intent.

- A COMMITTED journal entry needs clean P11-A and authenticated media closure before recovery can publish or return success. A retry of a completed receipt checks current live consistency.
- A STARTED entry on the verified displaced timeline is marked FAILED. This also covers an interruption before the first intent write. Retrying its UUID reports the failed attempt and a new UUID starts a new attempt.
- An unverifiable state reports `UNRESOLVED` and retains the intent. Cleanup removes candidate media only after verifying the live timeline and proving it has no references into the candidate directory.

Handled failures after database replacement attempt to reinstall the verified safety database and reload the engine. A compound failure preserves candidate media and the intent and returns an indeterminate error. Restore flushes installed data before publishing it and uses the same directory-sync helper as managed backup publication. That helper syncs directories on POSIX. Windows uses the platform rename and file flush semantics. A process interruption test cannot establish sudden-power-loss guarantees on either platform.

## API boundary

`POST /api/backups/restore` explicitly requires administrator-only `database_restore`, works without recognition models, and accepts only `backup_id`, `operation_id`, and optional bounded `reason`. Actor comes only from the authenticated session. Paths, actors, incomplete overrides, SQL/table/column selectors, and arbitrary options are rejected. Typed results distinguish `REFUSED`, `ROLLED_BACK`, `COMMITTED`, operation conflict, and the exceptional indeterminate committed-postcheck state.

No backup/restore command exists under `/api/recovery/*`; that namespace remains recovery-kit/disaster-readiness configuration. P12 adds no automatic restore, polling, worker, scheduler, or new UI workflow.

The Administrator's Safety Copy selector lists eligible volumes from the OS mount table. `GET /api/recovery/destinations` supplies a server-issued selection ID for each managed `SentriFace Backup` destination. `POST /api/recovery/configure` requires that ID and admits the volume again. Both routes require the `recovery` capability. Existing destinations retain their stored path and recovery code. A drive with an existing kit is writable by configuration only if this installation's current code authenticates the kit to its storage key. Status and automatic writes check the current mount and use an opened local directory. New configurations also retain the selected filesystem's identity to detect a replacement drive. The automatic export stages the portable archive in the local data authority, then encrypts directly to a temporary file on the admitted drive before publishing it there. With #115, staging, exclusive no-clobber publication, read-back proof and owned-only deletion run inside that held directory: each path-based step first checks that the destination's identity still equals the held handle, and a moved, replaced or no-longer-admitted drive records `destination-unavailable` instead of writing. Locks are acquired in operation gate → managed backup root → Safety Copy destination → recovery custody order; the former separate destination mutex is removed.

## Proof-gated retention and Safety Copy (#115)

Managed and external automatic rotation each require their own retained recovery
anchor. Automatic rotation counts proven, owned, unpinned copies. A nonpositive
count disables trimming. Safety, pre-operation and pre-migration copies and
active restore sources retain their protection. Unproven, blocked, incomplete,
inaccessible and unrelated artifacts can sit above the configured count. A
failed or unproven replacement never permits rotation. Explicit backup deletion
keeps its existing capability and confirmation. A duplicate import approval
binds the proposed victims and their current artifact identities.

Create and import prepare and verify an unpublished managed directory before
publication. The managed root lock serializes creators, restore, imports,
verification for rotation, explicit delete and automatic rotation across
services. POSIX uses advisory filesystem locking and Windows uses a byte-range
lock. Locks are acquired in application gate → managed backup root → external
destination order. Periodic Safety Copy releases the application admission gate
after its authoritative snapshot, keeping the backup and destination locks
through export, proof and retention. The restore snapshot and receipt remain in
their existing restore transaction and reconciliation boundaries.

The P12 archive reader and staged restore validator also produce non-installing
proof. The validator checks source key identity, SQLite and authenticated media
closure, staged schema migration, relocation, graph rebuild and P11 integrity
inside disposable scratch storage. The live restore still checks and commits
its safety snapshot, intent, journal, reload, rollback and receipt in the
existing order. Verification or clean listing metadata alone cannot authorize
eviction. The authenticated proof book is bounded and scoped to the installation
key, root identity, compatibility contract and, for Safety Copy, destination
identity and authenticated recovery kit/code context. Installation and data
format versions are unchanged. Proof loss or mismatch falls back to unknown.
The managed maintenance pass can reassess one existing candidate without
deleting anything. Rotation rereads the retained anchor and selected victims
and caps the number of deletions per pass.

Safety Copy schedules from proved application-owned publications. Unknown and
manual archives neither set the due date nor enter automatic cleanup. The
published ciphertext is opened with the existing bounded encrypted reader and
P12 staged validator, and the destination, kit and content must still agree
before committing proof. Automatic final names are collision-safe and existing
files survive export failure. Restart can reconcile positively identified
interrupted encryption staging. A final file with no committed proof remains
unowned for rotation. A moved, inaccessible or replaced destination pauses
rotation. Changing destinations uses the existing recovery code and leaves
previous kits and ciphertext intact. A conflicting existing kit requires a
different authorized destination. Keep all old codes needed by artifacts created
under earlier app versions that allowed code rotation.

Settings distinguishes a usable copy from an archive whose recovery has not
been confirmed, a failed attempt, paused cleanup, an unavailable destination and
storage pressure. File presence alone cannot report recovery readiness. Legacy
configured users retain advisory access while the first proved copy is
established. Receipt state carries no plaintext secrets or backup domain data.

The startup protection scan holds the managed backup lock and excludes published
backup contents and unpublished backup scratch from conversion. Published bytes
and manifests remain governed by the existing verification and import contracts.
A detached backup with incompatible custody or damage remains available for
explicit investigation. Any new conversion workflow for plaintext archives
requires an explicit compatibility decision.

Live plaintext conversion preflights the schema version, exports into a sibling
ciphertext file, and verifies the candidate version and integrity before a
single replacement. The live file remains available until the replacement.
When startup encounters a displaced plaintext file from the previous conversion
procedure, it resumes only if there is one verified prior source and no live
file. It preserves conflicting copies for operator recovery. File flush and
directory-sync limitations are the same as for restore publication.

Before an in-place schema migration, a verified checkpoint must match the actual
SQLite state and referenced media. An unchanged retry can reuse its checkpoint.
Changed inputs get a new verified checkpoint and the earlier copies are
retained. The migration checks the match again inside its write transaction
before changing the schema. The application instance lock and SQLite handle
these operations on the admitted data root. Independent edits to referenced
files outside the application cannot join the SQLite transaction.

Saving a destination returns its setup result and any first-time recovery code
before running the expensive first-copy proof. The existing maintenance worker
is woken after that response. The active Safety Copy screens refresh status
only while proof is in progress. This keeps the recovery code available to the
operator within the configuration request and leaves readiness false until
verification completes.

The first-time recovery code stays in existing OS custody. Only the existing
recovery capability can resume its display while confirmation is pending.
The app persists the owner's confirmation separately from destination setup
and displays a usable Safety Copy only after both proof and that confirmation.
Changing an acknowledged destination preserves the existing kit and code.

Proof histories and interrupted staging records are scoped to their destination
and custody, with a bounded number of scopes. Stale or damaged victim receipts
lose their place in the protected copy count, and the underlying archives remain
available. A failed external transfer retries a single registered, unchanged
managed capture. Destination free space is checked before taking that capture
and again before writing the archive. Read-back budgets local decrypted storage
first, then checks the actual extracted and staged sizes. Browser upload
admission retains its existing limits and headroom.

External publication order stays independent of capture time. A retried
capture retains its original time for status and scheduling, so transferring
an old capture cannot postpone the next fresh snapshot by another full
interval. The early destination check rejects a drive below its minimum
headroom. The later check uses the deduplicated snapshot rather than a
live-path size estimate.

If a pending capture no longer fits the destination, the worker may stage
and measure a fresh capture. It publishes the new managed copy only if its
deduplicated size fits with the required reserve. An unsuccessful attempt
preserves the prior managed capture and external recovery anchor.
