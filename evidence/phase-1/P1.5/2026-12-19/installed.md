# Windows 3.1.0 Commercial BYOM · installed acceptance · 19 December 2026 IST

**BLOCKED for publication.** Branded verification still fails. The installed evidence supersedes the earlier access blocker. Preserve the [formal receipts and publication procedure](README.md), [engineering acceptance](../2026-12-18/landing.md) and [prior recovery controls](../2026-12-16/windows-engineering/README.md).

Main 1a4b7a16e06e5153a20e26884818c04d971cfc1d. Release 588f04728b02132f08fb2aa68bef5ca03d01873e, tree 10bc40960c5d69bfd7e19b16ef267a8b3484b3b5. Formal run 50343601940 attempt 1. Unsigned Windows x64 pilot, Windows Server 2022 VM. No publication or tag.

| Verified object | SHA-256 |
|---|---|
| SentriFaceEdge-3.1.0-Commercial-x64.exe · 63,996,796 bytes | dfce07a5d6062130762daa65ad96da51e64e04da639cca96e7c2adf593bc0a99 |
| Release manifest | c02e626b9f72eac24404b7630bf14b39e6194905bdbbcf6f57dfbf4d70acdd7b |
| Installed executable | 6b5a8a5d23b904e67f580666c2ca786ae757352787045fdb84674fe0ed580447 |
| LGPL source companion | 9bed10058d424152cd9bc40176831da9fdba6190fcde07b749fb58f43a9b893b |

## Installed matrix

[Sanitized observations](observations.txt) · [12 asset digests](assets.sha256) · [Setup](setup.png) · [Retained pair](retained.png)

| Scope | Result | Observations |
|---|---|---|
| Release bytes | PASS | Owner-supplied 12 files verified before execution with release_pipeline.verify_commercial, version 3.1.0 and release commit above. Matched sidecars, inventory, sizes and public provenance. LGPL ZIP CRC passed. Hosted staging supplies private origin readback and provenance separation. Guest input came from the owner transfer. |
| Distribution materials | PASS | Model-free package, EULA agreement gate, notices, dependency and compliance inventories and customer release-note privacy checked. [Approval register](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/packaging/compliance/approval-register.json) records EULA, identity and runtime approvals. Retain Inno notices. Purchase optional. |
| Upgrade and clean setup | PASS | Existing 3.0.0 to formal 3.1.0 retained Person, Event and inference after restart. Repair exited 0 and downgrade returned 1. Clean reinstall matched 148 payload files. |
| Upgrade directory exact closure | FAIL | Initial upgraded directory contained extra legacy index-CbWS76BG.css. The file matched the previous manifest and the new index did not reference it. Clean-only inventory failed there. Record separately from payload hash success. Confirm treatment of cumulative residue before claiming clean upgrade closure. |
| Restart and Windows reboot | PASS | Native OS boot changed from 18 Dec 19:00:46.500 UTC to 19:43:35.500 UTC. After reboot verified payload and executable, licensed operation, offline enforcement, original Person and Event, last covered note, embedding inventory and top real match on disposable restored data. Original sealed and operator inventories rechecked. |
| Offline | PASS | ActiveStore outbound block matched installed process. Domain, Private and Public enabled before and after reboot. Fifteen process endpoint samples during six-image inference and World showed loopback TCP only, no UDP. Installed browser recorded zero external requests or page errors. |
| Model lifecycle | PASS | Authorized non-commercial test pair. Legacy lineage required before binding. Real activation, compatible rollback, interrupted preparation, damaged previous and active refusal and recovery verified. Fixed 160 rejected with 422. Retained pair disabled after staged face, incompatible rollback returned 409. Reuse qualified mixed/dynamic axis regressions. Model rights remain operator-specific. |
| Recognition and workflows | PASS | Three disposable blocks, six controlled inputs, 3,207 value comparisons passed against retained controls, three strong and three unknown. Application and usage profile differed. Value agreement only. Nine boundary cases, include/exclude, fixed-time World and 20 role checks exercised. |
| Installed interface | PASS | People, Events, World, Settings, 390/620/1440 widths, nested intake, skip/reload, face and photo discard, person creation, duplicate exclusion, strong suggestion and Event discard. Escape restored focus twice. Earlier hosted failure remains unresolved and intermittent. |
| Safety Copy | PASS | Sealed external inventory checked on disposable virtual disk. Reuse previously verified kit and receipt. Wrong code and tampering rejected. Authentic restore and restart passed. Initial activation attempt returned 409. Verified lineage, reselected original files and resumed inference. Last note and embedding fingerprint preserved with 17 authenticated media remaps. |
| Historical strict managed proof | FAIL | Byte identity differed on both versions after directory relocation and archive selection. Preserve failure. |
| Authenticated managed proof | PASS | Existing comparison authenticated protected proof, current directory and chosen target identities and independently matched target digest to sealed archive on baseline, upgrade and all three formal blocks. No missing selected archive observed. |
| Pilot limits | APPROVED DEFERRAL | [Owner scope](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/docs/model-neutrality/ROADMAP.md#pilot-carryover) covers migration, second space, outstanding performance distributions, capacity and stress, HNSW, signing and physical Windows/USB. No pass credit. Existing performance findings stand. Single guest UI samples in ms were People 205, Events 129, World 114, Settings 103, Find 81 and dismissal 351. |
| Branded verification | FAIL | [Four route observations](routes.txt) returned the same HTTP 200 holding page. |
| Private publication and customer access | BLOCKED | Require separate approvals and verified private readback. |

## Reproduction and documentation

Controlled Windows Python 3.12 harness commands included python -B cases.py, compare_cases.py, offline.py, worldformal.py, boot.py before and boot.py after with a native Windows restart between boot checks. Use separate restored copies, authorized local files and the existing normal licence. Compare Get-NetFirewallProfile and Get-NetFirewallRule in ActiveStore before launch. Keep private fixtures and full logs in controlled storage.

Documentation review covered installation, rights, model compatibility, recovery, operator actions, privacy and distribution. Five-file proposed patch covers README, CHANGELOG, docs/PILOT.md, docs/FEATURES_BY_TAB.md and docs/PROJECT_OVERVIEW.md. SHA-256 ce407320de886acd7d75869095d5f68a696bdc33c6b5932c854cdee6e2eaadb7. Shared main tree and release patch compatibility checked. git diff --check and scripts.ci_plan.validate_docs with rendered sections passed across 80 Markdown files. Both source tips remain frozen.

## Remaining steps

1. Retain the strict comparison and upgrade residue findings. Resolve any required clean-upgrade disposition before approval. Keep the owner transfer restricted.
2. Follow [verification and publication steps 2–4](README.md#reproduction-and-gates). Require verification JSON and both slots closed before approval. Use only the exact run and manifest above.
3. After explicit publication approval, verify private prerelease, all 12 assets by size and SHA-256, exact source, manifest and private provenance separation. Keep the engineering draft private.
4. After separate access approval serve only 3.1.0 latest, including the LGPL source, notices and replacement guidance on the same route. Verify previous stays closed and 3.0.0 unavailable. On failure remove both release variables together and verify holding mode again.
