# Release process

How a SentriFace Edge version is built, gated and published. Development CI
(`ci.yml`, `release-candidates.yml`) never publishes; only `release.yml` does.

## Repositories

| Repository | Visibility | Receives |
| --- | --- | --- |
| `suraj-singh12/sentri-face-edge` | public | Source. Commercial release assets. |
| `suraj-singh12/sentriface-edge-installers` | public | The same Commercial release assets, byte for byte. No source. |
| `suraj-singh12/sentriface-edge-research-installers` | private | Research installer and qualification evidence. Builds, qualifies and stages the Research edition itself. |

The list is `packaging/release/destinations.json`. Research models, installers,
caches and logs exist only inside the private repository's runners and releases.
The public workflow sends the private one a commit, a version and its own name,
and reads back the private release's manifest and asset metadata (names, sizes,
hashes). It never downloads a Research installer or model.

The owner confirmed on 2026-12-13 that Research is strictly personal,
non-commercial and owner-only. This is an operating restriction; it does not
verify third-party permission to bundle the model files or satisfy the private
model-permission gate.

## Version authority

`src/sentriface/_version.py` (`APP_VERSION`) is the only version. The application,
API, About screen, diagnostics, executable and installer metadata, file names,
manifests and the `vX.Y.Z` release tag all derive from it. A release branch may
differ from `main` only in that file.

## Publishing a release

1. Merge the integration branch into `main`.
2. `git switch -c release-X.Y.Z origin/main`
3. Set `APP_VERSION = "X.Y.Z"` in `src/sentriface/_version.py`; commit.
4. `git push origin release-X.Y.Z`

The push starts `release.yml`, which stops without publishing anything unless
every step passes:

1. **validate** - branch name matches the configured version, the branch starts at
   the current `main` head and changes only the version file.
2. **preflight** - all three destinations exist with the expected visibility;
   the version is not already published everywhere or claimed by another
   revision. The publication credentials prove write capability by creating and
   deleting a unique empty draft on each destination's default-branch commit.
   Preflight stops if any operation or cleanup cannot be verified. It does not
   create a version tag, upload an asset or publish a release.
3. **commercial** - Windows build and installer acceptance, corresponding-source
   companion, compliance gate (`packaging/compliance/approval-register.json` must have
   no pending release-blocking entry), allowlisted asset assembly.
4. **publish** - asks the private repository to build and qualify both editions
   from the same commit and waits for its manifest; stages drafts in both public
   destinations, downloads and re-hashes every Commercial asset, confirms the two
   copies are identical, then publishes all three (private first).

The private workflow refuses a request unless the commit is the head of
`release-X.Y.Z` in the source repository, the checkout is that commit at that
version, and `research-model-permissions.json` in the private repository records
an owner approval, with evidence, for every model file the Research build bundles.
The first two checks run before any source-repository code does; the third runs
before any model is fetched.

### Resuming a stopped release

Re-run the workflow, or push nothing and use **Re-run all jobs**. An unsigned
rebuild is not byte-identical to the build that was qualified, so a rerun never
rebuilds over existing uploads:

| State left by the stopped run | What the rerun does |
| --- | --- |
| **Re-run failed jobs** in the same run | Uses that run's own build artifact. |
| The public drafts or releases together hold every Commercial asset | Skips the build, downloads those original assets, checks them against their release manifest, completes the missing uploads and publishes. |
| No destination received the full set | Deletes its own unpublished drafts and starts again from one new build. |
| Research draft already staged or published | Verified through its manifest; not rebuilt. |

A published release is never modified or deleted; a different commit or a
version published everywhere is refused. To ship a fix, release a new version.

## Rehearsal

A pull request that touches the release tooling runs validate and the Commercial
build, gates and assembly with no credentials and no publication. Pending
approvals are reported, not enforced, in a rehearsal.
`tests/test_release_pipeline.py` exercises refusal, isolation, recovery from the
original assets and immutability against an in-memory GitHub.

The [fixture-only GitHub rehearsal](https://github.com/suraj-singh12/sentri-face-edge/commit/60a728dc3497acceefad3a5b60b8e9c8eeb4e3a8/checks)
confirmed repository visibility, source and private Research drafts and cleanup,
and acceptance of an intentionally invalid Research dispatch. No model or
installer was transferred. The public installer destination had no default
branch at that time. Recovery and final publication remain simulated.

## One-time owner setup

1. Create public `sentriface-edge-installers` (with a README) and private
   `sentriface-edge-research-installers`.
2. Copy `packaging/release/research-installers/.github/workflows/research-release.yml`
   to `.github/workflows/research-release.yml` in the private repository's default
   branch, and `research-model-permissions.json` to its root. For each model, record
   the permission you actually hold: `status: "approved"`, `permitted_uses:
   ["owner-internal-research-qualification"]`, `approved_by`, `approved_on` and
   `evidence` (where the licence or written permission is kept). Until then the
   private build, and so the whole release, is refused.
3. Create a fine-grained personal access token limited to those two repositories
   with **Contents: read and write** (and **Metadata: read**). No other scope.
4. In `sentri-face-edge`: Settings -> Environments -> `release`. Restrict
   deployment branches to `release-*`, add yourself as required reviewer if you
   want a manual gate, and add the token as environment secret `RELEASE_PUBLISH_TOKEN`.
   An environment secret is not available to pull requests or other branches.
5. Record each approval in `packaging/compliance/approval-register.json`
   (status, approver, date) on the integration branch before merging to `main`.

## LGPL companion

`scripts/build_lgpl_companion_source.py` builds
`SentriFaceEdge-X.Y.Z-LGPL-Corresponding-Source-Windows-x64.zip` with the pinned
sources, the producers' build recipes (`packaging/lgpl`) and replacement
instructions. Every input is verified against `packaging/lgpl/sources.json`.
The archive is published beside the installer in both public destinations.

## Development qualification (#141)

The integration workflow plans against the complete committed base-to-checkout
diff, with rename detection off. Only existing regular files on the reviewed
prose and orchestration lists can take a fast path. Docs check local links and
content. Orchestration runs register checks, version validation and the release
pipeline fixture suite. CI policy, installer, lifecycle and unknown inputs
require full verification. Review workflow and planner changes as security
boundaries. Keep all existing required contexts and verify actual rules before
extending this policy to any other target.

PR rehearsal now consumes the same Commercial bytes as ordinary CI. The
commercial-candidate job runs the locked build, inspections and any applicable
corresponding-source and compliance gates. The windows-package check requires
that job to succeed and verifies the private receipt whenever dual scope is
required. The formal release workflow owns numeric release pushes. Its
publication credentials, draft recovery and production gates remain separate.
On labeled revisions with an identical merge tree, CI selects the exact head.
An independently added label or a different merge tree still requests separate
exact-head qualification.

### Owner setup for private engineering qualification

1. In the private Research repository deploy the engineering-acceptance.yml
   template from packaging/release/research-installers/.github/workflows to
   the default branch. Restrict the engineering-acceptance environment to that
   branch and the owner. Keep the private model permission register there.
   Review the complete candidate and its build code before dispatch. Refuse
   untrusted code, including unreviewed fork code. Only dispatch after verifying
   all applicable model permissions. This is an engineering run with read-only
   repository permissions and no publication.
2. Dispatch at the exact SHA reported by packaging-scope (or the requested
   manual/label SHA). Verify the terminal private job succeeded at that SHA,
   attempt and tree, both installed inspections passed, and the populated
   lifecycle report matches its digest. Copy only the minimal receipt JSON to
   the owner-controlled source Actions variable PRIVATE_ACCEPTANCE. Treat write
   access to this variable as acceptance authority. Clear stale receipts.
3. Re-run the failed verification job. An absent, malformed or different
   receipt blocks dual qualification. No private credentials, installer,
   model bytes or private logs are required in public CI. Keep the integration
   merge blocked until all applicable results are green even where repository
   protection is absent. Check historical public model caches separately.

To roll back, revert scheduling and reuse together while retaining the public
Research guard and private verification. Never re-enable public model acquisition.

### Landed Windows evidence

Only a single owner-merged, same-repository PR with exactly one successful
first-attempt CI run is eligible. The integration push verifies the first
parent, head tree, synthetic merge parents where applicable, SHA, base,
workflow, obligation set, terminal producer and gate results, Actions artifact
ID and digest, lock Git objects, generated assets, environment fingerprint and
individual Commercial hashes. Original checkout attribution is retained.
Archive members are read as data in memory. Engineering CI still runs on the
landed revision. No formal release consumes this optimization.

To enable reuse after reviewing a successful trusted Windows job, compare its
compiler inventory, runner image/version and toolchain with the intended
configuration and set WINDOWS_QUALIFICATION_ENVIRONMENT to the printed
SHA-256 in source repository Actions variables. Refresh only after review.
Clearing the value disables reuse. Missing access, ambiguous PR history,
changed workflow or CI helpers, missing private qualification, expired or
mismatched evidence and unapproved environments require fresh qualification.
Check the scope job summary for original and landed identities. Deployment of
this policy itself requires full validation.
