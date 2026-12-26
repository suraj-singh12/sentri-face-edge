# SentriFace Edge documentation map

| Start here | Guides |
| --- | --- |
| Windows pilot | [Release index](RELEASES.md), [installation and recovery](PILOT.md), [licensing](LICENSING.md) and [local model setup](../models/MODELS.md) |
| Operators | [Features by tab](FEATURES_BY_TAB.md), [privacy](../PRIVACY.md) and [security reporting](../SECURITY.md#reporting-a-vulnerability) |
| Developers | [Source setup](DEVELOPMENT_MODE.md), [Civilian and Defence development profiles](DEVELOPMENT_MODE.md#civilian-and-defence-development-profiles), [build and test](DEVELOPMENT_MODE.md#build-and-test), [architecture](ARCHITECTURE_STATE.md) and [contributor rules](../AGENTS.md) |
| Maintainers | [Release process](RELEASE_PROCESS.md), [changelog](../CHANGELOG.md) and [engineering records](#engineering-records) |

## Engineering records

The historical execution logs preserve the checkpoints for [M8](historical/M8-EXECUTION-STATE.md), [finishing](historical/FINISHING-EXECUTION-STATE.md), [follow-up](historical/FOLLOWUP-EXECUTION-STATE.md), [Pass 1](historical/PASS1-EXECUTION-STATE.md) and [final corrections](historical/FINAL-CORRECTIONS-STATE.md). Use the [handoff](AGENT_HANDOFF.md) and [campaign status](model-neutrality/STATUS.md) to resume work.

## Active development campaign (2026-12-15)

[CI efficiency and reliability](ci-efficiency/README.md) tracks development qualification routing, platform coverage and evidence.

[Standalone desktop](desktop/README.md) records the opt-in, unreleased Electron host (#236): launch and rollback, security boundary, draft checkpoints, acceptance evidence and remaining W3/W4 qualification. [Desktop packaging](desktop/PACKAGING.md) covers the unsigned experimental Windows installers for Edge and Edge Flex, their qualification, the owner-side build and the redistribution inventory. Desktop work integrates on `integration/standalone-desktop`.

For model-neutrality Phase 1 and permissible-model Phase 2, start with the [living development record](model-neutrality/README.md). It is mandatory for campaign agents: verified state, accepted decisions, findings, roadmap, engineering workflow and original evidence. The integration branch for this campaign is dev. Keep the canonical product documents below and GitHub Issues authoritative for actual contracts and approved work. Older dated checkpoints below are historical; do not infer present release status from them.

Every applicable implementation PR must update the root README where relevant and all affected product and engineering docs on dev, or explain why they are unaffected. Match actual behavior, compatibility, installation, licensing, security, limitations and support. Preserve history, mandatory attribution and original evidence. Label unreleased changes clearly. Keep the README professional, attractive, accurate and product-first. Before each campaign release, separately check documentation, links, commands, versions, screenshots and examples against the exact qualified candidate and record acceptance. See [the campaign gate](model-neutrality/WORKFLOW.md#documentation-acceptance) and [compatibility baseline](model-neutrality/STATUS.md).

## Source and qualification checkpoint (2026-11-04)

World Explore (#13 / merged PR #26) and Connections (formerly the Current World tab) are implemented. Following merged issue-linked [PR #32](https://github.com/suraj-singh12/sentri-face-edge/pull/32), the **Explore | Connections** selector defaults to Explore without altering the backend `view=CURRENT` contract. Foundation #17, Normal #19 / PR #28, Moderate #20 / PR #29 and Advanced #21 / PR #30 were operator-accepted/merged and closed on hardening; correction #22 was fixed by PR #24. Issue #31 is closed after PR #32 merged to hardening at `0c5d451424f56ca236f921c08e3e4d6e09236458`. Identity/evidence authority is unchanged; the current schema is v38 (v35 `embeddings.erased_at`, v36 `app_users.must_change_password`, v37 `persons.restore_until`, v38 `temporary_name_allocations`). All source/QA acceptance remains bounded: full photographic datasets, current Windows installer lifecycle and production signing are not qualified.

Historical macOS Foundation evidence remains in [DEVELOPMENT_MODE](DEVELOPMENT_MODE.md#qa-foundation-17). Unsigned packaging and source QA do not qualify production signing or current Windows installer lifecycle. GitHub Issues own live work; historical engineering records retain their original scope.

## Historical implementation checkpoints

- Batch 3.6 repairs shared registered provenance, canonical standing-manual collisions and accepted recognition display. Complex real rebuild and fresh supported restore/restart are qualified; IMPLEMENTATION_PLAN owns exact results and limits. Batch 4 remains unimplemented.

- Batch 3.5 converges effective pair support, enrollment/decision contracts, mutation read reconciliation and operational completion/custody. `IMPLEMENTATION_PLAN.md` owns targeted qualification and final gates; the next three-phase clean-room reaudit was separate from that historical checkpoint.

- The 2026-10-01 correctness pass extends existing staging to schema v31 for durable pre-grouping media exclusion, unifies committed/active-draft recognition and duplicate prevention, and fixes stale group/form state. `IMPLEMENTATION_PLAN.md` owns current verification and remaining work. No new Encounter, media, note or recognition-index system is introduced.

- P0 through P14 source implementation is complete.
- P10 through P13 are complete and frozen, including all of P11-A through P11-E.
- Historical P14 unsigned Windows 11 x64 installer lifecycle acceptance passed
  for an earlier artifact. Its source, build, inspection and packaged runtime
  results remain historical; the [release index](RELEASES.md) links the later unsigned pilot results.
- Production P14 acceptance remains pending verified signatures, the current
  artifact's disposable-Windows installer and packaged model lifecycle, and a
  clean exact `rc-v2.0.0` or `release-v2.0.0` rebuild.
- The 2026-09-27 stabilization and pre-Batch-2 integration extend finalized observations with shared Encounter metadata, add embedding eligibility to schema v29, preserve no-face selection and face-origin provenance, and expose bounded read-only Events. The reduced managed upload is historical media. See `IMPLEMENTATION_PLAN.md` for verification and remaining risks.
- Batch 2 established serial durable Encounter drafts and explicit Relations decisions in schema v30; a later historical correction extended that staging to v31. Final completion remains the existing atomic observation/person/evidence/journal command. The canonical tracker records automated gates and the authenticated synthetic-media development walkthrough; production-model and full role walkthroughs remain separate. Do not treat this source checkpoint as release acceptance.

## Start here

1. [Repository-root contributor rules](../AGENTS.md) — product and safety rules.
2. [Repository README](../README.md) — newcomer overview and first run; this map owns deeper reading.
3. [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) — canonical tracker, current batch and next work.
4. [`PROJECT_OVERVIEW.md`](PROJECT_OVERVIEW.md) — complete product mental model.
5. [`ARCHITECTURE_STATE.md`](ARCHITECTURE_STATE.md) — implemented checkpoint.
6. [`DOMAIN_MODEL.md`](DOMAIN_MODEL.md) — current normative entities and authority.
7. [`FEATURES_BY_TAB.md`](FEATURES_BY_TAB.md) — current user-facing tabs, permissions and boundaries.
8. [`UI_UX_DESIGN.md`](UI_UX_DESIGN.md) — **canonical Product Studio charter, design decisions and living UI/UX coverage** (mandatory before UI changes).
9. [`ARCHITECTURE_EXPLANATION.md`](ARCHITECTURE_EXPLANATION.md) — detailed rationale.
10. [`AGENT_HANDOFF.md`](AGENT_HANDOFF.md) — operational takeover and release boundary.

Human entry path: this map → `PROJECT_OVERVIEW.md` → `FEATURES_BY_TAB.md` → `UI_UX_DESIGN.md` (for interface/design work) → `DOMAIN_MODEL.md` → `ARCHITECTURE_EXPLANATION.md`. Both paths converge on the same authority.

These documents are complementary rather than successive revisions. `ARCHITECTURE_STATE.md` answers what is implemented now; `IMPLEMENTATION_PLAN.md` answers where that sits in the sequence; `DOMAIN_MODEL.md` defines the current rules; and `ARCHITECTURE_EXPLANATION.md` explains why those rules exist.

## Documentation relationship and implementation recency

In the phase-history chain below, arrows mean **newer represented implementation state → older represented implementation state**. The four core documents remain current together and therefore use reading/dependency arrows rather than age ordering.

```mermaid
flowchart TD
    INDEX["docs/README.md<br/>Documentation index"]
    OVERVIEW["PROJECT_OVERVIEW.md<br/>Complete product mental model"]
    HANDOFF["AGENT_HANDOFF.md<br/>Fast takeover path"]

    STATE["ARCHITECTURE_STATE.md<br/>Latest checkpoint"]
    PLAN["IMPLEMENTATION_PLAN.md<br/>Phase sequence and next work"]
    DOMAIN["DOMAIN_MODEL.md<br/>Current normative model"]
    FEATURES["FEATURES_BY_TAB.md<br/>Current UI and roles"]
    UX["UI_UX_DESIGN.md<br/>Product Studio + living UI design"]
    EXPLAIN["ARCHITECTURE_EXPLANATION.md<br/>Rationale and evolution"]

    P11I["P11_INTEGRITY_MODEL.md<br/>P11-A/A1/C2A/B/C"]
    P11R["P11_STRUCTURED_REPAIR_DESIGN.md<br/>Frozen R01/R02 catalog"]
    P12["P12 design + acceptance<br/>Backup/restore"]
    P14["P14 design + acceptance<br/>Packaging/licensing"]

    P10A["P10_WORLD_ACCEPTANCE.md<br/>Frozen backend gate"]
    P10P["P10_WORLD_PERFORMANCE.md<br/>Final performance acceptance"]
    P10FINAL["Post-optimization benchmark<br/>Final benchmark artifact"]
    P10OLD["Earlier P10 benchmarks<br/>Superseded diagnostics"]
    HIST["Historical engineering assessment<br/>Obsolete architecture snapshot"]

    INDEX -->|"current work"| PLAN
    PLAN -->|"product model"| OVERVIEW
    OVERVIEW -->|"implemented checkpoint"| STATE
    STATE -->|"normative rules"| DOMAIN
    DOMAIN -->|"user-facing implementation"| FEATURES
    FEATURES -->|"design process and coverage"| UX
    FEATURES -->|"reasoning and history"| EXPLAIN
    EXPLAIN -->|"operational takeover"| HANDOFF

    STATE -->|"release boundary"| P14
    P14 -->|"older frozen phase"| P12
    P12 --> P11I
    P11I --> P11R
    P11R --> P10A
    P10A --> P10P
    P10P --> P10FINAL
    P10FINAL --> P10OLD
    P10OLD --> HIST
```

The historical engineering assessment was written later in wall-clock time than some P10 records, but it describes a much older schema and implementation state. Its position reflects the state represented, not its file timestamp.

## Document catalog

| Category | Document | Contains |
| --- | --- | --- |
| Overview | [`PROJECT_OVERVIEW.md`](PROJECT_OVERVIEW.md) | Complete narrative introduction covering the product purpose, user workflows, architecture, domain concepts, security, reliability, repository map, development model, and AI-safe change rules. |
| Handoff | [`AGENT_HANDOFF.md`](AGENT_HANDOFF.md) | Fast takeover path, current checkpoint, code map, invariant summary, development commands, and release/support cautions. |
| Development and QA | [`DEVELOPMENT_MODE.md`](DEVELOPMENT_MODE.md) | macOS, Windows and Linux source notes, local model onboarding, isolated authority, exact-scope reset, and QA-J01 setup, fixtures, reports and acceptance limits. |
| Current core | [`ARCHITECTURE_STATE.md`](ARCHITECTURE_STATE.md) | Concise stable implementation checkpoint, current authority sources, read behavior, frozen World state, and deferred work. |
| Current core | [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) | Ordered P0–P14 roadmap, completed phases, phase exit criteria, cross-phase gates, and next work. |
| Current core | [`DOMAIN_MODEL.md`](DOMAIN_MODEL.md) | Normative identity, observation, note, evidence, canonical, graph, Person Graph, and World domain rules. |
| Current core | [`FEATURES_BY_TAB.md`](FEATURES_BY_TAB.md) | Complete current tab and Person Profile sub-tab inventory, permissions, workflows, boundaries, and terminology. |
| Current core | [`ARCHITECTURE_EXPLANATION.md`](ARCHITECTURE_EXPLANATION.md) | Long-form architectural memory, design rationale, examples, rejected alternatives, performance decisions, safety stops, and future boundaries. |
| P11 | [`p11/P11_INTEGRITY_MODEL.md`](p11/P11_INTEGRITY_MODEL.md) | State-authority map, fixed invariant registry, read-only checker, note/evidence refreeze, deterministic rebuild, and completed P11 sequence. |
| P11 | [`p11/P11_STRUCTURED_REPAIR_DESIGN.md`](p11/P11_STRUCTURED_REPAIR_DESIGN.md) | Exact R01/R02 whitelist, finding-bound preconditions, execution/refusal rules, safety-stop history, tests, and P11-D boundary. |
| P12 | [`p12/P12_BACKUP_RESTORE_DESIGN.md`](p12/P12_BACKUP_RESTORE_DESIGN.md) | Format-v3 authority closure, registry-owned media, staged restore, failure recovery, and API boundary. |
| P12 | [`p12/P12_BACKUP_RESTORE_ACCEPTANCE.md`](p12/P12_BACKUP_RESTORE_ACCEPTANCE.md) | Frozen backup/restore verification matrix and acceptance result. |
| P14 | [`p14/P14_PACKAGING_LICENSING_DESIGN.md`](p14/P14_PACKAGING_LICENSING_DESIGN.md) | Offline license authority, Windows package layout, installer lifecycle, release versioning, and signing boundary. |
| P14 | [`p14/P14_RELEASE_ACCEPTANCE.md`](p14/P14_RELEASE_ACCEPTANCE.md) | Passed unsigned Windows acceptance and the remaining production release gates. |
| Release | [`RELEASE_PROCESS.md`](RELEASE_PROCESS.md) | Public source, private Commercial origin, version authority, asset verification and customer slots. |
| Licensing | [`LICENSING.md`](LICENSING.md) | Commercial BYOM terms, third-party obligations and historical Research provenance. |
| P10 | [`p10/P10_WORLD_ACCEPTANCE.md`](p10/P10_WORLD_ACCEPTANCE.md) | Frozen P10-E World backend PASS/FAIL gates, defect-resolution record, and acceptance decision. |
| P10 | [`p10/P10_WORLD_PERFORMANCE.md`](p10/P10_WORLD_PERFORMANCE.md) | Final performance method, before/after results, scale conclusions, and passing performance decision. |
| P10 benchmark | [`p10/benchmarks/P10_WORLD_BENCHMARK_RESULTS_POST_OPT.json`](p10/benchmarks/P10_WORLD_BENCHMARK_RESULTS_POST_OPT.json) | Authoritative machine-readable post-optimization benchmark matrix. |
| P10 benchmark | [`p10/benchmarks/P10_WORLD_BENCHMARK_RESULTS.md`](p10/benchmarks/P10_WORLD_BENCHMARK_RESULTS.md) | Superseded human-readable incomplete benchmark diagnostics retained for comparison. |
| P10 benchmark | [`p10/benchmarks/P10_WORLD_BENCHMARK_RESULTS.json`](p10/benchmarks/P10_WORLD_BENCHMARK_RESULTS.json) | Historical machine-readable failed/pre-optimization benchmark baseline. |
| Historical | [`historical/engineering_assessment_prepackaging_branch.md`](historical/engineering_assessment_prepackaging_branch.md) | Obsolete schema-v12 packaging/security assessment retained as a non-authoritative snapshot. |
| Examples | [`examples/model-onboarding/README.md`](examples/model-onboarding/README.md) | Instructions for the local model declaration and calibration examples. |
| Examples | `examples/model-onboarding/*.example.json` | Placeholder research, commercial, permissive-license, and calibration inputs. |

## Authority and maintenance rules

- Follow the reading order above. GitHub Issues and linked PRs are the durable current-work tracker; `IMPLEMENTATION_PLAN.md` preserves implementation sequence, qualification and historical phase decisions.
- Update every affected canonical document in each implementation batch; revise obsolete current-state statements rather than layering contradictory patch notes.
- Use P11 documents for frozen integrity, rebuild, repair, revert, and recovery detail.
- Use P12 and P14 documents for backup/restore and Windows release acceptance detail.
- Use P10 documents for the frozen World acceptance and performance record.
- Historical and superseded artifacts are evidence of prior evaluation, not current architecture authority.
- Preserve safety-stop explanations, failed benchmark baselines, and historical decisions rather than rewriting them as if the final state had always existed.
- When a document moves, update repository references without changing runtime behavior or generated assets.
