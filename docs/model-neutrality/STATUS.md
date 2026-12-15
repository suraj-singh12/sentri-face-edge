# Live campaign state and next action

Foundation checkpoint: 2026-12-15. The starting references below describe the pre-merge state. Read live refs, PR and issue status before resuming.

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
| P1.0a living records | VERIFIED. [PR #157](https://github.com/suraj-singh12/sentri-face-edge/pull/157), head `f004eb215db4bb90c0a02a834bf8f5da520ba31d`, landed as `8dcdc817c12b8453e0a162fb95c99a6e61fa797f`, same tree `39d0aa21fcec70709d753329def3cd5a967a1156`. Devin Review passed; label workflow skipped and ordinary CI was absent. All 47 entries and original archive bytes independently matched. [Review evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/b0d118d494cdd520042ca87e89a5ab17782aa254/evidence/phase-1/P1.0b/N45/2026-12-15/investigation.md) |
| P1.0b CI and trust | IMPLEMENTED at the candidate checkpoint. [PR #158](https://github.com/suraj-singh12/sentri-face-edge/pull/158) implements [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156) on `fix/issue-156-dev-ci` from the #157 landing. [Original N45](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_FINDINGS.csv#L46) verified against source and live refs. The focused suite passed 325 tests with one Windows-only skip locally. Actions lint, workflow routing matrix, campaign link and whitespace checks passed. GitHub reported dev unprotected and no effective branch rules. Dev uses fresh qualification. |

PR #158's [initial run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49518856894) started the ordinary dev lanes. It was cancelled on source `4219dd7df344a633f8eaceaaa369a6e8b53a8303` after [review identified missing-section links](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4927847765). The [second run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49519851454) on `177c98320b752cf411c407c27ef9ab1cfda437a6` was cancelled after review found gaps with list and reference links and inline code. The [third run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49520834668) on `9ceacb47f64b07f8a9868a722a4eb8c018623a00` was cancelled to correct footnote and repository-root links. Dev scope runs the hash-pinned Markdown tooling in its own job environment. Regression tests cover rendered paths and fragments, reference definitions, list paragraphs, code examples, footnotes and repository-root destinations. Follow #156 for exact accepted source, hosted results, landing and evidence.

The [fourth run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49521694937) on `744cd9e672499b7f4bf494cc6220cd1ae3304ecb` was cancelled after review reproduced broken links behind case-insensitive footnote references and directory README fragments. The dev job now uses cmark-gfm with a pinned wheel set and explicitly checks directory fragments against their README.

The [fifth run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49522679432) on `cb914f74da3758a4fdfe58b66b4b74c74c41bdff` was cancelled after review reproduced a false failure in generated footnote navigation for accented labels. The scope check validates contributor-authored links in footnotes and leaves renderer-generated forward and return links to cmark-gfm.
| P1.1 compatibility baseline | OPEN; final accepted/published artifact, safe fixture custody, quantitative parity criteria and baseline proof pending |
| P1.2–P1.5 implementation/release | NOT STARTED; approved direction only; each issue needs bounded scope and approval |
| Phase 2 | BLOCKED until Phase 1 independent publication verified |

## Next exact task
Check [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156) for the exact P1.0b qualification, landing and evidence. The next campaign milestone is P1.1. Once #150 confirms v3.0.0 exact installed acceptance and dual-public publication, record the immutable installed reference and agree on parity fixtures, tolerances and performance budgets before changing application behavior. Reconcile any source drift against the accepted release.

## Blocking questions / risks
- N39 private Research actual deployment and rights unknown; owner-controlled redacted inventory required before retirement.
- Dormant installation continuity, historical embedding lineage, old backups and safe model replacement need verified cases; no fabricated provenance, no forced migration.
- No actual candidate parity/performance or complete installer content verification in original static audit.
- Product design, material architecture/schema or behavior changes, administrative trust settings, publication and exact merges require their own approvals.
- No new model support or benchmarking in Phase 1.

## Handoff entry (maintain, add dated transitions)
Record date, actor, phase/milestone, approved issue, exact base/head/tree, branch/PR, completed work and findings, tests/CI/artifact hashes with scope, new/superseded decisions, blockers, remaining tasks and **one next concrete action**. Link actual archived evidence. Include the exact owner action if genuinely necessary. A new agent should need neither this chat nor repeated questions about settled matters. Before every merge/PR handoff, update status in the same reviewed change or linked records-only PR; do not forge future commit hashes. After merge, record landed SHA via verified issue comment and next record update.
