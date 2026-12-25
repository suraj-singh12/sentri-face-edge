"""Paired synthetic GUI trials. Run under a private Xvfb and Secret Service on Linux."""
import argparse
import base64
from contextlib import ExitStack
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

import cv2
import numpy as np
import psutil
from playwright.sync_api import sync_playwright

from lab import HERE, lab

clock = time.perf_counter


class Tree:
    """Sum the live processes, counting shared pages proportionally on Linux."""
    def __init__(self):
        self.roots = []
        self.seen = set()

    def sample(self):
        for root in self.roots:
            try:
                self.seen.update([root, *root.children(recursive=True)])
            except psutil.NoSuchProcess:
                continue
        rss = pss = cpu = n = 0
        for proc in self.seen:
            try:
                if not proc.is_running() or proc.status() == psutil.STATUS_ZOMBIE:
                    continue
                mem = proc.memory_full_info()
                times = proc.cpu_times()
                cpu += times.user + times.system
                rss += mem.rss
                pss += getattr(mem, "pss", 0)
                n += 1
            except psutil.NoSuchProcess:
                continue
        return {"rss": round(rss / 2**20), "pss": round(pss / 2**20) or None,
                "processes": n, "cpu": round(cpu, 3)}


def idle(tree):
    time.sleep(1)
    before = tree.sample()
    start = clock()
    time.sleep(5)
    after = tree.sample()
    elapsed = clock() - start
    percent = round(100 * (after["cpu"] - before["cpu"]) / elapsed, 1)
    return {"idle": after, "cpu_pct_one_core": percent if before["processes"] == after["processes"] else None}


def fixture(env, seed):
    # Same generator and dimensions as tests/test_browser_smoke.py::_image.
    image = np.random.default_rng(seed).integers(0, 255, (240, 240, 3), dtype=np.uint8)
    cv2.circle(image, (120, 120), 70, (200, 180, 160), -1)
    file = Path(env["SFE_LAB"]) / "test.png"
    ok, encoded = cv2.imencode(".png", image)
    assert ok
    file.write_bytes(encoded.tobytes())
    return file


def ms(start):
    return round(1000 * (clock() - start))


def desktop(args, env, file, tree):
    mode = "picker" if args.picker else "auto"
    started = clock()
    proc = subprocess.Popen([args.electron, HERE / "check.cjs"], env=dict(env, SFE_CHECK=mode),
                            stdout=subprocess.PIPE, text=True)
    tree.roots.append(psutil.Process(proc.pid))
    messages = queue.Queue()

    def read():
        for line in proc.stdout:
            if line.startswith("LAB "):
                messages.put(json.loads(line[4:]))
        messages.put(None)

    threading.Thread(target=read, daemon=True).start()
    data = {}
    while True:
        msg = messages.get(timeout=45)
        if msg is None:
            break
        name, value = msg["event"], msg.get("value")
        if name in ("ready", "gate", "login"):
            data[name + "_ms"] = ms(started)
        if name == "ready":
            data["backend_ms"] = value
        elif name == "gate":
            data["screen"] = value
        elif name == "login":
            data.update(idle(tree))
        elif name in ("isolation", "activate"):
            data[name] = True
        elif name == "picker":
            # Only use on an isolated test display, never a shared desktop.
            picker = subprocess.check_output(
                ["timeout", "8", "xdotool", "search", "--sync", "--onlyvisible", "--name", "^Open"],
                text=True).splitlines()[-1]
            time.sleep(0.4)
            subprocess.run(["xdotool", "windowfocus", picker, "key", "ctrl+l"], check=True)
            time.sleep(0.3)
            subprocess.run(["xdotool", "type", "--delay", "8", str(file)], check=True)
            time.sleep(1)
            geom = subprocess.check_output(["xdotool", "getwindowgeometry", "--shell", picker], text=True)
            size = dict(line.split("=") for line in geom.splitlines())
            # Enter produced a cancel event in this GTK test. Click Open explicitly.
            subprocess.run(["xdotool", "mousemove", "--window", picker, str(int(size["WIDTH"]) - 51),
                            str(int(size["HEIGHT"]) - 30), "click", "1"], check=True)
        elif name in ("navigate", "upload", "picked"):
            data[name + "_ms"] = value
            if name != "navigate":
                data["active"] = tree.sample()
        elif name == "closing":
            closed = clock()
        elif name == "ended" and "failed" not in data:
            data["backend_close_ms"] = ms(closed)
        elif name == "failed":
            data[name] = value
    code = proc.wait(timeout=10)
    if code or "failed" in data or not data.get("activate"):
        raise RuntimeError((code, data))
    data["close_ms"] = ms(closed)
    return data


def baseline(args, env, file, tree, playwright):
    script = (HERE / "journey.js").read_text()
    png = base64.b64encode(file.read_bytes()).decode("ascii")
    existing = set(psutil.Process().children(recursive=True))
    started = clock()
    with subprocess.Popen([sys.executable, "-I", HERE / "sidecar.py", "--browser-baseline"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env) as backend:
        tree.roots.append(psutil.Process(backend.pid))
        port = json.loads(backend.stdout.readline())["port"]
        data = {"ready_ms": ms(started)}
        data["backend_ms"] = data["ready_ms"]
        browser = playwright.chromium.launch(executable_path=args.chromium, headless=False,
                                             chromium_sandbox=True, args=["--window-size=1280,900"])
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(f"http://127.0.0.1:{port}/")
            processes = set(psutil.Process().children(recursive=True)) - existing
            tree.roots.extend(p for p in processes if p.ppid() in {q.pid for q in existing})
            assert len(tree.roots) >= 2
            def run(step):
                return page.evaluate(script, step)
            data["screen"] = run("gate")
            data["gate_ms"] = ms(started)
            run("login")
            data["login_ms"] = ms(started)
            data.update(idle(tree))
            time.sleep(1)
            data["navigate_ms"] = run("navigate")
            data["upload_ms"] = page.evaluate("png => (" + script + ")('upload', png)", png)
            data["active"] = tree.sample()
            closed = clock()
        finally:
            browser.close()
            begin = clock()
            backend.stdin.close()
            assert backend.wait(timeout=15) == 0
            data["backend_close_ms"] = ms(begin)
        data["close_ms"] = ms(closed)
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("electron", type=Path)
    parser.add_argument("--chromium", default="/usr/lib/chromium/chromium")
    parser.add_argument("--rounds", type=int, default=4)
    parser.add_argument("--desktop-only", action="store_true")
    parser.add_argument("--picker", action="store_true", help="isolated English Xvfb only")
    args = parser.parse_args()
    args.electron = args.electron.resolve()
    if args.picker and (sys.platform != "linux" or os.getenv("SFE_PRIVATE_XVFB") != "1"):
        parser.error("picker requires SFE_PRIVATE_XVFB=1 on a disposable Linux display")
    with ExitStack() as stack:
        modes = ["desktop"] if args.desktop_only else ["desktop", "browser"]
        labs = {mode: stack.enter_context(lab()) for mode in modes}
        if "browser" in modes:
            playwright = stack.enter_context(sync_playwright())
        for i in range(args.rounds):
            for mode in modes[::1 if i % 2 == 0 else -1]:
                env = labs[mode]
                file = fixture(env, i + 1)
                tree = Tree()
                data = (desktop(args, env, file, tree) if mode == "desktop"
                        else baseline(args, env, file, tree, playwright))
                time.sleep(1)
                data["live_after_1s"] = tree.sample()["processes"]
                data["zombies_after_1s"] = sum(
                    p.is_running() and p.status() == psutil.STATUS_ZOMBIE for p in tree.seen)
                print(json.dumps({"mode": mode, "trial": i + 1, **data}), flush=True)
                assert data["screen"] == ("setup" if i == 0 else "login")


if __name__ == "__main__":
    main()
