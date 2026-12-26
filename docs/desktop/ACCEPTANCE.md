# W1 and W2 acceptance on hosted runners

[Desktop record](README.md) · [Findings](FINDINGS.md) · [Offline report](SentriFace-Desktop-W05-W1-W2.html) · [Evidence at be6ef205](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25)

## 26 December 2026 · W2 closure and W3 experimental installers

**Branches.** W2 closure on `feature/236-standalone-desktop` (PR [#240](https://github.com/suraj-singh12/sentri-face-edge/pull/240), now targeting `integration/standalone-desktop`). W3 on `feature/236-w3-windows-packaging`. Issues [#248](https://github.com/suraj-singh12/sentri-face-edge/issues/248)–[#251](https://github.com/suraj-singh12/sentri-face-edge/issues/251).

### W2 closure · synthetic engineering acceptance

| Run | Revision | Windows Server | Ubuntu 22.04 | Ubuntu 24.04 | macOS arm64 |
|---|---|---|---|---|---|
| [51931338069](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51931338069) | `2e10cc86` (timing correction) | 41 of 42: chooser passed; new busy-close check failed | 42 of 42 | 42 of 42 | 40 of 40 |
| [51931338069](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51931338069) idle trial | `2e10cc86` | 4 of 4, locked at 30 min | | | |
| [51933137802](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51933137802) | `531efd7d` (W3 head) | 42 of 42 | 42 of 42 | 42 of 42 | runner never assigned |
| [51935124766](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51935124766) | **`8242db3a` (PR #240 head)** | **42 of 42** | **42 of 42** | **42 of 42** | **40 of 40** (attempt 2; attempt 1 never got a runner) |

macOS has no native-chooser automation, so its two chooser checks do not apply. Every assertion of the earlier rounds is unchanged; two checks were added (`shutdown_during_backup_and_checkpoint` and the chooser cleanup event).

| W2 item | Result at `8242db3a` |
|---|---|
| Windows native chooser (30 s bounded wait, one retry after dismissing a late dialog, window diagnostics) | Cancel and select pass. No retry was needed in this run |
| macOS backup export (open the row menu only after the new row exists and nothing is still being created) | Pass |
| Close during a backup and a draft checkpoint | Exit 0 and a clean next start on all four. Windows: backup kept, second checkpoint refused unadmitted (queued behind the exclusive backup), first checkpoint intact. Linux and macOS: backup and second checkpoint kept |
| Close during an upload | Drain, exit 0, next launch opens, all four |
| Five #240 review corrections | Defence draft fields under Civilian: `civilian_hides_rank_country` and `tests/test_operator_drafts.py`. No false restore prompt: `restart_offers_restore`, `draft_restored_for_owner`. Licence refresh and checkpoints are not activity: idle trial (`idle_polls_all_declared_background`, 120 window heartbeats, 15 backup polls, 1 status check, 1 checkpoint, all background). No useless retries: `already_running_refused` with Close only |
| `--profile civilian`, `--profile defence` | `civilian_profile_simulated`, `defence_profile_simulated` on all four |

Lifecycle timings at `8242db3a`, median of 10 (Windows) or 3 launches, ms: backend ready / usable sign-in / shutdown. Windows Server 988 / 1262 / 1220. Ubuntu 22.04 464 / 595 / 188. Ubuntu 24.04 504 / 614 / 191. macOS 1318 / 1731 / 544. Peak host-tree memory 449, 739, 768 and 578 MiB.

The status window during a long drain (after 3 s) and the stall explanation (after 120 s) did not appear in these runs because every drain finished in under 2 s. They are covered by `desktop/test/host.test.cjs` and `tests/test_desktop_service.py`, not by a real-window run.

## 26 December 2026 · W2 completion after the #242 merge

**Revisions.** Feature branch `feature/236-standalone-desktop` after merging dev `94a7eca0` (Civilian and Defence development profiles, [#242](https://github.com/suraj-singh12/sentri-face-edge/issues/242)) in `62b27d93`. Product code is identical from `bd55b7da` to `13c27dda`; the later commits change only the acceptance harness and records.

| Run | Revision | Platforms | Result |
|---|---|---|---|
| [51903734925](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51903734925) | `19223254` | Windows Server | 41 of 41 checks |
| [51904356633](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51904356633) | `13c27dda` | Ubuntu 22.04, Ubuntu 24.04 | 41 of 41 each |
| [51904356633](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51904356633) and retry [51905119297](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51905119297) | `13c27dda` | Windows Server | 39 of 41 twice: the OS file dialog did not appear within the automation's 10 seconds. Everything else passed |
| [51905119297](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51905119297) | `13c27dda` | macOS arm64 | 38 of 39 (no chooser automation). The backup export journey timed out opening the backup row menu; the host's download path passed in the same run |
| [51900372654](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51900372654) | `bd55b7da` | Windows Server, real-time idle | All four idle checks |

Evidence: [`evidence/original/2026-12-26` at f70ef7f9](https://github.com/suraj-singh12/sentri-face-edge/tree/f70ef7f9ded8c9cfdd4de970e0f2b8c386e44e83/evidence/original/2026-12-26) with [SHA-256 sums](https://github.com/suraj-singh12/sentri-face-edge/blob/f70ef7f9ded8c9cfdd4de970e0f2b8c386e44e83/evidence/original/2026-12-26/SHA256SUMS). [Supplementary report](SentriFace-Desktop-W2-Completion.html). The 25 December record below is unchanged.

Each journey runs in the real Electron window against a fresh encrypted library with synthetic images and generated credentials. The Defence journey starts with `--profile defence`, the Civilian journey restarts the same library with `--profile civilian`.

| Workflow in the desktop window | Windows Server | Ubuntu 22.04 | Ubuntu 24.04 | macOS arm64 |
|---|---|---|---|---|
| Person registration, Defence Rank and Country | Pass | Pass | Pass | Pass |
| Reference photograph added and shown | Pass | Pass | Pass | Pass |
| Find with Ctrl+Space, People filter | Pass | Pass | Pass | Pass |
| Real OS file chooser: Cancel, then select a photo | Pass at `19223254`. Missed twice at `13c27dda` (dialog late) | Pass | Pass | Not automated |
| Event draft checkpointed, restored for its owner after another account | Pass | Pass | Pass | Pass |
| Second account sees no owner draft, locally or from the server | Pass | Pass | Pass | Pass |
| Encrypted backup export saved through the host. No plaintext canary or SQLite header | Pass | Pass | Pass | Journey timed out at the row menu |
| Nested folder through Review photos (real paths, three photos) | Pass | Pass | Pass | Pass |
| Three-face Event: every face decided, then Complete Review. One new person, one Event | Pass | Pass | Pass | Pass |
| No duplicate people after the restore | Pass | Pass | Pass | Pass |
| Civilian: profile simulated, Rank and Country hidden, licence panel says so | Pass | Pass | Pass | Pass |
| Window closed during an upload: drain, exit 0, next launch opens | Pass | Pass | Pass | Pass |
| Lifecycle, security and workflow checks | 41 of 41 at `19223254` | 41 of 41 | 41 of 41 | 38 of 39 |
| Lifecycle cycles, surviving processes | 10 of 10, 0 | 3 of 3, 0 | 3 of 3, 0 | 3 of 3, 0 |

**Real-time idle lock · Windows.** An administrator window was signed in and then left untouched. It was still signed in at 28 minutes and showed *You were signed out after a period of inactivity* at 30.2 minutes. Over that time it made 15 `GET /api/backups`, 121 window heartbeats, one status check and one draft checkpoint, every one declared automatic. The first trial at `79846098` also locked at 30.2 minutes but recorded the checkpoint as activity, which led to the fix below. Neither trial used a shortened timeout or a test hook.

**How the journeys reach the files.** The folder goes to the real folder input through Electron's in-process debugger (`DOM.setFileInputFiles`, no port, acceptance entry only), so the files carry their nested relative paths. Single photos go through the real OS chooser, answered on Windows through the dialog's own File name field and buttons and on Linux with xdotool on the private display, as in W0. The host and product code have no test switch.

**Lifecycle timings.** Windows Server at `19223254`, 25 launches: backend ready 1105 ms (1075–1477), usable sign-in 1456 ms (1419–1862), shutdown 1194 ms (1066–1578). Ubuntu 22.04 at `13c27dda`: 398, 495 and 159 ms. Ubuntu 24.04: 695, 863 and 198 ms. macOS arm64: 1053, 1286 and 317 ms. These match the 25 December figures. No new paired browser comparison was run; the earlier one still applies.

### Defects found and corrected in this round

| Defect | Found by | Correction |
|---|---|---|
| A Civilian profile dropped the sealed Rank and Country boxes of a Defence follow-up draft when it was checkpointed or restored, so they were lost for good | Review of draft persistence against #242 | Draft reads and writes keep well-formed sealed boxes and still remove plaintext Rank and Country. [Regression test](../../tests/test_operator_drafts.py) fails on the old code |
| *Restore unfinished work?* appeared after most sign-ins on a new browser or desktop launch, because the default selected face counted as work. It also broke #242's browser test after the merge | PR CI browser suite | Only reviews, Event drafts, follow-up forms, batches and staged references prompt |
| Rereading licence status when the window gained focus counted as operator activity | Review of automatic requests | Passive on the server and declared background |
| A draft checkpoint, including one right after sign-in, counted as operator activity | Real-time idle trial | Declared background and unchanged values are not resent. Browser-mode idle semantics are unchanged |
| Try again was offered when a retry could not help (library open in browser mode, ineligible profile or runtime) | Review of startup failures | Only Close is offered |

### Independent review

| Area | Result |
|---|---|
| Backend supervision | One strict readiness record, end of input as the stop signal, durable drain before exit, bounded user-confirmed restarts. Residual: a request that never finishes keeps the app in *Finishing…*; it is not killed mid-write |
| Startup authentication and local boundary | Launch proof, exact Host and Origin checked before routing, in-memory session, refused default and splash sessions. Unchanged by the merge |
| Renderer sandbox | Sandbox, isolation, no Node, no preload and DevTools that cannot open, on all four platforms |
| Encrypted drafts, accounts and roles | Owner from the session, capability per entry, encrypted per library. Corrected for Civilian above |
| Crash recovery and profile cleanup | Renderer once behind sign-in, backend restart by choice, residue swept on the next launch |
| Shutdown during active work | Closing during an upload drains and exits 0. The library opens normally afterwards |
| Commercial profile enforcement | The desktop backend refuses a simulated profile unless the #242 checks pass, before opening data. Packaged desktop mode stays refused. Activation stays refused while a profile is simulated |
| Browser-mode compatibility | Backend on three platforms, frontend, browser smoke and operator suites in PR CI |

**Open acceptance items from this round.** The Windows native chooser checks passed in three runs (`42108cb0`, `bd55b7da`, `19223254`) and missed twice at `13c27dda` with identical product code: the dialog had not appeared within 10 seconds of the click, and in the retry a dialog was found only by the following step. Treat chooser latency on Windows as unverified until the Windows 11 VM check. The macOS backup export journey and the Windows chooser timeout are harness timing issues left open because the CI revision budget for this round was used. Next step: lengthen the dialog wait to 30 seconds and re-open the backup row menu once, then rerun Windows and macOS.

### Not covered

Real recognition files, installed Edge and Flex, Windows 11, standard-user accounts, disconnected and monitored networks, real OS lock and sleep, DPI and Snap, screen readers, the macOS native chooser and packaging. The completed Review photos receipt is briefly covered by the existing toast stack, which is not desktop-specific.

## 25 December 2026 · W0.5, W1 and W2 candidate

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
