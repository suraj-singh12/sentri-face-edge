"""Run with pytest in a disposable #204 + #206 worktree. All graphs and accounts are synthetic."""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import threading

import pytest
from playwright.sync_api import sync_playwright, expect
from test_browser_smoke import _clear_toasts, _field, PASSWORD
from test_browser_operator_flows import _settings, _model_graph
from sentriface import recognition_policy
from sentriface.api_server import create_server


def file(role, generation, name):
    return {"name": f"DummyVendor-{name}.onnx", "mimeType": "application/octet-stream",
            "buffer": _model_graph(role, generation)}


def pair(generation):
    return [file("recognizer", generation, "finder"), file("detector", generation, "matcher")]


@pytest.mark.parametrize("edition", ["edge", "flex"])
def test_journey(tmp_path, monkeypatch, edition):
    monkeypatch.setattr(recognition_policy, "BUILD_EDITION", edition)
    directory = tmp_path / "data"
    server = create_server(port=0, data_dir=directory, runtime="onnx")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM"))
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.set_default_timeout(7000)
            if edition == "flex":
                page.add_init_script("localStorage.setItem('mantine-color-scheme-value','dark')")
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            _field(page, "Account name").fill("DemoAdmin")
            _field(page, "Password").fill(PASSWORD)
            _field(page, "Confirm password").fill(PASSWORD)
            page.get_by_role("button", name="Create account", exact=True).click()
            exercise(page, server, edition)
            current = server.model_activation.active_state().active_bundle_id
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    restarted = create_server(port=0, data_dir=directory, runtime="onnx")
    try:
        assert restarted.models_available()
        assert restarted.model_status(None)["protected"] == (edition == "edge")
        assert restarted.model_activation.active_state().active_bundle_id == current
    finally:
        restarted.server_close()


def exercise(page, server, edition):
    root = Path(os.environ["SHOTS"])
    root.mkdir(exist_ok=True, parents=True)
    edge = edition == "edge"
    section = page.get_by_role("region", name="Face recognition", exact=True)
    def shot(state, *, settings=False):
        if settings:
            section.evaluate("el => el.scrollIntoView({block:'center'})")
        page.mouse.move(1, 1)
        page.wait_for_timeout(320)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        leaks = re.compile(r"DummyVendor|UnexpectedError|\.onnx|512-dimensional|embedding|recognizer|detector|onnxruntime|[a-f0-9]{64}", re.I)
        body = page.locator("body")
        assert not leaks.search(body.inner_text() + body.aria_snapshot())
        overflow = page.locator(".sf-model-status button, .sf-gate button, .sf-confirm button").evaluate_all(
            "nodes=>nodes.filter(el=>el.clientWidth && el.scrollWidth > el.clientWidth+3).map(el=>el.innerText)")
        assert not overflow, overflow
        name = f"{edition}-{state}"
        print("captured", name, page.viewport_size["width"], page.locator("html").get_attribute("data-mantine-color-scheme"), flush=True)
        page.screenshot(path=root / (name + ".png"), animations="disabled", full_page=True)

    def button(label):
        return page.get_by_role("button", name=label, exact=True)

    def pick(label, items):
        with page.expect_file_chooser() as chooser:
            button(label).press("Enter")
        assert chooser.value.is_multiple()
        chooser.value.set_files(items)

    def check():
        consent = page.get_by_label(re.compile("^I confirm that I am allowed"))
        if not consent.is_checked():
            consent.check()
        button("Check files").press("Enter")

    def block_for_shot(url, name, settings=False):
        def capture(route):
            response = route.fetch()
            shot(name, settings=settings)
            route.fulfill(response=response)
        page.route("**/api/models/" + url, capture, times=1)

    def active():
        return server.model_activation.active_state().active_bundle_id

    def size(w, h):
        page.set_viewport_size({"width": w, "height": h})

    gate = page.get_by_role("region", name="Set up face recognition")
    expect(gate).to_be_visible()
    _clear_toasts(page)
    shot("setup")
    button("I need help").press("Enter")
    expect(page.get_by_role("dialog")).to_be_visible()
    shot("help")
    page.keyboard.press("Escape")
    expect(button("I need help")).to_be_focused()
    size(390, 900)
    shot("narrow")
    pick("Choose models…", pair(1) + [pair(2)[1]])
    expect(gate.get_by_role("alert")).to_contain_text("Choose the two")
    shot("too-many")
    pick("Choose models…", [pair(1)[0]])
    shot("incomplete")
    pick("Add file…", [pair(1)[0]])
    shot("pair")
    button("Non-commercial research").press("Enter")
    check()
    expect(gate.get_by_role("alert")).to_contain_text("same file twice")
    shot("duplicate")
    pick("Add file…", [pair(2)[0]])
    check()
    expect(gate.get_by_role("alert")).to_contain_text("can’t tell")
    shot("ambiguous")
    pick("Change…", [pair(1)[1], pair(2)[1]])
    check()
    expect(gate.get_by_role("alert")).to_contain_text("don’t work together")
    shot("incompatible")
    assert not server.models_available()
    pick("Change…", pair(1))
    button("Advanced options").press("Enter")
    shot("advanced")
    button("Advanced options").press("Enter")
    size(1440, 1000)
    button("Business or paid use").click()
    button("Supplier licence").click()
    page.get_by_label("Model supplier").fill("Example supplier")
    page.get_by_label("Licence or invoice number").fill("Example licence")
    shot("supplier")
    button("Permissive licence").click()
    expect(page.get_by_label("Model supplier")).to_have_count(0)
    page.get_by_label("Model licence").fill("Example open licence")
    shot("permissive")
    if edge:
        button("Non-commercial research").click()
    page.get_by_label(re.compile("^I confirm that I am allowed")).check()
    shot("selected")
    size(1024, 768)
    shot("compact")
    size(1440, 1000)
    block_for_shot("install", "checking")
    check()
    confirm = page.get_by_role("dialog", name="Turn on face recognition?")
    expect(confirm).to_be_visible()
    if edge:
        expect(confirm).to_contain_text("permanent")
    shot("confirm")
    page.keyboard.press("Escape")
    expect(confirm).to_be_hidden()
    expect(button("Check again")).to_be_focused()
    assert not server.models_available()
    shot("cancel")
    button("Check again").press("Enter")
    block_for_shot("activation/execute", "activating")
    button("Turn on").press("Enter")
    ack = page.get_by_label("I understand that my data may not be recoverable without a safety copy.")
    expect(ack).to_be_visible()
    assert server.models_available()
    first = active()
    shot("safety")
    ack.check()
    button("Skip for now").click()
    _settings(page, "System details")
    expect(section.get_by_text("Recognition is ready")).to_be_visible()
    _clear_toasts(page)
    if not edge:
        button("Switch to light mode").click()
    shot("ready", settings=True)
    previous = button("Use previous files…")
    change = button("Change recognition files…")
    if edge:
        expect(previous).to_have_count(0)
        expect(change).to_have_count(0)
        damaged = server.model_bundles.bundles_dir / first / "detector.onnx"
        damaged.parent.chmod(0o700)
        damaged.chmod(0o600)
        damaged.unlink()
        damaged.parent.chmod(0o555)
        page.reload()
        repair = page.get_by_role("region", name="Repair face recognition")
        expect(repair).to_be_visible()
        shot("repair")
        pick("Choose models…", pair(2))
        button("Non-commercial research").click()
        check()
        expect(repair.get_by_role("alert")).to_contain_text("original files")
        assert not server.models_available()
        shot("repair-refused")
        pick("Change…", [file("detector", 1, "renamed-a"), file("recognizer", 1, "renamed-b")])
        check()
        expect(page.get_by_role("dialog", name="Restore face recognition?")).to_be_visible()
        shot("repair-confirm")
        button("Restore").click()
        expect(repair).to_be_hidden()
        assert server.models_available()
        _settings(page, "System details")
        expect(section.get_by_text("Recognition is ready")).to_be_visible()
        shot("repaired", settings=True)
        return

    expect(previous).to_be_disabled()
    change.press("Enter")
    pick("Choose models…", pair(2))
    button("Business or paid use").click()
    button("Supplier licence").click()
    page.get_by_label("Model supplier").fill("Example supplier")
    page.get_by_label("Licence or invoice number").fill("Example licence")
    shot("replacement")
    check()
    expect(page.get_by_role("dialog", name="Change recognition files?")).to_be_visible()
    shot("replace-confirm")
    button("Change files").click()
    expect(previous).to_be_enabled()
    second = active()
    assert second != first
    _clear_toasts(page)
    shot("available", settings=True)
    size(1024, 768)
    shot("settings-compact", settings=True)
    size(1440, 1000)
    block_for_shot("rollback/prepare", "eligibility", settings=True)
    previous.press("Enter")
    switch = button("Switch back")
    expect(switch).to_be_visible()
    shot("switch")
    button("Cancel").click()
    expect(previous).to_be_focused()
    assert active() == second
    shot("cancel-switch", settings=True)
    _clear_toasts(page)
    previous.press("Enter")
    expect(switch).to_be_visible()
    real_now = server.model_activation._now
    server.model_activation._now = lambda: datetime.now(timezone.utc) + timedelta(hours=1)
    switch.press("Enter")
    expect(section.get_by_role("alert")).to_contain_text("expired")
    server.model_activation._now = real_now
    shot("expired", settings=True)
    assert active() == second
    previous.press("Enter")
    def fail(point):
        if point == "after_runtime_swap":
            raise RuntimeError("UnexpectedError /fixture/DummyVendor")
    server.model_activation._failure_injector = fail
    switch.click()
    expect(section.get_by_role("alert")).to_contain_text("Check the pair")
    server.model_activation._failure_injector = None
    assert active() == second
    shot("failed", settings=True)
    previous.click()
    page.route("**/api/models/rollback/execute", lambda route: route.abort(), times=1)
    switch.click()
    expect(section.get_by_role("alert")).to_contain_text("couldn’t confirm")
    assert active() == second
    expect(previous).to_be_disabled()
    expect(change).to_be_disabled()
    shot("uncertain", settings=True)
    section.get_by_role("button", name="Refresh").click()
    expect(section.get_by_role("alert")).to_be_hidden()
    button("Switch to dark mode").click()
    size(390, 900)
    shot("settings-narrow", settings=True)
    previous.press("Enter")
    expect(switch).to_be_visible()
    shot("switch-narrow")
    size(1440, 1000)
    shot("switch-dark")
    block_for_shot("rollback/execute", "applying")
    switch.press("Enter")
    expect(page.get_by_text("Switched to the previous files", exact=True)).to_be_visible()
    assert active() == first
    shot("success", settings=True)
    _clear_toasts(page)
    shot("returned", settings=True)
