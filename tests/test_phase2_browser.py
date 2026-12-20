"""Opt-in browser smoke test with the verified pair and existing fictional r4 design assets."""

import os
import sys
import threading
from contextlib import contextmanager
from pathlib import Path

import pytest

from sentriface.api_server import create_server
from sentriface.phase2_models import AURAFACE_FILENAME, PIPELINE, YUNET_FILENAME

from test_browser_operator_flows import _api, _check_photo, _event_details, _new_person_form, _settings, _sign_in, _tab
from test_browser_smoke import PASSWORD, _field, expect


@contextmanager
def serve(data_dir):
    server = create_server(port=0, data_dir=data_dir, runtime="onnx", linux_source_onnx=sys.platform == "linux")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server, f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=10)


def model_file(page, label, path):
    with page.expect_response(lambda reply: "/api/models/upload?" in reply.url) as uploaded:
        with page.expect_file_chooser() as choice:
            page.get_by_role("button", name=f"Choose file… for {label}", exact=True).click()
        choice.value.set_files(path)
    assert uploaded.value.status == 201
    expect(page.get_by_text(path.name, exact=False)).to_be_visible()


def check_result(page, path):
    _tab(page, "Check a photo")
    with page.expect_response(lambda reply: reply.url.endswith("/api/recognize")) as recognized:
        page.locator("input[type=file]").first.set_input_files(path)
    assert recognized.value.ok
    return recognized.value.json()["faces"]


@pytest.mark.skipif(
    not all(os.environ.get(var) for var in (
        "SENTRIFACE_BROWSER_SMOKE", "SENTRIFACE_PHASE2_MODELS", "SENTRIFACE_PHASE2_SYNTHETIC",
    )),
    reason="Requires the opted-in browser, pinned local weights and existing r4 synthetic image directory",
)
@pytest.mark.parametrize("profile", ["models/phase2-evaluation-v1.json", "qa-evidence/phase2/mapir-conservative-v1.json"])
def test_phase2_browser_onboards_checks_enrolls_reviews_and_restarts(tmp_path, profile):
    from playwright.sync_api import sync_playwright

    weights = Path(os.environ["SENTRIFACE_PHASE2_MODELS"])
    photos = Path(os.environ["SENTRIFACE_PHASE2_SYNTHETIC"])
    calibration = Path(__file__).resolve().parents[1] / profile
    data_dir = tmp_path / "only-phase2"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM") or None)
        try:
            with serve(data_dir) as (server, url):
                page = browser.new_page()
                page.set_default_timeout(60000)
                outside = []
                page.on("request", lambda request: outside.append(request.url) if not request.url.startswith(url) else None)
                page.goto(url)
                _field(page, "Account name").fill("phase-two")
                _field(page, "Password").fill(PASSWORD)
                _field(page, "Confirm password").fill(PASSWORD)
                page.get_by_role("button", name="Create account", exact=True).click()
                use_button = page.get_by_role("button", name="Business or paid use", exact=False)
                expect(use_button).to_be_visible()
                assert not _api(page, "/api/models/status")["body"]["ready"]
                use_button.click()
                page.get_by_role("button", name="Permissive licence", exact=False).click()
                model_file(page, "Face finder file", weights / YUNET_FILENAME)
                model_file(page, "Face matching file", weights / AURAFACE_FILENAME)
                model_file(page, "Calibration file (optional)", calibration)
                _field(page, "Model licence").fill("MIT / Apache-2.0")
                page.get_by_role("checkbox", name="I confirm that I am allowed", exact=False).check()
                page.get_by_role("button", name="Prepare setup").click()
                page.get_by_role("button", name="Activate model", exact=True).click()
                page.get_by_label("I understand that my data may not be recoverable without a safety copy.").check()
                page.get_by_role("button", name="Skip for now", exact=True).click()
                _settings(page, "System details")
                expect(page.get_by_text("OpenCV YuNet + fal/AuraFace-v1", exact=True)).to_be_visible()
                expect(page.get_by_text(f"Evaluation only · {calibration.stem}", exact=True)).to_be_visible()
                assert server.engine.store.library_embedding_space().pipeline == PIPELINE

                _check_photo(page, photos / "p29.jpg", occasion="Phase 2 enrollment")
                _new_person_form(page, "Portrait fixture")
                page.get_by_role("button", name="Review decisions").click()
                page.get_by_role("button", name="Complete Review").click()
                expect(page.get_by_text("Review completed")).to_be_visible()
                known, = check_result(page, photos / "p29v2.jpg")
                assert known["matches"][0]["name"] == "Portrait fixture"
                assert known["matches"][0]["classification"] in {"possible", "likely", "strong"}
                unknown, = check_result(page, photos / "u1.jpg")
                assert all(match["classification"] == "unknown" for match in unknown["matches"])
                assert len(check_result(page, photos / "scene1.jpg")) == 3

                _tab(page, "Review photos")
                page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(
                    photos / "scene2.jpg",
                )
                page.get_by_role("button", name="Confirm Event grouping").click()
                _event_details(page, page.get_by_role("region", name="Event details"), "Phase 2 queue", "Test site")
                expect(page.get_by_role("heading", name="Face 1 of 4")).to_be_visible()
                assert not outside
                page.close()
            with serve(data_dir) as (server, url):
                page = browser.new_page()
                page.set_default_timeout(60000)
                page.goto(url)
                _sign_in(page, "phase-two", PASSWORD)
                _tab(page, "People")
                expect(page.get_by_text("Portrait fixture", exact=True).first).to_be_visible()
                assert server.engine.store.library_embedding_space().pipeline == PIPELINE
                assert _api(page, "/api/models/status")["body"]["ready"]
                assert _api(page, "/api/queue-sessions")["status"] == 200
        finally:
            browser.close()
