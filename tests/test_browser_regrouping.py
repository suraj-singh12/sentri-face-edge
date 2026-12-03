"""Opt-in operator regression for cancellable, pre-review batch regrouping."""
import json
import os
import re

import pytest

from test_browser_operator_flows import app, multi_face, _api, _tab, _wide_image, _event_details
from test_browser_smoke import _sign_up, _field, expect

pytestmark = pytest.mark.skipif(not os.environ.get("SENTRIFACE_BROWSER_SMOKE"), reason="Opt-in browser regression")


def test_regroup_cancel_retry_reload_and_read_only_after_decision(app, multi_face, monkeypatch):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    paths = [str(_wide_image(app.tmp / f"photo-{index}.png", 1, 200 + index)) for index in range(3)]
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(paths)
    page.get_by_role("button", name="Multiple Events", exact=True).click()
    page.get_by_role("button", name="Confirm Event grouping").click()
    page.get_by_role("button", name="Review", exact=True).first.click()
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
    page.get_by_role("button", name="Review", exact=True).first.click()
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


def test_stale_grouping_keeps_editor_and_supports_reload(app, multi_face):
    page = app.page()
    _sign_up(page)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files([
        str(_wide_image(app.tmp / f"stale-{index}.png", 1, 50 + index)) for index in range(2)
    ])
    page.get_by_role("button", name="Confirm Event grouping").click()
    page.get_by_role("button", name="Review", exact=True).first.click()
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
    page.get_by_role("button", name="Review", exact=True).first.click()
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
    page.get_by_role("button", name="Review", exact=True).first.click()
    expect(_field(form, "Event / occasion")).to_have_value("")
    session = _api(page, "/api/queue-sessions")["body"]["sessions"][0]["session_id"]
    first, second = app.server.engine.store.list_init_session_encounter_reviews(session)
    assert not first["event_details_complete"] and not second["event_details_complete"]
    app.server.engine.store.cancel_photo_review(first["review_id"])
    page.reload()
    _tab(page, "Review photos")
    page.get_by_role("button", name="Review", exact=True).first.click()
    expect(_field(form, "Event / occasion")).to_have_value("Partial briefing")
