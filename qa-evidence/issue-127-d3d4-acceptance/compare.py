"""Compare exact revisions using the preserved issue #127 synthetic harness."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
BASELINE = "82a044b1484bfdbde4b663ccf30fe83f218ba3e7"
BASELINE_TREE = "b256684d9111113cd2f847e29c67ab3117d877f0"
sys.path.insert(0, os.environ.get("SENTRIFACE_QUALIFICATION_HARNESS", str(HERE.parent / "issue-127-d3d4-qualification")))
from qualify import audit, campaign_context, archives, contend, diagnose
from profiling import instrumentation
import browser_qualify as ui

SCALES = (250, 1000, 5000, 10000)


def payload_check(args, rec):
    """Whole JSON contract fingerprint after normalizing only the fixture root."""
    audit.LIMIT = 60
    for scale in (250, 1000):
        label = f"mixed-{scale}"
        with campaign_context(rec, args, label, scale) as (server, client, _, _):
            data, _ = client.sample("people-contract", "GET", "/api/persons")
            assert data and data["contract_version"] == 1
            assert len(data["persons"]) + len(data["archived_persons"]) == scale
            path = Path(server.config.data_dir)
            paths = [row["representative_image"] for row in data["persons"] if row["representative_image"]]
            assert len(paths) == scale // 10
            from urllib.parse import urlencode
            route = "/media?" + urlencode({"path": paths[0]})
            allowed, image, _ = client.invoke("GET", route)
            denied, _, _ = client.invoke("GET", route, cookie=False)
            assert allowed["status"] == 200 and image.startswith(b"\x89PNG") and denied["status"] == 401
            # Paths embedded in the JSON differ because each library has a temporary root.
            serialized = json.dumps(data, sort_keys=True, separators=(",", ":"))
            canonical = serialized.replace(json.dumps(str(path))[1:-1], "<SYNTHETIC_DATA>")
            rec.add(kind="contract", fixture=label, case="complete-people-payload", ok=True,
                    sha256=hashlib.sha256(canonical.encode()).hexdigest(),
                    portrait_count=len(paths), allowed=allowed["status"], anonymous=denied["status"])


def api(args, rec):
    scale = args.scale
    audit.LIMIT = 60
    with campaign_context(rec, args, f"mixed-{scale}", scale) as (server, client, _, _):
        routes = (
            ("people-full", "/api/persons"),
            ("person-detail", audit.endpoint("person", person_id="P00001")),
            ("review-sessions", "/api/queue-sessions"),
        )
        selected = routes[1:] if args.phase == "secondary-extra" else routes
        for case, route in selected:
            client.mode = "paired-control"
            repeats = args.samples or (14 if args.phase == "secondary-extra" else 21 if scale <= 1000 else 7)
            client.repeat(case, "GET", route, repeats, warm=1)
            if args.phase != "secondary-extra":
                client.mode = "profile"
                with instrumentation(server):
                    client.repeat(case, "GET", route, 1, warm=0)
        rec.add(kind="end-resource", fixture=client.fixture, case="api-all", process=audit.resource())


def cold_people(args, rec, browser):
    scale = args.scale
    label = f"mixed-{scale}-cold"
    ui.time_budget(35 if scale >= 5000 else 45)
    with campaign_context(rec, args, label, scale, staged=False) as (server, _, _, _):
        repeats = args.samples or (21 if scale <= 1000 else 5)
        for index in range(repeats + 1):
            with ui.page_context(browser, timeout=audit.LIMIT * 1000) as context:
                page, cdp = ui.cdp_page(context)
                full_requests = []
                page.on("request", lambda request: full_requests.append(request.url)
                        if request.url.endswith("/api/persons") else None)
                ui.sign_in(server, page, cdp, rec, label, index)
                already_loaded = len(full_requests)
                ui.people(page, cdp, rec, label, index, details=scale < 5000)
                assert already_loaded == 0 and len(full_requests) == 1



def stable_review(page, cdp, rec, label, index):
    ui.click_nav(page, cdp, rec, label, index, "Review photos", "review-library",
                 ".batch-library-row, [data-review-face][aria-pressed='true']")
    batches = page.get_by_role("button", name="Batches", exact=True)
    batches.wait_for()
    batches.click()
    # The initial session load can automatically open the active review. Start
    # the explicit Continue measurement after the user has reopened Batches.
    draft = page.locator(".batch-library-row:has([role='progressbar'])")
    resume = draft.get_by_role("button", name="Continue", exact=True)
    ui.expect(resume).to_be_visible()
    ui.ui_case(page, cdp, rec, label, "review-resume", index, lambda: resume.click(),
               "[data-review-face][aria-pressed='true']")


def repeat_review(args, rec, browser):
    scale = args.scale
    label = f"mixed-{scale}-stable-review"
    ui.time_budget(22)
    with campaign_context(rec, args, label, scale) as (server, _, _, _):
        for index in range(4):
            with ui.page_context(browser, timeout=22000) as context:
                page, cdp = ui.cdp_page(context)
                ui.sign_in(server, page, cdp, rec, label, index)
                stable_review(page, cdp, rec, label, index)


def world_focus(args, rec, browser):
    ui.time_budget(25)
    label = "connections-return"
    samples = args.samples or 50
    with campaign_context(rec, args, label, 250, staged=False) as (server, _, _, _):
        for width in (args.width,) if args.width else (1440, 620, 390):
            with ui.page_context(browser, width) as context:
                page, cdp = ui.cdp_page(context)
                ui.sign_in(server, page, cdp, rec, label, 0)
                source = ui.setup_focus(page)
                for index in range(samples):
                    for mode in ("held-detail-no-input", "focus-moved-during-detail", "changed-revision"):
                        page.evaluate("() => { focusProbe.enabled=true; focusProbe.reset(); }")
                        source.focus()
                        original = source.evaluate("el => focusProbe.name(el)")
                        moved = None
                        if mode == "changed-revision":
                            source.press("Enter")
                        else:
                            pending = []
                            page.route(re.compile(r"/api/encounter\?observation_id="), lambda route: pending.append(route), times=1)
                            with page.expect_request(re.compile(r"/api/encounter\?observation_id=")):
                                source.press("Enter")
                            page.wait_for_timeout(120)
                            if mode == "focus-moved-during-detail":
                                page.keyboard.press("Tab")
                                moved = page.evaluate("() => focusProbe.name(document.activeElement)")
                                assert moved["id"] != original["id"]
                            pending[0].continue_()
                        events = page.get_by_role("main", name="Events", exact=True)
                        events.get_by_role("heading", name="Benchmark Source").wait_for()
                        if mode == "changed-revision":
                            server.engine.store.create_person(f"Synthetic revision {width}-{index}")
                        started = audit.clock()
                        page.locator("header.shell-toolbar").get_by_role("button", name="Back to World", exact=True).click()
                        page.get_by_role("main", name="World", exact=True).wait_for()
                        source.wait_for()
                        proof_ms = (audit.clock() - started) * 1000
                        try:
                            ui.expect(source).to_be_focused(timeout=3000)
                        except AssertionError:
                            failed = page.evaluate("""() => ({
                                active: focusProbe.name(document.activeElement),
                                targets: [...document.querySelectorAll('[data-world-event-origin]')].map(node => ({
                                    description: focusProbe.name(node),
                                    hidden: Boolean(node.closest('[hidden], [inert]')),
                                    autofocus: node.hasAttribute('data-autofocus'),
                                })),
                                trace: focusProbe.trace
                            })""")
                            rec.add(kind="focus", fixture=label, case="source-event-return", phase="error",
                                    i=index, width=width, mode=mode, ok=False, original=original, **failed)
                            raise
                        focused_ms = (audit.clock() - started) * 1000
                        # Confirm that the compact drawer's transition does not move focus again.
                        page.wait_for_timeout(300)
                        active = page.evaluate("() => focusProbe.name(document.activeElement)")
                        current = source.evaluate("el => focusProbe.name(el)")
                        trace = page.evaluate("() => { focusProbe.enabled=false; return focusProbe.trace; }")
                        ok = active["id"] == current["id"] and (mode != "changed-revision" or original["id"] != current["id"])
                        rec.add(kind="focus", fixture=label, case="source-event-return", phase="sample",
                                i=index, width=width, mode=mode, ok=ok, original=original, current=current,
                                active=active, moved=moved, proof_ms=proof_ms,
                                active_ms=focused_ms, settled_ms=(audit.clock() - started) * 1000, trace=trace)
                        assert ok
                print(f"Completed {samples} trials per condition at {width}px", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("payload", "api", "people-ui", "focus", "picker", "review-ui",
                                         "breadth", "archives", "secondary", "secondary-extra", "contend", "sustained", "interactions", "stable-review"))
    parser.add_argument("--scale", type=int, choices=SCALES, default=250)
    parser.add_argument("--samples", type=int)
    parser.add_argument("--width", type=int, choices=(1440, 620, 390))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--expected", required=True, help="Exact Git commit for the selected product worktree")
    args = parser.parse_args()
    commit = audit.git("rev-parse", "HEAD")
    tree = audit.git("rev-parse", "HEAD^{tree}")
    if commit != args.expected or audit.git("status", "--porcelain"):
        raise SystemExit("Use the clean product worktree at the supplied exact commit.")
    if commit == BASELINE and tree != BASELINE_TREE:
        raise SystemExit("Baseline tree identity mismatch.")
    audit.CANDIDATE, audit.TREE = commit, tree
    args.out.mkdir(parents=True, exist_ok=True)
    args.scratch.mkdir(parents=True, exist_ok=True)
    audit.environment(args.out)
    target = args.out / f"{args.phase}-{args.scale}.jsonl"
    target.touch(exist_ok=False)
    rec = audit.Recorder(target)
    operation = {"payload": payload_check, "api": api, "secondary": diagnose, "secondary-extra": api, "contend": contend}.get(args.phase)
    if operation:
        operation(args, rec)
    elif args.phase == "archives":
        with campaign_context(rec, args, f"mixed-{args.scale}", args.scale) as (server, client, _, _):
            audit.LIMIT = 90
            archives(server, client, rec, args.scale)
    else:
        with ui.sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
            if args.phase == "breadth" and args.scale > 1000:
                ui.review = stable_review
            operation = {"people-ui": cold_people, "focus": world_focus, "picker": ui.event_enrichment,
                         "review-ui": ui.review_draft, "stable-review": repeat_review, "breadth": ui.breadth, "sustained": ui.sustained,
                         "interactions": ui.interactions}[args.phase]
            if args.phase in ("review-ui", "breadth"):
                operation(args, rec, browser, args.scale)
            else:
                operation(args, rec, browser)
            browser.close()


if __name__ == "__main__":
    main()
