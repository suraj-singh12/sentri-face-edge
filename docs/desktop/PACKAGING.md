# Experimental Windows desktop installers (#236 W3)

> **Experimental, unsigned engineering builds. Not a release, not a customer download.** The browser-mode installer, its version (2.0.0), its tags and its release process are unchanged. Nothing here is published. Installers are built on demand by CI (and discarded) or by the owner on a Windows PC.

[Tracker #236](https://github.com/suraj-singh12/sentri-face-edge/issues/236) · [Packaging #249](https://github.com/suraj-singh12/sentri-face-edge/issues/249) · [Lifecycle #250](https://github.com/suraj-singh12/sentri-face-edge/issues/250) · [Redistribution #251](https://github.com/suraj-singh12/sentri-face-edge/issues/251) · [W4 pilot #252](https://github.com/suraj-singh12/sentri-face-edge/issues/252) · [Desktop record](README.md) · [Acceptance](ACCEPTANCE.md)

## What is built

| | SentriFace Edge Desktop (Experimental) | SentriFace Edge Flex Desktop (Experimental) |
|---|---|---|
| Installer | `SentriFaceEdge-Desktop-Experimental-2.0.0-<commit12>-x64.exe` | `SentriFaceEdgeFlex-Desktop-Experimental-2.0.0-<commit12>-x64.exe` |
| Install folder | `C:\Program Files\SentriFace Edge Desktop Experimental` | same folder (one edition per PC, like the browser installer) |
| Start menu | **SentriFace Edge Desktop (Experimental)** | **SentriFace Edge Flex Desktop (Experimental)** |
| Window | `SentriFaceEdgeDesktop.exe` (Electron 45.8.2, renamed, fused, unsigned) | same |
| Service | `backend\SentriFaceEdge.exe` (Nuitka, compiled from `desktop_entry.py`, edition `edge`) | same, edition `flex` |
| Registration | Inno AppId `{D3CB9A37-9965-46F6-AD8B-CEA056D940E4}`, `HKLM\Software\SentriFace\EdgeDesktopExperimental` (`Edition`, `Build`) | same |
| Library | `%LOCALAPPDATA%\SentriFace`, the same library as the installed browser edition | same |
| Window profile | `%LOCALAPPDATA%\SentriFace-Desktop` | same |

The experimental identity appears in the installer name and welcome page, the Start menu entry, the window title, the Programs and Features entry (with the build commit), the executable's version resource (`2.0.0 experimental <commit12>`) and the packaged manifest (`channel: experimental`). The application version stays 2.0.0. No tag is created.

**Coexistence with the browser edition.** Both open the same library, so they cannot run at the same time; the second one reports that SentriFace is already open. The desktop installer refuses to install a different edition from an installed browser edition, and never changes the browser edition's folder, registration or firewall rule. Uninstalling either leaves the other working.

## Security of the installed build

| Control | Implementation | Verified by |
|---|---|---|
| No Node in the main process from outside | Fuses: RunAsNode off, `NODE_OPTIONS` off, `--inspect` off | Assembly read-back; installed `ELECTRON_RUN_AS_NODE` and `NODE_OPTIONS` injection create no marker file |
| Only the shipped host code runs | `OnlyLoadAppFromAsar` on, `EmbeddedAsarIntegrityValidation` on, SHA-256 of the ASAR header in the `INTEGRITY/ELECTRONASAR` resource, `default_app.asar` removed | Assembly read-back; installed hashes match the build manifest |
| No debugging or Chromium switches | The installed host refuses every command-line argument before any window or backend exists (`--remote-debugging-port`, `--no-sandbox`, `--proxy-server`, `--sentriface-*`, files) | `desktop/test/host.test.cjs`; installed refusal checks (nothing listening, no backend) |
| Renderer sandbox | `app.enableSandbox()`, sandboxed `BrowserWindow`, no preload, no Node integration, same request policy as source mode | Source-mode acceptance (`renderer_hardening`, `renderer_isolation`) |
| No development use of the installed service | `backend\SentriFaceEdge.exe` refuses `--runtime dev`, `--allow-unpackaged-source-onnx` and `--development-profile` (reason `runtime`), and refuses browser mode entirely (message box, nothing served) | `tests/test_desktop_service.py`; installed refusal checks |
| Offline containment | Two exact-program outbound-block rules for all profiles: `SentriFaceEdgeDesktop-BlockOutbound-Host` (the window and every Chromium child, which run from the same executable) and `SentriFaceEdgeDesktop-BlockOutbound-Backend` | Installed rule inspection |
| Fail closed | The service checks both rules at every start. A missing, disabled or mismatched rule stops it with reason `protection`; the window shows "SentriFace could not confirm its offline protection…" with Close only | Each rule removed in turn on the hosted runner |
| Edition integrity | The window accepts only a service whose readiness reports the edition built into the window (`edition` reason otherwise) | `desktop/test/host.test.cjs` |
| No models, no media codecs | No `.onnx` file; Electron's open-codec `ffmpeg.dll` (`proprietary_codecs=false`) | Payload authorization, installed scan, FFmpeg hash |
| Unsigned | Windows SmartScreen warns on first run. Signing is a W4 entry criterion | Recorded signature status |

Residual risk is unchanged from source mode (code running as the same user or an administrator), plus: unsigned binaries; the runtime's Microsoft signature is invalidated by the resource edits; the per-user window profile is not removed on uninstall.

## Shutdown and "Finishing…"

Closing the window, Windows sign-out, the installer or the uninstaller asks the service to stop. It refuses new work, lets admitted work finish and reports progress. After 3 s the window shows a status window that counts the operations still running; after 120 s without progress it adds "This is taking longer than usual… Support code: drain-slow" and the service logs `desktop-drain-slow`. Database work is never interrupted. A socket that sends nothing for 120 s is dropped. Work that was still queued and not yet admitted when shutdown began (for example a draft checkpoint waiting behind a backup) is refused and the previous checkpoint is kept.

## Build

### In CI

[desktop-packaging.yml](../../.github/workflows/desktop-packaging.yml) runs on pushes that change packaging files on `feature/236-w3-*` and `integration/standalone-desktop`, or on request:

```bash
gh api -X POST repos/suraj-singh12/sentri-face-edge/actions/workflows/desktop-packaging.yml/dispatches \
  -f ref=integration/standalone-desktop -f 'inputs[editions]=["edge","flex"]'
```

Each edition builds on a fresh hosted Windows runner, then [desktop_installer_qualification.py](../../scripts/desktop_installer_qualification.py) installs and exercises it. **The workflow never uploads an installer or any binary**: public-repository artifacts are public. It keeps the build manifest, hashes, inspection and qualification JSON, Inno Setup logs and screenshots of the synthetic first-run screens for 14 days.

### On the owner's Windows PC (private delivery)

There is no private delivery channel for these builds (the private installer repository is not reachable from this automation). The owner builds them locally from the exact commit:

```powershell
# Windows 10/11 x64, Python 3.12 x64, Node.js 22.12+, Git, Inno Setup 7 x64
# (winget install --id JRSoftware.InnoSetup.7 -e --scope machine)
git clone https://github.com/suraj-singh12/sentri-face-edge.git
cd sentri-face-edge
git checkout <commit>                 # the qualified integration/standalone-desktop commit
py -3.12 -m venv $env:TEMP\sfe-release
& $env:TEMP\sfe-release\Scripts\python.exe -m pip install --requirement requirements-release.lock
powershell -NoProfile -File .\build_release.ps1 -Edition edge -DesktopExperimental -UseExistingEnvironment -PythonExecutable $env:TEMP\sfe-release\Scripts\python.exe
powershell -NoProfile -File .\build_release.ps1 -Edition flex -DesktopExperimental -UseExistingEnvironment -PythonExecutable $env:TEMP\sfe-release\Scripts\python.exe
```

The installers and their records are written to `dist\desktop-experimental\<edition>\windows-x64\2.0.0\`. The build refuses a dirty working tree (so the recorded commit is exact) and `-ProductionRelease`. It runs the full backend and frontend suites, compiles the service, smoke-tests it, authorizes the model-free payload, collects licences, assembles the window (`scripts/package_desktop_windows.py`, which downloads and verifies the pinned Electron and FFmpeg archives), compiles `installer/SentriFaceEdgeDesktop.iss`, checks product and version metadata and inspects the result. Compare `SentriFaceEdge*-Desktop-Experimental-*.exe.sha256` and `desktop-build-manifest.json` with the CI record of the same commit: the Electron, FFmpeg and ASAR hashes must match; Nuitka output is not bit-reproducible.

Keep installers out of Git, public releases and public CI artifacts.

## Qualification classes

| Class | What it proves | Where |
|---|---|---|
| Production-candidate installer (this page) | The exact installer installs, starts without a console or browser at the owner-account screen, refuses development and debugging use, fails closed without either firewall rule, closes safely, reinstalls and uninstalls cleanly, keeping the library. 68 of 71 checks per edition at `58e4cc60`; the licence screen after the owner account was not reached (harness gap, see [acceptance](ACCEPTANCE.md#w3--production-candidate-installer-qualification)) | `desktop-packaging.yml`, hosted Windows Server, per edition |
| Synthetic engineering acceptance | The desktop host and workflows in source mode with synthetic recognition, through a debugging channel the installed build refuses | `desktop-validation.yml`, [acceptance](ACCEPTANCE.md) |
| Owner Windows 11 acceptance | Licensed operation, real models, standard user, monitored network, DPI, SmartScreen | [Checklist below](#windows-11-owner-checklist) |

Hosted runners have no licence and no models. Licensed operation, model setup with a real bundle and recognition are therefore not exercised by CI.

## Redistribution inventory

| Component | Version | Source | SHA-256 | Licence | Notice in the install |
|---|---|---|---|---|---|
| Electron runtime | 45.8.2 | `https://github.com/electron/electron/releases/download/v45.8.2/electron-v45.8.2-win32-x64.zip` | `995589212d0daceb6e37e828dcc565765c343aba9bf2b7acbc4f912c8b1be3b3` (zip, 158,598,101 bytes) | MIT | `licenses\desktop-runtime\LICENSE` |
| Chromium | 156.0.8078.159 | inside Electron | inside the zip | BSD-3-Clause and component licences | `licenses\desktop-runtime\LICENSES.chromium.html` |
| V8 | 15.6.75.113-electron | inside Electron | inside the zip | BSD-3-Clause | same |
| Node.js | 24.24.0 | inside Electron | inside the zip | MIT and component licences | same |
| FFmpeg (`ffmpeg.dll`, open codecs) | Electron 45.8.2 build | `https://github.com/electron/electron/releases/download/v45.8.2/ffmpeg-v45.8.2-win32-x64.zip` | zip `4b751554d9d914290c8292622df5997cfa8fd5055b63d1704b601bcf051418f1`; dll `22996d33741bc8eeea2417d739d22b73fe810647303c14b5843196268c8ba4d7` (1,676,288 bytes) | LGPL-2.1-or-later | `licenses\desktop-runtime\FFMPEG.txt`, `LICENSES.chromium.html` |
| Replaced default `ffmpeg.dll` | Electron 45.8.2 | in the Electron zip (3,098,112 bytes, `proprietary_codecs=true`) | recorded per build as `ffmpeg_replaced_sha256` | not shipped | — |
| Service (Python, native wheels) | `requirements-release.lock` | as for the browser installer | `dependency-inventory.json` per build | per package | `backend\third_party_licenses\` |
| Build-only: `@electron/asar`, `@electron/fuses`, `resedit` | 4.3.4, 2.1.3, 3.1.1 | npm, `desktop/packaging/package-lock.json` | lockfile integrity | MIT | not shipped |

**Corresponding source.** Electron and Chromium are permissively licensed. FFmpeg is LGPL: its source is Chromium 156.0.8078.159 `third_party/ffmpeg` (the revision pinned by Chromium's `DEPS`) built with Electron's `build/args/ffmpeg.gn` (`ffmpeg_branding="Chromium"`, `proprietary_codecs=false`, `is_component_ffmpeg=true`). The DLL is loaded dynamically and can be replaced. Before any distribution beyond engineering evaluation, `scripts/build_lgpl_companion_source.py` must be extended to fetch and archive that exact FFmpeg source with its hash, as it already does for the service's LGPL DLLs.

**Open questions for the owner and a rights reviewer** (no clearance is claimed): whether shipping the Chromium licence bundle as-is satisfies every component's attribution for this distribution; the FFmpeg companion-source offer above; whether Electron's bundled `vk_swiftshader.dll`, `dxcompiler.dll` and `d3dcompiler_47.dll` need separate notices beyond `LICENSES.chromium.html`; trademark use of "Chromium" and "Electron" in documentation; export classification of the bundled cryptography (BoringSSL).

## Windows 11 owner checklist

On a Windows 11 x64 PC or VM that can be wiped, signed in as a standard user, with an administrator available for setup:

1. Build or obtain the installer for the qualified commit and compare its SHA-256 with the CI record.
2. Install as administrator. Expect a SmartScreen warning (unsigned). Confirm the Start menu entry and **Apps → Installed apps** entry show "(Experimental)" and the build commit.
3. Open it from the Start menu as the standard user. Expect no console flash and no browser. Expect the owner-account screen on a new library, or sign-in on an existing browser-edition library.
4. Activate a real licence. Install the model bundle through the in-app setup. Confirm recognition on known photos.
5. In **Windows Defender Firewall → Advanced → Outbound rules**, confirm the two `SentriFaceEdgeDesktop-BlockOutbound-*` rules for all profiles. With a network monitor, confirm no outbound connection from either program during a full session.
6. Disable one rule. Start the app. Expect the offline-protection message and no service. Re-enable it (or repair-install).
7. Check high-DPI (150 %, 200 %), Snap layouts, a second monitor, the native file picker and cancel, Windows lock (`Win+L`) and resume, sleep and wake.
8. Start a backup and close the window. Expect "Finishing saving your work…", then the app closes by itself.
9. Reinstall the same build over itself while the app is open. Expect it to close, then to work with the same library.
10. Uninstall from Installed apps. Expect both rules removed and `%LOCALAPPDATA%\SentriFace` kept. Open the browser edition (if installed) on the same library.
11. Record results, the build commit and Windows build number in [#250](https://github.com/suraj-singh12/sentri-face-edge/issues/250).

## Source development commands

| Platform | Desktop window | With a simulated profile |
|---|---|---|
| macOS (Apple silicon) | `./run.sh desktop` | `./run.sh desktop --profile civilian` · `./run.sh desktop --profile defence` |
| Windows x64 | `.\run.ps1 desktop` | `.\run.ps1 desktop --profile civilian` · `.\run.ps1 desktop --profile defence` |

Profiles exist only in unlicensed source development. The installed build refuses them.
