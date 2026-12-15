# Release process

How a SentriFace Edge version is built, gated and published. Development CI
runs on PRs and integration pushes. A numeric release-branch push calls the public Commercial release workflow. The owner dispatches Research from its private repository.

## Repositories

| Repository | Visibility | Receives |
| --- | --- | --- |
| `suraj-singh12/sentri-face-edge` | public | Source. Commercial release assets. |
| `suraj-singh12/sentriface-edge-installers` | public | The same Commercial release assets, byte for byte. No source. |
| `suraj-singh12/sentriface-edge-research-installers` | private | Research installer and qualification evidence. Builds, qualifies and stages the Research edition itself. |

The destination list is `packaging/release/destinations.json`. The source
workflow has credentials only for the two public Commercial destinations.
The private workflow consumes the published Commercial reference using public
read access. Restricted models, Research installers, and private evidence stay
inside the private repository. Owner-only use does not supply third-party
permission to download, bundle or host the weights.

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
   Installed inspection compares the payload with the build inventory. The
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
   drafts. It has no build step. Research has a separate gate.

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

## Private Research qualification and publication

Deploy the reviewed `research-release.yml` template to
`suraj-singh12/sentriface-edge-research-installers`. Use the default branch
and a private `research-release` environment restricted to the owner. The
owner dispatches the workflow with the full release-branch SHA and version
after recording permissions for both exact model hashes. The workflow rejects
a stale source ref and checks repository identity, privacy, the owner dispatch,
checkout and model register before accessing model inputs.

1. Read both public Commercial releases. Verify the matching SHA, version,
   markers, complete asset digests and manifest. Download the original
   Commercial bytes. The inventory inside the release manifest records the
   model-free payload from the original build. It remains available with
   the public installer after the temporary Actions checkpoint expires.
2. On the disposable Windows runner, recover those files from the installed
   Commercial package and verify each hash. Keep installer-specific files
   out of the shared payload. Package the Research installer privately from
   those exact application bytes, plus the permitted weights. The private
   build reuses the qualified runtime and inventory and does not compile the
   application or build another Commercial installer.
3. Inspect both exact installers. Check the Research weights against their
   approved identities and run the populated, model-dependent dual lifecycle.
   Verify first-start provisioning, Research repair and restart, switching back
   to Commercial, licence enforcement, the firewall policy and data retention.
   The lifecycle binds both installer digests and the shared application
   digest.
4. Verify the current private permissions and release head again. Stage and
   verify the Research installer and its manifest in the private repository.
   Only the private workflow can publish the Research pilot prerelease. Fixture runs exercise the gates
   against an in-memory GitHub. They cannot attest this real-model acceptance.

## Recovering an interrupted release

| State | Recovery |
| --- | --- |
| Commercial publish stops and the qualification run still holds its artifact | Rerun the failed publication job or dispatch it again with the same release ref, qualification run ID and approved manifest SHA-256. |
| Commercial drafts or publications together hold the complete set | Recover those bytes, verify the manifest, complete missing uploads, and promote any verified drafts. |
| Commercial checkpoint expired and both destinations hold only incomplete drafts | Rerun the formal qualification. Preflight discards only matching unpublished drafts. Manually accept the fresh bytes and approve their new manifest hash. A foreign draft, published corruption or unexpected assets stop recovery. |
| Private manifest and matching Research installer already uploaded | Dispatch again for the same version and current SHA. Verify the exact private bytes and model permissions, recover the checksum if needed, and finish the original release. |
| Private draft interrupted before the verified installer and manifest were uploaded | A fresh private qualification is required. A matching, incomplete draft can be replaced after it passes. |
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
2. Keep the Research repository, Actions, and assets restricted to the owner.
   Deploy the template and the model-permission register. Leave both rights
   entries pending until the evidence covers the exact weights and intended
   private operations. See [licensing](LICENSING.md).
3. Use the historical #139 disposable probe evidence as a record of that
   configuration. Review current repository protections and environments
   before authorizing a formal run. This implementation's new publication and
   recovery paths are rehearsed with synthetic fixtures.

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
context reflects Commercial qualification for the selected route. A broad
scope still retains the private qualification obligation for Research. The
status of that obligation does not control the Commercial check.

Labeled integration revisions with identical merge and head trees can select
the exact head in the same Commercial run. For dev, this handoff also requires
matching event checkout and merge parents and a same-repository PR. Both
workflows use the same check for open, synchronize and reopen. Independent
label events, forks and different trees retain the exact-head Commercial path.
For private
engineering work, the owner can separately deploy `engineering-acceptance.yml`
on the private default branch, restrict its environment and dispatch an exact
reviewed SHA after model approval. A successful private engineering receipt
stays private and does not qualify formal publication.

Revert publication scheduling and its workflows as a unit if it regresses.
Disable further release pushes first and retain the landed public acquisition
guard. Existing released assets stay immutable. Resume a partial release only
with the compatible edition workflow and its original exact assets.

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
