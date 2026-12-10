"""Reproduce selected API results and compare three readers with/without one backup."""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit import (
    CANDIDATE, LADDER, LIMIT, TREE, Recorder, check_limits, clock, draft, endpoint,
    environment, fixtures, git, resource, running, seed, stub_candidates,
)
from profiling import instrumentation


READS = (
    ("people-list", "/api/persons"),
    ("people-count", endpoint("persons", view="counts")),
    ("events-first", endpoint("encounters", events_mode=1, limit=25)),
)


def ladder(scratch, rec, *, scales=LADDER, reads=READS):
    for scale in scales:
        counts = LADDER[scale]
        with TemporaryDirectory(prefix="r125-", dir=scratch) as location:
            with running(Path(location), rec, scale) as (server, client, _):
                seed(server, *counts[:4])
                fixtures(server, client, counts)
                before = resource()
                start = clock()
                for case, route in reads:
                    n = 3 if scale in {"large", "stress"} and case == "people-list" else 21
                    client.repeat(case, "GET", route, n, warm=2)
                if scale == "medium":
                    client.repeat("integrity", "POST", "/api/integrity/check", 3, {}, warm=0)
                    client.repeat("diagnostic", "POST", "/api/support-package", 3, {}, warm=0)
                rec.add(kind="resources", fixture=scale, before=before, after=resource(),
                        duration_ms=round((clock()-start)*1000, 3))
                check_limits(Path(location))
        print("ladder", scale, flush=True)


def paired_profile(scratch, rec):
    with TemporaryDirectory(prefix="r125-", dir=scratch) as location:
        with running(Path(location), rec, "medium-profile") as (server, client, _):
            counts = LADDER["medium"]
            seed(server, *counts[:4])
            fixtures(server, client, counts)
            client.mode = "paired-control"
            for case, route in READS:
                client.repeat(case, "GET", route, 5, warm=1)
            client.mode = "profile"
            with instrumentation(server):
                for case, route in READS:
                    client.repeat(case, "GET", route, 5, warm=1)


def wave(client, with_backup):
    count = 4 if with_backup else 3
    start = Barrier(count, timeout=5)

    def reader(worker):
        start.wait()
        for iteration in range(3):
            data, _ = client.sample("matched-read", "GET", "/api/persons", index=worker*3+iteration)
            if data is None:
                return

    def backup():
        start.wait()
        client.sample("backup-create", "POST", "/api/backups", {})

    with ThreadPoolExecutor(max_workers=count) as pool:
        futures = [pool.submit(reader, i) for i in range(3)]
        if with_backup:
            futures.append(pool.submit(backup))
        for future in futures:
            future.result()


def matched(scratch, rec):
    counts = LADDER["medium"]
    for block in range(1, 5):
        # Alternate the arm order. Each arm starts with a fresh identical authority.
        for with_backup in ((False, True) if block % 2 else (True, False)):
            fixture = f"block-{block}-" + ("readers-plus-backup" if with_backup else "readers")
            with TemporaryDirectory(prefix="r125-", dir=scratch) as location:
                with running(Path(location), rec, fixture) as (server, client, _):
                    seed(server, *counts[:4])
                    fixtures(server, client, counts)
                    client.repeat("matched-read", "GET", "/api/persons", 0, warm=1)
                    before = resource()
                    start = clock()
                    wave(client, with_backup)
                    rec.add(kind="resources", fixture=fixture, before=before, after=resource(),
                            duration_ms=round((clock()-start)*1000, 3))
                    check_limits(Path(location))
        print("matched block", block, flush=True)


def idle_backup(scratch, rec):
    counts = LADDER["medium"]
    for trial in range(1, 5):
        with TemporaryDirectory(prefix="r125-", dir=scratch) as location:
            with running(Path(location), rec, f"idle-backup-{trial}") as (server, client, _):
                seed(server, *counts[:4])
                fixtures(server, client, counts)
                client.repeat("matched-read", "GET", "/api/persons", 0, warm=1)
                client.sample("backup-create", "POST", "/api/backups", {})
                check_limits(Path(location))


def metadata_cancel(scratch, rec):
    counts = LADDER["small"]
    with TemporaryDirectory(prefix="r125-", dir=scratch) as location:
        with running(Path(location), rec, "small-cancel") as (server, client, _):
            seed(server, *counts[:4])
            stub_candidates(server)
            fixtures(server, client, counts)
            for i in range(8):
                phase = "warmup" if i == 0 else "sample"
                sid, rid, _ = draft(server, 1)
                if i == 0:
                    fixtures(server, client, counts, planned_drafts=1)
                client.sample("cancel-staged-review", "POST", "/api/photo-review-cancel",
                              {"review_id": rid}, phase=phase, index=i)
                server.engine.discard_init_session(sid)
                for count, case in ((4, "discard-one-of-four"), (1, "discard-last-group")):
                    sid, _ = draft(server, count, activate=False)
                    if i == 0:
                        fixtures(server, client, counts, planned_drafts=count)
                    client.sample(case, "POST", "/api/queue-discard",
                                  {"session_id": sid, "group_id": "group-000",
                                   "face_ids": [f"{sid}-000"]}, phase=phase, index=i)
                    if count > 1:
                        server.engine.discard_init_session(sid)
            client.sample("cancel-missing-review", "POST", "/api/photo-review-cancel",
                          {"review_id": "ABSENT-REVIEW"}, expected=(400,))
            client.sample("discard-missing-session", "POST", "/api/queue-discard",
                          {"session_id": "ABSENT-SESSION", "group_id": "group-000",
                           "face_ids": ["ABSENT-FACE"]}, expected=(400,))
            fixtures(server, client, counts)


def ui_shell(scratch, rec):
    from extra import BROWSER_INIT, auth, navigation, ui_case
    from playwright.sync_api import expect, sync_playwright

    with TemporaryDirectory(prefix="r125-", dir=scratch) as location:
        with running(Path(location), rec, "empty-shell") as (server, client, _):
            fixtures(server, client, LADDER["empty"])
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=os.environ.get("AUDIT_CHROMIUM", "/usr/bin/chromium"),
                    args=["--no-sandbox"],
                )
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page.set_default_timeout(LIMIT*1000)
                page.add_init_script("(" + BROWSER_INIT + ")()")
                cdp = page.context.new_cdp_session(page)
                cdp.send("Performance.enable")
                auth(page, f"http://127.0.0.1:{server.server_port}/")
                page.get_by_role("button", name="Sign in", exact=True).click()
                navigation(page, "Settings").click()
                appearance = page.get_by_role("region", name="Appearance")
                for i in range(22):
                    for theme in ("Dark", "Light"):
                        ui_case(page, cdp, rec, client.fixture, f"ui-theme-{theme.lower()}", i,
                                lambda: appearance.get_by_text(theme, exact=True).click(),
                                f"html[data-mantine-color-scheme='{theme.lower()}'] body")
                toast_css = ".sentriface-toast-stack .mantine-Notification-root"
                toasts = page.locator(toast_css)
                while count := toasts.count():
                    toasts.first.locator(".mantine-Notification-closeButton").click()
                    expect(toasts).to_have_count(count - 1)
                for i in range(12):
                    # Reuse the browser test's mock refusal to prepare one timed toast.
                    # The dismissal sample excludes the request that generates it.
                    page.route("**/api/auth/change-password",
                               lambda route: route.fulfill(status=400, json={"error": "Current password is incorrect"}),
                               times=1)
                    page.get_by_role("button", name="Change password…", exact=True).click()
                    dialog = page.get_by_role("dialog", name="Change password")
                    dialog.get_by_label("Current password", exact=True).fill("Wrong disposable input")
                    dialog.get_by_label("New password", exact=True).fill("Replacement disposable input")
                    dialog.get_by_label("Confirm new password", exact=True).fill("Replacement disposable input")
                    dialog.get_by_role("button", name="Change password", exact=True).click()
                    toasts.get_by_text("Current password is incorrect", exact=True).wait_for()
                    page.keyboard.press("Escape")
                    expect(dialog).to_have_count(0)
                    ui_case(page, cdp, rec, client.fixture, "ui-dismiss-toast", i,
                            lambda: toasts.locator(".mantine-Notification-closeButton").press("Enter"),
                            f"body:not(:has({toast_css}))", event="keydown")
                browser.close()


def main():
    parser = argparse.ArgumentParser()
    phases = {"ladder": ladder, "paired_profile": paired_profile, "matched": matched,
              "metadata_cancel": metadata_cancel, "ui_shell": ui_shell, "idle_backup": idle_backup,
              "stress_reads": partial(ladder, scales=("stress",), reads=READS[1:])}
    parser.add_argument("phase", choices=phases)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if git("rev-parse", "HEAD") != CANDIDATE or git("rev-parse", "HEAD^{tree}") != TREE:
        raise RuntimeError("Run from the detached candidate checkout")
    if git("status", "--porcelain", "--", "src", "frontend"):
        raise RuntimeError("Product runtime has local modifications")
    args.out.mkdir(parents=True, exist_ok=True)
    args.scratch.mkdir(parents=True, exist_ok=True)
    target = args.out / f"{args.phase}.jsonl"
    target.touch(exist_ok=False)
    environment(args.out)
    phases[args.phase](args.scratch, Recorder(target))


if __name__ == "__main__":
    main()
