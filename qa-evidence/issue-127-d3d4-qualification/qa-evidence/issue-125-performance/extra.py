"""Independent workload dimensions, startup and Chromium timings."""
import contextlib
import http.client
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time

from audit import (LADDER, LIMIT, PASSWORD, RECOVERY_RISK_ACKNOWLEDGEMENT_VERSION, archive, clock, draft, endpoint,
                   fixtures, queue, resource, running, seed, store_master_key,
                   stub_candidates, timing, basic, contended)


def variants(args, rec):
    for name, media, history, log_rows in (
        ("media-0", 0, False, 0), ("media-4", 4, False, 0),
        ("media-32", 32, False, 0), ("history-high", 0, True, 300), ("logs-high", 0, False, 30000),
        ("history-low", 0, False, 300),
    ):
        with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
            with running(Path(location), rec, name) as (server, client, _):
                counts = (250, 500, 10000 if history else 100, 8000 if history else 80, 0)
                seed(server, *counts[:4], media=media, log_rows=log_rows)
                fixtures(server, client, counts)
                before = resource()
                client.repeat("integrity", "POST", "/api/integrity/check", 3, {}, warm=0)
                client.repeat("diagnostic", "POST", "/api/support-package", 3, {}, warm=0)
                if name.startswith("media"):
                    archive(client, 1)
                rec.add(kind="resources", fixture=name, before=before, after=resource())
        print("variants", name, flush=True)
    for name, people, events in (("records-fixed", 250, 2000), ("events-fixed", 500, 500)):
        with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
            with running(Path(location), rec, name) as (server, client, _):
                counts = (people, events, 100, 80, 0)
                seed(server, *counts[:4])
                fixtures(server, client, counts)
                timing(client, counts, 5)
        print("variants", name, flush=True)
    for count in (4, 16, 64):
        with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
            with running(Path(location), rec, f"draft-{count}") as (server, client, _):
                counts = LADDER["medium"]
                seed(server, *counts[:4])
                queue(server, client, count, 11)
                fixtures(server, client, counts, planned_drafts=count)


BROWSER_INIT = """() => {
  window.sfAudit = {start: null, marks: {}, longs: []};
  new PerformanceObserver(l => { for (const e of l.getEntries()) window.sfAudit.longs.push([e.startTime, e.duration]); }).observe({type: "longtask", buffered: true});
  for (const name of ["click", "input", "keydown"]) document.addEventListener(name, (e) => {
    const a = window.sfAudit;
    if (a.arm === name && e.isTrusted && a.start === null) a.start = performance.now();
  }, true);
}"""

ARM = """event => {
  const a = window.sfAudit;
  a.arm = event; a.start = null; a.marks = {}; a.longs = []; a.generation = (a.generation || 0) + 1;
  performance.clearResourceTimings();
}"""

OBSERVE = """([selector, mark]) => {
  const a = window.sfAudit;
  const visible = node => node && node.getClientRects().length && getComputedStyle(node).visibility !== 'hidden';
  const generation = a.generation;
  const [css, exactText] = selector.split("||");
  const sample = () => {
    if (generation !== a.generation) return;
    if (a.start !== null && [...document.querySelectorAll(css)].some(n => visible(n) && (!exactText || n.textContent.trim() === exactText))) {
      a.marks[mark] = performance.now(); return;
    }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
}"""

DONE = """() => {
  const a = window.sfAudit, end = performance.now(), start = a.start;
  if (start === null) return null;
  const elapsed = endpoint => Math.round((endpoint - start) * 1000)/1000;
  const net = performance.getEntriesByType("resource").filter(r => r.startTime >= start).map(r => {
    const path = new URL(r.name).pathname;
    return [path, elapsed(r.startTime), Math.round(r.duration*1000)/1000, r.encodedBodySize];
  }).filter(([p]) => p.startsWith('/api/') || p === '/media');
  return {ms: elapsed(end), frame_ms: Object.fromEntries(Object.entries(a.marks).map(([name,t]) => [name,elapsed(t)])),
          net, long_task_ms: a.longs.filter(([s]) => s >= start).reduce((sum,[s,d]) => sum + d, 0)};
}"""


def navigation(page, label):
    return page.get_by_role("navigation", name="Main navigation").get_by_role("button", name=label, exact=True)


def auth(page, root):
    page.goto(root, wait_until="domcontentloaded")
    page.get_by_label("Account name").fill("audit-owner")
    page.get_by_label("Password", exact=True).fill(PASSWORD)


def cdp_values(session):
    wanted = {"TaskDuration", "ScriptDuration", "LayoutDuration", "RecalcStyleDuration"}
    return {m["name"]: m["value"] for m in session.send("Performance.getMetrics")["metrics"] if m["name"] in wanted}


def ui_case(page, cdp, rec, fixture, case, index, action, ready, *, feedback=None, event="click", finish=None):
    page.evaluate(ARM, event)
    if feedback:
        page.evaluate(OBSERVE, [feedback, "feedback"])
    page.evaluate(OBSERVE, [ready, "usable"])
    baseline = cdp_values(cdp)
    start = clock()
    try:
        action()
        if finish is not None:
            page.set_default_timeout(max(1, (LIMIT-(clock()-start))*1000))
            finish()
        page.wait_for_function("() => 'usable' in window.sfAudit.marks", polling="raf",
                               timeout=max(1, (LIMIT-(clock()-start))*1000))
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        data = page.evaluate(DONE)
        if data is None:
            raise RuntimeError("No trusted browser event was observed")
        after = cdp_values(cdp)
        frames = data["frame_ms"]
        # Use the first visible usable frame when the case has no additional completion predicate.
        data["observed_end_ms"] = data["ms"]
        if finish is None:
            data["ms"] = frames["usable"]
        data["feedback_ms"] = frames.get("feedback")
        data["cdp_ms"] = {key: round((after[key] - value)*1000, 3) for key, value in baseline.items()}
        record = dict(ok=True, **data)
    except Exception as exc:
        record = dict(ok=False, ms=round((clock()-start)*1000, 3), error=type(exc).__name__)
        print("UI case failed", fixture, case, index, str(exc).splitlines()[0], flush=True)
    finally:
        page.set_default_timeout(LIMIT*1000)
    rec.add(kind="browser", fixture=fixture, case=case, i=index,
            phase="warmup" if index == 0 else "sample", **record)


def browser_download(page, cdp, rec, name, index):
    page.evaluate(ARM, "click")
    page.evaluate(OBSERVE, ["button[data-loading]", "feedback"])
    before = cdp_values(cdp)
    start = clock()
    try:
        with page.expect_download(timeout=LIMIT*1000) as downloaded:
            page.get_by_role("button", name="Save support file…").click()
        size = os.path.getsize(downloaded.value.path())
        data = page.evaluate(DONE)
        after = cdp_values(cdp)
        rec.add(kind="browser", fixture=name, case="ui-diagnostic", i=index, phase="sample", ok=True,
                bytes=size, feedback_ms=data["frame_ms"].get("feedback"), **data,
                cdp_ms={key: round((after[key] - value)*1000, 3) for key,value in before.items()})
    except Exception as exc:
        rec.add(kind="browser", fixture=name, case="ui-diagnostic", i=index, phase="sample",
                ok=False, error=type(exc).__name__, ms=round((clock()-start)*1000,3))


def open_draft(page):
    navigation(page, "Review photos").click()
    selected = page.locator("[data-review-face][aria-pressed='true']")
    resume = page.get_by_role("button", name="Continue", exact=True).first
    selected.or_(resume).first.wait_for()
    if not selected.is_visible():
        try:
            resume.click(timeout=1200)
        except Exception:
            # Loading the only available session can open the review automatically.
            if not selected.is_visible():
                selected.wait_for(timeout=3200)
    selected.wait_for()
    return selected


def measure_skip(page, cdp, rec, name, index):
    selected = open_draft(page)
    label = selected.get_attribute("aria-label").split(" · ", 1)[0]
    ui_case(page, cdp, rec, name, "ui-draft-skip", index,
            lambda: page.get_by_role("button", name=re.compile("^Skip for now")).first.click(),
            f"[data-review-face][aria-pressed='true']:not([aria-label^='{label} ·'])",
            feedback=".mantine-Notification-description||Group skipped for now. It comes back after the other groups.")


def skip_browser(args, rec):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=os.environ.get("AUDIT_CHROMIUM") or "/usr/bin/chromium",
                                              args=["--no-sandbox"])
        for name in ("small", "medium"):
            with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
                with running(Path(location), rec, name) as (server, client, _):
                    counts = LADDER[name]
                    seed(server, *counts[:4])
                    stub_candidates(server)
                    sid, _, _ = draft(server, counts[-1])
                    fixtures(server, client, counts, planned_drafts=counts[-1])
                    root = f"http://127.0.0.1:{server.server_port}/"
                    for index in range(8):
                        ctx = chromium.new_context(viewport={"width": 1440, "height": 1000})
                        ctx.add_init_script("(" + BROWSER_INIT + ")()")
                        ctx.set_default_timeout(LIMIT*1000)
                        page = ctx.new_page()
                        cdp = ctx.new_cdp_session(page)
                        cdp.send("Performance.enable")
                        try:
                            auth(page, root)
                            page.get_by_role("button", name="Sign in", exact=True).click()
                            measure_skip(page, cdp, rec, name, index)
                        except Exception as exc:
                            rec.add(kind="browser", fixture=name, case="ui-skip-prerequisite", i=index, phase="setup",
                                    ok=False, error=type(exc).__name__)
                            print("Skip setup failed", name, index, str(exc).splitlines()[0], flush=True)
                        finally:
                            ctx.close()
                            server.engine.resume_skipped_init_groups(sid)
                    print("skip-browser", name, flush=True)
        chromium.close()


def browser(args, rec):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=os.environ.get("AUDIT_CHROMIUM") or "/usr/bin/chromium",
                                              args=["--no-sandbox"])
        for name in ("empty", "small", "medium"):
            with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
                with running(Path(location), rec, name) as (server, client, _):
                    counts = LADDER[name]
                    seed(server, *counts[:4])
                    stub_candidates(server)
                    if counts[-1]:
                        draft(server, counts[-1])
                    fixtures(server, client, counts, planned_drafts=counts[-1])
                    root = f"http://127.0.0.1:{server.server_port}/"
                    for index in range(8):
                        context = chromium.new_context(viewport={"width": 1440, "height": 1000})
                        context.add_init_script("(" + BROWSER_INIT + ")()")
                        context.set_default_timeout(LIMIT*1000)
                        page = context.new_page()
                        cdp = context.new_cdp_session(page)
                        cdp.send("Performance.enable")
                        try:
                            auth(page, root)
                            ui_case(page, cdp, rec, name, "ui-sign-in", index,
                                    lambda: page.get_by_role("button", name="Sign in", exact=True).click(),
                                    "nav[aria-label='Main navigation']", feedback="button[aria-busy='true'],button[data-loading]")
                            ui_case(page, cdp, rec, name, "ui-find-open", index,
                                    lambda: page.get_by_role("button", name="Find", exact=True).click(),
                                    "input[aria-label='Find a person, Event or place']")
                            if counts[0]:
                                ui_case(page, cdp, rec, name, "ui-find-search", index,
                                        lambda: page.get_by_role("combobox", name="Find a person, Event or place").fill("Record 00001"),
                                        ".find-results [role='option']", feedback=".find-status", event="input")
                            page.keyboard.press("Escape")
                            ui_case(page, cdp, rec, name, "ui-events", index,
                                    lambda: navigation(page, "Events").click(),
                                    ".events-month-heading" if counts[1] else ".events-empty",
                                    feedback=".events-search-input")
                            if counts[1]:
                                on_page = page.locator(".events-row").first.get_attribute("data-event-id")
                                ui_case(page, cdp, rec, name, "ui-events-next", index,
                                        lambda: page.get_by_role("button", name="Next", exact=True).click(),
                                        f".events-months .events-row:not([data-event-id='{on_page}'])",
                                        feedback=".events-library[aria-busy='true']",
                                        finish=lambda: page.locator(f".events-row[data-event-id='{on_page}']").wait_for(state="detached"))
                                page.get_by_label("Search Events").fill("Record 00001")
                                ui_case(page, cdp, rec, name, "ui-events-search", index,
                                        lambda: page.get_by_label("Search Events").press("Enter"),
                                        ".events-row[data-event-id='E00001']", event="keydown",
                                        feedback=".events-library[aria-busy='true']")
                            ui_case(page, cdp, rec, name, "ui-people", index,
                                    lambda: navigation(page, "People").click(),
                                    ".people-card-main" if counts[0] else "input[placeholder^='Search name']",
                                    feedback="input[placeholder^='Search name']")
                            if counts[0]:
                                ui_case(page, cdp, rec, name, "ui-people-search", index,
                                        lambda: page.get_by_placeholder(re.compile("^Search name")).fill("Absent-125"),
                                        ".people-workspace p||No people match the current search.", event="input",
                                        finish=lambda: page.get_by_text("No people match the current search.").wait_for())
                            ui_case(page, cdp, rec, name, "ui-settings", index,
                                    lambda: navigation(page, "Settings").click(),
                                    "nav[aria-label='Settings sections']")
                            ui_case(page, cdp, rec, name, "ui-settings-activity", index,
                                    lambda: page.get_by_role("button", name="Activity log", exact=True).click(),
                                    "input[aria-label='Search activity']")
                            ui_case(page, cdp, rec, name, "ui-settings-backups", index,
                                    lambda: page.get_by_role("button", name="Backups & restore", exact=True).click(),
                                    "section[aria-label='Backups & restore']")
                            if name == "small" and index == 7:
                                settings = page.get_by_role("navigation", name="Settings sections")
                                ui_case(page, cdp, rec, name, "ui-backup-create", index,
                                        lambda: page.get_by_role("button", name="Create Backup", exact=True).click(),
                                        "button[aria-label^='Actions for the backup made']",
                                        feedback="button[data-loading]")
                                settings.get_by_role("button", name="Integrity & recovery").click()
                                ui_case(page, cdp, rec, name, "ui-integrity", index,
                                        lambda: page.get_by_role("button", name="Run integrity check").click(),
                                        "button||Check again", feedback="button[data-loading]")
                                settings.get_by_role("button", name="About & support").click()
                                browser_download(page, cdp, rec, name, index)
                            if counts[-1]:
                                measure_skip(page, cdp, rec, name, index)
                                # New context, same test draft. Reset skipped state outside measured interaction.
                                sid = server.engine.list_init_sessions()[0].session_id
                                server.engine.resume_skipped_init_groups(sid)
                        except Exception as exc:
                            rec.add(kind="browser", fixture=name, case="ui-prerequisite", i=index, phase="setup",
                                    ok=False, error=type(exc).__name__)
                            print("UI prerequisite failed", name, index, str(exc).splitlines()[0], flush=True)
                        finally:
                            context.close()
                        if counts[0]:
                            cold = chromium.new_context(viewport={"width": 1440, "height": 1000})
                            cold.add_init_script("(" + BROWSER_INIT + ")()")
                            cold.set_default_timeout(LIMIT*1000)
                            cold_page = cold.new_page()
                            cold_cdp = cold.new_cdp_session(cold_page)
                            cold_cdp.send("Performance.enable")
                            try:
                                auth(cold_page, root)
                                cold_page.get_by_role("button", name="Sign in", exact=True).click()
                                navigation(cold_page, "People").wait_for()
                                ui_case(cold_page, cold_cdp, rec, name, "ui-people-first-open", index,
                                    lambda: navigation(cold_page, "People").click(),
                                    ".people-card-main", feedback="input[placeholder^='Search name']")
                            except Exception as exc:
                                rec.add(kind="browser", fixture=name, case="ui-people-first-open", i=index, phase="setup",
                                        ok=False, error=type(exc).__name__)
                            finally:
                                cold.close()
                    print("browser", name, flush=True)
        chromium.close()


@contextlib.contextmanager
def fresh_process(data):
    with socket.socket() as bound:
        bound.bind(("127.0.0.1", 0))
        port = bound.getsockname()[1]
    child = """import sys, conftest
from pathlib import Path
from sentriface.secure_storage import store_master_key
from sentriface.api_server import main
store_master_key(Path(sys.argv[1]), bytes.fromhex(sys.argv[2]))
sys.argv = ['sentriface-ui','--runtime','dev','--data-dir',sys.argv[1],'--port',sys.argv[3]]
raise SystemExit(main())
"""
    start = clock()
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(Path.cwd()/"src"), str(Path.cwd()/"tests"), os.environ.get("PYTHONPATH","")])}
    process = subprocess.Popen([sys.executable, "-c", child, str(data), "a5"*32, str(port)],
                               env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        listening = None
        while clock()-start < 25 and process.poll() is None:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=0.25)
            try:
                conn.connect()
                if listening is None:
                    listening = clock()
                conn.request("GET", "/")
                response = conn.getresponse()
                response.read()
                if response.status == 200:
                    yield port, start, listening, clock()
                    return
            except OSError:
                time.sleep(.005)
            finally:
                conn.close()
        raise RuntimeError("Fresh process did not provide the document in 25 seconds")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)


def startup(args, rec):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("AUDIT_CHROMIUM") or "/usr/bin/chromium",
                                             args=["--no-sandbox"])
        for name in ("fresh-authority", "existing-medium"):
            with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
                parent = Path(location)
                data = parent / "medium"
                if name == "existing-medium":
                    store_master_key(data, bytes.fromhex("a5"*32))
                    with running(data, rec, name) as (server, client, _):
                        seed(server, *LADDER["medium"][:4])
                        fixtures(server, client, LADDER["medium"])
                for index in range(7):
                    if name == "fresh-authority":
                        data = parent / f"empty-{index}"
                    phase = "warmup" if index == 0 else "sample"
                    ctx = browser.new_context(viewport={"width": 1440, "height": 1000})
                    page = ctx.new_page()
                    page.set_default_timeout(LIMIT*1000)
                    try:
                        with fresh_process(data) as (port, start, listen, response):
                            page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded")
                            page.get_by_label("Account name").wait_for()
                            ready = clock()
                            nav = page.evaluate("() => performance.getEntriesByType('navigation')[0].toJSON()")
                            rec.add(kind="startup", fixture=name, case="fresh-process-ready", phase=phase, i=index, ok=True,
                                    listen_ms=round((listen-start)*1000,3), html_ms=round((response-start)*1000,3),
                                    ms=round((ready-start)*1000,3), navigation_ms=round(nav["domContentLoadedEventEnd"],3))
                    except Exception as exc:
                        rec.add(kind="startup", fixture=name, case="fresh-process-ready", phase=phase, i=index,
                                ok=False, error=type(exc).__name__)
                    finally:
                        ctx.close()
        browser.close()


def breadth(args, rec):
    with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
        with running(Path(location), rec, "first-run", bootstrap=False) as (server, client, _):
            _, cookie = client.sample("first-owner", "POST", "/api/auth/signup",
                {"username": "audit-owner", "display_name": "Audit account", "password": PASSWORD}, expected=(201,))
            if cookie:
                client.cookie = cookie.split(";", 1)[0]
                client.sample("first-run-acknowledge", "POST", "/api/recovery/acknowledge",
                    {"acknowledge_risk": True, "acknowledgement_version": RECOVERY_RISK_ACKNOWLEDGEMENT_VERSION})
                client.repeat("draft-sessions", "GET", "/api/queue-sessions", 11)
                client.repeat("draft-count", "GET", endpoint("queue-sessions", view="count"), 11)
    with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
        with running(Path(location), rec, "medium-breadth") as (server, client, admin):
            seed(server, *LADDER["medium"][:4])
            fixtures(server, client, LADDER["medium"])
            initial = resource()
            basic(client, server, admin, 11)
            contended(server, client)
            contended(server, client, with_backup=True)
            rec.add(kind="resources", fixture=client.fixture, before=initial, after=resource())


def safety_copy(args, rec):
    from dataclasses import replace
    from unittest.mock import patch
    from sentriface import recovery
    from sentriface.recovery_volumes import volume_for, volumes

    with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
        root = Path(location)
        drive = root / "Disposable volume"
        drive.mkdir()
        table = [replace(volume, selectable=False) for volume in volumes()]
        physical = volume_for(drive, table)
        if physical is None:
            rec.add(kind="safety", fixture="same-overlay", case="mount-fixture", ok=False, error="NoVolume")
            return
        table.append(replace(physical, root=drive, selectable=True))
        with patch.object(recovery, "volumes", lambda: table):
            with running(root / "data", rec, "same-overlay") as (server, client, _):
                seed(server, *LADDER["small"][:4])
                fixtures(server, client, LADDER["small"])
                client.sample("safety-selection-refused", "POST", "/api/recovery/configure",
                              {"selection_id": "0" * 64}, expected=(400, 422))
                selected, _ = client.sample("safety-destinations", "GET", "/api/recovery/destinations")
                assert selected and len(selected["destinations"]) == 1
                start = clock()
                configured, _ = client.sample("safety-configure", "POST", "/api/recovery/configure",
                    {"selection_id": selected["destinations"][0]["selection_id"]})
                returned = clock()
                rec.add(kind="safety", fixture=client.fixture, phase="sample", case="recovery-code-response",
                        ok=bool(configured and configured.get("recovery_code")), ms=round((returned-start)*1000,3),
                        state=configured.get("automatic_backup_status") if configured else None)
                ready = False
                polls = 0
                while clock()-start < LIMIT:
                    status, payload, _ = client.invoke("GET", "/api/recovery/readiness")
                    polls += 1
                    if (status["status"] == 200 and payload.get("automatic_backup_status") == "usable"
                            and payload.get("external_backup_present")):
                        ready = True
                        break
                    time.sleep(.05)
                rec.add(kind="safety", fixture=client.fixture, phase="sample", case="proof-poll-observed",
                        ok=ready, ms=round((clock()-start)*1000,3), polls=polls,
                        last_state=payload.get("automatic_backup_status") if payload else None,
                        recoverability=payload.get("recoverability") if payload else None)
                client.sample("safety-code-acknowledge", "POST", "/api/recovery/code", {"saved": True})
                state, _ = client.sample("safety-ready-after-acknowledgment", "GET", "/api/recovery/readiness")
                rec.add(kind="safety", fixture=client.fixture, phase="sample", case="ready-after-acknowledgment",
                        ok=bool(state and state.get("ready")), recoverability=state.get("recoverability") if state else None)


def workflow(args, rec):
    with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
        with running(Path(location), rec, "small-workflow") as (server, client, _):
            seed(server, *LADDER["small"][:4])
            fixtures(server, client, LADDER["small"])
            stub_candidates(server)
            job = "fixture-job"
            server.register_queue_job(job)
            server.update_queue_progress(job, status="running", processed=1, total=4)
            client.sample("draft-progress-active", "GET", endpoint("queue-progress", job_id=job))
            client.sample("draft-cancel-signal", "POST", "/api/queue-cancel", {"job_id": job})
            server.finish_queue_job(job, status="cancelled")
            sid, media_ids = draft(server, 4, activate=False)
            client.sample("draft-plan-invalid", "POST", "/api/queue-encounters-plan",
                          {"session_id": sid, "media_groups": []}, expected=(400,422))
            planned, _ = client.sample("draft-plan", "POST", "/api/queue-encounters-plan",
                                       {"session_id": sid, "media_groups": [media_ids]})
            if planned and planned.get("reviews"):
                rid = planned["reviews"][0]["review_id"]
                client.sample("draft-plan-replay", "POST", "/api/queue-encounters-plan",
                              {"session_id": sid, "media_groups": [media_ids]})
                client.sample("draft-discard-review", "POST", "/api/queue-encounter-discard", {"review_id": rid})
            client.sample("record-date-filter", "GET", endpoint("encounters", events_mode=1, date_from="2026-08-21", limit=25))
            client.sample("record-place-filter", "GET", endpoint("encounters", events_mode=1, location="Site-03", limit=25))
            client.sample("empty-deleted-face-library", "GET", "/api/deleted-faces")
            client.sample("password-change-invalid", "POST", "/api/auth/change-password",
                          {"current_password": "Incorrect synthetic passphrase", "new_password": PASSWORD + " change"},
                          expected=(400,401,422))
            client.sample("password-change", "POST", "/api/auth/change-password",
                          {"current_password": PASSWORD, "new_password": PASSWORD + " change"})


def io_probe(args, rec):
    with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
        data = Path(location) / "data"
        with running(data, rec, "small-io") as (server, client, _):
            seed(server, *LADDER["small"][:4])
            for case, path in (("people-list", "/api/persons"), ("people-count", "/api/persons?view=counts")):
                (data.parent / f"audit-io-start-{case}").touch()
                client.sample(case, "GET", path)
                (data.parent / f"audit-io-end-{case}").touch()


def run_extra(args, rec):
    if args.phase == "profile":
        from profiling import profile
        return profile(args, rec)
    return {"variants": variants, "browser": browser, "startup": startup, "breadth": breadth, "safety": safety_copy, "workflow": workflow, "io": io_probe, "skip-ui": skip_browser}[args.phase](args, rec)
