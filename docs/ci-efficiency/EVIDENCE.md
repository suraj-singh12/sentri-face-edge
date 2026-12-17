# Permanent evidence and comparison protocol

The [original packet](../../evidence/original/2026-12-17/README.md) includes sanitized run/job/step and selected asset metadata, test inventory, classifier replay, settings observations, case identifiers, calculation scripts and SHA-256 checksums. The tracker links the original commit. This provides immutable Git object identities and an operating policy for append-only history. Server-enforced protection of the evidence ref is outside this audit scope.

## Custody

Use `evidence/remediations/CI-###/YYYY-MM-DD/<workload>/` for incremental records. Append correction manifests and point them to superseded observations. Keep living docs and status updated while pinning originals. Compare a report SHA before accepting it. Preserve actual attestation, build digest, report digest, first attempt, logs/source provenance and the concise failure summary when authorized. For private or expired material record public-safe IDs, their hashes, approval scope and an authorized retrieval location. Avoid tokens, signed URLs, private repository names, user data, paths, model or licence contents and raw biometric/control samples.

## Matched comparison

1. Pre-register the finding IDs, hypotheses, safety gates, selected workload strata and those outside the comparison. Include routine portable, frontend/operator, docs/tooling, sensitive native, installer-sensitive, identical-tree landing, failure/retry and formal release when applicable.
2. Pin original and new workflow/helper/test source, Git commit and tree, event and base, PR review and landed head, dependency lock hashes, runner labels/architecture/image/toolchains, OS versions, cache keys and warm/cold condition, artifact IDs/digests, qualification and policy versions. Record time and runner specs. Apply normal review and owner requirements before treating a run as accepted.
3. Pair equivalent workloads and scope. Verify actual collected and executed test nodes, skip/xfail reasons, fixture/seed/platform and runtime identity, failure classes, native and installed checks, release approval, owned recovery and exact artifact hashes. Record distinct inputs, unequal CPU/RAM, changed test definitions, runner images, history depth, scope/additions or cache state as potential confounders.
4. Sum started/completed job intervals per OS and attempt, including failed and cancelled assigned work. Report queue/approval waits, run end-to-end time, critical path, lower/upper bounds and timed steps independently. Do not add individual parallel job durations to infer wall time. Record first-attempt results, stop/retry policy, elapsed from initial queue through accepted final status, and recompute private cost from rounded job minutes plus separate GB-hours. Show medians, ranges and sample counts. Use p95 only at n≥20 with matched composition and sufficient variety.
5. Calculate hierarchical savings on the intersection of workloads. Attribute removed runs to scope/concurrency first, removed jobs to lane selection next, removed duplicate producers to reuse, then per-survivor duration and storage improvements. Compare total baseline to final observed workload once. Do not add separate overlap claims or compare different cohorts as if paired.
6. Verify discovered Windows-only cases, compare unexpected skipped tests and escaped-failure risk, test rollback and decline permanent credit when any required gate or provenance is weaker. Record non-comparable or partial results and residual uncertainty.

## Remediation record template

| Field | Entry |
| --- | --- |
| Finding and original baseline | CI-ID, pinned original evidence and checksum |
| Authorization and scope | Approved decision, implementation issue and PR, environment/scope approval |
| Revisions | Reviewed head, tested checkout/tree, landed commit/tree, relevant workflow/recipe and inputs |
| Before and after | Run IDs/attempts, workload class, minutes by OS/job, critical path, elapsed, failure and cancellation counts |
| Capacity and artifacts | Actual and rounded minutes, private SKU valuation, shared quota assumptions, GB-hours, sizes/digests, retrieval |
| Coverage and reliability | Node and skip deltas, OS contracts, regression and escapes, installed and release acceptance |
| Interpretation | Comparable or reason held, overlapping changes, verified savings and residual risk |
| Verification and disposition | Reviewer/owner authority, preserved evidence checksum, rollback and open follow-up |

Store dated corrections and new evidence by commit. An immutable baseline will remain directly reachable even as living records change.
