# CI efficiency and reliability

Follow the [campaign tracker](https://github.com/suraj-singh12/sentri-face-edge/issues/169), the [original audit](https://github.com/suraj-singh12/sentri-face-edge/blob/86f52124adf7adc13f1094cd71ce3951d8b38ac5/INDEX.md) and the [current implementation record](STATUS.md). The evidence branch preserves the nine original findings and is the permanent home for measured comparisons.

## Development qualification

The original scope gate compares the committed checkout against the event base, checks review-branch identity and validates changes to the approval register. Its full backend, frontend, browser and Windows routes detect implementation changes, unknown inputs, dependency drift and packaged-runtime failures. [Release process](../RELEASE_PROCESS.md#development-qualification-141)

For pull requests and ordinary pushes to `dev`, edits to existing regular campaign Markdown and the documentation index can take the docs lane. An edit to the existing, non-executable synthetic checkpoint fixture may take the tooling lane, including when accompanied by these docs. That lane runs the existing Linux release test suite plus the checkpoint fixture checks. The release test implementation itself retains full qualification because it includes a native Windows contract. Creation, deletion, mode and type changes, workflow edits, dependency changes, release code, approvals, distributable content, ambiguous diffs, release branches, and merge queues retain full or conservatively scoped qualification. The scope job emits a `CI_ROUTE` JSON observation with planned reason and tested-tree identity. The exact job conclusion remains authoritative. A failed comparison still fails that gate.

The existing GitHub Actions metadata contains assigned runner, terminal outcome, step timestamps and attempt number. The existing sanitized QA reports include Git tree and, where validated, dependency-cache outcome or candidate archive ID and digest. Use native job metadata and installer log phase markers to measure setup, dependencies, tests, compilation, packaging and upload. A missing cache or artifact field denotes unavailable telemetry.

## Failure and retry

Archive the initial job outcome, exact SHA, attempt, relevant sanitized diagnostics and available artifact identities before considering a retry. Diagnose a failing assertion or a persistent environment error before spending on another attempt. For a transient infrastructure failure, use one justified GitHub failed-job or individual-job retry with the same revision and required dependencies, if all successful evidence remains applicable and retained. Record the classification, reason, scope and every attempt in the issue. A passing retry does not erase the first failure. Superseded PR revisions already cancel independently of release pushes. Preserve fresh qualification for changed inputs, missing evidence, stale artifacts or ambiguous provenance. Follow the release procedure and its separate approval requirements for formal qualification and publication.

## Native platform shadow qualification

The dev backend jobs run the same pytest command and full applicable Linux, Windows and macOS matrix. The shadow plugin records every collected test node and outcome without deselecting tests. It includes test source identities, Git commit/tree, a pinned dependency-lock object, runner image and CPU architecture, and distinguishes declared platform skips from unexplained skips. Parametrized node identities use fingerprints, with argument values and skip text omitted from the artifact.

Only an existing regular-file change confined to frontend source or frontend tests on an eligible verified dev PR/push is nominated for a narrower native lane. The nomination is observational. Any changed test file, new node, unclassified test, sensitive input, unknown path, merge queue, release or packaging obligation keeps the proposed conservative scope. Known native and cross-platform groups, installed and licensing checks, and unresolved contracts remain in the proposal. Chromium-dependent tests also remain required in the proposal because the ordinary Linux backend observation does not execute their opt-in browser paths. Formal release qualification continues the full supported-platform matrix and separate installed test.

The backend QA artifact includes `native-shadow.json` for dev runs. Use `python scripts/compare_native_shadow.py before.json after.json --portable-linux linux.json` after retrieving the exact trusted artifacts. A before-and-after pair needs the same native platform, image, architecture and lock with clean source, and the paired Linux result must have the same after tree and lock. Missing nodes, collection changes, changed outcomes, unexplained skips, and proposed omissions without a Linux pass prevent an equivalence verdict. Prefer naturally occurring qualified events. Require the campaign’s matched shadow sample and explicit archived coverage acceptance before enabling any reductions. For full qualification the existing matrix remains the operational path and rollback reverts the observation code only.


## Owner-controlled dev receipt pilot

This unreleased #174 proposal addresses redundant engineering Windows
packaging without restoring public executable uploads. The current
`dev` branch is unprotected and is not eligible. The formal release and
exact installed artifact still require their own qualification. The
receipt carries the observed installer digest and authenticated source
Actions archive identity; the executable is not recovered or rehashed
on the landing. Explicit owner acceptance of **receipt-only engineering
evidence** is necessary for the pilot. This is not the legacy binary
reuse or customer publication mechanism.

The pilot admits only one exact owner-approved, same-repository merged PR
with an identical tested and landed tree, ordinary `commercial` mode,
no rehearsal, unchanged policy/dependency/package inputs, all eight
original applicable jobs successful on their first attempt, an app-bound
successful `windows-package` check, an unexpired matching archive and an
approved Windows environment. All original checksum, manifest, installed
inspection, lifecycle, native runtime, dependency inventory and provenance
receipts must agree. Git blobs bind the locks; deterministic LF/CRLF checkout
bytes are accepted only when the corresponding receipt and provenance
agree. No archive member is executed or extracted into the workspace.
No source tests are eliminated. A mismatch or missing approval routes to
fresh qualification. The pilot does not apply to dual, rehearsal, release,
main, merge-queue or PR builds.

### Owner prerequisites (after 3.1.0 release)

1. Review and qualify the implementation PR on `dev` before activating
   anything. Its workflow change itself requires fresh qualification.
2. In repository settings, establish separate active rulesets for
   `refs/heads/dev`: restrict updates to the authorized owner through PRs,
   and independently enforce PR review (at least one approval, stale
   reviews dismissed), strict up-to-date `windows-package` checks from
   GitHub Actions, no force-push and no deletion. Do not allow actors to bypass
   the independent review/check/history rules. Verify actual collaborators
   and bypass actors; do not grant rule-administration credentials to CI.
   If these controls cannot be enforced, do not activate. The workflow
   token can read effective rules but cannot independently see all bypass
   actors, so the owner must inspect those separately before each pilot
   approval. The read-only verifier pins effective rules and ruleset edit
   timestamps; changes after producer creation are ineligible.
3. With the owner-authenticated GitHub CLI in a clean checkout of the
   reviewed implementation, obtain the rule fingerprint using
   `python scripts/ci_dev_reuse.py --rules`. Verify that the required
   check app is GitHub Actions. Keep the full owner-reviewed rule record
   in the CI evidence branch, without credentials.
4. Choose one naturally occurring eligible PR after the protection is
   installed. Wait for all its original jobs and independent review to
   pass. Check the exact PR head and base, canonical workflow run, receipt
   archive ID and GitHub SHA-256 digest, and the Windows toolchain
   fingerprint printed by `ci_candidate.py`. Download and inspect only
   the sanitized receipt. Confirm the owner-only merge/review policy and
   exact receipt scope. Set source Actions repository variable
   `DEV_WINDOWS_REUSE_APPROVAL` with the following JSON fields (all
   values shown here are deliberately non-operational placeholders):

   ```json
   {
     "version": 1,
     "owner": "suraj-singh12",
     "owner_reviewed_rules_and_receipt_only": true,
     "base": "full reviewed base Git SHA",
     "head": "full reviewed PR head Git SHA",
     "pr": 0,
     "run_id": 0,
     "artifact_id": 0,
     "artifact_digest": "sha256:GitHub archive digest",
     "environment_sha256": "approved Windows environment SHA-256",
     "rules_sha256": "approved effective rules SHA-256"
   }
   ```

   The variable is an exact, single-PR approval, not a secret and not a
   reusable global enable flag. Keep variable write access owner-controlled.
   Do not automate approval of future runs or substitute a digest from
   an unrelated revision. Merge only the exact approved PR.
5. Verify landed full source checks, the scope summary with original run,
   attempt, artifact and installer digest, the skipped engineering
   producer and successful `windows-package` gate. Clear the approval
   variable and measure matched PR/landing consumption and elapsed time.
   Record refusal cases, measured savings and exact source/receipt identity
   in #174 / the separate CI evidence branch. No savings are claimed until
   a live eligible landing passes.

### Rollback

Delete `DEV_WINDOWS_REUSE_APPROVAL`. Every future applicable dev
landing reverts to fresh qualification immediately. For the current
revision, rerun the full applicable workflow with the variable cleared
and confirm fresh Windows acceptance; do not treat an earlier green
receipt verdict as authority for a subsequent changed revision. A reviewed
revert of the pilot workflow/verifier removes the mechanism entirely.
No change to formal release policy, public payload custody or existing
published bytes is authorized by this pilot.
