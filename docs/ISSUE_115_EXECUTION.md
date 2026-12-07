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
| 1 small artifact · rotation | 69.3 | 12,058,024 | 1,420,309 | 1,340,758 |
| 10 small artifacts · rotation | 64.8 | 12,089,545 | 1,421,911 | 1,340,758 |
| 100 small artifacts · rotation | 83.3 | 12,277,595 | 1,437,906 | 1,340,758 |
| 256 MiB media · first Safety Copy | 7,529.3 | 6,736,082,698 | 1,884,112,921 | 1,345,643,574 |
| 256 MiB media · next Safety Copy and trim | 8,959.1 | 8,081,785,567 | 1,884,113,342 | 1,345,642,854 |

The 256 MiB capture held exclusive application admission for 559.0 ms on the
first pass and 683.8 ms on the next. The remaining encryption and verification
held backup and destination coordination only. First and repeated external
status proof rereads took 143.1 and 143.0 ms. A 100-entry inventory listed in
4.1 ms and first/repeated managed anchor reads took 0.9 and 0.8 ms. The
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
