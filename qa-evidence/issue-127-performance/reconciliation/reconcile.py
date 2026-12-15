"""Recheck #128 generic reads and first usable Events on an immutable checkout."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlencode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("phase", choices=("api", "ui", "trace", "matched"))
    args = parser.parse_args()

    sys.path[:0] = [str(args.audit.resolve()), str(args.audit.resolve() / "recheck")]
    from audit import LADDER, Recorder, clock, endpoint, environment, fixtures, git, png, resource, running, seed, write_protected_bytes
    from extra import BROWSER_INIT, auth, navigation, ui_case
    from playwright.sync_api import expect, sync_playwright
    from profiling import instrumentation
    from run import wave

    args.out.mkdir(parents=True, exist_ok=True)
    args.scratch.mkdir(parents=True, exist_ok=True)
    raw = args.out / f"{args.phase}.jsonl"
    raw.touch(exist_ok=False)
    recorder = Recorder(raw)
    counts = LADDER["medium"]
    people_route = "/api/persons"
    events_route = endpoint("encounters", events_mode=1, limit=25)

    def seed_library(server, client, live):
        seed(server, *counts[:4])
        media = server.config.data_dir / "faces" / "fixture"
        samples = range(0, counts[0], 10) if live else ()
        if live:
            media.mkdir(parents=True)
        for index in samples:
            path = media / f"tile-{index:05}.png"
            write_protected_bytes(path, png(index, 16), server.config.storage_key)
            # Internal fixture primitive. Opaque vectors and generated color tiles
            # exercise the existing presentation path without any inference.
            vector = (1.,) + (0.,) * (server.config.embedding_dim - 1)
            server.engine.store.add_embedding(f"P{index:05}", vector, 0.9, source_image=str(path))
        fixtures(server, client, counts)
        return len(samples)

    def record_contract(server, client, expected_portraits):
        media_checks = {}
        people, _ = client.sample("people-contract", "GET", people_route)
        events, _ = client.sample("events-contract", "GET", events_route)
        assert people["contract_version"] == 1
        assert len(people["persons"]) == 250 and events["collection_total"] == 500
        assert len(events["events"]) == 25 and events["next_cursor"]
        portraits = [row["representative_image"] for row in people["persons"] if row["representative_image"]]
        assert len(portraits) == expected_portraits
        if portraits:
            media_route = "/media?" + urlencode({"path": portraits[0]})
            status, body, _ = client.invoke("GET", media_route)
            assert status["status"] == 200 and body.startswith(b"\x89PNG")
            media_checks["authenticated_media_status"] = status["status"]
            status, _, _ = client.invoke("GET", media_route, cookie=False)
            assert status["status"] == 401
            media_checks["anonymous_media_status"] = status["status"]
        normalized = json.dumps(people, sort_keys=True).replace(str(server.config.data_dir), "<fixture>")
        event_rows = [row["observation_id"] for row in events["events"]]
        recorder.add(kind="contract", fixture=client.fixture, people_sha256=sha256(normalized.encode()).hexdigest(),
                     people_count=len(people["persons"]), portraits=len(portraits),
                     events_total=events["collection_total"], first_event_ids=event_rows, ok=True, **media_checks)

    def measure_ui(server, client, browser):
        for index in range(8):
            with browser.new_context(viewport={"width": 1440, "height": 1000}) as context:
                context.set_default_timeout(20_000)
                context.add_init_script("(" + BROWSER_INIT + ")()")
                page = context.new_page()
                cdp = context.new_cdp_session(page)
                cdp.send("Performance.enable")
                auth(page, f"http://127.0.0.1:{server.server_port}/")
                page.get_by_role("button", name="Sign in", exact=True).click()
                ui_case(page, cdp, recorder, client.fixture, "ui-events", index,
                        lambda: navigation(page, "Events").click(),
                        ".events-row:not([disabled])", feedback=".events-search-input")
                page.locator(".events-row").first.wait_for()
                assert page.locator(".events-result-count").inner_text() == "500 Events"
                # Let the enrichment settle before ending the browser session.
                page.get_by_role("button", name="Filters", exact=True).click()
                expect(page.get_by_role("combobox", name="Participant", exact=True)).to_be_enabled(timeout=20_000)
                page.locator(".events-row").first.press("Enter")
                page.get_by_role("button", name="Back to Events", exact=True).click()
                expect(page.locator(".events-row").first).to_be_focused()

    if args.phase == "api":
        environment(args.out)
        manifest = args.out / "environment.json"
        data = json.loads(manifest.read_text())
        data.update(candidate=git("rev-parse", "HEAD"), tree=git("rev-parse", "HEAD^{tree}"),
                    audit_harness_head="8f3e97bf46df5a7d728a1c6af0e2faf6da750875")
        manifest.write_text(json.dumps(data, indent=2) + "\n")

    if args.phase == "matched":
        for block in (1, 2):
            for loaded in ((False, True) if block == 1 else (True, False)):
                name = f"block-{block}-" + ("readers-plus-backup" if loaded else "readers")
                with TemporaryDirectory(prefix="sf128-", dir=args.scratch) as folder:
                    with running(Path(folder), recorder, name) as (server, client, _):
                        seed_library(server, client, False)
                        client.repeat("matched-read", "GET", people_route, 0, warm=1)
                        before = resource()
                        start = clock()
                        wave(client, loaded)
                        recorder.add(kind="resources", fixture=name, before=before, after=resource(),
                                     duration_ms=round((clock() - start) * 1000, 3))
                print(args.phase, name, flush=True)
    else:
        for live in (False, True):
            name = "mixed-portraits" if live else "no-portraits"
            with TemporaryDirectory(prefix="sf128-", dir=args.scratch) as folder:
                with running(Path(folder), recorder, name) as (server, client, _):
                    portraits = seed_library(server, client, live)
                    if args.phase == "api":
                        record_contract(server, client, portraits)
                        for case, path in (("people-list", people_route), ("events-first", events_route)):
                            before = resource()
                            start = clock()
                            client.repeat(case, "GET", path, 21, warm=2)
                            recorder.add(kind="resources", fixture=f"{name}/{case}", before=before, after=resource(),
                                         duration_ms=round((clock() - start) * 1000, 3))
                    elif args.phase == "trace":
                        client.mode = "profile"
                        with instrumentation(server):
                            client.repeat("people-list", "GET", people_route, 5, warm=1)
                            client.repeat("events-first", "GET", events_route, 5, warm=1)
                    else:
                        with sync_playwright() as playwright:
                            chromium = playwright.chromium.launch(
                                executable_path=os.environ.get("AUDIT_CHROMIUM", "/usr/bin/chromium"),
                                args=["--no-sandbox"],
                            )
                            measure_ui(server, client, chromium)
                            chromium.close()
            print(args.phase, name, flush=True)


if __name__ == "__main__":
    main()
