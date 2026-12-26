"""Hosted Windows qualification of one experimental desktop installer (#236 W3).

Runs only on a disposable GitHub-hosted Windows runner, as the runner's
administrator. Installs the given installer, exercises the installed app with no
development switch, reinstalls and uninstalls it, and writes one sanitized JSON
report plus screenshots of the synthetic first-run interface. It never uploads,
signs or publishes anything and records no credentials. The disposable owner
account it creates exists only on the runner.

The checks here qualify the production-candidate installer. They are reported
separately from the synthetic source-mode engineering acceptance
(scripts/desktop_acceptance.py), which drives the window through a debugging
channel that an installed build refuses.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import platform
import secrets
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import psutil

APP_ID = "{D3CB9A37-9965-46F6-AD8B-CEA056D940E4}"
INSTALL_DIR = Path(os.environ.get("ProgramW6432", r"C:\Program Files")) / "SentriFace Edge Desktop Experimental"
HOST = "SentriFaceEdgeDesktop.exe"
BACKEND = Path("backend") / "SentriFaceEdge.exe"
RULES = {"host": "SentriFaceEdgeDesktop-BlockOutbound-Host", "backend": "SentriFaceEdgeDesktop-BlockOutbound-Backend"}
BROWSER_RULE = "SentriFaceEdge-BlockOutbound"
REGISTRY_KEY = r"Software\SentriFace\EdgeDesktopExperimental"
PRODUCTS = {"edge": "SentriFace Edge Desktop (Experimental)", "flex": "SentriFace Edge Flex Desktop (Experimental)"}
BACKEND_PRODUCTS = {"edge": "SentriFace Edge", "flex": "SentriFace Edge Flex"}
BROWSERS = {"msedge.exe", "chrome.exe", "firefox.exe", "iexplore.exe", "brave.exe", "opera.exe"}
FIRST_RUN = "Create the owner account for this computer"
SIGN_IN = "Sign in to SentriFace"
WM_CLOSE = 0x0010


class Report:
    def __init__(self, path: Path, shots: Path) -> None:
        self.path, self.shots = path, shots
        self.data: dict = {"contract": "sentriface.desktop-installer-qualification", "contract_version": 1,
                           "checks": [], "metrics": {}, "screenshots": [], "observations": {}}
        self.started = time.monotonic()

    def check(self, name: str, passed: bool, **detail) -> bool:
        self.data["checks"].append({"name": name, "passed": bool(passed), **detail})
        print(f"[{'PASS' if passed else 'FAIL'}] {name} {json.dumps(detail, default=str)[:400]}", flush=True)
        return bool(passed)

    def metric(self, name: str, value) -> None:
        self.data["metrics"][name] = value
        print(f"[METRIC] {name} = {value}", flush=True)

    def observe(self, name: str, value) -> None:
        self.data["observations"][name] = value

    def screenshot(self, name: str) -> None:
        try:
            from PIL import ImageGrab

            minimize_foreign()
            target = self.shots / f"{name}.png"
            ImageGrab.grab(all_screens=True).save(target)
            self.data["screenshots"].append(target.name)
        except Exception as exc:  # Evidence only. Never fails a check by itself.
            self.observe(f"screenshot-{name}", f"unavailable: {type(exc).__name__}")

    def write(self) -> None:
        checks = self.data["checks"]
        self.data["summary"] = {"passed": sum(c["passed"] for c in checks), "total": len(checks),
                                "failed": [c["name"] for c in checks if not c["passed"]],
                                "seconds": round(time.monotonic() - self.started, 1)}
        self.path.write_text(json.dumps(self.data, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def powershell(script: str, timeout: int = 120) -> str:
    result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError(f"PowerShell failed ({result.returncode}): {result.stderr.strip()[:300]}")
    return result.stdout.strip()


def firewall_rule(name: str) -> dict | None:
    out = powershell(
        f"$r = Get-NetFirewallRule -Name '{name}' -PolicyStore ActiveStore -ErrorAction SilentlyContinue; "
        "if (-not $r) { 'null' } else { $a = $r | Get-NetFirewallApplicationFilter; "
        "[ordered]@{ enabled = [string]$r.Enabled; direction = [string]$r.Direction; action = [string]$r.Action; "
        "profile = [string]$r.Profile; program = [string]$a.Program } | ConvertTo-Json -Compress }")
    return json.loads(out or "null")


def rule_covers(rule: dict | None, program: Path) -> bool:
    return bool(rule) and rule["enabled"] == "True" and rule["direction"] == "Outbound" and \
        rule["action"] == "Block" and rule["profile"] == "Any" and \
        Path(os.path.expandvars(rule["program"])).resolve() == program.resolve()


def registry_value(key: str, name: str) -> str | None:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as handle:
            return str(winreg.QueryValueEx(handle, name)[0])
    except OSError:
        return None


def own_processes() -> list[psutil.Process]:
    found = []
    for process in psutil.process_iter(["name", "exe"]):
        try:
            exe = process.info["exe"]
            if exe and Path(exe).resolve().is_relative_to(INSTALL_DIR):
                found.append(process)
        except (psutil.Error, OSError, ValueError):
            continue
    return found


def backends() -> list[psutil.Process]:
    return [p for p in own_processes() if p.info["name"].casefold() == "sentrifaceedge.exe"]


def listening(processes: list[psutil.Process]) -> list[int]:
    ports = []
    for process in processes:
        try:
            ports += [c.laddr.port for c in process.net_connections(kind="inet") if c.status == psutil.CONN_LISTEN]
        except psutil.Error:
            continue
    return ports


def loopback_only(processes: list[psutil.Process]) -> bool:
    try:
        addresses = [c.laddr.ip for p in processes for c in p.net_connections(kind="inet") if c.status == psutil.CONN_LISTEN]
    except psutil.Error:
        return False
    return bool(addresses) and all(ip in {"127.0.0.1", "::1"} for ip in addresses)


def browsers() -> set[int]:
    return {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").casefold() in BROWSERS}


def wait(predicate, timeout: float, interval: float = 0.25):
    deadline = time.monotonic() + timeout
    while True:
        value = predicate()
        if value or time.monotonic() >= deadline:
            return value
        time.sleep(interval)


def visible_windows(pids: set[int]) -> list[dict]:
    from ctypes import wintypes as w

    user32 = ctypes.windll.user32
    callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    windows: list[dict] = []

    def visit(hwnd, _):
        owner = w.DWORD()
        user32.GetWindowThreadProcessId(w.HWND(hwnd), ctypes.byref(owner))
        if owner.value in pids and user32.IsWindowVisible(w.HWND(hwnd)):
            name, title = ctypes.create_unicode_buffer(128), ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(w.HWND(hwnd), name, 128)
            user32.GetWindowTextW(w.HWND(hwnd), title, 256)
            windows.append({"hwnd": int(hwnd), "pid": owner.value, "class": name.value, "title": title.value[:80]})
        return True

    user32.EnumWindows(callback(visit), 0)
    return windows


SHELL_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW"}


def minimize_foreign() -> int:
    """Minimize the runner's own windows (its agent terminal comes to the front) so input and
    screenshots reach the app. Windows of the installed app are never touched."""
    from ctypes import wintypes as w

    own = {p.pid for p in own_processes()}
    user32 = ctypes.windll.user32
    callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    targets: list[int] = []

    def visit(hwnd, _):
        owner = w.DWORD()
        user32.GetWindowThreadProcessId(w.HWND(hwnd), ctypes.byref(owner))
        name = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(w.HWND(hwnd), name, 128)
        if owner.value not in own and user32.IsWindowVisible(w.HWND(hwnd)) and name.value not in SHELL_CLASSES \
                and not user32.IsIconic(w.HWND(hwnd)) and user32.GetWindowTextLengthW(w.HWND(hwnd)) > 0:
            targets.append(int(hwnd))
        return True

    user32.EnumWindows(callback(visit), 0)
    for hwnd in targets:
        user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
    time.sleep(0.3 if targets else 0)
    return len(targets)


def consoles() -> list[dict]:
    """Console windows belonging to the installed app, including conhost-hosted ones."""
    pids = {p.pid for p in own_processes()}
    for process in own_processes():
        try:
            pids |= {c.pid for c in process.children(recursive=True)}
        except psutil.Error:
            pass
    return [w for w in visible_windows(pids) if w["class"] in {"ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS"}]


def ui_texts(pids: set[int], limit: int = 600) -> list[str]:
    """Names exposed through UI Automation by the app's visible windows (synthetic first-run copy only)."""
    import uiautomation as auto

    names: list[str] = []
    for window in visible_windows(pids):
        try:
            control = auto.ControlFromHandle(window["hwnd"])
            for item, _depth in auto.WalkControl(control, includeTop=True, maxDepth=60):
                name = (item.Name or "").strip()
                if name and name not in names:
                    names.append(name[:160])
                if len(names) >= limit:
                    return names
        except Exception:
            continue
    return names


def wait_for_text(needle: str, timeout: float) -> tuple[bool, list[str]]:
    seen: list[str] = []

    def found():
        nonlocal seen
        seen = ui_texts({p.pid for p in own_processes()})
        return any(needle.casefold() in text.casefold() for text in seen)

    return bool(wait(found, timeout, 1.0)), seen


def launch(env: dict | None = None, args: tuple[str, ...] = ()) -> subprocess.Popen:
    return subprocess.Popen([str(INSTALL_DIR / HOST), *args], cwd=INSTALL_DIR, env=env or os.environ.copy(),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def kill_all() -> None:
    for process in own_processes():
        try:
            process.kill()
        except psutil.Error:
            pass
    wait(lambda: not own_processes(), 20)


def close_window(host_pid: int) -> bool:
    windows = [w for w in visible_windows({host_pid}) if w["class"].startswith("Chrome_WidgetWin")]
    for window in windows:
        ctypes.windll.user32.PostMessageW(window["hwnd"], WM_CLOSE, 0, 0)
    return bool(windows)


def sample_usage(seconds: float) -> dict:
    processes = own_processes()
    for process in processes:
        try:
            process.cpu_percent(None)
        except psutil.Error:
            pass
    time.sleep(seconds)
    cpu = private = working = 0.0
    for process in processes:
        try:
            cpu += process.cpu_percent(None)
            memory = process.memory_info()
            private += getattr(memory, "private", memory.rss)
            working += memory.rss
        except psutil.Error:
            continue
    backend = 0.0
    for process in backends():
        try:
            backend += getattr(process.memory_info(), "private", 0)
        except psutil.Error:
            continue
    return {"processes": len(processes), "cpu_percent_total": round(cpu, 1), "cpu_cores": psutil.cpu_count(),
            "private_mb": round(private / 2**20, 1), "working_set_mb": round(working / 2**20, 1),
            "backend_private_mb": round(backend / 2**20, 1)}


def run_installer(installer: Path, log: Path, timeout: int = 600) -> tuple[int, float]:
    started = time.monotonic()
    code = subprocess.run([str(installer), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={log}"],
                          timeout=timeout).returncode
    return code, round(time.monotonic() - started, 1)


def uninstaller() -> Path | None:
    candidates = sorted(INSTALL_DIR.glob("unins*.exe"))
    return candidates[0] if candidates else None


def start_and_wait_interactive(report: Report, label: str, needle: str, env: dict | None = None) -> tuple[subprocess.Popen, float | None]:
    before = browsers()
    started = time.monotonic()
    host = launch(env)
    ready, texts = wait_for_text(needle, 120)
    elapsed = round(time.monotonic() - started, 2) if ready else None
    report.check(f"{label}: interactive screen shown", ready, expected=needle, seconds=elapsed,
                 texts=texts[:25] if not ready else None)
    report.check(f"{label}: one backend listening on loopback only", bool(wait(lambda: listening(backends()), 10)) and
                 len(backends()) == 1 and loopback_only(backends()), backends=len(backends()))
    report.check(f"{label}: no console window", not consoles(), consoles=consoles())
    report.check(f"{label}: no web browser started", not (browsers() - before))
    return host, elapsed


def stop_by_window(report: Report, label: str, host: subprocess.Popen) -> float | None:
    started = time.monotonic()
    sent = close_window(host.pid)
    gone = wait(lambda: not own_processes(), 60)
    elapsed = round(time.monotonic() - started, 2) if gone else None
    report.check(f"{label}: closing the window stops the app and its backend", sent and gone, seconds=elapsed,
                 remaining=[p.info["name"] for p in own_processes()])
    if not gone:
        kill_all()
    return elapsed


def expect_refused_start(report: Report, label: str, args: tuple[str, ...] = (), env: dict | None = None,
                         marker: Path | None = None) -> None:
    """The host must refuse before any backend, window content or debugging port exists."""
    host = launch(env, args)
    time.sleep(6)
    report.check(f"{label}: no backend started", not backends(), backends=len(backends()))
    ports = listening(own_processes())
    report.check(f"{label}: nothing listening", not ports, ports=ports)
    if marker is not None:
        report.check(f"{label}: injected code did not run", not marker.exists())
    report.observe(f"{label}-windows", [w["title"] for w in visible_windows({p.pid for p in own_processes()})])
    report.screenshot(label.replace(" ", "-"))
    kill_all()
    host.wait(10)


def protection_failure(report: Report, label: str, rule: str) -> None:
    powershell(f"Remove-NetFirewallRule -Name '{rule}' -ErrorAction Stop")
    host = launch()
    shown, texts = wait_for_text("offline protection", 60)
    report.check(f"{label}: start refused with the offline-protection message", shown, texts=None if shown else texts[:25])
    report.check(f"{label}: backend not serving", not listening(backends()))
    report.screenshot(label.replace(" ", "-"))
    kill_all()
    host.wait(10)


def ui_window(pid: int, dialog: bool = False):
    import uiautomation as auto

    wanted = (lambda c: c == "#32770") if dialog else (lambda c: c.startswith("Chrome_WidgetWin"))
    window = wait(lambda: next((w for w in visible_windows({pid}) if wanted(w["class"]) and w["title"]), None), 30, 0.5)
    if window is None:
        raise RuntimeError("window not found")
    minimize_foreign()
    ctypes.windll.user32.ShowWindow(window["hwnd"], 9)  # SW_RESTORE
    ctypes.windll.user32.SetForegroundWindow(window["hwnd"])
    root = auto.ControlFromHandle(window["hwnd"])
    try:
        root.SetActive()
    except Exception:  # noqa: BLE001 - activation is best effort; focus is checked per field
        pass
    return root


def scrolled(control):
    """Bring an element into view through its own UI Automation pattern, never by coordinates."""
    try:
        control.GetScrollItemPattern().ScrollIntoView()
    except Exception:  # noqa: BLE001 - elements already in view may not offer the pattern
        pass
    return control


def type_into(root, label: str, value: str) -> bool:
    import uiautomation as auto

    field = scrolled(root.EditControl(Name=label, searchDepth=60))
    field.SetFocus()
    focused = bool(wait(lambda: field.HasKeyboardFocus, 3, 0.2))
    if focused:
        auto.SendKeys(value, interval=0.02, waitTime=0.2)
    return focused


def short_texts(pid: int) -> list[str]:
    return [t for t in ui_texts({pid}) if len(t) < 160][:40]


def host_process() -> subprocess.Popen | psutil.Process:
    hosts = [p for p in own_processes() if p.info["name"].casefold() == HOST.casefold() and
             not any(a.startswith("--type=") for a in (p.cmdline() or []))]
    if not hosts:
        raise RuntimeError("the desktop window process is not running")
    return hosts[0]


def create_owner_account(report: Report, pid: int, password: str) -> bool:
    root = ui_window(pid)
    focus = {label: type_into(root, label, value)
             for label, value in (("Account name", "owner"), ("Password", password), ("Confirm password", password))}
    name = root.EditControl(Name="Account name", searchDepth=60).GetValuePattern().Value
    report.observe("account_fields_focused", focus)
    report.check("owner-account fields take keyboard focus and input", all(focus.values()) and name == "owner", name_ok=name == "owner")
    report.screenshot("owner-account-filled")
    button = scrolled(root.ButtonControl(Name="Create account", searchDepth=60))
    rect = button.BoundingRectangle
    report.observe("create_account_button", {"top": rect.top, "bottom": rect.bottom, "screen_height": ctypes.windll.user32.GetSystemMetrics(1)})
    report.check("Create account is reachable by scrolling at this screen size",
                 0 <= rect.top and rect.bottom <= ctypes.windll.user32.GetSystemMetrics(1))
    report.screenshot("owner-account-submit-in-view")
    button.GetInvokePattern().Invoke()
    return bool(wait(lambda: not any(FIRST_RUN in t for t in ui_texts({pid})), 60, 1.0))


def licence_screen(report: Report, pid: int) -> bool:
    """The restricted Settings view of an unlicensed installed build: licence panel with Activate."""
    seen: list[str] = []

    def shown():
        nonlocal seen
        seen = ui_texts({pid})
        return any("licen" in t.casefold() for t in seen) and any(t == "Activate" for t in seen)

    ok = bool(wait(shown, 60, 1.0))
    report.observe("licence_screen_texts", [t for t in seen if len(t) < 120][:40])
    return ok


def sign_in_with_keyboard(report: Report, pid: int, password: str) -> bool:
    """Account name, Tab to Password, Enter: the keyboard path an operator uses."""
    import uiautomation as auto

    try:
        root = ui_window(pid)
        if not type_into(root, "Account name", "owner"):
            return False
        auto.SendKeys("{Tab}", waitTime=0.3)
        moved = bool(root.EditControl(Name="Password", searchDepth=60).HasKeyboardFocus)
        auto.SendKeys(password, interval=0.02, waitTime=0.2)
        auto.SendKeys("{Enter}", waitTime=0.5)
        signed_in = bool(wait(lambda: not any(SIGN_IN in t for t in ui_texts({pid})), 60, 1.0))
        report.observe("keyboard_sign_in", {"tab_moved_to_password": moved, "signed_in": signed_in})
        return moved and signed_in
    except Exception as exc:  # noqa: BLE001
        report.observe("keyboard_sign_in_error", f"{type(exc).__name__}: {str(exc)[:200]}")
        return False


def restore_rule(which: str, program: Path) -> None:
    """Restore a rule exactly as the installer creates it, with the shipped policy script."""
    script = Path(__file__).resolve().parents[1] / "packaging" / "windows" / "Install-OfflinePolicy.ps1"
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script),
                    "-ExecutablePath", str(program), "-RuleName", RULES[which],
                    "-DisplayName", f"SentriFace Edge Desktop (Experimental) {which} - deny outbound connections"],
                   check=True, timeout=120, capture_output=True)


def press_dialog(pid: int, name: str) -> None:
    dialog = ui_window(pid, dialog=True)
    dialog.ButtonControl(Name=name, searchDepth=12).GetInvokePattern().Invoke()


def runtime_protection_loss(report: Report, which: str, program: Path, *, restore: bool, password: str | None = None) -> None:
    label = f"{which} rule lost mid-session"
    host = host_process()
    powershell(f"Remove-NetFirewallRule -Name '{RULES[which]}' -ErrorAction Stop")
    removed = time.monotonic()
    shown, texts = wait_for_text("no longer in place", 90)
    report.check(f"{label}: the operator is told why SentriFace stopped", shown, texts=None if shown else texts[:25])
    report.metric(f"protection_loss_detected_seconds_{which}", round(time.monotonic() - removed, 1) if shown else None)
    report.check(f"{label}: the service stops serving", bool(wait(lambda: not listening(backends()), 60)))
    report.check(f"{label}: the application window is hidden",
                 not [w for w in visible_windows({host.pid}) if w["class"].startswith("Chrome_WidgetWin")])
    report.check(f"{label}: firewall policy was not weakened", firewall_rule(RULES[which]) is None and
                 firewall_rule(BROWSER_RULE) is not None)
    report.screenshot(f"protection-lost-{which}")
    if restore:
        restore_rule(which, program)
        press_dialog(host.pid, "Try again")
        back, _ = wait_for_text(SIGN_IN if password else FIRST_RUN, 90)
        report.check(f"{label}: Try again recovers normally once protection is restored", back and len(backends()) == 1)
        if password:
            report.check(f"{label}: signing in again reaches the licence screen",
                         sign_in_with_keyboard(report, host.pid, password) and licence_screen(report, host.pid))
    else:
        press_dialog(host.pid, "Try again")
        refused, texts = wait_for_text("could not confirm its offline protection", 90)
        report.check(f"{label}: Try again without protection is refused", refused and not listening(backends()),
                     texts=None if refused else texts[:25])
        report.screenshot(f"protection-still-missing-{which}")
        press_dialog(host.pid, "Close")
        gone = wait(lambda: not own_processes(), 60)
        report.check(f"{label}: Close leaves no SentriFace process running", bool(gone),
                     remaining=[p.info["name"] for p in own_processes()])
        if not gone:
            kill_all()


def qualify(installer: Path, manifest: dict, edition: str, report: Report, work: Path) -> None:
    product = PRODUCTS[edition]
    library = Path(os.environ["LOCALAPPDATA"]) / "SentriFace"
    report.observe("runner", {"os": platform.platform(), "cpus": psutil.cpu_count(),
                              "memory_gb": round(psutil.virtual_memory().total / 2**30, 1)})
    report.check("installer matches the build manifest", sha256(installer) == manifest["installer_sha256"])
    report.metric("installer_bytes", installer.stat().st_size)
    report.check("fresh runner: no library and no desktop installation", not library.exists() and not INSTALL_DIR.exists())

    # A stand-in for the browser edition's rule. The desktop installer must leave it exactly as it is.
    decoy = Path(r"C:\SentriFaceBrowserDecoy\SentriFaceEdge.exe")
    powershell(f"New-NetFirewallRule -Name '{BROWSER_RULE}' -DisplayName 'decoy browser rule' -Direction Outbound "
               f"-Action Block -Profile Any -Program '{decoy}' | Out-Null")
    decoy_before = firewall_rule(BROWSER_RULE)

    # Install.
    code, seconds = run_installer(installer, work / "install.log")
    report.check("silent install succeeds", code == 0, exit_code=code)
    report.metric("install_seconds", seconds)
    host_exe, backend_exe = INSTALL_DIR / HOST, INSTALL_DIR / BACKEND
    report.check("installed under Program Files", host_exe.is_file() and backend_exe.is_file(), folder=str(INSTALL_DIR))
    files = [p for p in INSTALL_DIR.rglob("*") if p.is_file()]
    report.metric("installed_bytes", sum(p.stat().st_size for p in files))
    report.metric("installed_files", len(files))
    report.check("no model files installed", not any(p.suffix.casefold() == ".onnx" for p in files))
    report.check("installed host is the built host", sha256(host_exe) == manifest["host"]["sha256"])
    report.check("installed backend is the built backend", sha256(backend_exe) == manifest["backend"]["sha256"])
    report.check("open-codec FFmpeg installed", sha256(INSTALL_DIR / "ffmpeg.dll") == manifest["host"]["ffmpeg_sha256"])
    report.check("Electron default app absent", not (INSTALL_DIR / "resources" / "default_app.asar").exists())
    report.check("fuses recorded as required", manifest["host"]["fuses"] == {
        "RunAsNode": "disabled", "EnableCookieEncryption": "enabled", "EnableNodeOptionsEnvironmentVariable": "disabled",
        "EnableNodeCliInspectArguments": "disabled", "EnableEmbeddedAsarIntegrityValidation": "enabled",
        "OnlyLoadAppFromAsar": "enabled", "LoadBrowserProcessSpecificV8Snapshot": "disabled",
        "GrantFileProtocolExtraPrivileges": "disabled"})
    for exe, expected in ((host_exe, product), (backend_exe, BACKEND_PRODUCTS[edition])):
        name = powershell(f"(Get-Item -LiteralPath '{exe}').VersionInfo.ProductName").strip()
        report.check(f"{exe.name} product name", name == expected, actual=name)
    signature = powershell(f"(Get-AuthenticodeSignature -LiteralPath '{host_exe}').Status")
    report.observe("host_signature", signature)
    uninstall_key = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_ID}_is1"
    report.check("uninstall registration", registry_value(uninstall_key, "DisplayName") == product,
                 display_name=registry_value(uninstall_key, "DisplayName"), version=registry_value(uninstall_key, "DisplayVersion"))
    report.check("edition registered", registry_value(REGISTRY_KEY, "Edition") == edition)
    shortcut = Path(os.environ["ProgramData"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{product}.lnk"
    report.check("Start menu shortcut", shortcut.is_file())
    report.check("host firewall rule covers the window and its Chromium processes", rule_covers(firewall_rule(RULES["host"]), host_exe))
    report.check("backend firewall rule covers the service", rule_covers(firewall_rule(RULES["backend"]), backend_exe))
    report.check("browser-edition rule untouched by install", firewall_rule(BROWSER_RULE) == decoy_before)

    # Refusals: the installed host takes nothing from its command line or environment.
    expect_refused_start(report, "debugging switch refused", ("--remote-debugging-port=9339",))
    expect_refused_start(report, "development option refused", ("--sentriface-data-dir=C:\\elsewhere",))
    expect_refused_start(report, "Chromium switch refused", ("--no-sandbox",))
    marker = work / "run-as-node-marker.txt"
    env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1"}
    script = f"require('fs').writeFileSync({json.dumps(str(marker))}, 'x')"
    expect_refused_start(report, "run-as-node refused", ("-e", script), env, marker)
    # Started without --desktop-service, a desktop backend explains itself in a message box and serves nothing.
    refused = subprocess.Popen([str(backend_exe)], cwd=backend_exe.parent)
    time.sleep(6)
    alive = refused.poll() is None
    report.check("backend never serves the browser interface", not (alive and listening([psutil.Process(refused.pid)])),
                 exited=refused.poll())
    report.screenshot("backend-started-directly")
    if alive:
        refused.kill()
    for label, extra in (("dev runtime", ["--runtime", "dev"]), ("source ONNX switch", ["--allow-unpackaged-source-onnx"]),
                         ("development profile", ["--development-profile", "defence"])):
        # A pipe, as the host provides. NUL counts as a terminal on Windows and is refused earlier (not_supervised).
        out = subprocess.run([str(backend_exe), "--desktop-service", "--data-dir", str(work / "never"), *extra],
                             capture_output=True, text=True, timeout=60, input="")
        line = (out.stdout.strip().splitlines() or ["{}"])[0]
        record = json.loads(line) if line.startswith("{") else {}
        report.check(f"backend refuses {label}", out.returncode == 2 and record.get("reason") == "runtime",
                     exit_code=out.returncode, reason=record.get("reason"))
    report.check("refusals created no library", not (work / "never").exists())

    # First launch: no models, no licence, a fresh library.
    host, first = start_and_wait_interactive(report, "first launch", FIRST_RUN)
    report.metric("first_start_seconds", first)
    report.screenshot("first-launch-owner-account")
    report.check("first launch created the library in the user profile", library.is_dir())
    report.metric("idle_after_first_start", sample_usage(15))
    report.observe("process_names", sorted({p.info["name"] for p in own_processes()}))
    report.check("models are not bundled and the app starts without them", not (library / "models").exists() or
                 not any((library / "models").rglob("*.onnx")))

    # Second instance: refused in favour of the existing window.
    second = launch()
    exited = wait(lambda: second.poll() is not None, 20)
    report.check("second instance exits and leaves one backend", bool(exited) and len(backends()) == 1,
                 backends=len(backends()))

    # Owner account through UI Automation elements only: no screen coordinates, so a control below
    # the visible part of a 1024x768 window is scrolled into view, focused and invoked.
    password = "Lantern-" + secrets.token_hex(6) + "-Quartz-58"
    account_created = licensed_screen = False
    try:
        account_created = create_owner_account(report, host.pid, password)
        report.check("owner account created through the installed window", account_created,
                     texts=None if account_created else short_texts(host.pid))
        licensed_screen = licence_screen(report, host.pid)
        report.check("unlicensed installed build asks for a licence after the owner account", licensed_screen,
                     texts=None if licensed_screen else short_texts(host.pid))
    except Exception as exc:
        report.check("owner account created through the installed window", False, error=f"{type(exc).__name__}: {str(exc)[:200]}")
        report.check("unlicensed installed build asks for a licence after the owner account", False)
    report.screenshot("licence-entry")

    # Protection lost mid-session (window rule): explained, nothing served, recovery once restored.
    runtime_protection_loss(report, "host", host_exe, restore=True, password=password if account_created else None)
    report.metric("shutdown_seconds_window_close", stop_by_window(report, "first session", host_process()))
    report.check("library kept after closing", library.is_dir())

    # Warm start with NODE_OPTIONS injection, then an external stop as the installer sends it.
    marker = work / "node-options-marker.txt"
    payload = work / "inject.js"
    payload.write_text(f"require('fs').writeFileSync({json.dumps(str(marker))}, 'x')\n", encoding="utf-8")
    env = {**os.environ, "NODE_OPTIONS": f"--require {payload}"}
    returning = SIGN_IN if account_created else FIRST_RUN
    host, warm = start_and_wait_interactive(report, "warm launch", returning, env)
    report.metric("warm_start_seconds", warm)
    report.check("NODE_OPTIONS ignored by the installed host", not marker.exists())
    report.screenshot("warm-launch-sign-in")
    report.check("owner account persists after restart: keyboard sign-in reaches the licence screen",
                 account_created and sign_in_with_keyboard(report, host.pid, password) and licence_screen(report, host.pid))
    report.screenshot("warm-launch-signed-in")
    report.metric("idle_after_warm_start", sample_usage(10))
    # A longer idle sample with the protection watch active, to measure its cost.
    report.metric("idle_60s_with_protection_watch", sample_usage(60))
    started = time.monotonic()
    helper = subprocess.run([str(backend_exe), "--request-shutdown"], timeout=60, cwd=backend_exe.parent)
    gone = wait(lambda: not own_processes(), 60)
    report.check("installer stop request closes the window and backend quietly", helper.returncode == 0 and bool(gone),
                 exit_code=helper.returncode)
    report.metric("shutdown_seconds_external_request", round(time.monotonic() - started, 2) if gone else None)
    if not gone:
        kill_all()

    # Protection lost mid-session (service rule), not restored: Try again refuses, Close leaves nothing running.
    host, _ = start_and_wait_interactive(report, "launch before service-rule loss", returning)
    runtime_protection_loss(report, "backend", backend_exe, restore=False)
    restore_rule("backend", backend_exe)
    report.check("service rule restored for the next steps", rule_covers(firewall_rule(RULES["backend"]), backend_exe))

    # Fail closed at start: each firewall rule removed in turn, then restored by reinstalling.
    for which in ("host", "backend"):
        protection_failure(report, f"{which} rule removed", RULES[which])
        code, seconds = run_installer(installer, work / f"reinstall-{which}.log")
        report.check(f"reinstall after {which} rule removal succeeds", code == 0, exit_code=code)
        report.metric(f"reinstall_seconds_{which}", seconds)
        report.check(f"reinstall restores the {which} rule", rule_covers(firewall_rule(RULES[which]), host_exe if which == "host" else backend_exe))
    report.check("browser-edition rule untouched by reinstall", firewall_rule(BROWSER_RULE) == decoy_before)

    # The library survives reinstall: the owner account still exists (sign-in, not first run).
    host, again = start_and_wait_interactive(report, "launch after reinstall", returning)
    report.metric("start_after_reinstall_seconds", again)
    report.check("library and owner account kept through reinstall", account_created and again is not None and
                 sign_in_with_keyboard(report, host.pid, password) and licence_screen(report, host.pid))

    # Uninstall while the app is running: it is asked to close, then removed.
    removal = uninstaller()
    started = time.monotonic()
    code = subprocess.run([str(removal), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={work / 'uninstall.log'}"],
                          timeout=600).returncode if removal else -1
    # The uninstaller hands over to a temporary copy of itself, so wait for its results.
    wait(lambda: registry_value(uninstall_key, "DisplayName") is None and not (INSTALL_DIR / HOST).exists(), 180, 1.0)
    wait(lambda: not own_processes(), 30)
    report.check("silent uninstall succeeds while the app is open", code == 0 and not own_processes(), exit_code=code)
    report.metric("uninstall_seconds", round(time.monotonic() - started, 1))
    if own_processes():
        kill_all()
    report.check("program files removed", not (INSTALL_DIR / HOST).exists() and not (INSTALL_DIR / BACKEND).exists(),
                 leftovers=[str(p.relative_to(INSTALL_DIR)) for p in INSTALL_DIR.rglob("*")][:20] if INSTALL_DIR.exists() else [])
    report.check("uninstall registration removed", registry_value(uninstall_key, "DisplayName") is None)
    report.check("edition registration removed", registry_value(REGISTRY_KEY, "Edition") is None)
    report.check("Start menu shortcut removed", not shortcut.exists())
    report.check("both desktop firewall rules removed", firewall_rule(RULES["host"]) is None and firewall_rule(RULES["backend"]) is None)
    report.check("browser-edition rule untouched by uninstall", firewall_rule(BROWSER_RULE) == decoy_before)
    report.check("user library kept after uninstall", library.is_dir() and any(library.iterdir()))
    report.observe("window_profile_kept", (library.parent / "SentriFace-Desktop").is_dir())
    powershell(f"Remove-NetFirewallRule -Name '{BROWSER_RULE}' -ErrorAction SilentlyContinue")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--installer", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True, help="desktop-build-manifest.json from the build")
    parser.add_argument("--edition", choices=sorted(PRODUCTS), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if sys.platform != "win32" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        print("Installer qualification runs only on a disposable GitHub-hosted Windows runner.", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    work = Path(os.environ["RUNNER_TEMP"]) / "desktop-qualification"
    work.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    manifest["installer_sha256"] = (args.installer.with_name(args.installer.name + ".sha256").read_text(encoding="ascii").split()[0])
    report = Report(args.out / f"installer-qualification-{args.edition}.json", args.out)
    report.data.update({"edition": args.edition, "product": PRODUCTS[args.edition], "commit": manifest["commit"],
                        "installer": args.installer.name, "installer_sha256": manifest["installer_sha256"],
                        "class": "production-candidate installer (unsigned, experimental)"})
    try:
        qualify(args.installer.resolve(), manifest, args.edition, report, work)
    except Exception as exc:
        report.check("qualification ran to completion", False, error=f"{type(exc).__name__}: {str(exc)[:300]}",
                     trace=traceback.format_exc().splitlines()[-6:])
        kill_all()
    finally:
        report.write()
        for log in work.glob("*.log"):
            # Inno logs name runner paths only. Keep them as evidence of what setup did.
            shutil.copyfile(log, args.out / f"{args.edition}-{log.name}")
    summary = report.data["summary"]
    print(f"Desktop installer qualification ({args.edition}): {summary['passed']}/{summary['total']} passed")
    return 0 if not summary["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
