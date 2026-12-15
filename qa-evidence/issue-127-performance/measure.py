"""Run one bounded phase against the checked-out product, using #125 fixtures."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser()
parser.add_argument("phase", choices=("api", "ui", "skip", "startup", "profile", "matched", "controls"))
parser.add_argument("--audit", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--scratch", type=Path, required=True)
args = parser.parse_args()
sys.path[:0] = [str(args.audit), str(args.audit / "recheck")]
from audit import LADDER, Recorder, archive, clock, endpoint, environment, fixtures, git, resource, running, seed
import extra
from extra import BROWSER_INIT, auth, browser_download, navigation, skip_browser, startup, ui_case
from run import matched, paired_profile

args.out.mkdir(parents=True, exist_ok=True)
args.scratch.mkdir(parents=True, exist_ok=True)
target = args.out / f"{args.phase}.jsonl"
target.touch(exist_ok=False)
environment(args.out)
manifest = args.out / "environment.json"
env = json.loads(manifest.read_text())
env["candidate"] = git("rev-parse", "HEAD")
env["tree"] = git("rev-parse", "HEAD^{tree}")
env["audit_harness_head"] = "8f3e97bf46df5a7d728a1c6af0e2faf6da750875"
manifest.write_text(json.dumps(env, indent=2) + "\n")
rec = Recorder(target)

if args.phase == "api":
    for name, counts in LADDER.items():
        with TemporaryDirectory(dir=args.scratch) as folder:
            with running(Path(folder), rec, name) as (server, client, _):
                seed(server, *counts[:4])
                fixtures(server, client, counts)
                start, before = clock(), resource()
                client.repeat("people-count", "GET", endpoint("persons", view="counts"), 21)
                client.repeat("events-first", "GET", endpoint("encounters", events_mode=1), 21)
                client.repeat("people-list", "GET", endpoint("persons"),
                              2 if name == "stress" else 4 if name == "large" else 21,
                              warm=1 if name in {"large", "stress"} else 2)
                if name == "medium":
                    client.repeat("diagnostic", "POST", "/api/support-package", 3, {}, warm=0)
                    client.repeat("integrity", "POST", "/api/integrity/check", 3, {}, warm=0)
                    archive(client, 1)
                rec.add(kind="resources", fixture=name, before=before, after=resource(),
                        duration_ms=round((clock()-start)*1000, 3))
        print("API", name, flush=True)
elif args.phase == "ui":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=os.environ.get("AUDIT_CHROMIUM", "/usr/bin/chromium"),
                                              args=["--no-sandbox"])
        for name in ("empty", "small", "medium"):
            counts = LADDER[name]
            with TemporaryDirectory(dir=args.scratch) as folder:
                with running(Path(folder), rec, name) as (server, client, _):
                    seed(server, *counts[:4])
                    fixtures(server, client, counts)
                    for view in ("Events", "People"):
                        for trial in range(8):
                            context = chromium.new_context(viewport={"width": 1440, "height": 1000})
                            context.add_init_script("(" + BROWSER_INIT + ")()")
                            context.set_default_timeout(20_000)
                            page = context.new_page()
                            cdp = context.new_cdp_session(page)
                            cdp.send("Performance.enable")
                            try:
                                auth(page, f"http://127.0.0.1:{server.server_port}/")
                                ui_case(page, cdp, rec, name, f"ui-sign-in-before-{view.lower()}", trial,
                                        lambda: page.get_by_role("button", name="Sign in", exact=True).click(),
                                        "nav[aria-label='Main navigation']",
                                        feedback="button[aria-busy='true'],button[data-loading]")
                                if view == "Events":
                                    ready = ".events-month-heading" if counts[1] else ".events-empty"
                                    feedback = ".events-search-input"
                                else:
                                    ready = ".people-card-main" if counts[0] else ".people-workspace input[placeholder^='Search name']"
                                    feedback = ".people-workspace input[placeholder^='Search name']"
                                ui_case(page, cdp, rec, name, f"ui-{view.lower()}", trial,
                                        lambda: navigation(page, view).click(), ready, feedback=feedback)
                                if view == "People" and counts[0]:
                                    ui_case(page, cdp, rec, name, "ui-people-more", trial,
                                            lambda: page.get_by_role("button", name="Show more people").click(),
                                            ".people-card-main",
                                            finish=lambda: page.wait_for_function(
                                                "document.querySelectorAll('.people-card-main').length > 24"))
                                if name == "medium" and view == "People":
                                    ui_case(page, cdp, rec, name, "ui-settings", trial,
                                            lambda: navigation(page, "Settings").click(),
                                            "nav[aria-label='Settings sections']")
                            except Exception as exc:
                                rec.add(kind="browser", fixture=name, case=f"ui-{view.lower()}-setup",
                                        phase="setup", i=trial, ok=False, error=type(exc).__name__)
                            finally:
                                context.close()
                print("UI", name, flush=True)
        chromium.close()
elif args.phase == "skip":
    def measure_skip(page, cdp, recorder, name, index):
        selected = extra.open_draft(page)
        label = selected.get_attribute("aria-label").split(" · ", 1)[0]

        def click():
            page.evaluate(extra.OBSERVE, [
                ".mantine-Notification-description||Group skipped for now. It comes back after the other groups.",
                "committed_toast",
            ])
            page.get_by_role("button", name=re.compile("^Skip for now")).first.click()

        ui_case(page, cdp, recorder, name, "ui-draft-skip", index, click,
                f"[data-review-face][aria-pressed='true']:not([aria-label^='{label} ·'])",
                feedback='.review-decide-row button[data-loading][aria-keyshortcuts="S"]')

    extra.measure_skip = measure_skip
    skip_browser(args, rec)
elif args.phase == "startup":
    startup(args, rec)
elif args.phase == "profile":
    paired_profile(args.scratch, rec)
elif args.phase == "matched":
    matched(args.scratch, rec)
else:
    from playwright.sync_api import sync_playwright

    with TemporaryDirectory(dir=args.scratch) as folder:
        with running(Path(folder), rec, "small-controls") as (server, client, _):
            counts = LADDER["small"]
            seed(server, *counts[:4])
            fixtures(server, client, counts)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.environ.get("AUDIT_CHROMIUM", "/usr/bin/chromium"),
                                                      args=["--no-sandbox"])
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page.add_init_script("(" + BROWSER_INIT + ")()")
                cdp = page.context.new_cdp_session(page)
                cdp.send("Performance.enable")
                auth(page, f"http://127.0.0.1:{server.server_port}/")
                page.get_by_role("button", name="Sign in", exact=True).click()
                for trial in range(8):
                    page.get_by_role("button", name="Find", exact=True).click()
                    ui_case(page, cdp, rec, client.fixture, "ui-find-search", trial,
                            lambda: page.get_by_role("combobox", name="Find a person, Event or place").fill("Record 00001"),
                            ".find-results [role='option']", feedback=".find-status", event="input")
                    page.keyboard.press("Escape")
                navigation(page, "Settings").click()
                settings = page.get_by_role("navigation", name="Settings sections")
                settings.get_by_role("button", name="Backups & restore", exact=True).click()
                ui_case(page, cdp, rec, client.fixture, "ui-backup-create", 1,
                        lambda: page.get_by_role("button", name="Create Backup", exact=True).click(),
                        "button[aria-label^='Actions for the backup made']", feedback="button[data-loading]")
                settings.get_by_role("button", name="About & support", exact=True).click()
                browser_download(page, cdp, rec, client.fixture, 1)
                browser.close()
