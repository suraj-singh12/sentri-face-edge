# SentriFace Edge operating procedure

[Instructions](../AGENTS.md) · [Handoff](HANDOFF.md) · [State](PROJECT_STATE.md) · [Owner guides](../user-docs/README.md)

## Ordinary changes

1. Open a self-contained issue. Start an issue-linked branch from verified dev with approved scope. Identify reading requirements in [AGENTS](../AGENTS.md). For campaign changes use the full [campaign workflow](model-neutrality/WORKFLOW.md), original findings and custody records.
2. Compare affected contracts, operator paths and tests. Use [layer-specific CI](ci-efficiency/README.md) and the [development guide](DEVELOPMENT_MODE.md). Use fictional or explicitly authorised data. Preserve evidence by exact revision. Do not hand-edit generated interface assets.
3. Review the complete diff and applicable checks. Keep explicit authority for the exact merge and separate main promotion. Verify both landed trees and explain any differences. Documentation-only work retains the routing check and needs no installer.

## Release boundary

Only an explicit release request starts the [release cut](RELEASE_PROCESS.md#release-cut). Keep private assets, licence material, recognition files, real photos and raw machine records out of Git. Record installed acceptance scope, omissions, custody and published availability separately. For failure preserve the prior assets and consult [interrupted release recovery](RELEASE_PROCESS.md#recovering-an-interrupted-release).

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

**Before work**, read the mandatory records and [live tracker](PROJECT_STATE.md), then [handoff](HANDOFF.md), this procedure, [system map](../user-docs/SYSTEM_MAP.md) and the [owner guides](../user-docs/README.md). Reconcile them with live refs, PRs, issues, the implementation and relevant evidence. Identify design intent, constraints, owners and approvals. Reopen a settled decision only with a recorded reason.

**At each meaningful milestone**, update the owning record. Date the outcome, link evidence and record the decision, rationale, remaining risk and next action. Preserve prior entries. Keep credentials and private data out of Git. Separate proposals from owner approvals, and planned, in progress, blocked and completed work. Track implementation, merge, release, deployment or installation and independent verification separately. Distinguish production from development and software checks from hardware or field acceptance.

**Before handoff**, record results, skipped checks, limitations, dependencies, responsible person and the exact next action with its acceptance criterion. The next agent must be able to resume from this repository alone. **A task is not complete until its relevant project records are current.**
