# <img src="frontend/public/apple-touch-icon.png" width="36" height="36" align="absmiddle" alt=""> SentriFace Edge

[Owner guides](user-docs/README.md) · [Handoff](docs/HANDOFF.md) · [Operating procedure](docs/SOP.md) · [Project state](docs/PROJECT_STATE.md)

Offline face recognition and photo review for Windows. Compare possible matches, confirm identities and trace connections across Events.

![Windows x64 · CPU only · Commercial pilot](docs/images/platform.svg)

[Overview](docs/PROJECT_OVERVIEW.md#the-project-in-one-paragraph) · [Setup](docs/PILOT.md) · [Releases](#release-history) · [Docs](docs/README.md) · [Security](SECURITY.md)

---

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/compare-dark.webp">
  <img src="docs/images/compare-light.webp" alt="Check a photo with Compare photos open. An operator compares a face in the selected photo with a suggested profile portrait side by side.">
</picture>

<p align="center"><em>Compare photos · Fictional portraits and a synthetic match suggestion.</em></p>

## What you can do

- **Review photos** individually or by folder. Revisit skipped faces before you finish an Event.
- **Manage People** with reference photos, corrections and a history of each person’s Encounters.
- **Explore connections** in Person Graph and World. See the Events, mentions and associations behind a link.
- **Protect your work** with a verified external Safety Copy and a recovery kit.

## Getting started

The Windows x64 Commercial pilot is an **unsigned prerelease**. Customer downloads are pending approval.

1. Check the [Windows prerequisites](docs/PILOT.md#before-you-install). You need a [software licence](docs/LICENSING.md#offline-activation) and your own [two licensed face recognition files](models/MODELS.md#local-setup).
2. Before upgrading, verify a [Safety Copy](docs/PILOT.md#before-you-upgrade). Keep the recovery code separately from the kit and retain the original models and calibration.
3. When an approved installer is available, [verify its checksum](docs/PILOT.md#verify-the-installer) and follow the [installation guide](docs/PILOT.md#install-or-upgrade).

**Windows editions in development.** SentriFace Edge protects the recognition files and settings after you confirm setup successfully. SentriFace Edge Flex lets an administrator replace them or return to a compatible earlier set. Both use your own licensed files and require you to confirm identity decisions. [Choosing an edition and recovering a library](docs/PILOT.md#windows-editions-in-development)

## How it works

<picture>
  <source media="(max-width: 680px)" srcset="docs/images/workflow-compact.svg">
  <img src="docs/images/workflow.svg" alt="Local photos pass through CPU inference and operator review before People and Events are recorded.">
</picture>

Even a strong resemblance can lead to a wrong suggestion. Review each face, then choose **Complete Review** to save the Event and its participants.

### Architecture

The React interface talks to a Python service over loopback. ONNX Runtime runs the face models on the CPU. The service saves confirmed decisions, supporting evidence and an audit entry together in encrypted SQLite. Person Graph and World read the same evidence.

## Release history

**3.2.0 · unsigned Windows x64 pilot awaiting verification.** Edge protects the first activated recognition setup. Edge Flex keeps administrator switching for eligible libraries. Both editions require your own licensed files. Only Edge is intended for customer downloads. See [installer verification](docs/PILOT.md#verify-the-installer) before running Setup.

The [release index](docs/RELEASES.md) covers qualification, known limitations and the status of current and previous customer downloads.

| Windows x64 | Published | Source |
| :--- | :--- | :--- |
| [3.1.0](docs/RELEASES.md#310) · Private pilot | 19 Dec 2026 | [Browse 3.1.0 source](https://github.com/suraj-singh12/sentri-face-edge/tree/588f04728b02132f08fb2aa68bef5ca03d01873e) |

## Developer resources

Source development uses Python 3.12. The default launch uses synthetic recognition. Add `--profile civilian` or `--profile defence` to try either application profile without a licence. Backend CI runs on Windows, macOS and Ubuntu. The pilot installer targets Windows x64 only.

| Guide | What you’ll find |
| :--- | :--- |
| <img src="docs/images/architecture.svg" alt="" align="absmiddle">  **[Architecture](docs/ARCHITECTURE_STATE.md)** | Service boundaries, storage and evidence |
| <img src="docs/images/terminal.svg" alt="" align="absmiddle">  **[Development setup](docs/DEVELOPMENT_MODE.md)** | Run locally on Windows, macOS or Linux, including [Civilian and Defence profiles](docs/DEVELOPMENT_MODE.md#civilian-and-defence-development-profiles) |
| <img src="docs/images/test.svg" alt="" align="absmiddle">  **[Build and test](docs/DEVELOPMENT_MODE.md#build-and-test)** | Rebuild the interface and run local tests |
| <img src="docs/images/release.svg" alt="" align="absmiddle">  **[Release process](docs/RELEASE_PROCESS.md)** | Qualify, archive and distribute a build |
| <img src="docs/images/guide.svg" alt="" align="absmiddle">  **[Documentation index](docs/README.md)** | Product guides and engineering records |

## Security and privacy

Photos and face comparisons stay local. The operating system protects the library key. Keep the workstation locked and secure your [recovery materials](docs/PILOT.md#recover-a-library). See the [privacy guide](PRIVACY.md) for storage and retention details.

Report vulnerabilities privately through the [security guide](SECURITY.md#reporting-a-vulnerability).

## Licence

SentriFace Edge is [proprietary](LICENSE). The [Commercial EULA](EULA.txt) covers the software. See the [third-party notices](THIRD_PARTY_NOTICES.md) and [LGPL source companion](docs/RELEASE_PROCESS.md#lgpl-companion) for dependency licences and corresponding source.
