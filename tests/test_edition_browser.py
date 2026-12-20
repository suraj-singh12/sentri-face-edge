"""Opt-in real ONNX operator regression. Uses generated, non-biometric constant graphs."""

import json
import os
import re
import threading
from pathlib import Path

import pytest

from test_browser_smoke import PASSWORD, _clear_toasts, _field, expect
from test_browser_operator_flows import _settings

pytestmark = pytest.mark.skipif(not os.getenv("SENTRIFACE_EDITION_SMOKE"), reason="Edition acceptance")


def graph(role, generation):
    from onnx import TensorProto, helper

    finder = role == 0
    side = 640 if finder else 112
    values = [15, 20, 90, 100, 0.9] if finder else [0.5] * 512
    shape = [1, len(values)]
    tensor = helper.make_tensor("fixture", TensorProto.FLOAT, shape, values)
    node = helper.make_node("Constant", [], ["output"], value=tensor)
    graph = helper.make_graph(
        [node], f"fixture-{generation}",
        [helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, 3, side, side])],
        [helper.make_tensor_value_info("output", TensorProto.FLOAT, shape)],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=8)
    return model.SerializeToString()


def select_pair(page, generation, *, rename=False):
    for index, title in enumerate(("Face finder file", "Face matching file")):
        button = page.get_by_role("button", name=re.compile("Choose .* for " + title))
        with page.expect_file_chooser() as chooser:
            button.press("Enter")
        contents = graph(index, generation) if generation else b"invalid graph"
        with page.expect_response(lambda response: "/api/models/upload?" in response.url):
            chooser.value.set_files({"name": f"sample-{rename}-{index}.onnx",
                                     "mimeType": "application/octet-stream", "buffer": contents})
    consent = page.get_by_label(re.compile("^I confirm that I am allowed"))
    expect(consent).not_to_be_checked()
    consent.check()
    page.get_by_role("button", name="Prepare setup").press("Enter")


@pytest.mark.parametrize("edition", ["edge", "flex"])
def test_issue205_operator_flow(tmp_path, monkeypatch, edition):
    from sentriface import recognition_policy
    from sentriface.api_server import create_server

    monkeypatch.setattr(recognition_policy, "BUILD_EDITION", edition)
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="onnx")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        run_browser(server.server_port, edition, tmp_path / "data")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    restarted = create_server(port=0, data_dir=tmp_path / "data", runtime="onnx")
    try:
        assert restarted.models_available(), restarted.model_error
        assert restarted.model_status(None)["protected"] == (edition == "edge")
    finally:
        restarted.server_close()


def test_installed_operator_flow(tmp_path):
    """Run one installed edition against disposable app data on an isolated Windows VM."""
    import subprocess
    import time
    import urllib.request

    if not os.getenv("SENTRIFACE_QA_INSTALLED"):
        pytest.skip("Set SENTRIFACE_QA_INSTALLED to the installed executable")
    executable = Path(os.environ["SENTRIFACE_QA_INSTALLED"]).resolve(strict=True)
    edition = os.environ["SENTRIFACE_QA_EDITION"]
    assert edition in ("edge", "flex")
    data = tmp_path / "installed"
    data.mkdir()
    env = dict(os.environ, SENTRIFACE_DATA_DIR=str(data))
    env.pop("SENTRIFACE_MODEL_DIR", None)
    port = 18766
    app = subprocess.Popen([executable, "--port", str(port)], cwd=executable.parent, env=env)
    try:
        for _ in range(60):
            assert app.poll() is None, app.returncode
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as response:
                    assert b"sentriface-session-token" in response.read()
                break
            except OSError:
                time.sleep(1)
        else:
            pytest.fail("Installed UI failed to start")
        run_browser(port, edition, data)
    finally:
        if app.poll() is None:
            subprocess.run([executable, "--request-shutdown"], env=env, timeout=30, check=True)
            assert app.wait(timeout=30) == 0


def run_browser(port, edition, data):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("SENTRIFACE_QA_CHROMIUM"))
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(12000)
        page.goto(f"http://127.0.0.1:{port}/")
        _field(page, "Account name").fill("sample-owner")
        _field(page, "Password").fill(PASSWORD)
        _field(page, "Confirm password").fill(PASSWORD)
        page.get_by_role("button", name="Create account", exact=True).click()
        exercise(page, edition, data)
        browser.close()


def exercise(page, edition, data):
    def shot(state):
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if directory := os.getenv("SENTRIFACE_SMOKE_SHOTS"):
            page.screenshot(path=Path(directory) / f"{edition}-{state}.png", animations="disabled")

    research = page.get_by_role("button", name=re.compile("^Non-commercial research"))
    research.wait_for()
    _clear_toasts(page)
    shot("setup")
    research.press("Enter")
    page.set_viewport_size({"width": 390, "height": 900})
    shot("compact")
    page.set_viewport_size({"width": 1440, "height": 1000})
    select_pair(page, 0)
    expect(page.get_by_role("region", name="Set up face recognition").get_by_role("alert")).to_be_visible()
    select_pair(page, 1)
    confirm = page.get_by_role("dialog")
    use = confirm.get_by_role("button", name=re.compile("Use these files|Activate model"))
    use.wait_for()
    shot("confirm")
    use.press("Enter")
    page.get_by_label("I understand that my data may not be recoverable without a safety copy.").check()
    page.get_by_role("button", name="Skip for now", exact=True).click()
    _settings(page, "System details")
    section = page.get_by_role("region", name="Face recognition")
    section.get_by_text("Recognition is ready").wait_for()
    section.evaluate("el => el.scrollIntoView({block:'center'})")
    _clear_toasts(page)
    shot("ready")
    install = section.get_by_role("button", name="Show install screen")
    previous = section.get_by_role("button", name=re.compile("Use previous (model )?files…"))
    if edition == "edge":
        expect(install).to_have_count(0)
        expect(previous).to_have_count(0)
        from sentriface.model_bundle import ModelBundleAuthority

        models = ModelBundleAuthority(data / "models").root
        current = json.loads((models / "active.json").read_text())["active_bundle_id"]
        file = models / "bundles" / current / "detector.onnx"
        file.parent.chmod(0o700)
        file.chmod(0o600)
        file.unlink()
        file.parent.chmod(0o555)
        page.reload()
        repair = page.get_by_role("region", name="Repair face recognition")
        repair.wait_for()
        shot("repair")
        research.press("Enter")
        select_pair(page, 2)
        expect(repair.get_by_role("alert")).to_be_visible()
        select_pair(page, 1, rename=True)
        use.press("Enter")
        expect(repair).to_have_count(0)
        return
    install.press("Enter")
    research.wait_for()
    shot("replacement")
    research.press("Enter")
    select_pair(page, 2)
    use.press("Enter")
    expect(previous).to_be_enabled()
    previous.press("Enter")
    rollback = confirm.get_by_role("button", name="Use previous files", exact=True)
    rollback.wait_for()
    shot("rollback")
    rollback.press("Enter")
    expect(confirm).to_have_count(0)
    expect(section.get_by_text("Recognition is ready")).to_be_visible()
