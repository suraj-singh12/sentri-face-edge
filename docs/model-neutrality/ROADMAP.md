# Campaign roadmap and acceptance gates

Owner direction: independently release Phase 1 before commencing Phase 2. Foundation may proceed while #150 finishes. Milestone boundaries below are proposed execution organization, not blanket code/merge/publish approval. Confirm actual finding disposition from [FINDINGS](FINDINGS.md) and original report for each issue.

| Milestone | Scope and prerequisites | Completion evidence |
|---|---|---|
| P1.0a — Development governance | #155; fast-forward dev, evidence archive, living records, agent mandate | Exact docs-only review, original bytes/index, all 47 IDs, owner-approved merge; no product/release changes |
| P1.0b — CI for dev | [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156) after [#157](https://github.com/suraj-singh12/sentri-face-edge/pull/157); N45 | Focused planner/routing/trust tests and applicable hosted proof. Follow #156 for exact acceptance and evidence. Dev uses fresh qualification for applicable landed changes. |
| P1.1 — Compatibility baseline | #150 exact accepted and published reference; align source/version-only delta; authorized isolated fixtures | Baseline hardware, models/hashes, vector/calibration/usage/authority, UI/operator workflows, performance, backup and upgrade evidence; agree measurable criteria before tests |
| P1.2 — Neutral application | P1.1 and approved issue scopes; N01–06, N16–20, N31, N36, N42 as applicable | Neutral onboarding, local input validation/rights declarations, CLI/UI/docs/assets; legacy readers, design and existing models preserved |
| P1.3 — Lifecycle correctness | P1.1; N09–11, N13, N18, N42–44, N46–47 as applicable | Reproduce each defect before change; preserve authority, avoid unsafe model comparisons; targeted tests and migration decision if needed; no new model adapters |
| P1.4 — Neutral distribution | P1.1, approved live private retirement/continuity and rights review; N21–29, N32–35, N37–39 | Withdraw acquisition and dedicated restricted distribution safely, maintain legacy upgrade paths, independent positive input policy, artifact inspection, compliance |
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
No product implementation until P1.1 baseline and individually approved issues; foundation exception D13 is limited. No Phase 2 implementation before actual Phase 1 release closure. Do not choose a version, publish or modify main without explicit applicable owner authorization. Follow [WORKFLOW](WORKFLOW.md) and [EVIDENCE](EVIDENCE.md); retain exact qualified bytes and approved release mechanisms.
