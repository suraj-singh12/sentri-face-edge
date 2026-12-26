"""Real-window acceptance for the opt-in desktop host (#237, #239, #238).

Synthetic recognition, disposable libraries and generated credentials only. Writes
sanitized JSON records and screenshots of the synthetic interface to --out. Run on
a disposable desktop session with the OS key store available:

    python scripts/desktop_acceptance.py --out evidence [--cycles 10] [--paired 7]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
from desktop_dev import DESKTOP, ensure_runtime, host_command, host_environment  # noqa: E402
import desktop_native_dialog  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WIN = sys.platform == "win32"
CHROME = {
    "win32": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "linux": "/usr/bin/google-chrome",
    "darwin": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
}


def now_ms() -> int:
    return time.time_ns() // 1_000_000


def synthetic_png(path: Path, seed: int = 237) -> Path:
    import cv2
    import numpy as np

    rng = np.random.default_rng(seed)
    image = (rng.random((360, 360, 3)) * 64).astype("uint8")
    cv2.circle(image, (180, 170), 110, (180, 170, 160), -1)
    cv2.circle(image, (140, 140), 14, (40, 40, 40), -1)
    cv2.circle(image, (220, 140), 14, (40, 40, 40), -1)
    cv2.ellipse(image, (180, 220), (45, 18), 0, 0, 180, (60, 40, 40), 6)
    ok, encoded = cv2.imencode(".png", image)
    assert ok
    path.write_bytes(encoded.tobytes())
    return path


class Tree:
    """Sample a process tree: resident memory, CPU time and members."""

    def __init__(self, *pids: int) -> None:
        self.roots = [psutil.Process(pid) for pid in pids]
        self.seen: set[psutil.Process] = set()
        self.peak = 0
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def attach(self, pid: int) -> None:
        self.roots.append(psutil.Process(pid))

    def sample(self) -> dict:
        for root in list(self.roots):
            try:
                self.seen.update([root, *root.children(recursive=True)])
            except psutil.Error:
                pass
        rss = cpu = count = 0
        for proc in list(self.seen):
            try:
                if not proc.is_running() or proc.status() == psutil.STATUS_ZOMBIE:
                    continue
                times = proc.cpu_times()
                cpu += times.user + times.system
                rss += proc.memory_info().rss
                count += 1
            except psutil.Error:
                continue
        mib = round(rss / 2**20)
        self.peak = max(self.peak, mib)
        return {"rss": mib, "cpu": cpu, "n": count}

    def _loop(self) -> None:
        while not self.stop.is_set():
            self.sample()
            self.stop.wait(0.25)

    def live(self) -> int:
        return sum(1 for proc in self.seen if _alive(proc))

    def close(self) -> None:
        self.stop.set()
        self.thread.join(2)


def _alive(proc: psutil.Process) -> bool:
    try:
        return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
    except psutil.Error:
        return False


def scan(directory: Path, needles: list[bytes]) -> dict:
    files = matches = size = 0
    names = []
    if directory.exists():
        for path in directory.rglob("*"):
            if path.is_symlink() or not path.is_file():
                continue
            files += 1
            try:
                data = path.read_bytes()
            except OSError:
                continue
            size += len(data)
            names.append(str(path.relative_to(directory)).replace("\\", "/"))
            if any(needle in data for needle in needles):
                matches += 1
    # Names only, collapsed to the top two levels. No contents leave the job.
    tops = sorted({"/".join(name.split("/")[:2]) for name in names})
    return {"files": files, "bytes": size, "matches": matches, "entries": tops[:60]}


class Lab:
    def __init__(self, out: Path, root: Path) -> None:
        self.out = out
        self.root = root
        self.electron = ensure_runtime()
        self.png = synthetic_png(root / "synthetic.png")
        # Reference media cannot become Event media later, so Check a photo uses its own image.
        self.check = synthetic_png(root / "check.png", 404)
        # A nested folder of distinct synthetic photos for Review photos (#238).
        self.folder = root / "Synthetic batch"
        for relative, seed in (("one.png", 301), ("Day two/two.png", 302), ("Day two/Late/three.png", 303)):
            target = self.folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            synthetic_png(target, seed)
        self.account = {"username": "acceptance-owner", "password": "Synthetic-" + secrets.token_urlsafe(18)}
        self.canary = "SFE-CANARY-" + secrets.token_hex(6)
        self.records: list[dict] = []

    def redact(self, text: str) -> str:
        return text.replace(self.account["password"], "<password>").replace(self.canary, "<canary>")

    def library(self, name: str) -> Path:
        return self.root / name

    def save(self, record: dict) -> dict:
        self.records.append(record)
        with (self.out / "records.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, separators=(",", ":")) + "\n")
        print("DESKTOP", json.dumps(record, separators=(",", ":"))[:1500], flush=True)
        return record

    def launch(self, scenario: str, library: str = "library", *, dialogs=(), timeout=90, label=None, profile=None) -> dict:
        data_dir = self.library(library)
        run_out = self.root / "runs" / (label or scenario)
        run_out.mkdir(parents=True, exist_ok=True)
        events_path = run_out / "events.ndjson"
        events_path.write_bytes(b"")
        env = host_environment(dict(os.environ))
        env.update(
            SFE_ACCEPTANCE_OUT=str(run_out), SFE_ACCEPTANCE_SCENARIO=scenario,
            SFE_ACCEPTANCE_USER=self.account["username"], SFE_ACCEPTANCE_PASSWORD=self.account["password"],
            SFE_ACCEPTANCE_CANARY=self.canary, SFE_ACCEPTANCE_PNG=str(self.png),
            SFE_ACCEPTANCE_DIALOGS=json.dumps(list(dialogs)), SFE_ACCEPTANCE_FOLDER=str(self.folder), SFE_ACCEPTANCE_CHECK=str(self.check),
            SFE_ACCEPTANCE_PICKER="1" if desktop_native_dialog.available() else "",
        )
        command = host_command(self.electron, data_dir, "dev", entry=DESKTOP / "test" / "acceptance.cjs", profile=profile)
        started = now_ms()
        with (run_out / "host-stderr.txt").open("wb") as stderr:
            proc = subprocess.Popen(command, env=env, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=stderr)
        tree = Tree(proc.pid)
        record = {"scenario": label or scenario, "platform": sys.platform, "events": {}, "profile": profile}
        offset = 0
        closing = None
        backend_pid = None
        idle = {}
        deadline = time.monotonic() + timeout
        try:
            while True:
                lines = events_path.read_text(encoding="utf-8").splitlines()
                for line in lines[offset:]:
                    offset += 1
                    event = json.loads(line)
                    name, value, at = event["event"], event["value"], event["at"]
                    print("EVENT", label or scenario, name, self.redact(json.dumps(value))[:300], at - started, flush=True)
                    record["events"].setdefault(name, value if value is not None else True)
                    if name == "workflow":
                        record.setdefault("workflows", {})[value[0]] = {"ok": value[1], "detail": value[2]}
                    if name == "picker":
                        threading.Thread(target=self.answer_picker, args=(proc.pid, value, record), daemon=True).start()
                    if name == "picker-cleanup":
                        record.setdefault("picker_diagnostics", []).append(desktop_native_dialog.diagnose(proc.pid))
                        desktop_native_dialog.dismiss(proc.pid)
                    if name in {"ready", "shown", "gate", "workspace"} and f"{name}_ms" not in record:
                        record[f"{name}_ms"] = at - started
                    if name == "spawned" and value:
                        backend_pid = value[0]
                    if name == "idle-begin":
                        idle = {"start": tree.sample(), "t": time.monotonic()}
                    if name == "idle-end" and idle:
                        end = tree.sample()
                        record["idle_rss_mib"] = end["rss"]
                        record["idle_cpu_pct"] = round(100 * (end["cpu"] - idle["start"]["cpu"]) / (time.monotonic() - idle["t"]), 2)
                        record["idle_processes"] = end["n"]
                    if name == "review":
                        record["active_rss_mib"] = tree.sample()["rss"]
                    if name == "screenshot":
                        source = run_out / f"{value}.png"
                        if source.exists():
                            (self.out / f"{record['scenario']}-{value}.png").write_bytes(source.read_bytes())
                    if name == "closing":
                        closing = at
                    if name == "kill-backend" and value:
                        time.sleep(1.0)
                        psutil.Process(value).kill()
                    if name == "kill-host":
                        time.sleep(0.5)
                        proc.kill()
                if proc.poll() is not None:
                    break
                if time.monotonic() > deadline:
                    record["timeout"] = True
                    proc.kill()
                    break
                time.sleep(0.05)
            record["code"] = proc.wait(30)
            ended = now_ms()
            if closing:
                record["shutdown_ms"] = ended - closing
            # The backend may still be finishing durable work after an abnormal host exit.
            if backend_pid:
                try:
                    psutil.Process(backend_pid).wait(30)
                    record["backend_exit_after_ms"] = now_ms() - ended
                except psutil.NoSuchProcess:
                    record["backend_exit_after_ms"] = 0
                except psutil.TimeoutExpired:
                    record["backend_survived"] = True
            time.sleep(1.5)
            record["survivors"] = tree.live()
            record["peak_rss_mib"] = tree.peak
        finally:
            tree.close()
            for proc_left in list(tree.seen):
                if _alive(proc_left):
                    try:
                        proc_left.kill()
                    except psutil.Error:
                        pass
        needles = [self.canary.encode(), self.account["password"].encode()]
        record["profile"] = scan(data_dir.with_name(data_dir.name + "-Desktop"), needles)
        record["library_plaintext_matches"] = scan(data_dir, needles)["matches"]
        stderr_text = (run_out / "host-stderr.txt").read_bytes().decode("utf-8", "replace")
        record["stderr_secret"] = any(needle.decode() in stderr_text for needle in needles)
        if record.get("timeout") or record["events"].get("failed") or "gate" not in record["events"]:
            print("HOST STDERR TAIL", self.redact(stderr_text[-2500:]), flush=True)
        return self.save(record)

    def _browser_journey(self, sync_playwright, tree, record, started, port, steps, png):
        with sync_playwright() as pw:
            before = {p.pid for p in psutil.Process().children(recursive=True)}
            chrome = pw.chromium.launch(executable_path=CHROME[sys.platform], headless=False, chromium_sandbox=True,
                                        args=["--window-size=1280,860"])
            try:
                for proc in psutil.Process().children(recursive=True):
                    if proc.pid not in before:
                        try:
                            if proc.name().lower().startswith(("chrome", "google")):
                                tree.attach(proc.pid)
                        except psutil.Error:
                            pass
                page = chrome.new_page(viewport={"width": 1280, "height": 860})
                record["shown_ms"] = now_ms() - started
                page.goto(f"http://127.0.0.1:{port}/", timeout=30000)
                page.evaluate(f"({steps})('gate', null)")
                record["gate_ms"] = now_ms() - started
                if page.evaluate(f"([s, a]) => ({steps})(s, a)", ["login", self.account]) == "restore-offered":
                    # The checkpoint from the previous browser launch, offered in a fresh profile (#238).
                    record["restore_offered"] = True
                    page.evaluate(f"({steps})('discard', null)")
                page.evaluate(f"({steps})('workspace', null)")
                record["workspace_ms"] = now_ms() - started
                start = tree.sample()
                t = time.monotonic()
                time.sleep(6)
                end = tree.sample()
                record["idle_rss_mib"] = end["rss"]
                record["idle_cpu_pct"] = round(100 * (end["cpu"] - start["cpu"]) / (time.monotonic() - t), 2)
                record["idle_processes"] = end["n"]
                timings = []
                for round_index in range(3):
                    if round_index:
                        page.evaluate(f"({steps})('clear', null)")
                    timings.append(page.evaluate(f"([s, a]) => ({steps})(s, a)", ["upload", png]))
                record["events"] = {"review": timings}
                record["active_rss_mib"] = tree.sample()["rss"]
            finally:
                record["_closing"] = now_ms()
                chrome.close()

    def answer_picker(self, pid: int, action: str, record: dict) -> None:
        try:
            desktop_native_dialog.choose(pid, action, self.check)
        except Exception as exc:  # recorded; the page-side wait then fails the workflow
            record.setdefault("picker_errors", []).append(f"{action}: {type(exc).__name__}: {exc}"[:200])

    def browser(self, library: str, label: str) -> dict:
        """The same journey in the existing browser mode, for the paired comparison."""
        from playwright.sync_api import sync_playwright

        data_dir = self.library(library)
        steps = (DESKTOP / "test" / "steps.js").read_text(encoding="utf-8")
        png = __import__("base64").b64encode(self.png.read_bytes()).decode("ascii")
        env = host_environment(dict(os.environ))
        env["PYTHONUTF8"] = "1"
        started = now_ms()
        backend = subprocess.Popen([sys.executable, "-u", "-m", "sentriface.ui", "--runtime", "dev", "--data-dir", str(data_dir), "--port", "0"],
                                   env=env, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        tree = Tree(backend.pid)
        record = {"scenario": label, "arm": "browser", "platform": sys.platform}
        try:
            port = None
            for line in backend.stdout:
                match = re.search(r"http://127\.0\.0\.1:(\d+)", line)
                if match:
                    port = int(match.group(1))
                    break
            assert port, "browser backend did not start"
            record["ready_ms"] = now_ms() - started
            closing = None
            try:
                self._browser_journey(sync_playwright, tree, record, started, port, steps, png)
                closing = record.pop("_closing")
            except Exception as exc:  # Keep the comparison going; record the failure.
                record["failed"] = self.redact(str(exc))[:300]
                closing = now_ms()
            stop_browser_backend(backend, data_dir)
            record["shutdown_ms"] = now_ms() - closing
            time.sleep(1.5)
            record["survivors"] = tree.live()
            record["peak_rss_mib"] = tree.peak
        finally:
            tree.close()
            if backend.poll() is None:
                backend.kill()
        return self.save(record)


def stop_browser_backend(backend: subprocess.Popen, data_dir: Path) -> None:
    """Stop browser mode the way its own shutdown paths do, never by killing it."""
    if WIN:
        subprocess.run([sys.executable, "-m", "sentriface.ui", "--request-shutdown", "--data-dir", str(data_dir)],
                       cwd=ROOT, check=False, timeout=30)
    else:
        backend.terminate()  # SIGTERM runs the graceful drain.
    backend.wait(60)


def summarize(records: list[dict]) -> dict:
    def series(items, key):
        values = [item[key] for item in items if isinstance(item.get(key), (int, float))]
        return {"median": statistics.median(values), "min": min(values), "max": max(values), "n": len(values)} if values else None

    def review(items, part):
        values = [timing[part] for item in items for timing in (item.get("events", {}).get("review") or [])[1:]
                  if isinstance(timing, dict)]
        return {"median": statistics.median(values), "min": min(values), "max": max(values), "n": len(values)} if values else None

    arms = {}
    for arm in ("desktop", "browser"):
        # Paired rounds only. Warm-up launches are excluded.
        items = [r for r in records if r.get("arm") == arm and r["scenario"].startswith("pair-")]
        if items:
            arms[arm] = {key: series(items, key) for key in (
                "ready_ms", "shown_ms", "gate_ms", "workspace_ms", "idle_rss_mib", "idle_cpu_pct", "active_rss_mib",
                "peak_rss_mib", "shutdown_ms", "idle_processes")}
            arms[arm]["review_total_ms"] = review(items, "total")
            arms[arm]["review_api_ms"] = review(items, "api")
    cycles = [r for r in records if r["scenario"].startswith("cycle-")]
    return {
        "arms": arms,
        "cycles": {"count": len(cycles), "clean": sum(1 for r in cycles if r.get("code") == 0 and not r.get("survivors")
                                                       and r["events"].get("workspace") and not r["events"].get("failed"))},
        "survivors": sum(r.get("survivors", 0) for r in records),
        "failures": [r["scenario"] for r in records if r.get("events", {}).get("failed") or r.get("timeout")],
        "profile_secret_matches": sum(r.get("profile", {}).get("matches", 0) for r in records),
        "library_plaintext_matches": sum(r.get("library_plaintext_matches", 0) for r in records),
    }


def verdicts(records: list[dict]) -> dict:
    by = {r["scenario"]: r for r in records}
    ev = lambda name: by.get(name, {}).get("events", {})  # noqa: E731
    first = ev("first-run")
    prefs = first.get("preferences") or {}
    iso = first.get("isolation") or {}
    checks = {
        "window_and_frontend": bool(first.get("workspace")) and by.get("first-run", {}).get("code") == 0,
        "renderer_hardening": prefs == {"sandbox": True, "contextIsolation": True, "nodeIntegration": False, "devToolsOpened": False,
                                        "webviewTag": False, "webSecurity": True, "preload": False},
        "renderer_isolation": iso.get("node") is False and iso.get("popup") is False and iso.get("notification") == "denied"
        and iso.get("foreign") == "blocked" and iso.get("mediaToken") is False and iso.get("shell") == "desktop",
        "navigation_blocked": bool((first.get("navigation") or {}).get("unchanged")),
        "draft_survives_lock": bool((first.get("after-lock") or {}).get("field") or (first.get("after-lock") or {}).get("local")),
        "draft_checkpointed": first.get("checkpointed") is True,
        "restart_loses_browser_copy": (ev("restart-restore").get("before-restore") or {}).get("local") is False,
        "restart_offers_restore": (ev("restart-restore").get("before-restore") or {}).get("restoreOffered") is True,
        "restart_restores_draft": (ev("restart-restore").get("restored") or {}) == {"local": True, "field": True},
        "second_launch_focuses": ev("second-launch").get("second-exit") == 0 and (ev("second-launch").get("second-result") or {}) == {"restored": True, "windows": 1},
        "renderer_recovers_behind_sign_in": "renderer-recovered" in ev("renderer-crash") and "reopened its window" in str(ev("renderer-crash").get("recovered-gate")),
        "backend_loss_controlled": "backend-lost" in ev("backend-crash") and ev("backend-crash").get("restarted") is True,
        "os_lock_conceals": ev("os-lock").get("os-locked") is True,
        "views_reachable": bool(ev("parity").get("views")) and all(ev("parity")["views"].values()),
        "find_shortcut_and_escape": ev("parity").get("find-open") is True and ev("parity").get("find-closed") is True,
        "export_saved_through_host": (ev("parity").get("export") or {}).get("state") == "completed" and (ev("parity").get("export") or {}).get("bytes", 0) > 0,
        "occupied_browser_port": bool(ev("occupied-port").get("workspace")),
        "already_running_refused": ev("already-running").get("startup-failed") == ["already_running"] and by.get("already-running", {}).get("code") == 1,
        "abnormal_exit_backend_stops": "abnormal" in by and not by["abnormal"].get("backend_survived") and by["abnormal"].get("survivors") == 0,
        "abnormal_residue_swept": (ev("after-abnormal").get("profile-swept") or {}).get("removed", 0) > 0
        and (ev("after-abnormal").get("profile-swept") or {}).get("failed") == 0,
        "no_survivors": all(r.get("survivors", 0) == 0 for r in records),
        "no_profile_secrets": all(r.get("profile", {}).get("matches", 0) == 0 for r in records if "profile" in r),
        "no_library_plaintext": all(r.get("library_plaintext_matches", 0) == 0 for r in records if "library_plaintext_matches" in r),
        "no_stderr_secrets": not any(r.get("stderr_secret") for r in records),
        "shutdown_during_backup_and_checkpoint": by.get("busy-close", {}).get("code") == 0
        and ev("busy-close").get("busy-sent") == ["/api/backups", "/api/drafts"] and ev("busy-close").get("ended") == [0, 0]
        and (ev("after-busy").get("after-busy") or {}).get("backups", 0) >= 1
        # The second checkpoint was admitted and kept, or refused unadmitted with the first intact.
        and any((ev("after-busy").get("after-busy") or {}).get(key) is True for key in ("latest", "previous")),
        "account_form_reachable_small_and_scaled": len(ev("first-run").get("account-layout") or []) == 4 and all(
            item.get("inView") and item.get("uncovered") and item.get("tabReachesSubmit") and item.get("focusedInView")
            and not item.get("horizontalOverflow") for item in ev("first-run").get("account-layout") or []),
        "interrupted_upload_drains": by.get("interrupt", {}).get("code") == 0 and ev("interrupt").get("ended") == [0, 0]
        and "interrupted" in ev("interrupt") and bool(ev("after-interrupt").get("workspace")),
    }
    return checks


def workflow_checks(records: list[dict], picker: bool) -> dict:
    """Per-workflow outcomes from the Defence and Civilian desktop journeys (#238)."""
    by = {r["scenario"]: r for r in records}
    flows = by.get("workflows", {}).get("workflows", {})
    civilian = by.get("workflows-civilian", {}).get("workflows", {})
    detail = lambda name, source=flows: (source.get(name) or {}).get("detail") if (source.get(name) or {}).get("ok") else None  # noqa: E731
    queue = detail("queue-folder") or {}
    cross = detail("cross-account") or {}
    checks = {
        "defence_profile_simulated": (detail("profile") or {}).get("profile") == "defence" and (detail("profile") or {}).get("rankCountry") is True,
        "person_registration": bool((detail("register") or {}).get("rankField")) and "Synthetic Example" in ((detail("register") or {}).get("people") or []),
        "reference_photo": bool((detail("reference") or {}).get("added")),
        "search": bool((detail("search") or {}).get("found")),
        "filtering": bool((detail("filter") or {}).get("shown")),
        "draft_checkpointed": bool((detail("draft") or {}).get("checkpointed")),
        "encrypted_backup_export": (detail("backup-export") or {}).get("state") == "completed",
        "queue_folder_upload": queue.get("files") == 3 and queue.get("photos") is not None,
        "multi_face_review_completed": queue.get("faces") == 3
        and queue.get("peopleAfter") == queue.get("peopleBefore", -1) + 1 and (queue.get("events") or {}).get("count") == 1,
        "cross_account_isolation": (cross.get("operator") or {}).get("restoreOffered") is False and (cross.get("operator") or {}).get("local") == 0
        and (cross.get("operator") or {}).get("server") is False and (cross.get("owner") or {}).get("restoreOffered") is True,
        "draft_restored_for_owner": cross.get("restored") is True,
        "no_duplicate_people": sorted((detail("no-duplicates") or {}).get("people") or []) == ["Synthetic Example", "Synthetic Folder Person"],
        "civilian_profile_simulated": (detail("profile", civilian) or {}).get("profile") == "civilian" and (detail("profile", civilian) or {}).get("rankCountry") is False,
        "civilian_hides_rank_country": detail("civilian-register-form", civilian) == {"rank": False, "country": False},
        "civilian_licence_panel": bool(detail("civilian-licence-panel", civilian)),
    }
    if picker:
        checks["native_picker_cancel"] = (detail("picker-cancel") or {}).get("result") == "cancel"
        checks["native_picker_select"] = (detail("picker-select") or {}).get("result") == "change"
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cycles", type=int, default=10)
    parser.add_argument("--paired", type=int, default=0)
    parser.add_argument("--only", help="comma-separated scenarios, for focused reruns")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sfe-desktop-") as temp:
        lab = Lab(args.out.resolve(), Path(temp).resolve())
        only = set(args.only.split(",")) if args.only else None
        want = lambda name: only is None or name in only  # noqa: E731
        if want("lifecycle"):
            first = lab.launch("first-run", timeout=150)
            if "workspace" not in first["events"]:
                raise SystemExit("The first desktop launch did not reach the workspace. See EVENT lines and stderr above.")
            lab.launch("restart-restore")
            lab.launch("second-launch")
            lab.launch("renderer-crash")
            lab.launch("backend-crash", dialogs=[0])
            lab.launch("os-lock")
            lab.launch("parity")
            import socket

            with socket.socket() as occupied:
                try:
                    occupied.bind(("127.0.0.1", 8765))
                    occupied.listen(1)
                except OSError:
                    pass
                lab.launch("cycle", label="occupied-port")
            browser = subprocess.Popen([sys.executable, "-u", "-m", "sentriface.ui", "--runtime", "dev", "--data-dir", str(lab.library("library")), "--port", "0"],
                                       cwd=ROOT, env=host_environment(dict(os.environ)), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            try:
                for line in browser.stdout:
                    if "running at" in line:
                        break
                lab.launch("cycle", label="already-running", dialogs=[0], timeout=60)
            finally:
                stop_browser_backend(browser, lab.library("library"))
            lab.launch("abnormal")
            lab.launch("cycle", label="after-abnormal")
            lab.launch("interrupt")
            lab.launch("cycle", label="after-interrupt")
            lab.launch("busy-close", "busy")
            lab.launch("after-busy", "busy")
        if want("workflows"):
            lab.launch("workflows", "workflows", profile="defence", timeout=420)
            lab.launch("workflows-civilian", "workflows", profile="civilian", timeout=180)
        # The real-time idle trial takes over 30 minutes, so it runs only when named.
        idle_trial = only is not None and "idle" in only
        if idle_trial:
            lab.launch("idle", "idle", timeout=40 * 60)
        if want("cycles"):
            for index in range(args.cycles):
                lab.launch("cycle", label=f"cycle-{index + 1:02d}")
        if args.paired:
            # One warm-up per arm, then alternate which arm runs first in each pair.
            lab.launch("bench", "paired-desktop", label="warmup-desktop")
            lab.browser("paired-browser", "warmup-browser")
            for index in range(args.paired):
                order = ("desktop", "browser") if index % 2 == 0 else ("browser", "desktop")
                for arm in order:
                    if arm == "desktop":
                        record = lab.launch("bench", "paired-desktop", label=f"pair-{index + 1}-desktop")
                        record["arm"] = "desktop"
                    else:
                        lab.browser("paired-browser", f"pair-{index + 1}-browser")
            (args.out / "records.jsonl").write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in lab.records), encoding="utf-8")
        checks = verdicts(lab.records) if want("lifecycle") else {}
        if want("workflows"):
            checks.update(workflow_checks(lab.records, desktop_native_dialog.available()))
        if idle_trial:
            idle = next((r for r in lab.records if r["scenario"] == "idle"), {}).get("events", {})
            requests = idle.get("idle-requests") or {}
            checks["idle_session_lasts_28_minutes"] = idle.get("idle-28min") is True
            checks["idle_lock_despite_polling"] = (idle.get("idle-expired") or {}).get("inactivityMessage") is True
            checks["idle_background_polling_observed"] = any(k.startswith("GET /api/backups") for k in requests)
            checks["idle_polls_all_declared_background"] = bool(requests) and all(
                k.endswith("(background)") or k in {"GET /api/auth/status", "POST /api/auth/window"} for k in requests)
        summary = {"summary": summarize(lab.records), "checks": checks,
                   "runtime": json.loads((DESKTOP / "runtime.json").read_text())["electron"],
                   "revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()}
        (args.out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps(summary, indent=2))
        failed = [name for name, ok in summary["checks"].items() if not ok] + summary["summary"]["failures"]
        if want("cycles") and args.cycles and summary["summary"]["cycles"]["clean"] != summary["summary"]["cycles"]["count"]:
            failed.append("cycles")
        return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
