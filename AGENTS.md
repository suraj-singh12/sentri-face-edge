# SentriFace Edge contributor guidance

## Mandatory reading order

Follow the repository instructions below, including any existing reading sequence. Before work, read [README](README.md), [documentation map](docs/README.md), [handoff](docs/HANDOFF.md), [project state](docs/PROJECT_STATE.md) and [release index](docs/RELEASES.md). Then read the [operating procedure](docs/SOP.md) and corresponding [owner guides](user-docs/README.md). Check for nested instructions. Reconcile the handoff with the current branch, working tree, remote main, open PRs and checks. Preserve unrelated edits and private files.

Use the dated state and release index for current scope. Older baseline, schema and Windows version statements below belong to the milestones they describe. Preserve the campaign reading requirements and the separate issue, merge, promotion and release approvals.

## Standing development and release flow

Follow [release cut](docs/RELEASE_PROCESS.md#release-cut) for explicit owner release requests. Start every change with a self-contained issue and latest dev. Keep ordinary development separate from release. Update and review all applicable docs before promotion. A cut ends with verified Windows downloads, retained owner assets, current records and clean repository state. Preserve exact approvals and stop on material blockers. No release from a discussion or ordinary merge.

## Active model-neutrality campaign (Phase 1 and Phase 2; owner-approved 2026-12-15)

For this campaign, **dev is the integration branch**; this explicitly supersedes the historical `v2-hardening-followups` default for its work only. Read [docs/model-neutrality/README.md](docs/model-neutrality/README.md) and all linked living records before beginning or resuming a task. Read the original applicable audit finding, full report and supporting evidence at the pinned links, not merely a summary. Reconcile live refs, issues, PRs, CI and release state against STATUS. Follow [#155](https://github.com/suraj-singh12/sentri-face-edge/issues/155) and [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156); the published #150 unsigned pilot is the reference for [P1.1 #160](https://github.com/suraj-singh12/sentri-face-edge/issues/160).

Every applicable implementation PR must update the root README where relevant and all affected product and engineering docs on dev, or explain why they are unaffected. Match actual behavior, compatibility, installation, licensing, security, limitations and support. Preserve history, mandatory attribution and original evidence. Label unreleased changes clearly. Keep the README professional, attractive, accurate and product-first. Before each campaign release, separately check documentation, links, commands, versions, screenshots and examples against the exact qualified candidate and record acceptance. See [documentation gate](docs/model-neutrality/WORKFLOW.md#documentation-acceptance).

Every agent must keep these records current: original evidence in the separate evidence/model-neutrality branch (public-safe artifacts only; do not merge into product branches); decisions, progress, findings, roadmap and handoff in reviewed dev records. Record exact revisions, approved scope, findings, reproducible tests, actual evidence links, unresolved risks and the next action before every PR, handoff and milestone. Preserve earlier decisions and original evidence; corrections are new records. No finding closure from a summary or claim. One agent per assignment, targeted issue-linked branches from dev, verified acceptance and efficient CI. No new model support or changed recognition math in Phase 1. Phase 1 must be independently qualified and published with equivalent v3.0.0 behavior before Phase 2. Existing models, data, calibration, backups, licences, design and security remain compatible. The owner accepted the [partial P1.1 baseline](docs/model-neutrality/STATUS.md#partial-baseline) for targeted P1.2 development under separately approved issues. Carry every open qualification obligation through P1.5. Preserve all below design, security, release and exact owner merge-approval rules. The older baseline paragraphs below describe historical work, not current campaign state.

## Standalone desktop integration (owner-approved 2026-12-26)

For the standalone desktop programme ([#236](https://github.com/suraj-singh12/sentri-face-edge/issues/236)), **`integration/standalone-desktop` is the integration branch**. It was created from dev `94a7eca0`. Every desktop feature, fix and packaging PR targets it, including [PR #240](https://github.com/suraj-singh12/sentri-face-edge/pull/240). Agents may merge qualified desktop PRs into it under the assignment that authorizes them. Nothing from it reaches dev or main without a separate owner-approved promotion PR, and no agent opens one unprompted. Release, tag, Phase 2 and Live work stay out of it.

`ci.yml` runs for the integration branch as for dev. `desktop-validation.yml` runs on desktop topic branches (`feature/236-*`) and the integration branch, on all four platforms per push, with the 30-minute idle trial on integration pushes and on request. `desktop-packaging.yml` builds the experimental Windows installers only when packaging files change or on request. It never uploads an installer, because public-repository artifacts are public. Record desktop state in [docs/desktop/](docs/desktop/README.md), [project state](docs/PROJECT_STATE.md) and [handoff](docs/HANDOFF.md). Push sanitized evidence to `evidence/236-standalone-desktop`, never to product branches.

## Implementation and Acceptance Discipline

You are responsible for delivering a complete, production-quality milestone, not merely implementing individual instructions.

### Before implementation

Perform a comprehensive comparison of the approved design, production architecture, existing workflows and applicable tests.

Identify all missing capabilities, implementation constraints, architectural risks and required operator decisions.

Consolidate material questions into one approval request. Do not discover foreseeable design-to-production discrepancies incrementally during implementation.

### During implementation

Work autonomously within the approved scope.

Identify and resolve implementation deficiencies, visual inconsistencies, interaction problems and related regressions without requiring repeated operator instructions.

The frozen approved design is the visual and interaction authority.

Do not substitute generic functional layouts for the approved experience.

Do not silently omit approved capabilities.

### Before submission

Act as your own independent reviewer.

Inspect the actual running application.

Compare every affected screen and workflow with its approved counterpart.

Verify functional correctness, visual quality, responsive behaviour, accessibility, permissions, persistence, failure recovery and architectural integrity.

Investigate problems by their underlying cause, not merely their individual symptoms.

Resolve material deficiencies before presenting the milestone.

Passing automated tests alone does not establish completion.

### Decision boundaries

Routine implementation decisions, visual refinements, necessary refactoring and regression fixes do not require separate approval.

Seek approval for material design deviations, changes to product behaviour, schema changes, significant architectural changes or scope expansion.

Batch related questions together.

### Resource efficiency

Use one agent per assignment. Check preserved evidence before commissioning measurements. Reuse valid results within their verified scope. Never repeat baseline collection or comprehensive qualification without first documenting the technical necessity and affected cases in the issue. Select tests from the change and affected contracts, consolidate changes before CI and avoid unnecessary installer builds. Preserve actual inputs where authorized, outputs, failures, revisions, checksums and retrieval instructions for future agents and releases under the [custody policy](docs/model-neutrality/EVIDENCE.md). Required CI and release gates still apply.

### Standing CI routing policy (owner-approved, #208)

On verified dev/main changes, select the checks by affected layer. Documentation only requires no application CI (retain the lightweight routing check). UI-only changes run frontend build, frontend tests and browser smoke. Backend-only changes run backend tests on the supported platform matrix. Changes to both run both suites. Include the affected cross-layer tests in the same change. Owner-side release coordination uses its focused offline tests. Ordinary development does not build installers.

Build and qualify Windows installers for an explicit formal release cut, an explicitly requested packaging acceptance, or changes to packaging, build dependencies or protected installed-runtime/security contracts. Retain full qualification for CI-policy changes and unsafe or unverified scope. Never skip a required release gate. Formal release cuts use the full platform and UI suites before the installer and publication stages. Preserve historical qualification evidence, exact approvals and permanent release assets. See [CI routing](docs/ci-efficiency/README.md#development-qualification).

### Submission

Provide one comprehensive acceptance report containing the exact revision, design coverage, implementation details, test results, visual comparisons, remaining limitations and any explicitly approved deviations.

Do not submit work as complete when known material deficiencies remain.

The objective is to minimize operator intervention while maintaining the highest engineering and design standards.

## Current baseline and implementation workflow

World Explore (#13 / merged PR #26) and the original World view are implemented. Following merged [PR #32](https://github.com/suraj-singh12/sentri-face-edge/pull/32), the World selector is **Explore | Connections**: Explore opens by default and Connections is the original user-facing Current view. Internal `CURRENT`/`EXPLORE` identifiers, API defaults and graph authority are unchanged. The current schema is v38 (v35 `embeddings.erased_at`, v36 `app_users.must_change_password`, v37 `persons.restore_until`, v38 `temporary_name_allocations`). Normal QA #19 (PR #28), Moderate QA #20 (PR #29) and Advanced QA #21 (PR #30) have been operator-accepted, merged into `release-v2.0.0-hardening` and closed, along with Foundation #17; #22 was fixed by PR #24. **PR #32/#31 is merged/closed** and release readiness, signing and current-artifact Windows lifecycle are separate gates. See [documentation map](docs/README.md) and GitHub Issues for live state.

GitHub Issues are the durable source for approved implementation work ([roadmap](https://github.com/suraj-singh12/sentri-face-edge/issues/3)); issue priority labels in titles P0/P1/P2/etc. are roadmap priorities, not the repository's historical P0–P14 engineering phases. Before **each feature**, inspect the current code and docs, present a bounded issue review of exact scope, reuse opportunities, tests and material unanswered decisions, then obtain operator agreement. Recommend defaults and resolve the important decisions in one focused review round when practical; do not endlessly reopen trivial implementation choices. If product truth/authority cannot safely be inferred, ask rather than invent.

Once an issue is approved, create a dedicated issue-linked branch (`fix/issue-N-...`, `feature/issue-N-...`, `docs/issue-N-...`) from the current approved integration head and target it. For this model-neutrality campaign use `dev`; the historical default for earlier work is `v2-hardening-followups` unless the operator authorizes another target. Implement a coherent batch with tests, self-review and updates to existing canonical documentation; run relevant automated checks before merging, and do not call red CI green. **Do not merge a PR until the operator explicitly approves that exact merge.** Never modify, commit, push, merge, cherry-pick or retarget to `main` unless the operator gives separate **explicit permission for that action**. Neither feature completion nor release readiness implies permission to touch `main`. Do not install unattended auto-merge policies. Do not silently implement other open issues or commit/tag/push unless authorized.

## Product Studio design operating charter (#6 / #4)

**Before any UI-affecting change**, read [docs/UI_UX_DESIGN.md](docs/UI_UX_DESIGN.md), the canonical Product Studio charter and living UI design/coverage ledger, alongside [FEATURES_BY_TAB.md](docs/FEATURES_BY_TAB.md) and the domain model. Operate as coordinated **review disciplines**, not fictional Apple staff or autonomous agents: product/interaction, visual, accessibility, frontend/platform, domain, security and adversarial QA. The human operator owns final design approval and PR merge decisions.

Audit **the real current application and all feature/role/state paths** before drafting designs. Reuse existing components, controllers, backend domain services, navigation and design tokens; preserve secondary/recovery routes. Make interactions calm, predictable, reachable and Apple-HIG-inspired while respecting Windows/macOS conventions. Record source-to-control coverage, accessibility/responsive states, cross-feature behavior, tradeoffs and independent red-team challenges. Present an **editable Figcraft-first** proposal and obtain explicit operator approval before implementing a new design or a material deviation from the approved UI or interaction design. Routine refinements within the approved design follow the decision boundaries above. Update the canonical design document, existing feature map and tests for UI changes. Keep this guidance in the existing documents.

[#6 operator UI/UX](https://github.com/suraj-singh12/sentri-face-edge/issues/6) remains required for v2.0.0 before [#5 release acceptance](https://github.com/suraj-singh12/sentri-face-edge/issues/5). The operator accepted frozen r4 as the design gate for the approved #6 scope and authorizes implementation one milestone at a time. [#4 Encounter Split/Merge](https://github.com/suraj-singh12/sentri-face-edge/issues/4) is deferred beyond v2.0.0 and requires separate operator authorization to resume its domain and design work.

## Reference Only source authority (Batch 3.7, schema v34)

An embedding is a biometric sample, not identity authority. Different genuine photos independently run inference; Person identity never borrows an earlier vector. Exact-equal serialized vectors may share a stored sample, but each Reference source and Encounter face assignment retains its own identity. Encounter corrections change only their assignments. A sample whose active sources resolve to different canonical Persons is excluded from ordinary recognition; this conflict is derived, not a persisted lifecycle. Reference ownership, active state and cap remain unchanged.

NO_FACE **Add Face** and ENROLLED **Manage Recognition References → Add Reference Only** are two entry points into one operation. Require a cropped image, exactly one detected face and explicit no-reliable-Encounter-context acknowledgment. Preserve GOOD/POOR_ACCEPTED/PROOF_ONLY; proof is not ordinary recognition. Four active source assignments per canonical Person prevent a contextless gallery; retired sources and Encounter samples do not count. Retire/restore append immutable source lifecycle history and never purge media. Archive/delete gate Person eligibility without retiring references. Merge must block above four and preserve raw history. Exact Reference media and Encounter media cannot acquire the opposite role. Reference changes have no occurrence, relationship, recurrence, graph or World meaning. Preserve source authority and lifecycle through the existing encrypted backup/restore; recompute eligibility/conflicts after restore.

## Attach Media draft ownership (Batch 3.7)

Attach uploads belong to their finalized Encounter from scan-session admission, before review planning can succeed or fail. Rejected planning retains that target durably; only targeted Retry or explicit Cancel may continue it. Never turn the failed attachment into general new-Encounter grouping. Retry checks the current Encounter revision; materialized review completion retains its original revision/idempotency contract. Cancel uses existing reference-aware cleanup. Source ownership and P11/live validation share the same contract.

## Product invariants

SentriFace Edge is completely offline. Preserve the loopback-only API, in-process socket guard, OS network policy checks, local model onboarding, encrypted SQLite storage, and local filesystem media model.

SentriFace has one global identity graph. Person Graph and World are read projections of the same graph; neither UI view owns association state. The graph must be rebuildable from authoritative records.

Authoritative identity data is limited to persons, observations/events, accepted participants, saved notes and `@Person` mentions, manual relationship assertions, identity corrections, and merge history. Recognition matches are proposals only. They must not mutate persons, participants, evidence, or graph projections before explicit operator finalisation.

For a multi-face observation/event, persist graph-affecting results only when every detected face has a final decision and the operator explicitly completes the review. The final write, its graph evidence, and its operation-journal entry must commit atomically.

Media provenance uses the existing server-owned registry for independent source admission and P11 checks. Observation membership cannot prove itself. Retained review/session media are valid multi-photo provenance even when accepted vectors reuse earlier enrollment images; saved occurrence-media IDs must belong to the face's own observation. Backup file closure/authentication and restore path/immutability protection remain mandatory.

Standing Manual Associations are unique per effective canonical unordered pair. Merge retires redundant current assertions within its existing transaction/journal without deleting raw rows, rewriting endpoints or losing metadata. Accepted recognition identity must come from the saved operator decision, never an unrelated model proposal; refresh/resume must reload that same decision.

Relationships retain provenance. `CO_OBSERVED`, Person/Sighting Note `NOTE_REFERENCE`, and `MANUAL_ASSOCIATION` are separate evidence types. Selected Event Note IDs are structured Encounter→Person mentions on the observation; they create no relationship evidence or World effect. Literal unselected `@Name` is inert in every note scope. Removing one evidence record must not remove a relationship supported by other evidence. Deduplicate event participants by canonical person and never create self-links.

Archive and delete are identity states, not historical erasure. Archived people remain graph nodes but are inactive/non-clickable in graph projections. Their historical People profile remains reachable for authorized Restore. Deleted people are tombstoned and remain historically represented. A merge preserves both identities, all history and provenance; the source resolves to the surviving canonical identity.

## Existing architecture to preserve where reasonable

- Domain dataclasses: `src/sentriface/models.py`
- Storage protocol: `src/sentriface/contracts.py::IdentityStore`
- SQLite implementation and inline schema migrations: `src/sentriface/storage/sqlite_store.py::SQLiteIdentityStore` (module-level helpers split into `storage/sqlite_*.py` and re-exported from `sqlite_store`)
- Application/service boundary: `src/sentriface/engine.py::FaceEngine`
- Loopback HTTP API and authorization: `src/sentriface/api_server.py`
- React application: `frontend/src/SentriFaceApp.jsx`, controllers in `frontend/src/hooks/`, views in `frontend/src/views/`
- Vector indexes are derived caches: `src/sentriface/components/linear_index.py` and `hnsw_index.py`
- Portable backup/restore: `src/sentriface/backup_service.py`

Keep SQL writes behind the storage/service boundary. Do not let React components directly maintain durable association state. Prefer additive, versioned migrations and compatibility reads over broad rewrites.

## Historical engineering sequence

Follow `docs/IMPLEMENTATION_PLAN.md` for original P0–P14 architectural prerequisites and current batch status, and GitHub Issues for newly planned work. Do not build later-phase UI projections on temporary association state. The original phase P0 migration/version foundation and P1 journaling prerequisite remain important historical dependencies, separate from the roadmap priority P0 CI repair completed in Issue #1.

## Transaction and journal rules

- Use one SQLite transaction for each graph-affecting operation.
- Require an idempotency/operation ID for important writes.
- Write the operation journal in the same transaction as the authoritative change.
- Never derive durable evidence from unsaved UI state or recognition proposals.
- Treat graph edges as a projection of evidence; rebuild and integrity checks must be possible without recognition inference.
- File cleanup may be coordinated outside SQLite, but database state and journal intent must remain recoverable and testable under failure.

## Verification

Run focused tests while developing. Run the relevant full suites when the change warrants broader verification:

```bash
python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run build
```

Migration work must test fresh databases, every supported upgrade path, rollback on failure, repeat startup/idempotence, foreign keys, backup-before-migration, and preservation of archived/tombstoned/merged history. Graph work must test evidence independence, canonical resolution, event participant deduplication, no self-links, atomic multi-face finalisation, rebuild equivalence, and offline operation.

Do not edit generated `src/sentriface/ui_static/` assets by hand; rebuild them from `frontend/` only when a UI phase requires it.

## Windows release boundary

For the current 2.0.0 release state, read `docs/AGENT_HANDOFF.md` and
`docs/p14/P14_RELEASE_ACCEPTANCE.md` before changing release tooling or claiming
acceptance. The unsigned pre-tag installer is an engineering candidate. Historical
installer lifecycle results belong to an earlier artifact and do not verify the
current one. A canonical release requires the exact `rc-v<version>` or
`release-v<version>` tag, verified executable and installer signatures, and the
current artifact's lifecycle and model acceptance on a disposable Windows host.

Windows source development uses `run.ps1` and `%LOCALAPPDATA%\SentriFace-Dev`.
Preserve its separation from `%LOCALAPPDATA%\SentriFace` and the exact-scope
development credential reset. Treat `tools/wipe_clean_this_machine_installation_and_data.py`
as destructive. Never execute it on a machine with required product data; use
a disposable fixture for release acceptance.

## Documentation maintenance after every merge into main

The developer or agent responsible for the merge must complete this review, including for documentation-only merges.

1. Inspect the actual landed `main` commit, its tree and the relevant diff against the previous tip.
2. Review affected engineering documents and the handoff against that implementation.
3. Review the corresponding owner guides in `user-docs/`.
4. Update affected architecture diagrams, system maps, commands, workflows, infrastructure descriptions and project state.
5. Correct outdated references and broken links. Check command names against the implementation and render changed diagrams.
6. Distinguish implemented, merged, released, deployed or installed, and verified states. Tie evidence to the revision and environment tested.
7. Record unresolved work, limitations and the next safe action.
8. Confirm the documentation review in the completion report before declaring the work complete.

Include foreseeable documentation changes in the original PR. After integration check consistency once more. If a discrepancy remains, make a focused documentation correction through the normal workflow. Leave accurate files alone. Record a clean review in the closeout without creating a follow-up commit just to record the review.

## Live Project Tracker Standard

**Before work**, read the mandatory records and [live tracker](docs/PROJECT_STATE.md), then [handoff](docs/HANDOFF.md), [SOP](docs/SOP.md), [system map](user-docs/SYSTEM_MAP.md) and the [owner guides](user-docs/README.md). Reconcile them with live refs, PRs, issues, the implementation and relevant evidence. Identify design intent, constraints, owners and approvals. Reopen a settled decision only with a recorded reason.

**At each meaningful milestone**, update the owning record. Date the outcome, link evidence and record the decision, rationale, remaining risk and next action. Preserve prior entries. Keep credentials and private data out of Git. Separate proposals from owner approvals, and planned, in progress, blocked and completed work. Track implementation, merge, release, deployment or installation and independent verification separately. Distinguish production from development and software checks from hardware or field acceptance.

**Before handoff**, record results, skipped checks, limitations, dependencies, responsible person and the exact next action with its acceptance criterion. The next agent must be able to resume from this repository alone. **A task is not complete until its relevant project records are current.**
