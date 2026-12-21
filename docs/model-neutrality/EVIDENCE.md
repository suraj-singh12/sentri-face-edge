# Original evidence custody and verification

[Windows editions #205 · unreleased](../issue-205.md) — Keep original public-safe checks and synthetic captures in evidence/model-neutrality under evidence/issue-205. See the record for immutable links.

## Recognition setup and switching · [#207](https://github.com/suraj-singh12/sentri-face-edge/issues/207)

[Updated captures and reproduction](https://github.com/suraj-singh12/sentri-face-edge/tree/6cb118037da75c670e5a2b7dd506e2dcd80ce4bd/evidence/issue-207) use the corrected recovery selection on `f9336a1c4c1236f1b3c08039f606da9e8b6c028b`. [Review ZIP](https://github.com/suraj-singh12/sentri-face-edge/blob/6cb118037da75c670e5a2b7dd506e2dcd80ce4bd/evidence/issue-207/SentriFace-207.zip) SHA-256 `0ec0fff79f5f2a455745f3e94e86133e7f21a0bd47a23a25ef29bbd030c8fc48`. [Windows logs and installed screenshots](https://github.com/suraj-singh12/sentri-face-edge/tree/9f41657cfa1a0e4ff56ade815cb86287d972d771/evidence/issue-205/latest) cover installed setup, repair, replacement and rollback at `b4597cddbd5f6c2e1030cdf52e73df56b4fef0ea` and the subsequent recovery regression on Windows source at `957944eaa0d20872c9557d2834943a9c37835ae0`. The review focus adjustment affects a separate dialog.

[Originals, comparisons, runner, combined patch and verification](https://github.com/suraj-singh12/sentri-face-edge/tree/457ec4b0f78c54806220742738cb9b9170f72e74/evidence/issue-207) cover 267 frontend tests and seven focused browser flows on the PR source. With the edition backend, 103 Python tests, 88 subtests and two browser journeys passed. One optional authorized-pair test skipped. [Download 81 PNGs](https://github.com/suraj-singh12/sentri-face-edge/blob/457ec4b0f78c54806220742738cb9b9170f72e74/evidence/issue-207/SentriFace-207.zip) and verify SHA-256 `d5ae0fcf9a4ef276dc39bf8d1c7b07a96683ff9b8bd283b0c607d6610eaea85b`.

## Recognition display · [#202](https://github.com/suraj-singh12/sentri-face-edge/issues/202)

[Updated captures and checks](https://github.com/suraj-singh12/sentri-face-edge/tree/81b1fc35864e2ecfe77ddf9ac29cc7743b814d2f/evidence/issue-202) include the landed Settings support address and the Attach Media validation regression. [#204](https://github.com/suraj-singh12/sentri-face-edge/pull/204) contains the implementation and rollback steps.

[Operator surface inventory, screenshots, checksums, local results and limitations](https://github.com/suraj-singh12/sentri-face-edge/tree/b29a1f83a25c26769282a6c1cc53a0c17c67e639/evidence/issue-202) cover the dev baseline and rebuilt implementation. The [issue](https://github.com/suraj-singh12/sentri-face-edge/issues/202) tracks PR qualification and review.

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

## P1.5 qualification checkpoint

[Matrix and exact identities](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/README.md) · [Performance controls](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/performance.md)
· [Checksums](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/SHA256SUMS) · [Owner decisions and execution request](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/pre-promotion/README.md).
The public aggregates verified. The owner supplied the original Devin
session as the only known route to the licensed guest. The managed executor
could not reach it. Keep private custody and per-case inputs on the original
authorized system. Recover the retained ledger and case pins there before
reusing any conditional performance limits.

## Windows engineering return · 2026-12-16

Retain the original P11-WIN-20261215 guest and account, the P15 reference, Q31 private ledger and p15-build output. The archive records the 4,655 private file commitments via their manifest digest, artifact identities, recovery checks and blocked comparator admission. Retrieve the existing bytes there. Never treat inherited reference contexts in diagnostic cells as a runtime match. [Installed results and remaining gates](https://github.com/suraj-singh12/sentri-face-edge/tree/b7f19b812cc5554d25bcfe7b8f03b81181d640b7/evidence/phase-1/P1.5/2026-12-16/windows-engineering)
