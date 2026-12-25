# Test design and reproduction

Run only in a disposable user account with an unlocked OS credential vault, no personal browser, no existing SentriFace data and no real licence or recognition files. Destroy the account afterwards. Keyring entries, recent-file lists and OS crash data can outlive temporary directories. No commercial activation or compatibility migration occurs. Use separate trusted build and disconnected testing environments for future customer qualification.

## Reproduce

Use the exact commits in [the ledger](README.md). The [workflow](../../../.github/workflows/desktop-w0.yml) is public-repository-only, read-only to repository contents, scoped to this experiment branch and the lab or workflow paths. Only dependency downloads use Actions caches. No personal access tokens, deployment environments, private assets or model jobs. Historical matrix selections are in each commit. A rerun is unnecessary to read the evidence.

The following PowerShell commands reproduce the Windows driver from the repo root. Use stock x64 Python 3.12, Node 24, Git, curl and the standard Chrome test baseline. These are builder / harness requirements. Keep OS security and the Chromium sandbox enabled.

```powershell
$ErrorActionPreference = 'Stop'
$lab = (Resolve-Path experiments/standalone/w0).Path
$work = Join-Path $env:TEMP ("W0-" + [guid]::NewGuid())
New-Item -Type Directory -Path "$work/evidence" | Out-Null
$env:PIP_CACHE_DIR = "$work/pip-cache"
$env:npm_config_cache = "$work/npm-cache"
$env:PYTHONUTF8 = '1'
py -3.12 -m venv "$work/venv"
$py = "$work/venv/Scripts/python.exe"
& $py -m pip install -c requirements-release.lock -e '.[test]' playwright==1.66.1 psutil==7.2.2
& $py -m pip check
npm --prefix frontend ci --ignore-scripts --no-audit --no-fund
node "$lab/ui.mjs" $work
& $py "$lab/runtime.py" $work
$runtime = "$work/SentriFace É Runtime"
$exe = "$runtime/electron.exe"
$ui = "$work/desktop-ui"
node --test experiments/standalone/policy.test.cjs
& $py experiments/standalone/verify_lab.py
& $py "$lab/audit.py"
& $py "$lab/run.py" $exe $ui "$work/source" --tests register,screen,logout,review,renderer,backend,parent,timeout,interrupt,persist --cycles 10
& $py "$lab/run.py" $exe $ui "$work/source-short" --short --tests review
& $py "$lab/package.py" $work $runtime "$work/packaged"
$pkg = (Get-ChildItem -Path $work -Recurse -Filter SentriLab.exe | Select-Object -First 1).FullName
$env:W0_SAFE_PATH = "$env:SystemRoot\System32"
& $py "$lab/run.py" $pkg $ui "$work/paired" --bundle --rounds 5 --chrome "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
& $py "$lab/run.py" $pkg $ui "$work/faults" --bundle --tests register,screen,draft,state,stress
```

Check each exit code and every record. A zero launcher code alone does not pass a scenario. Inspect `error`, `failed`, `orphan`, `live`, expected lock or workflow marker and nonzero fault exits. Use a new work directory for each build. The disposable app can be opened directly from the fresh extraction with no harness variables. An ordinary manual launch creates and discards a fresh synthetic root, so persistent testing uses the driver. Test native picking manually on a VM. Automated Windows input and firewall changes are guarded for the disposable hosted job. Do not fake runner variables. Neither admin rights nor a firewall change is needed for source measurement.

Linux uses the [existing isolated display instructions](../PROTOTYPE_RESULTS.md), Python 3.12 x64 and Node 24. Ubuntu CI extracts only the Secret Service packages into runner temp. A desktop or private X server with a window manager is required for genuine minimize / maximize results. In the shell below activate the disposable venv first. Set `SFE_PRIVATE_XVFB=1` only inside a private English Xvfb with xfwm4, xdotool, ImageMagick and an unlocked temporary keyring. The picker driver clicks on that display.

```bash
set -eu
lab="$PWD/experiments/standalone/w0"
work="$(mktemp -d)"
mkdir "$work/evidence"
export PIP_CACHE_DIR="$work/pip-cache" npm_config_cache="$work/npm"
python -m pip install -c requirements-release.lock -e '.[test]' playwright==1.66.1 psutil==7.2.2
npm --prefix frontend ci --ignore-scripts --no-audit --no-fund
node "$lab/ui.mjs" "$work"
python "$lab/runtime.py" "$work"
runtime="$work/SentriFace É Runtime"
exe="$runtime/electron"
ui="$work/desktop-ui"
python "$lab/run.py" "$exe" "$ui" "$work/pairs" --rounds 5 --chrome /usr/bin/google-chrome
python "$lab/run.py" "$exe" "$ui" "$work/gui" --tests register,screen,logout,picker,review,draft,state,repeat,renderer,backend,parent,timeout,interrupt,persist,reference,reopen,idle --cycles 3
python "$lab/run.py" "$exe" "$ui" "$work/growth" --tests stress,browser-stress --chrome /usr/bin/google-chrome
python "$lab/package.py" "$work" "$runtime" "$work/packaged"
python "$lab/audit.py"
python -m pytest -q tests/test_one_window_auth.py tests/test_auth_api.py tests/test_api_security.py tests/test_p14_licensing.py tests/test_installation_state.py tests/test_v1_security.py
python docs/desktop-feasibility/w0/metrics.py
```

On Debian substitute `/usr/lib/chromium/chromium`. On arm64 macOS use the same dependency, UI and runtime steps and substitute `$runtime/Electron.app/Contents/MacOS/Electron` and `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`. Use a logged-in GUI and unlocked disposable Keychain, omit the Linux picker automation and Linux/Windows package step. Test native Open, cancellation, Dock relaunch, lock and Quit manually. Do not remove quarantine or bypass Gatekeeper.

## Measurement contract

- [Driver](../../../experiments/standalone/w0/run.py), [Electron observer](../../../experiments/standalone/w0/check.cjs), [common React journey](../../../experiments/standalone/journey.js). Fixed in-process Electron test code calls the real DOM. No renderer bridge, remote debugger, simulated API responses or screenshot mockups. Browser mode uses headed, sandboxed Playwright and a fresh Chrome profile per trial, with the ordinary session gate and no desktop proof. The external control process is excluded. This measures new browser processes, not opening a tab in an already running browser.
- Same worker, alternating order, separate disposable libraries for each arm. Random seeded 240×240 PNG with a circle, one matching seed per pair. Each arm creates its administrator and acknowledges setup on trial 1. Returning trials 2–5 (2–3 on the second Windows worker) reuse the library with a new process, partition and session each time. No disk cache flushing, kernel reboot or guaranteed machine-cold pair. First use is a proxy. An earlier suite on the same worker can warm caches. Do not compare absolute times between hosts.
- The browser uses checked-in React, Electron the isolated Vite output with only the media transport adaptation. Both use the same Python backend revision. Chrome requests a 1280×900 viewport. Electron requests a 1280×900 outer window, clamped by the desktop. Windows provided 1024×720. This affects paint cost. The test measures these configurations, not equal pixel counts.
- All timings in ms from process launch except in-page steps and exit. Ready means the backend reported its bound port. Shown is Electron show notification versus creation of a new Chrome page before navigation, **not** equivalent physical first paint. Gate waits for usable credentials and two animation frames. Login waits through authentication for Check a photo. Navigation measures entry to Review photos, then returns. Upload measures DataTransfer, input handling, real protected upload and synthetic response through the painted decision UI. No identification was confirmed. Native chooser trials are separate. Exit includes shell and backend termination, with a polling interval around 20 ms on the desktop side.
- Recursive psutil tracking includes discovered descendants after reparenting. The browser root is attached after page creation, so very early browser spikes may be missed. Idle is sampled after one second settling for five seconds. CPU is delta user + kernel time divided by elapsed time as percent of one core, omitted on changed counts or a falling counter. PSS apportions shared pages on Linux. Summed RSS or Windows working set double-counts shared mappings. Peak is a sampled lower bound at roughly 250 ms plus enumeration cost. Access gaps and short-lived processes can cause undercounts. `live` excludes zombies and checks known processes one second after exit. Nonzero results get a five-second recheck. File-rename and cleanup errors fail the driver.
- `net` contains per-phase counts from Electron's isolated request hook. `sockets` arrays are repeated observations of loopback peers, other peers except port 53, non-loopback listeners, denied/error reads and resolver-port peers. They are neither unique connection counts nor byte counts. `residue` counts bytes by path fragment in the profile. A cache filename does not establish plaintext content. In the stress series the first sample is `active`, followed by 59 same-fixture reviews after Clear, then a 15-second settled sample. Short repeat uses 12 reviews and 3 seconds. Reuse can hit application caches.
- Raw records omit credentials, paths, user records, URLs and request or response bodies. For hosted trials the safe lines were recovered from Actions logs. JPEGs are scaled copies of the actual runner captures, verified against their per-image SHA-256. The original PNGs and optional video are short-lived artifacts. Direct blob downloads through the CLI were refused. The GitHub connector supplied the original archives. All 86 records from the initial Windows and Ubuntu 22 jobs and the Windows package comparison matched those archives. The additional 23 Windows follow-up records matched their artifact as well. The Mac, Ubuntu security follow-up and final Windows records were also matched against their artifacts. No publication credential was used.
