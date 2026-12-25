"""Explicit hosted-only synthetic checks. Run via hosted_run.py, never collect by default."""
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import sys
import tempfile
import threading
import time
import urllib.request
import uuid
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import cv2
import psutil
import pytest
from playwright.sync_api import sync_playwright

from sentriface.api_server import create_server, _save_upload_chunk, _discard_upload_batch
from sentriface.models import PersonMatch, QualityStatus, QualityReport
from test_browser_smoke import _image, _sign_up, expect, served_app, PASSWORD  # noqa: F401
from test_browser_operator_flows import _event_details, _sign_in, _tab

OUT = Path(os.environ["P2_REPORT"])
ROOT = Path(__file__).resolve().parents[1]
cv2.setNumThreads(1)


def record(label, **values):
    data = json.dumps(values, sort_keys=True)
    (OUT / (label + ".json")).write_text(data + "\n", encoding="utf-8")
    # Printed outside pytest by the driver, never expose raw pages or db contents.


def configure(engine, profile="research"):
    p, m, h = (.47, .52, .57) if profile == "research" else (.65, .80, 1.)
    context = {}
    if hasattr(engine.config, "phase2_calibration_version"):
        version = "mapir-conservative-v1" if profile == "research" else "phase2-evaluation-v1"
        context["phase2_calibration_version"] = version
    engine.config = replace(engine.config, possible_confidence=p, medium_confidence=m,
                            high_confidence=h, onnx_intra_threads=1, **context)
    if context:
        assert engine._queue_possible_threshold() == p


@contextmanager
def serving(directory, profile="research"):
    start = time.perf_counter()
    server = create_server(port=0, data_dir=directory, runtime="dev")
    configure(server.engine, profile)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        assert server.server_address[0] == "127.0.0.1"
        url = "http://127.0.0.1:" + str(server.server_port)
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=10) as response:
            assert response.status == 200
            response.read()
        yield server.engine, url, round(1000 * (time.perf_counter() - start), 2)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=10)
        assert not worker.is_alive() and server.socket.fileno() == -1


def test_lifecycle(tmp_path):
    """New pytest process. No browser or model worker in this measurement."""
    proc = psutil.Process()

    def memory():
        total = proc.memory_info().rss
        for child in proc.children(recursive=True):
            try:
                total += child.memory_info().rss
            except psutil.NoSuchProcess:
                pass
        return total / 1048576

    peaks = []
    stop = threading.Event()

    def monitor():
        while not stop.wait(.02):
            peaks.append(memory())

    observer = threading.Thread(target=monitor, daemon=True)
    observer.start()
    directory = tmp_path / "disposable"
    image = _image(tmp_path / "sample.png", 41)
    starts = []
    completed = []
    empty = 0
    try:
        with pytest.raises(ValueError, match="loopback"):
            create_server(host="192.0.2.1", port=0, data_dir=directory, runtime="dev")
        for iteration in range(3):
            with serving(directory) as (engine, _, ms):
                starts.append(ms)
                if iteration:
                    assert engine.store.get_person(owner).name == "Fixture"
                    assert len(engine.store.list_embeddings()) == 1
                    assert engine.recognize(image)[0].matches[0].person_id == owner
                    continue
                idle = memory()
                owner = engine.store.create_person("Fixture").person_id
                # Enroll a deterministic vector through the test store. No real face data.
                vector = engine.embedder.encode(image, engine.detector.detect(image)[0])
                engine.store.add_embedding(owner, vector, 1.)
                engine._rebuild_index()
                assert engine.recognize(image)[0].matches[0].person_id == owner
                before = memory()
                cpu0 = sum(proc.cpu_times()[:2])
                wall = time.perf_counter()
                active = []
                for _ in range(60):
                    start = time.perf_counter()
                    found = engine.recognize(image)
                    elapsed = 1000 * (time.perf_counter() - start)
                    if not found:
                        empty += 1
                        continue
                    assert len(found) == 1 and found[0].matches[0].person_id == owner
                    completed.append(elapsed)
                    active.append(memory())
                seconds = time.perf_counter() - wall
                cpu = (sum(proc.cpu_times()[:2]) - cpu0) * 100 / seconds
                growth = memory() - before
                with patch.object(engine.detector, "detect", return_value=[]):
                    assert not engine.recognize(image)
        shutil.rmtree(directory)
        assert not directory.exists()
    finally:
        stop.set()
        observer.join(timeout=3)
    assert len(completed) == 60 and peaks and not observer.is_alive()
    record("metrics", startup_ms=starts, n=len(completed), empty=empty, injected_empty=1,
           p50_ms=round(statistics.median(completed), 3),
           p95_ms=round(sorted(completed)[math.ceil(.95 * len(completed)) - 1], 3),
           idle_mib=round(idle, 2), active_median_mib=round(statistics.median(active), 2),
           tree_peak_mib=round(max(peaks + active), 2), growth_mib=round(growth, 2),
           cpu_pct=round(cpu, 2), seconds=round(seconds, 3), samples=len(peaks))


def test_reference_modes(tmp_path):
    sys.path.insert(0, str(ROOT / "qa-evidence" / "phase2"))
    import compare
    from sentriface.secure_files import write_protected_bytes
    good = QualityReport(QualityStatus.GOOD, .95)
    warn = QualityReport(QualityStatus.WARN, .65, ("too_blurry",))
    bad = QualityReport(QualityStatus.BAD, .3, ("too_blurry", "too_dark"))
    with serving(tmp_path / "refs") as (engine, _, _):
        photos = []
        for index in range(4):
            path = _image(tmp_path / f"s{index}.png", index)
            box = [0, 0, 240, 240] if index != 3 else [0, 0, 20, 20]
            photos.append(dict(file=path, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               faces=[dict(role="gallery", id=str(index), box=box)]))
        with patch.object(engine.quality, "evaluate", side_effect=[good, warn, bad, good]):
            people, gallery, counts = compare.enroll(engine, photos)
        assert len(people) == 4 and len(gallery) == 1
        assert counts["enrolled_people"] == counts["confirmed"] == counts["localization_failed"] == 1
        assert counts["quality_failed_warn"] == counts["quality_failed_bad"] == 1
        assert counts["quality_failed"] == counts["quality_reason_too_blurry"] == 2
        assert {item.person_id for item in gallery} == {people["0"]}
        for index, (quality, state) in enumerate([(good, "GOOD"), (warn, "GOOD"),
                                                 (bad, "POOR_ACCEPTED"), (bad, "PROOF_ONLY")]):
            owner = engine.store.create_person("App " + str(index)).person_id
            raw = _image(tmp_path / f"a{index}.png", index + 61).read_bytes()
            target = engine.config.data_dir / "uploads" / "objects" / (hashlib.sha256(raw).hexdigest() + ".png")
            write_protected_bytes(target, raw, engine.config.storage_key)
            with patch.object(engine.quality, "evaluate", return_value=quality):
                review = engine.prepare_reference_review(target, owner)
            assert review["quality"] == quality.status.value
            assert engine.store.get_person(owner).biometric_status == "NO_FACE"
            review_id = review["review_id"]
            with pytest.raises(ValueError, match="no reliable Event"):
                engine.confirm_reference(review_id, owner, str(uuid.uuid4()),
                                         no_context_acknowledged=False, recognition_state=state)
            engine.confirm_reference(review_id, owner, str(uuid.uuid4()),
                                     no_context_acknowledged=True, recognition_state=state,
                                     actor={"username": "fixture"})
            expected = "NO_FACE" if state == "PROOF_ONLY" else "ENROLLED"
            assert engine.store.get_person(owner).biometric_status == expected
        record("enrollment", attempted=4, confirmed=1, warn=1, bad=1, localization=1,
               no_reference=3, app_states=["GOOD", "GOOD", "POOR_ACCEPTED", "PROOF_ONLY"])


@pytest.mark.parametrize("label,score,second,primary,queue,verdict", [
    ("weak", .469, .1, False, False, "reject"),
    ("possible", .47, .1, False, True, "possible"),
    ("single", .52, None, True, True, "defer"),
    ("tie", .57, .57, True, True, "defer"),
    ("duplicate", .9999, .91, True, True, "defer"),
])
def test_policy(served_app, monkeypatch, label, score, second, primary, queue, verdict):
    sys.path.insert(0, str(ROOT / "qa-evidence" / "phase2"))
    from operating_points import Probe, Policy, decision
    page, errors, tmp, server = served_app
    engine = server.engine
    configure(engine)
    _sign_up(page)
    names = ["First"] if second is None else ["First", "Second"]
    ids = [engine.store.create_person(n).person_id for n in names]
    ranked = [PersonMatch(p, value, (), 1) for p, value in zip(ids, (score, second))]
    monkeypatch.setattr(engine, "_search_unique_people", lambda *a, **kw: ranked)
    # Reload the roster after creating fictional profiles.
    page.reload()
    _tab(page, "Check a photo")
    image = _image(tmp / "check.png", 18)
    with page.expect_response(lambda r: r.url.endswith("/api/recognize")) as reply:
        page.locator("input[type=file]").first.set_input_files(image)
    face, = reply.value.json()["faces"]
    assert face["matches"][0]["is_known"] == queue
    panel = page.get_by_role("region", name="Recognition results")
    expect(panel.locator(".review-compare figcaption").last).to_have_text("First" if primary else "No suggestion")
    if not primary:
        expect(panel.get_by_role("heading", name="Possible matches")).to_be_visible()
        expect(panel.locator(".review-candidate").first).to_contain_text("First")
    gap = None if second is None else score - second
    assert decision(Probe("probe", True, 1, score, gap), Policy(.47, .52, .57, .21)) == verdict
    if label in {"weak", "possible", "tie"}:
        panel.screenshot(path=str(OUT / f"check-{label}.png"), animations="disabled")
    page.get_by_role("button", name="Check another photo").click()
    assert not engine.store.list_embeddings()
    # Queue reranks committed and draft samples independently of Check.
    # Supply distinct, normalized gallery fixtures and inject the same
    # controlled scores at its dot-product boundary (avoid float32 drift).
    import sentriface.engine as implementation
    synthetic = {}
    for i, match in enumerate(ranked):
        unit = tuple(float(j == i) for j in range(engine.config.embedding_dim))
        synthetic[unit] = match.score
        engine.store.add_embedding(match.person_id, unit, 1.)
    before = {e.embedding_id for e in engine.store.list_embeddings()}
    assert len(before) == len(ids)
    engine._rebuild_index()
    dot = implementation._cosine
    calls = set()

    def controlled(left, right):
        ref = tuple(right)
        if ref in synthetic:
            calls.add(ref)
            return synthetic[ref]
        return dot(left, right)

    monkeypatch.setattr(implementation, "_cosine", controlled)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").first.set_input_files(
        _image(tmp / "queue.png", 19))
    page.get_by_role("button", name="Confirm Event grouping").click()
    _event_details(page, page.get_by_role("region", name="Event details"), "Synthetic", "Test site")
    expect(page.get_by_role("button", name="Create new person")).to_be_visible()
    # Equal scores are sorted by person ID in encounter review.
    expected = names[ids.index(min(ids))] if score == second else "First"
    yes = page.get_by_role("button", name=re.compile(r"Yes, this is " + expected))
    if queue:
        expect(yes).to_be_visible()
    else:
        expect(yes).to_have_count(0)
    assert not errors and calls == set(synthetic)
    assert before == {e.embedding_id for e in engine.store.list_embeddings()}
    assert all(not engine.store.list_observations_for_person(i) for i in ids)
    record("policy-" + label, primary=primary, secondary_only=not primary, queue=queue,
           evaluator=verdict, observations_before_confirmation=0)


def test_windows_matrix(tmp_path):
    assert sys.platform == "win32"
    suite = os.environ["P2_SUITE"]
    rows = []
    source = _image(tmp_path / "source.png", 90)
    second = _image(tmp_path / "other.png", 91)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for profile in ("owner", "research"):
                for depth in (0, 108, 109, 130):
                    row = dict(profile=profile, target=depth, status="incomplete")
                    rows.append(row)
                    with tempfile.TemporaryDirectory() as temp:
                        base = Path(temp)
                        suffix = "QA 旅行"
                        directory = base / (suffix + "d" * max(0, depth-len(str(base))-1-len(suffix)))
                        row["root"] = len(str(directory))
                        assert not depth or row["root"] == depth
                        outside = []
                        try:
                            row["stage"] = "start"
                            with serving(directory, profile) as (engine, url, _):
                                # Exact same source and browser binary across both branches.
                                page = browser.new_page()
                                page.set_default_timeout(12000)
                                page.on("request", lambda req: outside.append(1)
                                        if not req.url.startswith(url + "/") else None)
                                page.goto(url)
                                _sign_up(page)
                                row["stage"] = "hardlink"
                                key = str(uuid.uuid4())
                                filename = "旅行 sample.png"
                                batch, link = _save_upload_chunk(directory, key, filename, filename,
                                                                 source.read_bytes(), engine.config.storage_key)
                                row["link"] = len(str(link))
                                assert row["link"] == row["root"] + 151
                                assert _discard_upload_batch(directory, key) and not batch.exists()
                                row["stage"] = "failure_cleanup"
                                key = str(uuid.uuid4())
                                with patch("sentriface.api_server.os.link", side_effect=PermissionError):
                                    with pytest.raises(PermissionError):
                                        _save_upload_chunk(directory, key, filename, "旅行 album/" + filename,
                                                           source.read_bytes(), engine.config.storage_key)
                                _discard_upload_batch(directory, key)
                                assert not (directory / "uploads" / "batches" / uuid.UUID(key).hex).exists()
                                row["stage"] = "check"
                                with page.expect_response(lambda r: r.url.endswith("/api/recognize")) as reply:
                                    page.locator("input[type=file]").first.set_input_files(source)
                                assert reply.value.ok and len(reply.value.json()["faces"]) == 1
                                page.get_by_role("button", name="Check another photo").click()
                                row["stage"] = "batch"
                                _tab(page, "Review photos")
                                page.locator("input[type=file][multiple]:not([webkitdirectory])").first.set_input_files(
                                    [str(source), str(second)])
                                page.get_by_role("button", name="Confirm Event grouping").wait_for()
                                assert engine.store.list_init_sessions()
                                page.close()
                            row["stage"] = "restart"
                            with serving(directory, profile) as (engine, url, _):
                                page = browser.new_page()
                                page.set_default_timeout(12000)
                                page.on("request", lambda req: outside.append(1)
                                        if not req.url.startswith(url + "/") else None)
                                page.goto(url)
                                _sign_in(page, "smoke-owner", PASSWORD)
                                _tab(page, "Review photos")
                                assert engine.store.list_init_sessions()
                                row["stage"] = "discard"
                                page.get_by_role("button", name="Batches", exact=True).click()
                                page.get_by_role("button", name="Discard session", exact=True).click()
                                page.get_by_role("dialog", name="Discard this session?").get_by_role(
                                    "button", name="Discard session", exact=True).click()
                                expect(page.get_by_text("Queue session and its pending photos were discarded")).to_be_visible()
                                assert not engine.store.list_init_sessions()
                                page.close()
                            assert not outside
                            row.update(stage="closed", status="passed")
                        except Exception as exc:
                            row.update(status="failed", kind=type(exc).__name__, winerror=getattr(exc, "winerror", None))
                        finally:
                            for context in browser.contexts:
                                context.close()
                            record(suite + "-paths", rows=rows, browser=browser.version)
                    assert not base.exists()
        finally:
            browser.close()
    assert len(rows) == 8 and all(row["status"] == "passed" for row in rows)


def test_browser_restart(tmp_path):
    directory = tmp_path / "restart"
    outside = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for turn in range(2):
                with serving(directory) as (engine, url, _):
                    page = browser.new_page()
                    page.set_default_timeout(15000)
                    page.on("request", lambda req: outside.append(1) if not req.url.startswith(url + "/") else None)
                    page.goto(url)
                    if turn == 0:
                        _sign_up(page)
                        owner = engine.store.create_person("Restart fixture").person_id
                        _tab(page, "Review photos")
                        paths = [_image(tmp_path / f"batch{i}.png", 110 + i) for i in range(2)]
                        page.locator("input[type=file][multiple]:not([webkitdirectory])").first.set_input_files(paths)
                        page.get_by_role("button", name="Confirm Event grouping").wait_for()
                        assert engine.store.list_init_sessions()
                    else:
                        _sign_in(page, "smoke-owner", PASSWORD)
                        _tab(page, "People")
                        expect(page.get_by_text("Restart fixture", exact=True).first).to_be_visible()
                        assert engine.store.get_person(owner).name == "Restart fixture"
                        assert engine.store.list_init_sessions()
                    page.close()
            assert not outside
            version = browser.version
        finally:
            browser.close()
    shutil.rmtree(directory)
    assert not directory.exists()
    record("restart", chromium=version, external_page_requests=0, persisted_profile=True,
           pending_batch=True, closed=True)


def test_legacy_link(tmp_path):
    """Use the app's exact staging arguments in a native non-longPathAware child."""
    import subprocess
    from sentriface.api_server import _stage_upload_object

    suite = os.environ["P2_SUITE"]
    original = suite == "legacy_original"
    rows = []
    with tempfile.TemporaryDirectory() as temp:
        for depth in (108, 109, 130):
            root = Path(temp) / ("旅行 " + "d" * (depth - len(temp) - 4))
            assert len(str(root)) == depth
            obj = root / "uploads" / "objects" / ("1" * 64 + ".png")
            obj.parent.mkdir(parents=True)
            obj.write_bytes(b"synthetic")
            stage = root / "uploads" / "batches" / ("2" * 32)
            results = []

            def native(src, dst):
                child = subprocess.run([os.environ["P2_LINK"], str(src), str(dst)],
                                       capture_output=True, text=True, check=False)
                assert child.returncode in (0, 1)
                code = int(child.stdout.strip()) if child.returncode else 0
                results.append(dict(root=depth, length=depth + 151,
                                    extended=str(dst).startswith("\\\\?\\"), winerror=code))
                if code:
                    raise OSError(code, "native link")

            try:
                with patch("sentriface.api_server.os.link", native):
                    target = _stage_upload_object(stage, obj, ".png")
                assert os.path.samefile(obj, target)
            except OSError:
                if not results or not results[-1]["winerror"]:
                    raise
            assert len(results) == 1
            rows.extend(results)
    record(suite + "-boundary", rows=rows)
    for row in rows:
        assert row["extended"] == (not original)
        if original and row["length"] >= 260:
            assert row["winerror"] in (3, 206)
        else:
            assert not row["winerror"]


def test_edge_legacy_batch(tmp_path):
    """Exercise a real Edge batch with the native legacy process at the final link."""
    import subprocess
    from sentriface import api_server

    suite = os.environ["P2_SUITE"]
    rows = []
    link = os.link
    sources = [str(_image(tmp_path / f"sample{i}.png", 90 + i)) for i in range(2)]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        try:
            for profile in ("owner", "research"):
                for depth in (0, 118):
                    with tempfile.TemporaryDirectory() as temp:
                        root = Path(temp) / ("QA 旅行" + "x" * max(0, depth - len(temp) - 6))
                        if depth:
                            assert len(str(root)) == depth
                        attempts = []
                        expected_error = suite == "edge_original" and depth == 118

                        def boundary(source, target, *args, **kwargs):
                            if "batches" not in Path(target).parts:
                                return link(source, target, *args, **kwargs)
                            cmd = [os.environ["P2_LINK"], str(source), str(target)]
                            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                            assert result.returncode in (0, 1)
                            error = int(result.stdout) if result.returncode else 0
                            extended = str(target).startswith("\\\\?\\")
                            attempts.append(dict(length=len(str(target)) - 4 * extended,
                                                 extended=extended, winerror=error))
                            if error:
                                import ctypes
                                raise ctypes.WinError(error)

                        with serving(root, profile) as (engine, url, _):
                            page = browser.new_page()
                            page.set_default_timeout(15000)
                            page.goto(url)
                            _sign_up(page)
                            _tab(page, "Review photos")
                            with patch.object(api_server.os, "link", boundary):
                                with page.expect_response(lambda r: "/api/upload-chunk?" in r.url) as resp:
                                    page.locator("input[type=file][multiple]:not([webkitdirectory])").first.set_input_files(sources)
                                if expected_error:
                                    assert not resp.value.ok
                                    assert not engine.store.list_init_sessions()
                                else:
                                    assert resp.value.ok
                                    page.get_by_role("button", name="Confirm Event grouping").wait_for()
                                    assert engine.store.list_init_sessions()
                            page.close()
                        assert attempts
                        rows.append(dict(profile=profile, root=len(str(root)), first_http=resp.value.status,
                                         first_link=attempts[0], expecting_failure=expected_error))
                        record(suite + "-batch", rows=rows, edge=browser.version)
                        assert all(a["winerror"] == (3 if expected_error else 0) for a in attempts)
                        assert all(a["length"] == len(str(root)) + 151 for a in attempts)
                        assert all(a["extended"] == (suite == "edge_dev" and depth == 118) for a in attempts)
                    assert not Path(temp).exists()
        finally:
            browser.close()
    assert len(rows) == 4
