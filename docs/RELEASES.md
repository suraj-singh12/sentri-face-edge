# SentriFace Edge release index

[Windows setup](PILOT.md) · [Changelog](../CHANGELOG.md) · [Maintainer checklist](RELEASE_PROCESS.md#release-records)

**Customer availability · 19 December 2026.** The [download site](https://downloads.sentriface.in) shows a holding page. The Windows **current** and **previous** slots are both unavailable. Each requires explicit approval of a version and manifest. The earlier public installer remains visible on GitHub for historical reasons. Use only an approved customer release for installation.

## Windows Commercial pilots

Dates refer to publication at the indicated destination, in UTC. Both are unsigned x64 prereleases. Signed production qualification has [separate requirements](p14/P14_RELEASE_ACCEPTANCE.md).

| Pilot | Published | Source |
| :--- | :--- | :--- |
| [3.1.0](#310) · Private | 19 Dec 2026 | [Browse 3.1.0](https://github.com/suraj-singh12/sentri-face-edge/tree/588f04728b02132f08fb2aa68bef5ca03d01873e) |
| [3.0.0](#300) · Public | 15 Dec 2026 | [Browse 3.0.0](https://github.com/suraj-singh12/sentri-face-edge/tree/461759dbd62420e599a00ce7f2e028488594ec3f) |

### 3.1.0

The installer contains no model weights. Administrators declare usage rights and verify the original model pair for older libraries. Photo review supports individual files, nested folders and removing a photo from a draft Event. See [setup, upgrade and recovery](PILOT.md).

- **Qualification.** The [formal build](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50343601940) passed. [Installed checks](https://github.com/suraj-singh12/sentri-face-edge/issues/160#issuecomment-7851551590) covered real inference, offline operation, recovery and reboot in a Windows VM. The subsequent [publication run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50473811748) recovered the staged assets, checked the approved manifest and verified the private prerelease.
- **Findings.** An upgrade retained an unused stylesheet. An earlier keyboard focus failure was intermittent. A strict byte comparison of managed backup proof differed after relocation, although authenticated verification passed. The installed record predates publication and retains these findings.
- **Limits.** One embedding space per library, linear search and no migration between spaces. Physical Windows and USB testing, native approximate search, performance parity, capacity and stress coverage remain [deferred](https://github.com/suraj-singh12/sentri-face-edge/blob/588f04728b02132f08fb2aa68bef5ca03d01873e/docs/model-neutrality/ROADMAP.md#pilot-carryover).

### 3.0.0

The original Commercial pilot used operator-supplied models and included the matching LGPL source companion. It predates the 3.1.0 library verification screen. Preserve the original model files, settings and independent evidence linking them to the library before any upgrade.

The [formal build](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49470434833), [Windows VM acceptance](https://github.com/suraj-singh12/sentri-face-edge/issues/150#issuecomment-7731768718) and [publication and readback](https://github.com/suraj-singh12/sentri-face-edge/issues/150#issuecomment-7732336784) apply to this pilot alone. The historical public record covers two then-public destinations. The installer origin is now private. Before 3.0.0 can occupy either customer slot, it requires privacy and compliance review and separate owner approval.

## Source versions and earlier history

A release branch records its own application version. The development value in [the version file](../src/sentriface/_version.py) can therefore differ from a published installer. Use the source links above for reproduction. GitHub’s Releases page shows public repository publications only.

The [annotated v2.0.0 source tag](https://github.com/suraj-singh12/sentri-face-edge/tree/ae1e5fa97f97d2db95fde3ce172e400c7a12d5ab) dates to 17 August 2026 in India. It identifies a source snapshot. The [unreleased engineering log](../CHANGELOG.md#200---unreleased) retains its original scope. Neither establishes a customer release.
