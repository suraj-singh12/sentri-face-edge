# Standalone desktop · engineering record (#236)

> **Unreleased, opt-in engineering feature.** Not part of any release or customer download. Browser operation through `run.sh` / `run.ps1` remains the default and the only shipped mode. Since W3 the window can also be built into **unsigned experimental Windows installers** for Edge and Edge Flex; see [packaging](PACKAGING.md). Desktop work integrates on `integration/standalone-desktop`, not dev ([AGENTS.md](../../AGENTS.md#standalone-desktop-integration-owner-approved-2026-12-26)).

[Master #236](https://github.com/suraj-singh12/sentri-face-edge/issues/236) · [W2 closure #248](https://github.com/suraj-singh12/sentri-face-edge/issues/248) · [W3 packaging #249](https://github.com/suraj-singh12/sentri-face-edge/issues/249), [lifecycle #250](https://github.com/suraj-singh12/sentri-face-edge/issues/250), [redistribution #251](https://github.com/suraj-singh12/sentri-face-edge/issues/251) · [Packaging](PACKAGING.md) · [W0.5 #237](https://github.com/suraj-singh12/sentri-face-edge/issues/237) · [W1 #239](https://github.com/suraj-singh12/sentri-face-edge/issues/239) · [W2 #238](https://github.com/suraj-singh12/sentri-face-edge/issues/238) · [Findings](FINDINGS.md) · [Acceptance](ACCEPTANCE.md) · [Offline report](SentriFace-Desktop-W05-W1-W2.html) · [W2 completion report](SentriFace-Desktop-W2-Completion.html) · [W2 closure and W3 report](SentriFace-Desktop-W2-Closure-W3.html) · [Evidence](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25)

## Launch and roll back

| Platform | Desktop window | Browser mode (default) |
|---|---|---|
| Windows x64 | `.\run.ps1 desktop` | `.\run.ps1` |
| macOS Apple Silicon, Linux x64 | `./run.sh desktop` | `./run.sh` |
| Any, explicit | `python scripts/desktop_dev.py --data-dir PATH [--runtime dev\|onnx] [--development-profile civilian\|defence] [--archive ZIP]` | `python -m sentriface.ui ...` |

**Civilian and Defence.** Add `--profile civilian` or `--profile defence` to `desktop`, exactly as for `dev` ([#242](https://github.com/suraj-singh12/sentri-face-edge/issues/242)). The value travels launcher → `desktop_dev.py` → host (`--sentriface-profile`) → `sentriface.desktop_service` (`--development-profile`) and is validated at each step. The backend repeats the eligibility check (unpackaged Git checkout, source edition, licensing unenforced) before it opens any data or key and otherwise stops with the reason `profile`. No licence is read, issued or changed. The host shows the profile only where the interface already does: Settings → License & activation and Notifications.

The first desktop launch downloads Electron 45.8.2 from its official GitHub release into `.desktop-runtime/` (ignored by Git) and verifies the SHA-256 in [runtime.json](../../desktop/runtime.json) before extracting. On a disconnected machine pass `--archive` with the same verified ZIP. Both modes use the same source-development library (`SentriFace-Dev`) but cannot open it at the same time. The second one reports that SentriFace is already open.

**Rollback.** Stop using `desktop`. Nothing in the library changes format. Draft checkpoints are extra protected files under `<library>/drafts/` that browser mode also uses. Delete the `<library>-Desktop` folder to remove the window profile. Reverting this change set removes the host. Browser mode keeps working throughout.

## Architecture

```mermaid
flowchart LR
  subgraph Host[Electron main · desktop/main.cjs]
    P[Request policy<br/>owning window, exact origin, methods, types]
    S[Supervisor<br/>readiness, lock, stop]
  end
  R[Sandboxed renderer<br/>existing React UI<br/>no Node, no preload, no bridge] -->|same-origin fetch| P
  P -->|adds launch proof and media page token| B
  S <-->|stdout readiness · stdin lock / recover / stop / EOF| B[Python child<br/>sentriface.desktop_service]
  B --> A[Unchanged API server<br/>page token, cookie, window, role, licence, models]
  A --> L[(Encrypted library<br/>records, journal, draft checkpoints)]
```

| Component | Responsibility |
|---|---|
| [desktop/main.cjs](../../desktop/main.cjs) | Window, splash, single instance per library, navigation, permissions, downloads, OS lock and suspend, renderer and backend failure handling, safe shutdown |
| [desktop/lib/](../../desktop/lib/) | Pure policy, backend supervisor, profile ownership and sweep, launch configuration, operator copy |
| [desktop_service.py](../../src/sentriface/desktop_service.py) | Starts the existing server on an OS-assigned loopback port behind the launch-proof handler. One readiness record. Waits for durable writes before exit |
| [operator_drafts.py](../../src/sentriface/operator_drafts.py) | Encrypted per-account checkpoints of named interface drafts |
| [DraftRecoveryGate](../../frontend/src/components/DraftRecoveryGate.jsx), [draftCheckpoint.js](../../frontend/src/draftCheckpoint.js) | Restore or discard after sign-in, debounced checkpoints, owner marker |
| [desktop_dev.py](../../scripts/desktop_dev.py) | Verified runtime download and sanitized launch for source development |
| [desktop_acceptance.py](../../scripts/desktop_acceptance.py), [desktop/test/](../../desktop/test/) | Real-window acceptance, fault trials and paired timing |
| [desktop-validation.yml](../../.github/workflows/desktop-validation.yml) | Branch-scoped, read-only hosted-runner validation |
| [desktop_entry.py](../../src/sentriface/desktop_entry.py), [build_shell.py](../../src/sentriface/build_shell.py) | Compiled service entry of the experimental installer and its build marker, rule and executable names |
| [package_desktop_windows.py](../../scripts/package_desktop_windows.py), [desktop/packaging/](../../desktop/packaging/) | Verified runtime, open-codec FFmpeg, ASAR, fuses and version resources (build time only) |
| [SentriFaceEdgeDesktop.iss](../../installer/SentriFaceEdgeDesktop.iss), [desktop-packaging.yml](../../.github/workflows/desktop-packaging.yml), [desktop_installer_qualification.py](../../scripts/desktop_installer_qualification.py) | Experimental installer, its hosted build and its install-to-uninstall qualification |

## Security boundary

- Renderer: `sandbox`, `contextIsolation`, `webSecurity` on; Node integration, preload, webviews, devTools, plugins and spellcheck off. No IPC channel exists. The host only reads lifecycle events and asks the page to lock through a DOM event.
- Requests: an in-memory session allows only the owning window's `http://127.0.0.1:<port>` origin, `GET`/`POST`/`DELETE`, and document, script, style, image, font, fetch and media types. The only document is `/`. Any caller-supplied proof header is replaced. The default and splash sessions refuse everything.
- Backend: refuses any request without exactly one matching proof, the exact `Host` and an absent or exact `Origin`, before routing, including the index, health and media. The existing page token, `HttpOnly SameSite=Strict` cookie, one-window rule, roles, licence and model gates then apply unchanged. The proof grants no data.
- Secrets: the proof and page token travel only on the inherited pipe and in request headers. Media URLs carry no token in the desktop window. The child gets no secret through argv or environment. Interpreter, Electron and Node loader variables are removed.
- Navigation and links: other URLs, redirects, frames, popups and dropped files are refused. External links show a short notice with the address to copy instead of opening another program.
- Permissions: all denied except sanitized clipboard writes from the owning window, which the existing copy buttons use.
- Downloads: only `blob:` URLs created by the owning window, through the native Save dialog with a sanitized name. Nothing opens automatically.
- Inspection: an installed build refuses every command-line argument, including inspection, remote-debugging and Chromium switches, and its fuses disable `ELECTRON_RUN_AS_NODE`, `NODE_OPTIONS` and `--inspect`. See [packaging](PACKAGING.md#security-of-the-installed-build).
- Containment: `--host-resolver-rules`, no proxy and no background networking are mitigations. Operating-system policy is the boundary: the experimental installer adds outbound-block rules for the window and the service, and the service refuses to start without both.
- Live: no endpoint, broker or integration was added. A later separately authorized broker can sit beside the desktop proof without sharing it.

Residual risk: code running as the same user, an administrator or a compromised renderer can still act within the signed-in account. Physical workstation, disk encryption and OS sign-in controls still apply.

## Lifecycle

| Event | Behaviour |
|---|---|
| Launch | Splash, backend start, readiness within 90 s or a reasoned error with Try again (max 3) |
| Second launch | Focuses and restores the existing window. Arguments are ignored |
| Browser mode already holds the library | "SentriFace is already open…" with Close |
| Port 8765 occupied | No effect. The desktop backend uses an OS-assigned port |
| Close last window, Cmd+Q, Windows sign-out, installer | Window hides, backend stops admission and lets admitted writes finish. After 3 s a status window counts the operations still running; after 120 s without progress it explains the delay (support code `drain-slow`). Then exit. No write is cut short |
| Minimize | Keeps running, including backup maintenance |
| Renderer crash | Sessions end, window reloads once behind sign-in. A second crash within 5 min closes safely |
| Backend exit | Window hidden, requests refused. Operator chooses Restart (max 2) or Close. No silent restart |
| Host killed | Backend sees end of input and stops safely. Next launch sweeps profile residue |
| OS lock, suspend, macOS user switch | Page checkpoints and locks, then every session ends. Wake shows sign-in |

## Operator continuity (W2)

Drafts are checkpointed about 1.2 s after each change and before lock or sign-out. After sign-in, if the account has saved unfinished work the window does not, **Restore unfinished work?** offers Restore or a confirmed Discard. Restore reopens the interface exactly. Nothing is confirmed or saved as evidence until **Complete Review**, which keeps its idempotency. Another account's local copy is removed locally. Copies from before this release stay with the first account to sign in, as before. Role changes withhold entries the account may no longer use. Entries expire after 14 days. A library restore discards them.

**Browser to desktop handoff.** A browser user signs in once with this version. Their existing local drafts are checkpointed to their account. The desktop window then offers to restore them after the same account signs in. No browser profile is read. Drafts that never reached a checkpoint, for example from a browser that is not opened again with this version, cannot be transferred and are not claimed as migrated. Browser mode remains available to finish them.

Under a Civilian profile, simulated or licensed, checkpoints and restores apply the Civilian projection but keep the follow-up form's sealed Rank and Country boxes, as browser storage does. A Defence draft therefore survives a Civilian period with its Rank and Country intact. Plaintext Rank and Country are still removed.

Unsupported: an upload in progress, preferences such as sort order, and unsaved text typed in the last ~1 s before a crash.

## Tests

| Layer | Command | Scope |
|---|---|---|
| Host units | `node --test desktop/test/host.test.cjs` | Policy, headers, downloads, switches, readiness, environment, supervisor, profile, configuration |
| Backend | `python -m pytest -q tests/test_desktop_service.py tests/test_operator_drafts.py tests/test_activity_classification.py` | Proof boundary, control channel, drafts, isolation, encryption, inactivity |
| Interface | `npm --prefix frontend test` and `npm --prefix frontend run build` | Existing suite plus rebuilt assets |
| Real window | `python scripts/desktop_acceptance.py --out DIR --cycles 10 [--paired 7]` | Lifecycle, security and the Defence and Civilian workflow journeys. See [acceptance](ACCEPTANCE.md). Needs a desktop session and OS key store |
| Real-time idle lock | `python scripts/desktop_acceptance.py --out DIR --only idle --cycles 0` | Leaves a signed-in window untouched for over 30 minutes with polling. Opt-in because it is slow |
| Packaging contracts | `python -m pytest -q tests/test_desktop_packaging.py tests/test_os_network_policy.py` | Installer identity and rules, build marker, upload restrictions, runtime pins, build tools |
| Installed build | `desktop-packaging.yml` (hosted Windows only) | Install, first launch, refusals, fail-closed rules, reinstall, uninstall. See [packaging](PACKAGING.md#qualification-classes) |

## Remaining qualification and next actions

| Item | Owner | Acceptance criterion |
|---|---|---|
| W3 owner acceptance on Windows 11 ([#250](https://github.com/suraj-singh12/sentri-face-edge/issues/250)) | Owner | [Checklist](PACKAGING.md#windows-11-owner-checklist) completed for the qualified commit with a real licence and models |
| FFmpeg corresponding-source companion ([#251](https://github.com/suraj-singh12/sentri-face-edge/issues/251)) | Release engineer | Companion archive of Chromium `third_party/ffmpeg` at the pinned revision, hashed, before any distribution beyond evaluation |
| Windows 11 VM, standard user, disconnected and monitored network | Desktop and security engineers | No console flash, DPI and Snap, native picker and cancel, OS lock and resume, deny events for every helper |
| Physical 8 GB field PC | Owner and QA | Paired workload and memory envelope agreed before the trial |
| Redistribution clearance | Rights reviewer | Checklist in [findings](FINDINGS.md#e--network-and-dependency-readiness) completed for the exact build |
| W4 controlled transition | Owner | Private pilot, rollback drill, separate release decision |
| macOS packaging and Linux distribution | Later scope | Signed bundle, Keychain, Wayland and X11 |
