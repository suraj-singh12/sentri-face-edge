# Live campaign state and next action

Initial foundation checkpoint: 2026-12-15. This checkpoint describes the state **before integration of the #155 documentation PR**; read live refs and PR status before using it. Update this file for every material work transition.

## Verified reference
| Item | Observed state |
|---|---|
| main | `41198707d80dd9c66609b264a49402e012b10446`, tree `55810e331e9eb449f1a481d01cbcf1cd87affa76` |
| dev | Fast-forwarded from `7e7b4a6434b5dca23afa587d340f4d15e04fcafa` to same main commit/tree; no lost work; currently unprotected at inspection |
| release-3.0.0 | `461759dbd62420e599a00ce7f2e028488594ec3f`, tree `75d818f32a9e265c3acee9cf4a7af90e287eb5db`; version-only change |
| v3.0.0 | [Formal qualification record](https://github.com/suraj-singh12/sentri-face-edge/issues/150#issuecomment-7725829532), [CI 49470434833](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49470434833): nine applicable checks passed; exact VM acceptance, publication and destination verification not yet confirmed at inspection |
| Qualification archive | [Artifact 16850202994](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49470434833/artifacts/16850202994); recorded expected 279177137 bytes, outer SHA-256 `453a310d7138092c69155bef49e975cd99f9c14547477f90bd117b833495958c`; don't confuse ZIP hash with installer or manifest hash |
| Original audit | Pinned archive and files on [evidence commit](https://github.com/suraj-singh12/sentri-face-edge/tree/ab5e8d9cc442bb5edd36439d12713d0e10338178); 47 findings accounted for, actual runtime limitations remain |
| #150 | Independent release work; no product/release modifications in foundation. Licence issuance remains owner-controlled. |

## Work state
| Item | State / evidence |
|---|---|
| P1.0a branch alignment | VERIFIED; dev synchronized by non-force fast-forward |
| P1.0a evidence custody | VERIFIED initial archive and extracted Git blobs; [index](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/INDEX.md); append-only by operating policy, branch not technically protected at inspection |
| P1.0a living records | Prepared on issue-linked documentation branch for review; no claim of landed dev until PR is verified merged |
| P1.0b CI and trust | OPEN [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156); old integration filters/planner/classifier/dedup/reuse hardcoded; dev not yet qualified for ordinary checks or trusted reuse |
| P1.1 compatibility baseline | OPEN; final accepted/published artifact, safe fixture custody, quantitative parity criteria and baseline proof pending |
| P1.2–P1.5 implementation/release | NOT STARTED; approved direction only; each issue needs bounded scope and approval |
| Phase 2 | BLOCKED until Phase 1 independent publication verified |

## Next exact task
Review and land the #155 documentation PR with exact owner approval. Then execute #156 as one scoped CI change with focused tests and no automatic trust transfer. Continue #150 separately. Once v3.0.0 exact installed acceptance and dual-public publication are verified, record immutable installed reference and run P1.1 before changing application behavior. Reconcile any source drift rather than substituting a later build silently.

## Blocking questions / risks
- N39 private Research actual deployment and rights unknown; owner-controlled redacted inventory required before retirement.
- Dormant installation continuity, historical embedding lineage, old backups and safe model replacement need verified cases; no fabricated provenance, no forced migration.
- No actual candidate parity/performance or complete installer content verification in original static audit.
- Product design, material architecture/schema or behavior changes, administrative trust settings, publication and exact merges require their own approvals.
- No new model support or benchmarking in Phase 1.

## Handoff entry (maintain, add dated transitions)
Record date, actor, phase/milestone, approved issue, exact base/head/tree, branch/PR, completed work and findings, tests/CI/artifact hashes with scope, new/superseded decisions, blockers, remaining tasks and **one next concrete action**. Link actual archived evidence. Include the exact owner action if genuinely necessary. A new agent should need neither this chat nor repeated questions about settled matters. Before every merge/PR handoff, update status in the same reviewed change or linked records-only PR; do not forge future commit hashes. After merge, record landed SHA via verified issue comment and next record update.
