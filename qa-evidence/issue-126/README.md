# C1–C2 implementation review

[Tracking issue #126](https://github.com/suraj-singh12/sentri-face-edge/issues/126) · [Original feasibility report](https://github.com/suraj-singh12/sentri-face-edge/blob/7d08ac7d403888fe64ca14abea54776b7a9b43a1/qa-evidence/c1-c2-licensing-feasibility/README.md) · [Normative SFE3 contract](../../docs/p14/SFE3_CONTRACT.md)

The owner approved SFE3 as the first production contract and confirmed there are no customers using SFE2. The production admission path rejects SFE2. Development tokens need reissue. Existing databases and issuer records retain their original authority.

## Integration

Edge stacks on unmerged PR #120 at `69dfa6421253cba5f9e37cd16f04b3a8cf37d9f8` (tree `a5b95a4547b8d242165776e7d5e35c55503fdc45`). The issuer baseline is `afb061b11ca3d8f640f3695e401a08a366938d63` (tree `29505a65eb4c87069ca3580c969a563248714d05`). Reconcile Edge later with the accepted M8 revision and the separate performance work in [PR #128](https://github.com/suraj-singh12/sentri-face-edge/pull/128), especially operation admission, Find, World reads and generated assets. The stacked base is outside the existing main CI workflow's PR base filters. Hosted CI applies after approval and retargeting to a supported integration base.

## Acceptance matrix

| Requirement | Implementation and local evidence |
| --- | --- |
| One application, signed profile and three term types | SFE3 contract and identical fixture. Worker-to-Edge tests exercised both profiles and all three term types with disposable keys. Edition is descriptive, and both existing installer variants use the same application. |
| Strict offline verifier | Edge tests cover canonical bytes, unknown/absent/duplicate fields, invalid enums and dates, expired/future issue, tampering, wrong key/machine, SFE2 refusal and failed replacement. Existing compiled public trust root and MachineGuid binding are used. |
| Defence and Civilian input and disclosure | Loopback tests create People with and without fields, refuse blank/null writes and hidden graph criteria, and verify Find predicates, collection/detail DTOs, hidden sort keys, and unrelated edits. Existing rank position for recognition and World remains. |
| Preserved history, draft and merger authority | Transaction tests verify same-key staged fields and notes, no hidden values on a different draft, Defence validation before new finalization, and committed idempotent replay. HTTP tests exercise Civilian merge redaction, rejected overrides, exact survivor state and raw source retention. |
| Activation, replacement and restricted recovery | Live local Chromium under an injected test trust root exercises initial activation and Defence → Civilian → Defence replacement, verified Settings and existing forms. API tests recover a mixed library while unlicensed, keep HKCU authority separate and reopen retained fields when Defence is reinstalled. |
| Issuer accounts, terms and quotas | Issuer platform tests exercise role isolation, newly ungranted options, explicit maximum duration, changes during signing, concurrent duplicates, exact retries, quota exhaustion, signer or commit failure and no token before durable commitment. |
| Renewal, replacement, migration and rollback | Issuer tests cover one successor per predecessor, immutable historical tokens, owner-unmetered successors and grandfathered quota reservations. Local D1 applies the additive migration, and a populated legacy fixture verifies rollback and replay. The issuer deployment document contains the owner-operated decision and recovery sequence. |
| Desktop/mobile light/dark | Edge Chromium desktop compared both profiles in the same r4 workflow. Issuer Chromium exercised desktop/mobile, light/dark, permission editing, confirmation, token retrieval and quotas. All captured records are synthetic. |

## UI evidence

- Existing Rank/Country experience in [Defence](edge-defence-create.png) and the same Person form under [Civilian](edge-civilian-create.png).
- Verified profile and term summary with the [replacement action](edge-sfe3-status.png).
- The issuer draft has baseline and candidate images for fixed-term issuance, permission editing and the compact dark-theme form.

## Local versus installed acceptance

Edge verification includes 237 focused backend tests and 109 subtests across licensing, review/finalization, temporary names, merges, auth, backup/recovery and graph projections, plus 264 frontend tests and a production frontend build. Lint exits successfully with warnings from the existing configuration. The final licensing and review tests also exercise the direct Civilian merge and unlicensed backup restore. The issuer verification document records the environment used for its unit, emulator and browser checks.

Native Windows acceptance remains open. On an authorized exact build and disposable host, verify both installer variants, the packaged public-key registry and lack of test trust or secrets, registry persistence across restart/upgrade/repair, exact MachineGuid binding, malformed and expired replacement, expiry and timezone display, unlicensed encrypted backup/restore with unchanged licence custody, associated offline/firewall policy, and profile transitions against a populated library. The release owner must also qualify the exact production issuance deployment separately.

The issuer can record supersession, and a saved valid offline copy can remain usable. Local clock and device identity affect expiry/binding. Full authorized recovery backups retain structured fields. No automatic revocation, fleet concurrency or rollback-proof expiry is promised.
