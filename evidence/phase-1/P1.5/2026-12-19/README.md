**Current decision → [Installed 3.1.0 acceptance and owner checklist](installed.md).** The access and guest results below describe the earlier checkpoint.

# Phase 1 · Windows 3.1.0 Commercial BYOM · 19 December 2026 IST

**BLOCKED for publication.** The unsigned private pilot passed hosted qualification. Exact guest acceptance requires the staged bytes. Preserve the [original matrix](../2026-12-16/README.md), [accepted engineering scope](../2026-12-18/landing.md), [focus history](../2026-12-18/corrections/promotion-184-retry.md) and [earlier main failure](../2026-12-18/corrections/promoted.md).

## Source and receipts

- [Main run 50324884018](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50324884018) subsequently succeeded. Main 1a4b7a16e06e5153a20e26884818c04d971cfc1d has tree 6d5a023d6b5cb71b6fabecc7045a8fe699b03821.
- [Release run 50343601940](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50343601940) attempt 1 passed nine applicable checks. Release 588f04728b02132f08fb2aa68bef5ca03d01873e has main as sole parent and tree 10bc40960c5d69bfd7e19b16ef267a8b3484b3b5. Git diff lists only the version authority. No v3.1.0 tag appeared on either remote.
- [Existing formal receipts](https://github.com/suraj-singh12/sentri-face-edge/pull/183#issuecomment-7850322306). SentriFaceEdge-3.1.0-Commercial-x64.exe, 63,996,796 bytes. The installer and installed executable values below are acceptance targets awaiting guest verification.

| Object | SHA-256 | Basis |
|---|---|---|
| Installer | dfce07a5d6062130762daa65ad96da51e64e04da639cca96e7c2adf593bc0a99 | Formal receipt |
| Manifest | c02e626b9f72eac24404b7630bf14b39e6194905bdbbcf6f57dfbf4d70acdd7b | Staging log |
| Installed executable | 6b5a8a5d23b904e67f580666c2ca786ae757352787045fdb84674fe0ed580447 | Owner target |
| LGPL companion, 217295058 bytes | 9bed10058d424152cd9bc40176831da9fdba6190fcde07b749fb58f43a9b893b | Formal build log |
| Receipt ZIP, artifact 17255085831 | d031f86c750a411730abb64a10cbc5233c703fad2d2bcb505882ecbc9c099ee8 | Upload log |

## Qualification matrix update

| Gate | Verdict | Evidence and scope |
|---|---|---|
| Private write and cleanup | PASS | [Preflight](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50343601940/job/155322775604) reported absent before staging. The [pinned code](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/scripts/release_pipeline.py#L505-L540) verifies create, read, delete, draft absence and tag absence. |
| Hosted Windows and distribution | PASS | [Commercial job](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50343601940/job/155323367722) passed model-free payload inspection, populated lifecycle rehearsal, formal assembly and staging. [Staging](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/scripts/release_pipeline.py#L988-L1005) checks inventory, compliance, privacy, separate engineering provenance and remote readback of the 12 allowed customer assets. Publication skipped. |
| Guest prerequisites | PASS | Windows Server 2022. Renewed evaluation verified by production authority, activated through the standard store and reloaded as licensed by a fresh process. Restored all three firewall profiles after guest restart and verified active outbound block for all profiles. Recheck at each boot. Archived v3.0.0 installer and manifest still match the accepted reference. |
| Independent draft readback | BLOCKED | Signed-out browser cannot access the private release. API returned HTTP 403. All three local 3.1.0 installer hashes and the current executable differ from the targets. Obtain the complete staged bundle, verify manifest, version, digest, public provenance, notices, EULA, dependencies, LGPL, privacy and file set before execution. |
| Guest installation and continuity | BLOCKED | Preserve original fixtures. Test actual v3.0.0 upgrade, populated identities, events, legacy library, clean install, restart, reboot, offline loopback, roles, firewall, licence and installed bytes. |
| Guest recognition and operator workflows | BLOCKED | Real detector and recognizer, setup, selection, binding, replacement, rollback, incompatible shapes and spaces, intake, face and person decisions, suggestions, Event discard, Settings, keyboard and Escape focus need the formal binary. Earlier focus failure remains unresolved and intermittent despite subsequent passes. |
| Guest recovery and documentation | BLOCKED | Verify Safety Copy, last commit, restore, model reselection, recovery guidance, installed wording, rendered notices and applicable regression checks. Preserve the prior strict proof discrepancy. |
| Pilot limits | APPROVED DEFERRAL | [Owner decisions](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/docs/model-neutrality/ROADMAP.md#pilot-carryover) cover extended second-space work, migration, outstanding performance limits, gallery and World stress, optional native HNSW, signing and physical Windows. No pass credit. |
| Branded verification | FAIL | [Read-only GET results](routes.txt) and [holding page](holding.png). All four routes returned identical 37-byte text. Verification JSON and two slot 404s are missing. No customer asset served by these checks. |

## Reproduction and gates

Use git ls-remote, git show -s --format='%H %T %P', git diff --stat origin/main origin/release-3.1.0, sha256sum on archived and candidate bytes, Get-NetFirewallProfile and Get-NetFirewallRule against ActiveStore, and GET requests at https://downloads.sentriface.in for the recorded paths. Compare public receipts with the job logs above. Keep private materials in controlled storage.

1. Obtain draft bytes through authorized access. Complete blocked guest checks and append evidence before approval. Reuse the formal checkpoint.
2. For verification only, the owner deploys the [pinned Worker](../2026-12-18/landing.md#release-controls) with read-only origin access and both release variables unset. Require verified true and the pinned historical checksum, holding root and both download prefixes returning 404. Keep 3.0.0 unavailable.
3. Only after exact-artifact publication approval, run Commercial release on release-3.1.0 with qualification_run 50343601940 and approved_manifest_sha256 equal to the manifest digest above. Verify private unsigned prerelease, exact source, 12 files, lengths, hashes and provenance separation. Preserve the unpublished engineering draft.
4. Only after successful private readback and separate customer approval, set DOWNLOADS_ENABLED=true and APPROVED_RELEASES to `{"latest":{"version":"3.1.0","sha256":"c02e626b9f72eac24404b7630bf14b39e6194905bdbbcf6f57dfbf4d70acdd7b"}}` together. Verify the manifest and all assets without redirects, previous 404 and retired checksum endpoint. On discrepancy remove both settings together, redeploy and verify holding root and both 404s. [Release procedure](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/docs/RELEASE_PROCESS.md).
