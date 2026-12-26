# W0.5 · Desktop feasibility findings resolved

[Desktop record](README.md) · [Issue #237](https://github.com/suraj-singh12/sentri-face-edge/issues/237) · [W0 evidence at c5cc246f](https://github.com/suraj-singh12/sentri-face-edge/tree/c5cc246faf3855addcd296c25588ee2d75fe2b06/docs/desktop-feasibility/w0)

Baseline: dev `c00984fead5d4dbcacf1b29b383813fab08b44bc` (same tree as main `cf8aec1b`). The W0 experiment branches were read, not merged. Their fixed credentials, synthetic lab server, path-based passive rule and automation stayed behind. Only these patterns were reused after review: launch proof plus exact authority, stdin end-of-input as the stop signal, in-memory partition, the media-token header move, and the in-process acceptance entry.

## A · Draft loss

**Reproduced.** W0 recorded the loss on Windows and Linux ([records](https://github.com/suraj-singh12/sentri-face-edge/blob/c5cc246faf3855addcd296c25588ee2d75fe2b06/docs/desktop-feasibility/w0/evidence/debian-interactive.jsonl)). The W1 acceptance scenario `restart-restore` reproduces it again on the new host before offering the W2 checkpoint: after restart the window's own copy of the Event draft is absent (`before-restore.local = false`).

**Cause.** The interface keeps unfinished work in `localStorage` under `sentriface.*` keys through [usePersistentState](../../frontend/src/hooks/usePersistentState.js) and [useFollowupDraft](../../frontend/src/hooks/useFollowupDraft.js). Lock survives because the keys outlive the unmounted workspace. Browser restart survives only because browser mode always uses port 8765 and a persistent browser profile. The desktop window uses an in-memory partition and an OS-assigned port. Either change alone discards the copy. Persisting the partition would write the same values to disk in plaintext, so it was rejected.

| Interface state | Baseline location | Lock | Browser restart | Desktop restart (W0) | After W2 |
|---|---|---|---|---|---|
| People, Events, confirmed decisions, journal | Encrypted library | Kept | Kept | Kept | Unchanged |
| Per-face review decisions and staged review media | Encrypted library (`photo_reviews`) | Kept | Kept | Kept but unreachable: the review reference lived only in `sentriface.recognize.result` | Reference checkpointed |
| Check a photo result, selected face, gallery, target person | `localStorage`, plaintext | Kept | Kept | **Lost** | Checkpointed |
| Event draft: place, occasion, notes, mentions | `localStorage`, plaintext | Kept | Kept | **Lost** | Checkpointed |
| Follow-up person details | `localStorage`; rank and country sealed to the installation key | Kept | Kept | **Lost** | Checkpointed, still sealed |
| Review photos session, grouping, selection, accepted flag | `localStorage` | Kept | Kept | **Lost** | Checkpointed |
| Reference photo commands | `localStorage` | Kept | Kept | **Lost** | Checkpointed |
| Upload in flight | React memory | Lost | Lost | Lost | Unchanged. Select the photo again. Staged server files follow existing cleanup |
| Preferences: sidebar, sort, quality filter, toast position | `localStorage` | Kept | Kept | Reset | Not drafts. Reset per desktop launch |

**Second defect found.** The baseline keys are not account-scoped. On a shared browser profile the next account to sign in reopens the previous account's unfinished work. W2 corrects this with an owner marker and per-account checkpoints. Recorded on [#238](https://github.com/suraj-singh12/sentri-face-edge/issues/238) because it is in that scope.

**Design adopted for W2.** Debounced checkpoints of the named keys to one protected file per account in the library, AES-GCM through the existing [protected file format](../../src/sentriface/secure_files.py), key derived from the library storage key, owner from the session, capability per entry, 14-day expiry, discard on library restore, fail-closed on unreadable files. No schema change. Restore is an explicit choice and only reopens interface state.

## B · Inactivity locking

**Reproduced and corrected.** Every authenticated request refreshed the 30-minute idle clock except `/api/auth/status` and `/api/auth/window`. The administrator backup refresh (`GET /api/backups` every 120 s) and queue progress (`GET /api/queue-progress` every second during a scan) therefore kept unattended sessions open, and a 403 for a role without the capability still refreshed it.

| Request | Trigger | Baseline | Now |
|---|---|---|---|
| `GET /api/auth/status` | Load, focus, visibility, after errors | Passive | Passive |
| `POST /api/auth/window` heartbeat | Every 15 s | Passive | Passive |
| `GET /api/backups` | Every 120 s for backup roles | **Activity** | Passive |
| `GET /api/queue-progress` | Every 1 s during a scan | **Activity** | Passive |
| `GET /api/health` | Public, no session | None | None |
| Desktop supervision | stdin pipe, no HTTP | n/a | None |
| Draft checkpoint after typing | Operator edit | n/a | Activity |
| Draft checkpoint on page exit | Automatic | n/a | Declared background |
| Any other request | Operator action | Activity | Activity |

`X-SentriFace-Activity: background` lets the interface declare timers. It can only withhold a refresh. [Tests](../../tests/test_activity_classification.py) fail four of four on the baseline and pass after the change: classifier, every role at 29 then 31 minutes, re-lock and stale cookie rejection, and a real-clock run with the idle limit shortened to 2.4 s while polling continues.

**Addendum · 26 December 2026.** The [independent review and the real-time idle trial](ACCEPTANCE.md#26-december-2026--w2-completion-after-the-242-merge) found two more automatic requests that counted as activity, both now passive:

| Request | Trigger | Before | Now |
|---|---|---|---|
| `GET /api/license/status` | Window gains focus, licence expiry | Activity | Passive on the server, declared background |
| `POST /api/drafts` checkpoint | Interface state written, including right after sign-in | Activity | Declared background, unchanged values not resent |

A signed-in administrator window left untouched on Windows then locked at 30.2 minutes with every one of 138 API requests automatic, and was still signed in at 28 minutes.

## C · Chromium profile lifecycle

The desktop profile is `<library>-Desktop` beside the library, never a browser profile. It is created only empty or adopted only with its marker, set to mode 0700 on POSIX, and swept at startup and after shutdown, except the marker, window bounds and Chromium's own singleton lock entries. The app session is in memory with its HTTP cache disabled. The default session refuses every request. Crash reporting is not started. See [profile.cjs](../../desktop/lib/profile.cjs).

W0's eight residual files are explained by Chromium state written after the quit callback: `Local State`, `Preferences`, network state and storage bookkeeping for the unused default session. The acceptance run inventories names and sizes after every launch, scans the profile, the library and host stderr for the draft canary and password, and checks the next launch sweeps residue after an abnormal host kill. Results: [acceptance record](ACCEPTANCE.md#profile-and-secrets). No secure-erasure claim is made.

## D · Synthetic review timing

One controlled Windows comparison: same runner, same revision, one warm-up per arm, then seven pairs with alternating order, each arm on its own disposable library with the same generated image. Each upload is split into total UI latency and server-plus-transport time from Resource Timing of `/api/*` requests. The first upload in each launch is excluded as warm-up. Results and interpretation: [acceptance record](ACCEPTANCE.md#paired-windows-comparison). Recognition thresholds and behaviour were not changed.

## E · Network and dependency readiness

**Containment evidence reused.** W0 showed renderer allowlisting, zero DNS sends after the resolver rule on Debian, and two scoped Windows Firewall program rules that left loopback working. None of that is OS-level denial proof. The W1 host keeps the same mitigations and adds a refused default session.

**Windows controls still required (W3).** Add the desktop executable path to [Install-OfflinePolicy.ps1](../../packaging/windows/Install-OfflinePolicy.ps1). Chromium's renderer, GPU, utility and crashpad roles run from the same executable, so one program rule covers them. Verify ActiveStore after install and reboot. Apply Electron fuses at packaging: RunAsNode off, NODE_OPTIONS off, CLI inspect off, embedded ASAR integrity on, only load app from ASAR on, file-protocol privileges off. Rename the executable and ship the backend from protected Program Files. Repeat W0's disconnected and monitored-network trials on a Windows 11 VM.

**Redistribution and corresponding-source checklist** for Electron 45.8.2 (Chromium 156.0.8078.159, the current stable line on 18 December 2026, with 44 and 43 still supported). Engineering checklist, not legal clearance.

| Component in the archive | Obligation to verify before any distribution | Official source |
|---|---|---|
| Electron (`LICENSE`, MIT) | Ship the licence text | [v45.8.2 release](https://github.com/electron/electron/releases/tag/v45.8.2) |
| Chromium and bundled third parties (`LICENSES.chromium.html`) | Ship the notice file unchanged with each build | Included in the pinned archive |
| FFmpeg (`ffmpeg.dll`, `libffmpeg.so`) | LGPL corresponding source for the exact Chromium revision, build configuration, replacement instructions. Add to the [LGPL companion](../RELEASE_PROCESS.md#lgpl-companion) | [FFmpeg legal](https://ffmpeg.org/legal.html), [Chromium third_party/ffmpeg](https://chromium.googlesource.com/chromium/third_party/ffmpeg) |
| Node.js inside Electron | Node licence and its bundled dependency notices | [Node licence](https://github.com/nodejs/node/blob/main/LICENSE) |
| SwiftShader and Vulkan loader (Linux, Windows) | Apache-2.0 and MIT notices | Included in `LICENSES.chromium.html` |
| Existing Python runtime, ONNX Runtime, SQLCipher, OpenCV | Unchanged. Keep current notices and LGPL sources | [THIRD_PARTY_NOTICES](../../THIRD_PARTY_NOTICES.md) |

No runtime binary was published. CI downloads the archive by SHA-256 inside the job and uploads only JSON and screenshots.

## Gate outcome

| Gate | Result |
|---|---|
| Draft-loss reproduced and safe strategy | Met |
| Inactivity correction with regression coverage | Met |
| Profile lifecycle understood and controlled | Met. See acceptance for measured residue |
| Performance discrepancy investigated | Met. See acceptance |
| Decisive architecture or security blocker | None found |

Deferred, not prerequisites for opt-in engineering code: Windows 11 physical acceptance, disconnected workstation testing, final redistribution clearance.

## F · W2 closure and W3 packaging (26 December 2026)

Found while closing W2 ([#248](https://github.com/suraj-singh12/sentri-face-edge/issues/248)) and building the experimental installers ([#249](https://github.com/suraj-singh12/sentri-face-edge/issues/249)–[#251](https://github.com/suraj-singh12/sentri-face-edge/issues/251)). Each is corrected and covered by a test or a hosted check unless stated otherwise.

| Finding | Evidence | Correction |
|---|---|---|
| A Windows native-chooser miss was a 10-second automation wait, not a product fault | Windows 39 of 41 at `13c27dda`, 41 of 41 at `19223254` with identical product code | Bounded 30-second wait for the dialog, one retry after dismissing any late dialog, visible-window diagnostics. Windows passes at `2e10cc86` and `531efd7d` |
| The macOS backup row menu was opened before the new row existed | macOS 38 of 39 at `13c27dda` | Wait for the added row and for no "Creating…" button, one retry after Escape |
| "Finishing…" could stay forever without explanation if a request never ended | W2 independent review | Progress records from the service, a status window after 3 s, a stall explanation after 120 s without progress (`drain-slow`), sockets idle for 120 s dropped. No write is ever cut short |
| Closing the window closed every session connection at once, which could abort a request still in flight | Busy-close scenario design | Connections are released only after the service reports the drain is complete |
| A draft checkpoint queued behind an exclusive backup is refused when shutdown begins | Windows at `2e10cc86` and `531efd7d`: backup kept, second checkpoint absent, first checkpoint intact | By design: shutdown stops admission and work not yet admitted is refused. The scenario now asserts that the previous checkpoint is intact. Recorded in [packaging](PACKAGING.md#shutdown-and-finishing) |
| An installed Electron would accept Chromium switches such as `--no-sandbox`, `--proxy-server` or `--disable-web-security` from a shortcut or command line | Review of packaged argv handling | The installed host refuses every argument before any window or backend exists |
| A desktop build's compiled service, started directly, would have served the browser interface on port 8765 | Review of `desktop_entry` | It refuses browser mode with a message box. Only `--desktop-service`, `--request-shutdown`, the build self-test and `--version` are served |
| A missing backend firewall rule was reported as a generic startup failure | Review of failure reasons | Reported as `protection`, the same as a missing host rule |
| Electron's default `ffmpeg.dll` includes proprietary codecs (H.264, AAC) the app never uses | Electron `build/args/all.gn` (`proprietary_codecs=true`) and `ffmpeg.gn` (`false`) | The package ships Electron's open-codec FFmpeg build, pinned by SHA-256 |
| The Electron runtime is marked Squirrel-aware in its version resource | Version resource read-back | The marker is removed. Inno Setup installs the app |
| The installed browser edition's firewall rule must never be rewritten by the desktop installer | Design review of `Install-OfflinePolicy.ps1` | Rule names are parameters. The desktop installer uses its own two rules; a stand-in browser rule is checked unchanged after install, reinstall and uninstall |

Open: the FFmpeg corresponding-source companion, signing, Windows 11 and disconnected-network trials, and redistribution review. See [packaging](PACKAGING.md#redistribution-inventory).

### Independent review of the W2 closure and W3 diff (26 December 2026, `58e4cc60`)

No blocker. The installed host and service cannot be driven into development, browser or debugging mode; the desktop installer cannot modify or remove the browser rule; no write is cut short; the workflow uploads no binary and holds no secret; the browser build path is unchanged. Open items, each for the next W3 revision unless noted:

| Severity | Finding | Planned fix |
|---|---|---|
| Should fix | If the backend rule disappears mid-session, the existing 30-second policy check stops the service, which reports `stopped`; the window then closes without explanation (still fail-closed) | Report `stopping` with reason `protection` and show the protection message with Close only; treat an exit as intended only with code 0 |
| Should fix | The host rule is verified at start only; the 30-second loop re-checks the backend rule only | Add the host executable and rule to the loop in desktop builds |
| Fixed in this revision | `build_shell.py` was missing from CI packaging routing | Added to `DUAL_FILES` in `scripts/ci_packaging_scope.py` |
| Nit | The shipped `Remove-OfflinePolicy.ps1` defaults to the browser rule if an administrator runs it by hand | Remove the desktop rules inline in `[UninstallRun]` |
| Nit | Both installers' shutdown helper signals the library's running service, so either can close the other edition's app gracefully | Document, or check for the own service first |
| Nit | When nothing accepted the stop signal, setup waits 30 s and says the app "is still finishing work" | Distinct message for code 3 |
| Nit | A failed upgrade after `[InstallDelete]` leaves no backend, and the window then reports an invalid library location | A specific "reinstall SentriFace" message for a missing backend |
| Nit | The browser installer does not check the desktop edition | Mirror the edition guard |
| Nit | `ELECTRON_ENABLE_LOGGING` and `ELECTRON_LOG_FILE` still enable Chromium logging | Refuse or clear them in an installed build |
| Nit | The `editions` dispatch input is interpolated into PowerShell | Pass through `env` and validate against `edge` and `flex` |
| Nit | `desktop-packaging.yml` does not trigger on `api_server.py` or `runtime_hardening.py` | Add both paths |
| Nit | Drain elapsed time excludes up to 10 s before the loop; backend logs slow at 60 s, window at 120 s | Align and document |
| Harness | The qualification's coordinate click on **Create account** misses: the button is below the visible part of the 1024×768 runner window, so the owner account and the licence screen after it were not reached at `58e4cc60` | Invoke the button through UI Automation or press Enter in the last field, then rerun `desktop-packaging.yml` |
