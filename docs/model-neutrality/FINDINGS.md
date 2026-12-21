# Finding register — living, not a substitute for original evidence

[Windows editions #205 · unreleased](../issue-205.md) — N07–11, N15–19, N24, N26–30 and N40 require edition-specific verification. Prior acceptance covers earlier artifacts.

## Recognition setup and switching · [#207](https://github.com/suraj-singh12/sentri-face-edge/issues/207)

[Browser qualification](https://github.com/suraj-singh12/sentri-face-edge/pull/204/checks?check_run_id=156093167904) exposed intermittent focus loss in Review photos on both dev `2c75ce73` and `f9336a1c`. Rapid keyboard entry could leave focus on the closing menu when the confirmation opened. The review bar now focuses its persistent button before opening the dialog so Escape and Cancel can return to that button.

Recovery regression on `1906c69910ffedab010983d6c19a0df89cd6ab26` exposed a second ambiguity. Two copies of the same pair can have different declarations. A failed recheck offered the newest copy for legacy verification. The install response now identifies its exact candidate on library mismatch. Rechecking preserves that candidate through independent verification and activation. The restored-library browser test reproduced the wrong ID before the fix and passed on both the PR source and the isolated edition backend afterward.

Two distinct matching graphs can each satisfy the simple detection output rule. A first-success strategy could silently reverse roles. [Focused experiment](https://github.com/suraj-singh12/sentri-face-edge/issues/207#issuecomment-7881144189) and [synthetic journeys](https://github.com/suraj-singh12/sentri-face-edge/tree/457ec4b0f78c54806220742738cb9b9170f72e74/evidence/issue-207) cover both orders, duplicates, zero matches and ambiguity. These checks establish interface compatibility only. Real-file qualification and the original N01–03 and N16–19 obligations carry forward.

## Recognition display · [#202](https://github.com/suraj-singh12/sentri-face-edge/issues/202)

N01–03 and N16–19 relate to file selection, compatibility wording, restrictions, role visibility and compiled assets. The [display inventory and comparisons](EVIDENCE.md#recognition-display--202) cover the presentation follow-up. Existing qualification obligations carry forward.

[Original findings CSV](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_FINDINGS.csv) · [Full original report](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_AUDIT.md) · [Evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_EVIDENCE.md) · [Coverage ledger](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_AUDIT_COVERAGE.csv)

Audit baseline: `41198707d80dd9c66609b264a49402e012b10446`. 47 unique findings, 712 tracked files, 14 external/off-tree surfaces. 16 bounded full-file inspections and 696 partial inspections; no installer/runtime equivalence claimed. Original severity/disposition and titles are copied from the immutable CSV; the proposed treatment below is campaign planning, not implementation approval. All are OPEN unless exact evidence establishes a later status. Preservation findings are obligations to qualify, not defects to remove. Issue #155 governs foundation; #156 is the only assigned finding-specific implementation-planning issue at initialization. Other issues will be allocated after bounded review.

| ID | Original severity | Original disposition | Original finding | Proposed milestone | Proposed treatment | State / issue |
|---|---|---|---|---|---|---|
| N01 | High | B — Generalize | A provider catalogue drives setup | P1.2 | Neutral file/rights choices; no named catalog. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N02 | High | B — Generalize | Filename matching gates research | P1.2 | Validate content/interface rather than basename; preserve internal canonical names. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N03 | Medium | A — Remove | Promotional cues in the normal flow | P1.2 | Remove unnecessary recommendations and hints. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N04 | High | B — Generalize | Profile selection can assert unverified provenance | P1.2 | Generate truthful neutral calibration, bind actual model hash; retain legacy records. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N05 | High | C — Preserve for compatibility | Baseline method is part of the reader contract | P1.1 | Preserve existing baseline readers, raw bytes and thresholds. | OPEN |
| N06 | High | C — Preserve for compatibility | Usage and terms are operational data | P1.1 | Preserve declaration schema, terms versions and hashes. | OPEN |
| N07 | High | C — Preserve for compatibility | Byte fingerprint differs from duplicate identity | P1.1 | Preserve component bytes, bundle fingerprints and duplicate-identity semantics. | OPEN |
| N08 | High | C — Preserve for compatibility | Activation and rollback are independent authorities | P1.1 | Preserve activation tokens, previous pointers, rollback and receipts. | OPEN |
| N09 | High | F — Investigate further | Recovery differs across failure boundaries | P1.3 | Reproduce interruption and recovery cases; scoped fix only if demonstrated. | OPEN |
| N10 | High | F — Investigate further | No demonstrated vector-space binding | P1.3 / P2 | Prove unchanged same-model operation; prevent unsafe mixing; separately design migration before new-space trials. | OPEN |
| N11 | High | F — Investigate further | Portable restore cannot establish the embedding origin | P1.3 / P2 | Preserve old restores; assess provenance and future generation/backup authority without inventing historical lineage. | OPEN |
| N12 | Medium | C — Preserve for compatibility | Model-family math is the interoperability boundary | P1.1 | Freeze detector, alignment, preprocessing and embedding mathematics. | OPEN |
| N13 | High | F — Investigate further | Admission is structural | P1.3 | Characterize actual admission and malformed graph handling; no unapproved tightening of compatible-model support. | OPEN |
| N14 | Medium | C — Preserve for compatibility | Scoring affects more than search | P1.1 | Preserve score, threshold, eligibility and workflow semantics. | OPEN |
| N15 | Medium | C — Preserve for compatibility | Flat import differs from active authority | P1.1 | Preserve legacy flat-file adoption and active authority. | OPEN |
| N16 | Medium | B — Generalize | Calibration guidance and UI capabilities diverge | P1.2 | Align guidance with actual calibration capability; review minimal UI changes. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N17 | Medium | B — Generalize | Research use survives variant retirement | P1.2 | Neutral status, lawful-use warnings and terminology; do not erase recorded provenance. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N18 | Medium | F — Investigate further | Review status field scope | P1.3 | Review exposure by role and correct confirmed overexposure within approved scope. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N19 | Medium | A — Remove | Compiled UI carries the same cues | P1.2 | Regenerate compiled UI from source and verify actual assets. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N20 | Low | C — Preserve for compatibility | Misleading helper name does not establish acquisition | P1.2 | Preserve local setup helper; clarify misleading name/usage if compatible. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N21 | High | A — Remove | There is an actual acquisition path | P1.4 | Remove restricted acquisition after approved withdrawal; no new downloads. | OPEN |
| N22 | High | A — Remove | Shared application contains automatic Research behavior | P1.4 | Retire bundled restricted first-start provisioning only after continuity proof. | OPEN |
| N23 | High | F — Investigate further | Provisioning trust is narrower than full permission validation | P1.4 | Resolve provisioning trust risk through approved retirement and transition. | OPEN |
| N24 | High | C — Preserve for compatibility | Installer media and user authority are separate | P1.4 / P1.5 | Prove safe upgrade of provisioned/dormant/multi-user cases; hold unsupported transition. | OPEN |
| N25 | High | A — Remove | Private orchestration persists independently | P1.4 | Retire independent restricted publishing after live inventory and owner approval. | OPEN |
| N26 | Medium | B — Generalize | Configuration couples three destinations | P1.4 | Simplify destination configuration; retain dual-public verification. | OPEN |
| N27 | Medium | B — Generalize | Variant routing is distributed | P1.4 | Simplify variant/routing consistently across scripts and tests. | OPEN |
| N28 | High | B — Generalize | Present checks do not prove positive input authorization | P1.4 | Independent positive input authorization, recursive artifact inspection and fail-closed policy. | OPEN |
| N29 | High | C — Preserve for compatibility | Commercial checkpoint and dual-public verification are valuable | P1.4 / P1.5 | Preserve exact checkpoint, manifest approval, dual-public and recovery controls. | OPEN |
| N30 | High | F — Investigate further | Automated proof is narrower than compatibility goal | P1.5 | Extend installed/populated upgrade, repair and failure evidence beyond static/automated scope. | OPEN |
| N31 | Medium | B — Generalize | Guidance includes named paths and pair lists | P1.2 | Neutralize active product/setup documentation. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N32 | Medium | B — Generalize | Operational documentation exposes the parallel route | P1.4 | Neutralize active distribution instructions; retain historical evidence. | OPEN |
| N33 | Medium | D — Preserve for compliance | Tracked declarations are evidence-bearing inputs | P1.4 | Preserve evidence and legacy bytes; isolate active defaults from historical inputs. | OPEN |
| N34 | Medium | D — Preserve for compliance | Legal files themselves cross distribution boundaries | P1.4 | Review prospective legal text, mandatory notices and provenance; no unsupported rights claims. | OPEN |
| N35 | Medium | D — Preserve for compliance | Software redistribution obligations persist | P1.4 / P1.5 | Preserve software compliance and corresponding-source obligations. | OPEN |
| N36 | Low | B — Generalize | QA includes vendor-shaped fixtures | P1.2 | Generalize vendor-shaped tests and local fixtures without reducing compatibility coverage. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N37 | Low | E — Historical only | Historical mentions describe specific tests and prior gates | P1.1 / P1.4 | Preserve dated engineering evidence; no history rewrite. | OPEN |
| N38 | Medium | F — Investigate further | Untracked and dependency payloads need independent review | P1.4 | Classify caches, dependencies, ignored inputs and actual build contents. | OPEN |
| N39 | High | F — Investigate further | Live Research deployment unverified | P1.4 | Owner-authorized redacted private deployment inventory before withdrawal. | OPEN |
| N40 | High | F — Investigate further | Shipping and administrative evidence incomplete | P1.0 / P1.5 | Capture exact accepted 3.0.0 reference and verify actual release/admin surfaces within access. | OPEN / [#155](https://github.com/suraj-singh12/sentri-face-edge/issues/155) |
| N41 | Medium | F — Investigate further | Candidate grants and suitability remain unestablished | P2 | Establish candidate rights and technical feasibility before authorized evaluation. | OPEN |
| N42 | Medium | B — Generalize | Confirmation can outlive the file selection | P1.2 / P1.3 | Require fresh confirmation when files/purpose change; preserve authorization checks. | P1.2 implementation / [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) |
| N43 | Medium | B — Generalize | Linux service model path arguments do not match the server | P1.3 | Verify Linux service argument mismatch; narrowly correct if confirmed and applicable. | OPEN |
| N44 | Medium | B — Generalize | Flat setup can announce a status that was never activated | P1.3 | Reconcile local setup status with actual activation authority; preserve supported CLI contracts. | OPEN |
| N45 | High | B — Generalize | Planned dev integration lacks ordinary CI routing in this snapshot | P1.0b | Establish ordinary checks and exact live PR producer selection. Dev landed reuse requires a separately reviewed trust policy. | VERIFIED on dev at 0f9483d / [#156 hosted acceptance and landing](https://github.com/suraj-singh12/sentri-face-edge/issues/156) · [Investigation](https://github.com/suraj-singh12/sentri-face-edge/blob/b0d118d494cdd520042ca87e89a5ab17782aa254/evidence/phase-1/P1.0b/N45/2026-12-15/investigation.md) |
| N46 | Medium | F — Investigate further | Synthetic development is a distinct embedding space | P1.3 / P2 | Investigate synthetic/real embedding isolation; use safe existing-library compatibility policy. | OPEN |
| N47 | Medium | B — Generalize | CLI profile and effective recognition thresholds can differ | P1.3 | Make reported CLI thresholds reflect actual effective calibration; verify no recognition math change. | OPEN |

## P1.1 checkpoint · 2026-12-15

[#160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) supplies [bounded evidence](EVIDENCE.md#p11-controls) for N05–08, N12, N14–15 and N37. N40 now has a public installer and provenance check. This leaves administrative and complete payload coverage open. N09–11, N13, N24, N28–30, N39 and N46–47 need independent negative, lineage, rights or installed evidence. No new preservation or defect closure. N45 follows [accepted #156](https://github.com/suraj-singh12/sentri-face-edge/issues/156#issuecomment-7734969261).

The [installed evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/1593b96e13f66a4b2d2312990c692413cbc6e74c/evidence/phase-1/P1.1/2026-12-15/windows-installed/README.md) adds measured preservation controls for N12 and N14 and effective calibration context for N05, N42 and N47. N11 restore lineage and N46 embedding isolation remain open. Track the strict recovery-proof failure separately under #160. D19 permits targeted development only. Keep all [original rows](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_FINDINGS.csv) and statuses traceable through [assigned qualification work](ROADMAP.md#qualification-carryover).

## P1.3 candidate disposition

- **N09, N13, N43, N44, N47:** Targeted local corrections and verification on [#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164). Installed and legacy-pair acceptance remain open.
- **N18, N42:** Reuse accepted [P1.2 controls](https://github.com/suraj-singh12/sentri-face-edge/issues/162#issuecomment-7755835117) for role projection and edited confirmation. Keep affected restore and activation regression obligations.
- **N10, N11, N46:** The clarified P1.3 candidate persists a single verified space per library and carries it through database and portable backup restore. Unknown legacy rows require explicit evidence-backed binding. Synthetic and mismatched models cannot use a populated library bound to another space. Exact installed legacy continuity remains a P1.5 control.

## P1.4 candidate disposition

- **N21–23, N25–27:** The owner-authorized private workflow is disabled. The candidate removes restricted acquisition, automatic model provisioning and dedicated Research production and publishing. The active release configuration requires the same two public repositories. Existing broad-impact CI still runs full BYOM qualification.
- **N24, N30:** The unchanged installer and data identities keep existing per-user model authority and lawful local model copies. A clean BYOM installation ignores legacy sibling files. The native synthetic rehearsal checks preservation through repair, uninstall and reinstall. Exact real-model and earlier-version parity stay assigned to P1.5.
- **N28, N38:** The Commercial path validates independently approved runtime paths, selected exact dependency bytes, tracked UI and compliance output. The clean install checks the two-way inventory and binds it to formal assembly.
- **N29, N34–35:** Existing approval register, legal texts, exact checkpoint, dual-public publication, original-byte recovery and corresponding-source checks stay authoritative. Distribution rights for underlying model weights remain independent of the software.
- **N32–33, N37:** Active documentation uses BYOM and preserves the original declarations and immutable dated procedures.
- **N39–40:** Authorized access identified the private workflow and its deployment state. The owner authorized the verified reversible disable and confirmed no known continuity-dependent installations. Both public reference manifests match the accepted v3.0.0 identity. Formal new-release and installed parity acceptance remain under P1.5.

## Mandatory per-finding closure record

Read the exact CSV row AND applicable full report section, evidence excerpts and current source. Reproduce or otherwise substantiate the observation; record impact, root cause, authorized issue, proposed change and compatibility/security consequences. Preserve original description even if disproved. Update the row or link a dated finding record with issue, exact base/head/tree, branch/PR, tests and evidence commit, acceptance outcome and residual risks. Use states OPEN, INVESTIGATING, APPROVED, IN PROGRESS, IMPLEMENTED (not accepted), VERIFIED, RELEASED, PRESERVED (with verification), NOT APPLICABLE (with evidence), or DEFERRED (explicit rationale, dependency and owner decision). Never mark static inspection as a passing runtime test. No silent deletion, renumbering, or closure from summary alone. New findings use N48 onward and trace to new original evidence. A Phase 1 release must account for every row; Phase 2-only obligations stay visible.

## P1.5 qualification carryover · 2026-12-16

The [N01–N47 disposition matrix](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/findings.md) credits the exact
reviewed P1.0–P1.4 scope and records the remaining installed, documentation and
release proofs per finding. Preserve the accepted Research retirement and
owner clarification on absence of external deployments and dedicated legacy
Research continuity. N41 remains a Phase 2 obligation. Integrated acceptance
under #155 and #160 remains open.

## Windows engineering return · 2026-12-16

Apply the Windows observations to the linked 47-row matrix case by case. The N03/N19/N31 accessibility check found an unnamed notification close icon. The source now labels it Dismiss notification. N11 retains the historical strict proof failure alongside authenticated sealed selection. N12/N14 retain unmatched runtime, stage visibility and backend coverage gaps. Preserve N25/N39 retirement and N41 Phase 2 scope. No blanket finding closure. [Installed results and remaining gates](https://github.com/suraj-singh12/sentri-face-edge/tree/b7f19b812cc5554d25bcfe7b8f03b81181d640b7/evidence/phase-1/P1.5/2026-12-16/windows-engineering)

## Branded delivery verification · 2026-12-17

Distribution verification used the retained 3.0.0 manifest and checksum bytes with simulated GitHub metadata. A changed byte and a public origin each failed. Both production slots returned 404 in verification mode. Live delivery and formal write preflight remain open. [Worker procedure](../RELEASE_PROCESS.md#branded-downloads)

## Installed follow-up for #160 · 17 December 2026

[N12–14 and installed follow-up](https://github.com/suraj-singh12/sentri-face-edge/tree/24c3c091d1c5327bd2abe97f2132307fe7584ade/evidence/phase-1/P1.5/2026-12-17/installed) records exact source comparisons through 10,000 vectors. Linear and fallback matched. Default optional native search diverged across revisions at 10,000. Controlled single-thread agreement leaves the original discrepancy open. Windows packaging deliberately excludes the optional backend. Startup timer gaps reproduced without launching the product. Keep all 19 blocked comparisons and 13 withheld limits. Role, People lifecycle, interrupted preparation and recovery checks narrow the prior matrix only.

## P1.5 corrected checkpoint - 2026-12-17

P1.5 timing remains open. Both checkpoint and same-boot reference crossed the same 16 of 18 timing limits. World HTTP stayed inside, Find lacks sentinel clearance, peak remains blocked and 13 limits remain withheld. Startup sampling reached 176.6 ms. Strict proof bytes changed on both versions despite authenticated targets. Parallel native index construction varied at 10k, single-thread approximation still missed neighbors. Commercial linear fallback matched exactly. Synthetic incompatible-space refusal passed. [Windows record and measurements](https://github.com/suraj-singh12/sentri-face-edge/tree/a94c3a4046b8b7f054b40d4af57b824bbdf8fad3/evidence/phase-1/P1.5/2026-12-17/corrected)

## Limited pilot disposition · 18 December 2026

This update supersedes the original OPEN column for pilot engineering only. Read each ID with its [original disposition and earlier checks](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/findings.md), [installed evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/6f0ba27cd45df5ce7c0ab6274373b78d3cd5c590/evidence/phase-1/P1.5/2026-12-18/README.md) and [carryover](ROADMAP.md#pilot-carryover). Formal checks remain mandatory for every shipped asset.

| IDs | Disposition | Basis and boundary |
|---|---|---|
| N01 N02 N03 N04 | Verified and accepted | Rights-based choices, content admission, neutral setup and hash-bound defaults. |
| N05 N06 N07 N08 N09 | Limited pilot | Preserve calibration readers, declarations, component identity, activation receipts and rollback. Same-pair startup, corruption and restoration covered. Advanced transitions deferred. |
| N10 N11 | Limited pilot | Incompatible replacement refused. Legacy verification, authentic import, relocated media and last committed note restored. Empty retention anchor risk documented. |
| N12 N13 N14 | Limited pilot | Fixed pipeline, structural validation, real same-pair comparisons and threshold boundaries. Linear fallback only. |
| N15 N16 N17 N18 | Limited pilot | Separate flat and active authorities, calibration and usage restrictions retained. Role-scoped status tested. No broader model assurance. |
| N19 N20 N21 N22 N23 | Verified and accepted | Rebuilt neutral interface, local setup and acquisition retirement. No automatic weight provisioning. |
| N24 | Limited pilot | Corrected x64 populated upgrade, repair, downgrade refusal, uninstall and reinstall. |
| N25 | Verified and accepted | Private Research workflow disable verified and historical custody retained. |
| N26 N27 N28 N29 | Release blockers | Private origin replaces dual publication. Require actual write and cleanup, numeric route, approved input and payload closure, formal producer and exact private readback. |
| N30 N31 | Limited pilot | Licensed Windows lifecycle, operator screens, guidance and confirmation test. Repeat actual formal install and documentation gate. |
| N32 N33 | Verified and accepted | Current BYOM guidance and historical declaration custody. |
| N34 N35 | Release blockers | Reconcile actual installer legal text, authority and runtime redistribution, replacement terms, notices and corresponding source. |
| N36 N37 | Verified and accepted | Synthetic fixtures distinguished from real evidence. Original audit and dated results retained. |
| N38 | Release blocker | Repeat full toolchain, dependency and installed inventory check on formal bytes. |
| N39 | Verified and accepted | Owner-authorized retirement and continuity record retained. |
| N40 | Release blocker | Formal approvals, private publication and branded download verification remain open. |
| N41 | Deferred | Establish legal rights, suitability and independent calibration before Phase 2 selection. |
| N42 N43 N44 | Limited pilot | Confirmation invalidation, service argument and flat-authority checks credited at source. Linux service deployment is outside the Windows pilot. |
| N45 | Verified and accepted | Dev routing qualified under #156. Require current checks on each integration. |
| N46 N47 | Limited pilot | Synthetic isolation and effective tier reporting retained. Only the tested real pair has installed comparison credit. |
