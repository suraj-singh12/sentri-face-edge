# Accepted decisions and architectural invariants

Decision entries distinguish owner-approved strategy from proposals. Initial entries transcribe the owner's campaign direction agreed on 2026-12-15, not blanket authorization for implementation or release. Issue [#155](https://github.com/suraj-singh12/sentri-face-edge/issues/155) records the foundation scope.

| ID | Status | Decision and rationale |
|---|---|---|
| D01 | ACCEPTED | Two independent development phases. Isolate neutralization from new model changes. |
| D02 | SUPERSEDED in part by D13 | Original sequencing waited for v3.0.0 publication before starting development. Final accepted release remains the reference; owner later authorized independent foundation now. |
| D03 | ACCEPTED | Reconcile dev from qualified main. Feature/fix/docs issue branches originate from current dev and target dev. No unrelated main modifications. |
| D04 | ACCEPTED | Phase 1 removes unnecessary supplier association, promotion, acquisition and restricted distribution while supporting existing compatible models as-is. |
| D05 | ACCEPTED | Phase 1 must run as smoothly as v3.0.0: same models, equivalent detection/recognition, data/UX/security and comparable performance. |
| D06 | ACCEPTED | Phase 1 fully qualified, merged to main and independently published before Phase 2 begins; exact merge/release approvals still apply. |
| D07 | ACCEPTED | Phase 2 supports verified commercially permissible models; YuNet and AuraFace v1 initial evaluation candidates; SFace/others may be assessed. No predetermined winners or rights claims. |
| D08 | ACCEPTED | No paid model licensing or training our own models at present. BYOM remains available. |
| D09 | ACCEPTED | Preserve existing models, embeddings, thresholds, calibration/provenance, data, licences, installations, backups and compatibility. No forced replacement, re-embedding or recalibration for neutrality. |
| D10 | ACCEPTED | No unnecessary restricted-model recommendations, names or acquisition directions in shipped software or active guidance; retain required attribution, truthful provenance and historical records. |
| D11 | ACCEPTED | Maintain living repository-based progress, decisions, architecture, findings, evidence links and handoff on dev. Update continuously. |
| D12 | ACCEPTED | Professional development: self-explanatory issues, targeted scope, issue-linked branches, one agent per assignment, efficient CI, tested acceptance, no arbitrary refactors or scope drift. |
| D13 | ACCEPTED · development gate clarified by D19 | Begin foundation independently of ongoing #150, after safe dev sync. Foundation includes records, evidence and reviewed CI routing. No interference with release. Exact accepted v3.0.0 is still required for product parity; no product implementation before baseline and scoped approval. |
| D14 | ACCEPTED | Preserve original findings and every relevant public-safe artifact in independent evidence branch. Verify against the actual findings and evidence, not summaries alone. Never merge evidence into product branches. Keep sensitive material private. |
| D15 | ACCEPTED DIRECTION | Retire restricted acquisition and dedicated Research distribution via controlled transition; actual private deployment, legal rights, dormant users and recovery must be verified before destructive change. Preserve lawful local compatibility. |
| D16 | APPROVED SCOPE · 2026-12-15 | [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156) authorizes ordinary dev CI for N45. Use the existing planner and public Commercial producer, and bound the docs lane to the existing campaign records, AGENTS and the documentation map. Same-repository, same-tree live PR deduplication verifies the event checkout and both parents. Dev landed reuse stays disabled because protection and an approved producer policy are absent. See [investigation](https://github.com/suraj-singh12/sentri-face-edge/blob/b0d118d494cdd520042ca87e89a5ab17782aa254/evidence/phase-1/P1.0b/N45/2026-12-15/investigation.md) and the [CI contract](../RELEASE_PROCESS.md#development-qualification-141). |
| D17 | OWNER · 2026-12-15 | [#155 documentation decision](https://github.com/suraj-singh12/sentri-face-edge/issues/155#issuecomment-7732366107). Update applicable product and engineering guidance with every change. Require a dedicated [candidate documentation gate](WORKFLOW.md#documentation-acceptance) before each release so public claims track shipped behavior. |
| D18 | ENGINEERING · 2026-12-15 | [#160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) pins the published unsigned #150 installer. Dev CI and Linux controls cannot substitute for a licensed Windows reference. Keep per-case results private, reuse existing benchmark and snapshot tooling, and block unmatched lineage or unstable controls. N05–15, N24, N29–30, N40, N46–47 remain obligations. |
| D19 | OWNER · 2026-12-15 | [#160](https://github.com/suraj-singh12/sentri-face-edge/issues/160), [#161](https://github.com/suraj-singh12/sentri-face-edge/pull/161). After the [installed return](https://github.com/suraj-singh12/sentri-face-edge/issues/160#issuecomment-7743447267), the owner accepts partial P1.1 for targeted P1.2 under bounded issue approval. Exact staged controls support development while gaps remain enforceable through [P1.5](ROADMAP.md#qualification-carryover). Supersedes the prior blanket development hold only. No finding closure, candidate acceptance, release or Phase 2 authority. |
| D20 | OWNER · 2026-12-15 | [Resource efficiency](WORKFLOW.md#resource-efficiency) is permanent. Preserve and reuse valid evidence, document technical need before repeats, and retain D16 routing. |

### P1.2 implementation decision

[#162](https://github.com/suraj-singh12/sentri-face-edge/issues/162) uses the existing three legal bases. Historical request IDs remain input aliases only. New built-in calibration binds the recognizer digest with the same numerical tiers. Stored calibration, terms and activation authority retain their existing readers. Administrators see declaration fields used by System details. Viewers and technicians receive the restriction without the declaration details. Support includes the basis and terms version. This is a targeted P1.2 change under D19.

## Architectural constraints
These are campaign constraints, not a new competing architecture specification. Read the canonical [domain model](../DOMAIN_MODEL.md), [architecture](../ARCHITECTURE_STATE.md), [design](../UI_UX_DESIGN.md) and AGENTS. Update canonical docs only when an approved implementation changes the actual contract.

- Existing ONNX runtime supports SCRFD-compatible detection and ArcFace-style normalized 512-dimensional embeddings. Preserve existing model contracts, preprocessing/color order, letterbox/decoding, alignment, normalization, scoring, indexes, thresholds, quality and downstream review semantics in Phase 1. Architecture-family names can remain where needed for interoperability; do not confuse architecture support with weight distribution.
- Stored samples and recognition proposals are not identity authority. Preserve operator finalization, identity/evidence/graph authority, transaction and journal invariants, all role and offline checks.
- Existing immutable model bundles bind raw component bytes and fingerprint; calibration and usage declarations have versioned readers, hashes and legal provenance. Preserve legacy identifiers where required (original N05); do not rewrite historical bytes to remove a name. New selections must be neutral and truthful.
- Model activation, previous-pointer, receipts, retries, backup and restore have distinct authorities. Preserve installed data root, AppId, key custody, SFE3 licence semantics, firewall, media/database integrity. No License Manager change.
- Same dimensionality is not proof of same embedding space. N10/N11/N46 are compatibility risks to investigate, not a requirement to replace all vectors. Preserve same-model use; no unsafe comparisons or guessed historical lineage. Any materially new migration/rebuild/generation scheme needs explicit approval before applicable Phase 2 existing-library trials.
- Distribution target is universal BYOM, possible independently authorized data-only permissible payload later. Preserve exact artifacts, provenance, release approval, dual-public verification, third-party notices and LGPL obligations.

## Open decisions (not approved)
| ID | Decision required |
|---|---|
| O01 | Future admin-controlled dev reuse, if needed. Review effective protections and check provenance, owner-only merge authority, exact producer and artifact lineage, and the approved Windows environment before enabling it. See D16 and #146. |
| O02 | D18 and D19 fix the reference and partial scope. Resolve unmatched strata, failed proof and unstable cells and freeze admissible limits before evaluating affected candidate cases. |
| O03 | Private deployment withdrawal, dormant/multi-user installation path, rights and lawful retained evidence. |
| O04 | Minimum neutral UI wording, custom calibration behavior, declaration visibility and confirmation scope, legacy-client transition. |
| O05 | Smallest compatibility protection for model admission/replacement/unknown lineage and restores; no guessed provenance or forced migration. |
| O06 | Positive input authorization, cache and actual artifact checks; preserve release controls. |
| O07 | Phase 1 version and exact publication authorization. |
| O08 | Phase 2 candidate rights, technical adapters, dataset rights, reproducible acceptance thresholds, final model choice and optional pack distribution. |

Append decisions with date, source/issue/PR, approver, scope, rationale, alternatives, affected finding IDs and evidence. Mark superseded decisions rather than deleting them. Routine engineering within approved issue scope is autonomous; materially new behavior, design, schema, architecture, rights, settings, release or scope decisions are not implied.


### P1.3 and P1.4 execution boundary

The owner authorized [P1.3](https://github.com/suraj-singh12/sentri-face-edge/issues/164) and [P1.4](https://github.com/suraj-singh12/sentri-face-edge/issues/165) scoped implementation and conditional integration. P1.4 follows P1.3 qualification. No unverified lineage may authorize comparisons. A persistent scheme that binds a populated legacy or restored gallery to a model requires authenticated evidence or a reviewed operator workflow for unknown origin. Continue to apply D15 to withdrawal and N39. No release or external retirement authority was granted.


### P1.3 library identity

Owner clarification allows a single binding per library, recorded in the
existing encrypted settings table. Use the exact detector and recognizer
hashes and a versioned processing contract. A retained active pointer, a
family name, and vector shape alone supply no lineage. An offline authorized
administrator can record verified legacy lineage if the exact model identity
and private vector inventory match independently retained evidence. Restore
preserves that binding and excludes incompatible or unknown data from
recognition. Calibration and licence declarations stay separate. No data
migration or re-embedding.

Use the existing local, administrator-authorized Model Setup gate on installed
Windows. It keeps the existing verified backup and typed restore path
available while recognition is paused. Source inspection remains available
where the offline policy already permits it. Exclude erased, vectorless
history stubs from the inventory. Retain archived, soft-deleted, proof-only
and staged embeddings under the same binding.

### P1.4 Commercial payload and continuity

The accepted public v3.0.0 manifest establishes the separately reviewed
Commercial runtime path set and selected locked library and CA bytes.
Authorize tracked UI files by source identity and legal files by the external
compliance manifest. Require the same bytes at a clean install, allowing only
the checked-in installer additions and Inno uninstaller files. Preserve
historical manifest verification and the exact Commercial checkpoint.

Read-only verification identified the live private workflow and no qualified
private distribution in the visible history. The owner approved disabling
that workflow while preserving its repository, runs, artifacts and records.
No known Research installation requires a dedicated route. Retire source and
release entry points, keep original permission and legal records, and leave
existing sibling payloads unchanged. Lawfully held files can enter through
the same verified BYOM setup as other local files. Keep the controlled Windows
reference sealed. [#165](https://github.com/suraj-singh12/sentri-face-edge/issues/165).

## Phase 2.0–2.3 isolated development

The owner authorized a separate source candidate while P1.5 remains active. Base the branch on the landed embedding-space protections in dev. Use exact weight digests, the existing model authority and an evaluation-only calibration, with documented biometric-use authorization before real-photo evaluation. [Decision context and implementation](PHASE2.md) · [#177](https://github.com/suraj-singh12/sentri-face-edge/issues/177)

## #177 · Experimental choice pending owner acceptance

Choose [conservative review](PHASE2.md#mapir-pose-study) for the next isolated trial. Conservative tied Balanced at 44/65 known suggestions and retained more separation from the hardest observed negative. Sensitive admitted an unknown. The 0.80 detector experiment requires fresh validation and its own space. Hold commercial adoption.

## #197 and #198 · 20 December 2026

[Research recommendation](VALIDATION.md) pending owner acceptance. Qualify .80 independently with the same conservative cuts. Keep .21 evaluator-only and require explicit operator confirmation. No threshold, UI or release decision inferred.

## #197 and #198 · Independent study checkpoint

[Recommendation A](INDEPENDENT.md) keeps .80 as an independent research arm. No new data support changing review policy, commercial status or production settings. Owner acceptance remains open.

## Phase 2 qualification follow-up · 21 December 2026

Research recommendation **A · continue independent qualification**, pending owner acceptance. Not a pilot or adoption decision. Keep 0.90 and 0.80 as research arms, the 0.21 gap evaluator-only, the GOOD-only protocol rule and mandatory confirmation. Quarantine PICS G=77 unknown results until the custodian reviews the labels. No threshold, quality gate, UI or product change.

## Phase 2 Mac preflight · 26 December 2026

[Mac preflight and condition bounds](INDEPENDENT.md#i9--mac-preflight-and-condition-bounds) · Recommendation A remains provisional. No profile, threshold, human confirmation, product, commercial or redistribution change. Do not treat a new diagnostic lock as proof of independence.

## Mac lab and Check score bands · 26 December 2026

[I10](INDEPENDENT.md#i10--mac-lab-and-check-score-bands) · A · Continue independent qualification. Retain all thresholds, evaluator-only margin and mandatory confirmation pending owner review. No pilot, redistribution or release.

## Phase 2 hosted qualification · 26 December 2026

[I11 handoff](INDEPENDENT.md#i11--hosted-qualification-handoff) · A · Continue independent qualification. Keep the score tiers, detector arms, evaluator-only gap and human confirmation. No synthetic pass authorizes adoption or redistribution.
