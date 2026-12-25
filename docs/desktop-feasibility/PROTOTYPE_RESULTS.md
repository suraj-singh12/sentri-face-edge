# D5–D6 · Experimental evidence and reproduction

**Pass for a bounded Linux source trial. Windows feasibility remains conditional.** Base [cf8aec1ba137341b304b7fa53b152ae52c637d8f](https://github.com/suraj-singh12/sentri-face-edge/commit/cf8aec1ba137341b304b7fa53b152ae52c637d8f). Prototype [e241b8aa94ca84811749e661beaf49503a42ba5d](https://github.com/suraj-singh12/sentri-face-edge/commit/e241b8aa94ca84811749e661beaf49503a42ba5d). Measured on 25 December 2026 UTC on that base with the additive files committed as the prototype. No production or generated UI changes.

![Existing Check a photo page in the synthetic Linux desktop lab](evidence/synthetic.png)

## What ran

[lab.py](../../experiments/standalone/lab.py) creates a disposable directory, resets relevant environment overrides and selects the current Python. [main.cjs](../../experiments/standalone/main.cjs) owns a sandboxed Electron window and isolated, non-persistent session. [sidecar.py](../../experiments/standalone/sidecar.py) starts the actual server factory with synthetic recognition and port zero, retains the OS keyring and encrypted store, adds an exact authority and private header check, and requests shutdown on pipe close. It waits for the maintenance thread and operation gate. No renderer bridge. [policy.cjs](../../experiments/standalone/policy.cjs) filters requests. The normal launcher is untouched.

- Ran first-owner setup, acknowledged the built-in synthetic lab recovery warning through the existing UI, switched between Check a photo and Review photos, uploaded a generated PNG and reached recognition results with the Save as an Event action. No event or identity was confirmed automatically. Three restarts of each library required login with the saved account. The experiment did not test draft persistence.
- Tested blocked navigation, popup rejection, absence of renderer Node globals, one window and secondary activation within the same lab. [verify_lab.py](../../experiments/standalone/verify_lab.py) verified missing shell proof rejection, Host/Origin rejection, the independent page and account gates, library exclusion, EOF and fresh launch proof. [verify_exit.py](../../experiments/standalone/verify_exit.py) observed backend exit after shell exit without the close handshake at the account gate. No crash during a write was simulated.
- [Paired trials](evidence/pairs.jsonl) used a generated File in the actual input. A separate [native chooser run](evidence/gtk.jsonl) used the real GTK Open File dialog and a synthetic disk file. Pressing Enter initially produced a cancel event. Explicitly clicking Open worked, including upload and the result screen. The recorded 2,848 ms includes automation sleeps. GTK reported a widget-event warning. The disposable D-Bus session lacked a system bus. Neither warning prevented completion. Retest on real Windows, including Cancel and keyboard activation.
- [check.cjs](../../experiments/standalone/check.cjs) and [journey.js](../../experiments/standalone/journey.js) are test-only main-process automation. They use fixed scripts to operate the page. There is no debugging server. They must be excluded from a shipping build.

## Comparison

Debian 13 x86-64 cloud environment, four CPU quota equivalents, 16 GiB cgroup limit, Python 3.12.14, SQLCipher driver 0.6.2, Electron 45.8.2 / Chromium 156.0.8078.159 and separate Chromium 156.0.8078.79. Xvfb 1440×1000, Xfwm4, local Secret Service, psutil 7.2.2, Playwright 1.66.1. Both used the checked-in React build, same Python environment and a synthetic file generated like [browser smoke](../../tests/test_browser_smoke.py). No production models, licences or photos. [Disk measurements and digests](PACKAGING_AND_DISTRIBUTION.md#runtime-options-and-actual-size).

| Metric | Browser | Desktop |
|---|---:|---:|
| First empty library to owner form | 1,666 ms | 1,676 ms |
| First empty library through automated admission | 2,071 ms | 2,086 ms |
| Warm launch to sign-in | 1,570 (1,433–1,757) ms | 972 (921–1,046) ms |
| Warm launch through automated login to Check a photo | 2,025 (1,820–2,165) ms | 1,272 (1,223–1,353) ms |
| Warm child spawn to server ready | 592 (555–599) ms | 539 (497–616) ms |
| Idle CPU, % of one logical core | 2.2 (2.0–3.0) | 2.0 (2.0–2.6) |
| Idle PSS, MiB | 362 (361–362) | 319 (292–324) |
| After result PSS, MiB | 406 (404–406) | 366 (360–366) |
| Idle / after result summed RSS, MiB | 668 / 724 | 644 / 706 |
| Switch to Review photos | 60 (59–61) ms | 53 (38–88) ms |
| File to synthetic review result | 325 (282–349) ms | 326 (296–338) ms |
| Backend stop request to exit | 168 (114–168) ms | 105 (83–133) ms |
| Whole controlled close | 267 (232–357) ms | 145 (133–197) ms |
| Live sampled processes after 1 s | 0 | 0 |
| Defunct sampled entries after 1 s | 2 | 2 |

**Reading the numbers.** First rows are individual starts with fresh data and profiles in an already running environment. They are a first-use proxy. No cache flush, true reboot cold run or hardware cold-start claim. Remaining entries are warm medians with ranges where shown, three runs per mode. [measure.py](../../experiments/standalone/measure.py) alternates order over four rounds. Both modes start new processes and preserve separate synthetic libraries. The browser uses a fresh Playwright context and launches after Python readiness. The Electron profile directory is reused within its lab with a fresh in-memory partition. Desktop readiness includes host initialization (738 ms warm median from command to readiness). The server interval starts at child spawn. Both time UI readiness by DOM presence and two animation frames. Login includes automated input, never human think time. Review timing ends at folder input plus two frames. Upload includes test File construction, handler, synthetic engine and result rendering. No claim of faster recognition or statistical superiority. An already-open browser could have lower marginal cost.

Sum memory across the renderer, browser/main, children and Python tree (8 desktop and 11 browser processes at snapshots). PSS apportions shared pages. RSS double counts them. Exclude the harness, Playwright driver, OS keyring, X server and window manager. Idle uses a five-second CPU-time delta one second after admission. It misses longer polling cycles. Active sample is taken at the result, not peak allocation. Browser close includes the harness explicitly shutting down Python, unlike closing a normal browser tab. One second later both trees had no tracked live processes, with two exited, unreaped entries in each case under this container's PID 1. Snapshot tracking can miss transient detached helpers. Verify with Windows process tracing. The ordinary pilot CLI and installed EXE were not timed.

**8 GB implication.** This small gallery cannot predict peak memory under concurrent decode, index initialization, ONNX sessions, external backup or antivirus. Avoid duplicate uploads in the host, cap concurrency via existing hardware policy, measure private commit and hard faults with integrated graphics, and test cancellation under memory pressure. See [field gates](IMPLEMENTATION_ROADMAP.md#test-environments-and-stop-rules).

## Reproduction

Use a fresh checkout and **disposable OS account or VM**, an unlocked test keyring and only generated inputs. Closing lab.py removes its temporary data. A keyring entry and OS recent-file traces can outlive the test. Dispose of the account. No test fallback to plaintext. Electron is external to this repo. Obtain [official archives and checksums](https://github.com/electron/electron/releases/tag/v45.8.2) on a provisioning machine, verify the pinned digest above and extract locally. Use Python 3.12, Node for policy and frontend tests, and the existing [setup instructions](../DEVELOPMENT_MODE.md). Keep caches local. The checked-in frontend needs no rebuild.

### Linux x64

Run at repo root. Set ELECTRON to the absolute path of the verified Linux executable. Supply a private display and Secret Service. The measured environment had the editable venv and frontend dependencies prepared. Extra QA libraries, Xvfb and keyring dependencies were isolated outside source.

```bash
work=$(mktemp -d "$PWD/../desktop-XXXXXXXX")
export PIP_CACHE_DIR="$work/pip" npm_config_cache="$work/npm"
python3.12 -m venv "$work/venv"
source "$work/venv/bin/activate"
python -m pip install -c requirements-release.lock -e '.[test]' playwright==1.66.1 psutil==7.2.2
export ELECTRON=/absolute/path/to/linux/electron
node --test experiments/standalone/policy.test.cjs
# In a disposable GUI session with working OS vault
python experiments/standalone/lab.py "$ELECTRON" --twice
```

For repeatable scripted tests use local Xvfb, xauth, Xfwm4, dbus-run-session, gnome-keyring-daemon, Chromium and xdotool. Do not run picker automation on a shared display. Adapt binary paths to the local user installation. Preserve sandboxing.

```bash
export HOME="$work/home" TMPDIR="$work/tmp" XDG_RUNTIME_DIR="$work/run"
export XDG_CONFIG_HOME="$HOME/config" XDG_DATA_HOME="$HOME/data" XDG_CACHE_HOME="$HOME/cache"
mkdir -m700 "$HOME" "$TMPDIR" "$XDG_RUNTIME_DIR"
dbus-run-session -- xvfb-run -a -s '-screen 0 1440x1000x24 -nolisten tcp' bash -e <<'LAB'
head -c32 /dev/urandom | base64 | gnome-keyring-daemon --unlock --components=secrets
xfwm4 --compositor=off &
wm=$!
trap 'kill -TERM "$wm" || true' EXIT
sleep 1
python experiments/standalone/verify_lab.py
python experiments/standalone/verify_exit.py "$ELECTRON"
python experiments/standalone/measure.py "$ELECTRON" --rounds 4 --chromium /usr/lib/chromium/chromium
SFE_PRIVATE_XVFB=1 python experiments/standalone/measure.py "$ELECTRON" --desktop-only --picker --rounds 1
LAB
```

The picker driver targets the English GTK chooser at this geometry. Verify manually if the portal, toolkit or display differs. Do not change security flags to make a test pass.

### Windows x64 validation commands · prepared only

Use an interactive disposable VM with normal user rights, an isolated checkout at the experiment head, Python 3.12 x64 and Node. Stage the official verified ZIP at the location below. For disconnected QA provision packages from a verified local wheelhouse. These are developer commands, not customer requirements.

```powershell
$ErrorActionPreference = 'Stop'
$lab = Join-Path $env:TEMP ("sfe-test-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $lab | Out-Null
$env:PIP_CACHE_DIR = Join-Path $lab 'pip-cache'
$zip = Join-Path $env:USERPROFILE 'Downloads\electron-v45.8.2-win32-x64.zip'
if ((Get-FileHash -Algorithm SHA256 $zip).Hash -ne '995589212d0daceb6e37e828dcc565765c343aba9bf2b7acbc4f912c8b1be3b3') { throw 'Unexpected ZIP' }
Expand-Archive -LiteralPath $zip -DestinationPath "$lab\runtime"
$electron = Join-Path $lab 'runtime\electron.exe'
py -3.12 -m venv "$lab\venv"
$py = Join-Path $lab 'venv\Scripts\python.exe'
& $py -m pip install -c requirements-release.lock -e '.[test]' playwright==1.66.1 psutil==7.2.2
node --test experiments/standalone/policy.test.cjs
& $py experiments/standalone/verify_lab.py
& $py experiments/standalone/verify_exit.py $electron
& $py experiments/standalone/measure.py $electron --desktop-only --rounds 4
& $py experiments/standalone/lab.py $electron --twice
```

Stop on any failing command. Check focus, taskbar, minimize/restore, DPI and keyboard manually. Choose a generated PNG via the normal UI, cancel and reopen, test nested folders, lock and resume. Confirm shutdown frees the port and data lock. psutil may lack full information for Windows sandbox children. Use native working-set/commit traces there. Installed, disconnected, edition, recovery, failure and firewall validation require a later approved candidate. No Windows success inferred.

## Regression record

From the repo root in the prepared checkout with isolated home and temporary paths, ran the following.

```bash
python -m pytest -q tests/test_{api_security,auth_api,one_window_auth,queue_cancellation_api,runtime_hardening,backup_api,os_network_policy,recognition_policy,logging_hardening}.py
npm --prefix frontend test
node --test experiments/standalone/policy.test.cjs
```

71 passed plus 33 subtests in 64.82 s, 268 frontend tests passed in 16.37 s, two Node policy tests passed. One sidecar integration test passed, as did the separate owner-exit check. Repository pytest uses its normal test vault. The GUI and sidecar checks used the OS Secret Service. No full backend matrix, installed Windows workflow, real ONNX run, customer library, macOS trial, packet capture, field stress, backup device test or formal release qualification.
