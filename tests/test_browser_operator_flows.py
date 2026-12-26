"""Opt-in browser regression tests for the six Issue #6 operator flow families.

Synthetic dev mode (whole-image detector, hash embedder) validates workflow wiring,
authorization and persistence only, never recognition accuracy. The multi-face test
patches the dev detector in-process so one generated image yields several faces.
Run with SENTRIFACE_BROWSER_SMOKE=1 (optionally SENTRIFACE_QA_CHROMIUM=<browser path>).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from test_browser_smoke import PASSWORD, PASSWORD_NOTICE, TOAST, TOAST_KEY, _clear_toasts, _edit_staged_face, _field, _image, _location, _password_notice, _revisit_event, _shot, _sign_up, _watch_for_window_block, expect, served_app

pytestmark = pytest.mark.skipif(
    not os.environ.get("SENTRIFACE_BROWSER_SMOKE"),
    reason="Opt-in browser regression test; set SENTRIFACE_BROWSER_SMOKE=1",
)

STRIP = 240


class _App:
    def __init__(self, browser, base, tmp, server):
        self.browser, self.base, self.tmp = browser, base, tmp
        self.server = server

    def page(self, **context_options):
        context = self.browser.new_context(viewport={"width": 1440, "height": 1000}, **context_options)
        context.set_default_timeout(15000)
        page = context.new_page()
        page.goto(self.base)
        return page


@pytest.fixture
def app(tmp_path):
    from playwright.sync_api import sync_playwright
    from sentriface.api_server import create_server

    server = create_server(port=0, data_dir=tmp_path / "data", runtime="dev")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM") or None)
            try:
                yield _App(browser, f"http://127.0.0.1:{server.server_port}/", tmp_path, server)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=10)


@pytest.fixture
def multi_face(monkeypatch):
    from sentriface.components import dev_components
    from sentriface.components.dev_components import _image_size
    from sentriface.models import DetectedFace, FaceBox

    def detect(self, image_path: Path):
        width, height = _image_size(image_path, self.storage_key)
        return [
            DetectedFace(box=FaceBox(x=i * STRIP, y=0, width=STRIP, height=height, confidence=1.0), quality_score=1.0, crop_path=None)
            for i in range(width // STRIP)
        ]

    monkeypatch.setattr(dev_components.WholeImageFaceDetector, "detect", detect)


def _wide_image(path: Path, faces: int, seed: int) -> Path:
    import cv2
    import numpy as np

    rng = np.random.default_rng(seed)
    image = rng.integers(0, 255, size=(STRIP, STRIP * faces, 3), dtype=np.uint8)
    cv2.imwrite(str(path), image)
    return path


def _api(page, path):
    return page.evaluate(
        """async (path) => {
            const token = document.querySelector('meta[name="sentriface-session-token"]').content;
            const response = await fetch(path, {headers: {"X-SentriFace-Session": token}});
            return {status: response.status, body: await response.json().catch(() => null)};
        }""",
        path,
    )


def _persons(page):
    body = _api(page, "/api/persons")["body"]
    return body if isinstance(body, list) else body.get("persons", body.get("items", []))


def _tab(page, name):
    page.get_by_role("navigation", name="Main navigation").get_by_role("button", name=name, exact=True).click()


def _sign_in(page, username, password):
    page.get_by_role("textbox", name="Account name").fill(username)
    page.get_by_role("textbox", name="Password").fill(password)
    # A locked session reopens with Unlock (r4 locked gate); a new sign-in uses Sign in.
    page.get_by_role("button", name=re.compile("^(Sign in|Unlock)$")).click()


def _choose_own_password(page, password=PASSWORD + "-own"):
    page.get_by_role("heading", name="Choose a new password").wait_for()
    _field(page, "New password").fill(password)
    _field(page, "Confirm new password").fill(password)
    page.get_by_role("button", name="Save and continue", exact=True).click()


def _sign_out(page):
    page.get_by_role("button", name=re.compile("account menu", re.I)).click()
    page.get_by_role("menuitem", name="Sign out").click()
    page.get_by_role("button", name="Sign in", exact=True).wait_for()


def _event_details(page, dialog, occasion, location):
    _field(dialog, "Event / occasion").fill(occasion)
    _location(page, dialog, location)
    dialog.get_by_role("button", name="Confirm Event").click()
    dialog.wait_for(state="hidden")


def _check_photo(page, path, occasion="Regression event", location="Pune"):
    _tab(page, "Check a photo")
    page.locator("input[type=file]").first.set_input_files(str(path))
    page.get_by_role("button", name="Save as an Event…").click()
    dialog = page.get_by_role("region", name="Event details")
    dialog.wait_for()
    _event_details(page, dialog, occasion, location)


def _new_person_form(page, name):
    page.get_by_role("button", name="Create new person").click()
    _confirm_new_person(page, name)


@pytest.mark.parametrize("form", ["recognize", "queue"])
def test_unfinished_form_survives_restriction_and_profile_replacement(app, form, monkeypatch, request):
    from test_p14_licensing import NOW, _authority, _claims, _token
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    signer = Ed25519PrivateKey.generate()
    authority = _authority(signer)
    app.server.license = authority

    def activate(profile):
        assert authority.activate(_token(signer, _claims(profile=profile))).licensed

    activate("defence")
    if form == "queue":
        request.getfixturevalue("multi_face")
        page = _skip_review(app, monkeypatch, faces=2, occasion="Unfinished form")
    else:
        page = app.page()
        _sign_up(page)
        _check_photo(page, _image(app.tmp / "unfinished.png", 37))
    page.get_by_role("button", name="Create new person").click()
    _field(page, "Rank").fill("Draft analyst")
    _field(page, "Country").click()
    page.get_by_role("option", name="India", exact=True).click()
    _field(page, "Name").fill("Synthetic incomplete")

    # Drive the server clock past the evaluation deadline, then refresh status.
    assert authority.activate(_token(signer, _claims(license_type="evaluation", expires_at="2026-08-16T13:00:00Z"))).licensed
    authority.clock = lambda: NOW + timedelta(hours=2)
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    expect(page.get_by_role("navigation", name="Main navigation").get_by_role("button", name="Check a photo")).to_have_count(0)
    expect(_field(page, "Rank")).to_have_count(0)
    assert _api(page, "/api/persons")["status"] == 402
    page.reload()

    activate("civilian")
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    _tab(page, "Review photos" if form == "queue" else "Check a photo")
    expect(_field(page, "Name")).to_have_value("Synthetic incomplete")
    expect(_field(page, "Rank")).to_have_count(0)
    _field(page, "Name").fill("Edited under Civilian")
    page.reload()
    expect(_field(page, "Name")).to_have_value("Edited under Civilian")

    activate("defence")
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    expect(_field(page, "Rank")).to_have_value("Draft analyst")
    expect(_field(page, "Country")).to_have_value("India")
    expect(_field(page, "Name")).to_have_value("Edited under Civilian")
    stored = page.evaluate("(key) => localStorage.getItem(key)", f"sentriface.{form}.followup")
    assert "Draft analyst" not in stored and "India" not in stored


def _confirm_new_person(page, name):
    _field(page, "Rank").fill("Rgr")
    _field(page, "Name").fill(name)
    country = _field(page, "Country")
    country.click()
    country.press_sequentially("India")
    page.get_by_role("option", name="India", exact=True).click()
    _field(page, "Tag").click()
    page.get_by_role("option").first.click()
    page.get_by_role("button", name="Confirm", exact=True).click()


def _settings(page, section):
    _tab(page, "Settings")
    page.get_by_role("button", name=section).first.click()


@pytest.mark.parametrize("use_existing", [True, False])
def test_proof_only_duplicate_dialog_takes_focus_over_new_person(app, monkeypatch, use_existing):
    import cv2
    import numpy as np

    page = app.page()
    _sign_up(page)
    vector = (1.0,) + (0.0,) * (app.server.config.embedding_dim - 1)
    monkeypatch.setattr(app.server.engine.embedder, "encode", lambda *_: vector)
    proof = app.tmp / "proof.png"
    assert cv2.imwrite(str(proof), np.full((240, 240, 3), 10, dtype=np.uint8))
    _check_photo(page, proof, occasion="Proof seed")
    page.get_by_role("button", name="Create new person").click()
    page.get_by_role("dialog", name="Use this low-quality face?").get_by_role("button", name="Keep as proof only").click()
    _confirm_new_person(page, "Proof Subject")
    page.get_by_role("button", name="Review decisions").click()
    page.get_by_role("button", name="Complete Review").click()
    receipt = page.get_by_role("heading", name="Review finished and saved")
    expect(receipt).to_be_visible()
    page.get_by_role("button", name="Check another photo").click()

    _check_photo(page, _image(app.tmp / "possible-duplicate.png", 50), occasion="Proof resolution", location="Qualification site")
    _new_person_form(page, "New Subject")
    duplicate = page.get_by_role("dialog", name="Possible existing profile")
    expect(duplicate).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.keyboard.press("Escape")
    expect(duplicate).to_be_hidden()
    form = page.get_by_role("dialog", name="New person")
    expect(form.get_by_role("textbox", name="Name")).to_have_value("New Subject")
    form.get_by_role("button", name="Confirm", exact=True).click()
    if use_existing:
        duplicate.get_by_role("button", name="Use existing Proof Subject").click()
        # Issue #122 A11: the existing-person sighting is recorded inline, not in a dialog.
        expect(page.get_by_role("dialog")).to_have_count(0)
        page.get_by_role("form", name="Sighting of Proof Subject").get_by_role("button", name="Done").click()
    else:
        duplicate.get_by_role("button", name="Create new Person anyway").click()
    expect(duplicate).to_be_hidden()
    page.get_by_role("button", name="Review decisions").click()
    page.get_by_role("button", name="Complete Review").click()
    expect(receipt).to_be_visible()
    names = {person["name"] for person in _persons(page)}
    assert names == ({"Proof Subject"} if use_existing else {"Proof Subject", "New Subject"})


def _add_account(page, username, *roles):
    _settings(page, "User accounts")
    page.get_by_role("button", name="New account").click()
    dialog = page.get_by_role("dialog", name="New account")
    _field(dialog, "Sign-in name").fill(username)
    _field(dialog, "Full name").fill(username.title())
    dialog.get_by_label(re.compile("password", re.I)).and_(dialog.locator("input")).first.fill(PASSWORD)
    choices = dialog.get_by_role("group", name="Roles")
    for role in ("Viewer", "Operator", "Custodian", "Technician", "Administrator"):
        checkbox = choices.get_by_role("checkbox", name=role, exact=True)
        if (role in roles) != checkbox.is_checked():
            checkbox.click()
    dialog.get_by_role("button", name="Create account").click()
    expect(page.get_by_text(re.compile("^Account created for"))).to_be_visible()
    dialog.wait_for(state="hidden")


def test_batch_file_dates_are_hints_and_expire_after_reload(app):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    photos = []
    for day in (3, 8):
        path = _image(app.tmp / f"file-{day}.png", day)
        modified = datetime(2020, 5, day, 12).timestamp()
        os.utime(path, (modified, modified))
        photos.append(path)
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(photos)
    expect(page.get_by_text("Different file modification dates", exact=False)).to_be_visible()
    expect(page.get_by_text("File modified on 2020-05-03.", exact=False)).to_be_visible()
    expect(page.get_by_text("File modified on 2020-05-08.", exact=False)).to_be_visible()
    page.reload()
    expect(page.get_by_text("File modification date unavailable.", exact=True).first).to_be_visible()
    page.get_by_role("button", name="Confirm Event grouping").click()
    dialog = page.get_by_role("region", name="Event details")
    expect(_field(dialog, "Date")).to_have_value(date.today().isoformat())
    expect(dialog.get_by_text("File modification date unavailable.")).to_be_visible()


def test_clicking_a_face_in_a_shared_queue_group_stages_only_that_face(app, multi_face, monkeypatch):
    from sentriface.components.dev_components import HashFaceEmbedder

    # Keep both detections in one proposed group so selecting a different member matters.
    monkeypatch.setattr(HashFaceEmbedder, "encode", lambda self, *_: (1.0,) + (0.0,) * (self.dimensions - 1))
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    path = _wide_image(app.tmp / "same-group.png", 2, 704)
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(path))
    page.get_by_role("button", name="Confirm Event grouping").click()
    _event_details(page, page.get_by_role("region", name="Event details"), "Group selection", "Reception")
    page.get_by_text("1 of 2 group faces selected").click()
    page.get_by_role("button", name="Select all", exact=True).click()
    expect(page.get_by_text("2 of 2 group faces selected")).to_be_visible()
    page.get_by_role("button", name="Photo 1, face 2 · Undecided", exact=True).click()
    expect(page.get_by_text("1 of 2 group faces selected")).to_be_visible()
    second = page.get_by_role("button", name="Photo 1, face 2 · Undecided", exact=True)
    second.press("ArrowLeft")
    expect(page.get_by_role("button", name="Photo 1, face 1 · Undecided")).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("ArrowRight")
    expect(second).to_have_attribute("aria-pressed", "true")
    second.press("n")
    with page.expect_response(lambda r: r.url.endswith("/api/queue-encounter-decision")) as saved:
        _confirm_new_person(page, "Second face")
    assert saved.value.ok
    review = saved.value.json()["review"]
    left, right = sorted(review["faces"], key=lambda face: face["box"]["x"])
    assert left["decision"] is None
    assert right["new_person_name"] == "Second face"
    assert saved.value.request.post_data_json["face_ids"] == [right["face_id"]]
    expect(page.get_by_role("button", name="Photo 1, face 2 · Second face", exact=True)).to_be_visible()


def test_profile_inspect_sheet_keeps_r4_proportions_and_keyboard_return(app):
    """Issue #122 A10: r4 .insp-grid proportions on desktop, short and compact windows."""
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Inspect Alpha", "Inspect occasion", 41)
    _tab(page, "Check a photo")
    page.locator("input[type=file]").first.set_input_files(str(_image(app.tmp / "inspect-probe.png", 42)))
    expect(page.get_by_role("region", name="Recognition results")).to_be_visible()
    measure = """grid => {
        const box = element => element.getBoundingClientRect();
        const face = box(grid.querySelector('.review-inspect-face > :first-child'));
        const stage = grid.querySelector('.review-inspect-photo > :first-child');
        const content = grid.closest('.mantine-Modal-content');
        return {columns: getComputedStyle(grid).gridTemplateColumns.split(' ').length,
                face: [Math.round(face.width), Math.round(face.height)],
                stage: stage ? Math.round(box(stage).height) : 0,
                scrolls: content.scrollHeight > content.clientHeight + 1};
    }"""
    for width, height, columns, face_width, stage in [(1440, 900, 3, 150, 340), (1280, 640, 3, 130, 250), (390, 844, 2, 110, 215)]:
        page.set_viewport_size({"width": width, "height": height})
        opener = page.get_by_role("button", name="Browse People…")
        opener.click()
        picker = page.get_by_role("dialog", name="Browse People")
        inspect = picker.get_by_role("button", name="Inspect Inspect Alpha")
        inspect.click()
        sheet = page.get_by_role("dialog", name="Inspect Alpha")
        expect(sheet.get_by_role("button", name="Back to People")).to_be_focused()
        expect(sheet.get_by_text("Face being decided", exact=True)).to_be_visible()
        expect(sheet.get_by_text(re.compile(r"^Photo 1 of 1"))).to_be_visible()
        geometry = sheet.locator(".review-profile-inspect").evaluate(measure)
        assert geometry["columns"] == columns, geometry
        assert geometry["face"][0] == face_width and abs(geometry["face"][1] - face_width * 1.25) <= 2, geometry
        assert geometry["stage"] == stage and not geometry["scrolls"], geometry
        page.keyboard.press("Escape")
        expect(inspect).to_be_focused()
        page.keyboard.press("Escape")
        expect(picker).to_be_hidden()
        expect(opener).to_be_focused()


def test_multi_face_review_persists_only_after_every_face_is_decided(app, multi_face):
    page = app.page()
    _sign_up(page)
    _check_photo(page, _wide_image(app.tmp / "three.png", 3, 7), occasion="Multi-face check")
    expect(page.get_by_text("3 faces detected")).to_be_visible()
    first = page.get_by_role("button", name=re.compile("^Face 1 ·"))
    first.press("b")
    picker = page.get_by_role("dialog", name="Browse People")
    picker.get_by_role("textbox").fill("nbs")
    expect(picker.get_by_role("textbox")).to_have_value("nbs")
    page.keyboard.press("Escape")
    first.press("n")
    _confirm_new_person(page, "Multi Alpha")
    complete = page.get_by_role("button", name="Review decisions")
    expect(complete).to_be_disabled()
    assert _persons(page) == []

    page.get_by_role("button", name=re.compile(r"^Face 2 ·")).click()
    page.get_by_role("button", name="Discard Face").click()
    _watch_for_window_block(page)
    page.reload()
    page.get_by_role("button", name=re.compile(r"^Face 3 ·")).wait_for()
    assert page.evaluate("window.__sawAnotherWindow") is False
    expect(page.get_by_role("button", name="Review decisions")).to_be_disabled()
    assert _persons(page) == []

    page.get_by_role("button", name=re.compile(r"^Face 3 ·")).click()
    page.get_by_role("button", name="Discard Face").click()
    page.get_by_role("button", name="Review decisions").click()
    expect(page.get_by_text("1 accepted · 2 excluded")).to_be_visible()
    assert _persons(page) == []
    page.get_by_role("button", name="Complete Review").click()
    expect(page.get_by_text("Review completed")).to_be_visible()
    assert [p.get("display_name") or p.get("name") for p in _persons(page)] == ["Multi Alpha"]
    _tab(page, "Events")
    expect(page.get_by_role("main", name="Events").get_by_role("button", name=re.compile("^Multi-face check"))).to_be_visible()


def test_check_photo_can_sort_faces_by_quality(app, multi_face, monkeypatch):
    from dataclasses import replace
    from sentriface.components.quality import FaceQualityEvaluator

    evaluate = FaceQualityEvaluator.evaluate

    def with_distinct_scores(self, image, face):
        return replace(evaluate(self, image, face), score=(0.8, 1.0, 0.9)[face.box.x // STRIP])

    monkeypatch.setattr(FaceQualityEvaluator, "evaluate", with_distinct_scores)
    page = app.page()
    _sign_up(page)
    page.locator("input[type=file]").first.set_input_files(_wide_image(app.tmp / "quality.png", 3, 18))
    faces = page.locator("[data-review-face]")
    expect(faces).to_have_text(["1", "2", "3"])
    page.get_by_text("Face quality and detection", exact=True).click()
    page.get_by_role("combobox", name="Sort detected faces").click()
    page.get_by_role("option", name="Quality", exact=True).click()
    expect(faces).to_have_text(["2", "3", "1"])
    expect(faces.nth(2)).to_have_attribute("aria-pressed", "true")


def test_cancel_check_drops_late_result_and_releases_its_staging(app, multi_face):
    page = app.page()
    _sign_up(page)
    _tab(page, "Check a photo")
    held = []
    page.route("**/api/recognize", lambda route: held.append(route), times=1)
    with page.expect_request(lambda request: request.url.endswith("/api/recognize")):
        page.locator("input[type=file]").first.set_input_files(_wide_image(app.tmp / "slow.png", 2, 51))
    panel = page.get_by_role("dialog", name="Checking the photo")
    expect(panel.get_by_role("status")).to_contain_text("comparing")
    panel.get_by_role("button", name="Cancel", exact=True).click()
    expect(page.get_by_role("button", name="Choose a photo…")).to_be_visible()
    route, = held
    response = route.fetch()
    review_id = response.json()["review_id"]
    with page.expect_response(lambda reply: reply.url.endswith("/api/upload-file-discard")):
        route.fulfill(response=response)
    assert app.server.engine.store.get_encounter_review(review_id)["status"] == "CANCELLED"
    expect(page.get_by_role("region", name="Recognition results")).to_be_hidden()
    assert _persons(page) == []


@pytest.mark.parametrize(("choice", "state"), [("Keep as proof only", "PROOF_ONLY"), ("Also use for recognition", "POOR_ACCEPTED")])
def test_check_low_quality_photo_retains_operator_choice(app, choice, state):
    import cv2
    import numpy as np

    page = app.page()
    _sign_up(page)
    path = app.tmp / "dim-photo.png"
    assert cv2.imwrite(str(path), np.full((240, 240, 3), 10, dtype=np.uint8))
    _check_photo(page, path, occasion="Low light")
    page.get_by_role("button", name="Create new person").click()
    warning = page.get_by_role("dialog", name="Use this low-quality face?")
    warning.get_by_role("button", name=choice).click()
    _confirm_new_person(page, "Quality example")
    assert _persons(page) == []
    page.get_by_role("button", name="Review decisions").click()
    page.get_by_role("button", name="Complete Review").click()
    expect(page.get_by_role("heading", name="Review finished and saved")).to_be_visible()
    with app.server.engine.store._connect() as conn:
        assert [tuple(row) for row in conn.execute(
            "SELECT recognition_state, individual_count FROM embeddings JOIN recognition_details USING (embedding_id)"
        )] == [(state, 1)]


def test_change_password_rejects_bad_input_and_revokes_old_password(app):
    page = app.page()
    _sign_up(page)
    page.get_by_role("button", name=re.compile("account menu", re.I)).click()
    page.get_by_role("menuitem", name="Change password").click()
    dialog = page.get_by_role("dialog", name="Change password")
    fields = dialog.locator("input[type=password]")
    new = "Changed-password-456"
    fields.nth(0).fill("Wrong-current-000")
    fields.nth(1).fill(new)
    fields.nth(2).fill(new + "x")
    expect(dialog.get_by_text("Passwords do not match")).to_be_visible()
    save = dialog.get_by_role("button", name="Change password")
    expect(save).to_be_disabled()
    fields.nth(2).fill(new)
    save.click()
    expect(dialog.get_by_role("alert")).to_have_text("Current password is incorrect")
    expect(dialog.get_by_role("alert")).to_be_visible()
    expect(dialog).to_be_visible()
    fields.nth(0).fill(PASSWORD)
    save.click()
    expect(page.get_by_text("Password changed. Sign in again.")).to_be_visible()
    page.get_by_role("button", name="Sign in", exact=True).wait_for()
    _sign_in(page, "smoke-owner", PASSWORD)
    expect(page.get_by_text("Username or password is incorrect")).to_be_visible()
    _sign_in(page, "smoke-owner", new)
    page.get_by_role("navigation", name="Main navigation").get_by_role("button", name="Check a photo", exact=True).wait_for()


def test_roles_limit_navigation_and_disabled_accounts_cannot_sign_in(app, multi_face):
    admin = app.page()
    _sign_up(admin)
    _add_account(admin, "reg-viewer", "Viewer")
    _add_account(admin, "reg-technician", "Technician")

    expect(admin.get_by_role("row").filter(has_text="reg-viewer").get_by_text("Must choose a password")).to_be_visible()
    expect(admin.get_by_role("row").filter(has_text="reg-viewer").get_by_role("cell", name="Never")).to_be_visible()
    expect(admin.get_by_role("heading", name="What each role can do")).to_be_visible()

    # One sign-in at a time: each account signs in after the previous one.
    viewer = app.page(permissions=["clipboard-read", "clipboard-write"])
    _sign_in(viewer, "reg-viewer", PASSWORD)
    _choose_own_password(viewer)
    viewer.get_by_role("navigation", name="Main navigation").get_by_role("button", name="Check a photo", exact=True).wait_for()
    nav = viewer.get_by_role("navigation", name="Main navigation")
    assert nav.locator(".shell-destination").all_inner_texts() == ["Check a photo", "People", "Events", "World", "Settings"]
    _settings(viewer, "General")
    assert viewer.get_by_role("navigation", name="Settings sections").get_by_role("button").all_inner_texts() == ["General", "About & support"]
    viewer.get_by_role("button", name="About & support").click()
    contact = viewer.get_by_role("link", name="support@sentriface.in", exact=True)
    expect(contact).to_have_attribute("href", "mailto:support@sentriface.in")
    viewer.get_by_role("button", name="Copy email").click()
    expect(viewer.get_by_role("button", name="Email copied")).to_be_visible()
    assert viewer.evaluate("navigator.clipboard.readText()") == "support@sentriface.in"
    expect(viewer.get_by_role("button", name="Copy report")).to_have_count(0)
    _tab(viewer, "Check a photo")
    expect(nav.get_by_role("button", name=re.compile(r"^Removed faces"))).to_have_count(0)
    assert _api(viewer, "/api/backups")["status"] == 403
    viewer.locator("input[type=file]").first.set_input_files(str(_wide_image(app.tmp / "viewer.png", 2, 818)))
    expect(viewer.get_by_role("region", name="Recognition results")).to_be_visible()
    expect(viewer.get_by_role("region", name="Event details")).to_be_hidden()
    expect(viewer.get_by_role("button", name="Save as an Event…")).to_have_count(0)
    assert _api(viewer, "/api/queue-sessions?view=count")["status"] == 403
    viewer.get_by_role("button", name="Browse People…").click()
    browse = viewer.get_by_role("dialog", name="Browse People")
    expect(browse.get_by_placeholder("Search people by name or ID")).to_be_visible()
    expect(browse.get_by_role("button", name="New person")).to_have_count(0)
    viewer.keyboard.press("Escape")
    viewer.get_by_role("button", name="Face 2", exact=True).click()
    expect(viewer.get_by_text("Face 2 of 2")).to_be_visible()
    viewer.get_by_text("Face quality and detection", exact=True).click()
    sort = viewer.get_by_role("combobox", name="Sort detected faces")
    sort.click()
    viewer.get_by_role("option", name="Detection", exact=True).click()
    expect(sort).to_have_value("Detection")
    viewer.get_by_role("button", name="Check another photo").click()
    assert _persons(viewer) == []
    assert app.server.engine.query_encounters()["events"] == []
    with app.server.engine.store._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM recognition_details").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM photo_reviews").fetchone()[0] == 0

    profile = app.server.engine.store.create_person("Outside suggestions")
    viewer.reload()
    viewer.locator("input[type=file]").first.set_input_files(str(_wide_image(app.tmp / "viewer-again.png", 2, 819)))
    viewer.get_by_role("button", name="Browse People…").click()
    browse.get_by_text("No Biometric Profiles", exact=True).click()
    browse.get_by_role("button", name=re.compile("Outside suggestions")).click()
    expect(viewer.get_by_role("dialog", name="Outside suggestions").get_by_text("No photos on file")).to_be_visible()
    viewer.get_by_role("button", name="Open full profile").click()
    expect(viewer.get_by_role("main", name="People")).to_be_visible()
    _tab(viewer, "Check a photo")
    expect(viewer.get_by_role("button", name="Browse People…")).to_be_visible()
    assert len(_persons(viewer)) == 1
    assert app.server.engine.store.get_person(profile.person_id).biometric_status == "NO_FACE"
    assert app.server.engine.query_encounters()["events"] == []

    technician = app.page()
    _sign_in(technician, "reg-technician", PASSWORD)
    _choose_own_password(technician)
    technician.get_by_role("navigation", name="Main navigation").get_by_role("button", name="Settings", exact=True).wait_for()
    assert "Review photos" not in technician.get_by_role("navigation", name="Main navigation").get_by_role("button").all_inner_texts()
    _settings(technician, "Backups & restore")
    expect(technician.get_by_role("button", name=re.compile("^Import")).first).to_be_disabled()
    assert _api(technician, "/api/backups")["status"] == 200
    assert _api(technician, "/api/queue-sessions?view=count")["status"] == 403

    admin.reload()
    _sign_in(admin, "smoke-owner", PASSWORD)
    _settings(admin, "User accounts")
    expect(admin.get_by_role("row").filter(has_text="reg-technician").get_by_role("cell", name="Never")).to_have_count(0)
    expect(admin.get_by_role("row").filter(has_text="reg-technician").get_by_text("Must choose a password")).to_have_count(0)
    admin.get_by_role("row").filter(has_text="reg-technician").get_by_role("button", name=re.compile("^Actions for")).click()
    admin.get_by_role("menuitem", name="Turn off account…").click()
    dialog = admin.get_by_role("dialog", name=re.compile("Turn off"))
    dialog.get_by_role("button", name="Turn off").click()
    expect(admin.get_by_role("row").filter(has_text="reg-technician").get_by_text("Turned off", exact=True)).to_be_visible()
    assert _api(technician, "/api/persons")["status"] == 401
    signin = app.page()
    _sign_in(signin, "reg-technician", PASSWORD + "-own")
    expect(signin.get_by_text("This account is disabled")).to_be_visible()



def test_combined_operator_technician_can_review_and_back_up_without_owner_controls(app):
    owner = app.page()
    _sign_up(owner)
    _settings(owner, "User accounts")
    _add_account(owner, "combined-ui", "Operator", "Technician")
    expect(owner.get_by_role("row").filter(has_text="combined-ui").get_by_role("cell", name="Operator and Technician")).to_be_visible()

    combined = app.page()
    _sign_in(combined, "combined-ui", PASSWORD)
    _choose_own_password(combined)
    nav = combined.get_by_role("navigation", name="Main navigation")
    expect(nav.get_by_role("button", name="Review photos")).to_be_visible()
    _settings(combined, "Backups & restore")
    expect(combined.get_by_role("button", name="Create Backup")).to_be_enabled()
    expect(combined.get_by_role("button", name="Import backup…", exact=True)).to_be_disabled()
    _settings(combined, "System details")
    expect(combined.get_by_role("button", name="Change safety-copy folder")).to_have_count(0)
    settings = combined.get_by_role("navigation", name="Settings sections")
    expect(settings.get_by_role("button", name="User accounts")).to_have_count(0)
    assert _api(combined, "/api/backups")["status"] == 200
    assert _api(combined, "/api/queue-sessions?view=count")["status"] == 200
    assert _api(combined, "/api/recovery/destinations")["status"] == 403
    assert _api(combined, "/api/users")["status"] == 403

def _enroll_from_photo(page, tmp, name, occasion, seed, *, location=None):
    _check_photo(page, _image(tmp / f"{seed}.png", seed), occasion=occasion, location=location or f"Site {seed}")
    _new_person_form(page, name)
    page.get_by_role("button", name="Review decisions").click()
    page.get_by_role("button", name="Complete Review").click()
    expect(page.get_by_text("Review completed")).to_be_visible()


def _open_event(page, occasion):
    _tab(page, "Events")
    events = page.get_by_role("main", name="Events")
    if not events.get_by_role("heading", name=occasion, exact=True).is_visible():
        back = events.get_by_role("button", name="Back to Events", exact=True)
        if back.is_visible():
            back.click()
        events.get_by_role("button", name=re.compile("^" + re.escape(occasion))).click()
    page.get_by_role("button", name="Correct", exact=True).wait_for()


def test_events_are_usable_while_the_people_collection_is_unavailable(app):
    store = app.server.engine.store
    person = store.create_person("Fixture 01")
    entry = store.create_observation("fixture-event", context={"occasion": "Fixture Event"},
                                     participant_ids=[person.person_id])
    store._finalize_observation_without_graph_evidence(entry.observation_id, "fixture-finalized")
    page = app.page()
    _sign_up(page)
    requests = []
    people_route = re.compile(r"/api/persons$")
    page.route(people_route, lambda route: requests.append(route))
    with page.expect_request(people_route):
        _tab(page, "Events")

    library = page.locator(".events-library")
    event = library.get_by_role("button", name=re.compile("^Fixture Event"))
    expect(event).to_be_visible()
    expect(library.locator(".events-result-count")).to_have_text("1 Events")
    _shot(page, "127-events-page-while-people-loads")
    event.press("Enter")
    expect(page.get_by_role("main", name="Events").get_by_role("heading", name="Fixture Event")).to_be_visible()
    expect(page.get_by_role("button", name="Correct", exact=True)).to_be_disabled()
    page.get_by_role("button", name="Back to Events", exact=True).click()
    expect(event).to_be_focused()
    library.get_by_role("button", name="Filters").click()
    participant = library.get_by_label("Participant", exact=True)
    expect(participant).to_be_disabled()

    requests[0].fulfill(status=503, json={"error": "Fixture collection failure"})
    expect(page.get_by_text("SentriFace is not responding", exact=True)).to_be_visible()
    expect(event).to_be_visible()
    page.unroute(people_route)
    page.get_by_role("button", name="Retry", exact=True).click()
    expect(participant).to_be_enabled()
    participant.fill(person.name)
    page.get_by_role("option", name=person.name, exact=True).click()
    expect(library.get_by_role("button", name="Remove Participant filter")).to_be_visible()
    expect(event).to_be_visible()


def test_older_people_collection_cannot_overwrite_new_preferences(app):
    app.server.engine.store.create_person("Fixture favorite")
    page = app.page()
    _sign_up(page)
    _tab(page, "People")
    add_favorite = page.get_by_role("button", name="Add favorite", exact=True)
    expect(add_favorite).to_be_visible()
    old_payload = _api(page, "/api/persons")["body"]
    pending = []
    people_route = re.compile(r"/api/persons$")

    def hold_first(route):
        if pending:
            route.continue_()
        else:
            pending.append(route)

    page.route(people_route, hold_first)
    with page.expect_request(people_route):
        page.get_by_role("button", name=re.compile(r"^Bin\b")).click()
    _tab(page, "People")
    add_favorite.click()
    remove_favorite = page.get_by_role("button", name="Remove favorite", exact=True)
    expect(remove_favorite).to_be_visible()
    with page.expect_response(people_route):
        pending[0].fulfill(status=200, json=old_payload)
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    expect(remove_favorite).to_be_visible()
    expect(page.get_by_role("button", name=re.compile(r"^Favorites\s+1$"))).to_be_visible()


def test_events_search_ignores_superseded_failure_and_preserves_loading(app):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Search Alpha", "Alpha occasion", 37)
    _enroll_from_photo(page, app.tmp, "Search Bravo", "Bravo occasion", 38)
    _tab(page, "Events")
    library = page.locator(".events-library")
    search = library.get_by_role("textbox", name="Search Events")
    expect(library.get_by_role("button", name="Search Events")).to_have_count(0)
    alpha = library.get_by_role("button", name=re.compile("^Alpha occasion"))
    bravo = library.get_by_role("button", name=re.compile("^Bravo occasion"))
    expect(alpha).to_be_visible()
    expect(bravo).to_be_visible()
    library.get_by_role("button", name="Filters").click()
    library.get_by_label("Participant", exact=True).fill("Search Alpha")
    # Choosing a filter applies it at once, as in r4.
    page.get_by_role("option", name="Search Alpha", exact=True).click()
    remove = library.get_by_role("button", name="Remove Participant filter")
    expect(remove).to_be_visible()
    expect(bravo).to_have_count(0)
    expect(library.get_by_text("1 of 2 Events", exact=True)).to_be_visible()

    pending = []
    request = re.compile(r"/api/encounters\?.*events_mode=1")
    page.route(request, lambda route: pending.append(route))
    search.fill("No such occasion")
    with page.expect_request(request):
        search.press("Enter")
    expect(library).to_have_attribute("aria-busy", "true")
    with page.expect_request(request):
        remove.click()
    expect(library).to_have_attribute("aria-busy", "true")
    # A failed superseded response must not clear the newest search's loading
    # feedback or announce an error while its real response is still pending.
    with page.expect_response(pending[0].request.url):
        pending[0].fulfill(status=503, json={"error": "Superseded search failed"})
    expect(library).to_have_attribute("aria-busy", "true")
    expect(library.get_by_role("alert")).to_have_count(0)
    expect(alpha).to_be_visible()
    pending[1].continue_()
    expect(library).to_have_attribute("aria-busy", "false")
    expect(library.get_by_role("alert")).to_have_count(0)
    expect(page.get_by_text("Superseded search failed", exact=True)).to_have_count(0)
    expect(library.locator(".events-result-count")).to_have_text("2 Events")
    expect(bravo).to_be_visible()
    alpha.click()
    page.get_by_role("button", name="Back to Events", exact=True).click()
    expect(alpha).to_be_focused()


def test_event_viewer_zoom_doubles_fitted_photograph_and_restores_thumbnail(app):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Viewer Person", "Viewer occasion", 35)
    _open_event(page, "Viewer occasion")
    trigger = page.get_by_role("button", name="Open photo 1", exact=True)
    trigger.click()
    viewer = page.get_by_role("dialog", name="Event photograph viewer")
    photo = viewer.get_by_role("img", name="Original Event photograph")
    viewer.locator(".event-image-frame[style*='width']").wait_for()
    fit = photo.bounding_box()
    viewer.get_by_role("button", name="Zoom in").click()
    zoom = photo.bounding_box()
    assert zoom["width"] == pytest.approx(fit["width"] * 2, abs=1)
    assert zoom["height"] == pytest.approx(fit["height"] * 2, abs=1)
    assert zoom["x"] >= 0
    network = page.context.new_cdp_session(page)
    network.send("Network.enable")
    network.send("Network.setCacheDisabled", {"cacheDisabled": True})
    network.send("Network.emulateNetworkConditions", {
        "offline": False, "latency": 240, "downloadThroughput": -1, "uploadThroughput": -1,
    })
    for person in (viewer.get_by_role("button", name="Viewer Person", exact=True),
                   viewer.get_by_role("button", name="Viewer Person · Confirmed attendance")):
        person.press("Enter")
        expect(page.get_by_role("heading", name="Viewer Person", level=2)).to_be_visible()
        expect(page.locator(".event-viewer-stage")).to_have_count(0)
        page.get_by_role("button", name="Back to Events").click()
        expect(person).to_be_focused()
        expect(viewer.get_by_role("button", name="Fit photograph")).to_be_visible()
    page.keyboard.press("Escape")
    expect(trigger).to_be_focused()


def _rendered_contrast(element, foreground="color", against_parent=False):
    return element.evaluate(
        """(node, {foreground, againstParent}) => {
            const rgb = value => value.match(/[\\d.]+/g).map(Number);
            const luminance = ([r, g, b]) => [r, g, b].map(value => value / 255)
                .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
                .reduce((sum, value, index) => sum + value * [0.2126, 0.7152, 0.0722][index], 0);
            const fg = getComputedStyle(node).getPropertyValue(foreground);
            for (let surface = againstParent ? node.parentElement : node; surface; surface = surface.parentElement) {
                const bg = getComputedStyle(surface).backgroundColor;
                const background = rgb(bg);
                if (background[3] === 0) continue;
                if (background.length !== 3 || rgb(fg).length !== 3) {
                    throw new Error(`Expected opaque colors, got ${fg} on ${bg}`);
                }
                const levels = [luminance(rgb(fg)), luminance(background)];
                return {fg, bg, ratio: (Math.max(...levels) + 0.05) / (Math.min(...levels) + 0.05)};
            }
            throw new Error("Element has no opaque background");
        }""",
        {"foreground": foreground, "againstParent": against_parent},
    )


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_event_viewer_chrome_contrast(app, theme):
    from sentriface.api_server import _save_upload_bytes
    from sentriface.models import DetectedFace, FaceBox, MatchDecision, PendingAddition, QualityReport, QualityStatus

    def admit_photo(filename, seed):
        config = app.server.config
        image = _image(app.tmp / filename, seed)
        return _save_upload_bytes(config.data_dir, filename, image.read_bytes(), storage_key=config.storage_key)

    store = app.server.engine.store
    occasion = "Viewer contrast"
    person = store.create_person("Viewer Person")
    path = admit_photo("viewer-first.png", 35)
    face_id = "viewer-face"
    store.save_pending_addition(PendingAddition(
        pending_id=face_id, source_image=str(path), face=DetectedFace(FaceBox(56, 72, 120, 112, .9), .9),
        vector=tuple(float(i == 0) for i in range(app.server.config.embedding_dim)),
        matches=[], decision=MatchDecision.UNKNOWN, quality=QualityReport(QualityStatus.GOOD, .9)))
    store.create_photo_review("viewer-first", path.name, [{
        "face_id": face_id, "staged_face_type": "PENDING_ADDITION", "staged_face_id": face_id,
    }], media_path=str(path), source="check-photo")
    store.set_photo_review_face_decision(
        "viewer-first", face_id, "ACCEPT_EXISTING_PERSON", person_id=person.person_id,
        recognition_detail={"event_occasion": occasion})
    event_id = store.complete_photo_review("viewer-first", "viewer-first-complete")["observation_id"]

    # Seed the second photograph through the normal Event attachment finalization.
    second = admit_photo("viewer-second.png", 36)
    revision = store.get_encounter_read(event_id)["revision"]
    session = store.create_init_session(str(second.parent), target_observation_id=event_id, expected_revision=revision)
    store.save_init_session_media(session.session_id, [str(second)])
    [media] = store.list_init_session_media(session.session_id)
    [review] = store.plan_init_session_encounters(
        session.session_id, [[media["media_id"]]], target_observation_id=event_id, expected_revision=revision)
    store.complete_encounter_identity_review(review["review_id"])
    store.complete_photo_review(review["review_id"], "viewer-second-complete")

    page = app.page(reduced_motion="reduce")
    _sign_up(page)
    theme_switch = page.get_by_role("button", name=f"Switch to {theme} mode")
    if theme_switch.count():
        theme_switch.click()
    expect(page.locator("html")).to_have_attribute("data-mantine-color-scheme", theme)
    _open_event(page, occasion)
    _clear_toasts(page)
    page.get_by_role("button", name="Open photo 1", exact=True).click()
    viewer = page.get_by_role("dialog", name="Event photograph viewer")
    viewer.locator(".event-image-frame[style*='width']").wait_for()
    page.wait_for_function("""() => {
        const viewer = document.querySelector('.event-photo-viewer');
        return viewer && getComputedStyle(viewer).opacity === '1';
    }""")
    _shot(page, f"event-viewer-{theme}")
    measurements = {}

    def measure(label, element, *, foreground="color", against_parent=False, minimum=4.5):
        expect(element).to_be_visible()
        contrast = _rendered_contrast(element, foreground, against_parent)
        measurements[label] = {**contrast, "minimum": minimum}

    previous = viewer.get_by_role("button", name="Previous photo")
    next_photo = viewer.get_by_role("button", name="Next photo")
    expect(previous).to_be_disabled()
    expect(next_photo).to_be_enabled()
    measure("Previous photo disabled", previous.locator("svg"), foreground="stroke", minimum=3)
    measure("title", viewer.get_by_text(occasion, exact=True))
    measure("first position", viewer.get_by_text("1 of 2", exact=True))
    measure("footer caption", viewer.get_by_text("In this photo", exact=True))
    measure("face label", viewer.locator(".event-face-box > span"))
    for name in ("Hide labels", "Zoom in", "Viewer Person"):
        button = viewer.get_by_role("button", name=name, exact=True)
        measure(name, button.locator(".mantine-Button-label"))
        button.hover()
        measure(f"{name} hover", button.locator(".mantine-Button-label"))

    for name in ("Close viewer", "Next photo"):
        control = viewer.get_by_role("button", name=name)
        measure(name, control.locator("svg"), foreground="stroke", minimum=3)
        control.hover()
        measure(f"{name} hover", control.locator("svg"), foreground="stroke", minimum=3)
        measure(f"{name} boundary", control, foreground="border-top-color", against_parent=True, minimum=3)
    viewer.get_by_role("button", name="Zoom in").hover()
    page.mouse.down()
    measure("Zoom in pressed", viewer.get_by_role("button", name="Zoom in").locator(".mantine-Button-label"))
    page.mouse.up()
    measure("Fit photograph", viewer.get_by_role("button", name="Fit photograph").locator(".mantine-Button-label"))
    viewer.get_by_role("button", name="Hide labels").click()
    expect(viewer.locator(".event-face-box")).to_have_count(0)
    measure("Show labels", viewer.get_by_role("button", name="Show labels").locator(".mantine-Button-label"))

    next_photo.click()
    expect(next_photo).to_be_disabled()
    expect(previous).to_be_enabled()
    measure("Next photo disabled", next_photo.locator("svg"), foreground="stroke", minimum=3)
    measure("last position", viewer.get_by_text("2 of 2", exact=True))
    measure("footer caption without people", viewer.get_by_text("Original Event photograph", exact=True))
    measure("Previous photo", previous.locator("svg"), foreground="stroke", minimum=3)
    close = viewer.get_by_role("button", name="Close viewer")
    expect(close).to_be_focused()
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Tab")
    expect(close).to_be_focused()
    measure("keyboard focus", close, foreground="outline-color", against_parent=True, minimum=3)
    has_focus_outline = close.evaluate("""node => {
        const style = getComputedStyle(node);
        return node.matches(':focus-visible') && style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0;
    }""")

    # A retained photo can fail to load. Force that state through the viewer's
    # normal media request so the status is measured on its own visible surface.
    viewer.get_by_role("button", name="Previous photo").click()
    photograph = viewer.get_by_role("img", name="Original Event photograph")
    media_url = photograph.evaluate("(node) => node.src")
    viewer.get_by_role("button", name="Next photo").click()
    pending = []
    page.route(lambda url: url == media_url, lambda route: pending.append(route))
    with page.expect_request(media_url):
        viewer.get_by_role("button", name="Previous photo").click()
    expect(viewer.locator(".event-image-frame")).to_have_attribute("data-loading", "true")
    measure("title during image load", viewer.get_by_text(occasion, exact=True))
    pending[0].abort()
    measure("unavailable photograph", viewer.get_by_role("status").filter(has_text="Photograph unavailable"))

    print(f"{theme} viewer contrast: {json.dumps(measurements)}")
    assert not {label: value for label, value in measurements.items() if value["ratio"] < value["minimum"]}
    assert has_focus_outline


def test_legacy_event_with_implicit_relation_can_be_corrected(app):
    from sentriface.models import DetectedFace, FaceBox, MatchDecision, PendingAddition, QualityReport, QualityStatus

    store = app.server.engine.store
    path = _image(app.tmp / "legacy.png", 87)
    faces = []
    people = [store.create_person(name) for name in ("Legacy Alpha", "Legacy Beta")]
    for index, person in enumerate(people):
        face_id = f"legacy-{index}"
        vector = tuple(float(i == index) for i in range(app.server.config.embedding_dim))
        store.save_pending_addition(PendingAddition(
            pending_id=face_id, source_image=str(path), face=DetectedFace(FaceBox(index, 1, 12, 12, .9), .9),
            vector=vector, matches=[], decision=MatchDecision.UNKNOWN, quality=QualityReport(QualityStatus.GOOD, .9)))
        faces.append({"face_id": face_id, "staged_face_type": "PENDING_ADDITION", "staged_face_id": face_id})
    store.create_photo_review("legacy", path.name, faces, media_path=str(path))
    for face, person in zip(faces, people):
        store.set_photo_review_face_decision("legacy", face["face_id"], "ACCEPT_EXISTING_PERSON", person_id=person.person_id)
    oid = store.complete_photo_review("legacy", "legacy-complete")["observation_id"]
    assert store.get_encounter_read(oid)["relations"] == []
    page = app.page()
    _sign_up(page)
    _tab(page, "Events")
    page.locator(f'[data-event-id="{oid}"]').click()
    page.get_by_role("button", name="Correct", exact=True).click()
    page.get_by_role("menuitem", name="Relationships…").click()
    dialog = page.get_by_role("dialog", name="Correct relationships in this Event")
    choice = dialog.get_by_role("group", name=re.compile("Relation Legacy"))
    expect(choice.get_by_role("button", name="Include")).to_have_attribute("aria-pressed", "true")
    choice.get_by_role("button", name="Exclude").click()
    expect(choice.get_by_role("button", name="Exclude")).to_have_attribute("aria-pressed", "true")
    dialog.get_by_role("button", name="Save correction").click()
    expect(dialog).to_be_hidden()
    assert [pair["disposition"] for pair in store.get_encounter_read(oid)["relations"]] == ["EXCLUDE"]


def test_compact_event_facts_wrap_long_person_and_location(app):
    page = app.page()
    _sign_up(page)
    person = "Alexandra " * 7 + "Montgomery"
    location = "West Observatory " * 5 + "Wing"
    _enroll_from_photo(page, app.tmp, person, "Compact Event", 36, location=location)
    _open_event(page, "Compact Event")
    page.set_viewport_size({"width": 900, "height": 700})
    facts = page.locator(".events-facts")
    for action in (person, f"Browse Events at {location}"):
        button = facts.get_by_role("button", name=action, exact=True)
        button.focus()
        expect(button).to_be_focused()
        assert button.evaluate("""button => {
            const area = button.closest('.events-facts').getBoundingClientRect();
            const rect = button.getBoundingClientRect();
            const label = button.querySelector('.mantine-Button-label, .events-person-name');
            return rect.left >= area.left - 1 && rect.right <= area.right + 1
                && label.scrollWidth <= label.clientWidth + 1 && label.scrollHeight <= label.clientHeight + 1;
        }""")
    assert page.locator(".shell-main").evaluate("el => el.scrollWidth <= el.clientWidth + 1")


def _correct_occasion(page, value):
    page.get_by_role("button", name="Correct", exact=True).click()
    page.get_by_role("menuitem", name="Event details…", exact=True).click()
    dialog = page.get_by_role("dialog").filter(has=page.get_by_label("Event / occasion"))
    _field(dialog, "Event / occasion").fill(value)
    return dialog


def test_encounter_correction_persists_history_and_refuses_stale_revision(app):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Corr Alpha", "Original occasion", 21)

    _open_event(page, "Original occasion")
    stale = _correct_occasion(page, "Stale occasion")
    # Only one window can be used, so the competing change is saved directly
    # through the API while this dialog still holds the older revision.
    saved = page.evaluate(
        """async () => {
            const headers = {"X-SentriFace-Session": document.querySelector('meta[name="sentriface-session-token"]').content};
            const list = await (await fetch("/api/encounters?search=Original%20occasion", {headers})).json();
            const id = list.events[0].observation_id;
            const detail = await (await fetch(`/api/encounter?observation_id=${id}`, {headers})).json();
            const encounter = detail.encounter || detail;
            const response = await fetch("/api/encounter-correct", {
                method: "POST",
                headers: {...headers, "Content-Type": "application/json"},
                body: JSON.stringify({observation_id: id, expected_revision: encounter.revision, operation_id: crypto.randomUUID(), event_details: {event_occasion: "Corrected occasion"}}),
            });
            return {status: response.status, body: await response.json()};
        }"""
    )
    assert saved["status"] == 200, saved

    stale.get_by_role("button", name=re.compile("^Save")).click()
    expect(stale).to_be_visible()
    page.reload()
    _tab(page, "Events")
    expect(page.get_by_text("Corrected occasion").first).to_be_visible()
    expect(page.get_by_text("Stale occasion")).to_have_count(0)


def _open_profile(page, name):
    _tab(page, "People")
    page.get_by_role("button", name=f"Open {name}", exact=True).click()
    page.get_by_role("button", name="More", exact=True).wait_for()


def _backups(page):
    body = _api(page, "/api/backups")["body"]
    return body if isinstance(body, list) else body.get("backups", [])


def _person(page, name):
    body = _api(page, "/api/persons")["body"]
    return next(p for p in body["persons"] + body["archived_persons"] if p.get("name") == name or name in str(p))


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_newly_merged_card_opens_the_survivor_and_explains_the_alias(app, theme):
    store = app.server.engine.store
    alias = store.create_person("Duplicate identity")
    survivor = store.create_person("Surviving identity")
    page = app.page()
    page.set_viewport_size({"width": 900, "height": 700})
    _sign_up(page)
    theme_switch = page.get_by_role("button", name=f"Switch to {theme} mode")
    if theme_switch.count():
        theme_switch.click()
    _open_profile(page, alias.name)
    page.get_by_role("button", name="More", exact=True).click()
    page.get_by_role("menuitem", name="Merge into another person").click()
    dialog = page.get_by_role("dialog", name="Merge with another person")
    dialog.get_by_role("textbox", name="Search for the person to keep").fill(survivor.name)
    dialog.get_by_role("option", name=re.compile("^" + survivor.name)).click()
    identities = dialog.get_by_role("group", name="Merge identities")
    expect(identities.get_by_text(alias.name, exact=True)).to_be_visible()
    expect(identities.get_by_text(survivor.name, exact=True)).to_be_visible()
    expect(identities.get_by_text("Will be folded in", exact=True)).to_be_visible()
    expect(identities.get_by_text("Will be kept", exact=True)).to_be_visible()
    dialog.get_by_role("button", name="Review merge").click()
    disclosure = dialog.get_by_text(re.compile("Both records and the full history are kept"))
    assert disclosure.evaluate("""text => {
        const range = document.createRange();
        range.selectNodeContents(text);
        const bounds = range.getBoundingClientRect();
        const clip = text.closest(".people-merge-dialog").getBoundingClientRect();
        return bounds.top >= clip.top && bounds.bottom <= Math.min(clip.bottom, innerHeight) &&
            text.scrollHeight <= text.clientHeight;
    }""")
    for action in ["Cancel", "Merge people"]:
        assert dialog.get_by_role("button", name=action, exact=True).evaluate("""button => {
            const bounds = button.getBoundingClientRect();
            const hit = document.elementFromPoint(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
            return bounds.top >= 0 && bounds.bottom <= innerHeight && button.contains(hit);
        }""")

    # A zoomed desktop window can have this effective CSS viewport.
    page.set_viewport_size({"width": 320, "height": 220})
    body = dialog.locator(".people-merge-dialog-body")
    expect(body).to_have_css("overflow-y", "auto")
    assert body.evaluate("element => element.scrollHeight > element.clientHeight")
    disclosure.scroll_into_view_if_needed()
    expect(disclosure).to_be_in_viewport(ratio=1)
    confirm = dialog.get_by_role("button", name="Merge people", exact=True)
    body.evaluate("element => element.scrollTop = element.scrollHeight")
    expect(confirm).to_be_in_viewport(ratio=1)
    with page.expect_response(lambda response: response.url.endswith("/api/person-merge")) as merged:
        confirm.click()
    assert merged.value.status == 200
    expect(dialog).to_be_hidden()

    page.set_viewport_size({"width": 900, "height": 700})
    page.get_by_role("button", name="Expand sidebar", exact=True).click()
    page.get_by_role("button", name=re.compile(r"^Archived \d")).click()
    card = page.get_by_role("button", name=f"Historical identity {alias.name}", exact=True)
    with page.expect_response(lambda response: f"/api/person?person_id={alias.person_id}" in response.url) as opened:
        card.click()
    assert opened.value.status == 200
    assert opened.value.json()["person"]["person_id"] == survivor.person_id
    expect(page.get_by_role("status").filter(has_text=f"{alias.name} was merged into {survivor.name}.")).to_be_visible()
    page.get_by_role("button", name="Back to People", exact=True).click()
    expect(card).to_be_focused()

    store.archive_person(survivor.person_id, "archive-merged-survivor")
    card.click()
    expect(page.get_by_text("The surviving profile is no longer available.", exact=True)).to_be_visible()
    expect(card).to_be_visible()


@pytest.mark.parametrize("dismissal", ["cancel", "escape", "close"])
def test_card_delete_returns_focus_to_its_more_button(app, dismissal):
    person = app.server.engine.store.create_person("Card deletion")
    page = app.page()
    _sign_up(page)
    _tab(page, "People")
    card = page.locator(".people-person-card").filter(has=page.get_by_role("button", name=f"Open {person.name}", exact=True))
    more = card.get_by_role("button", name="More actions", exact=True)
    more.press("Enter")
    page.get_by_role("menuitem", name="Delete Person…", exact=True).click()
    dialog = page.get_by_role("dialog", name=f"Delete {person.name}?")
    if dismissal == "escape":
        expect(dialog.get_by_role("textbox", name="Type DELETE to confirm")).to_be_focused()
        page.keyboard.press("Escape")
    else:
        dialog.get_by_role("button", name="Cancel" if dismissal == "cancel" else "Close", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(more).to_be_focused()
    assert _person(page, person.name)["lifecycle_status"] == "ACTIVE"


def test_archive_restore_and_delete_keep_history(app):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Life Alpha", "Lifecycle event", 31)
    _open_profile(page, "Life Alpha")

    page.get_by_role("button", name="More", exact=True).click()
    page.get_by_role("menuitem", name=re.compile("^Archive")).click()
    dialog = page.get_by_role("dialog", name="Archive Life Alpha?")
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden")
    assert _person(page, "Life Alpha")["archived"] is False
    page.get_by_role("button", name="More", exact=True).click()
    page.get_by_role("menuitem", name=re.compile("^Archive")).click()
    dialog.get_by_role("button", name=re.compile("^Archive")).click()
    expect(page.get_by_text(re.compile("Person moved to Archived"))).to_be_visible()
    assert _person(page, "Life Alpha")["archived"] is True

    page.get_by_role("button", name=re.compile(r"^Archived \d")).click()
    page.get_by_role("button", name="Historical identity Life Alpha", exact=True).click()
    page.get_by_role("button", name="Restore", exact=True).click()
    restore = page.get_by_role("dialog", name="Restore Life Alpha?")
    restore.get_by_role("button", name=re.compile("^Restore")).click()
    expect(page.get_by_text("Person restored").first).to_be_visible()
    restore.wait_for(state="hidden")
    assert _person(page, "Life Alpha")["archived"] is False

    page.get_by_role("button", name="More", exact=True).click()
    page.get_by_role("menuitem", name=re.compile("^Delete Person")).click()
    dialog = page.get_by_role("dialog", name="Delete Life Alpha?")
    expect(dialog.get_by_text("Life Alpha moves to Bin")).to_be_visible()
    expect(dialog.get_by_text(re.compile("sightings stay in their Events, marked as a deleted person"))).to_be_visible()
    expect(dialog.get_by_text(re.compile("A safety backup is made first"))).to_be_visible()
    confirm = dialog.get_by_role("button", name=re.compile("^Delete"))
    dialog.get_by_label("Type DELETE to confirm").fill("delete")
    expect(confirm).to_be_disabled()
    page.keyboard.press("Escape")
    expect(page.get_by_role("button", name="More", exact=True)).to_be_focused()
    page.get_by_role("button", name="More", exact=True).click()
    page.get_by_role("menuitem", name=re.compile("^Delete Person")).click()
    dialog.get_by_label("Type DELETE to confirm").fill("DELETE")
    confirm.click()
    dialog.wait_for(state="hidden")
    assert _person(page, "Life Alpha")["deleted"] is True
    page.get_by_role("button", name=re.compile(r"^Bin \d")).click()
    expect(page.get_by_role("main", name="People").get_by_text("Life Alpha")).to_be_visible()
    _open_event(page, "Lifecycle event")
    detail = page.get_by_role("main", name="Events")
    participant = detail.locator(".events-participants .events-person-row").filter(has_text="Life Alpha")
    expect(participant.get_by_text("In the Bin", exact=True)).to_be_visible()
    expect(participant.get_by_role("button")).to_have_count(0)
    expect(detail.get_by_role("button", name=re.compile(r"^Life Alpha \(deleted\) ·"))).to_be_disabled()


@pytest.mark.skipif(os.name == "nt", reason="Uses a simulated POSIX mount over a real local directory")
def test_safety_copy_selector_refreshes_saves_and_cancels_in_both_surfaces(app, monkeypatch):
    from dataclasses import replace
    from zipfile import ZipFile
    from sentriface import recovery
    from sentriface.backup_crypto import decrypt_file
    from sentriface.recovery_volumes import legacy_path, volume_for, volumes

    root = legacy_path(app.tmp)
    drive = root / "Synthetic backup drive"
    drive.mkdir()
    mounts = [replace(volume, selectable=False) for volume in volumes()]
    drive_mount = replace(volume_for(drive, mounts), root=drive, selectable=True)
    monkeypatch.setattr(recovery, "volumes", lambda: mounts)
    custody = {}
    service = app.server.recovery
    monkeypatch.setattr(service, "_load_code", lambda: custody.get("code"))
    monkeypatch.setattr(service, "_store_code", lambda code: custody.update(code=code))

    page = app.page()
    page.set_viewport_size({"width": 390, "height": 844})
    _field(page, "Account name").fill("safety-copy-owner")
    _field(page, "Password").fill(PASSWORD)
    _field(page, "Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create account", exact=True).click()
    browse = page.get_by_role("button", name="Browse drives", exact=True)
    browse.focus()
    page.keyboard.press("Enter")
    dialog = page.get_by_role("dialog", name="Select a safety-copy drive")
    expect(dialog.get_by_text("No eligible drives found.", exact=False)).to_be_visible()
    expect(dialog.get_by_role("button", name="Cancel")).to_be_focused()
    expect(dialog.get_by_role("button", name="Save safety copy")).to_be_disabled()
    mounts.append(drive_mount)
    dialog.get_by_role("button", name="Refresh drives").click()
    radio = dialog.get_by_role("radio", name=drive.name)
    expect(radio).to_be_visible()
    radio.focus()
    page.keyboard.press("Space")
    expect(dialog.get_by_text(str(drive / recovery.BACKUP_FOLDER), exact=True)).to_be_visible()
    expect(dialog.get_by_role("textbox")).to_have_count(0)
    assert not custody and not (drive / recovery.BACKUP_FOLDER).exists()
    page.keyboard.press("Escape")
    expect(browse).to_be_focused()

    browse.click()
    dialog.get_by_role("radio", name=drive.name).check()
    dialog.get_by_role("button", name="Save safety copy").click()
    expect(page.get_by_role("heading", name="Save your recovery code")).to_be_visible()
    # #115: the code is returned before the first copy is proven in the background.
    expect(page.get_by_role("dialog", name="Save your recovery code").get_by_text("Checking your new safety copy.", exact=False)).to_be_visible()
    assert service.status()["destination_shares_data_drive"]
    deadline = time.monotonic() + 60
    while service.status()["external_backup_count"] != 1 and time.monotonic() < deadline:
        time.sleep(0.2)
    assert service.status()["external_backup_count"] == 1
    assert service.status()["recovery_code_pending"] is True
    assert service.status()["recoverability"] == "unconfirmed"
    previous_code = custody["code"]
    encrypted, = (drive / recovery.BACKUP_FOLDER).glob("*.sfbackup.enc")
    portable = decrypt_file(encrypted, root / "verify.sfbackup", previous_code)
    with ZipFile(portable) as archive:
        assert "backup.json" in archive.namelist()
        assert archive.testzip() is None
    assert not list((drive / recovery.BACKUP_FOLDER).glob("*.tmp"))
    page.get_by_role("button", name="I saved the recovery code").click()
    expect(page.get_by_role("heading", name="Save your recovery code")).to_be_hidden()
    assert service.status()["recovery_code_pending"] is False
    assert service.status()["recoverability"] == "usable"
    _settings(page, "System details")
    expect(page.get_by_text("Yes. A stored copy was checked with the recovery kit and code.", exact=True)).to_be_visible()
    change = page.get_by_role("button", name="Change safety-copy folder")
    change.click()
    settings_dialog = page.get_by_role("dialog", name="Change safety-copy folder")
    settings_dialog.get_by_role("radio", name=drive.name).check()
    settings_dialog.get_by_role("button", name="Cancel").click()
    expect(change).to_be_focused()
    assert custody["code"] == previous_code
    assert service.status()["external_backup_count"] == 1


def test_encrypted_backup_import_retries_wrong_passphrase_in_the_same_dialog(app):
    page = app.page()
    _sign_up(page)
    backup = app.server.backups.create_backup(reason="import-qualification")
    passphrase = "disposable qualification passphrase"
    file = app.server.backups.export_encrypted_backup(
        backup.backup_id, app.tmp / "qualification.sfbackup.enc", passphrase,
    )
    app.server.backups.delete_backup(backup.backup_id)

    _settings(page, "Backups & restore")
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Import backup…", exact=True).click()
    chooser.value.set_files(file)
    dialog = page.get_by_role("dialog", name="Unlock encrypted backup")
    field = dialog.get_by_label("Passphrase")
    submit = dialog.get_by_role("button", name="Unlock and import")
    field.fill("incorrect qualification passphrase")
    submit.click()
    expect(page.get_by_text("Incorrect passphrase or encrypted backup is damaged", exact=True)).to_be_visible()
    expect(submit).to_be_enabled()
    assert _backups(page) == []
    field.fill(passphrase)
    submit.click()
    expect(dialog).to_be_hidden()
    expect(page.get_by_text("Imported", exact=True)).to_be_visible()
    assert len(_backups(page)) == 1


def test_backup_restore_replaces_data_after_cancel_and_keeps_safety_copy(app):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Kept Alpha", "Before backup", 41)
    _settings(page, "Backups & restore")
    page.get_by_role("button", name="Create Backup").first.click()
    actions = page.get_by_role("button", name=re.compile("^Actions for the backup made"))
    expect(actions.first).to_be_visible()

    def open_restore():
        actions.first.click()
        item = page.get_by_role("menuitem", name=re.compile("^Restore from Backup"))
        expect(item).to_be_enabled()
        item.click()

    backups_before = len(_backups(page))

    _enroll_from_photo(page, app.tmp, "Later Bravo", "After backup", 42)
    assert any("Later Bravo" in str(p) for p in _persons(page))
    _settings(page, "Backups & restore")
    open_restore()
    dialog = page.get_by_role("dialog", name="Restore from a backup")
    expect(dialog.get_by_role("button", name="Continue…")).to_be_disabled()
    dialog.get_by_role("button", name="Cancel").click()
    dialog.wait_for(state="hidden")
    assert any("Later Bravo" in str(p) for p in _persons(page))

    def open_final_confirmation():
        open_restore()
        acknowledge = dialog.get_by_role("checkbox", name="I understand that newer records will be replaced.")
        expect(acknowledge).not_to_be_checked()
        acknowledge.check()
        dialog.get_by_role("button", name="Continue…").click()
        final = page.get_by_role("dialog", name="Restore now?")
        expect(final.get_by_role("textbox", name="Type RESTORE to confirm")).to_be_focused()
        return final

    final = open_final_confirmation()
    confirmation = final.get_by_role("textbox", name="Type RESTORE to confirm")
    submit = final.get_by_role("button", name="Restore", exact=True)
    expect(submit).to_be_disabled()
    confirmation.fill("restore")
    expect(submit).to_be_disabled()
    final.get_by_role("button", name="Cancel").click()
    expect(final).to_be_hidden()
    assert any("Later Bravo" in str(p) for p in _persons(page))

    final = open_final_confirmation()
    confirmation = final.get_by_role("textbox", name="Type RESTORE to confirm")
    expect(confirmation).to_have_value("")
    confirmation.fill("RESTORE")
    final.get_by_role("button", name="Restore", exact=True).click()
    expect(page.get_by_role("navigation", name="Main navigation").get_by_role("button", name="Check a photo", exact=True)).to_have_attribute("aria-current", "page")
    page.wait_for_load_state("load")
    names = str(_persons(page))
    assert "Kept Alpha" in names and "Later Bravo" not in names
    assert len(_backups(page)) > backups_before
    _open_event(page, "Before backup")
    events = page.get_by_role("main", name="Events")
    expect(events.get_by_role("heading", name="Before backup", exact=True)).to_be_visible()
    expect(events.get_by_role("button", name="Kept Alpha", exact=True)).to_be_visible()
    thumbnail = events.get_by_role("button", name="Open photo 1", exact=True)
    expect(thumbnail).to_be_visible()
    assert thumbnail.locator("img").evaluate("image => image.complete && image.naturalWidth > 0")
    events.get_by_role("button", name="Back to Events", exact=True).click()
    expect(events.get_by_role("button", name=re.compile("^After backup"))).to_have_count(0)


CLOCK = re.compile(r"\b\d{1,2}:\d{2}\b")
NO_TIME = re.compile(r"^\d{1,2} [A-Z][a-z]{2} \d{4} · Time unknown$")


def _row_value(page, label):
    row = page.get_by_text(label, exact=True).locator("xpath=..")
    row.wait_for()
    return row.locator("p, span, div").last.inner_text().strip()


def test_bulk_pair_failure_keeps_saved_choices_and_resumes(app, multi_face):
    page = app.page()
    _sign_up(page)
    _check_photo(page, _wide_image(app.tmp / "three.png", 3, 94))
    for i, name in enumerate(("Alpha", "Bravo", "Charlie"), 1):
        page.get_by_role("button", name=re.compile(f"^Face {i} ·")).click()
        _new_person_form(page, name)
    page.get_by_role("button", name="Review decisions").click()
    path = "**/api/queue-encounter-relation"
    calls = []
    def interrupt(route):
        calls.append(route.request.post_data_json)
        if len(calls) == 2:
            route.fulfill(status=503, content_type="application/json", body='{"error":"Temporary failure"}')
        else:
            route.continue_()
    page.route(path, interrupt)
    page.get_by_role("button", name="Include all pairs").click()
    expect(page.locator(".review-finish [role=alert]").first).to_contain_text("Temporary failure")
    expect(page.get_by_role("button", name="Include", exact=True, pressed=True)).to_have_count(1)
    page.reload()
    page.get_by_role("button", name="Include all pairs").click()
    expect(page.get_by_role("button", name="Include", exact=True, pressed=True)).to_have_count(3)
    page.get_by_role("button", name="Exclude all pairs").click()
    expect(page.get_by_role("button", name="Exclude", exact=True, pressed=True)).to_have_count(3)
    page.get_by_role("button", name="Check and finish").click()
    expect(page.get_by_text("0 of 3", exact=True)).to_be_visible()
    assert len(calls) == 7


def test_event_without_time_shows_no_clock_in_world_and_person_graph(app, multi_face):
    page = app.page()
    _sign_up(page)
    _check_photo(page, _wide_image(app.tmp / "pair.png", 2, 56), occasion="No time recorded")
    _new_person_form(page, "Time Alpha")
    page.get_by_role("button", name=re.compile(r"^Face 2 ·")).click()
    _new_person_form(page, "Time Beta")
    page.get_by_role("button", name="Review decisions").click()
    expect(page.get_by_role("button", name="Check and finish")).to_be_disabled()
    _shot(page, "m3a-check-pair")
    page.get_by_role("button", name="Include", exact=True).click()
    page.get_by_role("button", name="Back to faces").click()
    _revisit_event(page, "No time recorded")
    page.get_by_role("button", name=re.compile(r"^Face 2 ·")).click()
    _edit_staged_face(page, new_name="Time Beta")
    page.reload()
    page.get_by_role("button", name="Review decisions").click()
    expect(page.get_by_role("button", name="Check and finish")).to_be_disabled()
    page.get_by_role("button", name="Include", exact=True).click()
    page.get_by_role("button", name="Check and finish").click()
    _shot(page, "m3a-check-summary")
    assert _persons(page) == []
    page.get_by_role("button", name="Complete Review").click()
    expect(page.get_by_text("Review completed")).to_be_visible()

    _tab(page, "Events")
    expect(page.get_by_text(re.compile(r"\d{1,2} [A-Z][a-z]{2} \d{4} · Time unknown")).first).to_be_visible()

    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".world-person-row", has_text="Time Alpha").first.click()
    page.locator(".mantine-SegmentedControl-label").filter(has_text="Events").first.click()
    occurrence = page.locator(".world-person-event-row .world-row-main > :first-child").first
    expect(occurrence).to_have_text(NO_TIME)
    assert not CLOCK.search(occurrence.inner_text())
    neighbour_text = page.locator(".world-person-shell, body").first.inner_text()
    assert "12:00 AM" not in neighbour_text

    _open_profile(page, "Time Alpha")
    page.get_by_role("button", name="Open Person Graph", exact=True).click()
    inspector = page.get_by_role("complementary", name="Connection details")
    date = r"\d{1,2} [A-Z][a-z]{2} \d{4}"
    expect(inspector.get_by_text(re.compile(rf"^Last seen {date}$"))).to_be_visible()
    # The edge is keyboard selectable; the Inspector list is the r4 pointer path.
    page.get_by_role("button", name=re.compile(r"^Connection between Time Alpha and ")).first.focus()
    page.keyboard.press("Enter")
    expect(inspector.get_by_text(re.compile(rf"^Seen together · {date}$")).first).to_be_visible()
    expect(inspector.get_by_text(re.compile(rf"^First recorded {date} · Last recorded {date}$"))).to_be_visible()
    assert not CLOCK.search(inspector.inner_text())


def test_return_from_world_reloads_profile_before_editing(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    person = store.create_person(
        "Return Alpha", {"rank": "Observer", "country": "Canada", "importance": "Regular"},
    )
    peer = store.create_person("Return Beta")
    finalize_move_event(
        store, app.tmp, app.server.config.embedding_dim,
        {"A": person.person_id, "B": peer.person_id}, ["BA"], {"AB": "INCLUDE"},
        name="Return Event",
    )
    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    _open_profile(page, "Return Alpha")
    page.get_by_role("button", name="More", exact=True).click()
    page.get_by_role("menuitem", name="Show in World").click()
    page.get_by_role("button", name="Open profile", exact=True).click()

    def edit_profile(field, value):
        page.get_by_role("button", name="Edit", exact=True).click()
        dialog = page.get_by_role("dialog", name="Edit details")
        dialog.get_by_role("textbox", name=field).fill(value)
        dialog.get_by_role("button", name="Save Changes").click()
        expect(dialog).to_be_hidden()

    edit_profile("Rank", "Coordinator")
    page.get_by_role("button", name="Back to World", exact=True).click()
    page.get_by_role("button", name="Back to People", exact=True).click()
    expect(page.get_by_text("Coordinator", exact=True)).to_be_visible()
    edit_profile("Name", "Return Alpha renamed")
    fresh = _api(page, f"/api/person?person_id={person.person_id}")["body"]["person"]
    assert fresh["name"] == "Return Alpha renamed"
    assert fresh["metadata"]["rank"] == "Coordinator"


def test_people_filters_and_photo_browse_keep_the_current_collection(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    for index in range(25):
        store.create_person(f"Library fixture {index:02}")
    for name, age in [("Recent match", 2), ("Earlier match", 15)]:
        person = store.create_person(name, {"importance": "Watch", "country": "Canada"})
        event_id, _ = finalize_move_event(
            store, app.tmp, app.server.config.embedding_dim, {"A": person.person_id}, ["A"], {},
            name=f"{name} Event",
        )
        event = store.get_encounter_read(event_id)
        store.correct_encounter(
            event_id, f"set-{age}-day-event", expected_revision=event["revision"],
            event_details={"date": (datetime.now(timezone.utc).date() - timedelta(days=age)).isoformat()},
        )
    store.create_person("Undated match", {"importance": "Suspicious", "country": "Canada"})
    page = app.page()
    _sign_up(page)
    _tab(page, "People")
    people = page.get_by_role("main", name="People")
    expect(people.get_by_text("Showing 24 of 28 people")).to_be_visible()
    people.get_by_role("button", name="Show more people").click()
    expect(people.get_by_text("Showing 28 of 28 people")).to_be_focused()

    for value in ["Suspicious", "Canada", "In the last 7 days"]:
        people.get_by_role("button", name=re.compile(r"^Filter")).click()
        page.get_by_role("menuitemradio", name=value, exact=True).click()
    expect(people.get_by_text("Showing 1 of 1 person")).to_be_visible()
    expect(people.get_by_role("button", name="Open Recent match")).to_be_visible()
    people.get_by_role("button", name="Filter (3)", exact=True).click()
    page.get_by_role("menuitemradio", name="In the last 30 days", exact=True).click()
    expect(people.get_by_text("Showing 2 of 2 people")).to_be_visible()
    expect(people.get_by_role("button", name="Open Undated match")).to_have_count(0)

    people.get_by_role("button", name="Open Recent match").click()
    people.get_by_role("tab", name=re.compile(r"^Photos \(")).click()
    people.get_by_role("button", name="Browse photos", exact=True).click()
    page.get_by_role("textbox", name="Search photos").fill("unmatched")
    expect(people.get_by_text("No matching photos", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(people.get_by_role("button", name="Browse photos (filtered)", exact=True)).to_be_focused()
    page.get_by_role("button", name="Back to People", exact=True).click()
    expect(people.get_by_text("Showing 2 of 2 people")).to_be_visible()
    expect(people.get_by_role("button", name="Filter (3)", exact=True)).to_be_visible()
    expect(people.get_by_role("button", name="Open Recent match")).to_be_focused()


def test_removed_face_can_be_undone_from_its_confirmation_message(app):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Undo Alpha", "Undo Event", 37)
    _open_profile(page, "Undo Alpha")
    person_id = _person(page, "Undo Alpha")["person_id"]
    person_path = f"/api/person?person_id={person_id}"
    person = _api(page, person_path)["body"]
    embedding_id, = [sample["embedding_id"] for sample in person["embeddings"]]
    page.get_by_role("tab", name=re.compile(r"^Photos \(")).click()
    page.get_by_role("button", name="Move face to Removed faces", exact=True).click()
    dialog = page.get_by_role("dialog", name="Remove this face?")
    dialog.get_by_role("button", name="Remove face", exact=True).click()
    undo = page.get_by_role("button", name="Undo", exact=True)
    expect(undo).to_be_visible()
    assert _api(page, person_path)["body"]["embeddings"] == []
    undo.click()
    expect(page.get_by_text("Face restored to the person’s photo library", exact=True)).to_be_visible()
    restored = _api(page, person_path)["body"]
    assert [sample["embedding_id"] for sample in restored["embeddings"]] == [embedding_id]
    assert "representative_embedding_id" not in restored["person"]["metadata"]


def test_overview_opens_the_exact_photo_without_leaving_the_tab(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    person = store.create_person("Overview viewer")
    finalize_move_event(
        store, app.tmp, app.server.config.embedding_dim, {"A": person.person_id}, ["A", "A"], {},
    )
    page = app.page()
    _sign_up(page)
    _open_profile(page, person.name)
    viewer = page.get_by_role("dialog", name="Photograph")
    photo = viewer.get_by_role("img", name=person.name, exact=True)
    portrait = page.get_by_role("button", name="Open profile photo", exact=True)
    portrait_src = portrait.get_by_role("img").get_attribute("src")
    portrait.press("Enter")
    expect(photo).to_have_attribute("src", portrait_src)
    page.keyboard.press("Escape")
    expect(viewer).to_be_hidden()
    expect(portrait).to_be_focused()

    overview = page.get_by_role("tabpanel", name="Overview")
    tiles = overview.get_by_role("button", name="Open photo", exact=True)
    expect(tiles).to_have_count(2)
    source = tiles.nth(1)
    first_src = tiles.first.get_by_role("img").get_attribute("src")
    second_src = source.get_by_role("img").get_attribute("src")
    assert first_src != second_src
    source.press("Enter")
    expect(viewer).to_have_css("background-color", "rgba(8, 8, 8, 0.93)")
    expect(viewer.get_by_role("button", name="Close viewer")).to_be_focused()
    expect(photo).to_have_attribute("src", second_src)
    page.keyboard.press("ArrowLeft")
    expect(photo).to_have_attribute("src", first_src)
    viewer.get_by_role("button", name="Next photo").press("Enter")
    expect(photo).to_have_attribute("src", second_src)
    expect(viewer.get_by_role("button", name="Close viewer")).to_be_focused()
    viewer.get_by_role("button", name="Previous photo").press("Enter")
    expect(photo).to_have_attribute("src", first_src)
    expect(viewer.get_by_role("button", name="Close viewer")).to_be_focused()
    page.keyboard.press("ArrowRight")
    expect(photo).to_have_attribute("src", second_src)
    page.keyboard.press("Escape")
    expect(viewer).to_be_hidden()
    expect(overview).to_be_visible()
    expect(source).to_be_focused()

    page.get_by_role("tab", name=re.compile(r"^Photos \(")).click()
    page.get_by_role("button", name="Inspect photo 1", exact=True).click()
    inspector = page.get_by_role("button", name="Open selected photo full size")
    inspector.press("Enter")
    expect(viewer.get_by_role("button", name="Close viewer")).to_be_focused()
    page.keyboard.press("ArrowRight")
    page.keyboard.press("Escape")
    expect(viewer).to_be_hidden()
    expect(inspector).to_be_focused()


def test_people_last_seen_cutoff_uses_utc_in_a_non_utc_browser(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    for name, minutes in [("Inside cutoff", 75), ("Outside cutoff", -75)]:
        person = store.create_person(name)
        event_id, _ = finalize_move_event(
            store, app.tmp, app.server.config.embedding_dim, {"A": person.person_id}, ["A"], {},
        )
        seen_at = cutoff + timedelta(minutes=minutes)
        store.correct_encounter(
            event_id, f"cutoff-{minutes}", expected_revision=store.get_encounter_read(event_id)["revision"],
            event_details={"date": seen_at.strftime("%Y-%m-%d"), "time": seen_at.strftime("%H:%M"), "time_precision": "exact"},
        )
    page = app.page(timezone_id="America/Los_Angeles")
    _sign_up(page)
    _tab(page, "People")
    read_model = _api(page, "/api/persons")["body"]
    assert read_model["statistics"]["active"]["seen_last_7_days_count"] == 1
    seen_at = next(person["last_seen_at"] for person in read_model["persons"] if person["name"] == "Inside cutoff")
    assert datetime.fromisoformat(seen_at).tzinfo is None
    page.get_by_role("button", name="Filter", exact=True).click()
    page.get_by_role("menuitemradio", name="In the last 7 days", exact=True).click()
    expect(page.get_by_text("Showing 1 of 1 person", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Open Inside cutoff", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Open Outside cutoff", exact=True)).to_have_count(0)


def test_people_show_more_keeps_the_initial_group_open(app):
    store = app.server.engine.store
    for index in range(24):
        store.create_person(f"Alpha {index:02}", {"country": "Zimbabwe"})
    store.create_person("Zulu arrival", {"country": "Canada"})
    page = app.page()
    _sign_up(page)
    _tab(page, "People")
    page.get_by_role("button", name=re.compile(r"^Sort:")).click()
    page.get_by_role("menuitem", name="Name", exact=True).click()
    page.get_by_role("button", name=re.compile(r"^Group by:")).click()
    page.get_by_role("menu", name=re.compile(r"^Group by:")).get_by_role("menuitem", name="Country", exact=True).click()
    group = page.get_by_role("button", name=re.compile(r"^Zimbabwe"))
    expect(group).to_have_attribute("aria-expanded", "true")
    page.get_by_role("button", name="Show more people", exact=True).click()
    expect(page.get_by_role("button", name=re.compile(r"^Canada"))).to_have_attribute("aria-expanded", "false")
    expect(group).to_have_attribute("aria-expanded", "true")
    expect(page.get_by_role("button", name="Open Alpha 00", exact=True)).to_be_visible()


def test_connection_evidence_dialog_can_be_dismissed_after_event_return(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    person = store.create_person("Evidence Alpha")
    other = store.create_person("Evidence Beta")
    finalize_move_event(
        store, app.tmp, app.server.config.embedding_dim,
        {"A": person.person_id, "B": other.person_id}, ["A", "B"], {"AB": "INCLUDE"},
        name="Shared Evidence Event",
    )
    page = app.page()
    _sign_up(page)
    _open_profile(page, person.name)
    page.get_by_role("tab", name=re.compile(r"^Connections \(")).click()
    page.get_by_role("button", name="Link to another person…").click()
    add = page.get_by_role("dialog", name="Link to another person")
    add.get_by_label("Person", exact=True).click()
    page.get_by_role("option", name=other.name, exact=True).click()
    add.get_by_role("button", name="Add Association").click()
    expect(add).to_be_hidden()
    row = page.get_by_role("button", name=re.compile(other.name))
    dialog = page.get_by_role("dialog", name="Why are they connected?")
    row.press("Enter")
    dialog.get_by_role("button", name="Remove manual association").click()
    expect(dialog.get_by_role("button", name="Remove manual association")).to_be_hidden()
    for dismiss in ("Escape", "Close"):
        dialog.get_by_role("button", name="Open Event").click()
        expect(dialog).to_be_hidden()
        expect(page.get_by_role("main", name="Events")).to_be_visible()
        page.get_by_role("button", name="Back to People", exact=True).click()
        expect(dialog).to_be_visible()
        close = dialog.get_by_role("button", name="Close", exact=True)
        expect(close).to_be_focused()
        if dismiss == "Escape":
            page.keyboard.press("Escape")
        else:
            close.click()
        expect(dialog).to_be_hidden()
        expect(row).to_be_focused()
        if dismiss == "Escape":
            row.press("Enter")


@pytest.mark.parametrize("target_archived_during_visit", [False, True])
def test_sighting_note_links_only_the_selected_person_and_retains_the_event(app, target_archived_during_visit):
    store = app.server.engine.store
    selected = store.create_person("Henrik Selected")
    store.create_person("Adaeze Literal")
    page = app.page()
    _sign_up(page)
    _check_photo(page, _wide_image(app.tmp / "sighting-mention.png", 1, 780), occasion="Selected Sighting")
    page.get_by_role("button", name="Create new person").click()
    _field(page, "Sighting Notes").fill("Literal @Adaeze Literal. Selected @Henrik")
    page.get_by_role("button", name=re.compile(r"^Henrik Selected")).click()
    _confirm_new_person(page, "Sighting Owner")
    page.get_by_role("button", name="Review decisions").click()
    page.get_by_role("button", name="Complete Review").click()
    expect(page.get_by_text("Review completed")).to_be_visible()

    _open_profile(page, "Sighting Owner")
    page.get_by_role("tab", name=re.compile(r"^Sightings")).click()
    mentions = page.get_by_role("group", name="Selected Sighting Note mentions")
    links = mentions.get_by_role("button")
    expect(links).to_have_count(1)
    expect(links).to_have_text(selected.name)
    links.press("Enter")
    expect(page.get_by_role("heading", name=selected.name, exact=True, level=2)).to_be_visible()
    if target_archived_during_visit:
        store.archive_person(selected.person_id, "archive-sighting-mention")
    page.get_by_role("button", name="Back to People").click()
    sighting = page.get_by_role("button", name=re.compile("Selected Sighting.*Sighting note"))
    if target_archived_during_visit:
        expect(mentions.get_by_text(selected.name, exact=True)).to_be_visible()
        expect(mentions.get_by_text("Archived", exact=True)).to_be_visible()
        expect(links).to_have_count(0)
        expect(sighting).to_be_focused()
        return
    expect(links).to_be_focused()

    sighting.click()
    detail = page.get_by_role("main", name="Events")
    mentions = detail.get_by_role("group", name="Selected Sighting Note mentions")
    expect(mentions.get_by_role("button")).to_have_count(1)
    mentions.get_by_role("button", name=selected.name, exact=True).press("Enter")
    expect(page.get_by_role("heading", name=selected.name, exact=True, level=2)).to_be_visible()
    page.get_by_role("button", name="Back to Events").click()
    expect(detail.get_by_role("heading", name="Selected Sighting", exact=True)).to_be_visible()
    expect(mentions.get_by_role("button", name=selected.name, exact=True)).to_be_focused()
    detail.get_by_role("button", name="Back to Events", exact=True).click()
    expect(detail.get_by_role("heading", name="Events", exact=True, level=2)).to_be_visible()
    page.get_by_role("button", name="Back to People", exact=True).click()
    expect(page.get_by_role("heading", name="Sighting Owner", exact=True, level=2)).to_be_visible()
    expect(sighting).to_be_focused()


def test_event_return_skips_unavailable_profiles_in_the_people_trail(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    first = store.create_person("Trail First")
    middle = store.create_person("Trail Middle")
    origin = store.create_person("Trail Origin")
    store.update_person_notes(first.person_id, "@Trail Middle", "", "Fixture", "trail-note-first", [middle.person_id])
    store.update_person_notes(middle.person_id, "@Trail Origin", "", "Fixture", "trail-note-middle", [origin.person_id])
    finalize_move_event(
        store, app.tmp, app.server.config.embedding_dim, {"A": origin.person_id}, ["A"], {}, name="Trail Event",
    )
    page = app.page()
    _sign_up(page)
    _open_profile(page, "Trail First")
    page.get_by_role("group", name="Note mentions").get_by_role("button", name="Trail Middle", exact=True).click()
    page.get_by_role("group", name="Note mentions").get_by_role("button", name="Trail Origin", exact=True).click()
    page.get_by_role("tab", name=re.compile(r"^Sightings \(")).click()
    page.get_by_role("button", name=re.compile("Trail Event")).click()
    store.archive_person(origin.person_id, "archive-trail-origin")
    store.archive_person(middle.person_id, "archive-trail-middle")
    page.get_by_role("button", name="Back to People", exact=True).click()
    people = page.get_by_role("main", name="People")
    expect(people.get_by_role("heading", name="Trail First", exact=True)).to_be_visible()
    expect(page.get_by_text("This profile is no longer available here.", exact=True)).to_be_visible()
    page.get_by_role("button", name="Back to People", exact=True).click()
    expect(people.get_by_role("heading", name="All people", exact=True)).to_be_visible()


@pytest.mark.parametrize(("action", "historical_flag"), [("Archive", "archived"), ("Delete", "deleted")])
def test_event_return_opens_people_library_after_profile_becomes_inactive(app, action, historical_flag):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Historical Alpha", "Historical Event", 31)
    _open_profile(page, "Historical Alpha")
    page.get_by_role("tab", name=re.compile(r"^Sightings \(")).click()
    page.get_by_role("button", name=re.compile("Historical Event")).click()
    page.get_by_role("main", name="Events").get_by_role("button", name="Historical Alpha", exact=True).click()
    page.get_by_role("button", name="More", exact=True).click()
    page.get_by_role("menuitem", name=re.compile(f"^{action}")).click()
    dialog = page.get_by_role("dialog", name=f"{action} Historical Alpha?")
    if action == "Delete":
        dialog.get_by_label("Type DELETE to confirm").fill("DELETE")
    dialog.get_by_role("button", name=re.compile(f"^{action}")).click()
    dialog.wait_for(state="hidden")
    assert _person(page, "Historical Alpha")[historical_flag]

    page.get_by_role("button", name="Back to Events", exact=True).click()
    page.get_by_role("button", name="Back to People", exact=True).click()
    people = page.get_by_role("main", name="People")
    expect(people.get_by_role("heading", name="All people", exact=True)).to_be_visible()
    expect(people.get_by_role("button", name="Open Historical Alpha", exact=True)).to_have_count(0)


@pytest.mark.parametrize("requires_choice", [False, True], ids=["automatic", "conflict"])
def test_move_photo_only_prompts_for_unresolved_event_pairs(app, requires_choice):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    people = {label: store.create_person(f"Move {label}").person_id for label in "ABC"}
    frames, prior = (["BAC"], {"AB": "INCLUDE", "AC": "EXCLUDE", "BC": "EXCLUDE"}) if requires_choice else (
        ["BA"], {"AB": "INCLUDE"},
    )
    oid, embedding = finalize_move_event(
        store, app.tmp, app.server.config.embedding_dim, people, frames, prior, name="Transfer Event",
    )
    page = app.page()
    _sign_up(page)
    _open_profile(page, "Move B")
    page.get_by_role("tab", name=re.compile(r"^Photos \(\d+\)$")).click()
    trigger = page.get_by_role("button", name="Move to another person")
    dialog = page.get_by_role("dialog", name="Move photo to another person")

    def start_move():
        trigger.click()
        dialog.get_by_label("Move to", exact=True).click()
        page.get_by_role("option", name=re.compile(r"^Move C")).click()
        dialog.get_by_role("button", name="Move photo", exact=True).click()

    start_move()
    if requires_choice:
        expect(dialog.get_by_text("Transfer Event")).to_be_visible()
        choose_pair = dialog.get_by_label(re.compile(r"^Move (A and Move C|C and Move A)$"))
        expect(choose_pair).to_have_value("")
        move = dialog.get_by_role("button", name="Move photo", exact=True)
        expect(move).to_be_disabled()
        assert store.current_embedding_person_ids([embedding])[embedding] == people["B"]
        dialog.get_by_role("button", name="Cancel").click()
        assert store.current_embedding_person_ids([embedding])[embedding] == people["B"]
        start_move()
        choose_pair.click()
        page.get_by_role("option", name="Exclude", exact=True).click()
        expect(move).to_be_enabled()
        move.click()
    expect(dialog).to_be_hidden()
    expect(page.get_by_text("Face ownership corrected")).to_be_visible()
    assert store.current_embedding_person_ids([embedding])[embedding] == people["C"]
    detail = store.get_encounter_read(oid)
    assert set(detail["participant_ids"]) == {people["A"], people["C"]}
    assert [row["disposition"] for row in detail["relations"]] == ["EXCLUDE" if requires_choice else "INCLUDE"]


def _attach_file(page, *paths):
    page.get_by_role("button", name="Attach Media", exact=True).click()
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Choose photos…", exact=True).click()
    chooser.value.set_files([str(path) for path in paths])


def test_attachment_cancel_restores_exact_opener_after_nested_dialog(app):
    page = app.page()
    _sign_up(page)
    _enroll_from_photo(page, app.tmp, "Attachment owner", "Cancel focus", 81)
    _open_event(page, "Cancel focus")
    for seed, name in ((82, "Attach Media"), (83, "+ Add photos")):
        opener = page.get_by_role("button", name=name, exact=True)
        opener.press("Enter")
        with page.expect_file_chooser() as chooser:
            page.get_by_role("button", name="Choose photos…").press("Enter")
        chooser.value.set_files(str(_image(app.tmp / f"{seed}.png", seed)))
        preview = page.get_by_role("dialog", name="1 photo chosen")
        cancel = preview.get_by_role("button", name="Cancel", exact=True)
        cancel.press("Enter")
        confirm = page.get_by_role("dialog", name="Cancel attaching 1 photo?")
        expect(preview).to_be_hidden()
        confirm.get_by_role("button", name="Keep going").press("Enter")
        expect(cancel).to_be_focused()
        cancel.press("Enter")
        expect(preview).to_be_hidden()
        confirm.get_by_role("button", name="Cancel attachment").press("Enter")
        expect(confirm).to_be_hidden()
        expect(opener).to_be_focused()


def _prepare_attachment_for_completion(page):
    preview = page.get_by_role("dialog", name="1 photo chosen")
    expect(preview.get_by_text("1 face found · will be reviewed")).to_be_visible()
    preview.get_by_role("button", name="Cancel", exact=True).click()
    page.get_by_role("dialog", name="Cancel attaching 1 photo?").get_by_role("button", name="Keep going").click()
    preview.get_by_role("button", name="Review faces").click()
    page.get_by_text(re.compile("^Attaching media to Attachment regression")).wait_for()
    # Issue #122 review: Cancel attachment stays reachable while faces are reviewed (r4 More actions).
    more = page.get_by_role("button", name="More review actions")
    more.click()
    page.get_by_role("menuitem", name="Cancel attachment…").click()
    keep = page.get_by_role("dialog", name=re.compile("^Cancel attaching"))
    keep.get_by_role("button", name="Keep draft").click()
    expect(keep).to_be_hidden()
    expect(more).to_be_focused()
    _new_person_form(page, "Attachment Beta")
    expect(page.get_by_text(re.compile("^1 of 1 faces resolved"))).to_be_visible()
    page.get_by_role("button", name="Continue to Relations").click()
    page.get_by_role("button", name="Include", exact=True).click()
    page.get_by_role("button", name="Check and finish").click()


def _attachment_authority(store, event_id):
    from hashlib import sha256

    event = store.get_encounter_read(event_id)
    files = [
        (row.media_id, sha256(Path(row.media_path).read_bytes()).hexdigest())
        for row in store.list_observation_media(event_id)
    ]
    sightings = {pid: len(store.list_person_sightings(pid)) for pid in event["participant_ids"]}
    with store._connect() as conn:
        counts = [conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in (
            "observations", "observation_face_assignments", "persons", "recognition_details",
            "relationship_evidence", "graph_connections", "operation_journal", "operation_journal_status_history",
        )]
    return event, files, sightings, counts


@pytest.mark.parametrize("variant", ["clean", "lost_response", "lost_response_reload", "older_draft"])
def test_attachment_completion_recovers_only_the_selected_session(served_app, variant):
    from sentriface.api_server import create_server

    page, errors, tmp, server = served_app
    store = server.engine.store
    occasion = "Attachment regression"
    _sign_up(page)
    _enroll_from_photo(page, tmp, "Attachment Alpha", occasion, 110)
    event_id = store.query_encounters(search=occasion)["events"][0]["observation_id"]
    after_original = _attachment_authority(store, event_id)
    photo = _image(tmp / "attachment-regression.png", 112)
    panel = page.get_by_role("heading", name="Attach Media draft")
    dismiss = page.get_by_role("button", name="Dismiss draft", exact=True)
    older_id = ordinary_id = None
    older_draft = variant == "older_draft"

    if older_draft:
        _tab(page, "Review photos")
        with page.expect_response(lambda response: response.url.endswith("/api/queue-scan")) as ordinary:
            page.locator("input[type=file][multiple]:not([webkitdirectory])").first.set_input_files(
                str(_image(tmp / "attachment-unrelated.png", 114)),
            )
        ordinary_id = ordinary.value.json()["session_id"]
        _open_event(page, occasion)
        page.route("**/api/encounter-attach-media", lambda route: route.abort("failed"), times=1)
        with page.expect_response(lambda response: response.url.endswith("/api/queue-scan")) as scanned:
            _attach_file(page, photo)
        older_id = scanned.value.json()["session_id"]
        expect(page.get_by_text("Failed to fetch").first).to_be_visible()
        _tab(page, "Review photos")
        expect(page.get_by_role("button", name="Retry Attach Media")).to_be_visible()

    _open_event(page, occasion)
    _attach_file(page, photo)
    _prepare_attachment_for_completion(page)
    if variant == "clean":
        page.get_by_role("button", name="Back to relationships").click()
        page.get_by_role("button", name="Back to faces").click()
        expect(page.get_by_role("button", name="Event details", exact=True)).to_have_count(0)
        _edit_staged_face(page, queue=True, new_name="Attachment Beta")
        page.reload()
        _tab(page, "Review photos")
        page.get_by_role("button", name="Continue to Relations").click()
        expect(page.get_by_role("button", name="Check and finish")).to_be_disabled()
        page.get_by_role("button", name="Include", exact=True).click()
        page.get_by_role("button", name="Check and finish").click()
        _shot(page, "attach-ready")
    assert _attachment_authority(store, event_id) == after_original

    completion = page.get_by_role("button", name="Complete Review")
    first_reply = {}
    if variant.startswith("lost_response"):
        def lose_reply(route):
            actual = route.fetch()
            first_reply.update(operation=route.request.post_data_json, result=actual.json()["result"])
            assert actual.status == 200
            route.abort("failed")

        page.route("**/api/queue-encounter-complete", lose_reply, times=1)
        completion.click()
        expect(page.get_by_text("Failed to fetch").first).to_be_visible()

    if variant == "lost_response_reload":
        with page.expect_request(lambda req: req.url.endswith("/api/queue-sessions")) as queue_read:
            page.reload()
            _tab(page, "Review photos")
        expect(panel).to_have_count(0)
        expect(completion).to_have_count(0)
        headers = queue_read.value.all_headers()
        auth_headers = {k: v for k, v in headers.items() if k.startswith("x-sentriface-")}
        url = page.url.rstrip("/") + "/api/queue-encounter-complete"
        response = page.request.post(url, data=first_reply["operation"], headers=auth_headers)
        rejected = page.request.post(url, data={**first_reply["operation"], "operation_id": "new-completion"},
                                     headers=auth_headers)
        assert rejected.status == 400
    else:
        with page.expect_response(lambda response: response.url.endswith("/api/queue-encounter-complete")) as completed:
            completion.click()
        response = completed.value
        expect(page.get_by_text("Media attached to the existing Event")).to_be_visible()
        expect(page.get_by_role("button", name="Back to Events")).to_be_visible()
        _tab(page, "Review photos")
        if first_reply:
            assert response.request.post_data_json == first_reply["operation"]
    assert response.status == 200
    result = response.json()["result"]
    assert result["observation_id"] == event_id
    if first_reply:
        assert result == first_reply["result"]
    session_id = response.json()["review"]["session_id"]
    assert store.get_init_session(session_id).status == "closed"
    assert store.list_init_session_media(session_id) == []
    after_attachment = _attachment_authority(store, event_id)
    assert len(after_attachment[1]) == 2
    shown = store.get_encounter_read(event_id)
    assert {face["media_id"] for face in shown["faces"] if face["geometry"]} == {
        item["media_id"] for item in shown["media"]
    }
    assert sorted(after_attachment[2].values()) == [1, 1]
    assert [after - before for before, after in zip(after_original[3], after_attachment[3])] == [0, 1, 1, 1, 1, 1, 1, 2]

    if older_draft:
        expect(page.get_by_text(re.compile("^These photos are already attached to the selected Event"))).to_be_visible()
        expect(dismiss).to_be_visible()
        _shot(page, "attach-already")
    else:
        expect(panel).to_have_count(0)
    _tab(page, "People")
    _tab(page, "Review photos")
    expect(panel).to_have_count(int(older_draft))
    page.reload()
    _tab(page, "Review photos")
    expect(panel).to_have_count(int(older_draft))
    if not older_draft:
        assert _api(page, "/api/queue-sessions")["body"]["sessions"] == []
        assert not errors
        if variant != "clean":
            return

    data_dir, port = server.engine.config.data_dir, server.server_port
    server.shutdown()
    server.server_close()
    restarted = create_server(port=port, data_dir=data_dir, runtime="dev")
    thread = threading.Thread(target=restarted.serve_forever, daemon=True)
    thread.start()
    try:
        page.reload()
        _sign_in(page, "smoke-owner", PASSWORD)
        _tab(page, "Review photos")
        if not older_draft:
            expect(panel).to_have_count(0)
            assert _api(page, "/api/queue-sessions")["body"]["sessions"] == []
            assert _attachment_authority(restarted.engine.store, event_id) == after_attachment
            return
        expect(dismiss).to_be_visible()
        expect(page.get_by_role("button", name="Retry Attach Media")).to_have_count(0)
        expect(page.get_by_role("button", name="Cancel Attach Media")).to_have_count(0)
        snapshot = _api(page, f"/api/queue-encounters?session_id={older_id}")["body"]
        assert snapshot["session_id"] == older_id
        assert snapshot["attachment"]["recovery_state"] == "already_attached"
        assert snapshot["reviews"] == []
        dismiss.click()
        dialog = page.get_by_role("dialog", name="Dismiss this attachment draft?")
        dialog.get_by_role("button", name="Keep draft").click()
        expect(dismiss).to_be_visible()
        dismiss.click()
        with page.expect_response(lambda res: res.request.method == "DELETE" and "/api/queue-session?" in res.url) as deleted:
            dialog.get_by_role("button", name="Dismiss draft").click()
        assert deleted.value.json() == {"deleted": True, "session_id": older_id}
        assert "dismiss_attachment=true" in deleted.value.url
        expect(panel).to_have_count(0)
        assert [s.session_id for s in restarted.engine.store.list_init_sessions()] == [ordinary_id]
        assert restarted.engine.store.list_init_session_media(ordinary_id)
        assert _attachment_authority(restarted.engine.store, event_id) == after_attachment
        assert not errors
    finally:
        restarted.shutdown()
        restarted.server_close()
        thread.join(timeout=10)


def test_mixed_attachment_retries_only_eligible_photos_after_revision_change(served_app):
    page, errors, tmp, server = served_app
    store = server.engine.store
    occasion = "Attachment regression"
    _sign_up(page)
    _enroll_from_photo(page, tmp, "Attachment Alpha", occasion, 110)
    event_id = store.query_encounters(search=occasion)["events"][0]["observation_id"]
    original = store.get_encounter_read(event_id)
    photo = _image(tmp / "attachment-regression.png", 112)
    remaining = _image(tmp / "attachment-pending.png", 115)
    _open_event(page, occasion)

    def correct_before_planning(route):
        store.correct_encounter(event_id, "attachment-browser-correction", expected_revision=original["revision"],
                                event_details={"place_seen": "Revised synthetic site"})
        route.continue_()

    page.route("**/api/encounter-attach-media", correct_before_planning, times=1)
    with page.expect_response(lambda response: response.url.endswith("/api/encounter-attach-media")) as stale:
        _attach_file(page, photo, remaining)
    assert stale.value.status == 400
    older_id = stale.value.request.post_data_json["session_id"]
    expect(page.get_by_text("Event changed; reload it before correcting or attaching media").first).to_be_visible()
    _tab(page, "Review photos")
    expect(page.get_by_role("button", name="Retry Attach Media")).to_be_visible()

    page.reload()
    _open_event(page, occasion)
    _attach_file(page, photo)
    _prepare_attachment_for_completion(page)
    page.get_by_role("button", name="Complete Review").click()
    expect(page.get_by_text("Media attached to the existing Event")).to_be_visible()
    after = _attachment_authority(store, event_id)
    expect(page.get_by_role("button", name="Back to Events")).to_be_visible()
    _tab(page, "Review photos")
    with page.expect_response(lambda response: response.url.endswith("/api/encounter-attach-media")) as retried:
        page.get_by_role("button", name="Retry Attach Media").click()
    assert retried.value.status == 200
    body = retried.value.request.post_data_json
    assert body["session_id"] == older_id
    assert body["expected_revision"] == after[0]["revision"]
    assert len(body["media_ids"]) == 1
    assert body["media_ids"][0] not in {media_id for media_id, _ in after[1]}
    expect(page.get_by_text(re.compile("^Attaching media to Attachment regression"))).to_be_visible()
    assert _attachment_authority(store, event_id) == after
    assert not errors


def test_discard_entire_photo_from_faces(app, multi_face):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    paths = [_wide_image(app.tmp / f"photo-{index}.png", 2, 300 + index) for index in range(2)]
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(paths)
    page.get_by_role("button", name="Confirm Event grouping").click()
    _event_details(page, page.get_by_role("region", name="Event details"), "Discard photo", "Studio")
    page.get_by_role("button", name="More review actions").click()
    page.get_by_role("menuitem", name="Discard photo").click()
    dialog = page.get_by_role("dialog", name="Discard this photo?")
    preview = dialog.get_by_role("img", name="Photo to discard")
    expect(preview).to_be_visible()
    original = preview.get_attribute("src")
    expect(page.locator(".review-image-frame img")).to_have_attribute("src", original)
    selector = dialog.get_by_role("combobox", name="Event photo")
    other = "Photo 2" if selector.input_value() == "Photo 1" else "Photo 1"
    selector.click()
    dialog.get_by_role("option", name=other).click()
    expect(preview).not_to_have_attribute("src", original)
    with page.expect_response(lambda r: r.url.endswith("/api/queue-photo-discard")) as response:
        dialog.get_by_role("button", name="Discard photo", exact=True).click()
    assert response.value.ok
    review = response.value.json()["review"]
    assert len(review["media"]) == 1
    assert len(review["faces"]) == 2
    assert review["media"][0]["media_id"] != response.value.request.post_data_json["media_id"]
    expect(dialog).to_be_hidden()
    page.reload()
    expect(page.get_by_text("Photo 1 of 1", exact=False).first).to_be_visible()
    page.get_by_role("button", name="Discard 1 selected face").click()
    face_dialog = page.get_by_role("dialog", name="Discard 1 selected face?")
    expect(face_dialog.get_by_text("The photos stay in the Event.", exact=False)).to_be_visible()
    face_dialog.get_by_role("button", name="Discard selected").click()
    expect(page.get_by_text("1 face still needs a decision")).to_be_visible()
    page.get_by_role("button", name="Create new person").click()
    _confirm_new_person(page, "Photo survivor")
    page.get_by_role("button", name="Continue to Relations").click()
    page.get_by_role("button", name="Complete Review").click()
    page.get_by_role("button", name="Back to Review photos").click()
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(paths)
    expect(page.get_by_text("Already finalized — excluded")).to_have_count(1)
    expect(page.get_by_text("1 of 2 photos will be reviewed")).to_be_visible()
    page.get_by_role("button", name="Confirm Event grouping").click()
    expect(page.get_by_role("region", name="Event details")).to_be_visible()


def test_regroup_cancel_retry_reload_and_read_only_after_decision(app, multi_face, monkeypatch):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    paths = [str(_wide_image(app.tmp / f"photo-{index}.png", 1, 200 + index)) for index in range(3)]
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(paths)
    page.get_by_role("button", name="Multiple Events", exact=True).click()
    page.get_by_role("button", name="Confirm Event grouping").click()
    form = page.get_by_role("region", name="Event details")
    expect(form).to_be_visible()
    session = _api(page, "/api/queue-sessions")["body"]["sessions"][0]["session_id"]
    read = lambda: _api(page, f"/api/queue-encounters?session_id={session}")["body"]
    before = read()
    _field(form, "Event / occasion").fill("Unconfirmed briefing")
    requests = []
    page.on("request", lambda request: requests.append((request.url, request.post_data)) if request.method == "POST" else None)
    page.get_by_role("button", name="Back to grouping", exact=True).click()
    page.get_by_role("button", name="Leave photo 1 out of this Event", exact=True).click()
    page.get_by_role("button", name="Cancel", exact=True).click()
    assert read() == before
    expect(_field(form, "Event / occasion")).to_have_value("Unconfirmed briefing")
    assert not any("queue-media-selection" in url or "queue-encounters-plan" in url for url, _ in requests)
    _event_details(page, form, "Morning briefing", "Studio")
    page.get_by_role("button", name="Back to grouping", exact=True).click()
    page.get_by_role("button", name="One Event", exact=True).click()
    # Block all inference after the original scan.
    def inference_forbidden(*args, **kwargs):
        raise AssertionError("Repeated model inference during regrouping")
    monkeypatch.setattr(app.server.engine.detector, "detect", inference_forbidden)
    monkeypatch.setattr(app.server.engine.embedder, "encode", inference_forbidden)
    committed = []
    def lost_response(route):
        response = route.fetch()
        assert response.ok
        committed.append(response.json())
        route.abort("failed")
    page.route("**/api/queue-encounters-plan", lost_response, times=1)
    page.get_by_role("button", name="Confirm Event grouping").click()
    expect(page.locator(".batch-grouping [role=alert]")).to_be_visible()
    assert len(committed) == 1
    page.get_by_role("button", name="Confirm Event grouping").click()
    expect(page.get_by_role("heading", name="Group photos by Event", exact=True)).to_be_hidden()
    plans = [json.loads(data) for url, data in requests if "queue-encounters-plan" in url]
    assert plans[-1]["operation_id"] == plans[-2]["operation_id"]
    current = read()
    assert len(current["reviews"]) == 1
    assert len(current["reviews"][0]["faces"]) == 3
    assert current["reviews"][0]["event_details"]["event_occasion"] == "Morning briefing"
    assert not current["reviews"][0]["event_details_complete"]
    page.reload()
    _tab(page, "Review photos")
    expect(_field(form, "Event / occasion")).to_have_value("Morning briefing")
    form.get_by_role("button", name="Confirm Event", exact=True).click()
    expect(form).to_be_hidden()
    page.get_by_role("button", name=re.compile(r"^Discard 1 selected face$")).click()
    dialog = page.get_by_role("dialog", name="Discard 1 selected face?")
    dialog.get_by_role("button", name="Discard selected", exact=True).click()
    page.get_by_role("button", name="View grouping", exact=True).click()
    expect(page.get_by_text("Grouping is read-only because face review has started in this batch.", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Confirm Event grouping")).to_have_count(0)
    expect(page.get_by_role("combobox", name="Event for photo-0.png")).to_have_count(0)
    page.get_by_role("button", name="Back to review").click()


def _assert_notification_clear(target, scroll=False):
    if scroll:
        target.evaluate("element => element.scrollIntoView({block: 'center'})")
    expect(target).to_be_in_viewport(ratio=1)
    assert target.evaluate("""element => {
        const rect = element.getBoundingClientRect();
        return [.12, .5, .88].every(x => [.25, .5, .75].every(y =>
            element.contains(document.elementFromPoint(rect.x + x * rect.width, rect.y + y * rect.height))));
    }"""), target


@pytest.mark.parametrize("height, theme", [(700, "light"), (700, "dark"), (760, "light"), (760, "dark")])
@pytest.mark.parametrize("position", ["heading", "footer"])
def test_compact_grouping_docks_saved_notifications(app, multi_face, height, theme, position):
    page = app.page()
    _sign_up(page)
    preferred = {"x": 0, "y": 0.265} if position == "heading" else {"x": 1, "y": 0.99}
    page.evaluate("([key, value]) => localStorage.setItem(key, JSON.stringify(value))", [TOAST_KEY, preferred])
    page.reload()
    page.set_viewport_size({"width": 800, "height": height})
    _tab(page, "Review photos")
    theme_switch = page.get_by_role("button", name=f"Switch to {theme} mode")
    if theme_switch.count():
        theme_switch.click()
    expect(page.locator("html")).to_have_attribute("data-mantine-color-scheme", theme)
    filenames = ("lobby-1452.jpg", "carpark-east.jpg", "visitor-desk.jpg")
    paths = [str(_wide_image(app.tmp / name, 1, 200 + index)) for index, name in enumerate(filenames)]
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(paths)
    page.get_by_role("button", name="Multiple Events", exact=True).click()
    page.get_by_role("button", name="Confirm Event grouping").click()
    form = page.get_by_role("region", name="Event details")
    _event_details(page, form, "Morning briefing", "Studio")
    page.get_by_role("button", name="Back to grouping", exact=True).click()
    _clear_toasts(page)

    stack = page.locator(".sentriface-toast-stack[data-position='top-right']")
    notices = page.locator(TOAST)
    notice = notices.filter(has_text=PASSWORD_NOTICE)
    reset = page.get_by_role("button", name="Move messages back to the top right")
    steps = page.locator(".review-steps")
    stage = page.locator(".batch-stage-content")
    heading = page.get_by_role("heading", name="Group photos by Event", exact=True)
    confirm = page.get_by_role("button", name="Confirm Event grouping")
    cancel = page.get_by_role("button", name="Cancel", exact=True)

    def assert_docked():
        expect(stack).to_have_attribute("data-drag-locked", "true")
        expect(stack).to_have_attribute("data-review-dock", "true")
        expect(reset).to_have_count(0)
        page.wait_for_function("""() => {
            const stack = document.querySelector('.sentriface-toast-stack[data-position="top-right"]').getBoundingClientRect();
            const steps = document.querySelector('.review-steps').getBoundingClientRect();
            const content = document.querySelector('.batch-stage-content').getBoundingClientRect();
            return stack.height > 0 && steps.bottom <= stack.top && stack.bottom <= content.top;
        }""")
        _assert_notification_clear(steps)
        for button in (cancel, confirm):
            _assert_notification_clear(button)
            button.click(trial=True)
        assert page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", TOAST_KEY) == preferred

    def assert_saved_restored():
        expect(stack).not_to_have_attribute("data-drag-locked", "true")
        expect(reset.first).to_be_visible()
        page.wait_for_function("""saved => {
            const rect = document.querySelector('.sentriface-toast-stack[data-position="top-right"]').getBoundingClientRect();
            const edge = saved.x === 0 ? rect.left : innerWidth - rect.right;
            const y = saved.y < .5 ? rect.top : rect.bottom;
            return rect.height > 0 && Math.abs(edge - 16) < 2 && Math.abs(y - saved.y * innerHeight) < 3;
        }""", arg=preferred)

    _password_notice(page)
    expect(notice).to_be_visible()
    assert_docked()
    _assert_notification_clear(heading)
    _assert_notification_clear(page.get_by_role("button", name="Multiple Events", exact=True))
    for path in paths:
        selector = page.get_by_role("combobox", name=f"Event for {Path(path).name}", exact=True)
        _assert_notification_clear(selector, scroll=True)
        selector.click(trial=True)
    stage.evaluate("element => element.scrollTop = 0")

    # Attempts to drag in the protected workspace leave its position and preference intact.
    notice.hover(position={"x": 52, "y": 24})
    page.mouse.down()
    page.mouse.move(740, height - 20, steps=6)
    page.mouse.up()
    page.evaluate("window.getSelection().removeAllRanges()")
    assert_docked()
    if position == "heading":
        _shot(page, f"compact-regrouping-800x{height}-{theme}")

    # Two concurrent request notices exercise the shared scrollable stack.
    _clear_toasts(page)
    _password_notice(page)
    _password_notice(page, "Could not update the password")
    expect(notices).to_have_count(2)
    page.mouse.move(26, height - 30)
    assert_docked()
    _assert_notification_clear(heading)
    page.get_by_role("button", name="One Event", exact=True).click()
    details = page.get_by_text("Confirm Event details after regrouping", exact=True)
    source = page.get_by_role("combobox", name="Event 1 details", exact=True)
    _assert_notification_clear(details, scroll=True)
    _assert_notification_clear(source, scroll=True)
    source.click(trial=True)
    assert_docked()
    if position == "footer":
        _shot(page, f"compact-reconfirmation-800x{height}-{theme}")
    for visible_notice in notices.all():
        close = visible_notice.locator(".mantine-Notification-closeButton")
        close.focus()
        expect(close).to_be_focused()
        _assert_notification_clear(close, scroll=True)

    # Keep the stack in use across repeated resizes and cancel a drag on entering compact mode.
    _clear_toasts(page)
    _password_notice(page)
    expect(notice).to_be_visible()
    for _ in range(2):
        page.set_viewport_size({"width": 1200, "height": 900})
        expect(stack).not_to_have_attribute("data-drag-locked", "true")
        notice.hover(position={"x": 52, "y": 24})
        page.mouse.down()
        page.mouse.move(600, 400, steps=6)
        expect(stack).to_have_attribute("data-dragging", "true")
        page.set_viewport_size({"width": 800, "height": height})
        expect(stack).not_to_have_attribute("data-dragging", "true")
        page.mouse.move(730, 460)
        page.mouse.up()
        assert_docked()
    cancel.click()
    expect(heading).to_be_hidden()
    page.get_by_role("button", name="Back to grouping", exact=True).click()
    assert_docked()
    page.get_by_role("button", name="Cancel", exact=True).click()
    _tab(page, "People")
    assert_saved_restored()



@pytest.mark.parametrize("width, height, theme", [(800, 700, "light"), (1280, 800, "dark"), (1440, 900, "light")])
@pytest.mark.parametrize("position", ["default", "footer", "heading"])
def test_saved_notification_position_never_covers_review_controls(app, multi_face, width, height, theme, position):
    page = app.page()
    _sign_up(page)
    preferred = {"default": None, "footer": {"x": 1, "y": 0.99}, "heading": {"x": 0, "y": 0.12}}[position]
    if preferred:
        page.evaluate("([key, value]) => localStorage.setItem(key, JSON.stringify(value))", [TOAST_KEY, preferred])
    page.reload()
    page.set_viewport_size({"width": width, "height": height})
    page.get_by_role("button", name=re.compile("^Switch to (light|dark) mode$")).wait_for()
    theme_switch = page.get_by_role("button", name=f"Switch to {theme} mode")
    if theme_switch.count():
        theme_switch.click()
    expect(page.locator("html")).to_have_attribute("data-mantine-color-scheme", theme)
    stack = page.locator(".sentriface-toast-stack[data-position='top-right']")
    notices = page.locator(TOAST)

    def assert_clear(*names, stacked=False):
        _clear_toasts(page)
        _password_notice(page)
        if stacked:
            _password_notice(page, "Could not update the password")
            expect(notices).to_have_count(2)
            page.mouse.move(width / 2, 4)
        page.wait_for_timeout(300)
        controls = [page.get_by_role("button", name=name, exact=True).first for name in names]
        _assert_notification_clear(page.locator(".review-steps"))
        for control in controls:
            _assert_notification_clear(control, scroll=True)
            control.click(trial=True)
        assert page.evaluate("key => JSON.parse(localStorage.getItem(key))", TOAST_KEY) == preferred

    # Check a Photo: faces, Relationships and Check and finish, with stacked notices and resizing.
    _check_photo(page, _wide_image(app.tmp / "pair.png", 2, 300), occasion="Placement check", location="Pune")
    assert_clear("Create new person", "Event details")
    for index, name in enumerate(("Placement Alpha", "Placement Beta"), 1):
        page.get_by_role("button", name=re.compile(f"^Face {index} ·")).click()
        _new_person_form(page, name)
    page.get_by_role("button", name="Review decisions").click()
    assert_clear("Include", "Back to faces")
    page.get_by_role("button", name="Include", exact=True).click()
    page.get_by_role("button", name="Check and finish").click()
    assert_clear("Complete Review", "Back to relationships", stacked=True)
    for size in ({"width": 800, "height": 760}, {"width": 1366, "height": 768}, {"width": width, "height": height}):
        page.set_viewport_size(size)
        for name in ("Complete Review", "Back to relationships"):
            _assert_notification_clear(page.get_by_role("button", name=name, exact=True))
    if position == "footer":
        _shot(page, f"placement-check-finish-{width}x{height}-{theme}")

    page.get_by_role("button", name="Complete Review", exact=True).click()
    page.get_by_role("button", name="Check another photo").wait_for()

    # Review Photos: grouping, Event details and reconfirmation.
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files([
        str(_wide_image(app.tmp / "placement-first.png", 2, 310)),
        str(_wide_image(app.tmp / "placement-second.png", 1, 311)),
    ])
    page.get_by_role("button", name="Multiple Events", exact=True).click()
    assert_clear("Confirm Event grouping", "One Event")
    page.get_by_role("button", name="Confirm Event grouping").click()
    form = page.get_by_role("region", name="Event details")
    assert_clear("Back to grouping", "Confirm Event")
    if position == "heading":
        _shot(page, f"placement-event-details-{width}x{height}-{theme}")
    _event_details(page, form, "Placement batch", "Lobby")
    page.get_by_role("button", name="Back to grouping", exact=True).click()
    page.get_by_role("button", name="One Event", exact=True).click()
    assert_clear("Confirm Event grouping", "Cancel", stacked=True)
    page.get_by_role("button", name="Cancel", exact=True).click()
    assert_clear("Create new person", "Event details")
    for index, name in enumerate(("Batch Alpha", "Batch Beta"), 1):
        page.get_by_role("button", name=re.compile(f"^Photo 1, face {index} ·")).click()
        _new_person_form(page, name)
    page.get_by_role("button", name="Continue to Relations").click()
    assert_clear("Include", "Back to faces")
    page.get_by_role("button", name="Include", exact=True).click()
    page.get_by_role("button", name="Check and finish").click()
    assert_clear("Complete Review", "Back to relationships")

    # The active notification returns to its saved position when the review closes.
    _tab(page, "People")
    expect(notices.filter(has_text=PASSWORD_NOTICE)).to_be_visible()
    expect(stack).not_to_have_attribute("data-review-dock", "true")
    if preferred:
        page.wait_for_function("""saved => {
            const rect = document.querySelector('.sentriface-toast-stack[data-position="top-right"]').getBoundingClientRect();
            const edge = saved.x === 0 ? rect.left : innerWidth - rect.right;
            const y = saved.y < .5 ? rect.top : rect.bottom;
            return Math.abs(edge - 16) < 2 && Math.abs(y - saved.y * innerHeight) < 3;
        }""", arg=preferred)

    # Attach Media: faces, Relationships and Check and finish for a saved Event.
    _open_event(page, "Placement check")
    _attach_file(page, _wide_image(app.tmp / "placement-attach.png", 1, 320))
    page.get_by_role("button", name="Review faces").click()
    assert_clear("Create new person")
    _new_person_form(page, "Placement Gamma")
    page.get_by_role("button", name="Continue to Relations").click()
    assert_clear("Include all pairs", "Back to faces")
    page.get_by_role("button", name="Include all pairs").click()
    page.get_by_role("button", name="Check and finish").click()
    assert_clear("Complete Review", "Back to relationships", stacked=True)
    if position == "footer":
        _shot(page, f"placement-attach-finish-{width}x{height}-{theme}")

    # Dragging slides along the protected footer instead of covering it.
    complete = page.get_by_role("button", name="Complete Review", exact=True)
    _clear_toasts(page)
    _password_notice(page)
    notice = notices.filter(has_text=PASSWORD_NOTICE)
    expect(notice).to_be_visible()
    target = complete.bounding_box()
    notice.hover(position={"x": 52, "y": 24})
    page.mouse.down()
    page.mouse.move(target["x"] + target["width"] / 2, target["y"] + target["height"] / 2, steps=12)
    expect(stack).to_have_attribute("data-dragging", "true")
    _assert_notification_clear(complete)
    page.mouse.up()
    page.evaluate("window.getSelection().removeAllRanges()")
    _assert_notification_clear(complete)
    complete.click(trial=True)


def test_stale_grouping_keeps_editor_and_supports_reload(app, multi_face):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files([
        str(_wide_image(app.tmp / f"stale-{index}.png", 1, 50 + index)) for index in range(2)
    ])
    page.get_by_role("button", name="Confirm Event grouping").click()
    page.get_by_role("button", name="Back to grouping", exact=True).click()
    session = _api(page, "/api/queue-sessions")["body"]["sessions"][0]["session_id"]
    review = _api(page, f"/api/queue-encounters?session_id={session}")["body"]["reviews"][0]
    app.server.engine.store.save_encounter_review_event(review["review_id"], {"date": "2026-12-03", "event_occasion": "Changed elsewhere"})
    page.get_by_role("button", name="Multiple Events").click()
    page.get_by_role("combobox", name="Event for stale-1.png", exact=True).click()
    page.get_by_role("option", name="Event 2", exact=True).click()
    page.get_by_role("button", name="Confirm Event grouping").click()
    expect(page.locator(".batch-grouping [role=alert]")).to_contain_text("This batch changed")
    page.get_by_role("button", name="Reload grouping").click()
    expect(page.get_by_role("heading", name="Group photos by Event", exact=True)).to_be_hidden()
    assert len(app.server.engine.store.list_init_session_encounter_reviews(session)) == 1


def test_unconfirmed_details_follow_only_the_chosen_waiting_event_across_reload(app, multi_face):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files([
        str(_wide_image(app.tmp / f"partial-{index}.png", 1, 80 + index)) for index in range(2)
    ])
    page.get_by_role("button", name="Confirm Event grouping").click()
    form = page.get_by_role("region", name="Event details")
    _field(form, "Event / occasion").fill("Partial briefing")
    page.get_by_role("button", name="Back to grouping", exact=True).click()
    page.get_by_role("button", name="Multiple Events").click()
    page.locator(".batch-allocation .mantine-Select-input").last.click()
    page.get_by_role("option", name="Event 2", exact=True).click()
    page.get_by_role("combobox", name="Event 1 details", exact=True).click()
    page.get_by_role("option", name="Enter new Event details", exact=True).click()
    expect(page.get_by_role("combobox", name="Event 2 details")).to_have_value("From Event 1 · Partial briefing")
    page.get_by_role("button", name="Confirm Event grouping").click()
    expect(_field(form, "Event / occasion")).to_have_value("")
    session = _api(page, "/api/queue-sessions")["body"]["sessions"][0]["session_id"]
    first, second = app.server.engine.store.list_init_session_encounter_reviews(session)
    assert not first["event_details_complete"] and not second["event_details_complete"]
    app.server.engine.store.cancel_photo_review(first["review_id"])
    page.reload()
    _tab(page, "Review photos")
    expect(_field(form, "Event / occasion")).to_have_value("Partial briefing")


def test_second_regroup_keeps_confirmed_details_over_superseded_partial_form(app, multi_face):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files([
        str(_wide_image(app.tmp / f"revision-{index}.png", 1, 210 + index)) for index in range(2)
    ])
    confirm = page.get_by_role("button", name="Confirm Event grouping")
    regroup = page.get_by_role("button", name="Back to grouping", exact=True)
    form = page.get_by_role("region", name="Event details")
    confirm.click()
    _field(form, "Event / occasion").fill("Early draft")
    regroup.click()
    page.get_by_role("button", name="Multiple Events").click()
    page.locator(".batch-allocation .mantine-Select-input").last.click()
    page.get_by_role("option", name="Event 2", exact=True).click()
    confirm.click()
    expect(_field(form, "Event / occasion")).to_have_value("Early draft")
    _event_details(page, form, "Confirmed title", "Reception")
    regroup.click()
    page.get_by_role("button", name="One Event", exact=True).click()
    confirm.click()
    expect(_field(form, "Event / occasion")).to_have_value("Confirmed title")


def test_check_receipt_recovers_committed_pair_after_lost_completion_response(app, multi_face):
    page = app.page()
    _sign_up(page)
    _check_photo(page, _wide_image(app.tmp / "pair-receipt.png", 2, 144), occasion="Pair at reception")
    for index, name in enumerate(("Visitor One", "Visitor Two"), start=1):
        page.get_by_role("button", name=re.compile(f"^Face {index} ·")).click()
        _new_person_form(page, name)
    page.get_by_role("button", name="Review decisions").click()
    page.get_by_role("button", name="Include", exact=True).click()
    page.get_by_role("button", name="Check and finish").click()
    completions = []

    def drop_response(route):
        response = route.fetch()
        assert response.ok
        completions.append(response.json())
        route.abort("failed")

    page.route("**/api/photo-review-complete", drop_response)
    with page.expect_event("requestfailed", predicate=lambda r: r.url.endswith("/api/photo-review-complete")):
        page.get_by_role("button", name="Complete Review").click()
    page.reload()
    receipt = page.get_by_role("region", name="Saved Event")
    expect(receipt).to_contain_text("“Pair at reception” was saved with 2 people recorded.")
    for name in ("Visitor One", "Visitor Two"):
        expect(receipt.get_by_role("button", name=name, exact=True)).to_be_enabled()
    assert len(completions) == 1
    assert len(app.server.engine.query_encounters()["events"]) == 1
    receipt.get_by_role("button", name="Check another photo").click()
    expect(page.get_by_role("button", name="Choose a photo…")).to_be_visible()


@pytest.mark.parametrize(("width", "condition"), [
    *((width, condition) for width in (1440, 620, 390) for condition in ("focus-moved", "graph-revision")),
    (620, "compact-autofocus"),
    (390, "compact-autofocus"),
])
def test_world_connections_returns_to_source_event_control(app, width, condition):
    from sentriface.graph_service import GlobalIdentityGraphService

    store = app.server.engine.store
    people = [store.create_person(name) for name in ("Focus origin", "Focus witness")]
    for index, title in enumerate(("Focus source Event", "Other source Event")):
        event = store.create_observation(
            f"focus-event-{index}", observed_at=f"2026-10-{index + 1:02}T09:00:00+00:00",
            location="Focus meeting room", context={"occasion": title},
            participant_ids=[person.person_id for person in people],
        )
        store._finalize_observation_without_graph_evidence(event.observation_id, f"focus-finalize-{index}")
        GlobalIdentityGraphService(store).record_observation_evidence(event.observation_id, f"focus-evidence-{index}")

    page = app.page()
    page.set_viewport_size({"width": width, "height": 850})
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".world-person-row", has_text="Focus origin").click()
    proof = page.locator(".world-proof-body:visible")
    profile = proof.locator(".world-person-shell")
    profile.locator(".world-person-collection-bar label", has_text="Events").click()
    profile.locator(".world-person-event-row", has_text="Focus source Event").click()
    profile.get_by_role("button", name="Open Event", exact=True).click()
    trigger = proof.locator(".world-proof-event-action").get_by_role("button", name="Open Event", exact=True)
    original = trigger.element_handle()
    if condition == "focus-moved":
        pending = []
        page.route(re.compile(r"/api/encounter\?observation_id="), lambda route: pending.append(route), times=1)
        with page.expect_request(lambda request: "/api/encounter?observation_id=" in request.url):
            trigger.press("Enter")
        page.keyboard.press("Tab")
        expect(trigger).not_to_be_focused()
        pending[0].continue_()
    else:
        trigger.press("Enter")

    events = page.get_by_role("main", name="Events", exact=True)
    expect(events.get_by_role("heading", name="Focus source Event")).to_be_visible()
    if condition != "focus-moved":
        revision = store.get_graph_revision()
        store.create_person("Unrelated graph revision")
        assert store.get_graph_revision() != revision
    if condition == "compact-autofocus":
        # Schedule a late focus-trap pass before the compact dialog is settled.
        page.evaluate("""() => {
          const waitForEnteringDialog = () => {
            const dialog = document.querySelector('.world-proof-dialog');
            if (document.querySelector('main[aria-label="World"]') && dialog?.getClientRects().length) {
              requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(() => {
                const fallback = dialog.querySelector('.world-proof-header button');
                fallback.focus();
                window.compactAutofocusApplied = document.activeElement === fallback;
              }, 30)));
            } else {
              requestAnimationFrame(waitForEnteringDialog);
            }
          };
          requestAnimationFrame(waitForEnteringDialog);
        }""")
    page.get_by_role("button", name="Back to World", exact=True).click()
    if condition != "focus-moved":
        expect(page.get_by_text("World changed. Supporting records were reopened from the current snapshot.")).to_be_visible()
        assert not original.evaluate("node => node.isConnected")
    if condition == "compact-autofocus":
        page.wait_for_function("() => window.compactAutofocusApplied === true")
    expect(trigger).to_be_focused()


@pytest.mark.parametrize("width", [1440, 620, 390])
def test_world_bounded_overview_evidence_event_return(app, width):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    people = {label: store.create_person(f"World {label}").person_id for label in "AB"}
    for title in ["First rehearsal", "Second rehearsal"]:
        finalize_move_event(store, app.tmp, app.server.config.embedding_dim, people,
                            ["AB"], {"AB": "INCLUDE"}, name=title)
    page = app.page()
    _sign_up(page)
    narrow = width < 800
    if narrow:
        page.set_viewport_size({"width": width, "height": 850})
    reads = []
    page.on("request", lambda request: reads.append(request.url) if "/api/world-graph?" in request.url else None)
    revision = store.get_graph_revision()
    _tab(page, "World")
    graph = page.locator("svg[aria-label='World relationship canvas']")
    expect(graph).to_have_count(1)
    expect(page.locator(".explore-inspector")).to_have_count(0)
    expect(page.locator(".explore-record[aria-pressed=true]")).to_have_count(0)
    assert all("view=EXPLORE" in url for url in reads)
    if not narrow:
        for theme in ("light", "dark"):
            switch = page.get_by_role("button", name=f"Switch to {theme} mode")
            if switch.count():
                switch.click()
            expect(page.locator("html")).to_have_attribute("data-mantine-color-scheme", theme)
            control = page.get_by_role("button", name="Clusters", exact=True)
            expect(control).to_have_attribute("aria-pressed", "true")
            assert _rendered_contrast(control.locator(".mantine-Button-label"))["ratio"] >= 4.5
            switch = page.get_by_role("switch", name="Weaker links in view")
            expect(switch).to_be_checked()
            assert _rendered_contrast(page.locator(".explore-weaker-control .mantine-Switch-label"))["ratio"] >= 4.5
            summary = page.get_by_text("Applied · Seen together · Minimum 2", exact=True)
            expect(summary).to_be_visible()
            assert _rendered_contrast(summary)["ratio"] >= 4.5
            stroke = graph.locator(".explore-edge[data-weak=false] line:not(.explore-edge-hit)").first
            expect(stroke.locator("..")).to_be_visible()
            assert _rendered_contrast(stroke, "stroke")["ratio"] >= 3
    if narrow:
        # ResizeObserver updates the camera after the compact canvas is laid out.
        page.wait_for_function("""() => {
          const canvas = document.querySelector('svg[aria-label="World relationship canvas"]');
          const bounds = canvas.parentElement.getBoundingClientRect();
          const camera = canvas.viewBox.baseVal;
          return Math.abs(camera.width / camera.height - bounds.width / bounds.height) < 0.01;
        }""")
    original = graph.get_attribute("viewBox")
    page.get_by_role("button", name="Zoom in", exact=True).click()
    expect(graph).not_to_have_attribute("viewBox", original)
    zoomed = graph.get_attribute("viewBox")
    edge = graph.locator(".explore-edge").first
    edge.focus()
    page.keyboard.press("Enter")
    inspector = page.locator(".explore-inspector")
    if narrow:
        page.get_by_role("button", name="Fit to view", exact=True).click()
        expect(graph).to_have_attribute("viewBox", original)
        page.get_by_role("button", name="Zoom in", exact=True).click()
    inspector.get_by_role("button", name="Close inspector").click()
    expect(graph).to_have_attribute("viewBox", zoomed)
    edge.focus()
    page.keyboard.press("Enter")
    source = inspector.get_by_role("button", name=re.compile("First rehearsal"))
    expect(inspector.get_by_text("Source Events", exact=True)).to_be_visible()
    expect(inspector.get_by_role("button", name=re.compile("Second rehearsal"))).to_be_visible()
    source.click()
    expect(page.get_by_role("heading", name="First rehearsal")).to_be_visible()
    page.get_by_role("button", name="Back to World", exact=True).click()
    expect(source).to_be_focused()
    inspector.get_by_role("button", name="Inspect supporting proof").click()
    proof = page.get_by_role("dialog" if narrow else "region", name="World supporting proof")
    expect(proof).to_be_visible()
    proof.get_by_role("button", name=re.compile(r"Seen together", re.I)).first.click()
    expect(proof.locator('[data-world-level=EVIDENCE]')).to_be_visible()
    expect(proof.get_by_text("Originally recorded people", exact=True)).to_be_visible()
    expect(proof.get_by_text("People after corrections", exact=True)).to_be_visible()
    assert not re.search(r"CO_OBSERVED|NOTE_REFERENCE|MANUAL_ASSOCIATION|Raw endpoints", proof.inner_text())
    proof.get_by_role("button", name="Open Event", exact=True).click()
    page.get_by_role("button", name="Back to World", exact=True).click()
    expect(proof.locator('[data-world-level=EVIDENCE]')).to_be_visible()
    expect(proof.get_by_role("button", name="Open Event", exact=True)).to_be_focused()
    proof.get_by_role("button", name="Relationship", exact=True).click()
    expect(proof.get_by_role("button", name="Next proof page")).to_be_visible()
    proof.get_by_role("button", name="Close proof").click()
    expect(proof).to_be_hidden()
    expect(inspector.get_by_role("button", name="Inspect supporting proof")).to_be_focused()
    assert store.get_graph_revision() == revision

    if not narrow:
        inspector.get_by_role("button", name="Inspect supporting proof").click()
        proof.get_by_role("button", name=re.compile(r"Seen together", re.I)).first.click()
        proof.get_by_role("button", name="Open Event", exact=True).click()
        store.create_person("New identity outside this relationship")
        assert store.get_graph_revision() != revision
        with page.expect_response(lambda response: "/api/graph-revision?" in response.url):
            page.get_by_role("button", name="Back to World", exact=True).click()
        expect(page.get_by_text("World changed. Supporting records were reopened from the current snapshot.")).to_be_visible()
        expect(proof.locator('[data-world-level=EVIDENCE]')).to_be_visible()
        expect(proof.get_by_role("button", name="Open Event", exact=True)).to_be_enabled()
        proof.get_by_role("button", name="Open Event", exact=True).click()
        correction = _correct_occasion(page, "Revised rehearsal")
        correction.get_by_role("button", name=re.compile("^Save")).click()
        expect(correction).to_be_hidden()
        _tab(page, "World")
        expect(page.get_by_text("World changed. The previous evidence is unavailable in this scope.")).to_be_visible()
        expect(proof.locator('[aria-current=page]')).to_have_text("Relationship")
        expect(proof.get_by_role("button", name="Next proof page")).to_be_visible()


def test_world_explore_paging_keeps_keyboard_focus(app):
    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    people = [store.create_person(name) for name in ("First", "Second", "Third")]
    observe(store, "first-meeting", people)
    observe(store, "second-meeting", people)
    page = app.page()
    _sign_up(page)
    # Keep real scope, cursors and terminal pages while using a small fixture.
    page.route("**/api/world-graph?*", lambda route: route.continue_(url=route.request.url
               .replace("people_limit=25", "people_limit=1").replace("relationship_limit=50", "relationship_limit=1")))
    _tab(page, "World")
    for suffix, level in ((" members page", "CLUSTER"), (" relationships page", "CLUSTER"), ("", "WORLD_SCOPE")):
        if level == "WORLD_SCOPE":
            page.get_by_role("button", name="Recently seen", exact=True).click()
        forward = page.get_by_role("button", name=f"Next{suffix}", exact=True)
        back = page.get_by_role("button", name=f"Previous{suffix}", exact=True)
        expect(forward).to_be_enabled()
        forward.focus()
        for expected in (forward, back):
            with page.expect_response(lambda response: f"level={level}&" in response.url):
                page.keyboard.press("Enter")
            expect(expected).to_be_focused()
        for expected in (back, forward):
            with page.expect_response(lambda response: f"level={level}&" in response.url):
                page.keyboard.press("Enter")
            expect(expected).to_be_focused()


@pytest.mark.parametrize(("width", "height"), [(500, 352), (390, 320)])
def test_short_compact_explore_keeps_camera_controls_clickable(app, width, height):
    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    people = [store.create_person(name) for name in ("First", "Second")]
    observe(store, "first-meeting", people)
    observe(store, "second-meeting", people)
    page = app.page()
    _sign_up(page)
    page.set_viewport_size({"width": width, "height": height})
    _tab(page, "World")
    canvas = page.locator("svg[aria-label='World relationship canvas']")
    expect(canvas.locator(".explore-node")).to_have_count(2)
    # The graph can render before ResizeObserver fits the compact canvas.
    page.wait_for_function("""() => {
        const canvas = document.querySelector('svg[aria-label="World relationship canvas"]');
        if (!canvas?.clientHeight) return false;
        const { width, height } = canvas.viewBox.baseVal;
        return Math.abs(width / height - canvas.clientWidth / canvas.clientHeight) < 0.04;
    }""")
    initial = canvas.get_attribute("viewBox")
    assert initial
    zoom = page.get_by_role("button", name="Zoom in", exact=True)
    expect(zoom).to_be_in_viewport(ratio=1)
    zoom.click()
    expect(canvas).not_to_have_attribute("viewBox", initial)
    fit = page.get_by_role("button", name="Fit to view", exact=True)
    expect(fit).to_be_in_viewport(ratio=1)
    fit.click()
    expect(canvas).to_have_attribute("viewBox", initial)


def test_world_criteria_remain_available_after_cancelled_discovery(app):
    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    people = [store.create_person(name) for name in ("First", "Second")]
    for meeting in ("first-meeting", "second-meeting"):
        observe(store, meeting, people)
    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    expect(page.locator(".explore-record").first).to_be_visible()

    pending = []
    request = re.compile(r"/api/world-graph\?.*collection=MOST_FREQUENTLY_SEEN")
    page.route(request, lambda route: pending.append(route), times=1)
    with page.expect_request(request):
        page.get_by_role("button", name="Frequent", exact=True).click()
    expect(page.get_by_label("Processing World")).to_be_visible()
    assert len(pending) == 1
    page.get_by_role("button", name="Clusters", exact=True).click()
    page.get_by_role("button", name="Increase minimum evidence strength").click()
    apply = page.get_by_role("button", name="Apply", exact=True)
    expect(apply).to_be_enabled()
    expect(page.get_by_role("button", name="Reset", exact=True)).to_be_enabled()
    apply.click()
    expect(page.get_by_text("Applied · Seen together · Minimum 3", exact=True)).to_be_visible()


def test_world_portraits_and_later_page_ancillary_navigation(app):
    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    portrait_person = store.create_person("AAA Portrait")
    missing_person = store.create_person("MMM Missing")
    other = store.create_person("ZZZ Other")
    image = _image(app.tmp / "world-portrait.jpg", 91)
    store.add_embedding(portrait_person.person_id, (1.0, *([0.0] * 511)), 0.9, source_image=str(image))
    store.add_embedding(missing_person.person_id, (0.9, *([0.0] * 511)), 0.9, source_image=str(app.tmp / "missing-world-portrait.jpg"))
    observe(store, "portrait-meeting", [portrait_person, missing_person, other])
    page = app.page()
    _sign_up(page)
    page.route("**/api/world-graph?*", lambda route: route.continue_(url=route.request.url
               .replace("people_limit=25", "people_limit=1")))
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()

    row = page.locator(".world-person-row", has_text="AAA Portrait")
    expect(row).to_be_visible()
    portrait = row.locator("img")
    expect(portrait).to_be_visible()
    expect(portrait).to_have_attribute("src", re.compile(r"/media\?path=.*world-portrait\.jpg"))
    _shot(page, "world-portrait-connections")

    page.get_by_role("button", name="Next authoritative page", exact=True).click()
    missing_row = page.locator(".world-person-row", has_text="MMM Missing")
    expect(missing_row).to_be_visible()
    expect(missing_row.locator("img")).to_have_count(0)
    expect(missing_row).to_contain_text("MM")

    page.get_by_role("button", name="Next authoritative page", exact=True).click()
    expect(page.get_by_text("1 clusters in scope")).to_be_visible()
    expect(page.get_by_text("Not loaded on this People page", exact=False)).to_be_visible()
    expect(page.get_by_text("No evidence-connected clusters")).to_have_count(0)
    _shot(page, "world-ancillary-not-requested")
    page.get_by_role("button", name="Open clusters", exact=True).click()
    expect(page.locator(".world-cluster-row").first).to_be_visible()


def test_connections_paging_keeps_keyboard_focus(app):
    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    people = [store.create_person(name) for name in ("First", "Second", "Third")]
    observe(store, "meeting", people)
    page = app.page()
    _sign_up(page)
    page.route("**/api/world-graph?*", lambda route: route.continue_(url=route.request.url
               .replace("people_limit=25", "people_limit=1")))
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    forward = page.get_by_role("button", name="Next authoritative page", exact=True)
    back = page.get_by_role("button", name="Previous authoritative page", exact=True)
    expect(forward).to_be_enabled()
    forward.focus()
    for expected in (forward, back):
        with page.expect_response(lambda response: "level=WORLD_SCOPE&" in response.url):
            page.keyboard.press("Enter")
        expect(expected).to_be_focused()
    for expected in (back, forward):
        with page.expect_response(lambda response: "level=WORLD_SCOPE&" in response.url):
            page.keyboard.press("Enter")
        expect(expected).to_be_focused()


def test_relationship_proof_paging_keeps_keyboard_focus(app):
    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    people = [store.create_person(name) for name in ("Proof One", "Proof Two")]
    for index in range(3):
        observe(store, f"proof-{index}", people)
    page = app.page()
    _sign_up(page)
    page.route("**/api/world-graph?*", lambda route: route.continue_(url=route.request.url
               .replace("evidence_limit=25", "evidence_limit=1")))
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".mantine-SegmentedControl-label", has_text="Relationships").click()
    page.locator(".world-relationship-row").first.click()
    forward = page.get_by_role("button", name="Next proof page", exact=True)
    back = page.get_by_role("button", name="Previous proof page", exact=True)
    expect(forward).to_be_enabled()
    forward.focus()
    for expected in (forward, back):
        with page.expect_response(lambda response: "level=EVIDENCE&" in response.url):
            page.keyboard.press("Enter")
        expect(expected).to_be_focused()
        expect(expected).to_be_enabled()
    for expected in (back, forward):
        with page.expect_response(lambda response: "level=EVIDENCE&" in response.url):
            page.keyboard.press("Enter")
        expect(expected).to_be_focused()
        expect(expected).to_be_enabled()


def test_connections_relationship_source_event_returns_to_proof(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    people = {label: store.create_person(f"Connection {label}").person_id for label in "AB"}
    finalize_move_event(store, app.tmp, app.server.config.embedding_dim, people,
                        ["AB"], {"AB": "INCLUDE"}, name="Connections source")
    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".mantine-SegmentedControl-label", has_text="Relationships").click()
    page.locator(".world-relationship-row").first.click()
    proof = page.get_by_role("region", name="World supporting proof")
    source = proof.get_by_role("button", name=re.compile("^Connections source"))
    expect(proof.get_by_role("heading", name="Source Events")).to_be_visible()
    source.click()
    expect(page.get_by_role("heading", name="Connections source", exact=True)).to_be_visible()
    page.get_by_role("button", name="Back to World", exact=True).click()
    expect(source).to_be_focused()


@pytest.mark.parametrize("width", [320, 390])
def test_compact_world_keeps_collections_and_toolbar_in_view(app, width):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    people = {
        label: store.create_person(f"Long synthetic relationship name {label}").person_id
        for label in "AB"
    }
    finalize_move_event(store, app.tmp, app.server.config.embedding_dim, people,
                        ["AB"], {"AB": "INCLUDE"}, name="Compact relationship")
    page = app.page()
    page.set_viewport_size({"width": width, "height": 844})
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    toolbar = page.locator(".shell-toolbar")
    for name in ("Find", "Switch to dark mode", re.compile(r"^Notifications(?:, \d+ unread)?$")):
        expect(toolbar.get_by_role("button", name=name)).to_be_in_viewport(ratio=1)
    expect(toolbar.get_by_text("Ctrl+Space", exact=True)).to_be_in_viewport(ratio=1)
    for name in ("Explore", "Connections"):
        expect(toolbar.locator("label", has_text=name)).to_be_in_viewport(ratio=1)
    collections = page.locator(".world-collection-bar")
    for name in ("Overview", "Clusters", "Relationships", "Patterns"):
        expect(collections.locator("label", has_text=name)).to_be_in_viewport(ratio=1)
    collections.get_by_role("radio", name="Overview").focus()
    page.keyboard.press("ArrowLeft")
    expect(collections.get_by_role("radio", name="Patterns")).to_be_checked()
    collections.get_by_role("radio", name="Patterns").press("ArrowLeft")
    expect(collections.get_by_role("radio", name="Relationships")).to_be_checked()
    row = page.locator(".world-relationship-row").first
    names = row.locator(".world-row-main").bounding_box()
    metadata = row.locator(".world-relationship-metadata").bounding_box()
    bounds = row.bounding_box()
    assert names is not None and metadata is not None and bounds is not None
    assert metadata["y"] >= names["y"] + names["height"]
    assert metadata["x"] + metadata["width"] <= bounds["x"] + bounds["width"]


def test_evidence_media_shortcut_keeps_keyboard_focus_in_the_proof(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    people = {label: store.create_person(f"Photograph {label}").person_id for label in "AB"}
    finalize_move_event(store, app.tmp, app.server.config.embedding_dim, people,
                        ["AB"], {"AB": "INCLUDE"}, name="Shared photograph")
    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".mantine-SegmentedControl-label", has_text="Relationships").click()
    page.locator(".world-relationship-row").first.click()
    proof = page.get_by_role("region", name="World supporting proof")
    proof.get_by_role("button", name=re.compile("^Seen together")).first.click()
    proof.get_by_role("button", name="View supporting media").press("Enter")
    panel = proof.get_by_role("region", name="Supporting photographs")
    expect(panel).to_be_focused()
    photograph = panel.get_by_role("button", name=re.compile("^Photograph 1"))
    expect(photograph).to_be_visible()
    page.keyboard.press("Tab")
    expect(photograph).to_be_focused()
    page.keyboard.press("Enter")
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    # Issue #122 A6: the photograph, its date and readable context; no identifier box.
    expect(dialog.get_by_role("heading", name="Supporting photograph")).to_be_visible()
    expect(dialog.get_by_text("Recorded", exact=True)).to_be_visible()
    expect(dialog.get_by_text(re.compile("were seen together in this Event"))).to_be_visible()
    expect(dialog.get_by_text(re.compile("Record references|Media ID|Evidence ID|Event ID"))).to_have_count(0)
    page.keyboard.press("Escape")
    expect(photograph).to_be_focused()


def test_connections_saved_location_search_can_page_with_keyboard(app):
    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    person = store.create_person("Location witness")
    for index, location in enumerate(["South Hall A", "South   Hall B"]):
        observe(store, f"hall-{index}", [person], location=location)
    page = app.page()
    _sign_up(page)
    # Exercise the real cursor contract with two saved matches and a one-row page.
    page.route("**/api/world-graph?*LOCATION_SUGGESTIONS*", lambda route:
               route.continue_(url=route.request.url.replace("facet_limit=100", "facet_limit=1")))
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    location = page.get_by_role("combobox", name="Location", exact=True)
    location.fill("South   Hall")
    expect(page.get_by_role("option", name="South Hall A")).to_be_visible()
    pager = page.get_by_role("button", name="Next saved locations")
    expect(pager).to_be_visible()
    location.press("Tab")
    expect(pager).to_be_focused()
    pager.press("Enter")
    expect(location).to_be_focused()
    page.get_by_role("option", name="South Hall B").click()
    with page.expect_response(lambda response: "/api/world-graph?" in response.url and "location=South" in response.url) as applied:
        page.get_by_role("button", name="Apply scope").click()
    assert applied.value.json()["scope_totals"]["finalized_events"] == 1


def test_global_find_keyboard_mouse_navigation_and_failure(app):
    store = app.server.engine.store
    person = store.create_person("Find Ágata").person_id
    store.create_person("Graph Bruno")
    event = store.create_observation("find-event", location="Find Hall", context={"occasion": "Find Briefing"}, participant_ids=[person])
    store._finalize_observation_without_graph_evidence(event.observation_id, "find-finalized")
    store.create_observation("find-draft", location="Find Draft")
    page = app.page()
    assert _api(page, "/api/find?q=find")["status"] == 428
    _sign_up(page)
    assert _api(app.page(), "/api/find?q=find")["status"] == 401
    result = _api(page, "/api/find?q=find")
    assert result["status"] == 200, result
    assert [item["person_id"] for item in result["body"]["people"]] == [person]
    assert [item["observation_id"] for item in result["body"]["events"]] == [event.observation_id]
    assert result["body"]["places"] == ["Find Hall"]

    toolbar = page.get_by_role("button", name="Find", exact=True)
    expect(toolbar).to_contain_text("Ctrl+Space")
    expect(page.get_by_role("button", name="Create backup now")).to_have_count(0)
    expect(page.get_by_role("button", name="Refresh", exact=True)).to_have_count(0)
    toolbar.focus()
    page.keyboard.press("Control+Space")
    palette = page.get_by_role("dialog", name="Find")
    search = palette.get_by_role("combobox")
    expect(search).to_be_focused()
    search.fill("ÁGATA")
    expect(palette.get_by_role("option", name=re.compile("Find Ágata"))).to_be_visible()
    search.fill("ÁGATA ")
    expect(palette.get_by_role("option", name=re.compile("Find Ágata"))).to_be_visible()
    page.keyboard.press("Enter")
    profile = page.get_by_role("main", name="People").get_by_role("heading", name="Find Ágata")
    expect(profile).to_be_visible()
    page.get_by_role("button", name="Back", exact=True).click()
    page.get_by_role("button", name="Forward", exact=True).click()
    expect(profile).to_be_visible()
    page.get_by_role("button", name="Open Person Graph", exact=True).click()
    toolbar.click()
    search.fill("Graph Bruno")
    palette.get_by_role("option", name=re.compile("Graph Bruno")).click()
    expect(page.get_by_role("main", name="People").get_by_role("heading", name="Graph Bruno")).to_be_visible()

    toolbar.click()
    search.fill("Find Hall")
    expect(palette.get_by_role("option")).to_have_count(2)
    search.press("ArrowDown")
    place = palette.get_by_role("option", name=re.compile("Events at this place"))
    expect(place).to_have_attribute("aria-selected", "true")
    place.click()
    expect(page.get_by_role("button", name=re.compile("^Find Briefing"))).to_be_visible()
    toolbar.click()
    search.fill("Find Briefing")
    palette.get_by_role("option", name=re.compile("Find Briefing")).click()
    expect(page.get_by_role("heading", name="Find Briefing")).to_be_visible()

    page.route("**/api/find?q=slow", lambda route: None)
    page.route("**/api/find?q=none", lambda route: route.fulfill(status=503, json={"error": "Unavailable"}), times=1)
    toolbar.click()
    with page.expect_request("**/api/find?q=slow"):
        search.fill("slow")
    search.fill("none")
    expect(palette.get_by_role("alert")).to_have_text("Could not load results.")
    palette.get_by_role("button", name="Retry").click()
    expect(search).to_be_focused()
    expect(palette.get_by_role("status")).to_have_text("No results for “none”.")
    search.press("Escape")
    expect(toolbar).to_be_focused()

    page.get_by_role("button", name="Open account menu").click()
    page.get_by_role("menuitem", name="Change password").click()
    password = page.get_by_role("dialog", name="Change password")
    expect(password.get_by_role("textbox", name="Current password")).to_be_focused()
    page.keyboard.press("Control+Space")
    expect(palette).to_have_count(0)
    expect(password).to_be_visible()


def test_find_contextual_review_shortcut_retains_origin(app):
    page = app.page()
    _sign_up(page)
    _tab(page, "People")
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").first.set_input_files(
        str(_image(app.tmp / "pending.png", 111))
    )
    page.get_by_role("button", name="Confirm Event grouping").wait_for()
    _tab(page, "Check a photo")
    page.get_by_role("button", name="Continue in Review photos").click()
    page.get_by_role("button", name="Back", exact=True).click()
    expect(page.get_by_role("main", name="Check a photo")).to_be_visible()
    page.get_by_role("button", name="Forward", exact=True).click()
    expect(page.get_by_role("main", name="Review photos")).to_be_visible()


def test_world_rejected_scope_keeps_applied_chips(app):
    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.get_by_label("From", exact=True).fill("2020-01-01")
    page.get_by_role("button", name="Apply scope", exact=True).click()
    chips = page.get_by_label("Applied scope", exact=True)
    expect(chips.get_by_role("button", name=re.compile("Remove filter From"))).to_be_visible()
    previous = chips.text_content()
    page.get_by_label("From", exact=True).fill("2026-12-07")
    page.get_by_label("To", exact=True).fill("2020-01-01")
    page.get_by_role("button", name="Apply scope", exact=True).click()
    expect(page.get_by_text("The last World request failed")).to_be_visible()
    expect(chips).to_have_text(previous)
    chips.get_by_role("button", name=re.compile("Remove filter From")).click()
    expect(page.get_by_label("To", exact=True)).to_have_value("")


def test_world_short_inspector_reaches_source_events(app):
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    people = {label: store.create_person(f"Short {label}").person_id for label in "AB"}
    for title in ["First short", "Second short"]:
        finalize_move_event(store, app.tmp, app.server.config.embedding_dim, people, ["AB"], {"AB": "INCLUDE"}, name=title)
    page = app.page()
    _sign_up(page)
    page.set_viewport_size({"width": 390, "height": 560})
    _tab(page, "World")
    edge = page.locator("svg[aria-label='World relationship canvas'] .explore-edge").first
    edge.focus()
    page.keyboard.press("Enter")
    source = page.locator(".explore-inspector").get_by_role("button", name=re.compile("Second short"))
    source.scroll_into_view_if_needed()
    expect(source).to_be_in_viewport()
    source.click()
    expect(page.get_by_role("heading", name="Second short")).to_be_visible()


def test_world_five_roles_read_the_same_finalized_sighting_proof(app):
    from urllib.parse import urlencode
    from tests.test_face_move_relations import finalize_move_event

    store = app.server.engine.store
    people = {label: store.create_person(f"Witness {label}").person_id for label in "ABC"}
    event_id, _ = finalize_move_event(
        store, app.tmp, app.server.config.embedding_dim, people, ["AB"], {"AB": "INCLUDE"},
        name="Recorded Event", sighting_mentions={"A": [people["C"]]},
    )
    pair = ":".join(sorted([people["A"], people["C"]]))
    proof_path = "/api/world-graph?" + urlencode({
        "version": "2", "level": "EVIDENCE", "focus_type": "RELATIONSHIP",
        "focus_id": f"relationship:{pair}", "collection": "EVIDENCE",
    })
    event_path = f"/api/encounter?observation_id={event_id}"
    foreign = "/media?" + urlencode({"path": str(app.tmp / "unregistered.png")})
    admin = app.page()
    assert _api(admin, proof_path)["status"] == 428
    _sign_up(admin)
    assert _api(app.page(), proof_path)["status"] == 401
    accounts = ["Viewer", "Operator", "Custodian", "Technician"]
    for role in accounts:
        _add_account(admin, f"world-{role.lower()}", role)
    def domain_counts():
        with store._connect() as conn:
            return tuple(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                         for table in ("observations", "operation_journal", "relationship_evidence"))

    before = domain_counts()
    for role in ["Administrator", *accounts]:
        page = admin if role == "Administrator" else app.page()
        if role != "Administrator":
            _sign_in(page, f"world-{role.lower()}", PASSWORD)
            expect(page.get_by_role("heading", name="Choose a new password")).to_be_visible()
            assert _api(page, "/api/find?q=Witness")["status"] == 403
            _choose_own_password(page)
            expect(page.get_by_role("button", name="Find", exact=True)).to_be_visible()
        found = _api(page, "/api/find?q=Witness")
        assert found["status"] == 200, (role, found)
        assert {item["person_id"] for item in found["body"]["people"]} == set(people.values())
        _tab(page, "World")
        page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
        page.locator(".world-person-row", has_text="Witness A").click()
        drawer = page.get_by_role("region", name="World supporting proof")
        drawer.locator(".world-person-relationship-row", has_text="Witness C").click()
        drawer.get_by_role("button", name="Inspect supporting proof").click()
        drawer.get_by_role("button", name=re.compile("Mentioned in a note", re.I)).click()
        drawer.get_by_role("button", name="Open Event", exact=True).click()
        page.get_by_role("button", name="Back to World", exact=True).click()
        expect(drawer.locator("[data-world-level=EVIDENCE]")).to_be_visible()
        drawer.get_by_role("button", name="Close proof").click()
        expect(page.locator(".world-person-row", has_text="Witness A")).to_be_focused()
        result = _api(page, proof_path)
        assert result["status"] == 200, role
        evidence = result["body"]["evidence"]
        assert len(evidence) == 1 and evidence[0]["supporting_references"][0]["event_id"] == event_id
        assert _api(page, event_path)["status"] == 200
        assert _api(page, foreign)["status"] == 403
        assert domain_counts() == before, role
    assert _api(admin, proof_path)["status"] == 401


def test_settings_lock_requires_successful_revocation_and_reauthentication(app):
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen

    page = app.page()
    _sign_up(page)
    _settings(page, "General")
    lock = page.get_by_role("button", name="Lock SentriFace")
    page.route("**/api/auth/logout", lambda route: route.fulfill(status=503, json={"error": "Unavailable"}), times=1)
    lock.click()
    expect(page.get_by_role("alert").get_by_text("Could not lock SentriFace. Try again.")).to_be_visible()
    assert _api(page, "/api/persons")["status"] == 200

    old_cookies = {cookie["name"]: cookie["value"] for cookie in page.context.cookies()}
    token = page.locator('meta[name="sentriface-session-token"]').get_attribute("content")
    with page.expect_request("**/api/auth/logout") as request:
        lock.click()
    window = request.value.headers["x-sentriface-window"]
    expect(page.get_by_role("heading", name="SentriFace is locked")).to_be_visible()
    expect(page.get_by_role("textbox", name="Account name")).to_be_focused()
    assert _api(page, "/api/persons")["status"] == 401

    stale_request = Request(page.url.rstrip("/") + "/api/persons", headers={
        "Cookie": "; ".join(f"{key}={value}" for key, value in old_cookies.items()),
        "X-SentriFace-Session": token,
        "X-SentriFace-Window": window,
    })
    with pytest.raises(HTTPError) as stale:
        urlopen(stale_request, timeout=5)
    assert stale.value.code == 401
    _sign_in(page, "smoke-owner", PASSWORD)
    expect(page.get_by_role("navigation", name="Main navigation")).to_be_visible()
    assert _api(page, "/api/persons")["status"] == 200


def test_shell_notification_read_dismiss_and_action_in_compact_window(app):
    page = app.page()
    page.set_viewport_size({"width": 390, "height": 710})
    _sign_up(page)
    bell = page.get_by_role("button", name=re.compile(r"^Notifications, [2-9] unread$"))
    bell.click()
    panel = page.locator(".shell-notification-popover")
    dismiss = panel.get_by_role("button", name="Dismiss Demo mode")
    expect(dismiss).to_be_visible()
    dismiss.click()
    expect(dismiss).to_have_count(0)
    page.keyboard.press("Escape")
    bell = page.get_by_role("button", name="Notifications", exact=True)
    expect(bell).to_be_focused()
    bell.press("Enter")
    expect(panel.get_by_text("Demo mode")).to_have_count(0)
    panel.get_by_role("button", name="Settings").click()
    expect(page.get_by_role("navigation", name="Settings sections")).to_be_visible()


def test_world_cluster_pages_return_to_initial_members_with_real_cursor(app):
    from urllib.parse import parse_qs, urlsplit

    from tests.test_world_intelligence import observe

    store = app.server.engine.store
    people = [store.create_person(f"Cluster member {number:02}") for number in range(26)]
    for prev, current in zip(people, people[1:]):
        observe(store, f"Meeting {current.person_id}", [prev, current])
    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".world-collection-bar label", has_text="Clusters").click()
    page.locator(".world-cluster-row").first.click()
    members = page.locator(".world-cluster-member-row")
    expect(members).to_have_count(25)
    first_names = set(members.all_text_contents())
    drawer = page.get_by_role("region", name="World supporting proof")
    next_page = drawer.get_by_role("button", name="Next", exact=True)
    previous_page = drawer.get_by_role("button", name="Previous", exact=True)
    with page.expect_request(lambda request: "level=CLUSTER&" in request.url) as requested:
        next_page.press("Enter")
    assert parse_qs(urlsplit(requested.value.url).query).get("cursor")
    expect(members).to_have_count(1)
    assert set(members.all_text_contents()).isdisjoint(first_names)
    expect(previous_page).to_be_focused()
    with page.expect_request(lambda request: "level=CLUSTER&" in request.url) as requested:
        previous_page.press("Enter")
    assert "cursor" not in parse_qs(urlsplit(requested.value.url).query)
    expect(members).to_have_count(25)
    assert set(members.all_text_contents()) == first_names
    expect(next_page).to_be_focused()


def test_issue122_cluster_evidence_and_event_contributions_open_records_and_return(app):
    """Issue #122 A14: r4's Evidence and Event contributions tabs, paged by the backend."""
    from sentriface.graph_service import GlobalIdentityGraphService

    store = app.server.engine.store
    ada, ben, cy = (store.create_person(name) for name in ("Ada Cluster", "Ben Cluster", "Cy Cluster"))
    for number, (occasion, pair, day) in enumerate((("Gate check", (ada, ben), 3), ("Dock check", (ben, cy), 5), ("Yard check", (ada, cy), 4))):
        event = store.create_observation(f"a14-event-{number}", observed_at=f"2026-09-0{day}T10:00:00+00:00", location="Pune",
                                         context={"occasion": occasion}, participant_ids=[person.person_id for person in pair])
        store._finalize_observation_without_graph_evidence(event.observation_id, f"a14-finalize-{number}")
        GlobalIdentityGraphService(store).record_observation_evidence(event.observation_id, f"a14-evidence-{number}")
    GlobalIdentityGraphService(store).create_note(ada.person_id, "Spoke with Ben", "a14-note", mentioned_person_ids=[ben.person_id])
    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".world-collection-bar label", has_text="Clusters").click()
    page.locator(".world-cluster-row").first.click()
    drawer = page.get_by_role("region", name="World supporting proof")
    tabs = drawer.get_by_role("tablist", name="Cluster collection")
    expect(tabs.get_by_role("tab", name="Evidence 4")).to_be_visible()
    expect(tabs.get_by_role("tab", name="Event contributions 3")).to_be_visible()

    with page.expect_request(lambda request: "level=CLUSTER&" in request.url and "collection=EVIDENCE" in request.url):
        tabs.get_by_role("tab", name="Evidence 4").click()
    rows = drawer.locator(".world-cluster-evidence-row")
    expect(rows).to_have_count(4)
    expect(drawer.get_by_text("Page 1 · 4 of 4")).to_be_visible()
    # Newest first: the note saved today, then the Events from 5, 4 and 3 September.
    assert [row.get_attribute("data-evidence-type") for row in rows.all()] == ["NOTE_REFERENCE", "CO_OBSERVED", "CO_OBSERVED", "CO_OBSERVED"]
    expect(rows.first).to_contain_text("A note about Ada Cluster mentions Ben Cluster.")
    pair = re.compile(r"(Ben Cluster and Cy Cluster|Cy Cluster and Ben Cluster) were seen together in this Event\.")
    expect(rows.nth(1)).to_contain_text(pair)
    rows.nth(1).click()
    expect(drawer.get_by_role("navigation", name="Proof breadcrumb")).to_contain_text("Evidence")
    expect(drawer.get_by_text(pair).last).to_be_visible()
    drawer.get_by_role("button", name="Back to Cluster").click()
    expect(tabs.get_by_role("tab", name="Evidence 4")).to_have_attribute("aria-selected", "true")

    tabs.get_by_role("tab", name="Event contributions 3").click()
    events = drawer.locator(".world-cluster-event-row")
    expect(events).to_have_count(3)
    # Newest first: Dock (5 Sep), Yard (4 Sep), Gate (3 Sep).
    assert [text.split("\n")[0] for text in events.all_inner_texts()] == ["Dock check", "Yard check", "Gate check"]
    expect(events.first).to_contain_text("2 participants")
    events.first.click()
    main = page.get_by_role("main", name="Events")
    expect(main.get_by_role("heading", name="Dock check")).to_be_visible()
    page.get_by_role("button", name="Back to World", exact=True).click()
    expect(tabs.get_by_role("tab", name="Event contributions 3")).to_have_attribute("aria-selected", "true")


def _no_photo_form(page):
    _tab(page, "People")
    page.get_by_role("button", name="Add person", exact=True).click()
    page.get_by_role("menuitem", name="Add without photo", exact=True).click()
    dialog = page.get_by_role("dialog", name="Add a person without a photo")
    expect(dialog).to_be_visible()
    return dialog


def _fill_no_photo_context(page, dialog, rank="Courier"):
    _field(dialog, "Rank").fill(rank)
    country = _field(dialog, "Country")
    country.click()
    country.press_sequentially("India")
    page.get_by_role("option", name="India", exact=True).click()
    _field(dialog, "Event or occasion").fill("Gate visit")
    _field(dialog, "Place seen").fill("Pune Gate")


def test_issue122_temporary_names_in_the_no_photo_form(app):
    """Issue #122 B1: Somebody N placeholder, the approved confirmation, and no silent renumbering."""
    store = app.server.engine.store
    page = app.page()
    _sign_up(page)
    dialog = _no_photo_form(page)
    name = _field(dialog, "Name")
    # r4 hierarchy: Who (Name before Rank) then Where they were seen.
    labels = dialog.locator(".sf-label").all_inner_texts()
    assert [label.strip().upper() for label in labels] == ["WHO", "WHERE THEY WERE SEEN"]
    order = dialog.locator("label").all_inner_texts()
    assert order.index(next(text for text in order if text.startswith("Name"))) < order.index(next(text for text in order if text.startswith("Rank")))
    expect(name).to_have_attribute("placeholder", "Somebody 1")
    expect(dialog.get_by_text("Leave blank to use a temporary name.", exact=True)).to_be_visible()
    _fill_no_photo_context(page, dialog)

    dialog.get_by_role("button", name="Add person", exact=True).click()
    confirm = page.get_by_role("dialog", name="Save with a temporary name?")
    expect(confirm.get_by_text("This person will be saved as Somebody 1. You can update their name when it becomes known.", exact=True)).to_be_visible()
    expect(confirm).not_to_contain_text("invalid")
    confirm.get_by_role("button", name="Edit name", exact=True).click()
    expect(confirm).to_be_hidden()
    expect(name).to_be_focused()
    # Opening, cancelling and editing allocate nothing.
    assert store.preview_temporary_name()["name"] == "Somebody 1"

    # Another operator confirms Somebody 1 while this dialog is open: the name shown changes first.
    dialog.get_by_role("button", name="Add person", exact=True).click()
    expect(confirm.get_by_text("This person will be saved as Somebody 1.", exact=False)).to_be_visible()
    store.reserve_temporary_name("another-operator")
    confirm.get_by_role("button", name="Use temporary name", exact=True).click()
    expect(confirm.get_by_text("This person will be saved as Somebody 2. You can update their name when it becomes known.", exact=True)).to_be_visible()
    assert [item.person.name for item in store.list_persons()] == []
    with page.expect_response(lambda reply: reply.url.endswith("/api/person-create")) as created:
        confirm.get_by_role("button", name="Use temporary name", exact=True).click()
    assert created.value.ok and created.value.request.post_data_json["name"] == "Somebody 2"
    expect(dialog).to_be_hidden()
    assert [item.person.name for item in store.list_persons()] == ["Somebody 2"]

    # A typed "Somebody N" is a request for the next temporary name, confirmed the same way.
    dialog = _no_photo_form(page)
    expect(_field(dialog, "Name")).to_have_attribute("placeholder", "Somebody 3")
    _field(dialog, "Name").fill("somebody 99")
    _fill_no_photo_context(page, dialog, rank="Driver")
    dialog.get_by_role("button", name="Add person", exact=True).click()
    expect(confirm.get_by_text("This person will be saved as Somebody 3.", exact=False)).to_be_visible()
    confirm.get_by_role("button", name="Use temporary name", exact=True).click()
    expect(dialog).to_be_hidden()
    assert sorted(item.person.name for item in store.list_persons()) == ["Somebody 2", "Somebody 3"]
    # An ordinary name saves normally without the confirmation.
    dialog = _no_photo_form(page)
    _field(dialog, "Name").fill("Known Visitor")
    _fill_no_photo_context(page, dialog, rank="Visitor")
    dialog.get_by_role("button", name="Add person", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(confirm).to_be_hidden()
    assert "Known Visitor" in {item.person.name for item in store.list_persons()}


def test_issue122_temporary_name_for_a_new_person_in_review_survives_reload_and_finalizes(app):
    """Issue #122 B1: a confirmed temporary name stays stable in the review draft until Complete."""
    store = app.server.engine.store
    page = app.page()
    _sign_up(page)
    _check_photo(page, _image(app.tmp / "temporary-new.png", 61), occasion="Temporary name check")
    page.get_by_role("button", name="Create new person").click()
    form = page.get_by_role("dialog", name="New person")
    expect(_field(form, "Name")).to_have_attribute("placeholder", "Somebody 1")
    _field(form, "Rank").fill("Rgr")
    country = _field(form, "Country")
    country.click()
    country.press_sequentially("India")
    page.get_by_role("option", name="India", exact=True).click()
    _field(form, "Tag").click()
    page.get_by_role("option").first.click()
    form.get_by_role("button", name="Confirm", exact=True).click()
    confirm = page.get_by_role("dialog", name="Save with a temporary name?")
    with page.expect_response(lambda reply: reply.url.endswith("/api/photo-review-decision")) as staged:
        confirm.get_by_role("button", name="Use temporary name", exact=True).click()
    assert staged.value.ok and staged.value.request.post_data_json["new_person_name"] == "Somebody 1"
    # Staged only: no Person exists until the review is completed, and a reload keeps the name.
    assert store.list_persons() == []
    page.reload()
    decided = page.get_by_role("status").filter(has_text="You chose: new person, Somebody 1")
    expect(decided).to_be_visible()
    # Editing the staged draft keeps its confirmed name: no second number, no confirmation.
    decided.get_by_role("button", name="Change this face decision").click()
    editor = page.get_by_role("dialog", name="Edit face decision")
    expect(_field(editor, "Name")).to_have_value("Somebody 1")
    _field(editor, "Rank").fill("Ranger")
    with page.expect_response(lambda reply: reply.url.endswith("/api/review-face-edit")) as edited:
        editor.get_by_role("button", name="Save face decision").click()
    assert edited.value.ok and edited.value.request.post_data_json["name"] == "Somebody 1"
    expect(page.get_by_role("dialog", name="Save with a temporary name?")).to_have_count(0)
    expect(editor).to_be_hidden()
    with store._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM temporary_name_allocations").fetchone()[0] == 1
    page.get_by_role("button", name="Review decisions").click()
    page.get_by_role("button", name="Complete Review").click()
    expect(page.get_by_text("Review completed")).to_be_visible()
    person, = (item.person for item in store.list_persons())
    assert person.name == "Somebody 1"
    with store._connect() as conn:
        assert conn.execute("SELECT person_id FROM temporary_name_allocations WHERE number = 1").fetchone()[0] == person.person_id
    assert store.preview_temporary_name()["name"] == "Somebody 2"


def test_event_library_sightings_and_correction_history_page_actual_records(app):
    store = app.server.engine.store
    person = store.create_person("Pagination Subject")
    for number in range(27):
        event = store.create_observation(
            f"pagination-event-{number:02}", observed_at=f"2026-09-{number + 1:02}T10:00:00+00:00",
            location="Pagination Hall", context={"occasion": f"Pagination Event {number:02}"},
            participant_ids=[person.person_id],
        )
        store._finalize_observation_without_graph_evidence(event.observation_id, f"finalize-pagination-{number:02}")
    for number in range(101):
        operation_id = f"pagination-history-{number:03}"
        store.begin_operation(
            "encounter.correct", operation_id=operation_id, actor={"display_name": f"Editor {number:03}"},
            affected_entities=[{"entity_type": "observation", "entity_id": event.observation_id}],
        )
        store.mark_operation_committed(operation_id)

    page = app.page()
    _sign_up(page)
    _tab(page, "Events")
    main = page.get_by_role("main", name="Events")
    first_event = main.get_by_role("button", name=re.compile("^Pagination Event 26"))
    later_event = main.get_by_role("button", name=re.compile("^Pagination Event 00"))
    expect(first_event).to_be_visible()
    expect(later_event).to_have_count(0)
    with page.expect_request(lambda request: "/api/encounters?" in request.url and "cursor=" in request.url):
        main.get_by_role("button", name="Next", exact=True).click()
    expect(later_event).to_be_visible()
    expect(first_event).to_have_count(0)
    expect(main.get_by_role("button", name="Next", exact=True)).to_be_disabled()
    later_event.click()
    main.get_by_role("button", name="Back to Events").click()
    expect(later_event).to_be_visible()
    main.get_by_role("button", name="Previous", exact=True).click()
    first_event.click()
    history = main.locator(".events-history")
    history.locator("summary").click()
    expect(history.get_by_text("Editor 100", exact=False)).to_be_visible()
    expect(history.get_by_text("Editor 000", exact=False)).to_have_count(0)
    history.get_by_role("button", name="Next history page").click()
    expect(history.get_by_text("Editor 000", exact=False)).to_be_visible()
    expect(history.get_by_text("Editor 100", exact=False)).to_have_count(0)
    history.get_by_role("button", name="Previous history page").click()
    expect(history.get_by_text("Editor 100", exact=False)).to_be_visible()

    _tab(page, "People")
    page.get_by_role("button", name="Open Pagination Subject").click()
    page.get_by_role("tab", name=re.compile("^Sightings")).click()
    panel = page.get_by_role("tabpanel", name=re.compile("^Sightings"))
    expect(panel.get_by_role("button", name=re.compile("^Pagination Event 26"))).to_be_visible()
    panel.get_by_role("button", name="Next", exact=True).click()
    expect(panel.get_by_role("button", name=re.compile("^Pagination Event 00"))).to_be_visible()
    expect(panel.get_by_role("button", name="Next", exact=True)).to_be_disabled()
    panel.get_by_role("textbox", name="Event or location").fill("Pagination Event 26")
    expect(panel.get_by_role("button", name=re.compile("^Pagination Event 26"))).to_be_visible()
    expect(panel.get_by_role("button", name=re.compile("^Pagination Event 00"))).to_have_count(0)


def test_world_person_event_and_media_continuations_keep_distinct_records(app):
    from sentriface.graph_service import GlobalIdentityGraphService

    store = app.server.engine.store
    root = store.create_person("World page owner")
    witnesses = [store.create_person(f"Scoped witness {number:02}") for number in range(26)]
    for number in range(26):
        event = store.create_observation(
            f"world-paged-solo-{number:02}", observed_at=f"2026-10-{number + 1:02}T09:00:00+00:00",
            location=f"World page location {number:02}", participant_ids=[root.person_id],
        )
        store._finalize_observation_without_graph_evidence(event.observation_id, f"world-solo-finalize-{number:02}")
    main_event = store.create_observation(
        "world-paged-group", observed_at="2026-11-01T09:00:00+00:00",
        location="World page group", participant_ids=[root.person_id, *(item.person_id for item in witnesses)],
    )
    for number in range(26):
        path = _image(app.tmp / f"world-paged-media-{number:02}.png", 400 + number)
        store.add_embedding(root.person_id, (1.0,) + (0.0,) * (app.server.config.embedding_dim - 1), 0.9,
                            source_image=str(path))
        store.attach_observation_media(
            main_event.observation_id, f"world-paged-media-{number:02}", f"world-paged-attach-{number:02}",
            media_path=str(path), source="TEST_FIXTURE",
        )
    store._finalize_observation_without_graph_evidence(main_event.observation_id, "world-group-finalize")
    GlobalIdentityGraphService(store).record_observation_evidence(main_event.observation_id, "world-group-evidence")

    page = app.page()
    _sign_up(page)
    _tab(page, "World")
    page.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    page.locator(".world-person-row", has_text=root.name).click()
    person = page.locator('[data-world-level="PERSON"]')
    person.locator("label", has_text="Events").click()
    events = person.locator(".world-person-event-row")
    expect(events).to_have_count(25)
    person.get_by_role("button", name="Next", exact=True).press("Enter")
    expect(events).to_have_count(2)
    expect(events.first).to_contain_text("World page location 01")
    person.get_by_role("button", name="Previous", exact=True).press("Enter")
    expect(events).to_have_count(25)
    person.locator(".world-person-event-row", has_text="World page group").first.click()
    person.get_by_role("button", name="Open Event", exact=True).click()

    detail = page.locator('[data-world-level="EVENT"]')
    participants = detail.locator(".world-event-participant-row")
    expect(participants).to_have_count(25)
    first_participants = set(participants.all_text_contents())
    detail.get_by_role("button", name="Next", exact=True).press("Enter")
    expect(participants).to_have_count(2)
    assert first_participants.isdisjoint(participants.all_text_contents())
    detail.locator("label", has_text="Media").click()
    media = detail.locator(".world-event-media-card")
    expect(media).to_have_count(25)
    with page.expect_response(lambda response: "level=EVENT&" in response.url and "collection=MEDIA&" in response.url) as next_media:
        detail.get_by_role("button", name="Next", exact=True).press("Enter")
    expect(media).to_have_count(1)
    assert [item["media_id"] for item in next_media.value.json()["media"]] == ["world-paged-media-25"]
    detail.get_by_role("button", name="Previous", exact=True).press("Enter")
    expect(media).to_have_count(25)
    detail.locator("label", has_text="Participants").click()
    expect(participants).to_have_count(2)
    page.get_by_role("region", name="World supporting proof").get_by_role("button", name="Back to Person", exact=True).click()
    expect(person.locator(".world-person-event-row", has_text="World page group")).to_be_visible()


def test_issue122_faces_step_follows_r4_states(app, multi_face, monkeypatch):
    """Issue #122 A7: similarity bands, photo-order progression, decided and deferred faces."""
    import math

    store = app.server.engine.store
    dim = app.server.config.embedding_dim
    known = store.create_person("Band Subject", {"rank": "Courier", "country": "India", "importance": "Regular"})
    store.add_embedding(known.person_id, (1.0,) + (0.0,) * (dim - 1), .9, source_image=str(_image(app.tmp / "band.png", 7)))

    def vector(slot, cosine):
        values = [0.0] * dim
        values[0] = cosine
        values[slot] = math.sqrt(1 - cosine * cosine)
        return tuple(values)

    # Face 1 is a strong suggestion; faces 2 and 3 have nobody similar on file.
    vectors = [vector(dim - 1, .8), vector(dim - 2, 0.0), vector(dim - 3, 0.0)]
    monkeypatch.setattr(app.server.engine.embedder, "encode", lambda _path, face: vectors[face.box.x // STRIP])
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(_wide_image(app.tmp / "bands.png", 3, 122)))
    page.get_by_role("button", name="Confirm Event grouping").click()
    _event_details(page, page.get_by_role("region", name="Event details"), "Band review", "Dock 7")

    suggestion = page.get_by_role("region", name="Identity suggestion")
    expect(suggestion.get_by_text("Strong similarity")).to_be_visible()
    # Discard Event stays reachable from the review bar while faces are pending; chosen with the
    # keyboard, cancelling the confirmation returns focus to the menu button.
    more = page.get_by_role("button", name="More review actions")
    more.focus()
    page.keyboard.press("Enter")
    # Let the menu take initial focus before navigating with the keyboard.
    expect(page.get_by_role("menu").locator(":focus")).to_have_count(1)
    page.keyboard.press("ArrowDown")
    expect(page.get_by_role("menuitem", name="Discard Event…")).to_be_focused()
    page.keyboard.press("Enter")
    discard = page.get_by_role("dialog", name="Discard this Event draft?")
    expect(discard).to_be_visible()
    page.keyboard.press("Escape")
    expect(discard).to_be_hidden()
    expect(more).to_be_focused()
    expect(suggestion.get_by_text("Similarity is a measure of likeness, not a probability.", exact=False)).to_be_visible()
    expect(suggestion).not_to_contain_text(re.compile(r"\d+\.\d+|%|confidence|probability of", re.I))
    page.get_by_role("button", name="Yes, this is Band Subject").click()
    page.get_by_label("Sighting note (optional)").fill("At the gate")
    page.get_by_role("form", name="Sighting of Band Subject").get_by_role("button", name="Next face").click()

    # The first undecided face in photo order opens next.
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(page.get_by_text("Nobody on file looks similar to this face.", exact=False)).to_be_visible()
    page.get_by_role("button", name=re.compile("^Photo 1, face 1 · Band Subject")).click()
    decided = page.get_by_role("status").filter(has_text="You chose: Band Subject")
    expect(decided).to_be_visible()
    expect(page.get_by_text("“At the gate”")).to_be_visible()
    decided.get_by_role("button", name="Change this face decision").click()
    expect(page.get_by_role("dialog", name="Edit face decision")).to_be_visible()
    page.get_by_role("dialog", name="Edit face decision").get_by_role("button", name="Cancel").click()
    page.get_by_role("button", name="Next face").click()
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()

    page.get_by_role("button", name="Skip for now").click()
    expect(page.get_by_role("heading", name="Face 3 of 3")).to_be_visible()
    page.get_by_role("button", name=re.compile("^Photo 1, face 2 · Skipped for now")).click()
    expect(page.get_by_role("status").filter(has_text="Left for later")).to_be_visible()
    page.get_by_role("button", name="Decide now").click()
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(page.get_by_role("button", name="Create new person")).to_be_enabled()


def _strong_band_review(app, monkeypatch, faces=3, occasion="Inline sighting"):
    import math

    store = app.server.engine.store
    dim = app.server.config.embedding_dim
    known = store.create_person("Band Subject", {"rank": "Courier", "country": "India", "importance": "Regular"})
    store.add_embedding(known.person_id, (1.0,) + (0.0,) * (dim - 1), .9, source_image=str(_image(app.tmp / "band.png", 7)))
    mentioned = store.create_person("Henrik Mentioned")

    def vector(slot, cosine):
        values = [0.0] * dim
        values[0] = cosine
        values[slot] = math.sqrt(1 - cosine * cosine)
        return tuple(values)

    vectors = [vector(dim - 1 - index, .8 if index == 0 else 0.0) for index in range(faces)]
    monkeypatch.setattr(app.server.engine.embedder, "encode", lambda _path, face: vectors[face.box.x // STRIP])
    app.server.engine._rebuild_index()
    return known, mentioned


def test_issue122_existing_person_sighting_is_inline_and_survives_reload_and_retry(app, multi_face, monkeypatch):
    """Issue #122 A11: r4 inline sighting note in Review photos; one staged write, one finalized note."""
    known, mentioned = _strong_band_review(app, monkeypatch)
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(_wide_image(app.tmp / "inline.png", 3, 131)))
    page.get_by_role("button", name="Confirm Event grouping").click()
    _event_details(page, page.get_by_role("region", name="Event details"), "Inline sighting", "Dock 7")

    page.get_by_role("button", name="Yes, this is Band Subject").click()
    expect(page.get_by_role("dialog")).to_have_count(0)
    panel = page.get_by_role("form", name="Sighting of Band Subject")
    expect(panel.get_by_role("status").filter(has_text="You chose: Band Subject")).to_be_visible()
    expect(page.get_by_role("heading", name="Face 1 of 3")).to_be_visible()
    note = panel.get_by_label("Sighting note (optional)")
    note.fill("At the gate with @Henr")
    panel.get_by_role("listbox", name="People to mention").get_by_role("option", name="Mention Henrik Mentioned").click()
    expect(panel.get_by_label("Mentioned people").get_by_text("Henrik Mentioned")).to_be_visible()
    note.press("End")
    note.type("near the barrier")
    # Nothing is staged yet, and the editor is never skipped automatically.
    with app.server.engine.store._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM photo_review_faces WHERE decision IS NOT NULL").fetchone()[0] == 0

    page.reload()
    panel = page.get_by_role("form", name="Sighting of Band Subject")
    expect(panel.get_by_label("Sighting note (optional)")).to_have_value("At the gate with @Henrik Mentioned, near the barrier")
    expect(panel.get_by_label("Mentioned people").get_by_text("Henrik Mentioned")).to_be_visible()

    # An interrupted staging write keeps the draft for an explicit retry.
    failures = []
    def fail_once(route):
        if not failures:
            failures.append(route.request.url)
            route.fulfill(status=503, content_type="application/json", body=json.dumps({"error": "Temporarily unavailable"}))
        else:
            route.continue_()
    page.route("**/api/queue-encounter-decision", fail_once)
    with page.expect_response(lambda reply: reply.url.endswith("/api/queue-encounter-decision")) as failed:
        panel.get_by_role("button", name="Next face").click()
    assert failed.value.status == 503 and failures
    expect(panel.get_by_role("button", name="Next face")).to_be_enabled()
    expect(panel.get_by_label("Sighting note (optional)")).to_have_value("At the gate with @Henrik Mentioned, near the barrier")
    with page.expect_response(lambda reply: reply.url.endswith("/api/queue-encounter-decision")) as staged:
        panel.get_by_role("button", name="Next face").click()
    assert staged.value.ok
    sent = staged.value.request.post_data_json
    assert sent["decision"] == "ACCEPT_EXISTING_PERSON" and sent["person_id"] == known.person_id
    assert sent["notes"] == "At the gate with @Henrik Mentioned, near the barrier"
    assert sent["mentioned_person_ids"] == [mentioned.person_id]
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()

    # The earlier decision stays editable and shows the saved note.
    page.get_by_role("button", name=re.compile("^Photo 1, face 1 · Band Subject")).click()
    expect(page.get_by_text("“At the gate with @Henrik Mentioned, near the barrier”")).to_be_visible()
    page.get_by_role("button", name="Next face").click()
    for heading in ("Face 2 of 3", "Face 3 of 3"):
        expect(page.get_by_role("heading", name=heading)).to_be_visible()
        page.get_by_role("button", name=re.compile(r"^Discard 1 selected face$")).click()
        page.get_by_role("dialog", name="Discard 1 selected face?").get_by_role("button", name="Discard selected", exact=True).click()
    # Staging never finalizes: nothing exists until the review is completed.
    assert app.server.engine.query_encounters()["events"] == []
    page.get_by_role("button", name="Continue to Relations").click()
    # One accepted person has no pairs, so the summary opens directly.
    with page.expect_response(lambda reply: reply.url.endswith("/api/queue-encounter-complete")) as completed:
        page.get_by_role("button", name="Complete Review", exact=True).click()
    assert completed.value.ok
    store = app.server.engine.store
    event, = app.server.engine.query_encounters()["events"]
    observation = event.get("observation_id") or event.get("event_id")
    notes = store.list_person_sighting_notes(known.person_id, [observation])[observation]
    assert [(note["content"], [item["person_id"] for item in note["mentions"]]) for note in notes] == [
        ("At the gate with @Henrik Mentioned, near the barrier", [mentioned.person_id])]


def test_issue122_check_photo_records_an_existing_sighting_inline(app, multi_face, monkeypatch):
    """Issue #122 A11: Check a photo uses the same inline sighting; Browse Choose decides; Change undoes."""
    known, mentioned = _strong_band_review(app, monkeypatch, faces=2)
    page = app.page()
    _sign_up(page)
    _check_photo(page, _wide_image(app.tmp / "check-inline.png", 2, 132), occasion="Inline check")
    page.get_by_role("button", name="Yes, this is Band Subject").click()
    expect(page.get_by_role("dialog")).to_have_count(0)
    panel = page.get_by_role("form", name="Sighting of Band Subject")
    panel.get_by_role("button", name="Change this face decision").click()
    expect(panel).to_be_hidden()
    expect(page.get_by_role("button", name="Yes, this is Band Subject")).to_be_visible()
    page.get_by_role("button", name="Yes, this is Band Subject").click()
    panel.get_by_label("Sighting note (optional)").fill("Seen at the counter")
    with page.expect_response(lambda reply: reply.url.endswith("/api/photo-review-decision")) as staged:
        panel.get_by_role("button", name="Next face").click()
    assert staged.value.ok and staged.value.request.post_data_json["notes"] == "Seen at the counter"
    expect(page.get_by_role("heading", name="Face 2 of 2")).to_be_visible()

    page.get_by_role("button", name="Browse People", exact=False).first.click()
    picker = page.get_by_role("dialog", name="Browse People")
    picker.get_by_text("No Biometric Profiles", exact=True).click()
    picker.get_by_role("button", name="Choose Henrik Mentioned").click()
    expect(picker).to_be_hidden()
    second = page.get_by_role("form", name="Sighting of Henrik Mentioned")
    expect(second.get_by_role("status").filter(has_text="You chose: Henrik Mentioned")).to_be_visible()
    expect(second.get_by_text("This becomes their first photo.", exact=False)).to_be_visible()
    second.get_by_role("button", name="Done").click()
    expect(page.get_by_role("button", name="Review decisions")).to_be_enabled()


def _model_graph(kind, generation):
    """Two synthetic Constant graphs from #205 graph(role, 0), without a test-time ONNX compiler."""
    import base64
    import zlib

    graphs = {
        "detector": "eJzj4LDqZ+RyFWLLLy0pKC1R4nDOzysuScwr0TLkYi1LzClN1VLlYORgFWBUEmFgKHBkYFgAxFucGBhOOKWlpdk7sadlVpSUFqUuYGQR4oSydQ2iFLlYM/OABgpJcIlxMAoJcTFxMAIxMxczRwMrmEiS4IJaKsTHxQNUwwFVw+rEwsUgIAgAJBUf1Q==",
        "recognizer": "eJzj4LD6L8C1VUCILb+0pKC0RInDOT+vuCQxr0RrgQAXa1liTmmq1mQBDkaOBhYBRqUGAQYGBvtRPIpH8SgexaN4FI8s7MSelllRUlqUuoCRRYgTytY1iJLnYs3MAzYghMS4RDgYhQS4mDgYgZgZiAtAOEmSC9rEEOLn4gWq4ASrYAa2K5xYuBgEBAG7SpwZ",
    }
    assert 0 <= generation < 10
    return zlib.decompress(base64.b64decode(graphs[kind])).replace(b"fixture-0", f"fixture-{generation}".encode())


def _model_rollback_server(tmp_path, bundles=2, *, use_graphs=False):
    """A real model authority whose runtime factory skips ONNX, so hosted CI can run the flow."""
    import uuid
    from dataclasses import replace
    from sentriface.api_server import create_server
    from sentriface.embedding_space import EmbeddingSpace
    from sentriface.model_activation import PreparedRecognitionRuntime

    facts = {"runtime": "onnxruntime-cpu", "provider": "CPUExecutionProvider", "detector_input": [1, 3, 640, 640],
             "detector_outputs": 9, "recognizer_input": [1, 3, 112, 112], "embedding_dimension": 512,
             "calibration_valid": True, "usage_valid": True, "compatible": True}
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="onnx")
    activation = server.model_activation

    def runtime(bundle, base_config):
        usage = json.loads((bundle.directory / "model-usage.json").read_text(encoding="utf-8"))
        config = replace(base_config, detector_model=bundle.directory / "detector.onnx", recognizer_model=bundle.directory / "recognizer.onnx")
        space = EmbeddingSpace("scrfd-arcface-cpu-v1", 512, bundle.components["detector"]["sha256"],
                               bundle.components["recognizer"]["sha256"], 640, 640, 112, 0.55)
        return PreparedRecognitionRuntime(config=config, detector=server.engine.detector,
                                          embedder=server.engine.embedder, usage=usage,
                                          facts=dict(facts), embedding_space=space)

    activation.runtime_factory = runtime
    created = []
    for index in range(bundles):
        ids = {}
        for kind in ("detector", "recognizer"):
            data = _model_graph(kind, index) if use_graphs else f"{kind} pair {index}".encode() * (200 + index)
            target = server.model_bundles.begin_upload(kind, f"{kind}-{index}.onnx")
            target.path.write_bytes(data)
            ids[kind] = server.model_bundles.complete_upload(target, sha256=hashlib.sha256(data).hexdigest(), size=len(data)).upload_id
        bundle = server.model_bundles.create_bundle(
            detector_upload_id=ids["detector"], recognizer_upload_id=ids["recognizer"], calibration_upload_id=None,
            calibration_profile=None, usage_basis="noncommercial-research", authorized_by="smoke-owner")
        plan = activation.prepare_model_activation(bundle.bundle_id)
        activation.execute(plan["token"], str(uuid.uuid4()), actor={"user_id": "seed", "username": "seed"})
        created.append(bundle)
    if created:
        server.sync_model_runtime_state()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, created


def _owner_page(playwright, server):
    browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM") or None)
    page = browser.new_context(viewport={"width": 1440, "height": 1000}).new_page()
    page.set_default_timeout(15000)
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    _field(page, "Account name").fill("smoke-owner")
    _field(page, "Password").fill(PASSWORD)
    _field(page, "Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create account", exact=True).click()
    page.get_by_label("I understand that my data may not be recoverable without a safety copy.").check()
    page.get_by_role("button", name="Skip for now", exact=True).click()
    page.get_by_role("navigation", name="Main navigation").wait_for()
    _settings(page, "System details")
    return browser, page


def test_issue202_recognition_setup_replacement_and_support(tmp_path):
    import zipfile
    from playwright.sync_api import sync_playwright

    forbidden = re.compile(r"DummyVendor|secret-202|\.onnx|onnxruntime|embedding|recognizer|detector|512-dimensional|UnexpectedError", re.I)

    def check_display(page):
        body = page.locator("body")
        assert not forbidden.search(body.inner_text())
        assert not forbidden.search(body.aria_snapshot())
        assert not forbidden.search(" ".join(page.locator("[title]").evaluate_all("nodes => nodes.map(n => n.title)")))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator(".sf-model-files button, .sf-model-status button").evaluate_all(
            "nodes => nodes.every(n => n.scrollWidth <= n.clientWidth + 2)")

    def select_pair(page, version):
        with page.expect_file_chooser() as chooser:
            page.get_by_role("button", name="Choose models…").press("Enter")
        assert chooser.value.is_multiple()
        chooser.value.set_files([
            {"name": f"DummyVendor-secret-202-{index}.onnx", "mimeType": "application/octet-stream",
             "buffer": _model_graph(kind, version)}
            for index, kind in enumerate(("recognizer", "detector"))
        ])
        expect(page.get_by_text("2 files selected")).to_be_visible()
        check_display(page)

    def consent_and_check(page):
        consent = page.get_by_label(re.compile("^I confirm that I am allowed"))
        expect(consent).not_to_be_checked()
        consent.check()
        page.get_by_role("button", name="Check files").press("Enter")

    server, thread, _ = _model_rollback_server(tmp_path, bundles=0)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM") or None)
            page = browser.new_page(viewport={"width": 390, "height": 1000}, permissions=["clipboard-read", "clipboard-write"])
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            _field(page, "Account name").fill("smoke-owner")
            _field(page, "Password").fill(PASSWORD)
            _field(page, "Confirm password").fill(PASSWORD)
            page.get_by_role("button", name="Create account", exact=True).click()
            select_pair(page, 1)
            page.get_by_role("button", name=re.compile("^Non-commercial research")).press("Enter")
            page.route("**/api/models/install", lambda route: route.fulfill(status=500, json={
                "code": "model_unknown", "error": "UnexpectedError /fixture/DummyVendor-secret-202.onnx",
            }), times=1)
            consent_and_check(page)
            gate = page.get_by_role("region", name="Set up face recognition")
            expect(gate.get_by_role("alert")).to_contain_text("Check the selected files")
            check_display(page)
            gate.get_by_role("button", name="Check files").click()
            confirm = page.get_by_role("dialog", name="Turn on face recognition?")
            expect(confirm).to_be_visible()
            check_display(page)
            assert not server.models_available()
            confirm.get_by_role("button", name="Turn on").press("Enter")
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.get_by_label("I understand that my data may not be recoverable without a safety copy.").check()
            page.get_by_role("button", name="Skip for now", exact=True).click()
            _settings(page, "System details")
            section = page.get_by_role("region", name="Face recognition")
            expect(section.get_by_text("Non-commercial research only.", exact=False)).to_be_visible()
            system = page.locator(".sf-system")
            expect(system.get_by_text("Data protection", exact=True)).to_be_visible()
            expect(system).not_to_contain_text(re.compile(r"SQLCipher|AES-256|logical CPU|Darwin|127\.0\.0\.1|socket guard", re.I))
            first = server.model_activation.active_state().active_bundle_id
            section.get_by_role("button", name="Change recognition files…").press("Enter")
            select_pair(page, 2)
            page.get_by_role("button", name=re.compile("^Business or paid use")).click()
            page.get_by_role("button", name="Supplier licence").click()
            page.get_by_label("Model supplier").fill("Example supplier")
            page.get_by_label("Licence or invoice number").fill("Example licence")
            consent_and_check(page)
            confirm = page.get_by_role("dialog", name="Change recognition files?")
            expect(confirm).to_be_visible()
            check_display(page)
            assert server.model_activation.active_state().active_bundle_id == first
            confirm.get_by_role("button", name="Change files", exact=True).press("Enter")
            expect(section.get_by_role("button", name="Use previous files…")).to_be_enabled()
            assert server.model_activation.active_state().previous_bundle_id == first
            expect(section.get_by_text("Recognition is ready")).to_be_visible()
            check_display(page)
            page.get_by_role("button", name="About & support").click()
            page.get_by_role("button", name="Copy report").click()
            expect(page.get_by_role("button", name="Report copied")).to_be_visible()
            report = page.evaluate("navigator.clipboard.readText()")
            assert json.loads(report)["recognition"]["running"] and not forbidden.search(report)
            with page.expect_download() as download:
                page.get_by_role("button", name="Save support file…").click()
            with zipfile.ZipFile(download.value.path()) as package:
                for member in package.namelist():
                    assert not forbidden.search(package.read(member).decode()), member
            page.get_by_role("button", name="Activity log").click()
            page.get_by_text("Recognition file chosen", exact=True).first.click()
            page.get_by_text("Technical details", exact=True).click()
            check_display(page)
            page.get_by_role("button", name="Copy reference for support").click()
            expect(page.get_by_role("button", name="Reference copied")).to_be_visible()
            assert page.evaluate("navigator.clipboard.readText()").startswith("SFE-LOG-")
            page.get_by_role("button", name="Done", exact=True).click()
            with page.expect_download() as exported:
                page.get_by_role("button", name="Export…", exact=True).click()
            activity = exported.value.path().read_text(encoding="utf-8")
            assert "Recognition file chosen" in activity and not forbidden.search(activity)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_model_gate_restores_safety_backup_and_records_verified_lineage(tmp_path):
    from playwright.sync_api import sync_playwright
    from sentriface.embedding_space import LIBRARY_SPACE_KEY

    server, thread, (older, bundle) = _model_rollback_server(tmp_path, use_graphs=True)
    store = server.engine.store
    try:
        with sync_playwright() as playwright:
            browser, page = _owner_page(playwright, server)
            working_space = store.library_embedding_space()
            original_space = server.model_activation.runtime_factory(older, server.engine.config).embedding_space
            person = store.create_person("Synthetic lineage fixture")
            vector = (1.0,) + (0.0,) * (server.config.embedding_dim - 1)
            saved = store.add_embedding(person.person_id, vector, 1.0)
            with store._connect() as conn:
                conn.execute("DELETE FROM app_settings WHERE key = ?", (LIBRARY_SPACE_KEY,))
            unknown = server.backups.create_backup(reason="unknown-lineage-fixture")
            inventory = store.embedding_inventory_fingerprint()
            with store._connect() as conn:
                conn.execute("DELETE FROM embeddings WHERE embedding_id = ?", (saved.embedding_id,))
            working_vector = (0.0, 1.0) + (0.0,) * (server.config.embedding_dim - 2)
            working = store.add_embedding(person.person_id, working_vector, 1.0)
            store.require_library_space(working_space, bind=True, evidence="fixture:working",
                                        verified_inventory=store.embedding_inventory_fingerprint())
            server.engine.reload_after_restore()

            def restore():
                dialog = page.get_by_role("dialog", name="Restore from a backup", exact=True)
                dialog.get_by_role("checkbox", name="I understand that newer records will be replaced.").check()
                dialog.get_by_role("button", name="Continue…").click()
                final = page.get_by_role("dialog", name="Restore now?")
                final.get_by_role("textbox", name="Type RESTORE to confirm").fill("RESTORE")
                with page.expect_response(lambda reply: reply.url.endswith("/api/backups/restore")) as restored:
                    final.get_by_role("button", name="Restore", exact=True).click()
                assert restored.value.ok, restored.value.status

            page.reload()
            _settings(page, "Backups & restore")
            page.get_by_role("button", name=re.compile("^Actions for the backup made")).first.click()
            page.get_by_role("menuitem", name=re.compile("^Restore from Backup")).click()
            restore()
            gate = page.get_by_role("region", name="Set up face recognition")
            expect(gate).to_be_visible()
            assert not server.models_available()
            assert not server.engine.index.search(vector, 1)

            gate.get_by_role("button", name="Restore from a backup…").click()
            page.get_by_role("dialog", name="Backups & restore").get_by_role("button", name=re.compile("^Safety backup")).click()
            restore()
            expect(page.get_by_role("navigation", name="Main navigation")).to_be_visible()
            assert server.models_available()
            assert server.engine.index.search(working_vector, 1)[0].embedding_id == working.embedding_id
            assert server.model_activation.active_state().active_bundle_id == bundle.bundle_id

            server.backups.restore_backup(unknown.backup_id, str(uuid.uuid4()), reload_callback=server.engine.reload_after_restore)
            page.reload()
            status = _api(page, "/api/models/status")["body"]
            assert all(item["bundle_id"] != older.bundle_id for item in status["candidate_bundles"])
            with page.expect_file_chooser() as chooser:
                gate.get_by_role("button", name="Choose models…").click()
            chooser.value.set_files([older.directory / "detector.onnx", older.directory / "recognizer.onnx"])
            gate.get_by_role("button", name=re.compile("^Non-commercial research")).click()
            # Same embedding space, different declaration. The most recent copy
            # must not replace the selected original during a failed recheck.
            owner = gate.get_by_label("Organization or owner", exact=False)
            owner.fill("Other lab")
            gate.get_by_label(re.compile("^I confirm that I am allowed")).check()
            with page.expect_response(lambda reply: reply.url.endswith("/api/models/install")) as copied:
                gate.get_by_role("button", name="Check files").click()
            assert copied.value.json()["code"] == "model_library_incompatible"
            alternate = server.model_bundles.list_bundles(limit=1)[0]
            assert alternate.bundle_id not in {older.bundle_id, bundle.bundle_id}
            assert copied.value.json()["candidate_bundle"]["bundle_id"] == alternate.bundle_id
            expect(gate.get_by_role("button", name="Check again")).to_be_visible()
            owner.fill("")
            gate.get_by_label(re.compile("^I confirm that I am allowed")).check()
            with page.expect_response(lambda reply: reply.url.endswith("/api/models/install")) as repeated:
                gate.get_by_role("button", name="Check files").click()
            duplicate = repeated.value.json()
            assert duplicate["code"] == "model_bundle_exists"
            assert duplicate["candidate_bundle"]["bundle_id"] == older.bundle_id
            with page.expect_response(lambda reply: reply.url.endswith("/api/models/activation/prepare")) as rechecked:
                gate.get_by_role("button", name="Check again").click()
            assert rechecked.value.json()["code"] == "model_library_incompatible"
            expect(gate.get_by_role("alert")).to_contain_text("do not match this library")

            gate.get_by_role("button", name="Verify original files…").click()
            dialog = page.get_by_role("dialog", name="Verify original files")
            expect(dialog.get_by_role("combobox", name="Recognition files")).to_have_value("Copied recognition files")
            with page.expect_response(lambda reply: "/api/models/lineage?" in reply.url) as inspected:
                dialog.get_by_role("button", name="Check files").click()
            assert inspected.value.ok, inspected.value.json()
            assert f"bundle_id={older.bundle_id}" in inspected.value.url
            found = inspected.value.json()
            assert found["space_id"] == original_space.fingerprint and found["inventory"] == inventory
            assert found["pipeline"]["recognizer_sha256"] == older.components["recognizer"]["sha256"]

            assert original_space.fingerprint not in dialog.inner_text() and inventory not in dialog.inner_text()
            expect(dialog.get_by_label("Original file pair code")).to_have_attribute("type", "password")
            expect(dialog.get_by_label("Library code")).to_have_attribute("type", "password")
            submit = dialog.get_by_role("button", name="Record verified identity")
            dialog.get_by_label("Original file pair code").fill(original_space.fingerprint)
            dialog.get_by_label("Library code").fill("0" * 64)
            dialog.get_by_role("textbox", name="Evidence reference").fill("fixture:original")
            expect(submit).to_be_disabled()

            bad = page.request.post(f"http://127.0.0.1:{server.server_port}/api/models/lineage",
                                    headers={name: inspected.value.request.headers[name]
                                             for name in ("x-sentriface-session", "x-sentriface-window")},
                                    data={"bundle_id": older.bundle_id, "space_id": original_space.fingerprint,
                                          "inventory": "0" * 64, "evidence_reference": "fixture:original"})
            assert bad.status == 409 and bad.json()["code"] == "model_lineage_mismatch"
            assert store.library_embedding_space() is None
            dialog.get_by_label("Library code").fill(inventory)
            with page.expect_response(lambda reply: reply.url.endswith("/api/models/lineage")) as bound:
                submit.click()
            assert bound.value.ok, bound.value.json()
            assert not bound.value.json()["ready"]
            assert server.model_activation.active_state().active_bundle_id == bundle.bundle_id
            assert store.library_embedding_space() == original_space
            gate.get_by_role("button", name="Check again").click()
            activate = page.get_by_role("dialog", name="Turn on face recognition?")
            expect(activate).to_contain_text("you need both original files")
            activate.get_by_role("button", name="Turn on").click()
            expect(page.get_by_role("navigation", name="Main navigation")).to_be_visible()
            assert server.model_activation.active_state().active_bundle_id == older.bundle_id
            assert server.engine.index.search(vector, 1)[0].embedding_id == saved.embedding_id
            assert store.list_embeddings_for_person(person.person_id)[0].vector == vector
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_issue122_use_previous_model_files_from_system_details(tmp_path):
    """Issue #122 A13: rollback through the existing prepare/execute, with stale, expired and failed paths."""
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright

    server, thread, (first, second) = _model_rollback_server(tmp_path)
    activation = server.model_activation
    try:
        with sync_playwright() as playwright:
            browser, page = _owner_page(playwright, server)
            section = page.get_by_role("region", name="Face recognition")
            use = section.get_by_role("button", name="Use previous files…")
            expect(use).to_be_enabled()
            dialog = page.get_by_role("dialog", name="Switch back?")

            # Stale: another activation lands between the check and the confirmation.
            use.click()
            expect(dialog).to_contain_text("use your previous files")
            def switch_back():
                plan = activation.prepare_rollback()
                activation.execute(plan["token"], str(uuid.uuid4()), actor={"user_id": "other", "username": "other"})
            switch_back()
            assert activation.active_state().active_bundle_id == first.bundle_id
            dialog.get_by_role("button", name="Switch back").click()
            expect(dialog).to_be_hidden()
            expect(section.get_by_role("alert")).to_contain_text("The files changed after they were checked.")
            assert activation.active_state().active_bundle_id == first.bundle_id
            switch_back()
            assert activation.active_state().active_bundle_id == second.bundle_id

            # Expired: the confirmation waited past the server's preparation window.
            use.click()
            expect(dialog).to_be_visible()
            real_now = activation._now
            activation._now = lambda: datetime.now(timezone.utc) + timedelta(hours=1)
            dialog.get_by_role("button", name="Switch back").click()
            expect(section.get_by_role("alert")).to_contain_text("The check expired before it was confirmed.")
            activation._now = real_now
            assert activation.active_state().active_bundle_id == second.bundle_id

            # Failed: the runtime swap fails; the current pair stays active.
            use.click()
            expect(dialog).to_be_visible()
            activation._failure_injector = lambda checkpoint: (_ for _ in ()).throw(RuntimeError(f"injected at {tmp_path}")) if checkpoint == "after_runtime_swap" else None
            dialog.get_by_role("button", name="Switch back").click()
            expect(section.get_by_role("alert")).to_contain_text("Check the pair again.")
            expect(section.get_by_role("alert")).not_to_contain_text(str(tmp_path))
            activation._failure_injector = None
            assert activation.active_state().active_bundle_id == second.bundle_id

            # Cancel leaves everything unchanged; Escape returns focus to the action.
            use.click()
            expect(dialog).to_be_visible()
            page.keyboard.press("Escape")
            expect(dialog).to_be_hidden()
            expect(use).to_be_focused()

            # Success.
            use.click()
            with page.expect_response(lambda reply: reply.url.endswith("/api/models/rollback/execute")) as executed:
                dialog.get_by_role("button", name="Switch back").click()
            assert executed.value.ok and executed.value.json()["result"]["committed"]
            expect(dialog).to_be_hidden()
            assert activation.active_state().active_bundle_id == first.bundle_id
            assert activation.active_state().previous_bundle_id == second.bundle_id
            expect(section.get_by_text("Recognition is ready")).to_be_visible()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_retained_pair_cannot_replace_the_pair_bound_to_saved_faces(tmp_path):
    from playwright.sync_api import sync_playwright
    from sentriface.model_activation import ModelActivationRefused

    server, thread, (first, second) = _model_rollback_server(tmp_path)
    try:
        activation = server.model_activation
        state = activation.active_state()
        assert state.previous_bundle_id == first.bundle_id
        assert activation.rollback_status(state)["rollback_available"]
        store = server.engine.store
        person = store.create_person("Saved face")
        store.add_embedding(person.person_id, (1.0,) + (0.0,) * 511, 1.0)
        with sync_playwright() as playwright:
            browser, page = _owner_page(playwright, server)
            section = page.get_by_role("region", name="Face recognition")
            expect(section.get_by_text("The previous files don’t work", exact=False)).to_be_visible()
            expect(section.get_by_role("button", name="Use previous files…")).to_be_disabled()
            browser.close()
        with pytest.raises(ModelActivationRefused, match="saved or staged"):
            activation.prepare_rollback()
        assert activation.active_state().active_bundle_id == second.bundle_id
        assert store.library_embedding_space() == server.engine.embedding_space
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_issue122_use_previous_model_files_is_unavailable_without_an_earlier_pair(tmp_path):
    from playwright.sync_api import sync_playwright

    server, thread, _ = _model_rollback_server(tmp_path, bundles=1)
    try:
        with sync_playwright() as playwright:
            browser, page = _owner_page(playwright, server)
            section = page.get_by_role("region", name="Face recognition")
            expect(section.get_by_text("No previous files are available.")).to_be_visible()
            expect(section.get_by_role("button", name="Use previous files…")).to_be_disabled()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_model_gate_retains_files_and_rejects_invalid_pairs_without_runtime_text(tmp_path):
    """Issue #122 A8: a damaged model file fails the real ONNX check; a retry checks fresh uploads."""
    from playwright.sync_api import sync_playwright
    from sentriface.api_server import create_server

    server = create_server(port=0, data_dir=tmp_path / "data", runtime="onnx")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    damaged = tmp_path / "détecteur.ONNX"
    damaged.write_bytes(b"not an onnx graph" * 64)
    recognizer = tmp_path / "matching.onnx"
    recognizer.write_bytes(b"also not an onnx graph" * 64)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM") or None)
            page = browser.new_context(viewport={"width": 390, "height": 1000}).new_page()
            page.set_default_timeout(15000)
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            _field(page, "Account name").fill("smoke-owner")
            _field(page, "Password").fill(PASSWORD)
            _field(page, "Confirm password").fill(PASSWORD)
            page.get_by_role("button", name="Create account", exact=True).click()
            gate = page.get_by_role("region", name="Set up face recognition")
            expect(gate).to_be_visible()
            expect(gate.get_by_role("list", name="Setup progress")).to_contain_text("2 · Face recognition")
            gate.get_by_role("button", name="I need help").press("Enter")
            expect(page.get_by_role("dialog")).to_contain_text("support@sentriface.in")
            page.keyboard.press("Escape")
            expect(gate.get_by_role("button", name="I need help")).to_be_focused()

            def choose(label, files):
                with page.expect_file_chooser() as chooser:
                    gate.get_by_role("button", name=label, exact=True).press("Enter")
                chooser.value.set_files(files)

            choose("Choose models…", [damaged])
            expect(gate.get_by_text("1 of 2 files selected")).to_be_visible()
            choose("Add file…", [recognizer])
            gate.get_by_role("button", name="Non-commercial research").click()
            confirm = gate.get_by_label(re.compile("^I confirm that I am allowed"))
            confirm.check()
            gate.get_by_label("Organization or owner", exact=False).fill("Test lab")
            expect(confirm).not_to_be_checked()
            confirm.check()
            gate.get_by_role("button", name="Advanced options").click()
            choose("Choose settings…", {"name": "thresholds.json", "mimeType": "application/json", "buffer": b"{}"})
            expect(confirm).not_to_be_checked()
            gate.get_by_role("button", name="Use default settings").click()
            check = gate.get_by_role("button", name="Check files")
            alert = gate.get_by_role("alert")
            for attempt in range(2):
                if attempt:
                    choose("Change…", [damaged, recognizer])
                expect(confirm).not_to_be_checked()
                expect(check).to_be_disabled()
                confirm.check()
                with page.expect_response(lambda reply: reply.url.endswith("/api/models/install")) as installed:
                    check.click()
                assert installed.value.status >= 400
                expect(alert).to_contain_text("A file may be damaged or incomplete.")
                expect(alert).not_to_contain_text(re.compile("ONNXRuntime|protobuf|/data/|\\.model-authority", re.I))
                expect(gate.get_by_text("2 files selected")).to_be_visible()

            def graph(index):
                return {"name": f"sample-{index}.onnx", "mimeType": "application/octet-stream",
                        "buffer": _model_graph("recognizer", index)}

            choose("Change…", [graph(1), graph(1)])
            confirm.check()
            check.click()
            expect(alert).to_contain_text("same file twice")
            choose("Add file…", [graph(2)])
            confirm.check()
            check.click()
            expect(alert).to_contain_text("can’t tell")
            assert not server.model_bundles.list_bundles()
            assert not server.model_ready
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=10)


# Issue #124: Skip for now holds the batch's decision context until its request and the read of
# the batch have settled. Requests are held and released explicitly; nothing relies on timing.

SKIP_FACES = 3
# Clicks Skip twice, New person once and presses S and N, all in one task, before React renders.
_SKIP_BURST = """() => {
  const button = name => [...document.querySelectorAll('.review-decide button')].find(b => b.textContent.trim().startsWith(name));
  const skip = button('Skip for now'), create = button('Create new person');
  skip.click(); skip.click(); create.click();
  for (const key of ['s', 'n']) skip.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true }));
  return [skip.disabled, create.disabled];
}"""


def _skip_batch(page, path, occasion):
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(path))
    page.get_by_role("button", name="Confirm Event grouping").click()
    _event_details(page, page.get_by_role("region", name="Event details"), occasion, "Dock 7")


def _skip_review(app, monkeypatch, faces=SKIP_FACES, occasion="Skip check"):
    """A signed-in Review photos batch whose faces are separate groups with no suggestion."""
    dim = app.server.config.embedding_dim

    def vector(slot):
        values = [0.0] * dim
        values[slot] = 1.0
        return tuple(values)

    monkeypatch.setattr(app.server.engine.embedder, "encode", lambda _path, face: vector(dim - 1 - face.box.x // STRIP))
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    _skip_batch(page, _wide_image(app.tmp / "skip.png", faces, 124), occasion)
    expect(page.get_by_role("heading", name=f"Face 1 of {faces}")).to_be_visible()
    page.wait_for_load_state("networkidle")
    _clear_toasts(page)
    return page


def _until(page, predicate, message):
    deadline = time.monotonic() + 10
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError(message)
        page.wait_for_timeout(25)


def _hold_skips(page):
    held = []

    def hold(route):
        held.append(route)

    page.route("**/api/queue-skip", hold)
    return held


def _decide(page, name):
    return page.get_by_role("group", name="Decide this face").get_by_role("button", name=name)


def _skipped_faces(page):
    return page.get_by_role("button", name=re.compile(r"· Skipped for now"))


def test_issue124_skip_refuses_conflicting_decisions_until_it_settles(app, multi_face, monkeypatch):
    page = _skip_review(app, monkeypatch)
    held = _hold_skips(page)
    skip, create = _decide(page, "Skip for now"), _decide(page, "Create new person")

    # A second Skip, New person and the S and N shortcuts in the same task as the first Skip, so
    # every button is still enabled in the DOM: only the guard taken in the handler can refuse them.
    assert page.evaluate(_SKIP_BURST) == [False, False]
    _until(page, lambda: held, "Skip did not send its request")
    expect(skip).to_be_disabled()
    expect(skip).to_have_attribute("data-loading", "true")
    expect(create).to_be_disabled()
    expect(_decide(page, "Browse People")).to_be_disabled()
    # After the render a real keypress finds no enabled decision either.
    page.locator(".batch-stage").focus()
    page.keyboard.press("n")
    page.keyboard.press("s")
    page.wait_for_timeout(300)  # observation window for a second request; it must not appear
    assert len(held) == 1
    expect(page.get_by_role("dialog", name="New person")).to_have_count(0)
    expect(page.get_by_role("heading", name="Face 1 of 3")).to_be_visible()
    # Leaving the batch and moving between faces stay available.
    expect(page.get_by_role("button", name="Batches", exact=True)).to_be_enabled()
    expect(page.locator(".review-evidence-strip [data-review-face]").first).to_be_enabled()

    with page.expect_response(lambda reply: "/api/queue-groups?" in reply.url):
        held[0].continue_()
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(_skipped_faces(page)).to_have_count(1)
    assert len(held) == 1

    # The next decision starts normally, and no late completion closes it.
    _decide(page, "Create new person").click()
    form = page.get_by_role("dialog", name="New person")
    expect(form).to_be_visible()
    expect(_field(form, "Name")).to_have_attribute("placeholder", "Somebody 1")
    _field(form, "Rank").fill("Driver")
    page.wait_for_load_state("networkidle")
    expect(form).to_be_visible()
    expect(_field(form, "Rank")).to_have_value("Driver")
    assert len(held) == 1


def test_issue124_refused_skip_keeps_the_face_and_can_be_retried(app, multi_face, monkeypatch):
    page = _skip_review(app, monkeypatch)
    held = _hold_skips(page)
    selected = page.locator(".review-evidence-strip [data-review-face][aria-pressed=true]")
    expect(selected).to_have_count(1)
    face = selected.get_attribute("aria-label")
    _decide(page, "Skip for now").click()
    _until(page, lambda: held, "Skip did not send its request")
    held[0].fulfill(status=400, content_type="application/json",
                    body=json.dumps({"error": "This identity group is no longer pending", "code": "invalid_input"}))
    expect(page.locator(TOAST).filter(has_text="This identity group is no longer pending")).to_be_visible()
    # A definite refusal: same face, same selection, decisions available again.
    expect(page.get_by_role("heading", name="Face 1 of 3")).to_be_visible()
    expect(selected).to_have_attribute("aria-label", face)
    expect(_decide(page, "Skip for now")).to_be_enabled()
    expect(_decide(page, "Create new person")).to_be_enabled()
    expect(_skipped_faces(page)).to_have_count(0)

    page.unroute("**/api/queue-skip")
    _decide(page, "Skip for now").click()
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(_skipped_faces(page)).to_have_count(1)


def test_issue124_lost_skip_responses_are_read_back_before_deciding(app, multi_face, monkeypatch):
    page = _skip_review(app, monkeypatch)
    held = _hold_skips(page)
    reads = []
    page.on("request", lambda request: "/api/queue-groups?" in request.url and reads.append(request.url))

    # The request never reaches SentriFace: the batch is read back, the face still needs a
    # decision, and nothing is sent again on the operator's behalf.
    _decide(page, "Skip for now").click()
    _until(page, lambda: held, "Skip did not send its request")
    before = len(reads)
    held[0].abort("connectionreset")
    expect(page.locator(TOAST).filter(has_text="Skip for now was not confirmed")).to_be_visible()
    assert len(reads) > before
    expect(page.get_by_role("heading", name="Face 1 of 3")).to_be_visible()
    expect(_decide(page, "Skip for now")).to_be_enabled()
    expect(_skipped_faces(page)).to_have_count(0)
    assert len(held) == 1
    _clear_toasts(page)

    # The skip is saved but its response is lost: the read-back finds it and moves on, once.
    _decide(page, "Skip for now").click()
    _until(page, lambda: len(held) == 2, "Skip did not send its second request")
    saved = held[1].fetch()
    assert saved.ok
    held[1].abort("connectionreset")
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(_skipped_faces(page)).to_have_count(1)
    expect(page.locator(TOAST).filter(has_text="Group skipped for now")).to_be_visible()
    assert len(held) == 2


def test_issue124_saved_skip_with_a_failed_read_uses_the_existing_recovery(app, multi_face, monkeypatch):
    page = _skip_review(app, monkeypatch)
    held = _hold_skips(page)
    _decide(page, "Skip for now").click()
    _until(page, lambda: held, "Skip did not send its request")
    failed = []

    def fail_reads(route):
        failed.append(route.request.url)
        route.fulfill(status=503, content_type="application/json", body=json.dumps({"error": "Temporarily unavailable"}))

    page.route("**/api/queue-groups?*", fail_reads)
    held[0].continue_()
    # The skip was saved; the batch could not be read. The existing recovery state takes over and
    # no decision is offered from the out-of-date face list.
    recovery = page.get_by_role("alert").filter(has_text="This batch could not be opened")
    expect(recovery).to_be_visible()
    assert failed
    expect(page.get_by_role("group", name="Decide this face")).to_have_count(0)
    expect(page.get_by_role("heading", name=re.compile(r"^Face \d of 3$"))).to_have_count(0)

    # Faces cannot be opened over the recovery state from the out-of-date list.
    expect(page.locator(".review-evidence-strip [data-review-face]").first).to_be_disabled()
    expect(page.locator(".review-box").first).to_be_disabled()

    page.unroute("**/api/queue-groups?*")
    recovery.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(_decide(page, "Create new person")).to_be_enabled()
    expect(_skipped_faces(page)).to_have_count(1)
    assert len(held) == 1


def test_issue124_late_skip_completion_leaves_a_newer_face_and_batch_alone(app, multi_face, monkeypatch):
    page = _skip_review(app, monkeypatch, occasion="First batch")
    held = _hold_skips(page)

    # Moving to another face of the same batch while Skip is saving: that face stays open.
    _decide(page, "Skip for now").click()
    _until(page, lambda: held, "Skip did not send its request")
    page.locator(".review-evidence-strip [data-review-face]").nth(2).click()
    expect(page.get_by_role("heading", name="Face 3 of 3")).to_be_visible()
    expect(_decide(page, "Create new person")).to_be_disabled()
    held[0].continue_()
    expect(_skipped_faces(page)).to_have_count(1)
    expect(_decide(page, "Create new person")).to_be_enabled()
    expect(page.get_by_role("heading", name="Face 3 of 3")).to_be_visible()

    # A second batch is opened while the first batch's skip is still being saved.
    _decide(page, "Skip for now").click()
    _until(page, lambda: len(held) == 2, "Skip did not send its second request")
    first_session = held[1].request.post_data_json["session_id"]
    page.get_by_role("button", name="Batches", exact=True).click()
    _skip_batch(page, _wide_image(app.tmp / "second.png", 2, 125), "Second batch")
    expect(page.get_by_role("heading", name="Face 1 of 2")).to_be_visible()
    expect(_decide(page, "Create new person")).to_be_enabled()
    # Skip in the second batch too, and hold it.
    _decide(page, "Skip for now").click()
    _until(page, lambda: len(held) == 3, "Skip did not send its third request")
    second_session = held[2].request.post_data_json["session_id"]
    assert second_session != first_session
    first_reads = []
    page.on("request", lambda request: f"session_id={first_session}" in request.url and first_reads.append(request.url))

    # The first batch's response arrives last-but-one: it must not reopen the first batch, read it,
    # or release the second batch's Skip.
    with page.expect_response(lambda reply: reply.url.endswith("/api/queue-skip") and reply.request.post_data_json["session_id"] == first_session):
        held[1].continue_()
    page.wait_for_timeout(300)  # observation window for a stray read of the first batch
    assert first_reads == []
    expect(page.get_by_role("heading", name="Face 1 of 2")).to_be_visible()
    expect(page.get_by_text("Second batch", exact=False).first).to_be_visible()
    expect(_decide(page, "Skip for now")).to_have_attribute("data-loading", "true")
    expect(_decide(page, "Create new person")).to_be_disabled()

    held[2].continue_()
    expect(page.get_by_role("heading", name="Face 2 of 2")).to_be_visible()
    expect(_decide(page, "Create new person")).to_be_enabled()

    # Returning to the first batch reads it from the server: both of its skips were saved.
    page.get_by_role("button", name="Batches", exact=True).click()
    # The open batch's Continue is pressed; the other row is the batch to switch to.
    page.locator(".batch-library-row").get_by_role("button", name="Continue", pressed=False).click()
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(_skipped_faces(page)).to_have_count(2)

    # Switching batches while a skip is saving, with the switch still loading when the late
    # response arrives: the response must not read (and so reopen) the first batch.
    _decide(page, "Skip for now").click()
    _until(page, lambda: len(held) == 4, "Skip did not send its fourth request")
    loads = []

    def hold_load(route):
        loads.append(route)

    page.route(f"**/api/queue-groups?session_id={second_session}*", hold_load)
    page.get_by_role("button", name="Batches", exact=True).click()
    page.locator(".batch-library-row").get_by_role("button", name="Continue", pressed=False).click()
    _until(page, lambda: loads, "the second batch was not requested")
    first_reads.clear()  # the reads made when the first batch was reopened above
    with page.expect_response(lambda reply: reply.url.endswith("/api/queue-skip") and reply.request.post_data_json["session_id"] == first_session):
        held[3].continue_()
    page.wait_for_timeout(300)  # observation window for a stray read of the first batch
    assert first_reads == []
    page.unroute(f"**/api/queue-groups?session_id={second_session}*")
    loads[0].continue_()
    expect(page.get_by_role("heading", name="Face 2 of 2")).to_be_visible()
    expect(page.get_by_text("Second batch", exact=False).first).to_be_visible()
    expect(_decide(page, "Create new person")).to_be_enabled()


def test_issue124_read_back_never_reuses_a_read_started_before_the_skip_finished(app, multi_face, monkeypatch):
    page = _skip_review(app, monkeypatch)
    held = _hold_skips(page)
    _decide(page, "Skip for now").click()
    _until(page, lambda: held, "Skip did not send its request")
    # Refresh batches while the skip is saving: its read of this batch starts, and is answered,
    # before the skip is saved, but reaches the page only afterwards.
    loads = []

    def hold_load(route):
        loads.append(route)

    page.route("**/api/queue-groups?*", hold_load)
    page.get_by_role("button", name="Batches", exact=True).click()
    page.get_by_role("button", name="Refresh batches", exact=True).click()
    _until(page, lambda: loads, "Refresh did not read the batch")
    before_skip = loads[0].fetch()
    held[0].continue_()
    # The read-back is its own request, after the skip.
    _until(page, lambda: len(loads) == 2, "the skip was not read back with a new request")
    with page.expect_response(lambda reply: "/api/queue-encounters?" in reply.url):
        loads[1].continue_()
    # The older answer arrives last; it must not replace the read-back.
    loads[0].fulfill(response=before_skip)
    page.unroute("**/api/queue-groups?*")
    page.locator(".batch-library-row").get_by_role("button", name="Continue").click()
    expect(page.get_by_role("heading", name="Face 2 of 3")).to_be_visible()
    expect(_skipped_faces(page)).to_have_count(1)
    expect(_decide(page, "Create new person")).to_be_enabled()


def test_a16_review_photos_quality_switch_sits_right_of_its_text_and_still_works(app):
    """A16 (#123 follow-up): r4 Options row; keyboard, persistence and the off warning are unchanged."""
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    switch = page.get_by_role("switch", name="Prefer good-quality photos for recognition")
    expect(switch).to_be_checked()
    expect(switch).to_have_accessible_description(re.compile(r"^When a person appears in several photos of a batch"))
    row = page.locator(".batch-options .sf-r")
    title = row.get_by_text("Prefer good-quality photos for recognition", exact=True)
    track = row.locator(".mantine-Switch-track")
    title_box, track_box, row_box = title.bounding_box(), track.bounding_box(), row.bounding_box()
    assert title_box["x"] + title_box["width"] <= track_box["x"]
    assert abs((row_box["x"] + row_box["width"]) - (track_box["x"] + track_box["width"]) - 14) <= 1
    assert (track_box["width"], track_box["height"]) == (34, 20)
    switch.focus()
    page.keyboard.press("Space")
    expect(switch).not_to_be_checked()
    expect(page.get_by_text("Low-quality samples can produce less reliable matches.")).to_be_visible()
    page.reload()
    switch = page.get_by_role("switch", name="Prefer good-quality photos for recognition")
    expect(switch).not_to_be_checked()
    page.locator(".batch-options .mantine-Switch-track").click()
    expect(switch).to_be_checked()
    expect(page.get_by_text("Low-quality samples can produce less reliable matches.")).to_have_count(0)


class _ProfileServer:
    """One synthetic source runtime with a simulated development profile (#242)."""

    def __init__(self, data_dir: Path, profile: str | None):
        from sentriface.api_server import create_server

        self.server = create_server(port=0, data_dir=data_dir, runtime="dev", development_profile=profile)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self.server

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=10)


def _profile_page(browser, server, tmp):
    page = _App(browser, f"http://127.0.0.1:{server.server_port}/", tmp, server).page()
    if server.auth.setup_required():
        _sign_up(page)
    else:
        _sign_in(page, "smoke-owner", PASSWORD)
        page.get_by_role("navigation", name="Main navigation").get_by_role("button", name="People", exact=True).wait_for()
    return page


def _profile_shot(page, name):
    # Settle toasts and Mantine transitions so the evidence shows the final screen.
    _clear_toasts(page)
    page.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')")
    _shot(page, name)


def _profile_indicators(page, label):
    page.get_by_role("button", name=re.compile("^Notifications")).click()
    notice = page.get_by_role("dialog", name="Notifications").or_(page.locator(".shell-notification-popover"))
    expect(notice.get_by_text(f"{label} development profile", exact=True)).to_be_visible()
    expect(notice.get_by_text("Simulated for source development. No license is active.", exact=True)).to_be_visible()
    _profile_shot(page, f"242-{label.lower()}-notification")
    page.keyboard.press("Escape")
    _settings(page, "License & activation")
    expect(page.get_by_text(f"{label} · Simulated for source development. No license is active.", exact=True)).to_be_visible()
    expect(page.get_by_text("Activation is not required", exact=True)).to_be_visible()
    _profile_shot(page, f"242-{label.lower()}-settings-license")


def test_development_profiles_switch_restricted_fields_without_losing_them(tmp_path):
    """#242 Defence → Civilian → Defence on one disposable synthetic library, with fictional data."""
    from playwright.sync_api import sync_playwright

    data = tmp_path / "data"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM") or None)
        try:
            with _ProfileServer(data, "defence") as server:
                page = _profile_page(browser, server, tmp_path)
                dialog = _no_photo_form(page)
                expect(_field(dialog, "Rank")).to_be_visible()
                expect(_field(dialog, "Country")).to_be_visible()
                _field(dialog, "Name").fill("Fictional Traveller")
                _fill_no_photo_context(page, dialog, rank="Quartermaster")
                _profile_shot(page, "242-defence-create-person")
                dialog.get_by_role("button", name="Add person", exact=True).click()
                expect(dialog).to_be_hidden()
                identifier = _person(page, "Fictional Traveller")["person_id"]
                expect(page.get_by_placeholder("Search name, ID, role, country or Labels")).to_be_visible()
                _open_profile(page, "Fictional Traveller")
                expect(page.get_by_text("Quartermaster", exact=True).first).to_be_visible()
                _profile_shot(page, "242-defence-person-details")
                _profile_indicators(page, "Defence")
                page.context.close()

            with _ProfileServer(data, "civilian") as server:
                page = _profile_page(browser, server, tmp_path)
                dialog = _no_photo_form(page)
                expect(_field(dialog, "Name")).to_be_visible()
                expect(_field(dialog, "Rank")).to_have_count(0)
                expect(_field(dialog, "Country")).to_have_count(0)
                _profile_shot(page, "242-civilian-create-person")
                page.keyboard.press("Escape")
                expect(dialog).to_be_hidden()
                search = page.get_by_placeholder("Search name, ID or labels")
                expect(search).to_be_visible()
                search.fill("Quartermaster")
                expect(page.get_by_role("button", name="Open Fictional Traveller", exact=True)).to_have_count(0)
                search.fill("Fictional")
                expect(page.get_by_role("button", name="Open Fictional Traveller", exact=True)).to_be_visible()
                _profile_shot(page, "242-civilian-people-search")
                search.fill("")
                _open_profile(page, "Fictional Traveller")
                expect(page.get_by_text("Quartermaster", exact=True)).to_have_count(0)
                expect(page.get_by_text("India", exact=True)).to_have_count(0)
                _profile_shot(page, "242-civilian-person-details")
                body = json.dumps(_api(page, f"/api/person?person_id={identifier}")["body"])
                assert "Quartermaster" not in body and "India" not in body
                assert _api(page, "/api/find?q=Quartermaster")["body"]["people"] == []
                _profile_indicators(page, "Civilian")
                page.context.close()

            with _ProfileServer(data, "defence") as server:
                page = _profile_page(browser, server, tmp_path)
                assert _api(page, f"/api/person?person_id={identifier}")["body"]["person"]["metadata"]["rank"] == "Quartermaster"
                _open_profile(page, "Fictional Traveller")
                expect(page.get_by_text("Quartermaster", exact=True).first).to_be_visible()
                page.context.close()
        finally:
            browser.close()
