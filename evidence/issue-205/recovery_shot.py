"""Capture the installed recovery surface on a disposable Windows VM.

Usage: python recovery_shot.py <edition> <installed SentriFaceEdge.exe> <screenshot dir>
Sets up synthetic recognition files, creates one encrypted backup and captures Backups & restore.
"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright
from test_browser_smoke import PASSWORD, _clear_toasts, _field, expect
from test_browser_operator_flows import _settings
from test_edition_browser import select_pair

edition, exe, shots = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
port = 18767
with tempfile.TemporaryDirectory() as data:
    env = dict(os.environ, SENTRIFACE_DATA_DIR=data)
    env.pop("SENTRIFACE_MODEL_DIR", None)
    app = subprocess.Popen([exe, "--port", str(port)], cwd=exe.parent, env=env)
    try:
        for _ in range(60):
            assert app.poll() is None, app.returncode
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2).read()
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("SENTRIFACE_QA_CHROMIUM"))
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.set_default_timeout(12000)
            page.goto(f"http://127.0.0.1:{port}/")
            _field(page, "Account name").fill("sample-owner")
            _field(page, "Password").fill(PASSWORD)
            _field(page, "Confirm password").fill(PASSWORD)
            page.get_by_role("button", name="Create account", exact=True).click()
            page.get_by_role("button", name="Choose models\u2026", exact=True).wait_for()
            select_pair(page, 1)
            page.get_by_role("dialog").get_by_role("button", name="Turn on", exact=True).press("Enter")
            page.get_by_label("I understand that my data may not be recoverable without a safety copy.").check()
            page.get_by_role("button", name="Skip for now", exact=True).click()
            _settings(page, "Backups & restore")
            page.get_by_role("button", name="Create Backup", exact=True).click()
            confirm = page.get_by_role("button", name="Create backup", exact=True)
            try:
                confirm.wait_for(timeout=3000)
                confirm.click()
            except Exception:
                pass
            expect(page.get_by_role("dialog")).to_have_count(0, timeout=60000)
            expect(page.get_by_role("button", name="Create Backup", exact=True)).to_be_enabled(timeout=60000)
            page.wait_for_timeout(1500)
            _clear_toasts(page)
            page.screenshot(path=shots / f"{edition}-recovery.png", animations="disabled")
            print(edition, "backups page:", " ".join(page.locator("main").inner_text().split())[:400])
            browser.close()
    finally:
        subprocess.run([exe, "--request-shutdown"], env=env, timeout=30, check=False)
        app.wait(timeout=30)
