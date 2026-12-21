# Issue #115 execution and qualification

- Integration base `v2-hardening-followups`
- Baseline commit `e7d22d2207ec77ae4c2efce9fcf82df0c949f6ad`
- Baseline tree `62fb5e80cc144f4217d30d61e7b7cb1f99b31b41`
- Delivery branch `feature/issue-115-proof-gated-backup-retention`
- Tracking [#115](https://github.com/suraj-singh12/sentri-face-edge/issues/115) and [release #5](https://github.com/suraj-singh12/sentri-face-edge/issues/5)

The reproduced baseline pruned both recovery paths at limits 1 and 3 while
newer files verified and imported but failed restore. New permanent coverage
asserts survival on limits 1, 3 and 10, normal healthy rotation, real clean
restores, stale identity/content, proof damage, foreign archives, collision,
broken kit, old custody, scratch pressure, restart, locking and crash boundaries.
The shared graph/P11 migration and restore pipeline remains the installation
authority. Proof does not create a new backup or domain schema.

## M8 reconciliation

Read-only overlap review of PR #120 at
`dbf7863aa2958dfc9e2b9110d2ecc811a8915138`:

1. Retain the M8 destination tokens, volume validation, held directory and
   recovery-volume identity. Adapt the authorized selector result to #115
   receipt scope. Preserve legacy configured drive handling without expanding
   user selection or adding manual folder entry.
2. Keep the M8 folder-handle operation for encrypt-to-stream. Attach #115
   registered staging, exclusive final publication, authenticated read-back,
   anchor proof and owned-only deletion to that handle. Reconcile any dual
   recovery mutex with the documented operation-gate → backup → destination
   order.
3. Keep M8 recovery and restore dialogs. Carry #115 recoverability and
   automatic cleanup outcomes through the updated DTO and retain the prior
   recovery code on a destination change. Distinguish a displayed first-time
   code from an unchanged existing code and maintain the legacy advisory gate.
4. Rerun both issues' backup/restore, volume token and stale drive, restricted
   path, sign-in and first-run acceptance. Rebuild the shared generated UI from
   the integrated frontend lockfile. Confirm both original acceptance ledgers
   still hold on the integrated commit and tree.

### Integration outcome on the M8 branch

#115 (`64ef1b74d2f732b831dbcecaa845aefb8810a003`) was merged into
`feature/issue-6-m8-integrated-acceptance` at
`46c4cae826296e32894f6b3d48fa56e2dedb0ddb` as one `--no-ff` integration
commit. The commit identity is recorded in [the follow-up ledger](historical/FOLLOWUP-EXECUTION-STATE.md).

1. M8's local-volume admission, selection tokens, held directory, legacy path
   and volume identity replace #115's path-only destination checks. There is
   still no manual folder entry. Each #115 path-based step checks that the
   destination identity equals the held directory before it writes, reads back
   or deletes.
2. `encrypt_file(..., directory=)` writes staged ciphertext through the held
   directory and checks its identity before the no-clobber `publish_new_file`.
   M8's separate destination mutex is removed. Locks are taken in operation gate
   → managed backup root → destination root → recovery custody order.
   Automatic backup to a missing, replaced or no-longer-admitted drive records
   `destination-unavailable` and writes nothing.
3. The r4 dialogs are kept. The recovery code dialog adds the
   background-check note, and the owner can show a pending code again from
   System details. A destination change keeps the confirmed code, and an
   existing kit is reused only when that code authenticates it. A failed first
   setup removes only the kit and code it created. The legacy advisory gate is
   kept.
4. Generated UI was rebuilt with `npm run build`. Focused backend suites
   (backup, crypto, recovery, selector, auth, P11-E, storage, security; 192
   passed, 1 skipped), frontend unit tests (255/255) and Chromium safety copy,
   backup, restore and first-run flows (9 passed) ran on the integrated tree.
   `test_selected_drive_proof_survives_device_change_and_drive_switch` covers
   proof through a selection token, a replaced device and a drive switch, with
   restores into fresh installations.
5. Hosted CI on the integration commit `08c2c3f` found two failures, and both
   were investigated before any change:
   - `test_recovery_rejects_network_share_before_access` (Ubuntu, macOS) was a
     real integration regression. M8 refused relative paths; #115 refused UNC
     text. The composed `configure()` called `.absolute()` first, which on
     POSIX turns `\\server\share` into a working-directory path that was
     admitted and reached the backup lock. The refusal was reproduced on
     `08c2c3f` and confirmed absent on both parents. `configure()` now refuses
     any path that is not absolute, contains `..`, or starts with `\\` or `//`
     before admission or access. The test runs from a temporary working
     directory, covers four path forms and asserts no backup, settings or
     destination access.
   - `test_network_mounted_destination_is_rejected_before_access` (macOS) had
     an outdated fixture. On macOS, `volume_for` resolves `/private/var`
     through firmlinks to a synthetic volume that copies the Data volume's
     flags, so marking only that synthetic entry as remote changed nothing.
     The fixture now marks the backing store as remote by identity, with
     control assertions. A new test simulates darwin firmlinks so Linux
     runners also exercise the macOS route. The product refusal is unchanged
     and no assertion was weakened.
6. Hosted CI on `31c5e8b` (run 48469645828) failed that simulated test on
   Windows only. Windows pathlib keeps Windows semantics: `/private/var` has
   a root but no drive, so `configure()` refused it as not absolute before the
   simulated darwin branch ran, and the control assertion caught the
   mismatch. A macOS path cannot be represented there, and `volume_for` never
   takes its darwin branch on Windows. The simulation now runs on POSIX hosts
   only, following the file's existing convention for simulated POSIX
   mounts. Windows keeps its native network refusal tests against the real
   volume table and the UNC forms; both passed in that run.

## Consolidated native Windows qualification

Use the exact approved x64 Commercial and Research builds in the existing
consolidated installer session. Record commit/tree, package SHA-256, installed
provenance, Windows Credential Manager behavior, real removable NTFS/exFAT
selection and filesystem identity, unmount/remount, different device at the
same drive letter, Windows sharing violations, interrupted write/restart,
available space and trim at one proved copy. Reopen the remaining encrypted
archive on another synthetic authority using the retained kit and code.
Include failed and successful upgrade, pre-migration safety backup,
repair, uninstall/reinstall, variant switch, SFE2 and offline policy.
Use the approved dual hosted packaging workflow for engineering evidence.
Windows hardware and physical media qualification require the later
consolidated session. Release approval remains separate.

## Local performance evidence

[Timing harness](../qa-evidence/issue-115/measure.py) and
[measured output](../qa-evidence/issue-115/cloud-performance.txt).
Run from the repository root with a Python test environment using
`PYTHONPATH=src:tests python qa-evidence/issue-115/measure.py`.

One Linux cloud run with SQLCipher, a local overlay filesystem, and synthetic
data. I/O is process logical bytes from `/proc/self/io` and includes repeated
reads. Extra storage is a 10 ms sampled high-water mark. First versus repeated
reads use the normal OS page cache. System cache eviction and physical drive
throughput were outside this test.

| Inventory / action | Elapsed ms | Read bytes | Written bytes | Extra disk bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 small artifact · rotation | 55.5 | 12,055,197 | 1,420,310 | 1,340,758 |
| 10 small artifacts · rotation | 60.0 | 12,086,194 | 1,421,910 | 1,340,758 |
| 100 small artifacts · rotation | 124.6 | 12,396,077 | 1,437,909 | 1,340,758 |
| 256 MiB media · first Safety Copy | 10,702.7 | 7,005,304,262 | 1,884,113,742 | 1,345,644,048 |
| 256 MiB media · next Safety Copy and trim | 9,447.9 | 8,350,999,718 | 1,884,114,147 | 1,345,643,037 |

The 256 MiB capture held exclusive application admission for 1486.1 ms on the
first pass and 1203.1 ms on the next. The remaining encryption and verification
held backup and destination coordination only. External status proof rereads
took 141.2 ms after a per-file cache eviction hint and 133.7 ms on repeat. The
volume benchmark used a disposable local directory. True cold-cache I/O,
multi-gigabyte loads, Windows antivirus and physical removable-media behaviour
remain part of native qualification.

The [1 GiB follow-up](../qa-evidence/issue-115/cloud-performance-1g.txt) used the
same fixture with high-entropy synthetic media. First and subsequent proof and
rotation took 57.62 s and 56.41 s. Application capture held exclusive admission
for 5.73 s and 3.44 s. Additional sampled storage reached 5.37 GB. Status
verification after a file-specific advisory cache eviction hint took 578 ms,
and immediate repetition took 539 ms. See the raw evidence for logical reads
and writes. Restart testing also placed a truncated database in unpublished
staging beside a damaged detached encrypted backup and confirmed the service
could restart, preserve the damaged bytes, and restore the good anchor.

## Independent review follow-up

The review of the initial candidate identified excessive read-back space
reservation, managed capture accumulation on failed external uploads, a lost
first-time code on interruption, damaged-receipt head-of-line blocking and
lost proof after switching drives. Regression fixtures now cover each of
these outcomes. Read-back uses actual staged-space checks. An interrupted
upload reuses its registered capture, and the same first-time code can be
shown by the existing authorized owner until its confirmation is saved.
Separate bounded destination scopes preserve verified history for prior drives.
Healthy rotation skips invalid victim proofs while preserving the artifacts.
