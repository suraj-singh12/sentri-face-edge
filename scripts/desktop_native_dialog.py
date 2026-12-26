"""Answer the real OS file chooser opened by the desktop window (#238). Acceptance only.

Windows: finds the common file dialog owned by the host's process tree and uses its
own File name field and OK or Cancel button. No desktop-wide keystrokes.
Linux: uses xdotool on the job's private Xvfb display only.
Adapted from the W0 harness at c5cc246f (experiments/standalone/w0/windows.py, picker.py).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil


def available() -> bool:
    if sys.platform == "win32":
        return os.environ.get("GITHUB_ACTIONS") == "true"
    if sys.platform == "linux":
        return os.environ.get("SFE_PRIVATE_XVFB") == "1" and shutil.which("xdotool") is not None
    return False


DIALOG_WAIT_SECONDS = 30  # A fresh hosted runner can take over 10 s to create its first shell dialog.


def choose(pid: int, action: str, file: Path) -> None:
    if action not in {"cancel", "select"}:
        raise ValueError(action)
    if sys.platform == "win32":
        _windows(pid, action, file)
    elif sys.platform == "linux":
        _linux(pid, action, file)
    else:
        raise RuntimeError("No native chooser automation on this platform")


def _windows(pid: int, action: str, file: Path) -> None:
    import ctypes as c
    from ctypes import wintypes as w

    user32 = c.windll.user32
    callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    tree = {pid, *(child.pid for child in psutil.Process(pid).children(recursive=True))}

    def owner(hwnd) -> int:
        process = w.DWORD()
        user32.GetWindowThreadProcessId(w.HWND(hwnd), c.byref(process))
        return process.value

    def class_name(hwnd) -> str:
        buffer = c.create_unicode_buffer(128)
        user32.GetClassNameW(w.HWND(hwnd), buffer, 128)
        return buffer.value

    found: list[int] = []

    def visit(hwnd, _):
        if user32.IsWindowVisible(w.HWND(hwnd)) and class_name(hwnd) == "#32770" and owner(hwnd) in tree:
            found.append(hwnd)
        return True

    deadline = time.monotonic() + DIALOG_WAIT_SECONDS
    while time.monotonic() < deadline:
        found.clear()
        user32.EnumWindows(callback(visit), 0)
        if found:
            break
        time.sleep(0.1)
    if len(found) != 1:
        raise RuntimeError(f"Expected one file dialog within {DIALOG_WAIT_SECONDS} s, found {len(found)}")
    dialog = w.HWND(found[0])
    time.sleep(0.5)
    if action == "select":
        edits: list[int] = []

        def collect(child, _):
            if class_name(child) == "Edit" and user32.IsWindowVisible(w.HWND(child)) and owner(child) in tree:
                edits.append(child)
            return True

        user32.EnumChildWindows(dialog, callback(collect), 0)
        if len(edits) != 1:
            raise RuntimeError(f"Expected one file name field, found {len(edits)}")
        if not user32.SendMessageW(w.HWND(edits[0]), 0x000C, 0, str(file)):  # WM_SETTEXT
            raise RuntimeError("Could not enter the file name")
    button = user32.GetDlgItem(dialog, 1 if action == "select" else 2)  # IDOK / IDCANCEL
    if not button or owner(button) not in tree:
        raise RuntimeError("Dialog button unavailable")
    user32.PostMessageW(w.HWND(button), 0x00F5, 0, 0)  # BM_CLICK


def _linux(pid: int, action: str, file: Path) -> None:
    def xdotool(*arguments: str) -> str:
        return subprocess.check_output(["xdotool", *arguments], text=True, timeout=15)

    # No window manager on the private display: focus directly, as W0 did.
    windows = subprocess.check_output(
        ["xdotool", "search", "--sync", "--onlyvisible", "--all", "--name", "^(Open|Open File|Select File)"],
        text=True, timeout=20,
    ).split()
    picker = windows[-1]
    time.sleep(0.5)
    xdotool("windowfocus", picker, "key", "Escape" if action == "cancel" else "ctrl+l")
    if action == "cancel":
        return
    time.sleep(0.3)
    xdotool("type", "--delay", "8", str(file))
    time.sleep(1)
    size = dict(line.split("=") for line in xdotool("getwindowgeometry", "--shell", picker).splitlines() if "=" in line)
    # The dialog's Open button sits at its lower right.
    xdotool("mousemove", "--window", picker, str(int(size["WIDTH"]) - 51), str(int(size["HEIGHT"]) - 30), "click", "1")


def _windows_tree_windows(pid: int) -> list[dict]:
    import ctypes as c
    from ctypes import wintypes as w

    user32 = c.windll.user32
    callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    try:
        tree = {pid, *(child.pid for child in psutil.Process(pid).children(recursive=True))}
    except psutil.Error:
        return []
    windows: list[dict] = []

    def visit(hwnd, _):
        process = w.DWORD()
        user32.GetWindowThreadProcessId(w.HWND(hwnd), c.byref(process))
        if process.value in tree and user32.IsWindowVisible(w.HWND(hwnd)):
            name = c.create_unicode_buffer(128)
            title = c.create_unicode_buffer(256)
            user32.GetClassNameW(w.HWND(hwnd), name, 128)
            user32.GetWindowTextW(w.HWND(hwnd), title, 256)
            windows.append({"hwnd": int(hwnd), "class": name.value, "title": title.value[:80]})
        return True

    user32.EnumWindows(callback(visit), 0)
    return windows


def diagnose(pid: int) -> dict:
    """Visible windows of the host's process tree, for a failed chooser step."""
    if sys.platform != "win32":
        return {"platform": sys.platform}
    try:
        import ctypes as c

        foreground = int(c.windll.user32.GetForegroundWindow() or 0)
        return {"windows": _windows_tree_windows(pid), "foreground": foreground}
    except Exception as exc:  # diagnostics only
        return {"error": type(exc).__name__}


def dismiss(pid: int) -> int:
    """Cancel every file dialog still open in the host's process tree."""
    if sys.platform != "win32":
        return 0
    import ctypes as c
    from ctypes import wintypes as w

    user32 = c.windll.user32
    dismissed = 0
    for window in _windows_tree_windows(pid):
        if window["class"] == "#32770":
            button = user32.GetDlgItem(w.HWND(window["hwnd"]), 2)  # IDCANCEL
            if button:
                user32.PostMessageW(w.HWND(button), 0x00F5, 0, 0)
                dismissed += 1
    return dismissed
