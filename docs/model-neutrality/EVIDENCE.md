# Original evidence custody and verification

[Evidence branch](https://github.com/suraj-singh12/sentri-face-edge/tree/evidence/model-neutrality) · [Initial immutable index](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/INDEX.md) · [Foundation issue #155](https://github.com/suraj-singh12/sentri-face-edge/issues/155)

Original Astra ZIP was published at commit `5737e842e01c3d40f1efd0080f38c0cae80886e6`. The evidence branch was based on that evidence-only commit, not product source. Original archive Git blob `ba4349b2b854c1484ec8eec9f5d8aabfe7d3ae5f`, 159277 bytes, SHA-256 `cce9c01c877c237bfcab3dbc431c5ab07b12b7398c11915bf058dd7a8a11fa50`. All four members were extracted without text conversion, checked against ZIP member length/CRC, uploaded as blobs and their remote tree entries verified. Index records the individual SHA-256 hashes. No new audit or real runtime verification is implied.

| Original deliverable | Immutable link |
|---|---|
| Full report | [AUDIT.md](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_AUDIT.md) |
| Exact 47 finding records | [FINDINGS.csv](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_FINDINGS.csv) |
| Full coverage and exclusions | [COVERAGE.csv](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_AUDIT_COVERAGE.csv) |
| Source/reproduction support | [EVIDENCE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_EVIDENCE.md) |

## Foundation evidence

- [Independent #157 review and N45 investigation](https://github.com/suraj-singh12/sentri-face-edge/blob/b0d118d494cdd520042ca87e89a5ab17782aa254/evidence/phase-1/P1.0b/N45/2026-12-15/investigation.md). This records the original-byte checks, landed documentation tree, live branch rules and baseline CI behavior.
- [#156 acceptance ledger](https://github.com/suraj-singh12/sentri-face-edge/issues/156). Follow it for the exact implementation PR, hosted run and landing records, and immutable verification evidence.

## Evidence operating policy
- Independent `evidence/model-neutrality` branch: append-only **operating policy** (not a claim of server-enforced protection); never merge into dev/main or attach release workflows. Keep original files immutable. New reports use dated separate paths under evidence/baseline-v3.0.0/, evidence/phase-1/ or evidence/phase-2/, grouped by milestone and finding. Add an index entry each time. Corrections reference and supersede, never overwrite. No force push.
- For every investigation, architecture/design review, implemented fix, tests, comparison, milestone and final qualification, preserve actual relevant public-safe source reports, logs/results, reproducibility steps, screenshots and other artifacts where lawful and appropriate. Record exact commit/tree, issue/PR, scope, command/environment, dates, outcomes and limitations. Use SHA-256 and immutable Git commit links. No claim of independent verification until performed.
- Before coding, open original finding and evidence, confirm current behavior. Before closure, link the reproducible verification, regression and installed acceptance where required to finding/issue/PR. A summary is navigation only.
- This is a public repository. Do not push personal biometric data, private/case/customer material, secret/licence/signing records, restricted model weights, unauthorized artifacts or confidential logs. Inspect for disclosure and rights before each archival write. Store sensitive or very large authorized evidence in controlled approved storage; record non-sensitive manifest/hash/access reference, not secrets or expiring URLs. No new paid services. Do not publish model weights or binaries as evidence just because they were locally used.
- Actual release artifacts follow the separate existing release authority, not an evidence upload; record exact manifest and published installer checksums after acceptance. No rebuilding a comparison reference or treating candidate/archive hash as an accepted installer hash.

## Evidence record template
Date; phase/milestone; finding ID; issue; source revision/tree; candidate revision/tree; original evidence link; investigation/reproduction; test command and environment; exact data/model hashes (non-sensitive); result; limitations; archive commit/file hash; approval state; next action. Retain enough information to independently verify without a former agent or chat.

## P1.1 controls

- [#150 reference](https://github.com/suraj-singh12/sentri-face-edge/blob/5140d2d1a46530146f545baba982ac89464354bc/evidence/baseline-v3.0.0/2026-12-15/public-reference.md) and [#160 byte verification, source measurements, reproduction and checksums](https://github.com/suraj-singh12/sentri-face-edge/tree/f518281c03b1c131bfe7353daeca46f739c54da0/evidence/baseline-v3.0.0/2026-12-15/P1.1).
- [N45 landed proof](https://github.com/suraj-singh12/sentri-face-edge/blob/8e533a2b9f2f2dd4a8a9ef6f6eb3197f528c635c/evidence/phase-1/P1.0b/N45/2026-12-15/landed-acceptance.md). Dev installer results belong to their builds.
- Keep private the individual comparison files, vectors, captures, paths, licence and key records, consent records and any identifying or reversible hashes. Use an approved opaque custody reference, authorized aggregate statistics and sanitized report only. Index append-only corrections and retain previous controls on invalidation.
