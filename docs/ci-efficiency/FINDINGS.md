# Findings register

P0 is an active critical integrity or operational breach. P1 blocks a campaign objective or materially affects assurance or compute. P2 is material but manageable under current controls. P3 is an improvement with a smaller measured opportunity. No active P0 issue was established.

The [machine-readable register](findings.json) carries the same IDs. Recommended work remains subject to bounded owner approval.

## CI-001 · Repeated Windows qualification on equivalent reviewed and landed trees

P1 · Evidence reuse

**Affected** `.github/workflows/ci.yml: packaging-scope, commercial-candidate, windows-package`, `scripts/ci_reuse.py`, `scripts/ci_plan.py`, `docs/RELEASE_PROCESS.md`.

- **Root cause** The accepted dev branch has fresh landed qualification and lacks the effective protection and trusted producer policy that reuse requires. A matching Git tree alone is inadequate.
- **Observed frequency** Four comparable dev changes had Windows packaging on both the terminal PR revision and landing. 58 matched source-head/landed tree pairs had both routes visible overall.
- **Compute** 236.83 dev Windows runner-min observed in comparable landed candidate jobs, including the #166 retry. 2,018.92 across all historically matched landed packaging pairs is an opportunity ceiling.
- **Elapsed** About 18–32 min on an eligible successful landed run after removing a 41–51 min repeated producer and retaining parallel source lanes. No saving on policy changes or untrusted lineage.
- **Confidence** High for measured duplication, medium for safe qualification reuse after governance.
- **Limits** Current candidate population has failed first attempts and changed workflow or policy. PR head tree does not automatically establish tested merge checkout, identical toolchain or trusted artifacts.
- **Proposed correction** Complete the #146 proof, then evaluate dev policy and exact approved producer reuse in a bounded milestone. Keep the final receipt context and fail closed to fresh qualification.
- **Risks** Stale status, unreviewed source, artifact tampering, provenance mismatch and skipped coverage if trust is transplanted. Formal release remains independent.
- **Prerequisites** Owner-approved effective rules, required GitHub check identities, role/merge enforcement, reviewed environment fingerprint, equality and archival custody.
- **Complexity** High, 3–5 engineering days after governance is established.
- **Acceptance** One successful producer for a demonstrably eligible identical tree pair, retained PR and landed attestations and no extra package. Unavailable evidence results in fresh Windows qualification.
- **Regression verification** Replay distinct-tree, stale approval, ref drift, forks, different checkout parents, changed workflows, reruns, expired/malformed artifact, hint poisoning and unknown fingerprint cases. Verify exact release unaffected.
- **Disposition** Open. Existing route retained on historical integration. Dev rollout conditional.

Evidence [49523794854](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49523794854) · [49531133391](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391) · [49743546392](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49743546392) · [49751035903](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49751035903) · [accepted-changes.csv](../../evidence/original/2026-12-17/accepted-changes.csv) · [146](https://github.com/suraj-singh12/sentri-face-edge/issues/146)

## CI-002 · Broad data-independent installer and full-CI triggers

P2 · Change qualification

**Affected** `scripts/ci_plan.py: CAMPAIGN_DOCS, PROSE, TOOLS, plan, unknown`, `scripts/ci_packaging_scope.py: DUAL_PREFIXES, COMMERCIAL_FILES, SHARED_CONTRACTS`, `.github/workflows/ci.yml: packaging-scope`.

- **Root cause** The dev fast lane is a finite file allowlist. The historical synthetic tooling lane never moved to dev. Broad prefix escalation and AST snapshots trade reach for predictability.
- **Observed frequency** Two narrow cases in the replay use docs/source-only as expected. The exact #141 four-file tooling example expands on dev. P1.2–P1.5 mixed diffs often select packaging for multiple legitimate reasons.
- **Compute** Docs-only P1.5 used 0.37 runner-min. A safely reclassified full mixed run can avoid roughly 35–55 Windows min plus 35–60 source min if it truly qualifies for docs or tooling.
- **Elapsed** Approximately 35–55 min for an otherwise identical eligible packaging-triggering docs edit. No measured eligible production misclassification count.
- **Confidence** High for routing and observed docs timings. Medium for simulated classification opportunities.
- **Limits** The replay evaluates the frozen dev policy against older paths. Earlier actual workflow behavior and GitHub event identities vary. No verified classifier-induced escape in the observed sample.
- **Proposed correction** Admit a bounded class of auditable Markdown and synthetic release fixtures with explicit deletion/type, link, import and legal controls. Use dependency tests for indirect, generated and shared-symbol changes. Unknown and mixed cases remain full.
- **Risks** A mistaken skip can omit policy, legal notice, generated resource or runtime startup verification. Approval register changes are security boundaries.
- **Prerequisites** Current canonical documentation gate, reviewed path ownership, exact Git tree inputs and positive/negative delta fixtures.
- **Complexity** Medium, 2–4 engineering days.
- **Acceptance** Eligible changes avoid Windows and preserve stable gates; every deceptive/mixed case still qualifies fully. Classifier decisions and changed paths are observable with a stable reason.
- **Regression verification** Replay #141, P1.0–P1.5, add/rename/delete/symlink, generated assets, indirect imports, Linux-only service versus Common installer, register and docs-link regressions.
- **Disposition** Open. Audit evidence uses the separate branch. Dev integration deferred.

Evidence [packaging-replay.csv](../../evidence/original/2026-12-17/packaging-replay.csv) · [49792882325](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49792882325) · [49767914698](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49767914698) · [141](https://github.com/suraj-singh12/sentri-face-edge/issues/141)

## CI-003 · Full native matrices are costly and native failures are not predictable from test names

P1 · Test coverage

**Affected** `.github/workflows/ci.yml: backend, lint-and-browser-smoke`, `tests/conftest.py`, `tests/test_queue_regrouping.py`, `tests/test_issue114_archived_survivor_restore.py`, `tests/test_recovery_selector.py`, `tests/test_issue115_backup_retention.py`, `pyproject.toml`.

- **Root cause** All full events run the same pytest entry point, while runtime branches, skips, mocks and native wheel differences make per-platform coverage uneven.
- **Observed frequency** 406 Windows and 369 macOS backend jobs were timed. Four attempts where one backend failed while both others passed were isolated Windows failures in the retained row-level filter.
- **Compute** 6,732.72 Windows/macOS backend runner-min. On a qualifying normal revision a 4-min Windows and 2-min macOS lane could save about 11.6 min against the historical 12.68/4.90 median pair.
- **Elapsed** Little improvement with Windows packaging on the critical path. Without packaging, the change only improves elapsed time when the removed native tests are slower than Linux browser or another required lane.
- **Confidence** High evidence that a B/C-only lane would miss failures. Medium for E+B candidate selection after shadow validation.
- **Limits** Static file classification and historical failures cannot establish native fault incidence, actual collected node populations, real system keyrings/network features or future test coverage.
- **Proposed correction** Keep full portable Linux and Chromium. Retain native Windows and macOS plus explicit E contract tests and shadow-report node-level coverage. Promote sensitive, shared, unknown and formal release changes to full.
- **Risks** Risk of missed lock races, native SQLCipher/ONNX decisions, permissions, Windows mount identity and installer-only behavior. Preserve real macOS/security/lifecycle smoke.
- **Prerequisites** Pinned inventory, explicit OS/runner and skip reason recording, native and authorized fixture coverage, sufficient matched shadow evidence.
- **Complexity** High, 4–7 engineering days plus representative shadow period.
- **Acceptance** All four retrospective cases remain covered and each retained platform passes an actual source/native probe on exact dependencies. Formal matrix and installed gates pass in full without unexplained node gaps.
- **Regression verification** Compare collected/passed/skipped node IDs and exact coverages for locks, backup/restore, finalization races, network, ONNX, model activation, licensing, recovery and shipped upgrade.
- **Disposition** Open. A staged Linux-first design is supported. Source routing unchanged.

Evidence [47164562831](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/47164562831) · [47395723828](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/47395723828) · [47791236020](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/47791236020) · [48469645828](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/48469645828) · [test-inventory.csv](../../evidence/original/2026-12-17/test-inventory.csv)

## CI-004 · Release packaging repeats source qualification in an isolated build environment

P2 · Windows installer

**Affected** `build_release.ps1: Invoke-Checked Run backend regression suite and frontend setup/test`, `scripts/ci_package_windows.ps1`, `.github/actions/windows-acceptance/action.yml`, `.github/workflows/ci.yml: backend, frontend, commercial-candidate`.

- **Root cause** The build recipe creates a locked clean release environment and runs full backend and frontend suites internally, while independent source qualification verifies overlapping contracts.
- **Observed frequency** Every fresh applicable consolidated engineering or formal build uses the recipe. #158 explicitly records 1,623 passing Windows tests in both paths.
- **Compute** The embedded locked backend took 17.95 min on #167 and 17.89 min on #150. The equivalent-only subset is unmeasured. Selected Windows source pytest p50 was 12.07 min. Roughly 5–12 min per eligible package is a conditional test target, not credited savings.
- **Elapsed** Up to the measured redundant stage time when Windows is critical, less if native coverage moves onto an existing longer path.
- **Confidence** High repeated work. Medium equivalence and savings.
- **Limits** Different venv, build flags, lock checking and frontend output constraints can expose defects, so aggregate suite overlap alone cannot waive checks.
- **Proposed correction** Separate locked source qualification receipts from compile/package/lifecycle stages. Prove equivalent lock and platform identities. Preserve lean locked import/runtime/asset checks in the packaging job and full exact-artifact formal acceptance.
- **Risks** Changes to dependency preparation, compiler imports, generated UI, packaged data, security settings or native lifecycle could go unnoticed if equivalence is assumed.
- **Prerequisites** CI-003 verified node inventory, exact source/recipe/lock/secrets boundaries and archive digest scheme.
- **Complexity** High, 3–6 engineering days.
- **Acceptance** Comparable full source coverage, one locked acceptance attestation, one exact artifact, same installed tests and compliance results. Independent build path and fresh qualification still function.
- **Regression verification** Cold and warm dependency states, drifted lock/assets, malformed or stale evidence, import/runtime probes, populated upgrade and rollback and exact publication replay.
- **Disposition** Open. Prior consolidation already adopted. Evaluate stage separation after coverage proof.

Evidence [49531133391](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391) · [49767914698](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49767914698) · [49470434833](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49470434833) · [build_release.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/d6123faa56532c9d4fd705302fc4bdc5e03f9907/build_release.ps1)

## CI-005 · Native compiler cache is cold in sampled normal packaging

P2 · Build cache

**Affected** `.github/actions/windows-acceptance/action.yml`, `scripts/ci_package_windows.ps1`, `build_release.ps1`.

- **Root cause** Hosted toolchain/cache actions cover pip and npm. Normal Windows packaging lacks verified durable clcache reuse across clean isolated runners.
- **Observed frequency** All five inspected normal producers reported all C files missed. One bounded historical warm trial ran after two failed probes.
- **Compute** Trial cold 41.93 to warm 22.43 min, a 19.50-min isolated delta with n=1 pair. Normal compiler banner to executable 15.85–22.51 min.
- **Elapsed** Savings are capped by remaining critical path and cache transfer. Cold/warm p95 and actual cross-run hit rate unavailable.
- **Confidence** High for sampled cache misses; low to medium for recurring savings.
- **Limits** Compiler, runner and lock migrations may invalidate keys. The trial measured one workflow and does not prove trusted persistence or repeatability.
- **Proposed correction** Pilot trust-scoped compiler caching only after production rules are approved. Pin host architecture, runner image/compiler, Nuitka, lock/build recipe, flags and C input identity. Keep final installed receipt separate from cache.
- **Risks** Cross-trust cache poisoning, stale native object reuse, nondeterministic payload, storage growth and hit-rate degradation.
- **Prerequisites** Trusted cache reader and writer boundaries, clean fallback, pinning and measurable cache bytes/restore/upload/digests. Reconcile policy with selected private runner hardware.
- **Complexity** Medium, 2–4 engineering days after trust and build telemetry.
- **Acceptance** Matched cold/warm runs pass identical gate contracts, record key/size/hits and show positive net median plus acceptable p95. Untrusted input cannot write a trusted key.
- **Regression verification** Object mismatch, corrupt/expired cache, lock and runner image changes, divergent payload inventory and installed lifecycle/package compliance.
- **Disposition** Conditional. Assign no independent savings in the central scenario until validated.

Evidence [47182682639](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/47182682639) · [49253330671](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49253330671) · [49470434833](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49470434833) · [49767914698](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49767914698) · [targeted-observations.csv](../../evidence/original/2026-12-17/targeted-observations.csv)

## CI-006 · Revision churn and full reruns repeat expensive healthy jobs

P2 · Workflow reliability

**Affected** `.github/workflows/ci.yml: concurrency, commercial-candidate, backend`, `tests/test_browser_operator_flows.py: faces-step focus`, `.github/workflows/pr-release-validation.yml: concurrency`.

- **Root cause** Parallel jobs begin on early revisions and can continue through independent failures. Review-driven supersession and whole-run reruns reexecute expensive jobs.
- **Observed frequency** 209 runs ultimately cancelled, 27 failed and 11 retried. #158 had five superseded revisions. #166 full rerun followed one Linux browser failure on a landed tree.
- **Compute** 4,885.43 runner-min on runs ending cancelled, 2,072.60 on failed runs and 1,549.78 on attempts after first. Categories overlap. In #166 attempt 2 consumed 100.12 min, including 48.15 packaging, versus 17.32 in the successful browser job.
- **Elapsed** If the valid rerun contract allowed only the failed attempt lane, #166’s observed long rerun could approach browser time plus queue. Sequencing early failures can also increase clean end-to-end latency.
- **Confidence** High for cost and exact browser symptom. Medium for flake and selective-rerun eligibility.
- **Limits** Cancellation reasons beyond targeted records are incomplete. A retry passing once establishes instability in that case, not a flake rate or universal policy.
- **Proposed correction** Consolidate review-ready revisions and run fast deterministic preflight before expensive work where measured. Keep concurrency. Prefer supported failed-job retry only when prior successful jobs and dependencies remain attestable. Record retry reasons and fix reproducible flakes.
- **Risks** Broad fail-fast can mask native failures. Selective retry and reporting can make obsolete evidence look green. Required status/security failures remain visible.
- **Prerequisites** Observed failed-job policy with exact source/runner/attempt records and approvals for formal flows. Browser diagnostic artifacts must remain sanitized.
- **Complexity** Low to medium, 1–3 engineering days.
- **Acceptance** No loss of required contexts, visible first failure and disposition, demonstrable reduction in discarded Windows work and no regression in release queue behavior.
- **Regression verification** Test known browser focus failure, candidate cancellation cleanup, simultaneous revisions, attempts and dependency jobs, failed scope, merge queue and formal concurrency.
- **Disposition** Open. No retry action was taken by the audit.

Evidence [49518856894](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49518856894) · [49523794854](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49523794854) · [49751035903](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49751035903) · [summary.json](../../evidence/original/2026-12-17/summary.json)

## CI-007 · Private source changes release eligibility, enforcement and compute economics

P1 · Private readiness

**Affected** `packaging/release/destinations.json`, `scripts/release_pipeline.py: preflight, stage and publish`, `.github/workflows/release.yml: release environment`, `.github/workflows/ci.yml: formal-commercial-release`.

- **Root cause** Current release contract requires public source and installer destinations, while Free private visibility removes environment capabilities and the measured public workload exceeds the recurring private allowance.
- **Observed frequency** Applies to every current formal release after a visibility flip. One qualified and published pilot anchors the observed reference.
- **Compute** Observed private-equivalent compute $327.15 gross and $315.15 above Free. Conditional central model $73.67 gross and $61.67 above Free, excluding storage/subscriptions. A cap can halt mandatory work.
- **Elapsed** Owner wait time under a hard block or missing permissions is unbounded. A correct release retains the existing source and Windows critical path.
- **Confidence** High evidence for landed visibility checks and published GitHub limits. Medium projected cost. Provider grant eligibility incomplete.
- **Limits** Actual account plan, remaining entitlement, external app access and 2-core private host throughput are unverified.
- **Proposed correction** Keep GitHub as primary, verify private delivery under accepted #168 or a successor, use least-privilege credentials and confirm exact owner enforcement and budget. Consider external compute only with documented recurring private entitlement and proven moderation overhead.
- **Risks** Release environment and status protections can be lost, source/delivery permissions can diverge and third-party runners expose proprietary inputs. Public fork history survives.
- **Prerequisites** Owner plan, spending and privacy decision. P1.5 acceptance, scope-specific licenses and effective rules. Existing review apps and artifact custody verified separately.
- **Complexity** High, 3–6 engineering days plus owner, P1.5 and provider lead times.
- **Acceptance** Fail-closed policy on a private-compatible reviewed setup, exact owner approval, corresponding-source delivery, exact bytes, least privilege, blocked spend and attributable external checks if any.
- **Regression verification** Wrong visibility, wrong manifest/status, changed SHA, invalid recipient, lost token/environment, interrupted publisher, depleted quota, denied private review app and external-code exposure.
- **Disposition** Open and blocks private migration. No authorization inferred.

Evidence [RELEASE_PROCESS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/d6123faa56532c9d4fd705302fc4bdc5e03f9907/docs/RELEASE_PROCESS.md) · [168](https://github.com/suraj-singh12/sentri-face-edge/pull/168) · [rules-observation.json](../../evidence/original/2026-12-17/rules-observation.json) · [PRIVATE-READINESS.md](PRIVATE-READINESS.md) · [deployments-and-environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)

## CI-008 · Artifact custody and short-term storage need an explicit private budget

P2 · Artifact lifecycle

**Affected** `.github/workflows/ci.yml: uploads`, `.github/workflows/release.yml: checkpoint and recovery`, `scripts/release_pipeline.py: publication_checkpoint and recover`, `.github/workflows/release-candidates.yml`.

- **Root cause** Seven-day checkpoint and engineering artifact lifetimes suit immediate CI review, but retained byte volume, private billing and independent release recovery have different requirements.
- **Observed frequency** 19 sampled runs list 98 artifacts including 13 engineering candidates and two 279 MB formal bundles. No full account storage inventory.
- **Compute** Sampled 1.380 GB listed total over retention windows. Formal upload 0.13 min and publication checkpoint retrieval 0.07 min. Storage capacity and expiry, rather than runner time, are the primary impact.
- **Elapsed** Transfers on #150 are small. Expired sole copies or blocked storage can pause acceptance until original trusted recovery is available.
- **Confidence** High sample sizes and retention declarations. Low account-wide GB-hour projection.
- **Limits** API lists retrievable artifact metadata for sampled runs and can omit expired/deleted objects. Shared Packages usage, cache transfer and manual custody costs are unknown.
- **Proposed correction** Use per-artifact-class retention, preserve persistent checksummed authorized evidence, and credit the #168 receipt-only route only after private origin rollback and byte recovery qualify. Publish exactly existing qualified bytes.
- **Risks** Aggressive retention can strand release recovery or invalidate otherwise eligible reuse. Publishing raw diagnostics risks privacy.
- **Prerequisites** Accepted private checkpoint protocol, documented recipient/access/retention controls, owner acceptance, and baseline GB-hours/bytes ledger.
- **Complexity** Medium, 2–3 engineering days after private eligibility.
- **Acceptance** Demonstrate successful authorized original-byte recovery and publisher resume after source checkpoint expiry, same installer SHA, usable LGPL companion, verified receipt, and storage within effective budget.
- **Regression verification** Test expiry, interruption, tampering, wrong manifest/origin/edition, destination availability, check coverage, replacement-source integrity and diagnostic sanitization.
- **Disposition** Open. Existing exact publication reuse retained. P1.5 changes remain candidate work.

Evidence [49470434833](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49470434833) · [49520869323](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49520869323) · [artifacts.csv](../../evidence/original/2026-12-17/artifacts.csv) · [168](https://github.com/suraj-singh12/sentri-face-edge/pull/168)

## CI-009 · Setup optimization and parallelism need workload-specific evidence

P3 · Scheduling and setup

**Affected** `.github/workflows/ci.yml: frontend, lint-and-browser-smoke and packaging-scope`, `frontend/package-lock.json`, `requirements-release.lock`, `.github/dev-docs-requirements.txt`.

- **Root cause** Isolated jobs repeat some setup while cache layers and parallel ordering preserve troubleshooting and independent status contexts. Runner minutes are concentrated in useful browser and native execution.
- **Observed frequency** 373 browser jobs and 407 frontend jobs were timed. Browser install had 369 step samples. Scope checkout includes full Git history for verified planner comparisons.
- **Compute** Browser install 184.50, npm ci 49.90 and browser pytest 2,335.02 runner-min. Setup caching or lightweight job fusion affects a small share unless originally paid jobs are removed.
- **Elapsed** Expected setup-only gains normally under a minute per eligible revision. Sharding may shorten long browser jobs at higher total runner cost.
- **Confidence** High timing confidence; low next-step improvement until profiled on private hardware.
- **Limits** Cache-hit ratios and separate restore/save cost are not known globally. Browser historical mix includes small smoke and longer operator flows.
- **Proposed correction** Profile expensive fixtures and browser subsets first. Trial selective installs or pinned browser cache only where restore is cheaper than regeneration and matches environment. Keep source checks unless coverage is demonstrably equivalent.
- **Risks** Weak cache isolation, missing browser suites, unstable fixtures, slow startup on private 2-core or doubled effort through higher parallelism.
- **Prerequisites** Reliable step phase telemetry, lock/browser image keys and comparable private hosted benchmark.
- **Complexity** Low to medium, 1–3 engineering days if justified.
- **Acceptance** Matched repeated workloads retain browser node coverage and candid queue/runner metrics. Ship a change only when the measured total benefit meets the milestone target.
- **Regression verification** Cold/warm cache, locked browser runtime, auth and operator paths, setup failure, cache invalidation, per-shard/cumulative coverage and no silent test exclusion.
- **Disposition** Deferred below route, native coverage, installer and private governance work.

Evidence [summary.json](../../evidence/original/2026-12-17/summary.json) · [49767914698](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49767914698) · [ci.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/d6123faa56532c9d4fd705302fc4bdc5e03f9907/.github/workflows/ci.yml)
