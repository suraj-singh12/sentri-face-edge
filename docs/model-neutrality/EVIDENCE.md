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

## Installed custody

[Original #160 return](https://github.com/suraj-singh12/sentri-face-edge/issues/160#issuecomment-7743447267) · [report and reproduction](https://github.com/suraj-singh12/sentri-face-edge/blob/1593b96e13f66a4b2d2312990c692413cbc6e74c/evidence/phase-1/P1.1/2026-12-15/windows-installed/README.md) · [SHA-256 manifest](https://github.com/suraj-singh12/sentri-face-edge/blob/1593b96e13f66a4b2d2312990c692413cbc6e74c/evidence/phase-1/P1.1/2026-12-15/windows-installed/SHA256SUMS) · [runtime](https://github.com/suraj-singh12/sentri-face-edge/blob/1593b96e13f66a4b2d2312990c692413cbc6e74c/evidence/phase-1/P1.1/2026-12-15/windows-installed/runtime.json) · [recognition](https://github.com/suraj-singh12/sentri-face-edge/blob/1593b96e13f66a4b2d2312990c692413cbc6e74c/evidence/phase-1/P1.1/2026-12-15/windows-installed/recognition.json) · [workflows](https://github.com/suraj-singh12/sentri-face-edge/blob/1593b96e13f66a4b2d2312990c692413cbc6e74c/evidence/phase-1/P1.1/2026-12-15/windows-installed/workflows.json) · [distributions](https://github.com/suraj-singh12/sentri-face-edge/blob/1593b96e13f66a4b2d2312990c692413cbc6e74c/evidence/phase-1/P1.1/2026-12-15/windows-installed/distributions.json).

Retrieve raw Git blobs from evidence/model-neutrality commit `1593b96e13f66a4b2d2312990c692413cbc6e74c` under `evidence/phase-1/P1.1/2026-12-15/windows-installed`. Use git archive to avoid checkout newline conversion. Run `sha256sum -c SHA256SUMS` there. All five files verified during reconciliation. Use the [original tools](https://github.com/suraj-singh12/sentri-face-edge/tree/24b65923abb3d839e109156edaa16090ebb22666/qa-evidence/phase1) and preserve the [framework checks](https://github.com/suraj-singh12/sentri-face-edge/tree/34bfe3092ae4434201b6f97e7d6a2f7da232c31b/evidence/phase-1/P1.1/2026-12-15/qualification).

The eight provisional controls are `people-http`, `find-http`, `filtered-http`, `resume-http`, `single-http`, `single-detect_ms`, `peak` and `steady`. The other 21 exceeded the 10% rule (all ten batch metrics, seven other single metrics, Events, pending and both World APIs). Keep their limits suppressed. Preserve the two aborted memory series separately. The completed series used 100 ms polling with a maximum observed gap of 139.05 ms. All 29 used five warm-ups then 40 observations in each of three blocks. Host load varied. No card, large-gallery or cold-start inference.

**Retention dependency.** Owner-controlled reference `P11-WIN-20261215` lives only on the original qualification guest. The owner must retain that disk, original account and key custody, private working directory, helper dependencies, fixtures and snapshots. No independent private replica or retention guarantee is verified. Before retirement arrange an owner-authorized controlled preservation and retrieval check within licence and input terms. Loss of access blocks affected comparisons. Public aggregates cannot reconstruct cells.

Authorized operators should request that reference from the owner and locate the retained ledger, collectors, environment manifests, raw results and six control groups (installed, memory, workflow, finalize, INCLUDE, EXCLUDE) under the original account. Verify all 3,250 SHA-256 cell pins and context commitments against the retained ledger before offline analysis. No separate collector checksum inventory is confirmed. Preserve original script bytes and record any missing hashes privately before reuse. Use the report's offline verification procedure on controlled copies. Check collector and helper dependencies, original tool revision, guest identity, input authority, key access and entitlement before any authorized execution. Keep sensitive hashes, raw files and paths private. Record missing dependencies as blocked. No private retrieval or new collection was performed for this documentation update.

## P1.1 controls

- [#150 reference](https://github.com/suraj-singh12/sentri-face-edge/blob/5140d2d1a46530146f545baba982ac89464354bc/evidence/baseline-v3.0.0/2026-12-15/public-reference.md) and [#160 byte verification, source measurements, reproduction and checksums](https://github.com/suraj-singh12/sentri-face-edge/tree/f518281c03b1c131bfe7353daeca46f739c54da0/evidence/baseline-v3.0.0/2026-12-15/P1.1).
- [N45 landed proof](https://github.com/suraj-singh12/sentri-face-edge/blob/8e533a2b9f2f2dd4a8a9ef6f6eb3197f528c635c/evidence/phase-1/P1.0b/N45/2026-12-15/landed-acceptance.md). Dev installer results belong to their builds.
- Keep private the individual comparison files, vectors, captures, paths, licence and key records, consent records and any identifying or reversible hashes. Use an approved opaque custody reference, authorized aggregate statistics and sanitized report only. Index append-only corrections and retain previous controls on invalidation.

## P1.2 checks

- [#162 local qualification and asset identity](https://github.com/suraj-singh12/sentri-face-edge/blob/2794eb13d401da06bca589f2ea085f97f3c6ce60/evidence/phase-1/P1.2/2026-12-15/README.md). Development code and generated assets were frozen before this documentation link. Follow the issue for the exact hosted and landed evidence.

## P1.3 local checkpoint

- [Exact candidate, focused tests and integration hold](https://github.com/suraj-singh12/sentri-face-edge/blob/c3e07d7c303ac4052c343dfa3b6e16daddd434b1/evidence/phase-1/P1.3/2026-12-16/README.md). Use [#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164) for the branch head and current disposition. The recovery and World procedures were exercised on disposable local fixtures. The original installed failure and blocked record are retained.

- [P1.3 lineage clarification, exact source and restore tests](https://github.com/suraj-singh12/sentri-face-edge/blob/f505166522b0570026d5a350f1f4a2a90a2fbdb7/evidence/phase-1/P1.3/2026-12-16/lineage/README.md). This supersedes the earlier provisional pointer-only guard and preserves its original record.

- [P1.3 review follow-up and installed recovery entry point](https://github.com/suraj-singh12/sentri-face-edge/blob/8e1c880697a85ab50089fe314559e246ec58034a/evidence/phase-1/P1.3/2026-12-16/review/README.md). Focused source and Chromium verification covers the administrator route, recovery via the safety backup and erased-vector inventory.

- [P1.3 verification and activation of the original copied pair](https://github.com/suraj-singh12/sentri-face-edge/blob/c946b3ac2b849c8907a61a35649cccdb703ded1b/evidence/phase-1/P1.3/2026-12-16/selected-copy/README.md). Chromium verified selecting an older copy, recording independently supplied lineage values and activating it through the separate confirmation.

- [P1.3 hosted fixture failures and corrected backend preflight](https://github.com/suraj-singh12/sentri-face-edge/blob/662b89f3bfc2507c543858ec20bde3d24c695850/evidence/phase-1/P1.3/2026-12-16/backend-preflight/README.md). The candidate's test fixtures now use normal initialization or explicit synthetic identity. The complete local backend passed before the next hosted cycle.

## P1.4 Commercial candidate

- [Independent Commercial controls and continuity evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/b1fe7d0d6996e0eba28cfcb30a2c95f606e6a362/evidence/phase-1/P1.4/2026-12-16/commercial-controls/README.md). Includes the dual-public v3.0.0 manifest comparison, the P1.3 compiler's reported input paths and local release checks.

- [Authorized access reconciliation](https://github.com/suraj-singh12/sentri-face-edge/blob/f071e7eb381a003deb34da061d5f014d71388184/evidence/phase-1/P1.4/2026-12-16/private-reconciliation/README.md) and [Research retirement and BYOM preflight](https://github.com/suraj-singh12/sentri-face-edge/blob/b78def0871622b24ef6714b5e94bfe19f6473873/evidence/phase-1/P1.4/2026-12-16/retirement/README.md). Record the owner-authorized Workflow disable, source retirement and focused preflight. See [#165](https://github.com/suraj-singh12/sentri-face-edge/issues/165) for exact hosted and landed qualification.

- [P1.4 release-gate review follow-up](https://github.com/suraj-singh12/sentri-face-edge/blob/e28d439c02aaf9d500cc94cefaaa8763343d8bc4/evidence/phase-1/P1.4/2026-12-16/review-followup/README.md). Verifies the approval gate before network calls and records the exact candidate payload inventory covered by the aggregate checksum.

## Phase 2.0–2.3

[Sanitized archive](https://github.com/suraj-singh12/sentri-face-edge/tree/evidence/model-neutrality/evidence/phase-2/p2.0-p2.3) · [Source record](PHASE2.md). Preserve exact model and calibration pins, synthetic measurement aggregates and test scopes. Earlier Phase 1 evidence retains its own origin and limits. Keep authorized photographic evaluation inputs, individual outcomes and face vectors in controlled local custody.

## P2.2–P2.3 · MAPIR · 20 December 2026

[Immutable comparison, illustrated HTML, licence, commands, diagnostic and checksums](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2). All seven archived files verified against SHA-256 on Git blob bytes. Experiment `1b45d28094bcf39405a6b29dea05f5283acd46d3`. Retain local control of authorized files, labels and review records. Rebuild from the exact deposited archive using the [protocol](PHASE2.md#mapir-pose-study).

## #197 and #198 · 20 December 2026

[Permanent record and six checksums](https://github.com/suraj-singh12/sentri-face-edge/tree/5c4d5d790b5332c25e8fd15c07bac57b3ec43a71/evidence/phase-2/p2.2-p2.3/2026-12-20-validation) for source 3188d142386f4a2d7800a8021be9deb892539f01. The [handoff](VALIDATION.md) separates R2 Windows derivations from Linux synthetic regressions. No new photographic qualification.

## #197 and #198 · Independent study checkpoint

[Independent trial evidence, archived checks and reproducible commands](https://github.com/suraj-singh12/sentri-face-edge/tree/41bd592934d76278316cb58ae7ffa39fd97fbe3d/evidence/phase-2/p2.2-p2.3/2026-12-20-independent) for code 8f23ac0cc7665d6de18172b15a455b67bf1c1915. The blocked trial has no photographic results. R2 inputs remain unchanged.

## Phase 2 qualification follow-up · 21 December 2026

[Derived audit, standalone report and LF digests](https://github.com/suraj-singh12/sentri-face-edge/tree/786f002dcbc61cd665a86061af5ee7638ab2ca1e/evidence/phase-2/p2.2-p2.3/2026-12-21-qualification-followups) at evidence commit 786f002dcbc61cd665a86061af5ee7638ab2ca1e, from the archived consolidated summary at 92d08667 and tool revision 98f2f48. The 2026-12-21 Windows MUCT and consolidated `SHA256SUMS` match the CRLF form only. The new directory carries `.gitattributes` with `-text`.

## Phase 2 Mac preflight · 26 December 2026

[Report](https://github.com/suraj-singh12/sentri-face-edge/blob/ed7e671b9d55ca993a8f83a57d55b737f38cfa24/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-preflight/report.html) · [Reproduction, bounds and digests](https://github.com/suraj-singh12/sentri-face-edge/tree/ed7e671b9d55ca993a8f83a57d55b737f38cfa24/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-preflight/) · separate evidence branch `evidence/issue-200-mac-preflight-20261226`, commit ed7e671b9d55ca993a8f83a57d55b737f38cfa24. Derived solely from the earlier Windows aggregates. No Mac benchmark, photographic inference or original record replacement.

## Mac lab and Check score bands · 26 December 2026

[I10](INDEPENDENT.md#i10--mac-lab-and-check-score-bands) · [Report](https://github.com/suraj-singh12/sentri-face-edge/blob/de8016feaa8c785cf62ab13abce95c44eac4c792/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-policy/report.html) · [Reproduction and controls](https://github.com/suraj-singh12/sentri-face-edge/tree/de8016feaa8c785cf62ab13abce95c44eac4c792/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-policy/) · [Source](https://github.com/suraj-singh12/sentri-face-edge/commit/054564b57baa412de86927d69d5d40ab5900ab73) · Separate branch `evidence/issue-200-mac-policy-20261226` at de8016feaa8c785cf62ab13abce95c44eac4c792. Only sanitized Windows aggregates and a Mac permissions checkpoint.

## Phase 2 hosted qualification · 26 December 2026

[I11 handoff](INDEPENDENT.md#i11--hosted-qualification-handoff) · [Download report](https://github.com/suraj-singh12/sentri-face-edge/raw/004d1e8a4a0db1bc801525b3a514643e0bb74aec/evidence/phase-2/p2.2-p2.3/2026-12-26-hosted-qualification/SentriFace-Phase2-Hosted-Qualification.html) · [Evidence, CI and reproduction](https://github.com/suraj-singh12/sentri-face-edge/tree/004d1e8a4a0db1bc801525b3a514643e0bb74aec/evidence/phase-2/p2.2-p2.3/2026-12-26-hosted-qualification/) · [Workflow](https://github.com/suraj-singh12/sentri-face-edge/blob/ecc289b4a7c9715daad7ab774d2c47be25afd935/.github/workflows/phase2-hosted.yml) · `evidence/issue-200-hosted-20261226` at 004d1e8a4a0db1bc801525b3a514643e0bb74aec. Original records remain unchanged. The standalone HTML and summary.json retain aggregate results. Screenshots are temporary synthetic-only Actions artifacts.
