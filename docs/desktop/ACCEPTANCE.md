# W1 and W2 acceptance on hosted runners

[Desktop record](README.md) · [Findings](FINDINGS.md) · [Offline report](SentriFace-Desktop-W05-W1-W2.html) · [Evidence at be6ef205](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25)

**Candidate** `9dabb710` on `feature/236-standalone-desktop`. [Desktop validation run 51826883617](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51826883617) (Windows Server, Ubuntu 22.04, Ubuntu 24.04) and [macOS dispatch 51827822249](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51827822249). The sanitized JSON and screenshots are kept on the [evidence branch at be6ef205](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25) with [SHA-256 sums](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/SHA256SUMS). Later commits change only documentation and two tests that failed in the PR's Windows jobs: the launcher help assertion in `tests/test_windows_source_launcher.py` and line-ending handling in `frontend/tests/draft-checkpoint.test.mjs`. No product or host code changed after the candidate.

Standard GitHub-hosted runners, synthetic recognition, a generated image, a generated password and a random draft canary. This is engineering evidence. It is not Windows 11, standard-user, physical-hardware or disconnected-machine acceptance.

## Platform matrix

| Check | Windows Server x64 | Ubuntu 22.04 x64 | Ubuntu 24.04 x64 | macOS arm64 |
|---|---|---|---|---|
| Real window, React interface, setup, sign-in, workspace | Pass | Pass | Pass | Pass |
| Renderer hardening: sandbox, isolation, no Node, no preload, DevTools cannot open | Pass | Pass | Pass | Pass |
| Popup, permission, foreign request and navigation refused. Media URLs carry no token | Pass | Pass | Pass | Pass |
| Draft kept through lock. Checkpoint saved | Pass | Pass | Pass | Pass |
| Restart loses the window's copy, offers Restore, restores the Event field | Pass | Pass | Pass | Pass |
| Second launch focuses the minimized window. One window | Pass | Pass | Pass | Pass |
| Renderer crash recovers once behind sign-in with a reason | Pass | Pass | Pass | Pass |
| Backend killed: window hidden, operator chooses Restart, new backend and sign-in | Pass | Pass | Pass | Pass |
| OS lock request: page locks, sessions end, sign-in required | Pass | Pass | Pass | Pass |
| Views reachable, Ctrl+Space Find and Escape, export saved through the host | Pass | Pass | Pass | Pass |
| Port 8765 occupied: unaffected | Pass | Pass | Pass | Pass |
| Browser mode holding the library: refused with reason, exit 1 | Pass | Pass | Pass | Pass |
| Host killed: backend stops by itself, next launch sweeps residue | Pass | Pass | Pass | Pass |
| Lifecycle cycles, clean | 10 of 10 | 3 of 3 | 3 of 3 | 3 of 3 |
| Surviving processes after every launch | 0 | 0 | 0 | 0 |
| Draft canary or password in profile, library files or host stderr | 0 | 0 | 0 | 0 |

Ubuntu 24.04 failed in W0 before the renderer started. It passes here with Chromium's SUID sandbox helper installed as root, so the sandbox stays enabled. Distribution packaging must do the same or ship an AppArmor profile.

Native file chooser and cancellation were not automated here. W0 verified them on Windows and Linux with the same Electron version and the same `<input type="file">` path, which W1 does not change. Re-verify on the Windows 11 VM.

## Paired Windows comparison

Same runner, same revision, one warm-up per arm, then seven pairs with alternating order. Each arm used its own disposable library. Median (min–max) · samples. Review rows exclude the first upload of each launch.

| Metric | Browser · Chrome | Desktop · Electron | W0 browser / desktop |
|---|---:|---:|---:|
| Backend ready · ms | 691 (667–1228) · 7 | 1155 (1135–2963) · 7 | 2312 / 2050 |
| Usable sign-in · ms | 2133 (1906–2859) · 7 | 1520 (1492–3357) · 7 | 4422 / 2393 |
| Workspace after sign-in · ms | 2610 (2531–3606) · 7 | 1949 (1920–3796) · 7 | 5703 / 2691 |
| Idle process tree · MiB | 497 (493–500) · 7 | 433 (424–443) · 7 | 530 / 408 |
| Idle CPU · % of one core | 1.04 (0.26–1.3) · 7 | 1.3 (0.26–1.55) · 7 | 0.9 / 0.6 |
| Processes idle | 9 · 7 | 6 · 7 | 9 / 6 |
| After three reviews · MiB | 569 (564–575) · 7 | 462 (457–464) · 7 | 563 / 444 |
| Synthetic review, UI total · ms | 214 (171–260) · 14 | 187 (171–220) · 14 | 437 / 214 |
| Synthetic review, server and transport · ms | 142.5 (101–173) · 14 | 110 (104–162) · 14 | not measured |
| Shutdown · ms | 989 (976–1021) · 7 | 1196 (1120–1268) · 7 | 797 / 197 |
| Surviving processes | 0 · 7 | 0 · 7 | 0 / 0 |

**Reading the review discrepancy.** Server-plus-transport time is most of each review in both arms, and rendering is about 45 to 75 ms in both. The ranges overlap. In the previous revision of this run (`b9302c5a`) the browser arm had one pair at 2.2 to 2.5 s while the desktop arm stayed between 162 and 226 ms. The supplementary W0 result (180 ms browser, 247 ms desktop) sits inside this run-to-run spread on shared runners, so it is variance in the environment, not a systematic desktop penalty. Resource Timing sums overlapping requests, so the server figure is an upper bound. No recognition claim follows from synthetic timings.

**Other differences.** The desktop backend becomes ready about 0.45 s later because it loads OpenCV and ONNX Runtime before readiness on Windows. That was the fix for the first-upload failure. Sign-in is still usable sooner because no browser has to start. Shutdown includes the backend's durable drain and Chromium's exit. It was 5.2 s until the exit sweep stopped retrying locked files, and is now about 1.2 s. W0's 197 ms measured a different host and drain. Linux shutdown is 150 to 190 ms.

## Screenshots

Windows Server captures of the real window with synthetic data: [setup](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/first-run-setup.png), [workspace](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/first-run-workspace.png), [photo review](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/first-run-review.png), [draft](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/first-run-draft.png), [locked](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/first-run-locked.png), [restore offer](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/restart-restore-restore-offer.png), [restored draft](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/restart-restore-restored.png), [renderer recovery](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/renderer-crash-renderer-recovered.png), [OS lock](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/os-lock-os-locked.png), [Find](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/parity-find.png), [1000×700 window](https://github.com/suraj-singh12/sentri-face-edge/blob/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/windows/first-run-small-window.png). The same set exists for [Ubuntu 22.04](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/ubuntu-22.04), [Ubuntu 24.04](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/ubuntu-24.04) and [macOS](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25/mac). No walkthrough recording was produced. The harness captures stills only.

## Lifecycle timings

| Platform | Launches | Backend ready · ms | Usable sign-in · ms | Shutdown · ms |
|---|---:|---:|---:|---:|
| Windows Server | 21 | 1129 (1107–1433) | 1496 (1457–1835) | 1200 (1037–1370) |
| Ubuntu 22.04 | 14 | 434 (404–627) | 556 (502–730) | 154 (62–197) |
| Ubuntu 24.04 | 14 | 483 (467–698) | 593 (583–803) | 160 (26–193) |
| macOS arm64 | 14 | 1173 (1035–4232) | 1492 (1247–4954) | 350 (142–516) |

## Profile and secrets

| State | Windows | Linux | Contents |
|---|---|---|---|
| After graceful exit | 34 files, 1.23 MB | 9 files, 559 bytes | Ownership marker, window bounds, Chromium bookkeeping for the unused default session (`Network Persistent State`, empty `Session Storage`), and on Windows shader and GPU caches that stay locked until Chromium exits |
| After the host is killed | 53 files, 2.90 MB | 47 files, 1.80 MB | The same plus code, GPU, Dawn and shared-dictionary caches, `Trust Tokens` and an empty default-session `Local Storage` |
| Next launch after the kill | Swept, 15 entries | Swept, 16 entries | Only the marker, window bounds and Chromium's singleton lock remain |

The draft canary and the password never appeared in any profile file, any library file or the host's stderr. The library's draft checkpoint is encrypted. The app session itself is in memory, so its storage, cookies and cache never reach disk. No secure-erasure claim is made.

## Defects found and corrected during acceptance

| Defect | Platform | Correction |
|---|---|---|
| First upload in the desktop window never returned a result | Windows | Backend loads OpenCV and ONNX Runtime before readiness |
| Window shown with Chromium's error page after a transient `ERR_NO_BUFFER_SPACE`, no recovery | Windows | Show only after the application page is confirmed. Two retries, then a startup error with Try again |
| Shutdown took about 5.2 s | Windows | Exit sweep no longer retries files Chromium still holds |
| Splash page refused by its own session | All | Splash admits only its script-free inline page |
| A failure could exit through window-all-closed before the operator chose | All | Only a running window's closure starts shutdown |

## macOS

The dispatched Apple Silicon run passed every check with 3 of 3 clean cycles and no survivors. Backend ready 1173 ms (1035–4232), usable sign-in 1492 ms (1247–4954), shutdown 350 ms (142–516) over 14 launches. The first launch includes creating the library and its Keychain entry. Packaged distribution, signing, the native picker, Dock reopen and Keychain prompts remain unverified on macOS.

## Not covered here

Real recognition files, Edge and Flex installed editions, licences, Windows Firewall rules, disconnected operation, Windows 11, standard-user accounts, DPI scaling, screen readers, native picker cancellation, real OS lock and sleep, multi-face review, queue folder upload in the desktop window and encrypted backup export. The existing browser and backend suites cover the React and server behaviour the desktop window reuses.
