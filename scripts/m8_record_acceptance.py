"""Record paired M8 workflows against an immutable local frozen r4 checkout."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from types import MethodType
from time import monotonic

import cv2
import numpy as np
from playwright.sync_api import expect, sync_playwright

from scripts.m8_acceptance_fixture import read_frozen_data, seed_frozen_fixture
from sentriface.api_server import create_server
from sentriface.components.dev_components import _image_size
from sentriface.models import DetectedFace, FaceBox
from sentriface.licensing.authority import LicenseAuthority, MemoryLicenseStore
from tests.test_browser_operator_flows import (
    _add_account,
    _api,
    _choose_own_password,
    _correct_occasion,
    _attach_file,
    _event_details,
    _new_person_form,
    _open_event,
    _person,
    _settings,
    _sign_in,
    _sign_out,
    _tab,
)
from test_browser_smoke import PASSWORD, _clear_toasts, _image, _sign_up

VIEWPORT = {"width": 1440, "height": 900}
FPS = 12


def text(label):
    return re.compile("^" + re.escape(label))


def button(page, label):
    return page.get_by_role("button", name=label, exact=isinstance(label, str))


def nav(reference, app, label):
    reference.locator("button.nav-item").filter(has_text=text(label)).first.click()
    _tab(app, label)


def collection(reference, app, label):
    reference.get_by_role("tab", name=text(label)).click()
    app.locator(".world-collection-bar label", has_text=label).click()


class Capture:
    def __init__(self, reference, app, work, output, group):
        self.pages = (reference, app)
        self.work, self.output, self.group = work, output, group
        self.chapters = []
        self.started = monotonic()

    def frame(self, label):
        canvas = np.full((962, 2896, 3), (30, 26, 22), dtype=np.uint8)
        labels = ("FROZEN R4  |  DESIGN PROTOTYPE", "RUNNING APPLICATION  |  SYNTHETIC DATA")
        for index, (page, heading) in enumerate(zip(self.pages, labels, strict=True)):
            image = cv2.imdecode(np.frombuffer(page.screenshot(type="png"), np.uint8), cv2.IMREAD_COLOR)
            height, width = image.shape[:2]
            offset = index * 1456
            x, y = offset + (1440 - width) // 2, 62
            canvas[y:y + height, x:x + width] = image
            cv2.putText(canvas, heading, (offset + 24, 26), cv2.FONT_HERSHEY_SIMPLEX,
                        .65, (206, 223, 237), 1, cv2.LINE_AA)
            cv2.putText(canvas, label, (offset + 24, 50), cv2.FONT_HERSHEY_SIMPLEX,
                        .55, (248, 247, 240), 1, cv2.LINE_AA)
        return canvas

    def record(self, label, seconds=4, *, chapter=False, screenshot=None):
        if chapter:
            self.chapters.append({"seconds": round(monotonic() - self.started, 1), "title": label})
            print(f"{self.chapters[-1]['seconds']:5.1f}  {label}", flush=True)
        self.pages[1].wait_for_timeout(180)
        if screenshot:
            image = self.frame(label)
            if not cv2.imwrite(str(self.output / f"{screenshot}.png"), image):
                raise OSError(f"Could not write {screenshot}")
        self.pages[1].wait_for_timeout(seconds * 1000)

    def save(self, streams, finished, completed):
        if not self.chapters:
            return
        captions = self.work / "chapters.ffmetadata"
        lines = [";FFMETADATA1"]
        seconds = finished - self.started
        for chapter, following in zip(self.chapters, self.chapters[1:] + [{"seconds": seconds}], strict=True):
            title = chapter["title"].replace("=", "\\=")
            lines.extend(("[CHAPTER]", "TIMEBASE=1/1000", f"START={int(chapter['seconds'] * 1000)}",
                          f"END={int(following['seconds'] * 1000)}", f"title={title}"))
        captions.write_text("\n".join(lines) + "\n", encoding="utf-8")
        left = "[0:v]pad=1456:948:0:48:color=0x161a1e,drawtext=text='Frozen r4 | Design prototype':x=24:y=14:fontsize=23:fontcolor=white[l]"
        right = "[1:v]pad=1440:948:0:48:color=0x161a1e,drawtext=text='Running application | Synthetic data':x=24:y=14:fontsize=23:fontcolor=white[r]"
        name = self.group if completed else f"{self.group}-partial"
        temporary_video = self.output / f".{name}.mp4"
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(streams[0]), "-i", str(streams[1]),
            "-i", str(captions), "-filter_complex_threads", "2",
            "-filter_complex", f"{left};{right};[l][r]hstack=shortest=1,fps={FPS}[v]", "-map", "[v]",
            "-map_chapters", "2", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temporary_video),
        ], check=True)
        temporary_video.replace(self.output / f"{name}.mp4")
        (self.output / f"{name}-chapters.json").write_text(
            json.dumps(self.chapters, indent=2) + "\n", encoding="utf-8",
        )


def world(capture, reference, app, root, prototype):
    nav(reference, app, "World")
    expect(app.locator("svg[aria-label='World relationship canvas']")).to_be_visible()
    capture.record("Explore and the relationship graph", chapter=True, screenshot="paired-world-explore")
    button(reference, "Connections").click()
    app.locator("label.mantine-SegmentedControl-label", has_text="Connections").click()
    expect(app.locator(".world-person-row").first).to_be_visible()
    capture.record("Connections overview and applied scope", chapter=True, screenshot="paired-world-connections")
    for label in ("Clusters", "Patterns", "Relationships"):
        collection(reference, app, label)
        capture.record(f"Connections: {label}", chapter=True, screenshot=f"paired-world-{label.lower()}")
        if label == "Clusters":
            app.locator(".world-cluster-row").first.click()
            capture.record("Cluster preview and authorized portraits", screenshot="paired-cluster-preview")
    reference.locator(".conn[role=button]").first.click()
    app.locator(".world-relationship-row").first.click()
    proof = app.get_by_role("region", name="World supporting proof")
    expect(proof.get_by_role("heading", name="Source Events")).to_be_visible()
    capture.record("Relationship inspector, proof and Source Events", chapter=True, screenshot="paired-relationship-proof")
    source = proof.locator(".explore-inspector-source").first
    source.click()
    expect(button(app, "Back to World")).to_be_visible()
    capture.record("Open an authorized source Event and show its provenance", chapter=True)
    button(app, "Back to World").click()
    expect(source).to_be_focused()
    capture.record("Return to the originating Source Event control")
    button(proof, text("Seen together")).first.click()
    reference.locator(".xrows button").filter(has_text=re.compile("Seen together|Co-observed", re.I)).first.click()
    expect(proof.get_by_text("Originally recorded people", exact=True)).to_be_visible()
    capture.record("Individual evidence and recorded people", chapter=True, screenshot="paired-individual-evidence")
    button(proof, "View supporting media").click()
    reference.get_by_role("tab", name=text("Supporting media")).click()
    button(reference, "Request supporting media").click()
    expect(proof.locator(".world-evidence-media-thumb").first).to_be_visible()
    capture.record("Supporting photographs and visible keyboard focus", screenshot="paired-supporting-photographs")
    proof.locator(".world-evidence-media-card").first.click()
    reference.locator(".xrows button").first.click()
    capture.record("Open the actual supporting photograph")
    for page in (reference, app):
        page.keyboard.press("Escape")
    capture.record("Return to the supporting media collection")
    button(app, "Close proof").click()
    reference.keyboard.press("Escape")
    button(app, "Switch to dark mode").click()
    button(reference, "Switch to dark appearance").click()
    capture.record("Dark appearance in Connections", chapter=True, screenshot="paired-world-dark")
    for page in (reference, app):
        page.set_viewport_size({"width": 390, "height": 844})
    capture.record("Compact Connections at 390 by 844", screenshot="paired-world-compact")
    for page in (reference, app):
        page.set_viewport_size({"width": 500, "height": 352})
    button(reference, "Explore").click()
    app.locator("label.mantine-SegmentedControl-label", has_text="Explore").click()
    zoom = button(app, "Zoom in")
    expect(zoom).to_be_in_viewport(ratio=1)
    zoom.click()
    capture.record("Explore camera controls at 500 by 352", chapter=True, screenshot="paired-explore-short")
    button(app, "Fit to view").click()
    capture.record("Fit restores the graph camera after zoom")


def people(capture, reference, app, root, prototype):
    nav(reference, app, "People")
    expect(app.locator(".people-card-grid, .people-card-list").first).to_be_visible()
    capture.record("People library, portraits and filters", chapter=True, screenshot="paired-people")
    reference.get_by_role("textbox", name="Search people").fill("Halima")
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill("Halima")
    for page in (reference, app):
        page.get_by_text("Halima Yusuf", exact=True).first.click()
    capture.record("Person Overview, identity and notes", chapter=True, screenshot="paired-person-overview")
    for label in ("Photos", "Sightings", "Connections", "History"):
        for page in (reference, app):
            page.get_by_role("tab", name=text(label)).click()
        capture.record(f"Person profile: {label}", chapter=True, screenshot=f"paired-person-{label.lower()}")
    button(app, "More").click()
    app.get_by_role("menuitem", name=text("Archive")).click()
    expect(app.get_by_role("dialog", name="Archive Halima Yusuf?")).to_be_visible()
    capture.record("Archive confirmation and safe cancellation", chapter=True)
    app.keyboard.press("Escape")
    button(app, "More").click()
    app.get_by_role("menuitem", name=text("Archive")).click()
    button(app.get_by_role("dialog", name="Archive Halima Yusuf?"), text("Archive")).click()
    button(app, re.compile(r"^Archived \d")).click()
    button(app, "Historical identity Halima Yusuf").click()
    capture.record("Archived Person remains available as history")
    button(app, "Restore").click()
    restore_dialog = app.get_by_role("dialog", name="Restore Halima Yusuf?")
    button(restore_dialog, text("Restore")).click()
    expect(restore_dialog).to_be_hidden(timeout=30000)
    assert _person(app, "Halima Yusuf")["archived"] is False
    capture.record("Restore the archived Person to People")
    button(app, "More").click()
    app.get_by_role("menuitem", name=text("Delete Person")).click()
    removal = app.get_by_role("dialog", name="Delete Halima Yusuf?")
    removal.get_by_label("Type DELETE to confirm").fill("DELETE")
    capture.record("Confirmation explains what happens when a Person moves to Bin", chapter=True)
    button(removal, text("Delete")).click()
    button(app, re.compile(r"^Bin \d")).click()
    capture.record("Bin keeps the deleted Person available for eligible recovery")


def finish_ingest(capture, reference, app, root, prototype):
    nav(reference, app, "Check a photo")
    capture.record("Check a photo and the local file entry point", chapter=True)
    button(reference, "Choose a photo…").click()
    photograph = cv2.imread(str(prototype / "assets/img/e19.jpg"))
    check_image = root / "synthetic-multiple-face-check.png"
    if not cv2.imwrite(str(check_image), cv2.resize(photograph, (720, 360))):
        raise OSError("Could not write the synthetic Check a photo input")
    app.locator("input[type=file]").first.set_input_files(check_image)
    expect(button(app, "Save as an Event…")).to_be_visible()
    capture.record("Preview recognition results before saving an Event", screenshot="paired-check-photo")
    app.get_by_text("Face quality and detection", exact=True).click()
    app.get_by_role("combobox", name="Sort detected faces").click()
    capture.record("Detection and sorting controls (CHK-15)", chapter=True)
    app.get_by_role("option", name="Quality", exact=True).click()
    button(app, "Save as an Event…").click()
    region = app.get_by_role("region", name="Event details")
    region.wait_for()
    capture.record("Enter shared Event details before deciding identities")
    _event_details(app, region, "M8 fictional photo check", "Comparison Dock")
    capture.record("Individual results, explicit face decisions and count")
    _new_person_form(app, "Fictional intake subject")
    for index in (2, 3):
        button(app, text(f"Face {index} ·")).click()
        button(app, "Discard Face").click()
    button(app, "Review decisions").click()
    expect(app.get_by_text("1 accepted · 2 excluded")).to_be_visible()
    capture.record("One accepted and two excluded face decisions", chapter=True)
    button(app, "Complete Review").click()
    expect(app.get_by_text("Review completed")).to_be_visible()
    capture.record("Complete Review commits the Event and selected identity")

    nav(reference, app, "Review photos")
    button(reference, "Add photos").click()
    button(reference, "Choose photos…").click()
    photos = [prototype / "assets/img" / filename for filename in ("e14.jpg", "e15.jpg", "e13.jpg")]
    app.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(photos)
    choice = button(app, "Multiple Events")
    choice.wait_for()
    capture.record("Batch grouping and photos assigned to Events", chapter=True, screenshot="paired-batch-grouping")
    choice.click()
    button(app, "Confirm Event grouping").click()
    button(app, "Review").first.click()
    capture.record("Confirm grouping and continue to the Event review")

    nav(reference, app, "Events")
    event = read_frozen_data(prototype)["events"][0]
    _open_event(app, event["title"])
    reference.get_by_text(event["title"], exact=True).first.click()
    capture.record("Event details, participants and source photos", chapter=True, screenshot="paired-event")
    correction = _correct_occasion(app, event["title"] + " (reviewed)")
    capture.record("Event corrections start with an editable draft")
    button(correction, "Cancel").click()
    expect(app.get_by_role("heading", name=event["title"], exact=True)).to_be_visible()
    button(reference, "Add photos").first.click()
    _attach_file(app, prototype / "assets/img/e15.jpg")
    preview = app.get_by_role("dialog", name="1 photo chosen")
    expect(preview).to_be_visible()
    capture.record("Attach Media to an existing Event", chapter=True)
    button(preview, "Cancel").click()
    confirm = app.get_by_role("dialog", name="Cancel attaching 1 photo?")
    expect(confirm).to_be_visible()
    capture.record("Attachment cancellation preserves the original Event")
    button(confirm, "Cancel attachment").click()


def recovery(capture, reference, app, root, prototype):
    nav(reference, app, "Check a photo")
    button(reference, text("Find")).first.click()
    app.keyboard.press("Control+Space")
    palette = app.get_by_role("dialog", name="Find")
    capture.record("Global Find, opened with Ctrl+Space in Chromium", chapter=True)
    for term in ("Halima", "Dock 7"):
        reference.locator(".palette input").fill(term)
        palette.get_by_role("combobox").fill(term)
        capture.record(f"Find results for {term}", screenshot="paired-find" if term == "Halima" else None)
    for page in (reference, app):
        page.keyboard.press("Escape")

    nav(reference, app, "Settings")
    for page in (reference, app):
        button(page, "Backups & restore").click()
    button(app, "Create Backup").first.click()
    restore = button(app, text("Restore from Backup")).first
    expect(restore).to_be_enabled()
    capture.record("Create a restorable encrypted backup", chapter=True)
    restore.click()
    button(reference, text("Actions for this copy")).first.click()
    reference.get_by_text("Restore from this copy…", exact=True).click()
    capture.record("Restore begins with an acknowledgment", chapter=True, screenshot="paired-restore-acknowledgment")
    button(app.get_by_role("dialog"), "Cancel").click()
    expect(restore).to_be_focused()
    restore.click()
    for page in (reference, app):
        page.get_by_role("checkbox", name=re.compile("I understand")).check()
        button(page, "Continue…").click()
    field = app.get_by_role("textbox", name="Type RESTORE to confirm")
    field.fill("restore")
    expect(button(app, "Restore")).to_be_disabled()
    capture.record("Incorrect confirmation keeps Restore disabled", screenshot="paired-restore-confirmation")
    button(app.get_by_role("dialog"), "Cancel").click()
    restore.click()
    app.get_by_role("checkbox", name=re.compile("I understand")).check()
    button(app, "Continue…").click()
    field.fill("RESTORE")
    reference.locator(".sheet input").fill("RESTORE")
    capture.record("Both stages are complete only after the exact typed value")
    for page in (reference, app):
        button(page, "Restore").click()
    expect(app.get_by_role("navigation", name="Main navigation").get_by_role("button", name="Check a photo", exact=True)).to_have_attribute("aria-current", "page", timeout=30000)
    capture.record("Successful restore reloads the application and retains a safety backup")

    _settings(app, "System details")
    button(app, "Change safety-copy folder").click()
    expect(app.get_by_role("dialog", name="Change safety-copy folder")).to_be_visible()
    capture.record("Safety Copy drive picker on the Cloud host", chapter=True)
    button(app.get_by_role("dialog"), "Cancel").click()
    _settings(app, "User accounts")
    capture.record("Administrator can inspect local accounts", chapter=True)
    _add_account(app, "record-viewer", "Viewer")
    capture.record("Create a scoped synthetic Viewer account")


def photo_authority(capture, reference, app, root, prototype):
    nav(reference, app, "People")
    name = "Leyla Demir"
    reference.get_by_role("textbox", name="Search people").fill(name)
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill(name)
    for page in (reference, app):
        page.get_by_text(name, exact=True).first.click()
        page.get_by_role("tab", name=text("Photos")).click()
    capture.record("Inspect a Person's photographs and their source", chapter=True)
    button(app, "Reference photos…").click()
    reference.get_by_role("button", name=re.compile("Reference", re.I)).first.click()
    dialog = app.get_by_role("dialog", name="Recognition References")
    expect(dialog).to_be_visible()
    capture.record("Reference Only and recognition eligibility", chapter=True, screenshot="paired-reference-only")
    button(dialog, "Add Reference Only").click()
    capture.record("Reference intake requires a separate acknowledgment")
    dialog.get_by_role("checkbox", name="No reliable Event context is available").check()
    dialog.locator("input[type=file]").set_input_files(_image(root / "synthetic-reference.png", 650))
    expect(dialog.get_by_text(text("Detected one face"))).to_be_visible()
    capture.record("Review the prepared cropped reference and its quality")
    button(dialog, "Confirm Reference Only").click()
    retire = button(dialog, "Retire")
    expect(retire).to_be_enabled()
    capture.record("Reference Only becomes an active source", chapter=True)
    retire.click()
    restore = button(dialog, "Restore Reference")
    expect(restore).to_be_enabled()
    capture.record("Retire suspends use and preserves the reference history")
    restore.click()
    expect(retire).to_be_enabled()
    capture.record("Restore the reference after rechecking eligibility")
    app.keyboard.press("Escape")
    reference.keyboard.press("Escape")

    trigger = button(app, "Move to another person")
    for tile in app.locator(".people-photo-tile").all():
        tile.click()
        if trigger.is_visible():
            break
    expect(trigger).to_be_visible()
    representative = button(app, "Set as profile photo")
    if representative.is_visible() and representative.is_enabled():
        representative.click()
    capture.record("Select a representative photograph for the Person", chapter=True)
    trigger.click()
    move = app.get_by_role("dialog", name="Move photo to another person")
    move.get_by_label("Move to", exact=True).click()
    app.get_by_role("option", name=text("Camila Reyes")).click()
    capture.record("Move Photo confirms the intended destination", chapter=True, screenshot="paired-move-photo")
    button(move, "Cancel").click()
    expect(trigger).to_be_focused()


def authorization(capture, reference, app, root, prototype):
    nav(reference, app, "Settings")
    _add_account(app, "evidence-viewer", "Viewer")
    capture.record("Administrator account controls and accepted role", chapter=True)
    _sign_out(app)
    reference.evaluate("SF.setGate('signin')")
    capture.record("Sign-in gate", chapter=True)
    _sign_in(app, "evidence-viewer", PASSWORD)
    expect(app.get_by_role("heading", name="Choose a new password")).to_be_visible()
    reference.evaluate("SF.setGate('forcepw')")
    capture.record("Administrator-set password must be changed before access", chapter=True)
    _choose_own_password(app)
    reference.evaluate("SF.setGate(null)")
    reference.locator("button.simpill").click()
    reference.get_by_role("menuitem", name="Viewer", exact=True).click()
    nav(reference, app, "Check a photo")
    button(reference, "Choose a photo…").click()
    app.locator("input[type=file]").first.set_input_files(prototype / "assets/img/e19.jpg")
    expect(app.get_by_role("region", name="Recognition results")).to_be_visible()
    expect(button(app, "Save as an Event…")).to_have_count(0)
    assert _api(app, "/api/backups")["status"] == 403
    capture.record("Viewer can check a photo with no Save as Event action", chapter=True, screenshot="paired-viewer")
    nav(reference, app, "Settings")
    expect(button(app, "User accounts")).to_have_count(0)
    expect(button(app, "Backups & restore")).to_have_count(0)
    capture.record("Viewer Settings excludes administration and backups")


def error_recovery(capture, reference, app, root, prototype, server):
    button(reference, text("Find")).first.click()
    button(app, "Find").click()
    palette = app.get_by_role("dialog", name="Find")
    app.route("**/api/find?q=repair", lambda route: route.fulfill(
        status=503, json={"error": "Unavailable"}), times=1)
    palette.get_by_role("combobox").fill("repair")
    expect(palette.get_by_role("alert")).to_have_text("Could not load results.")
    capture.record("Find keeps a contextual retry after a local read failure", chapter=True,
                   screenshot="paired-find-retry")
    button(palette, "Retry").click()
    expect(palette.get_by_role("option", name=text("Network repair"))).to_be_visible()
    capture.record("Retry succeeds without leaving the search context")
    for page in (reference, app):
        page.keyboard.press("Escape")

    backup = server.backups.create_backup(reason="m8-synthetic-import")
    passphrase = "disposable comparison phrase"
    exported = server.backups.export_encrypted_backup(backup.backup_id, root / "comparison.sfbackup.enc", passphrase)
    server.backups.delete_backup(backup.backup_id)
    nav(reference, app, "Settings")
    for page in (reference, app):
        button(page, "Backups & restore").click()
    with app.expect_file_chooser() as chooser:
        button(app, "Import").click()
    chooser.value.set_files(exported)
    dialog = app.get_by_role("dialog", name="Unlock encrypted backup")
    field = dialog.get_by_label("Passphrase")
    field.fill("incorrect comparison phrase")
    submit = button(dialog, "Unlock and import")
    submit.click()
    expect(app.get_by_text("Incorrect passphrase or encrypted backup is damaged", exact=True)).to_be_visible()
    expect(submit).to_be_enabled()
    capture.record("Encrypted import refuses a wrong passphrase in place", chapter=True,
                   screenshot="paired-import-retry")
    field.fill(passphrase)
    submit.click()
    expect(dialog).to_be_hidden()
    expect(app.get_by_text("Imported", exact=True)).to_be_visible()
    capture.record("The correct passphrase succeeds on retry")

    server.license = LicenseAuthority(store=MemoryLicenseStore(), machine_id_provider=lambda: "SFE-M8-SYNTHETIC")
    reference.evaluate("SF.setGate('license')")
    app.reload()
    expect(app.get_by_role("alert").get_by_text("Activation required", exact=True)).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 402
    capture.record("Activation required blocks People on an unlicensed authority", chapter=True,
                   screenshot="paired-license-gate")


GROUPS = {
    "world": world, "people": people, "intake-events": finish_ingest, "shell-recovery": recovery,
    "photo-authority": photo_authority, "authorization": authorization, "error-recovery": error_recovery,
}


def detect_check_fixture(detector, image_path):
    width, height = _image_size(image_path, detector.storage_key)
    # The named 720-by-360 synthetic photo has three staged detections.
    count = 3 if (width, height) == (720, 360) else 1
    box_width = width // count
    return [DetectedFace(FaceBox(index * box_width, 0, box_width, height, 1), 1)
            for index in range(count)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("--prototype", required=True, type=Path, help="Path to the immutable r4 prototype")
    parser.add_argument("--reference-url", default="http://127.0.0.1:4173/")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="sentriface-m8-record-") as temporary:
        root = Path(temporary)
        server = create_server(port=0, data_dir=root / "data", runtime="dev")
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            people_seeded, events_seeded = seed_frozen_fixture(server, root, args.prototype)
            print(f"Seeded {len(people_seeded)} People and {len(events_seeded)} Events", flush=True)
            if args.group == "intake-events":
                detector = server.engine.detector
                detector.detect = MethodType(detect_check_fixture, detector)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM"))
                capture_path = root / "streams"
                contexts = [browser.new_context(viewport=VIEWPORT, record_video_dir=capture_path,
                                                 record_video_size=VIEWPORT) for _ in range(2)]
                reference, app = [context.new_page() for context in contexts]
                capture = Capture(reference, app, root, args.output, args.group)
                streams = [page.video.path() for page in (reference, app)]
                for page in (reference, app):
                    page.set_default_timeout(8000)
                reference.goto(args.reference_url)
                app.goto(f"http://127.0.0.1:{server.server_port}/")
                completed = False
                try:
                    if args.group == "shell-recovery":
                        reference.evaluate("SF.setGate('first')")
                        expect(app.get_by_role("heading", name="Create the owner account for this computer")).to_be_visible()
                        capture.record("First-run owner account gate", chapter=True, screenshot="paired-first-run")
                        reference.evaluate("SF.setGate(null)")
                    _sign_up(app)
                    _clear_toasts(app)
                    if args.group == "error-recovery":
                        error_recovery(capture, reference, app, root, args.prototype, server)
                    else:
                        GROUPS[args.group](capture, reference, app, root, args.prototype)
                    completed = True
                except Exception:
                    capture.record("Last observed state before recording stopped", seconds=1,
                                   screenshot=f"diagnostic-{args.group}")
                    raise
                finally:
                    finished = monotonic()
                    for context in contexts:
                        context.close()
                    capture.save(streams, finished, completed)
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=10)


if __name__ == "__main__":
    main()
