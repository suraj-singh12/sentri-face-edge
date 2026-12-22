# SentriFace Edge release index

**3.2.0 · unsigned Windows x64 pilot pending qualification.** [Edge](releases/3.2.0.md) is the customer edition. [Edge Flex](releases/3.2.0-flex.md) stays private. Both require licensed recognition files supplied separately. [Acceptance scope and exclusions](RELEASE_PROCESS.md#320-pilot-acceptance) · [Live qualification record](https://github.com/suraj-singh12/sentri-face-edge/issues/214). No publication date or download is confirmed yet.

[Windows setup](PILOT.md) · [Changelog](../CHANGELOG.md) · [Maintainer checklist](RELEASE_PROCESS.md#release-records)

**Customer availability · 19 December 2026.** The [download site](https://downloads.sentriface.in) shows a holding page. The Windows **current** and **previous** slots are both unavailable. Each requires explicit approval of a version and manifest. Use only an approved customer release for installation. Historical public assets do not automatically fill either slot.

## Planned Windows editions

The two editions are unreleased. Each future formal version pairs SentriFace Edge and SentriFace Edge Flex from one source revision. Only the default edition is eligible for the customer site. The owner retains both. Existing configurable pilots use the Flex upgrade path. [Installation and recovery](PILOT.md#windows-editions-in-development)

## Windows Commercial pilots

Dates refer to publication in UTC. The Windows x64 Commercial pilot is an unsigned prerelease. Signed production qualification has [separate requirements](p14/P14_RELEASE_ACCEPTANCE.md).

| Pilot | Published | Source |
| :--- | :--- | :--- |
| [3.1.0](#310) · Private | 19 Dec 2026 | [Browse 3.1.0](https://github.com/suraj-singh12/sentri-face-edge/tree/588f04728b02132f08fb2aa68bef5ca03d01873e) |

### 3.1.0

The installer contains no model weights. Administrators declare usage rights and verify the original model pair for older libraries. Photo review supports individual files, nested folders and removing a photo from a draft Event. See [setup, upgrade and recovery](PILOT.md).

- **Qualification.** The [formal build](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50343601940) passed. [Installed checks](https://github.com/suraj-singh12/sentri-face-edge/issues/160#issuecomment-7851551590) covered real inference, offline operation, recovery and reboot in a Windows VM. The subsequent [publication run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50473811748) recovered the staged assets, checked the approved manifest and verified the private prerelease.
- **Findings.** An upgrade retained an unused stylesheet. An earlier keyboard focus failure was intermittent. A strict byte comparison of managed backup proof differed after relocation, although authenticated verification passed. The installed record predates publication and retains these findings.
- **Limits.** One embedding space per library, linear search and no migration between spaces. Physical Windows and USB testing, native approximate search, performance parity, capacity and stress coverage remain [deferred](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/docs/model-neutrality/ROADMAP.md#pilot-carryover).

## Source versions and earlier history

A release branch records its own application version. The development value in [the version file](../src/sentriface/_version.py) can therefore differ from a published installer. Use the exact source linked above for reproduction. GitHub’s Releases page shows public repository publications only.

The [annotated v2.0.0 source tag](https://github.com/suraj-singh12/sentri-face-edge/tree/ae1e5fa97f97d2db95fde3ce172e400c7a12d5ab) dates to 17 August 2026 in India. It identifies a source snapshot. The [unreleased engineering log](../CHANGELOG.md#200---unreleased) retains its original scope. Neither establishes a customer release.
