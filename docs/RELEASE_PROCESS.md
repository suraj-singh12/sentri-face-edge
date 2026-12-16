# Release process

How a SentriFace Edge version is built, gated and published. Development CI
runs on PRs and integration pushes. A numeric release-branch push calls the public Commercial release workflow. The development branch builds one model-free BYOM installer.

## Repositories

| Repository | Visibility | Receives |
| --- | --- | --- |
| `suraj-singh12/sentri-face-edge` | public | Source. Commercial release assets. |
| `suraj-singh12/sentriface-edge-installers` | public | The same Commercial release assets, byte for byte. No source. |

The destination list is `packaging/release/destinations.json`. The source
workflow has credentials only for the two public Commercial destinations.

## Version authority

`src/sentriface/_version.py` (`APP_VERSION`) is the only version. The application,
API, About screen, diagnostics, executable and installer metadata, file names,
manifests and the `vX.Y.Z` release tag all derive from it. A release branch may
differ from `main` only in that file.

## Commercial pilot qualification and publication

After owner approval, promote the qualified integration revision to `main`.
Create `release-X.Y.Z` from the current `main` head, change only
`APP_VERSION` in `src/sentriface/_version.py`, then push the release branch.

1. The CI graph runs the platform, frontend, browser and asset checks. A numeric
   release push selects the formal Commercial route and leaves the engineering
   installer job skipped. Validation checks the exact release ref, version,
   current release head and ancestry from `main`. Any existing source tag
   `vX.Y.Z` must resolve to that exact release commit. A conflicting
   historical tag stops the run before a build or draft. Resolve the version
   decision with the owner and preserve historical Git refs.
2. The `release` environment checks the Commercial approval register, both
   public destinations and effective release write access before installer
   preparation. The disposable permission drafts from #140 use unique tags and
   must be verified as removed. The approval register references the private
   Commercial Order for the licensor identity and authority. See the
   [licensing review](LICENSING.md).
3. One Windows job uses the pinned dependencies and tests, compiles a model-free
   AMD64 application, produces one Commercial installer and qualifies it.
   The checked-out Commercial policy authorizes runtime paths, selected locked
   library bytes, tracked UI assets and the collected license closure before
   packaging. Clean installed inspection verifies expected bytes and refuses
   unlisted payload files. Formal assembly binds that inventory to the same
   installer and installed inspection. The
   Commercial lifecycle checks licensing, the offline firewall rule, clean BYOM
   startup, repair, uninstall, reconnection and downgrade refusal. The formal
   gate also verifies LGPL corresponding source, third-party notices and the
   release approvals. This workflow publishes unsigned pilot assets only as
   GitHub prereleases and never selects them as the latest release. The
   canonical release follows the separate exact-tag, Authenticode, and
   disposable-host requirements in [P14 release acceptance](p14/P14_RELEASE_ACCEPTANCE.md).
4. The release push stores the exact assets in `commercial-release-assets`.
   Download that checkpoint and verify the installer hash before manual VM
   acceptance. Record the release commit, qualification run ID, installer and
   manifest SHA-256, and the genuine licence, model-ready offline operation,
   upgrade, repair, downgrade refusal, data preservation and recovery results.
   Use a disposable Windows fixture and keep the checkpoint for the review and
   publication window.
5. After acceptance, open Actions → **Commercial release** → **Run workflow**
   and select `release-X.Y.Z`. Enter the successful CI run ID and the approved
   SHA-256 of `release-manifest.json`. The workflow checks the CI producer,
   exact commit, current release head and reviewed manifest. Its existing
   publish job reads back and hashes the staged files before publishing both
   drafts. It has no build step.

## Distribution privacy

Starting with 3.1.0, identify Suraj Singh as licensor and Windows publisher.
Use https://sentriface.in and https://downloads.sentriface.in for customers.
Check both destinations and redirects before publication. Preserve upstream
attribution, licence links, recipes and corresponding source. GitHub controls
the hosting page, repository identity and automatic source links.

Keep the build's private/engineering-provenance.json in controlled storage.
The public sidecar retains the source commit and artifact digests. Branch and
checkout tags stay with engineering. Clean installation checks scan the
installed resources including the uninstaller. Assembly and publication
check the installer, public sidecars, notes and LGPL ZIP entries for internal
references. Inspect the rendered installer and actual release text as well.
Preserve the published 3.0.0 assets and historical verification records.

## Install or upgrade an existing Windows installation

Download the Commercial x64 installer, checksum and companion source from the
same pilot release. Compare the installer's SHA-256 with `SHA256SUMS.txt` using
`Get-FileHash -Algorithm SHA256`. The pilot installer is unsigned. Verify the
download before running it. For a supported upgrade, make a verified Safety
Copy, keep its recovery kit and close SentriFace Edge. Run the new installer
over the existing installation using the same Windows account and install
location. Retain the existing data directory and verify the licence, model
readiness and operator records after startup. A Safety Copy excludes model
files. Keep your licensed BYOM files separately and select both again after
recovery onto a fresh installation.

For development builds with library model verification, retain the original
calibration and independent evidence linking the model pair to the library
before upgrading. After a restore, a populated legacy library may pause
recognition even after you select both files. Follow the
[verified library procedure](../models/MODELS.md#library-model-identity-on-the-p13-development-branch)
before activating the pair. Leave recognition paused if the evidence is missing.

## Private Research continuity

The owner disabled the private workflow. Historical repository records and
permission declarations remain in custody. The development branch builds only
the model-free BYOM installer. Existing per-user model authority and
lawfully held local model files stay available. Legacy bundled sibling
files are left in place and have no automatic import path.

[Historical permission-gate documentation](https://github.com/suraj-singh12/sentri-face-edge/blob/8693894654d2e2a77d7d44a349a2c21b54d63b2a/docs/LICENSING.md#private-research-model-permission-gate)
· [Historical release process](https://github.com/suraj-singh12/sentri-face-edge/blob/8693894654d2e2a77d7d44a349a2c21b54d63b2a/docs/RELEASE_PROCESS.md#private-research-qualification-and-publication)
· [P1.4](https://github.com/suraj-singh12/sentri-face-edge/issues/165)

## Recovering an interrupted release

| State | Recovery |
| --- | --- |
| Commercial publish stops and the qualification run still holds its artifact | Rerun the failed publication job or dispatch it again with the same release ref, qualification run ID and approved manifest SHA-256. |
| Commercial drafts or publications together hold the complete set | Recover those bytes, verify the manifest, complete missing uploads, and promote any verified drafts. |
| Commercial checkpoint expired and both destinations hold only incomplete drafts | Rerun the formal qualification. Preflight discards only matching unpublished drafts. Manually accept the fresh bytes and approve their new manifest hash. A foreign draft, published corruption or unexpected assets stop recovery. |
| Both copies in an edition already published correctly | Verify the bytes and finish without an upload, build or publication mutation. |

Keep the release branch on its qualified SHA throughout recovery. Publication
rechecks the branch head before staging and before changing each release's
visibility. Release jobs serialize mutations per workflow. GitHub can replace
a queued run with a newer one, so inspect the intended version and rerun its
original still-current revision if needed. Never rewrite a published asset.
Use a new release version for a changed candidate.

## Owner setup

1. Keep the Commercial installer repository public with a default branch.
   Configure the source repository's `release` environment for approved
   release branches. Set `RELEASE_PUBLISH_TOKEN` to a fine-grained token for
   the public installer repository with Contents read/write and Metadata read.
   The source destination uses its own Actions token. Remove private access
   from the old shared publication credential.
2. Review current repository protections and environments before authorizing
   a formal run. Historical #139 disposable probes record the earlier configuration.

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

For the model-neutrality campaign, [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156)
routes ordinary PRs targeting `dev` and pushes to `dev` through the same workflow.
On dev, only edits to the finite set of campaign Markdown, contributor guidance
and the documentation map can use the docs lane. The planner checks the
committed paths and validates the changed records and their local links.
Local links to Markdown files or directory READMEs must resolve to the named
section when they include one. The dev scope job installs the hash-pinned GFM renderer from
`.github/dev-docs-requirements.txt` independently of the application and
release toolchains.
Adds, deletes and file-type changes do not qualify for that lane. Mixed and
unknown changes use full engineering checks and the applicable native scope.
A comparison without verifiable dev event identity fails the scope gate and
requests full qualification; it cannot waive approval-register validation.
Topic and evidence pushes do not start ordinary CI.

PR rehearsal consumes the same Commercial bytes as engineering acceptance.
Commercial lifecycle and native checks apply to packaging candidates. A release
rehearsal also checks payload identity and LGPL compliance and assembles a
manifest marked ineligible for publication. The stable `windows-package`
context reflects Commercial BYOM qualification. The planner's historical
broad-impact classification still selects full qualification for lifecycle,
security and installer changes.

Labeled integration revisions with identical merge and head trees can select
the exact head in the same Commercial run. For dev, this handoff also requires
matching event checkout and merge parents and a same-repository PR. Both
workflows use the same check for open, synchronize and reopen. Independent
label events, forks and different trees retain the exact-head Commercial path.

Revert publication scheduling and its workflows as a unit if it regresses.
Disable further release pushes first and retain the landed public acquisition
guard. Existing released assets stay immutable. Resume a partial release only
with the approved public workflow and its original exact assets.

### Landed Windows evidence

The reuse route stays on `v2-hardening-followups`. Dev always generates fresh
qualification when packaging is required, even if the repository has an
approved environment fingerprint. A later, separately authorized rollout
would require verified effective branch protection and required check
provenance, enforceable owner-only merge authority, an approved Windows
environment, and proof of the exact candidate, producer and artifact lineage
below. An unavailable or ambiguous prerequisite requires a fresh run.

Only a single owner-merged, same-repository PR with exactly one successful
first-attempt CI run is eligible. The integration push verifies the first
parent, head tree, synthetic merge parents where applicable, SHA, base,
workflow, obligation set, terminal producer and gate results, Actions artifact
ID and digest, lock Git objects, generated assets, environment fingerprint and
individual Commercial and lifecycle hashes. Original checkout attribution is retained.
Archive members are read as data in memory. Engineering CI still runs on the
landed revision. No formal release consumes this optimization.

To enable reuse after reviewing a successful trusted Windows job, compare its
compiler inventory, runner image/version and toolchain with the intended
configuration and set WINDOWS_QUALIFICATION_ENVIRONMENT to the printed
SHA-256 in source repository Actions variables. Refresh only after review.
Clearing the value disables reuse. Missing access, ambiguous PR history,
changed workflow or CI helpers, expired or
mismatched evidence and unapproved environments require fresh qualification.
Check the scope job summary for original and landed identities. Deployment of
this policy itself requires full validation.
