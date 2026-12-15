"""Targeted Issue #124 recording: the held Skip for now interaction and its recovery paths.

Not part of the test suite. To run it, copy it to tests/test_zz_record_issue124.py and run
SENTRIFACE_BROWSER_SMOKE=1 ISSUE124_VIDEO_DIR=<folder> python -m pytest -q tests/test_zz_record_issue124.py.
Requests are held and released explicitly, exactly as in the regression tests.
"""
import json
import os
import time
from pathlib import Path

from test_browser_operator_flows import (  # noqa: F401
    STRIP, _decide, _event_details, _hold_skips, _sign_up, _skipped_faces, _tab, _until, _wide_image, app, multi_face,
)
from test_browser_smoke import _clear_toasts, expect

CAPTION = """(text) => {
  let bar = document.getElementById('issue124-caption');
  if (!bar) {
    bar = document.createElement('div');
    bar.id = 'issue124-caption';
    Object.assign(bar.style, { position: 'fixed', left: '50%', bottom: '18px', transform: 'translateX(-50%)', zIndex: 2147483647,
      background: 'rgba(18,24,32,.92)', color: '#fff', font: '600 15px system-ui, sans-serif', padding: '10px 16px',
      borderRadius: '8px', maxWidth: '1100px', textAlign: 'center', pointerEvents: 'none' });
    document.body.append(bar);
  }
  bar.textContent = text;
}"""


def test_record(app, multi_face, monkeypatch):  # noqa: F811
    out = Path(os.environ["ISSUE124_VIDEO_DIR"])
    out.mkdir(parents=True, exist_ok=True)
    dim = app.server.config.embedding_dim
    monkeypatch.setattr(app.server.engine.embedder, "encode",
                        lambda _path, face: tuple(1.0 if i == dim - 1 - face.box.x // STRIP else 0.0 for i in range(dim)))
    page = app.page(record_video_dir=str(out), record_video_size={"width": 1440, "height": 1000})
    started = time.monotonic()
    chapters = []

    def caption(text, seconds=3.0):
        chapters.append({"seconds": round(time.monotonic() - started, 1), "title": text})
        page.evaluate(CAPTION, text)
        page.wait_for_timeout(int(seconds * 1000))

    _sign_up(page)
    _tab(page, "Review photos")
    page.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(_wide_image(app.tmp / "skip.png", 4, 124)))
    page.get_by_role("button", name="Confirm Event grouping").click()
    _event_details(page, page.get_by_role("region", name="Event details"), "Skip check", "Dock 7")
    expect(page.get_by_role("heading", name="Face 1 of 4")).to_be_visible()
    page.wait_for_load_state("networkidle")
    _clear_toasts(page)
    held = _hold_skips(page)

    caption("Issue #124 · Face 1 of 4 in Review photos. The Skip for now response will be held open.", 3.5)
    _decide(page, "Skip for now").click()
    _until(page, lambda: held, "no skip")
    caption("Skip for now is saving: it shows progress, and New person, Browse People and Discard are disabled.", 4)
    page.locator(".batch-stage").focus()
    page.keyboard.press("n")
    page.keyboard.press("s")
    caption("Pressing N or S does nothing while the skip is saving; only one request was sent.", 3.5)
    assert len(held) == 1
    held[0].continue_()
    expect(page.get_by_role("heading", name="Face 2 of 4")).to_be_visible()
    caption("Saved and read back: face 2 opens, and face 1 is marked Skipped for now in the strip.", 3.5)
    _decide(page, "Create new person").click()
    form = page.get_by_role("dialog", name="New person")
    expect(form).to_be_visible()
    page.get_by_label("Rank").fill("Driver")
    caption("New person opens normally afterwards and stays open; nothing late clears it.", 3.5)
    form.get_by_role("button", name="Cancel").click()
    _clear_toasts(page)

    _decide(page, "Skip for now").click()
    _until(page, lambda: len(held) == 2, "no second skip")
    caption("Lost response: this Skip never reaches SentriFace.", 2.5)
    held[1].abort("connectionreset")
    expect(page.locator(".mantine-Notification-root").filter(has_text="Skip for now was not confirmed")).to_be_visible()
    caption("SentriFace reads the batch back: face 2 still needs a decision. Nothing is sent again on its own.", 4)
    _clear_toasts(page)

    _decide(page, "Skip for now").click()
    _until(page, lambda: len(held) == 3, "no third skip")
    caption("Saved, but the response is lost on the way back.", 2.5)
    held[2].fetch()
    held[2].abort("connectionreset")
    expect(page.get_by_role("heading", name="Face 3 of 4")).to_be_visible()
    caption("The read-back finds the skip was saved and moves to face 3, once.", 3.5)
    _clear_toasts(page)

    def fail_reads(route):
        route.fulfill(status=503, content_type="application/json", body=json.dumps({"error": "Temporarily unavailable"}))

    _decide(page, "Skip for now").click()
    _until(page, lambda: len(held) == 4, "no fourth skip")
    page.route("**/api/queue-groups?*", fail_reads)
    caption("Saved, but reading the batch back fails.", 2.5)
    held[3].continue_()
    recovery = page.get_by_role("alert").filter(has_text="This batch could not be opened")
    expect(recovery).to_be_visible()
    caption("The existing recovery state takes over; no decision is offered from an out-of-date list.", 4)
    page.unroute("**/api/queue-groups?*")
    recovery.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("heading", name="Face 4 of 4")).to_be_visible()
    expect(_skipped_faces(page)).to_have_count(3)
    caption("Try again reads the batch: face 4 opens and decisions are available again.", 4)
    (out / "chapters.json").write_text(json.dumps(chapters, indent=2), encoding="utf-8")
    page.context.close()
