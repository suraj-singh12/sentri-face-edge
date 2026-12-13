# Release process

How a SentriFace Edge version is built, gated and published. Development CI
(`ci.yml`, `release-candidates.yml`) never publishes; only `release.yml` does.

## Repositories

| Repository | Visibility | Receives |
| --- | --- | --- |
| `suraj-singh12/sentri-face-edge` | public | Source. Commercial release assets. |
| `suraj-singh12/sentriface-edge-installers` | public | The same Commercial release assets, byte for byte. No source. |
| `suraj-singh12/sentriface-edge-research-installers` | private | Research installer and qualification evidence. Builds the Research edition itself. |

The list is `packaging/release/destinations.json`. Research models, installers,
caches and logs exist only inside the private repository's runners and releases.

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
2. **preflight** - all three destinations exist with the expected visibility and
   write permission; the version is not already published or claimed by another revision.
3. **commercial** - Windows build and installer acceptance, corresponding-source
   companion, compliance gate (`packaging/compliance/approval-register.json` must have
   no pending release-blocking entry), allowlisted asset assembly.
4. **publish** - asks the private repository to build both editions from the same
   commit, waits for its Research draft, stages drafts in all three destinations,
   downloads and re-hashes every asset, confirms the two Commercial copies are
   identical, then publishes all three.

Re-running a stopped release for the same commit resumes the existing drafts.
A published release is never modified; a different commit or a published
version is refused. To ship a fix, release a new version.

## Rehearsal

A pull request that touches the release tooling runs validate and the Commercial
build, gates and assembly with no credentials and no publication. Pending
approvals are reported, not enforced, in a rehearsal.
`tests/test_release_pipeline.py` exercises refusal, isolation, partial-publication
recovery and immutability against an in-memory GitHub.

## One-time owner setup

1. Create public `sentriface-edge-installers` (with a README) and private
   `sentriface-edge-research-installers`.
2. Copy `packaging/release/research-installers/.github/workflows/research-release.yml`
   to `.github/workflows/research-release.yml` in the private repository's default branch.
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
