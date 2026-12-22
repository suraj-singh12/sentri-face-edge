# Live campaign state and next action

## 3.2.0 unsigned pilot · #201 and #214

#226 landed at 06e22c6 with the same tree as dev 811e857. The pilot work incorporates that main parent. #220 covers deep Windows staging and #221 corrects reference warnings. See [current acceptance scope](../RELEASE_PROCESS.md#320-pilot-acceptance). Keep Phase 2 separate. Verify the exact release run, archive and customer paths before recording publication. Earlier preparation entries below are historical.

## Phase 1 preparation · [#216](https://github.com/suraj-singh12/sentri-face-edge/issues/216)

Proposed 3.2.0 remains unreleased. #204 and #206 landed. Earlier review instructions below are historical. Main cf1069b and prior dev 9743625 share tree afacdfde354b5d4d76a78fa57b269d501d33a8a5. Commit 2867eed reconciles main with dev ad04a8f and preserves the dev tree. The planned cut retains only Edge and Edge Flex. The separate Research workflow stays retired. Preserve both parents when integrating. Recheck ancestry and the final diff before promotion. Release rehearsal #201 and formal qualification #214 remain outstanding. No change to production recognition or formal publication.

[Windows editions #205 · unreleased](../issue-205.md) — Landed on dev at `3c28b908` with post-merge CI green. Next: the release-only gates in [#214](https://github.com/suraj-singh12/sentri-face-edge/issues/214) at the next formal cut.

## Recognition setup and switching · [#207](https://github.com/suraj-singh12/sentri-face-edge/issues/207)

[Recovery verification](https://github.com/suraj-singh12/sentri-face-edge/issues/207#issuecomment-7881353547) passed on `f9336a1c4c1236f1b3c08039f606da9e8b6c028b` with both editions. The [keyboard follow-up](https://github.com/suraj-singh12/sentri-face-edge/issues/207#issuecomment-7883165951) addresses focus after cancelling a review action. Check the latest hosted run and request owner visual review. Recheck the selected declaration on both installed editions after integration.

Unreleased [#204](https://github.com/suraj-singh12/sentri-face-edge/pull/204) continues #202 on dev `2c75ce7383e539ad48340a53df2e626d7b574d5e`. Tested source `8acfd107a573e14953138ee0df75cbc7a5153ca8` and [#206](https://github.com/suraj-singh12/sentri-face-edge/pull/206) edition backend `2c0ab2b44356406fa9ee401918e9182345c141f4` in isolated tree `11a0a9d5d8d8b9531c73092a685c6354c2c644b9`. [Reproduction and captures](https://github.com/suraj-singh12/sentri-face-edge/tree/457ec4b0f78c54806220742738cb9b9170f72e74/evidence/issue-207). Check hosted qualification on the PR head, then obtain owner visual review. The edition backend and paired installer qualification belong to the edition PR.

## Recognition display · [#202](https://github.com/suraj-singh12/sentri-face-edge/issues/202)

Unreleased work started at dev `cffcfb1f61abae56bf5b5672edf3c7f27daf0dc3`. The first run passed 90 focused Python and seven browser tests. One optional real-file test skipped. After the Attach Media review fix and the support correction on dev `2c75ce7383e539ad48340a53df2e626d7b574d5e`, implementation `8fc8c80b436ddefe5e1e9a630cf7be76f8437108` passed 266 frontend tests and both targeted browser flows. [#204](https://github.com/suraj-singh12/sentri-face-edge/pull/204) tracks hosted qualification and owner review. See the [local evidence](EVIDENCE.md#recognition-display--202).

Foundation checkpoint: 2026-12-15. The starting references below describe the pre-merge state. Read live refs, PR and issue status before resuming.

## 19 December 2026 · Release and documentation reconciliation

[Issue #185](https://github.com/suraj-singh12/sentri-face-edge/issues/185) starts from dev `ec0dd186d381d2fcf38b0b8ae96d8423c0b425a6` and main `1a4b7a16e06e5153a20e26884818c04d971cfc1d`, both tree `6d5a023d6b5cb71b6fabecc7045a8fe699b03821`. The 3.1.0 release changed only the version. The [release record](../RELEASES.md#310) links the exact build, installed findings and subsequent private publication. At review the branded site showed a holding page and both manifest routes returned 404. Customer activation requires separate approval. Carry the recorded findings and deferrals forward. See #185 for documentation previews, checks and landing revisions.

## Historical starting references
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

| Remaining stages | At foundation checkpoint |
|---|---|
| P1.1 compatibility baseline | See current checkpoint below |
| P1.2–P1.5 implementation/release | NOT STARTED; approved direction only; each issue needs bounded scope and approval |
| Phase 2 | BLOCKED until Phase 1 independent publication verified |

## Current integration · 2026-12-15

[#155 handoff](https://github.com/suraj-singh12/sentri-face-edge/issues/155#issuecomment-7734982555) supersedes the starting references. [#158](https://github.com/suraj-singh12/sentri-face-edge/pull/158) source `802a41f66963c3eefa8f2a3d55a8acd84934302d` landed on dev at `0f9483db5dec6a110aacc54a2522e1348bb0a7aa`, same tree `9f792ceb09594f5edfb2b198d9b94190ee7f7495`. [PR](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49523794854) and [push](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391) passed. [#156 closed](https://github.com/suraj-singh12/sentri-face-edge/issues/156#issuecomment-7734969261). Main and release unchanged. [#150 published](https://github.com/suraj-singh12/sentri-face-edge/issues/150#issuecomment-7732336784) the exact unsigned pilot to both public destinations. Dev still reports 2.0.0. Only the version differs under src, with separate CI, test and governance changes outside it. No version bump authorized.

## Blocking questions / risks
- N39 private Research actual deployment and rights unknown; owner-controlled redacted inventory required before retirement.
- Dormant installation continuity, historical embedding lineage, old backups and safe model replacement need verified cases; no fabricated provenance, no forced migration.
- No actual candidate parity/performance or complete installer content verification in original static audit.
- Product design, material architecture/schema or behavior changes, administrative trust settings, publication and exact merges require their own approvals.
- No new model support or benchmarking in Phase 1.

## Handoff entry (maintain, add dated transitions)
Record date, actor, phase/milestone, approved issue, exact base/head/tree, branch/PR, completed work and findings, tests/CI/artifact hashes with scope, new/superseded decisions, blockers, remaining tasks and **one next concrete action**. Link actual archived evidence. Include the exact owner action if genuinely necessary. A new agent should need neither this chat nor repeated questions about settled matters. Before every merge/PR handoff, update status in the same reviewed change or linked records-only PR; do not forge future commit hashes. After merge, record landed SHA via verified issue comment and next record update.

## 2026-12-15 · P1.1 investigation

[Issue #160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) started on feature/issue-160-parity from dev `0f9483db5dec6a110aacc54a2522e1348bb0a7aa`. Download hashes match #150. Isolate source controls from the installed comparison.

[Actual evidence](EVIDENCE.md#p11-controls) includes 87 passing release-source contract tests, repeatable synthetic arithmetic and tensor transforms, World A/B smoke and two noisy three-block A series. No installed performance limit inferred. The test-only [comparator](../../qa-evidence/phase1/parity.py) has 15 focused tests. Product guidance and root README are unaffected because no user behavior, download or supported interface changes. See [comparison protocol](ROADMAP.md#comparison-protocol).

The original installed-access hold at [framework commit 24b6592](https://github.com/suraj-singh12/sentri-face-edge/commit/24b65923abb3d839e109156edaa16090ebb22666) is superseded by D19. Its [ordinary checks](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49551082820) cover tree `76cfaf348addd3a5624c880794db33348055e338`.

## Partial baseline

2026-12-15 · Owner accepted the [installed return](https://github.com/suraj-singh12/sentri-face-edge/issues/160#issuecomment-7743447267) for targeted P1.2 development. [PR #161](https://github.com/suraj-singh12/sentri-face-edge/pull/161) reconciles the records with the original comparator intact. Follow [#160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) for exact reviewed and landed revisions, checks and archive links. Keep #160 and [#155](https://github.com/suraj-singh12/sentri-face-edge/issues/155) open for [qualification carryover](ROADMAP.md#qualification-carryover). Candidate parity NOT RUN. Release qualification remains blocked.

- Server 2022, original Commercial pilot, real authorized ONNX pair, synthetic QA inputs, administrator, actual linear search despite HNSW request. All 148 installed payload files matched. Across three restored blocks the six images yielded six good faces including a two-face case and a zero-face portrait. Three strong, three unknown. Effective tiers 0.40/0.50/0.60. Exact order, boxes, five landmark pairs, encoded crops, rankings, scores, decisions and 3,072 staged float32 components per block. Zero component and self-relative cosine drift. Norms 0.999999996504756 to 1.0000000036947791. Only the measured stored outputs have this evidence.
- Incomplete reviews rejected. Completion and replay added one journal entry per operation, with one World edge for INCLUDE and zero for EXCLUDE. Original inventory and sealed copy matched at exit. Strict managed recovery-proof comparison **FAIL** in all three primary blocks. Directory identity changed and a different existing backup was selected. Authenticated target and digest checks do not clear that failure.
- 3,250 private cells (3,195 scalar, 26 exact, 29 performance). 3,228 NOT RUN without a candidate. 22 BLOCKED include one exact World v2 nested timestamp and 21 noisy performance cells. The proof failure is separate. [Custody and controls](EVIDENCE.md#installed-custody).
- After landing, scope the first [P1.2 slice](ROADMAP.md#proposed-p12-slices-after-acceptance) in a self-contained issue from verified dev. Obtain its specific approval before implementation.


## P1.2 · Neutral BYOM setup

[#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) consolidates the three approved slices from dev `b0d33b2f7d443f5f8152eca40bcd768d35d72dfa` after #161 landed. The setup choices describe use rights, accept compatible local files independently of their basenames, and support an optional calibration file. A changed selection or failed attempt requires fresh confirmation. Legacy identifiers remain accepted on install requests. The status endpoint limits declaration disclosure by role, and the settings label identifies who declared use. See the issue for exact PR, CI and evidence.

P1.2 uses the bounded #160 controls. Preserve the sealed Windows environment, original recognition inputs and all later comparison gates. Full installed candidate parity remains NOT RUN. The recovery-proof failure, ambiguous embedding lineage, private deployment, installed performance and final distribution qualification remain assigned to their existing milestones.

PR review caught a compatibility case where neutral calibration metadata could make an identical active legacy setup appear new. Omitted calibration now checks the verified active bundle for the exact historical generated format, matching model bytes and declaration. A match reports that the files are already active without changing rollback. Inactive duplicates still offer Check again. Explicitly supplied calibration and changed declarations retain their distinct identity. The focused activation regression reselects the active pair and then rolls back to the actual previous pair.


## P1.3 checkpoint

The owner approved [#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164) and [#165](https://github.com/suraj-singh12/sentri-face-edge/issues/165) for scoped implementation and conditional dev integration. Start from P1.2 landing `8693894654d2e2a77d7d44a349a2c21b54d63b2a`. The P1.3 branch is a locally tested candidate. The milestone awaits essential compatibility evidence before hosted qualification and integration.

The candidate journals model activation intent before publishing, rechecks library compatibility at execution, and reconciles an exact interrupted transition during startup. Damaged previous bundles remain recorded and cannot block a verified active bundle. A populated library refuses differing model bytes and first activation without an existing authority. Direct synthetic entry points refuse active and pending ONNX authorities. This is a transition guard. It cannot establish historical or restored embedding origin.

P1.3 remains open because the existing backup and gallery formats lack verified per-library origin and because the post-restore BYOM path accepted under #150 needs a compatible safe policy for unknown lineage. The controlled Windows evidence returned for #160 lacks the raw private inputs needed here to rerun the narrow proof and timestamp comparisons. Preserve their original failure and blocked records. Local negative and positive checks cover the proposed comparison procedure.

P1.4 implementation follows P1.3 acceptance. The private repository metadata query returned HTTP 404 using the available authorized access. Deployment, rights and dormant/multi-user continuity remain unverified. #155, #160, #164 and #165 stay open. Full installed parity, representative Windows performance and release documentation acceptance remain P1.5 obligations.


### P1.3 lineage clarification

The owner reported no customer deployments or external model-import history.
Historical use, if any, used the existing InsightFace models. The approval
allows persistent exact library identity, evidence-backed binding of known
legacy data and safe preservation of unknown libraries. See [#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164#issuecomment-7761929839)
and the [model identity procedure](../../models/MODELS.md#library-model-identity).

The candidate replaces the provisional pointer-only guard with a library-wide
binding in the protected database. The same portable backup path carries it
through export, import and restore. A mismatched or unknown restored library
retains the data but publishes an empty recognition index. Tests use
synthetic fixtures and explicit evidence-backed binding. Actual historical
libraries require the verified inventory and matching original pipeline.

[#166 review](https://github.com/suraj-singh12/sentri-face-edge/pull/166)
identified a Windows source-CLI boundary, loss of the safety-backup controls
behind Model Setup and a false restriction from erased, vectorless history
rows. The revised candidate uses the installed application’s authorized model
setup gate for binding and safety-backup restore. Erased stubs remain in
history and are excluded from the embedding inventory. The
[superseded qualification](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49738480138)
was cancelled after preliminary checks.
The selected original copy can now be inspected even when a newer pair is
active. The Chromium test recorded its verified lineage, then activated it
using the existing confirmation. Follow [#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164)
for the exact hosted and landed disposition.

Recovery proof comparison rules require an authenticated receipt tied to the
held destination, sealed kit and captured archive digest. World replay pins
the request as-of and requires exact response and calculation-scope linkage
apart from generation time. Local tests exercise both rules. The original
installed failure and blocked comparison remain preserved. The archived
Windows audit notes support the limited conclusion that the proof selected
another existing artifact and all observed nested as-of values matched their
parent. Exact installed candidate replay and noisy timing cases remain in
the controlled P1.5 matrix.

### P1.3 qualified candidate and dev landing

[#166](https://github.com/suraj-singh12/sentri-face-edge/pull/166) passed the
backend matrix, frontend, browser and Commercial acceptance including the
populated installer rehearsal. Source `a6ff788895294633a4455a6bea2a8396e3717eff`,
tested merge `97cadab26519dcc4966d7c441ffca55994dd765f` and dev landing
`cdbb346a8e78cc9005a46b41fac06aec7a04ad48` have the same tree
`f7ceea84dc0cb852445eb17ea607144e9dfe7eed`. All four review threads are
resolved. [Immutable qualification and landing evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/6d9027e6b542139bfef943f47b9e2d6de87dbbab/evidence/phase-1/P1.3/2026-12-16/pr-qualified/README.md).
Follow [#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164)
for the [automatic dev qualification](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49751035903).

### P1.4 Commercial distribution controls

[#165](https://github.com/suraj-singh12/sentri-face-edge/issues/165) starts
from the verified P1.3 dev landing. Current work independently authorizes
Commercial build inputs and checks the actual clean installer inventory in
both directions. Formal assembly binds the authorized inventory to the
exact installer inspection. Both public v3.0.0 manifests match the accepted
SHA-256. Root README already guides readers to the published BYOM installer
and local model setup.

The owner restored private read access and approved disabling the active
private Research workflow as the sole administrative exception. Its disabled
state was verified. The owner reported no customer deployments or known
Research installations requiring a dedicated continuity route. Internal
records, lawful local model copies and the controlled reference environment
retain their custody.

The candidate retires restricted acquisition, bundled first-start import,
dedicated Research packaging and publication, and the private destination
from the live release schema. New installers are model-free BYOM under the
existing Commercial name and AppId. Existing model authority and restore
semantics stay in place. Legacy sibling payloads are left on disk and ignored
at startup. The populated native rehearsal exercises this with an inert
legacy sibling alongside the ordinary data, licensing and firewall checks.

## P1.5 pre-promotion checkpoint · 2026-12-16

[#155](https://github.com/suraj-singh12/sentri-face-edge/issues/155) and
[#160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) remain open.
The qualification start is dev `d6123faa56532c9d4fd705302fc4bdc5e03f9907`,
tree `3e8617e4e918367588c6e642618746a8d9e72b4a`. P1.5 verified the archive,
reconciled P1.0–P1.4, rechecked both v3.0.0 releases, and passed 171 focused
Linux checks with one Windows-only skip. See the [qualification matrix](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/README.md)
and [performance plan](https://github.com/suraj-singh12/sentri-face-edge/blob/d8dbc1ba99b1d54b458fa5d49d935bc538760f3c/evidence/phase-1/P1.5/2026-12-16/performance.md). Candidate Windows parity and
exact-candidate documentation acceptance remain blocked.

The owner selected an unsigned 3.1.0 Commercial BYOM pilot. Physical hardware
acceptance is deferred for this pilot. Controlled Windows VM acceptance
remains mandatory.

## Windows engineering return · 2026-12-16

The original Windows guest was recovered. The one version-only Commercial 3.1.0 checkpoint on d6123fa passed 3,212 value comparisons across three restores. Loaded C++ runtimes differ, so matched parity and all 19 frozen performance gates remain blocked. Of 17 timing diagnostics, 12 crossed a limit. Keep all 13 withheld controls and unmeasured strata open. #168 corrects the unnamed notification close button observed in the installed UI. The correction passed the source browser keyboard regression and requires a corrected installed check. Hold promotion and publication. [Installed results and remaining gates](https://github.com/suraj-singh12/sentri-face-edge/tree/b7f19b812cc5554d25bcfe7b8f03b81181d640b7/evidence/phase-1/P1.5/2026-12-16/windows-engineering)

## Distribution privacy gate (2026-12-17)

The owner designated Suraj Singh as licensor. The first local 3.1.0 checkpoint predates the privacy and accessibility corrections. Its installed EULA, proprietary and third-party notices and uninstaller contain the prior identifier. Keep the original evidence and published pilot intact. Require the [distribution privacy checks](../RELEASE_PROCESS.md#distribution-privacy) on corrected bytes and verify both product and download destinations before approval. Preserve the original [runtime comparison](https://github.com/suraj-singh12/sentri-face-edge/blob/4270120b2b6943a2518021ebab87dab4daf19d33/evidence/phase-1/P1.5/2026-12-16/windows-engineering/runtime-comparison.md) and performance hold.

### P1.5 private installer origin amendment (#160)

The owner designated one private Commercial origin and a branded Worker.
Authorized Git read verified HEAD and v3.0.0 at
`126cd9a7b8565209a0fb5fbe238c36626c356f1b`. Preserve #150 and both
historical asset sets. The [release process](../RELEASE_PROCESS.md#branded-downloads)
defines pinned latest and previous routes. The owner reported authenticated
retrieval and checksum success. Independent route verification, formal
release write preflight and exact installed acceptance remain open. Keep
promotion and manifest publication under separate explicit owner approvals.

## Branded delivery verification · 2026-12-17

The owner confirmed the holding page is intentional. The Worker defaults to checksum verification with its existing read-only GITHUB_TOKEN. Local replay against retained #150 bytes passed. Live verification awaits owner deployment. Production downloads remain disabled. [Worker procedure](../RELEASE_PROCESS.md#branded-downloads)

## Installed follow-up for #160 · 17 December 2026

[Additional controlled results](https://github.com/suraj-singh12/sentri-face-edge/tree/24c3c091d1c5327bd2abe97f2132307fe7584ade/evidence/phase-1/P1.5/2026-12-17/installed) extend the 66b0ea5 installed checkpoint. Twenty role checks and nine calibrated boundaries passed. The original inventory comparison failed on nine expected additions. All existing pending rows matched and the new vectors matched retained results. Active damage stopped startup and exact lab restoration recovered readiness. Keep the historical strict proof failure. All 24 offline route responses matched #150. The product changes in #168 at bb3cf2e passed nine checks, three skipped. The documentation follow-up requires the applicable PR checks. Hold promotion.

## P1.5 corrected checkpoint - 2026-12-17

Hold merge and promotion. On dev 3c5f521, engineering 78ecd63 produced version-only checkpoint b77a18f, tree 69a99cf35e33c32f18c2f20a3b51d5cd13b73e37. Installer SHA-256 95526714a8a98ff2ec46863d5b8af8a60296db3e568a23f63165051ba764990e. Two test aborts before one corrected build, 1,691 backend passes, 253 skips and 263 frontend passes. Installed lifecycle, Safety Copy recovery, privacy, unnamed-button checks and 3,212 deterministic comparisons passed. Subsequent documentation changes require source reconciliation. Track final hosted checks in the evidence branch. [Windows record and measurements](https://github.com/suraj-singh12/sentri-face-edge/tree/a94c3a4046b8b7f054b40d4af57b824bbdf8fad3/evidence/phase-1/P1.5/2026-12-17/corrected)

Hosted run [50077276018](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50077276018) on dc7f80f lost macOS runner allocation. Commercial packaging reached companion download then timed out (WinError 10060), failing the downstream gate. The log omits the individual URL. Local FFmpeg and OpenBLAS responded, GNU FTP timed out twice. Switch the GCC archive URL to the GCC project's release server. Its 76,692,288 bytes match the retained source SHA-256 64f404c1a650f27fc33da242e1f2df54952e3963a49e06e73f6940f3223ac344. This changes source attribution metadata and requires hosted package revalidation. Retain the original engineering checkpoint.

## 18 December 2026 · Narrowed engineering return

The [owner decision](DECISIONS.md#18-december-2026--final-pilot-boundary), [47 dispositions](FINDINGS.md#limited-pilot-disposition--18-december-2026) and [carryover](ROADMAP.md#pilot-carryover) govern #168. [Windows return](https://github.com/suraj-singh12/sentri-face-edge/blob/6f0ba27cd45df5ce7c0ab6274373b78d3cd5c590/evidence/phase-1/P1.5/2026-12-18/README.md) resolves the empty retention anchor versus intended restore. All 5087 private and delta pins rechecked. The activation and deletion messages postdate the installer. Review the rebuilt UI and [operator guide](../PILOT.md) against the formal payload. Record exact reviewed and landed checks on the evidence branch before requesting main approval. #155 and #160 retain release obligations.

## 18 December 2026 · Pilot photo corrections (unreleased)

[Previous landing](https://github.com/suraj-singh12/sentri-face-edge/blob/3fb1415b2d87702d0ed8629696c38277e1873282/evidence/phase-1/P1.5/2026-12-18/landing.md) at 7b1f549 is the base. #179 and #181 supersede the prior promotion recommendation. Reuse unaffected P1.5 evidence. Check the [corrective record](https://github.com/suraj-singh12/sentri-face-edge/tree/evidence/model-neutrality/evidence/phase-1/P1.5/2026-12-18/corrections) for exact checks and revision before owner approval. Repeat the affected workflows on the formal Windows artifact.

## 18 December 2026 · Promotion review corrections (unreleased)

[Promotion review #183](https://github.com/suraj-singh12/sentri-face-edge/pull/183) requires a corrected dev revision before promotion. Retain [photo acceptance at 07c8450](https://github.com/suraj-singh12/sentri-face-edge/blob/96273b2d179ab51355b843fe9412fde59c154418/evidence/phase-1/P1.5/2026-12-18/corrections/accepted.md) and the approved pilot scope. [Model setup](../../models/MODELS.md) now checks each fixed recognizer axis against the inference crop and reports retained files separately from library-compatible rollback. Verify both on the formal payload after exact integration and promotion approval. Keep the [release gates](../RELEASE_PROCESS.md) in force.
