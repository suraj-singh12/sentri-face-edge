# Changelog

See [release history and customer availability](docs/RELEASES.md) for publication dates, exact sources and qualification limits.

## Unreleased Windows editions

**3.2.0 · unsigned Windows x64 pilot pending qualification.** Includes clearer setup and recovery, the corrected support address and the Edge and Edge Flex editions.

- Windows can stage individual photos and nested folders even when the internal batch path exceeds 260 characters. File names and folder structure remain subject to filesystem limits.
- Reference photos now explain quality warnings and suggest a clearer photo. The operator still decides whether to save each reference.
- SentriFace Edge protects a library’s recognition configuration after the first successful activation. You can restore recognition with the original files, matching settings and usage details.
- SentriFace Edge Flex retains administrator replacement and rollback for compatible libraries, including earlier configurable installations. See [upgrade guidance](docs/PILOT.md#windows-editions-in-development).

## In development · not part of 3.2.0 or any release

- Source development can simulate the Civilian or Defence profile with `./run.sh dev|onnx --profile civilian|defence` or the same `.\run.ps1` option (#242). Packaged and licensed installations refuse it. It never issues, activates or changes a licence. See [development profiles](docs/DEVELOPMENT_MODE.md#civilian-and-defence-development-profiles).
- An opt-in desktop window for source development runs the same interface and local service in a sandboxed Electron window (#236, #239). Browser operation remains the default. No release installer includes it. See the [desktop record](docs/desktop/README.md).
- Automatic backup and queue-progress checks no longer keep an unattended session signed in. Ordinary work still counts as activity (#237).
- The desktop window accepts the same `--profile civilian|defence` option in source development, with the same refusals (#239, #242).
- Closing the desktop window while work is in progress shows how many operations are still finishing and explains a long delay; no write is cut short (#236).
- `build_release.ps1 -DesktopExperimental` builds unsigned experimental "SentriFace Edge Desktop (Experimental)" and "SentriFace Edge Flex Desktop (Experimental)" installers for engineering evaluation, with their own folder, Start menu entry and outbound firewall rules. They are not releases (#236, #249).
- Unfinished work is checkpointed, encrypted, to the signed-in account. After sign-in SentriFace offers to restore or discard it. Another account on the same browser no longer reopens it (#238).

## 3.1.0 Commercial pilot · 19 December 2026

Published privately for Windows x64.

- Set up local face recognition with a licensed detector and recognizer. Verify the original files before using a populated legacy library. Settings shows when a previous pair is retained but incompatible with the library.
- Choose individual photos or a folder, including nested folders. Skip a face to revisit it, discard a face or remove a whole photo from an Event draft. You can import discarded photos again.
- Check [Windows installation and recovery](docs/PILOT.md) before upgrading. The unsigned x64 installer requires separately supplied model files.

## 2.0.0 - Unreleased

- Issue #114: canonical identity is independent of survivor lifecycle. `P11-IDENTITY-003` accepts legally shaped `ARCHIVED` and `DELETED` (including expired) terminal survivors, so backups containing them are restorable with the survivor's lifecycle, recovery deadline, aliases, history and recognition exclusion intact; no implicit unarchive. Backups recorded under the former active-only rule authenticate by exact legacy recomputation without manifest rewrite, and eligibility is re-evaluated under the current contract (API adds `recorded_restorable`/`recorded_integrity_status`). R01 is retired from recovery actions; historical R01 operations remain valid. New merges still require an active target. No schema change.
- Docs and dev setup sync (#35): Linux synthetic prerequisites (zsh, Secret Service keyring) and release-lock constraint install are documented; `run.sh` also refuses the Linux installed-product directory; CI runs for `v2-hardening-followups`; stale World/PR status, external evidence paths and current test baseline are corrected.
- World navigation refinement (#31, merged [PR #32](https://github.com/suraj-singh12/sentri-face-edge/pull/32)): World opens in **Explore**, the original **Current** view is user-visible as **Connections**, and the selector is **Explore | Connections**. Internal World request identifiers, evidence authority, filters and backend defaults are unchanged.
- Bounded source QA complete: Foundation #17, Normal #19 (PR #28), Moderate #20 (PR #29) and Advanced #21 (PR #30) were operator-accepted/merged on hardening. Full photographic-volume, current-artifact Windows installer lifecycle, signing and final release acceptance remain separate.

- Issue #1 / PR #8 (merged as `683f3641e353`): restored cross-platform CI and unsigned Windows AMD64 packaging. Python 3.12 is the only active target; Python 3.11 is disabled. Platform-specific tests, Windows reset-path handling, reproducible frontend assets, detached-HEAD handling, Inno compiler validation and noninteractive Nuitka build-tool downloads are repaired. [Hardening CI #40071662474](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/40071662474) passed all five jobs. Production signing and current-artifact installer/model lifecycle acceptance remain pending; Batch 4 / World vNext is still planned.

- Batch 3.7 (committed `555433f` to `release-v2.0.0-hardening`): shared NO_FACE/ENROLLED Reference Only admission and management; cropped single-face/no-context requirements, four canonical active source cap, preserved retire/restore history, source-derived recognition and narrow shared-vector conflict exclusion. Schema v34 extends immutable enrollment provenance and append-only lifecycle under existing journal/backup architecture. Encounter correction does not transfer References; exact Reference/Encounter media roles remain separate. Existing targeted Attach Retry/Cancel/restart cleanup and compact backup-button fix are retained. No Batch 4.

- Batch 3.6 reuses the media registry for writer/P11 source provenance, validates scoped occurrence-media bindings, and qualifies complex rebuild plus fresh encrypted recovery-kit restore/restart. Merge retires redundant canonical standing Manual Associations without deleting history. Recognition accepted identity comes from the saved operator decision; active-draft Browse People fixes nested PersonSummary access. Schema v32, file authentication, packaged custody and World algorithms remain unchanged. Full gates: 694 backend passed / 47 skipped, 120 frontend passed, production build passed. At the Batch 3.6 checkpoint the work was uncommitted; Batch 4 is still not implemented.

- Batch 3.5 unifies canonical effective Encounter frame support across merge/corrections/rebuild, repairs explicit standalone target enrollment and deferred face decisions, reconciles retained current views after mutation, completes Archived profile/Restore navigation, and separates unique counterpart/actionable queue counts. Cancellation cleanup and terminal progress publication are atomic and precede its terminal response; lifecycle admission precedes safety copies with mutation-bound revalidation. Explicit Linux source recovery extends existing encrypted custody and verified-kit startup without changing OS/packaged behavior. Source ONNX status is distinct from packaged network-boundary verification. Disposable restore candidates relocate completed-review media without relaxing live immutability; interrupted standalone enrollment can retry the original completion operation. Real fresh-authority recovery/restore/restart equivalence passed. World algorithms, historical provenance and schema v32 are preserved.

- Hardened Batch 3: deduplicate active canonical manual assertions, preserve accepted-photo provenance when vectors are reused, reconcile forward participation corrections, guard Move Face during amendments, and provide direct Encounter navigation for merge conflicts. Photo labels distinguish managed photos from enrolled faces.

- Batch 3 adds compact finalized Encounter browsing, same-occurrence Attach Media, journaled append-only metadata/participant/Relations corrections, profile media/event integration and normalized Manual Association controls. Schema v32 preserves original history; historical reads retain named deleted people. World scoring/clustering and Windows release acceptance are unchanged.

- Added deliberate `NO_FACE` selection to both review browsers, reused durable Encounter/standalone face-origin history, accepted-poor recognition fallback, a separate proof-only pre-creation duplicate check, and read-only Global/Person Events. Event Note selected IDs remain Encounter→Person references and do not create Person relationship evidence.

- Established the first Encounter foundation on existing observations: Event details and selected-ID Event Note provenance are shared across participants; Event and Person/Sighting forms are separate. Queue new-person fields persist, both review paths support selected-ID Sighting Notes, and Add Face remains independent of Encounters. Schema v29 records GOOD, POOR_ACCEPTED, or PROOF_ONLY on existing embeddings and preserves Queue search policy; proof-only faces remain historical but never match. Large uploads retain one reduced managed historical media object, with transient detector preparation.

- Fixed person profile reads from People and recognition, review person-selection
  state, intentional form scrolling, country search, action and Settings layout,
  and operator-facing Tag terminology; hid developer recognition metrics.
- Fixed macOS source launcher argument parsing and exact-scope development reset
  of read-only model bundles and development Keychain identities.

- Completed P0-P14 source implementation through schema v28, including the
  global evidence-derived identity graph, World, integrity/recovery,
  authority-aware backup/restore, runtime hardening, offline licensing, and
  Windows x64 packaging.
- Historical unsigned Windows 11 x64 installer lifecycle acceptance passed for
  an earlier artifact. The current 2.0.0 unsigned pre-tag candidate passed source,
  build, inspection, and packaged runtime checks. Production release remains
  pending verified signatures, current-artifact installer/model lifecycle
  acceptance on a disposable Windows host, and a clean exact-tag rebuild.
- Added a native packaged-Windows startup error dialog while retaining
  fail-closed startup and console diagnostics.
- Added documented Windows test-credential and complete-machine cleanup tools.
- Added a repository-local Windows source launcher with isolated development
  data and credentials, synthetic and real-ONNX modes, and a fail-closed reset.
- Added controlled non-exportable Windows code-signing identity creation,
  explicit trust-store onboarding, exact certificate validation, and distinct
  signed/unsigned pre-tag artifact naming.
- Improved release dependency evidence by falling back to standard package
  license classifiers when direct license fields are absent.

- Added an offline ONNX face-recognition runtime and React localhost UI.
- Added reviewed enrollment, recognition follow-ups, people lifecycle, queue
  scanning, idempotent mutations, and portable backup/restore.
- Added backend-owned Strong/Likely/Maybe/Unknown confidence policy.
- Added cancellable inference, request-scoped metrics, synchronized linear/HNSW
  indexes, atomic index publication, and linear fallback.
- Added durable file cleanup, SQLite lock handling, migration backups, restore
  rollback, request limits, localhost validation, and browser-origin hardening.
- Added post-login research/commercial model onboarding, local path and checksum
  validation, in-process ONNX activation, and automatic return to setup when model
  files are missing or changed.
- Added per-machine local signup/login, Argon2id password hashing, viewer/operator/
  custodian/technician/administrator roles, backend and CLI authorization, account
  lockout/auditing, and OS-custodian administrator recovery.
- Added machine-profile diagnostics, SQLCipher live-database encryption, authenticated
  managed-file and persistent-log encryption, and OS-vault key custody.
- Added user-configured disaster recovery kits, automatic encrypted external backups,
  recovery-key restoration, and rejection of network-backed recovery destinations.
- Added process-wide non-loopback socket blocking and runtime reporting for the
  fully offline, loopback-only security posture.
- Added reproducible wheel packaging with the compiled UI, verified model setup,
  platform-specific data paths, and Windows/macOS/Linux CI.
