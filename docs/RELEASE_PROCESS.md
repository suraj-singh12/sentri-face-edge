# Release process

How a SentriFace Edge version is built, gated and published. Development CI
runs on PRs and integration pushes. A numeric release candidate must differ
from current main only by its version to enter the Commercial release workflow.
Ordinary engineering builds default to Edge. Each new formal cut requires both Windows BYOM editions.

## Release cut

[Standing instruction #201](https://github.com/suraj-singh12/sentri-face-edge/issues/201)

**Development**

```mermaid
flowchart LR
 A[Issue] --> B[Branch from dev] --> C[Change, docs and tests] --> D[Review PR] --> E[Merge to dev]
```

**Release**

```mermaid
flowchart TD
 A[Review dev and all docs] --> B[Promote and verify main]
 B --> C[Cut branch and qualify once]
 C --> D[Publish and verify private archive]
 D --> E[Activate and verify Windows downloads]
```

The owner command **release cut** requests this whole sequence. One coordinator handles routine steps, reuses evidence and reports only a blocker or the verified result. Discussions and ordinary merges never request a release. Existing exact merge, installed acceptance, environment and publication controls apply. Never infer approval from a successful job.

1. Reconcile live work with the intended scope. Review all affected guides, README, pilot, release index, changelog, licensing and support before promotion. Include the intended version in the four versioned entry points checked by the coordinator. Label pending facts accurately. Use the normal reviewed dev → main PR. Verify the landed tree and checks. Stop for unrelated changes, missing rights or incomplete acceptance.
2. From a clean trusted checkout of that exact main, the owner-side coordinator creates the final version commit and only then creates its branch. A single push event starts formal CI. Keep original assets and every historical owner release indefinitely. Never use expiring receipts as the archive.
3. Independent installed acceptance supplies a private record for the exact draft. The coordinator checks the run and bytes, dispatches the existing publication workflow, reads back every published asset, stages a Worker version and checks the bindings. It switches traffic only after successful private verification. It hashes all enabled downloads and checks disabled slots. On verification failure it attempts to restore and verify the previous Worker version. On interrupted or ambiguous deployments inspect live traffic before proceeding.
4. Record the acceptance, publication run, verified pins, deployment IDs and checksums in permanent evidence. Reconcile the owner index and public availability in a reviewed documentation-only follow-up through dev and main. Verify clean state. Never rewrite historical release branches.

### Coordinator setup and rehearsal

Status: pending live rehearsal. Do not enable unattended delivery until a controlled qualification has proved private readback, Worker staging, activation and rollback. No deployment runs on PRs. Keep the existing manual procedure below for recovery.

Use a trusted macOS or Linux owner workstation with Python 3.12, Git, authenticated GitHub CLI for source refs and dispatch, Wrangler 4 on PATH and the existing dedicated downloads Worker. Supply INSTALLER_READ_TOKEN with private installer read access including draft visibility, CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN for Worker versions and deployments through a local secret store. Keep the Worker's existing GITHUB_TOKEN secret in Cloudflare. Never expose secrets to PR jobs. Use a single coordinator and exclude concurrent manual edits.

Read-only main check and offline tests:

```sh
python3 scripts/release_cut.py "$VERSION" "$MAIN_SHA"
python3 -m unittest discover -s tests -p test_release_cut.py
node --test tests/downloads.test.mjs
```

For an authorized cut only, the coordinator runs:

```sh
python3 scripts/release_cut.py "$VERSION" "$MAIN_SHA" --execute --await-receipt "$RECEIPT"
```

Use a new path outside the checkout in an owner-only directory. The independent acceptance operator writes a mode-600 JSON file atomically from actual evidence. This trusted local handoff is not a signature. The receipt check relies on POSIX file ownership and mode, so the coordinator stops on Windows before reading it. Never accept a receipt from a PR or generate approvals from CI status. Required fields:

| Field | Value |
| --- | --- |
| commit, run, manifest_sha256 | Exact release SHA, formal push run ID and SHA-256 of release-manifest.json |
| flex_manifest_sha256 | SHA-256 of the matching private Edge Flex manifest |
| installed, evidence | `{"edge":"pass","flex":"pass"}` and permanent acceptance reference for both installers |
| publication_approved, customer_approved | Separate recorded owner decisions, both true for automated delivery |
| prior | Exact current slot object or an empty object in verification mode |
| retain_latest_as_previous | True only if the current latest is approved for rollback |

The wait ends after two hours. If acceptance or publication is still pending, inspect existing runs and resume with --accepted in place of --await-receipt. Resume requires both live slots to match the receipt’s prior state or its full approved target. Reconcile any missing or unexpected previous download before continuing. Never recut. Without either option --execute only creates the branch. The coordinator does not merge PRs, perform Windows acceptance, manufacture approvals or edit release history. The release coordinator remains responsible for those checks and final documentation.

## Repositories

| Repository | Visibility | Receives |
| --- | --- | --- |
| `suraj-singh12/sentri-face-edge` | public | Source and CI evidence only for new releases. |
| Commercial installer origin | private | Sole Commercial origin for qualified drafts and approved prereleases. |

The destination list is `packaging/release/destinations.json`. Preserve all
historical releases, tags and their original evidence.

See the [release index](RELEASES.md) for published versions, exact source revisions and customer availability.

## Release records

Use the [3.1.0 entry](RELEASES.md#310) as a worked example. Start each release note with the version, edition, platform, channel and publication date in UTC. Describe changes, prerequisites, upgrade and recovery steps, known findings and deferred coverage. Link the exact source, formal run, installed acceptance, publication result and approved availability. Mark pending steps explicitly.

| When | Responsible person and record |
| --- | --- |
| Branch cut | The maintainer records the release SHA and version-only diff against the promoted source. Check the README, release index, changelog, pilot guide and model instructions against the candidate. |
| Qualification | The reviewer records the formal run and attempt, manifest and installer digests, installed matrix, failures and deferrals. Keep original evidence and acceptance decisions. |
| Private publication | The owner approves the exact manifest. The maintainer records the publish run, private prerelease status and asset readback in the owner archive. Update the public history with the publication date. |
| Customer decision | The owner approves each slot separately. After route verification the maintainer updates the public availability, setup instructions and release note together. Repeat on withdrawal or rollback. |

Before merging, check all version links, render both themes at desktop and phone widths, and validate local targets and sections with the existing [documentation checker](../scripts/ci_plan.py). Compare the live customer routes and public Releases page against the wording. Keep the [documentation acceptance gate](model-neutrality/WORKFLOW.md#documentation-acceptance) for every candidate.

### Owner archive and retrieval

With authorized access, open **Releases** at the private Commercial origin. Locate the exact version and edition, including historical entries. Keep a newest-first private index with a link to each retained release, publication date, platform, source SHA, formal run, manifest digest and a row per asset with filename, size, SHA-256 and last verification result. Record restricted engineering provenance separately. Keep operational links in the private index.

1. Match the source, edition and version against the accepted formal record. Retrieve the release manifest and compare its full SHA-256 against the independently approved digest.
2. Retrieve the listed assets from that same release. Compare the complete file set, sizes and SHA-256 values, including the installer, sidecars, notices, terms and LGPL companion. Record the date and outcome. Preserve discrepancies for owner review.
3. Keep the original assets at the origin. CI artifacts and receipts can expire. Neither a temporary artifact nor a new build replaces a retained release.

## Paired Windows editions (unreleased)

Use one version-only branch, one checkout and one APP_VERSION. Run the Commercial qualification below for each installer. The Windows job removes the installed Edge application before checking Flex. Both use the same Commercial AppId and install location. Incompatible cross-edition upgrades stop at Setup. Upgrade earlier configurable pilots through Flex.

| Product | New installer | Build directory under dist | Private release |
| --- | --- | --- | --- |
| Edge | SentriFaceEdge-X.Y.Z-x64.exe | windows-x64/X.Y.Z | vX.Y.Z |
| Edge Flex | SentriFaceEdgeFlex-X.Y.Z-x64.exe | flex/windows-x64/X.Y.Z | owner-X.Y.Z, permanently unpublished |

For a local rehearsal run `powershell -File build_release.ps1 -Edition edge -RecordPayload` and repeat with `-Edition flex` on the same clean checkout. Use separate inspection, lifecycle and assembly directories as in the [formal workflow](../.github/workflows/release.yml). Verify each installer and its installed application against the corresponding provenance and runtime edition. Verify both source archives independently even when they share a filename. Keep release notes in docs/releases/X.Y.Z.md and docs/releases/X.Y.Z-flex.md. Exclude private products, archive locations and engineering records from customer files.

Retain each complete distribution in its own release, including checksums, provenance, licence, notices and corresponding source. The owner draft binds the release revision and both manifest digests. Review both installed records and digests, including old-copy recovery, compatible upgrade, wrong-edition refusal and the protection matrix. Preserve both private checkout records, indexed by the public provenance digest. Stop if either edition fails. Recover an interrupted upload only from the exact qualified files. Preserve incomplete drafts for reconciliation if the originals are unavailable.

The #201 coordinator requires the [paired acceptance update](issue-205.md) before the first cut. The private acceptance record needs `installed` results of `{"edge":"pass","flex":"pass"}`, `manifest_sha256` for Edge and `flex_manifest_sha256` for Flex, plus the release SHA, run, evidence and explicit approvals. Verify readback before publication and again before customer activation. Only the Edge manifest digest goes into the customer pin. Never publish the owner draft.

### 3.2.0 pilot acceptance

The owner authorized an unsigned Windows x64 BYOM pilot under #201 and #214. This scope supersedes earlier checklists for 3.2.0 only.

| Check | Disposition |
| --- | --- |
| Authenticode | Excluded. Keep unsigned pilot warnings, SHA-256 and provenance checks. |
| Upgrade from published 3.1.0 | Waived and unverified. Reinstall and simulated downgrade checks provide different evidence. |
| Second host | Excluded. No cross-machine claim. |
| Licensed matching and real-photo operator workflow | Unverified. No owner-supplied evaluation licence, recognition files or photos. Product licence enforcement and human confirmation remain mandatory. |
| Same-machine recovery | Required for each edition. The installed lifecycle exercises Safety Copy restore, encrypted export, kit recovery into a fresh directory and restart on the same host. |
| Release evidence | Require both exact installers, lifecycle records, licence refusal, edition identity, weight-free payloads, compliance and both manifest digests. Review independently before completing the private receipt. |

Record omissions explicitly with the receipt evidence. An installed pass applies only to the in-scope checks. Keep the private readback and customer verification gates. Never enable historical 3.1.0 as a rollback download. Preserve the verified prior Worker configuration even when both slots are empty.

### Installed release acceptance

`scripts/windows_release_acceptance.py` runs the release-only installed checks on a disposable Windows host as administrator. Keep the inputs JSON, licence token, recognition files and photos outside the checkout. Each run writes a JSON report of hashes, counts and outcomes. A report counts as release evidence only with `"status": "PASS"` from the exact cut installers.

```powershell
# Admit the published pilot by its trusted manifest (name, size and SHA-256).
python scripts/windows_release_acceptance.py verify-installer --installer SentriFaceEdge-3.1.0-Commercial-x64.exe --manifest release-manifest.json
# Genuine upgrade: populate the pilot, refuse Edge, upgrade through Flex, compare state.
python scripts/windows_release_acceptance.py upgrade --prior-installer SentriFaceEdge-3.1.0-Commercial-x64.exe --prior-manifest release-manifest.json --edge-installer SentriFaceEdge-X.Y.Z-x64.exe --flex-installer SentriFaceEdgeFlex-X.Y.Z-x64.exe --inputs C:\private\inputs.json --workspace C:\private\upgrade --report C:\private\upgrade.json
# Licensed recognition with operator finalization, per edition, from a clean host.
python scripts/windows_release_acceptance.py recognition --edition edge --installer SentriFaceEdge-X.Y.Z-x64.exe --inputs C:\private\inputs.json --workspace C:\private\edge --report C:\private\edge.json
```

The inputs file declares `authorization`, `license_token_file`, `models` and `replacement_models`; a release run refuses to start without them. Each model entry has `detector`, `recognizer`, optional `calibration`, their `*_sha256` values and an `install` usage declaration with `"accept_responsibility": true`. `photos` lists `known` enrollment and query pairs, `unknown` photos and `multi_face` photos. Every face must be decided before the review can be completed. Edge must refuse replacement and rollback; Flex must replace and switch back. `--attach URL` exercises the harness against a running source server and reports only `HARNESS-ONLY`. The installed lifecycle invokes `scripts/check_installed_recovery.py` for same-machine recovery. The licensed and genuine-upgrade commands above apply when included in the release scope. The owner removed second-host recovery from the release requirements on 2026-12-21.

Keep the original 3.0.0 and 3.1.0 Commercial filenames and manifests for verification and recovery. They are ineligible for customer slots. Check the [release index](RELEASES.md) for availability.

## Version authority

`src/sentriface/_version.py` (`APP_VERSION`) is the only version. The application,
API, About screen, diagnostics, executable and installer metadata, file names,
manifests and the `vX.Y.Z` release tag all derive from it. At the branch cut, a release branch may
differ from its approved `main` base only in that file. Later development
can move ahead independently. The installer tag belongs at the private origin.

## Commercial pilot qualification and publication

After owner approval, promote the qualified integration revision to `main`.
Create `release-X.Y.Z` from the current `main` head, change only
`APP_VERSION` in `src/sentriface/_version.py`, then push the release branch.

1. The CI graph runs the platform, frontend, browser and asset checks. A qualifying
   release push selects the formal Commercial route and leaves the engineering
   installer job skipped. Validation checks the exact release ref, version,
   current release head and ancestry from `main`. Any existing source tag
   `vX.Y.Z` must resolve to that exact release commit. A conflicting
   historical tag stops the run before a build or draft. Resolve the version
   decision with the owner and preserve historical Git refs.
2. The `release` environment checks the Commercial approval register, the
   private installer repository and effective release write access before installer
   preparation. The disposable permission drafts from #140 use unique tags and
   must be verified as removed. The approval register references the private
   Commercial Order for the licensor identity and authority. See the
   [licensing review](LICENSING.md).
3. One Windows job uses the pinned dependencies and tests, compiles a model-free
   AMD64 application, produces and independently qualifies Edge and Flex in sequence.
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
4. The release push stages the exact assets in separate private drafts. Repeat installed acceptance on both.
   The source run retains a manifest receipt. With authorized origin access,
   download the complete draft and verify the installer hash before manual VM
   acceptance. Record the release commit, qualification run ID, installer and
   manifest SHA-256, and the genuine licence, model-ready offline operation,
   upgrade, repair, downgrade refusal, data preservation and recovery results.
   Use a disposable Windows fixture and keep the checkpoint for the review and
   publication window.
5. After separate owner approval of both exact manifests, open Actions → **Commercial release** → **Run workflow**
   and select `release-X.Y.Z`. Enter the successful CI run ID and the approved
   SHA-256 of the Edge `release-manifest.json`. The workflow checks the CI producer,
   exact commit, current release head and reviewed manifest. Its existing
   publish job reads back and hashes the staged files before publishing the
   private prerelease. It has no build step.

## Permanent owner retention

Keep every published version, edition and platform indefinitely, including
withdrawn releases. The approved private origin holds the original named
assets, source association, version and digests. Preserve installers, application
bundles and packages, checksums, manifests, dependency inventories, SBOMs,
provenance, compliance evidence, corresponding source, licences, notices and
release notes whenever produced. Preserve historical distribution copies too.
Never replace, expire or delete these records. A rebuild cannot recover an original.

Formal Commercial staging reads back every distribution asset and the separate
engineering provenance. It also verifies the original GitHub Actions ZIP digest
and passing run, source, check and platform for each backend and frontend report.
It retains those four ZIPs plus the exact release manifest in a permanent private
qualification draft per version, run and staging attempt. The draft body records
the source and SHA-256 inventory. Keep this draft unpublished. Publication reads
the latest attempt for the approved run back from private storage, verifies its
inventory and compares the manifest again. A missing, ambiguous or mismatched
record stops the operation. On retries, recover expired reports from the verified
private archive for that run and match any surviving digest. If staging was
interrupted, a new attempt can reuse a complete archive with the identical
recorded inventory. Publication requires a complete latest attempt. Keep
earlier attempts intact. Ordinary diagnostics and source receipt copies may expire.

Record each release in the private chronological index with the platform,
edition, date, source, formal and publication runs, approval, release and evidence
links, file names, sizes, digests and retrieval result. Keep original installed
acceptance records in controlled custody. Recheck the complete inventory after
publication and before reuse. Retain the archive branch and all evidence drafts
independently of access to the two customer slots. Withdrawal changes only
the approved customer pins. Require separate owner approval to activate either
slot. Apply equivalent retention checks before authorizing another edition or platform.

## Distribution privacy

Starting with 3.1.0, identify Suraj Singh as licensor and Windows publisher.
Use the [branded download site](https://downloads.sentriface.in) for approved customer distribution.
Check the branded routes and preserve upstream attribution, licence links,
recipes and corresponding source.

Keep the build's private/engineering-provenance.json in controlled storage.
Formal staging archives and reads it back in a separate permanent private
draft tagged `engineering-<public provenance SHA-256>`. Never publish that
draft. Publication verifies the archived record against the public sidecar.
Routine PR and manual CI produce disposable checks only. Preserve any
non-formal candidate selected for acceptance on the controlled Windows guest.
The public sidecar retains the source commit and artifact digests. Branch and
checkout tags stay with engineering. Clean installation checks scan the
installed resources including the uninstaller. Assembly and publication
check the installer, public sidecars, notes and LGPL ZIP entries for internal
references. Inspect the rendered installer and actual release text as well.
Preserve the published assets and historical verification records.

## Install or upgrade an existing Windows installation

Check [customer availability](RELEASES.md) first. Once approved, download the Commercial x64 installer, checksum and companion source from the
same pilot release. Compare the installer's SHA-256 with `SHA256SUMS.txt` using
`Get-FileHash -Algorithm SHA256`. The pilot installer is unsigned. Verify the
download before running it. For a supported upgrade, make a verified Safety
Copy, keep its recovery kit and close SentriFace Edge. Run the new installer
over the existing installation using the same Windows account and install
location. Retain the existing data directory and verify the licence, model
readiness and operator records after startup. A Safety Copy excludes model
files. Keep your licensed BYOM files separately and select both again after
recovery onto a fresh installation.

For the 3.1.0 pilot, retain the original
calibration and independent evidence linking the model pair to the library
before upgrading. After a restore, a populated legacy library may pause
recognition even after you select both files. Follow the
[verified library procedure](../models/MODELS.md#library-model-identity)
before activating the pair. Leave recognition paused if the evidence is missing.

## Private Research continuity

The owner disabled the private workflow. Historical repository records and
permission declarations remain in custody. The development branch builds only
model-free BYOM installers. Existing per-user model authority and
lawfully held local model files stay available. Legacy bundled sibling
files are left in place and have no automatic import path.

[Historical permission-gate documentation](https://github.com/suraj-singh12/sentri-face-edge/blob/8693894654d2e2a77d7d44a349a2c21b54d63b2a/docs/LICENSING.md#private-research-model-permission-gate)
· [Historical release process](https://github.com/suraj-singh12/sentri-face-edge/blob/8693894654d2e2a77d7d44a349a2c21b54d63b2a/docs/RELEASE_PROCESS.md#private-research-qualification-and-publication)
· [P1.4](https://github.com/suraj-singh12/sentri-face-edge/issues/165)

## Recovering an interrupted release

| State | Recovery |
| --- | --- |
| Publication stops after qualification | Dispatch with the original successful run, release ref and owner-approved manifest hash. Compare the source receipt when retained. The private checkpoint and approved digest remain mandatory after receipt expiry. |
| Complete private draft or prerelease | Recover and verify every asset. A qualification retry uses these bytes. A publication retry verifies an already published release without mutation. |
| Partial private upload | Preserve the draft. Resume staging only from the identical qualified directory. If unavailable, stop for owner reconciliation and fresh qualification before accepting any replacement bytes. |

Keep the release branch on its qualified SHA throughout recovery. Publication
rechecks the branch head before staging and before changing each release's
visibility. Release jobs serialize mutations per workflow. GitHub can replace
a queued run with a newer one, so inspect the intended version and rerun its
original still-current revision if needed. Never rewrite a published asset.
Use a new release version for a changed candidate.

## Owner setup

1. Keep the installer repository private with a default branch. Protect the
   source repository's release environment and limit it to approved release
   branches. Configure RELEASE_PUBLISH_TOKEN there for the installer repository
   alone with Contents read/write and Metadata read. Source Actions uses read
   access. The disposable write probe runs during formal preflight.
2. Keep the Worker secret GITHUB_TOKEN exclusively in Cloudflare with
   read-only Contents for that installer repository. The publication workflow
   and Worker use independent credentials.

### Branded downloads

The [Worker module](../packaging/release/downloads.mjs) handles GET on
`https://downloads.sentriface.in/latest/<filename>` and
`https://downloads.sentriface.in/previous/<filename>`.

For initial verification deploy the module to **sentriface-downloads** on the
existing custom domain with its read-only secret. Leave DOWNLOADS_ENABLED
and APPROVED_RELEASES unset. The root retains the holding page. GET
`https://downloads.sentriface.in/verify-checksum` must return 200 with
`verified: true`, the exact version pinned in the [verification fixture](../packaging/release/downloads.mjs) and SHA-256
`2e41c42fcfab3f79d0c5b860e774aadd89acef22192c690954d46aa94f91a154`.
This checks private repository metadata, the pinned release manifest and
the actual 1,006 checksum bytes. A failure returns 502. A repeated check
may return 429 during the 60-second cooldown at that Cloudflare location.
Wait 60 seconds before retrying. Both download
prefixes must return 404, including requests for SHA256SUMS.txt.

After separate owner approval of customer access, configure APPROVED_RELEASES
as JSON text and set DOWNLOADS_ENABLED to the string `true` in the same
deployment. The root lists the configured slots and links to the installer,
notices, checksums and corresponding source. This retires the verification endpoint. Remove the flag to
restore verification mode. For the first approved Edge release, set only latest.version and latest.sha256 to the approved version and formal manifest digest. Omit previous. Later, retain only a previously approved protected Edge version in previous. Verify the paired owner archive for each proposed pin.
Test both prefixes after deployment. Expect 404 for every unconfigured slot.
Use this configuration template only after replacing X.Y.Z and the digest placeholder with the approved version and 64-character lowercase manifest SHA-256.

```json
{"latest":{"version":"X.Y.Z","sha256":"REPLACE_WITH_APPROVED_MANIFEST_SHA256"}}
```

If verification fails, remove both variables together and redeploy verification mode. Confirm the holding page and 404 on both download prefixes. Preserve the private release, provenance and observed hashes. Reopen access only after resolving the discrepancy and reconfirming approval. Never roll back to a historical public asset.
The handler checks the published prerelease, pinned manifest and GitHub
asset digests before streaming. It withholds drafts and unlisted files.
It checks small responses before delivery. For large binaries, it checks any
upstream length header, hashes incoming chunks with Workers DigestStream and withholds
the last chunk until the digest and total length match. A stream error can leave
a partial file. Check the complete download against its approved checksum.
The first pin leaves previous unavailable until another release is approved.

Treat each Windows slot as an independent version and manifest pin. GitHub Latest, publication order and CI completion never select either slot. For a distribution rollback, require owner approval of the exact replacement pin and verify every asset again, or withdraw access using the procedure above. Changing a download route cannot downgrade an installed library. Setup refuses in-place downgrades.

Verify each slot by downloading release-manifest.json without redirects,
checking its approved SHA-256 and comparing every listed download's size and
SHA-256. Check SHA256SUMS.txt, installer, EULA, notices and corresponding
source on each route. Record actual results before closing publication.
Run `node --test tests/downloads.test.mjs` for local routing fixtures.

## LGPL companion

`scripts/build_lgpl_companion_source.py` builds
`SentriFaceEdge-X.Y.Z-LGPL-Corresponding-Source-Windows-x64.zip` with the pinned
sources, the producers' build recipes (`packaging/lgpl`) and replacement
instructions. Every input is verified against `packaging/lgpl/sources.json`.
Downloads retry rate limits and temporary server or network failures with bounded
exponential backoff that honours `Retry-After`; a permanent error fails at once.
The archive is published beside the installer through each approved branded route.

## Development qualification (#141)

The [CI routing guide](ci-efficiency/README.md#development-qualification) explains the complete committed comparison, local Markdown checks and protected inputs. All configured targets share the documentation-only path. Verify every side of an addition, deletion or rename. The Linux router records the tested tree and route. An unverifiable dev comparison fails the scope gate. Verified dev/main application changes run the affected backend and/or frontend and browser suites. Owner-side coordinator changes run their offline tests. Packaging inputs, installed-runtime and security contracts, and workflow changes retain applicable Windows qualification. Formal releases still run full engineering and Windows qualification, and keep the existing approvals and custody procedure. Validate the approval register whenever it changes. See the [standing layer policy](ci-efficiency/README.md#owner-approved-layer-routing-208).

A verified documentation edit on a release branch skips builds. For other
pushes to a numeric release branch, compare the candidate against current
main, including when an unqualified branch incorporates newer main commits.
Formal qualification requires main ancestry and a version-only difference.
Keep qualified release refs fixed for publication and recovery.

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

Historical reuse on `v2-hardening-followups` requires the original binary
artifact. New evidence-only uploads cannot satisfy that check and fall back
to fresh qualification. Dev always generates fresh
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
