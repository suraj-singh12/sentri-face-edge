# Campaign roadmap and acceptance gates

Owner direction: independently release Phase 1 before commencing Phase 2. The #150 unsigned pilot is published. Both phases require [documentation acceptance](WORKFLOW.md#documentation-acceptance) before release. Milestone boundaries below are proposed execution organization, not blanket code/merge/publish approval. Confirm actual finding disposition from [FINDINGS](FINDINGS.md) and original report for each issue.

| Milestone | Scope and prerequisites | Completion evidence |
|---|---|---|
| P1.0a — Development governance | #155; fast-forward dev, evidence archive, living records, agent mandate | Exact docs-only review, original bytes/index, all 47 IDs, owner-approved merge; no product/release changes |
| P1.0b — CI for dev | [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156) after [#157](https://github.com/suraj-singh12/sentri-face-edge/pull/157); N45 | Focused planner/routing/trust tests and applicable hosted proof. Follow #156 for exact acceptance and evidence. Dev uses fresh qualification for applicable landed changes. |
| P1.1 — Compatibility baseline | #150 exact accepted and published reference; record version and governance/CI delta without changing dev; authorized isolated fixtures | Baseline hardware, models/hashes, vector/calibration/usage/authority, UI/operator workflows, performance, backup and upgrade evidence; agree measurable criteria before tests |
| P1.2 — Neutral application | [#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) under D19; N01–06, N16–20, N31, N36, N42 as applicable | Neutral onboarding, local input validation/rights declarations, CLI/UI/docs/assets; legacy readers, design and existing models preserved |
| P1.3 — Lifecycle correctness | [#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164); P1.1; N09–11, N13, N18, N42–44, N46–47 as applicable | Reproduce each defect before change; preserve authority, avoid unsafe model comparisons; targeted tests and migration decision if needed; no new model adapters |
| P1.4 — Neutral distribution | [#165](https://github.com/suraj-singh12/sentri-face-edge/issues/165) from the verified P1.3 landing, N21–29, N32–35, N37–39 | Qualify independent Commercial payload controls first. Verify private deployment, retention rights and legacy continuity before withdrawing restricted production or changing dedicated routing. |
| P1.5 — Integrated qualification and production release | All Phase 1 obligations resolved, preserved or explicitly deferred with no unaccepted blocking risk | Exact candidate compared against v3.0.0; actual installed application, upgrade/backup/recovery/activation/role/offline/performance gates; owner approval, dev-to-main promotion, exact release artifacts and dual-public verification |
| P2.1 — Candidate feasibility and rights | Phase 1 published; N41 | Authorized precise candidate revision/license/weight rights and technical contracts; no unverified use/redistribution |
| P2.2 — Isolated adapters | P2.1 approved | Separate detector/recognizer compatibility; existing implementation unchanged where possible |
| P2.3 — Benchmark protocol and data authority | P2.1; independently reviewed permission and privacy | Consented or appropriately licensed evaluation material, segregated calibration/test, reproducible methodology and predefined thresholds; no public biometric data |
| P2.4 — Controlled benchmark | P2.2–3 | Evidence-based comparison on equivalent hardware and authorized data; report uncertainty and limitations |
| P2.5 — Model choice and replacement safety | P2.4; explicit owner decision | Verified rights, supported interfaces, safe embedding-space/backup behavior; no cross-space mixing or involuntary re-embedding |
| P2.6 — Integrated qualification | P2.5 | New model support and existing-model regressions, installed release qualification |
| P2.7 — Optional permissible payload | Separate owner and redistribution approval | Exact data-only authorization, packaging/provenance/contents and release verification |

## Phase 1 mandatory parity
With identical authorized model files and inputs, require equivalent detection/coordinates, recognition and scores within pre-agreed justified tolerance, unchanged stored vectors and historical metadata, functional calibration/usage/bundle/rollback, same supported workflows, responsive UI consistent with accepted design, no material latency or RAM regression, role/offline checks, licence continuity, populated upgrade/repair/downgrade and backward-compatible backup restore. Preserve Windows installer identity and data/key custody. Test failure/interruption cases and compare actual running applications. Record specific device, OS, model hashes, corpus custody, commands, sample counts, numerical tolerances and outcomes before signoff. No forced data migration or new recognition algorithm during Phase 1.

## Phase boundaries
D19 satisfies the development prerequisite for targeted P1.2 only. Each implementation needs an individually approved issue. No Phase 2 implementation before actual Phase 1 release closure. Do not choose a version, publish or modify main without explicit applicable owner authorization. Follow [WORKFLOW](WORKFLOW.md) and [EVIDENCE](EVIDENCE.md); retain exact qualified bytes and approved release mechanisms.

## Comparison protocol

[P1.1 #160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) · [measurements and original records](EVIDENCE.md#p11-controls) · [release process](../RELEASE_PROCESS.md). Freeze each control **before** seeing candidate output. Run one comparison per case, pair, index, environment, role, scale, stage and metric. Maintain an enumerated case ledger in controlled storage. A single passing cell never qualifies the matrix.

### Evidence inventory

| Class | Scope and boundary |
|---|---|
| Direct reuse | [Formal qualification](https://github.com/suraj-singh12/sentri-face-edge/issues/150#issuecomment-7725829532), approved manifest and [publication](https://github.com/suraj-singh12/sentri-face-edge/issues/150#issuecomment-7732336784). Exact Commercial pilot only. #160 checked both 12-asset listings and downloaded source installer, manifest, provenance and dependencies. #150 verified all 24 downloads. |
| Bounded reuse | [#150 acceptance](https://github.com/suraj-singh12/sentri-face-edge/issues/150#issuecomment-7731768718). Hosted clean setup, pre-activation repair, reinstall, uninstall preservation and downgrade refusal. Server 2022 VM upgraded from installed 2.0.0 candidate preserving 37 files, verified 148 payload hashes across repair, expired denial and evaluation persistence, 29 operator files and person/Event/bundle retained, loopback/Host/Origin/firewall, isolated exFAT recovery including wrong-code/damage rejection, four JPEG hashes and one face/match after BYOM reselection. Credit these cases once. No per-stage distributions or general lineage proof. |
| Additional measurement | Matched licensed installed controls, full authority and populated snapshots, per-pair outputs, accessibility and performance below. Linux source tests and [World](../p10/P10_WORLD_ACCEPTANCE.md) diagnose code paths. [#127](../../qa-evidence/issue-127-d3d4-acceptance/REPORT.md) supplies workload definitions and targets on earlier synthetic builds. Neither measures this Windows binary. |
| Insufficient | Unsigned pilot, physical validation waived. No production signing, issuer audit, private deployment/rights, dormant continuity, exhaustive payload or real-model parity inference. The builder's pending model sessions and later VM check have different scopes. |

### Qualification carryover

[Partial acceptance](STATUS.md#partial-baseline) preserves the entire case ledger and decision rules below. Track gaps in [#160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) and [#155](https://github.com/suraj-singh12/sentri-face-edge/issues/155). Link evidence for each affected contract in its implementation issue. P1.5 owns final integrated verification of every row.

| Stage | Outstanding work |
|---|---|
| P1.2 | N01–08, N15–20, N31, N36, N42, N44. Preserve onboarding, legacy/default readers, terms, import and selection, calibration and generated assets. Cover administrator, viewer and technical roles, UI states, keyboard, accessibility and responsive design. Preserve measured recognition controls across changes. |
| P1.3 | N09–14, N18, N42–44, N46–47. Prove lineage, pending/retired/restorable data, conflict and reference handling, prepare, expiry, interruption, receipt, damage and rollback. Resolve strict recovery-proof FAIL with identity-preserving restore or a reviewed proof rule checking authenticity and linkage. Retain original failure. Verify CLI calibration, raw tensors, alignment, poor quality, geometry, threshold boundaries, ties, HNSW and fallback separately. Check World v2 nested as-of linkage (135/135 matched top level) under a predeclared projection and preserve the blocked exact control. |
| P1.4 | N21–30, N32–40. Verify private deployment and rights, dormant/multi-user continuity, locked keys, upgrades, installer content, compliance, rollback, licence and backup compatibility before withdrawal. Keep historical records and #150 limits. |
| P1.5 | Resolve all preceding gaps on the exact candidate. Complete the populated workflow, grouping, note/merge/correction/deletion, contention, media, lifecycle, recovery, role, security and offline/egress matrix. Require matched full boot and warm starts, installed UI paint, scale galleries, sparse/dense World, sentinel checks and admissible bounds for all required cells. Pre-register targeted noise resolution on reserved matched hardware. Verify documentation, release approvals, artifact identity and publication under the existing gates. |

### Freeze the reference

Use [published Commercial x64](https://github.com/suraj-singh12/sentri-face-edge/releases/tag/v3.0.0) from `461759dbd62420e599a00ce7f2e028488594ec3f`. Check Get-FileHash -Algorithm SHA256 on installer, release-manifest.json and installed SentriFaceEdge.exe against the respective [pins](../../qa-evidence/phase1/parity.py) and verify clean source, provenance and inventory. Installer `6d6a172f3cb424419f6a73de71f6d9a255097c0e93e0d766c2322c1a8cd9c687`, manifest `c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b`, standalone app from provenance `704419a7e20118eb5b2f3bf320b74a8bb8960c1dd529563caa2bedce42098480`. Confirm the installed file independently. Builder Python 3.12.10, inventory NumPy 1.26.4, ORT 1.28.0, OpenCV headless 4.11.0.86, sqlcipher3 0.6.2. Record the actual loaded runtime separately.

1. Use a disposable authorized offline Windows x64 guest. Prefer the accepted Server 2022 pilot snapshot. Preserve machine/user and key custody within licence terms. Restore serially from the identical sealed pre-transition image. Never clone an entitlement across devices, reset evaluation clocks or use operational data. For upgrade, compare the untouched populated pilot with a separately restored copy upgraded to the candidate. For clean install use the same clean image. Preserve %LOCALAPPDATA%\SentriFace, machine root, registry/AppId, account and path policy. Keep source tooling in an isolated interpreter and source runs under separate development roots. No dev writes to installed data.
2. Freeze a private environment manifest per stratum. Record guest build and patches, host CPU and features, vCPU/affinity, RAM, storage, GPU/provider, power plan, background load, firewall, display/scale, browser, runtime versions, dependency file hashes, locale, time zone, profile, input dimensions, thread counts, seeds, index/version/parameters and gallery order. Use Get-ComputerInfo, Get-CimInstance Win32_Processor and Get-FileHash locally. Match these exactly. Hold dependency or hardware changes for separately qualified reference runs.
3. Inventory **existing authorized** detector and recognizer files, SHA-256, rights scope/expiry, bundle quartet, fingerprint/versions, active and previous pointers, signed preparation facts, receipts, calibration and usage bytes, terms and effective tiers. Record dataset origin, consent/permitted use and retention, ordered file hashes, geometry, expected outcomes, gallery split and model lineage. No acquisition or new pair selection. Unknown origin blocks cross-space use. Keep synthetic, real and pending fixtures segregated.
4. Freeze snapshot ID, licence status, authorized key identity, root map, schema, counts, media hashes, logical rows and review state. With the app stopped use [capture](../../scripts/capture_installation_state.py) on authorized copies under the same user and [compare](../../scripts/compare_installation_snapshots.py) before/after. Keep outputs private. Run from a separate checkout with src on PYTHONPATH and private output outside data roots.

```powershell
python scripts/capture_installation_state.py --data-dir "$Root" --output "$Private/before.json"
# Repeat capture after the controlled transition with output after.json
python scripts/compare_installation_snapshots.py "$Private/before.json" "$Private/after.json" --report "$Private/diff.json"
```

Inspect additions, schema, root and key continuity independently. Explain allowed login bookkeeping only. Include uploads and staging separately because capture excludes them. Compare logical plaintext by stable identity, never encrypted DB container equality. Preserve original backups. Use the [existing lifecycle script](../../scripts/rehearse_windows_installer_lifecycle.ps1) only for its unlicensed disposable cases, never against this populated image.

### Required case ledger

| Gate | Measurements and hard requirements |
|---|---|
| N05–08, N15–18, N42, N44, N47 | Legacy/default and validation readers, declaration bases/terms, fingerprint versus duplicate identity, flat adoption with/without active pair, misleading and renamed files, stale selection, cancel/retry, admin versus viewer and technical roles. Compare effective runtime calibration, including custom tiers, against hash-bound files independently of CLI profile. Default possible/likely/strong 0.40/0.50/0.60. Wrong hashes, stale consent and unauthorized changes must fail safely. |
| N09–13, N46 | Prepare, expiry, conflict, retry, rollback, restart and interruption before/after pointer, swap and receipt. Damage previous only and each component, including equal-size changes. Require exact previous and active authority, idempotent receipts or safe refusal. Trace pending, recoverable, restored and post-rollback samples. Zero comparisons across incompatible or unknown spaces, including synthetic/real. Use inert doubles for negative paths. Dimension alone proves nothing. Record unsafe reference behavior as a defect, never an oracle. |
| N12–14 | Every authorized supported pair on fixed small/large, edge, multi/zero-face, low quality, landmark and box-fallback cases. Compare ordered counts, decoded boxes, landmarks, tensors, crops, all 512 normalized components, norm, cosine drift, scores, ranked IDs and ties. Compare linear, supported HNSW and fallback independently. Test immediately below, at and above each effective tier and downstream grouping/duplicate cutoff. Zero changes to eligibility, top matches, decisions or quality handling. |
| Data and workflows | Exact preexisting BLOBs and provenance including proof, staged, retired and restorable rows. Compare People, observations, Events, participant decisions, media closure, journals, merge/corrections, deletion, notes, independent relationship evidence and rebuilt World. Exercise enrollment, references/conflicts, Review resume/finalize, grouping, search, filters, picker and backup contention. No proposal writes before finalization. |
| Security and design | Test role denials, session, support redaction, offline operation, loopback, firewall, Host/Origin, encrypted custody and zero unexpected egress. Check [approved design](../UI_UX_DESIGN.md) in running builds including 390/620/1440 widths, keyboard, focus return, accessible names, errors, contrast and zoom. No lost actions or unauthorized exposure. |
| N11, N24, N28–30, N39–40 | Populated upgrade, cancellation, repair, downgrade refusal, uninstall/reinstall, locked key, multiple/dormant users and recovery. Compare licence validity, expiry, tamper and device rejection, identity, roots, firewall and authority. Test supported legacy local and portable backups, wrong key, damage, interruption, media closure and absent/different/unknown pair. Require safe refusal where unsupported. Hold rights-dependent transitions. Recheck candidate payload, notices and publication controls independently. |

### Measurement and decision rules

- Use three independent restored blocks on each build. Run every deterministic case once per block. Exact bytes and stable fields have zero tolerance. Separate generated timestamps and operation IDs from deterministic comparisons, verify their authenticity, consistency and linkage separately. Reject nonfinite, zero-norm or wrong-shaped output. For identical deterministic CPU stacks require zero observed scalar drift across controls, zero candidate absolute and relative difference and zero directional change (identical vectors, compare computed cosine to control self-cosine). Linux arithmetic repeated exactly. Windows repetition is demonstrated only for the [recorded subset](STATUS.md#partial-baseline). Unmeasured strata remain BLOCKED. If unstable, stop. Before candidate exposure, isolate causes or separately pre-register per-stage absolute, relative and cosine bounds from additional matched control distributions and precision contracts. Never compare different stacks with a guessed epsilon.
- Time with a monotonic high-resolution clock, one action at a time. Cold means restored boot with a fresh process and no prior app launch for each sample. Warm start means relaunch after clean exit on the same boot. Measure process start to interactive sign-in and authenticated library readiness separately. After five discarded warm-ups per warm workload collect 40 observations per block, 120 per metric per build. Cold runs have no warm-up. Preserve order, raw samples, timeouts, errors, maxima and cache state. Never trim or replace failures. Repeat reference sentinel checks alongside candidates to detect host drift without recalibrating limits.
- Measure detector and encoder stage ms separately, fixed batch completed images/s, search to ranked response, People API and visible cards, Review, picker and World interaction to usable paint. Measure process-tree private bytes peak (100 ms polling over the workload, same collector) and steady median (round up to whole bytes) over 60 idle seconds after settling, one value each per trial. Use [#127 workloads](../../qa-evidence/issue-127-d3d4-acceptance/REPRODUCE.md) at 250/1k, stress 5k/10k, [World A/B](../../scripts/benchmark_world_v2.py) sparse/dense and cursor checks separately. Source CLI benchmark totals and simulated browser results are diagnostic only. Where installed stage telemetry is unavailable retain BLOCKED and obtain approved instrumentation or equivalent controlled traces.
- Report block median and nearest-rank p95 (p05 for throughput). For each statistic independently freeze the median of the three reference statistics plus their observed range for latency and memory, minus range for throughput. One full observed range accommodates repeat variation. Block ranges above 10% of center as too noisy to resolve a tenth-scale regression. This resolution ceiling is an engineering stop rule, never a default allowance. Every candidate block must meet both bounds. Also enforce #127 p95 API/cards ceilings 500/750 ms at 250 and 1200/1500 ms at 1k. No pooling across cases or scales. Admit [provisional controls](EVIDENCE.md#installed-custody) only after matching context and sentinel verification. Unstable cells have no admissible limits.
- **PASS** requires complete matched evidence, all absolute invariants and per-cell limits satisfied. **FAIL** for any observed violation, timeout or unexplained change. **BLOCKED** for missing authority, incomplete/invalid inputs, noisy controls or insufficient observability. **NOT RUN** for planned unexecuted cases. Preserve failures even with other blockers. Record separately approved corrections with issue, old/new expectation, exact evidence and regression test. Do not relax other gates or silently accept known defects.

### Offline comparison and report

Use [parity.py](../../qa-evidence/phase1/parity.py) with private UTF-8 JSON files. See [executable test examples](../../tests/test_phase1_parity.py). It checks a single measured cell and cannot attest permission, evidence completeness or build identity by itself.

- Root keys are build, context, metric and blocks. Build is exactly the four fields in REFERENCE (lowercase full Git source and three SHA-256 values). Independently derive expected.json from reviewed candidate provenance and verified bytes. Never copy it from measured output. The tool requires all four identities to change for distinct release builds. Same-binary checks belong to control collection.
- Context contains lowercase SHA-256 commitments named environment, authorization, detector, recognizer, bundle, calibration, usage, snapshot, corpus and case. Hash exact files or frozen private manifests above. Case binds ordered inputs, purpose, scenario, units, stage, coordinate, role, backend and protocol version. For explicitly absent inputs hash a reviewed absence record with reason. Never encode missing required evidence as absence. Compare identical contexts only.
- Blocks contains three ordered values. Use exact for SHA-256 of stable outcome bytes, scalar for a single finite numeric coordinate, or three arrays of 40 positive numbers (integer for bytes) for ms, bytes, per_second, api250, cards250, api1000 or cards1000 (API/cards in ms). Record failures separately even if collection stops. Preserve raw bytes and digest of every input, tool revision and output in the case ledger.

```powershell
python qa-evidence/phase1/parity.py control.json
python qa-evidence/phase1/parity.py control.json --pin $FrozenControlSHA256 --candidate measured.json --expected expected.json
```

First call reports limits and control_sha256 with NOT RUN for the candidate (exit 3), or BLOCKED (2). Freeze pin, protocol and tool hash independently before candidate collection. Second call emits indented JSON with PASS (0), FAIL (1) or BLOCKED (2). For each case record build pair, context reference, counts, baseline and candidate statistics, limits, failing blocks, invariant checks, observed differences, disposition, reviewer, evidence and next action. Investigate the first diverging stage against raw traces, verify context and replay both sides from sealed state. Publish only sanitized summaries under [evidence policy](EVIDENCE.md).

### Proposed P1.2 slices after acceptance

First review N01–04, N16 and N42 together for file choice, confirmation and truthful calibration with N05–08 and N12–15 frozen. Then group N03, N17–19 and N31 for status, role review, UI, generated assets and guidance. Carry N20 and N36 through local setup compatibility and regression fixtures. Coordinate N18/N42 with P1.3 where authority changes require a distinct decision. Each slice needs its own approval. No implementation authorized here.

## Active Phase 2.0–2.3 scope

The owner authorized isolated acquisition, integration, benchmarking and calibration under [#177](https://github.com/suraj-singh12/sentri-face-edge/issues/177) while the Phase 1 pilot is open. The [candidate record](PHASE2.md) carries forward direct publisher evidence, held-out photographic evaluation, matched baseline access and Mac owner acceptance. Installer work, migration, integration and subsequent phases require a separate owner decision.

## #177 · Next qualification gate

The [paired pose study](PHASE2.md#mapir-pose-study) leaves P2.2 and P2.3 qualification open. Validate frozen cuts on fresh multi-session identities at representative gallery sizes, challenge incorrect prompts, confirm owner error budgets, address Windows path depth and complete Mac and rights review before any adoption decision.

## #197 and #198 · 20 December 2026

[Next controlled comparison](VALIDATION.md) requires independently labelled longitudinal subjects, larger galleries, verified hard negatives, real groups, approved error budgets and authorized bundles. Keep the same reported splits and do not refit on final scores.

## #197 and #198 · Independent study checkpoint

Use [the registered trial](INDEPENDENT.md) once a custodian clears #211 and the responsible operator resolves #212 for baseline scoring. Record actual splits and private freeze before any inference.

## Phase 2 qualification follow-up · 21 December 2026

Next, on the Windows host with the private inputs, one diagnostic funnel replay per cohort under a new lock, labelled exploratory. Then verified PICS boxes, custodian review of the Aberdeen labels and first-party authority in #211, the #212 bundle, #220 on Windows for #199, and Mac acceptance for #200. Owner targets remain proposed.

## Phase 2 Mac preflight · 26 December 2026

[Mac preflight and condition bounds](INDEPENDENT.md#i9--mac-preflight-and-condition-bounds) · First verify enforceable native isolation and the group regression cases. Then perform #200 with disposable credentials and library, and independently obtain custodian review for #211. Maintain #212 as a separate prerequisite for the paired comparison.

## Mac lab and Check score bands · 26 December 2026

[I10](INDEPENDENT.md#i10--mac-lab-and-check-score-bands) · After enforceable Mac isolation, run the I9 tests and owner workflow. Include weak secondary browsing in #198. Verify the Phase 2 Windows matrix separately after the #227 product correction.

## Phase 2 hosted qualification · 26 December 2026

[I11 handoff](INDEPENDENT.md#i11--hosted-qualification-handoff) · Prioritize custody and label checks, historical-only diagnostics, prospective approval and physical owner verification. Retain model-backed Windows verification as separate from the synthetic legacy-process check.
