"""Record paired M8 workflows against an immutable local frozen r4 checkout."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from shutil import copyfile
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
    _confirm_new_person,
    _check_photo,
    _wide_image,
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
from test_browser_smoke import PASSWORD, _clear_toasts, _field, _location, _sign_up

VIEWPORT = {"width": 1440, "height": 900}
FPS = 12
CURSOR_SCRIPT = """
window.addEventListener("DOMContentLoaded", () => {
    const mark = document.createElement("span");
    mark.setAttribute("aria-hidden", "true");
    Object.assign(mark.style, {
        position: "fixed", width: "18px", height: "18px", border: "2px solid #f5bd55",
        borderRadius: "50%", boxShadow: "0 0 0 1px #222", zIndex: 2147483647,
        pointerEvents: "none", display: "none", transform: "translate(-50%, -50%)",
    });
    document.body.append(mark);
    window.addEventListener("mousemove", event => {
        Object.assign(mark.style, { display: "block", left: event.clientX + "px", top: event.clientY + "px" });
    }, { passive: true });
});
"""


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


def ascii_caption(value):
    """OpenCV's Hershey fonts draw ASCII only; chapter metadata keeps the original punctuation."""
    for original, replacement in (("·", "-"), ("…", "..."), ("“", '"'), ("”", '"'), ("’", "'"), ("—", "-"), ("–", "-"), ("×", "x")):
        value = value.replace(original, replacement)
    return value.encode("ascii", "replace").decode("ascii")


class Capture:
    def __init__(self, reference, app, work, output, group, dwell):
        self.pages = (reference, app)
        self.work, self.output, self.group = work, output, group
        self.chapters = []
        self.dwell = dwell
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
            cv2.putText(canvas, ascii_caption(label), (offset + 24, 50), cv2.FONT_HERSHEY_SIMPLEX,
                        .55, (248, 247, 240), 1, cv2.LINE_AA)
        return canvas

    def record(self, label, seconds=4, *, chapter=False, screenshot=None):
        self.chapters.append({"seconds": round(monotonic() - self.started, 1), "title": label, "section": chapter})
        print(f"{self.chapters[-1]['seconds']:5.1f}  {label}", flush=True)
        self.pages[1].wait_for_timeout(180)
        if screenshot:
            image = self.frame(label)
            if not cv2.imwrite(str(self.output / f"{screenshot}.png"), image):
                raise OSError(f"Could not write {screenshot}")
        self.pages[1].wait_for_timeout(seconds * self.dwell * 1000)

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
        # A caption bar names both sides and the current chapter. It is rendered with OpenCV so the
        # composition needs only the pad, hstack and vstack filters (no drawtext/font dependency).
        bars = self.work / "caption-bars"
        bars.mkdir(exist_ok=True)
        playlist = ["ffconcat version 1.0"]
        for index, (chapter, following) in enumerate(zip(self.chapters, self.chapters[1:] + [{"seconds": seconds}], strict=True)):
            bar = np.full((56, 2896, 3), (30, 26, 22), dtype=np.uint8)
            for offset, heading in ((0, "FROZEN R4  |  DESIGN PROTOTYPE"), (1456, "RUNNING APPLICATION  |  SYNTHETIC DATA")):
                cv2.putText(bar, heading, (offset + 24, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (206, 223, 237), 1, cv2.LINE_AA)
                cv2.putText(bar, ascii_caption(chapter["title"])[:110], (offset + 24, 46), cv2.FONT_HERSHEY_SIMPLEX, .6, (248, 247, 240), 1, cv2.LINE_AA)
            path = bars / f"{index:03}.png"
            cv2.imwrite(str(path), bar)
            start = 0 if index == 0 else chapter["seconds"]
            playlist.extend((f"file '{path}'", f"duration {max(following['seconds'] - start, .1):.3f}"))
        playlist.append(f"file '{bars / f'{len(self.chapters) - 1:03}.png'}'")
        caption_list = self.work / "captions.ffconcat"
        caption_list.write_text("\n".join(playlist) + "\n", encoding="utf-8")
        name = self.group if completed else f"{self.group}-partial"
        temporary_video = self.output / f".{name}.mp4"
        graph = (f"[0:v]fps={FPS},pad=1456:900:0:0:color=0x161a1e[l];[1:v]fps={FPS},pad=1440:900:0:0:color=0x161a1e[r];"
                 f"[l][r]hstack=shortest=1[p];[3:v]fps={FPS},format=yuv420p[c];[c][p]vstack=shortest=1,format=yuv420p[v]")
        subprocess.run([
            os.environ.get("SENTRIFACE_FFMPEG", "ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(streams[0]), "-i", str(streams[1]), "-i", str(captions),
            "-f", "concat", "-safe", "0", "-i", str(caption_list), "-filter_complex_threads", "2",
            "-filter_complex", graph, "-map", "[v]",
            "-map_chapters", "2", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "22",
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
            button(reference, re.compile(r"Open cluster", re.I)).first.click()
            app.locator(".world-cluster-row").first.click()
            expect(app.locator(".world-cluster-member-row").first).to_be_visible()
            capture.record("Cluster members, real portraits and lifecycle labels", seconds=7, screenshot="paired-cluster-preview")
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
    capture.record("Open the actual supporting photograph", screenshot="paired-evidence-media")
    # Issue #122 A6: the photograph view shows the date and readable context, not identifiers.
    expect(app.locator(".world-media-modal").get_by_text("Supports", exact=True)).to_be_visible()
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
    binned = app.locator(".people-person-card", has_text="Halima Yusuf")
    button(binned, "Restore").click()
    restore_dialog = app.get_by_role("dialog", name="Restore Halima Yusuf?")
    button(restore_dialog, text("Restore")).click()
    expect(restore_dialog).to_be_hidden(timeout=30000)
    capture.record("Recover the eligible Person from the Bin")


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
    button(reference, "Choose a folder…").click()
    folder = root / "Comparison batch"
    for group, filename in (("Arrival", "e14.jpg"), ("Handover", "e15.jpg"), ("Handover", "e13.jpg")):
        destination = folder / group / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(prototype / "assets/img" / filename, destination)
    app.locator("input[type=file][webkitdirectory]").set_input_files(folder)
    expect(button(app, "One Event")).to_be_visible()
    for page in (reference, app):
        button(page, "One Event").click()
    capture.record("Batch grouping: one Event", chapter=True, screenshot="paired-batch-grouping")
    for page in (reference, app):
        button(page, "Multiple Events").click()
    capture.record("Batch grouping: manually assign photos to multiple Events")
    button(reference, text("Suggest from")).click()
    button(app, text("Suggest from")).click()
    capture.record("Batch grouping: starting suggestions from uploaded subfolders", screenshot="paired-suggest-grouping")
    button(app, "Confirm Event grouping").click()
    details = app.get_by_role("region", name="Event details")
    expect(details).to_be_visible(timeout=30000)
    _best_effort(reference, lambda: button(reference, text("Confirm grouping")).click())
    capture.record("SS24 · Confirmed grouping opens the Event details form directly", chapter=True,
                   screenshot="ss24-event-form")
    _field(details, "Event / occasion").fill("Comparison batch")
    _location(app, details, "Comparison quay")
    button(details, "Confirm Event").click()
    expect(details).to_be_hidden(timeout=30000)
    expect(app.get_by_text(re.compile(r"faces? still need")).first).to_be_visible(timeout=30000)
    _best_effort(reference, lambda: button(reference, text("Confirm Events")).click())
    capture.record("SS11 · The next face that needs a decision opens beside its photograph", chapter=True,
                   screenshot="ss11-next-face")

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
    app.keyboard.press("ArrowDown")
    capture.record("Find keyboard selection is visible without changing the underlying view")
    palette.get_by_role("option", name=re.compile("Events at this place")).click()
    reference.keyboard.press("Escape")
    expect(app.get_by_role("main", name="Events")).to_be_visible()
    capture.record("Find opens the saved Events location; Back restores the origin")
    button(app, "Back").click()
    expect(app.get_by_role("main", name="Check a photo")).to_be_visible()

    nav(reference, app, "Settings")
    for page in (reference, app):
        button(page, "Backups & restore").click()
    button(app, "Create Backup").first.click()
    actions = button(app, text("Actions for the backup made")).first
    expect(actions).to_be_visible()

    class _Restore:
        def click(self):
            actions.click()
            app.get_by_role("menuitem", name=text("Restore from Backup")).click()

    restore = _Restore()
    capture.record("Create a restorable encrypted backup", chapter=True)
    restore.click()
    button(reference, text("Actions for this copy")).first.click()
    reference.get_by_text("Restore from this copy…", exact=True).click()
    capture.record("Restore begins with an acknowledgment", chapter=True, screenshot="paired-restore-acknowledgment")
    button(app.get_by_role("dialog"), "Cancel").click()
    expect(actions).to_be_focused()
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
    button(reference, "Restart SentriFace").click()
    reference.get_by_label("Password", exact=True).fill("Synthetic prototype passphrase")
    button(reference, "Sign in").click()

    _settings(app, "System details")
    button(app, "Change safety-copy folder").click()
    expect(app.get_by_role("dialog", name="Change safety-copy folder")).to_be_visible()
    capture.record("Safety Copy drive picker on the Cloud host", chapter=True)
    button(app.get_by_role("dialog"), "Cancel").click()
    _settings(app, "User accounts")
    capture.record("Administrator can inspect local accounts", chapter=True)
    _add_account(app, "record-viewer", "Viewer")
    capture.record("Create a scoped synthetic Viewer account")
    for page in (reference, app):
        button(page.get_by_role("navigation", name="Settings sections"), "Integrity & recovery").click()
    button(app, "Run integrity check").click()
    expect(app.get_by_test_id("integrity-summary")).to_be_visible(timeout=30000)
    capture.record("Run the actual integrity check and inspect its result")
    button(app, "Load merge history").click()
    capture.record("Guarded merge history uses the existing recovery authority")


def photo_authority(capture, reference, app, root, prototype):
    nav(reference, app, "People")
    name = "Leyla Demir"
    reference.get_by_role("textbox", name="Search people").fill(name)
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill(name)
    for page in (reference, app):
        page.get_by_text(name, exact=True).first.click()
        page.get_by_role("tab", name=text("Photos")).click()
    capture.record("Inspect a Person's photographs and their source", chapter=True)
    for label in ("Overview", "Sightings", "Connections", "History", "Photos"):
        for page in (reference, app):
            page.get_by_role("tab", name=text(label)).click()
        capture.record(f"Person profile with records: {label}", screenshot=f"paired-populated-{label.lower()}")
    button(app, "Reference photos…").click()
    reference.get_by_role("button", name=re.compile("Reference", re.I)).first.click()
    dialog = app.get_by_role("dialog", name="Reference Photos")
    expect(dialog).to_be_visible()
    capture.record("Reference Only and recognition eligibility", chapter=True, screenshot="paired-reference-only")
    button(dialog, "Add reference photo…").click()
    button(reference, "Add reference photo…").click()
    dialog = app.get_by_role("dialog", name="Add a reference photo")
    capture.record("Reference intake requires a separate acknowledgment")
    dialog.get_by_role("checkbox", name="No reliable Event context is available").check()
    reference.get_by_role("checkbox", name=text("No reliable Event context")).check()
    button(reference, "Choose cropped image…").click()
    fixture = cv2.imread(str(prototype / "assets/img/p06.jpg"))
    fixture[0, 0] = (37, 59, 83)
    reference_image = root / "synthetic-reference.png"
    assert cv2.imwrite(str(reference_image), fixture)
    dialog.locator("input[type=file]").set_input_files(reference_image)
    expect(dialog.get_by_text(text("One face detected"))).to_be_visible()
    capture.record("Review the prepared cropped reference and its quality")
    for page in (reference, dialog):
        button(page, "Confirm Reference Only").click()
    dialog = app.get_by_role("dialog", name="Reference Photos")
    retire = button(dialog, "Retire")
    expect(retire).to_be_enabled(timeout=30000)
    capture.record("Reference Only becomes an active source", chapter=True)
    retire.click()
    restore = button(dialog, "Use again")
    expect(restore).to_be_enabled(timeout=30000)
    capture.record("Retire suspends use and preserves the reference history")
    restore.click()
    expect(retire).to_be_enabled(timeout=30000)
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
    other = app.context.new_page()
    other.goto(app.url)
    expect(other.get_by_role("heading", name="SentriFace is open in another window")).to_be_visible()
    button(other, "Use this window").click()
    expect(other.get_by_role("navigation", name="Main navigation")).to_be_visible()
    app.bring_to_front()
    app.evaluate("window.dispatchEvent(new Event('focus'))")
    reference.evaluate("SF.setGate('otherwin')")
    expect(app.get_by_role("heading", name="SentriFace is now being used in another window")).to_be_visible()
    capture.record("A real second window takes over and the original window blocks access", chapter=True)
    button(reference, "Use SentriFace here").click()
    button(app, "Use this window").click()
    expect(app.get_by_role("navigation", name="Main navigation")).to_be_visible()
    other.close()
    capture.record("Use this window restores the single active window")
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
    button(app, "Lock SentriFace").click()
    expect(app.get_by_role("heading", name="SentriFace is locked")).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 401
    capture.record("Viewer lock revokes the same protected session")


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
        button(app, "Import backup…").click()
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

    from datetime import timedelta
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from tests.test_p14_licensing import MACHINE, NOW, _claims, _token

    key = Ed25519PrivateKey.generate()
    simulated_time = [NOW]
    server.license = LicenseAuthority(
        public_keys={"test-only": key.public_key().public_bytes_raw()},
        store=MemoryLicenseStore(), machine_id_provider=lambda: MACHINE,
        clock=lambda: simulated_time[0],
    )
    reference.evaluate("SF.setGate('license')")
    app.reload()
    expect(app.get_by_role("alert").get_by_text("Activation required", exact=True)).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 402
    capture.record("Activation required blocks People on an unlicensed test authority", chapter=True,
                   screenshot="paired-license-gate")
    field = app.get_by_role("textbox", name="Offline license")
    field.fill("SFE2.invalid.synthetic")
    button(app, "Activate").click()
    expect(app.get_by_text("The license is invalid", exact=True)).to_be_visible()
    capture.record("A malformed synthetic activation is declined in place")
    expires = NOW + timedelta(minutes=10)
    token = _token(key, _claims(license_type="subscription", expires_at=expires.isoformat().replace("+00:00", "Z")))
    field.fill(token)
    button(app, "Activate").click()
    expect(app.get_by_text(re.compile("^Activated( just now)?$")).first).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 200
    capture.record("Valid test-only subscription unlocks the running library")
    simulated_time[0] = expires + timedelta(seconds=1)
    app.reload()
    expect(app.get_by_text("The license has expired", exact=True)).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 402
    capture.record("Expired subscription blocks the library while retaining Settings")


def system_settings(capture, reference, app, root, prototype):
    nav(reference, app, "Settings")
    for label in ("General", "License & activation", "Backups & restore", "User accounts",
                  "Integrity & recovery", "System details", "Activity log", "About & support"):
        for page in (reference, app):
            button(page.get_by_role("navigation", name="Settings sections"), label).click()
        capture.record(f"Settings: {label}", seconds=7, chapter=True,
                       screenshot="paired-settings-" + re.sub(r"[^a-z]+", "-", label.lower()).strip("-"))

    for page in (reference, app):
        button(page.get_by_role("navigation", name="Settings sections"), "General").click()
    bell = button(app, re.compile(r"^Notifications"))
    button(reference, re.compile(r"\d+ notifications")).click()
    bell.click()
    notices = app.locator(".shell-notification-popover")
    capture.record("Toolbar notification list, multiple advisories and read state", screenshot="paired-notifications")
    button(notices, "Dismiss Demo mode").click()
    capture.record("Dismiss one advisory without clearing the others")
    app.keyboard.press("Escape")
    expect(button(app, "Notifications")).to_be_focused()
    reference.keyboard.press("Escape")

    for page in (reference, app):
        button(page, text("Change password")).click()
    capture.record("Change password dialog", screenshot="paired-change-password")
    for page in (reference, app):
        page.keyboard.press("Escape")
    for page in (reference, app):
        button(page, "Lock SentriFace").click()
    expect(app.get_by_role("heading", name="SentriFace is locked")).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 401
    capture.record("Lock from General revokes library access", screenshot="paired-lock")
    _sign_in(app, "smoke-owner", PASSWORD)
    expect(app.get_by_role("navigation", name="Main navigation")).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 200
    capture.record("Reauthentication restores the production session")



def account_settings(capture, reference, app, root, prototype):
    nav(reference, app, "Settings")
    _settings(app, "User accounts")
    button(reference.get_by_role("navigation", name="Settings sections"), "User accounts").click()
    button(reference, "New account").click()
    button(app, "New account").click()
    dialog = app.get_by_role("dialog", name="New account")
    capture.record("Create account dialog and role choices", screenshot="paired-create-account")
    button(dialog, "Cancel").click()
    button(reference, "Cancel").click()
    _add_account(app, "pass1-operator", "Operator")
    button(app, text("Actions for Pass1-Operator")).click()
    app.get_by_role("menuitem", name="Reset password…").click()
    capture.record("Administrator password reset for another account")
    app.keyboard.press("Escape")
    button(app, text("Actions for Pass1-Operator")).click()
    app.get_by_role("menuitem", name="Turn off account…").click()
    button(app.get_by_role("dialog"), "Turn off").click()
    expect(app.get_by_text("Turned off", exact=True)).to_be_visible()
    capture.record("Disabled account is visibly marked in the account list")


def first_run_drive(capture, reference, app, root, prototype, server):
    from dataclasses import replace
    from sentriface import recovery as recovery_module
    from sentriface.recovery_volumes import legacy_path, volume_for, volumes

    drive = legacy_path(root) / "Synthetic backup drive"
    drive.mkdir()
    mounts = [replace(volume, selectable=False) for volume in volumes()]
    drive_mount = replace(volume_for(drive, mounts), root=drive, selectable=True)
    recovery_module.volumes = lambda: mounts
    reference.evaluate("SF.setGate('first')")
    capture.record("Create the first Administrator account", screenshot="paired-owner-create")
    app.get_by_role("textbox", name="Account name").fill("smoke-owner")
    app.get_by_role("textbox", name="Password", exact=True).fill(PASSWORD)
    app.get_by_role("textbox", name="Confirm password", exact=True).fill(PASSWORD)
    button(app, "Create account").click()
    reference.evaluate("SF.setGate('backupgate')")
    app.get_by_role("heading", name="Set up a safety copy").wait_for()
    capture.record("Safety Copy first-run setup and acknowledgment before skip", screenshot="paired-safety-copy")
    button(reference, "Choose another folder…").click()
    button(app, "Browse drives").click()
    dialog = app.get_by_role("dialog", name="Select a safety-copy drive")
    expect(dialog.get_by_text("No eligible drives found.", exact=False)).to_be_visible()
    capture.record("No mount available: Save is disabled until the drive is selected")
    mounts.append(drive_mount)
    button(dialog, "Refresh drives").click()
    dialog.get_by_role("radio", name=drive.name).check()
    capture.record("Refresh, select destination and review the same-drive warning")
    mounts.remove(drive_mount)
    button(dialog, "Save safety copy").click()
    expect(dialog.get_by_role("alert")).to_be_visible()
    capture.record("Save revalidates the mount and rejects removed storage")
    mounts.append(drive_mount)
    button(dialog, re.compile("Refresh drives|Retry")).click()
    dialog.get_by_role("radio", name=drive.name).check()
    button(dialog, "Cancel").click()
    expect(button(app, "Browse drives")).to_be_focused()
    button(app, "Browse drives").click()
    dialog.get_by_role("radio", name=drive.name).check()
    button(dialog, "Save safety copy").click()
    expect(app.get_by_role("heading", name="Save your recovery code")).to_be_visible()
    capture.record("Saving creates the encrypted first copy and displays its disposable recovery code")
    button(app, "I saved the recovery code").click()
    _settings(app, "System details")
    expect(app.get_by_role("region", name="Safety copy").get_by_text("Ready", exact=True)).to_be_visible()
    capture.record("Safety Copy Settings shows the actual destination status")


def collection_pages(capture, reference, app, root, prototype, server):
    nav(reference, app, "People")
    more = button(app, re.compile("Show more", re.I)).first
    expect(more).to_be_visible()
    more.click()
    capture.record("People: reveal the next group of records", screenshot="paired-people-more")
    nav(reference, app, "Events")
    main = app.get_by_role("main", name="Events")
    main.get_by_role("textbox", name="Search Events").fill("Pagination Event")
    main.get_by_role("textbox", name="Search Events").press("Enter")
    expect(button(main, text("Pagination Event 54"))).to_be_visible()
    for view_page, expected in ((2, 29), (3, 4)):
        button(main, "Next").click()
        expect(button(main, text(f"Pagination Event {expected:02}"))).to_be_visible()
        capture.record(f"Events: distinct results on page {view_page}", screenshot=f"paired-events-page-{view_page}")
    expect(button(main, "Next")).to_be_disabled()
    button(main, "Previous").click()
    expect(button(main, text("Pagination Event 29"))).to_be_visible()
    capture.record("Events: return to the intermediate page")
    app.keyboard.press("Control+Space")
    palette = app.get_by_role("dialog", name="Find")
    palette.get_by_role("combobox").fill("Pagination Subject")
    palette.get_by_role("option", name=re.compile("Pagination Subject")).click()
    app.get_by_role("tab", name=text("Sightings")).click()
    panel = app.get_by_role("tabpanel", name=text("Sightings"))
    button(panel, "Next").click()
    capture.record("Person Sightings: next page of finalized Events", screenshot="paired-sightings-page")
    panel.get_by_role("textbox", name="Event or location").fill("Pagination Event 54")
    expect(button(panel, text("Pagination Event 54"))).to_be_visible()
    capture.record("Person Sightings: filtering resets the cursor to the first page")


def collection_audit(capture, reference, app, root, prototype, server):
    for number in range(105):
        server.log_event("pagination-fixture", sample=number)
    nav(reference, app, "Settings")
    for page in (reference, app):
        button(page.get_by_role("navigation", name="Settings sections"), "Activity log").click()
    visible_log = _api(app, "/api/events")["body"]["events"]
    assert len(visible_log) == 80
    table = app.locator(".debug-table tbody")
    expect(table.get_by_role("row")).to_have_count(25)
    capture.record("Activity log: current 80-entry session window and first 25 rows",
                   screenshot="paired-activity-pagination")
    for index in range(3):
        rows_before = table.inner_text()
        button(app, "Next page").press("Enter")
        expect(app.get_by_text(f"Page {index + 2} of", exact=False)).to_be_visible()
        assert table.inner_text() != rows_before
        capture.record(f"Activity log: page {index + 2} with distinct rows")
    expect(button(app, "Next page")).to_be_disabled()
    expect(table.get_by_role("row")).to_have_count(5)
    search = app.get_by_role("textbox", name="Search activity")
    search.fill("pagination-fixture")
    expect(table.get_by_role("row")).to_have_count(25)
    capture.record("Activity log: filtering resets to the first page")

    nav(reference, app, "World")
    button(reference, "Connections").click()
    app.locator(".mantine-SegmentedControl-label", has_text="Connections").click()
    next_page = button(app, "Next authoritative page")
    rows = app.locator(".world-person-row")
    expect(rows.first).to_be_visible(timeout=20000)
    first_page = rows.all_text_contents()
    expect(next_page).to_be_enabled(timeout=20000)
    next_page.press("Enter")
    app.wait_for_function(
        "initial => document.querySelector('.world-person-row')?.textContent !== initial",
        arg=first_page[0],
    )
    capture.record("World: bounded Connections shows a distinct subsequent People page", screenshot="paired-world-page")
    button(app, "Previous authoritative page").press("Enter")
    expect(rows.first).to_have_text(first_page[0], timeout=20000)
    capture.record("World: Previous returns to the first Connections page")


def settings_roles(capture, reference, app, root, prototype):
    roles = ("Operator", "Custodian", "Technician")
    for role in roles:
        account = "record-" + role.lower()
        _add_account(app, account, role)
    for role in roles:
        _sign_out(app)
        _sign_in(app, "record-" + role.lower(), PASSWORD)
        _choose_own_password(app)
        reference.locator("button.simpill").click()
        reference.get_by_role("menuitem", name=role, exact=True).click()
        nav(reference, app, "Settings")
        settings = app.get_by_role("navigation", name="Settings sections")
        expect(button(settings, "User accounts")).to_have_count(0)
        expect(button(settings, "Backups & restore")).to_have_count(int(role != "Operator"))
        expect(button(settings, "System details")).to_have_count(int(role == "Technician"))
        assert _api(app, "/api/users")["status"] == 403
        capture.record(f"{role} Settings sections follow the assigned role",
                       screenshot=f"paired-role-{role.lower()}")
    button(app, "Lock SentriFace").click()
    expect(app.get_by_role("heading", name="SentriFace is locked")).to_be_visible()
    capture.record("Technician can lock the same authenticated session")


def management(capture, reference, app, root, prototype):
    nav(reference, app, "People")
    button(app, "Add person").click()
    app.get_by_role("menuitem", name="Add without photo").click()
    placeholder = app.get_by_role("dialog", name="Add a person without a photo")
    button(placeholder, "Add person").click()
    expect(placeholder.get_by_text("Rank is required", exact=True)).to_be_visible()
    capture.record("Add a person without a photo: inline validation; a blank Name means a temporary name")
    _field(placeholder, "Rank").fill("Visitor")
    _field(placeholder, "Name").fill("Synthetic Alias")
    _field(placeholder, "Country").fill("India")
    app.get_by_role("option", name="India", exact=True).click()
    _field(placeholder, "Place seen").fill("Visitor Reception")
    _field(placeholder, "Event or occasion").fill("Registration")
    button(placeholder, "Add person").click()
    expect(placeholder).to_be_hidden(timeout=30000)
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill("Synthetic Alias")
    button(app, "Open Synthetic Alias").click()
    capture.record("New Person is visible with truthful no-photo and sighting status")
    button(app, "More").click()
    app.get_by_role("menuitem", name="Merge into another person").click()
    merge = app.get_by_role("dialog", name="Merge with another person")
    merge.get_by_role("textbox", name="Search for the person to keep").fill("Halima")
    merge.get_by_role("option", name=text("Halima Yusuf")).click()
    button(merge, "Review merge").click()
    capture.record("Merge preview shows the preserved Person and historical alias")
    button(merge, "Merge people").click()
    expect(merge).to_be_hidden(timeout=30000)
    capture.record("Merge commits to the surviving Person")

    nav(reference, app, "Events")
    fixture = next(event for event in read_frozen_data(prototype)["events"] if len(event["members"]) > 2)
    _open_event(app, fixture["title"])
    reference.get_by_text(fixture["title"], exact=True).first.click()
    button(app, "Correct").click()
    app.get_by_role("menuitem", name="Who is in it…").click()
    correction = app.get_by_role("dialog", name="Correct who is in this Event")
    capture.record("Participant correction opens with the recorded Event and permitted choices")
    button(correction, "Cancel").click()
    button(app, "Correct").click()
    app.get_by_role("menuitem", name="Relationships…").click()
    relation = app.get_by_role("dialog", name="Correct relationships in this Event")
    group = relation.get_by_role("group", name=re.compile("^Relation ")).first
    included = group.get_by_role("button", name="Include").get_attribute("aria-pressed") == "true"
    group.get_by_role("button", name="Exclude" if included else "Include").click()
    capture.record("Event relation correction distinguishes include from exclude")
    button(relation, "Save correction").click()
    expect(relation).to_be_hidden(timeout=30000)
    app.locator(".events-history summary").click()
    capture.record("Correction history shows the saved change", screenshot="paired-event-history")

    _settings(app, "Backups & restore")
    button(app, "Create Backup").click()
    actions = button(app, text("Actions for the backup made")).first
    expect(actions).to_be_visible(timeout=30000)
    actions.click()
    app.get_by_role("menuitem", name=text("Delete backup")).click()
    confirmation = app.get_by_role("dialog", name="Delete this backup?")
    typed = confirmation.get_by_role("textbox", name="Type DELETE to confirm")
    expect(button(confirmation, "Delete backup")).to_be_disabled()
    capture.record("Delete the backup: a typed guard protects the encrypted copy")
    typed.fill("DELETE")
    button(confirmation, "Delete backup").click()
    expect(confirmation).to_be_hidden(timeout=30000)
    capture.record("The authorized synthetic backup is removed after confirmation")


def review_edges(capture, reference, app, root, prototype, server):
    nav(reference, app, "Review photos")
    button(reference, "Add photos").click()
    button(reference, "Choose photos…").click()
    pictures = [_wide_image(root / f"pass1-regroup-{index}.png", 1, 200 + index) for index in range(3)]
    app.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(pictures)
    button(app, "Multiple Events").click()
    button(app, "Confirm Event grouping").click()
    form = app.get_by_role("region", name="Event details")
    _field(form, "Event / occasion").fill("Unsaved briefing")
    button(app, "Back to grouping").click()
    button(app, "Leave photo 1 out of this Event").click()
    button(app, "Cancel").click()
    expect(_field(form, "Event / occasion")).to_have_value("Unsaved briefing")
    capture.record("Regroup cancellation restores the unsaved Event draft")
    _event_details(app, form, "Recorded briefing", "Studio")
    button(app, "Back to grouping").click()
    button(app, "One Event").click()

    def drop_committed_response(route):
        response = route.fetch()
        assert response.ok
        route.abort("failed")

    app.route("**/api/queue-encounters-plan", drop_committed_response, times=1)
    button(app, "Confirm Event grouping").click()
    expect(app.locator(".batch-grouping [role=alert]")).to_be_visible()
    capture.record("Regroup shows retry when the response is lost")
    button(app, "Confirm Event grouping").click()
    expect(app.get_by_role("heading", name="Group photos by Event")).to_be_hidden()
    app.reload()
    _tab(app, "Review photos")
    expect(_field(form, "Event / occasion")).to_have_value("Recorded briefing")
    capture.record("Regroup retry reconciles the committed grouping and reload preserves details")

    server.engine.detector.detect = MethodType(detect_check_fixture, server.engine.detector)
    _check_photo(app, _wide_image(root / "pass1-review-three.png", 3, 94), "Pair evidence decisions")
    for index, name in enumerate(("Review Alice", "Review Bram", "Review Cleo"), 1):
        button(app, text(f"Face {index} ·")).click()
        _new_person_form(app, name)
    button(app, "Review decisions").click()
    button(app, "Include all pairs").click()
    expect(app.get_by_role("button", name="Include", exact=True, pressed=True)).to_have_count(3)
    capture.record("Review Relations: all three independently recorded pairs included")
    button(app, "Exclude all pairs").click()
    expect(app.get_by_role("button", name="Exclude", exact=True, pressed=True)).to_have_count(3)
    capture.record("Review Relations: explicit exclusion of all three pairs")


def admission_edges(capture, reference, app, root, prototype, server):
    from datetime import datetime, timedelta, timezone

    nav(reference, app, "Settings")
    button(app, text("Change password")).click()
    dialog = app.get_by_role("dialog", name="Change password")
    _field(dialog, "Current password").fill("Incorrect existing passphrase")
    _field(dialog, "New password").fill(PASSWORD + "-updated")
    _field(dialog, "Confirm new password").fill(PASSWORD + "-updated")
    button(dialog, "Change password").click()
    expect(dialog.get_by_role("alert")).to_be_visible()
    capture.record("Change password rejects incorrect reauthentication in place")
    _field(dialog, "Current password").fill(PASSWORD)
    button(dialog, "Change password").click()
    expect(app.get_by_role("heading", name="Sign in to SentriFace Edge")).to_be_visible()
    capture.record("Password change ends the previous session")
    _sign_in(app, "smoke-owner", PASSWORD + "-updated")
    expect(app.get_by_role("navigation", name="Main navigation")).to_be_visible()
    with server.auth._lock:
        for session in server.auth._sessions.values():
            session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    app.evaluate("window.dispatchEvent(new Event('focus'))")
    reference.evaluate("SF.setGate('signin')")
    expect(app.get_by_text("Your session expired.", exact=False)).to_be_visible()
    assert _api(app, "/api/persons")["status"] == 401
    capture.record("Expired session shows the admission gate and the library refuses access")


def check_edges(capture, reference, app, root, prototype, server):
    nav(reference, app, "Check a photo")
    app.keyboard.press("Control+Space")
    palette = app.get_by_role("dialog", name="Find")
    event = read_frozen_data(prototype)["events"][0]["title"]
    palette.get_by_role("combobox").fill(event)
    palette.get_by_role("option", name=text(event)).first.click()
    expect(app.get_by_role("heading", name=event, exact=True)).to_be_visible()
    capture.record("Find opens a specific saved Event directly")
    button(app, "Back").click()
    expect(app.get_by_role("main", name="Check a photo")).to_be_visible()
    button(app, "Forward").click()
    expect(app.get_by_role("heading", name=event, exact=True)).to_be_visible()
    capture.record("Find destination is retained through Back and Forward")
    button(app, "Back").click()

    attachment = app.locator(".identify-start input[type=file]")
    invalid = root / "invalid-image.jpg"
    invalid.write_text("Synthetic malformed image", encoding="utf-8")
    attachment.set_input_files(invalid)
    expect(app.get_by_text("Invalid input skipped", exact=True)).to_be_visible()
    capture.record("Check a photo refuses malformed image contents")

    detector = server.engine.detector
    previous_detect = detector.detect
    detector.detect = lambda *_: []
    attachment.set_input_files(prototype / "assets/img/e19.jpg")
    expect(app.get_by_text("No faces were detected", exact=True)).to_be_visible()
    capture.record("No-face result offers a useful retry without opening an Event")
    button(app, "Clear").click()
    detector.detect = previous_detect

    dim_photo = root / "pass1-dim.png"
    assert cv2.imwrite(str(dim_photo), np.full((240, 240, 3), 10, dtype=np.uint8))
    _check_photo(app, dim_photo, "Low-light fixture")
    button(app, "Create new person").click()
    quality = app.get_by_role("dialog", name="Use this low-quality face?")
    expect(quality).to_be_visible()
    capture.record("Low-quality admission distinguishes proof from recognition eligibility")
    button(quality, "Keep as proof only").click()
    _field(app, "Rank").fill("Inspector")
    _field(app, "Name").fill("Synthetic proof subject")
    _field(app, "Country").fill("India")
    app.get_by_role("option", name="India", exact=True).click()
    _field(app, "Tag").click()
    app.get_by_role("option").first.click()
    button(app, "Confirm").click()
    button(app, "Review decisions").click()
    button(app, "Complete Review").click()
    expect(app.get_by_role("heading", name="Review finished and saved")).to_be_visible()
    capture.record("Proof-only decision finalizes with the recorded source photo")


def model_gate(capture, reference, app, root, prototype, server):
    reference.evaluate("SF.setGate('models')")
    app.get_by_role("textbox", name="Account name").fill("smoke-owner")
    app.get_by_role("textbox", name="Password", exact=True).fill(PASSWORD)
    app.get_by_role("textbox", name="Confirm password", exact=True).fill(PASSWORD)
    button(app, "Create account").click()
    expect(app.get_by_role("heading", name="Set up face recognition")).to_be_visible()
    assert not server.model_ready
    expect(app.get_by_role("navigation", name="Main navigation")).to_have_count(0)
    capture.record("Missing ONNX files reach the real model setup gate", screenshot="paired-missing-model")
    capture.record("Model licensing and file choice remain required before recognition")


def grouped_face(capture, reference, app, root, prototype, server):
    detector = server.engine.detector
    server.engine.embedder.encode = lambda *_: (1.0,) + (0.0,) * (server.config.embedding_dim - 1)
    detector.detect = lambda *_: [DetectedFace(FaceBox(index * 240, 0, 240, 240, 1), 1) for index in range(2)]
    nav(reference, app, "Review photos")
    button(reference, "Add photos").click()
    button(reference, "Choose photos…").click()
    path = _wide_image(root / "pass1-same-group.png", 2, 704)
    app.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(path)
    button(app, "Confirm Event grouping").click()
    _event_details(app, app.get_by_role("region", name="Event details"), "Group selection", "Reception")
    app.get_by_text("1 of 2 group faces selected").click()
    button(app, "Select all").click()
    expect(app.get_by_text("2 of 2 group faces selected")).to_be_visible()
    capture.record("Grouped review shows both faces selected")
    second = button(app, "Photo 1, face 2 · Undecided")
    second.click()
    expect(app.get_by_text("1 of 2 group faces selected")).to_be_visible()
    second.press("n")
    with app.expect_response(lambda reply: reply.url.endswith("/api/queue-encounter-decision")) as saved:
        _confirm_new_person(app, "Second face only")
    assert saved.value.ok
    faces = sorted(saved.value.json()["review"]["faces"], key=lambda face: face["box"]["x"])
    assert faces[0]["decision"] is None and faces[1]["new_person_name"] == "Second face only"
    capture.record("Direct selection stages only the chosen face, preserving its grouped neighbour")


def seed_page_boundaries(store):
    person = store.create_person("Pagination Subject")
    for number in range(55):
        date = f"2026-{9 + number // 28:02}-{1 + number % 28:02}T10:00:00+00:00"
        event = store.create_observation(f"pagination-{number:02}", observed_at=date, location="Pagination Hall",
                                        context={"occasion": f"Pagination Event {number:02}"},
                                        participant_ids=[person.person_id])
        store._finalize_observation_without_graph_evidence(event.observation_id, f"pagination-finalized-{number:02}")


def _best_effort(page, action):
    """Drive the frozen prototype where it has an equivalent state; the product side must succeed."""
    try:
        action()
    except Exception as failure:  # noqa: BLE001 - the prototype is reference only
        print(f"      reference step skipped: {type(failure).__name__}", flush=True)
    page.wait_for_timeout(150)


def _close_reference(reference):
    reference.keyboard.press("Escape")
    reference.wait_for_timeout(150)
    for _ in range(4):
        if not reference.locator(".scrim").count():
            return
        reference.locator(".scrim .sheet-f .btn").first.click()
        reference.wait_for_timeout(150)


def _reference_more(reference, item):
    reference.locator('button[aria-label="More actions"]').last.click()
    reference.get_by_role("menuitem", name=text(item)).first.click()


def _app_more(app, item):
    button(app, "More").click()
    app.get_by_role("menuitem", name=text(item)).first.click()


def finishing(capture, reference, app, root, prototype, server):
    """Finishing chapters: SS01-SS35 states and unique dialogs not shown by the other groups."""
    nav(reference, app, "Review photos")
    expect(app.get_by_role("heading", name="Recently finished")).to_be_visible()
    capture.record("SS12 SS23 SS25 · Review photos landing with unfinished batches and Recently finished rows",
                   seconds=5, chapter=True, screenshot="ss12-review-landing")

    nav(reference, app, "Events")
    events = app.get_by_role("main", name="Events")
    search = events.get_by_role("textbox", name="Search Events")
    search.fill("lobby")
    search.press("Enter")
    expect(button(events, text("Second lobby visit"))).to_be_visible()
    _best_effort(reference, lambda: (reference.get_by_role("textbox", name=re.compile("Search Events")).fill("lobby"),
                                     reference.keyboard.press("Enter")))
    capture.record("SS04 · Events search applies on Enter, with a neutral Clear and no Search button", chapter=True,
                   screenshot="ss04-events-search")
    search.fill("")
    search.press("Enter")
    _best_effort(reference, lambda: reference.get_by_role("textbox", name=re.compile("Search Events")).fill(""))
    expect(button(events, text("Gate incident"))).to_be_visible()
    button(events, text("Gate incident")).click()
    expect(app.get_by_role("heading", name="Gate incident")).to_be_visible()
    _best_effort(reference, lambda: reference.get_by_text("Gate incident", exact=True).first.click())
    capture.record("SS01 · Event People rows and Seen together pairs use neutral r4 names and chips",
                   seconds=5, chapter=True, screenshot="ss01-event-people")
    button(app, "Correct").click()
    expect(app.get_by_role("menuitem", name="Who is in it…")).to_be_visible()
    _best_effort(reference, lambda: reference.get_by_role("button", name=text("Correct")).first.click())
    capture.record("Pass 2 · Event Correct menu uses the r4 wording")
    app.keyboard.press("Escape")
    _close_reference(reference)
    app.mouse.wheel(0, 700)
    reference.mouse.wheel(0, 700)
    capture.record("SS01 · Seen together list continues with excluded pairs explained")

    nav(reference, app, "People")
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill("Karim")
    reference.get_by_role("textbox", name="Search people").fill("Karim")
    for page in (reference, app):
        page.get_by_text("Karim Haddad", exact=True).first.click()
    expect(app.get_by_role("heading", name="Karim Haddad", exact=True, level=2)).to_be_visible()
    capture.record("SS01 · Profile header tag, note mention chips and Closest connections", seconds=5, chapter=True,
                   screenshot="ss01-profile-overview")
    for page in (reference, app):
        page.get_by_role("tab", name=text("Connections")).click()
    capture.record("SS01 · Profile Connections rows with inline Archived tag", screenshot="ss01-profile-connections")
    button(app, "Link to another person…").click()
    expect(app.get_by_role("dialog", name="Link to another person")).to_be_visible()
    _best_effort(reference, lambda: reference.get_by_role("button", name=text("Link to another person")).first.click())
    capture.record("Dialog · Link to another person records a manual association", chapter=True)
    app.keyboard.press("Escape")
    _close_reference(reference)
    for page in (reference, app):
        page.get_by_role("tab", name=text("Overview")).click()
    button(app, "Edit note").click()
    expect(app.get_by_role("dialog")).to_be_visible()
    _best_effort(reference, lambda: reference.locator(".card, section").filter(has_text="Notes").get_by_role("button", name="Edit").first.click())
    capture.record("Dialog · Edit the profile note with Person mentions")
    app.keyboard.press("Escape")
    _close_reference(reference)
    button(app, "Edit").click()
    expect(app.get_by_role("dialog")).to_be_visible()
    _best_effort(reference, lambda: reference.get_by_role("button", name="Edit", exact=True).first.click())
    capture.record("Dialog · Edit person details")
    app.keyboard.press("Escape")
    _close_reference(reference)
    _app_more(app, "Copy ID")
    _best_effort(reference, lambda: _reference_more(reference, "Copy ID"))
    capture.record("Pass 2 · Copy ID confirmation uses the r4 toast anatomy", screenshot="pass2-toast")
    for page in (reference, app):
        page.get_by_role("tab", name=text("Photos")).click()
    app.get_by_role("button", name="Inspect photo 1").click()
    button(app, "Open full size").click()
    expect(app.get_by_role("dialog", name="Photograph")).to_be_visible()
    _best_effort(reference, lambda: reference.locator(".photo-grid button, .pgrid button, button.ph").first.dblclick())
    capture.record("Dialog · Profile photo viewer", chapter=True)
    app.keyboard.press("Escape")
    _close_reference(reference)
    _app_more(app, "Open Person Graph")
    _best_effort(reference, lambda: _reference_more(reference, "Open connections graph"))
    app.wait_for_timeout(1200)
    capture.record("Person connections graph opened from the profile", chapter=True)

    nav(reference, app, "People")
    for page in (reference, app):
        _best_effort(page, lambda page=page: page.get_by_role("button", name=text("Removed faces")).first.click())
    capture.record("People · Removed faces collection", chapter=True)

    _settings(app, "Backups & restore")
    _best_effort(reference, lambda: (reference.locator("button.nav-item").filter(has_text=text("Settings")).first.click(),
                                     button(reference.get_by_role("navigation", name="Settings sections"), "Backups & restore").click()))
    button(app, "Create Backup").first.click()
    actions = button(app, text("Actions for the backup made")).first
    expect(actions).to_be_visible(timeout=30000)
    actions.click()
    expect(app.get_by_role("menuitem", name=text("Restore from Backup"))).to_be_visible()
    _best_effort(reference, lambda: button(reference, text("Actions for this copy")).first.click())
    capture.record("SS05 SS28 · Backup row actions are grouped in one menu", chapter=True, screenshot="ss05-backup-menu")
    app.get_by_role("menuitem", name=text("Download backup")).click()
    expect(app.get_by_role("dialog")).to_be_visible()
    _best_effort(reference, lambda: reference.get_by_text(re.compile("^Export"), exact=False).first.click())
    capture.record("Dialog · Export an encrypted backup with its own passphrase")
    button(app.get_by_role("dialog"), "Cancel").click()
    expect(actions).to_be_focused()
    _close_reference(reference)

    button(app.get_by_role("navigation", name="Settings sections"), "Activity log").click()
    _best_effort(reference, lambda: button(reference.get_by_role("navigation", name="Settings sections"), "Activity log").click())
    app.locator(".debug-table tbody tr").first.click()
    expect(app.get_by_role("dialog")).to_be_visible()
    _best_effort(reference, lambda: reference.locator("table tbody tr, .rows .r.click").first.click())
    capture.record("SS03 · Activity log entry in plain language with its technical record", chapter=True,
                   screenshot="ss03-activity-detail")
    app.keyboard.press("Escape")
    _close_reference(reference)

    _add_account(app, "record-operator", "Operator")
    _best_effort(reference, lambda: button(reference.get_by_role("navigation", name="Settings sections"), "User accounts").click())
    account = button(app, "Actions for Record-Operator")
    account.click()
    app.get_by_role("menuitem", name="Change name or role…").click()
    expect(app.get_by_role("dialog")).to_be_visible()
    _best_effort(reference, lambda: (reference.locator("table tbody tr").nth(1).get_by_role("button").last.click(),
                                     reference.get_by_role("menuitem").first.click()))
    capture.record("SS27 SS31 · Change name or role uses role checkboxes", chapter=True, screenshot="ss27-account-role")
    button(app.get_by_role("dialog"), "Cancel").click()
    expect(account).to_be_focused()
    _close_reference(reference)
    account.click()
    app.get_by_role("menuitem", name="Turn off account…").click()
    expect(app.get_by_role("dialog")).to_be_visible()
    capture.record("Dialog · Turn off an account keeps its history")
    button(app.get_by_role("dialog"), "Cancel").click()
    expect(account).to_be_focused()


# Issue #122 final r4 corrections (A1-A9). Each chapter title starts with its item number so the
# corrections master (scripts/issue122_corrections_master.py) can index the ledger.
A7_STRIP = 240
# (r4 portrait, candidate cosines by r4 person id): strong, two candidates, likely, below threshold,
# nobody similar, and a dark low-quality face.
A7_FACES = (
    ("p30v1.jpg", (("p30", .80),)), ("p17v2.jpg", (("p17", .62), ("p14", .52))), ("p15v1.jpg", (("p15", .55),)),
    ("u4.jpg", (("p21", .33),)), ("u2.jpg", ()), (None, (("p12", .45),)),
)


def _a7_batch(server, root, prototype):
    slots = {person["id"]: index for index, person in enumerate(read_frozen_data(prototype)["people"])}
    dim = server.config.embedding_dim
    vectors = []
    for index, (_, candidates) in enumerate(A7_FACES):
        vector = np.zeros(dim)
        for key, cosine in candidates:
            vector[slots[key]] = cosine
        vector[dim - 1 - index] = np.sqrt(max(1 - sum(cosine * cosine for _, cosine in candidates), 0))
        vectors.append(tuple(float(value) for value in vector))
    tiles = []
    for image, _ in A7_FACES:
        if image is None:
            tiles.append(np.full((A7_STRIP, A7_STRIP, 3), 12, np.uint8))
            continue
        source = cv2.imread(str(prototype / "assets" / "img" / image))
        height, width = source.shape[:2]
        side = min(height, width)
        top, left = (height - side) // 2, (width - side) // 2
        tiles.append(cv2.resize(source[top:top + side, left:left + side], (A7_STRIP, A7_STRIP)))
    path = root / "issue122-faces.png"
    cv2.imwrite(str(path), np.hstack(tiles))
    server.engine.detector.detect = lambda *_: [
        DetectedFace(box=FaceBox(x=index * A7_STRIP, y=0, width=A7_STRIP, height=A7_STRIP, confidence=1.0), quality_score=1.0, crop_path=None)
        for index in range(len(A7_FACES))]
    server.engine.embedder.encode = lambda _path, face: vectors[face.box.x // A7_STRIP]
    return path


def _a7_face(app, number):
    face = app.locator("[data-review-face]").nth(number - 1)
    if face.get_attribute("aria-pressed") != "true":
        face.click()
    app.wait_for_timeout(500)


def _r4_face(reference, photo, face):
    _best_effort(reference, lambda: reference.locator(f'.fthumb[title^="Photo {photo}, face {face}"]').first.click())


def corrections_review(capture, reference, app, root, prototype, server):
    """A3 and A7: Review photos states with similarity bands, decisions and the end of a batch."""
    path = _a7_batch(server, root, prototype)
    nav(reference, app, "Review photos")
    app.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(path))
    button(app, "Confirm Event grouping").click()
    region = app.get_by_role("region", name="Event details")
    expect(region).to_be_visible()
    _best_effort(reference, lambda: reference.get_by_text("Dock 7 camera export").first.click())
    capture.record("A3 · Confirmed grouping opens Event details directly, with no empty queue", chapter=True)
    _event_details(app, region, "Loading bay check", "Loading bay north")
    expect(app.get_by_role("heading", name="Face 1 of 6")).to_be_visible()
    for number, r4_target, title in (
        (1, (3, 2), "A7 · Strong similarity: four bars, guidance and the r4 decision stack with key hints"),
        (2, (1, 3), "A7 · Two candidates: Other possibilities with their own bands"),
        (3, (2, 2), "A7 · Moderate similarity: check carefully, often a different person"),
        (4, (4, 1), "A7 · Below the suggestion threshold: nobody on file looks similar"),
        (5, None, "A7 · No candidate at all: create a person or look through People"),
        (6, (1, 2), "A7 · Low-quality face: weak similarity and the small-or-blurred note"),
    ):
        _a7_face(app, number)
        if r4_target:
            _r4_face(reference, *r4_target)
        capture.record(title, seconds=5, chapter=number == 1, screenshot=f"a7-state-{number}")
    _a7_face(app, 1)
    _r4_face(reference, 3, 2)
    button(app, "Compare photos").click()
    _best_effort(reference, lambda: button(reference, "Compare photos").first.click())
    capture.record("A7 · Compare photos with shared zoom")
    app.keyboard.press("Escape")
    _close_reference(reference)
    button(app, "Browse People").click()
    expect(app.get_by_role("dialog", name="Browse People")).to_be_visible()
    _best_effort(reference, lambda: button(reference, text("Someone else")).first.click())
    capture.record("A7 · Browse People: suggestions first, each with its band", screenshot="a7-browse")
    app.get_by_role("dialog").get_by_role("button", name=re.compile("^Inspect ")).first.click()
    _best_effort(reference, lambda: button(reference, text("View photos")).first.click())
    capture.record("A7 · Inspect a person: tags, sightings and similarity before choosing")
    app.keyboard.press("Escape")
    app.wait_for_timeout(200)
    app.keyboard.press("Escape")
    _close_reference(reference)
    button(app, "Create new person").click()
    _best_effort(reference, lambda: button(reference, text("New person")).first.click())
    capture.record("A7 · New person sheet with r4's name hint")
    button(app.get_by_role("dialog", name="New person"), "Cancel").click()
    _close_reference(reference)
    button(app, text("Yes, this is")).click()
    _best_effort(reference, lambda: button(reference, text("Yes, this is")).first.click())
    sighting = app.locator("form.review-sighting-inline")
    expect(sighting).to_be_visible()
    note = sighting.get_by_label("Sighting note (optional)")
    note.fill("Waiting by the loading bay door with @Ada")
    _best_effort(reference, lambda: reference.locator("textarea").first.fill("Waiting by the loading bay door with @Ada"))
    app.wait_for_timeout(300)
    sighting.get_by_role("listbox", name="People to mention").get_by_role("option").first.click()
    _best_effort(reference, lambda: reference.locator(".msug .cand").first.click())
    capture.record("A11 · Yes records the decision inline: You chose, Change, Sighting note with a chosen mention, Next face",
                   chapter=True, seconds=5, screenshot="a11-inline-sighting")
    button(sighting, "Next face").click()
    expect(app.get_by_role("heading", name="Face 2 of 6")).to_be_visible()
    capture.record("A7 · After Next face the next face in photo order opens", chapter=True)
    _a7_face(app, 1)
    expect(app.get_by_text("You chose: Man in grey hood, Car Park East")).to_be_visible()
    _r4_face(reference, 3, 2)
    capture.record("A7 · A decided face: You chose, Change, the saved Sighting Note and Next face", seconds=5,
                   screenshot="a7-decided")
    button(app, "Next face").click()
    expect(app.get_by_role("heading", name="Face 2 of 6")).to_be_visible()
    button(app, text("Yes, this is")).click()
    button(app.locator("form.review-sighting-inline"), "Next face").click()
    expect(app.get_by_role("heading", name="Face 3 of 6")).to_be_visible()
    button(app, text("Yes, this is")).click()
    button(app.locator("form.review-sighting-inline"), "Next face").click()
    expect(app.get_by_role("heading", name="Face 4 of 6")).to_be_visible()
    button(app, "Skip for now").click()
    expect(app.get_by_role("heading", name="Face 5 of 6")).to_be_visible()
    _a7_face(app, 4)
    expect(app.get_by_text("Left for later", exact=True).first).to_be_visible()
    _r4_face(reference, 1, 2)
    capture.record("A7 · A skipped face is left for later and can be decided now", screenshot="a7-deferred")
    button(app, "Decide now").click()
    expect(app.get_by_role("heading", name="Face 4 of 6")).to_be_visible()
    capture.record("A7 · Decide now reopens that face")
    for number in (4, 5, 6):
        expect(app.get_by_role("heading", name=f"Face {number} of 6")).to_be_visible()
        button(app, "Discard 1 selected face").click()
        app.get_by_role("dialog", name="Discard 1 selected face?").get_by_role("button", name=re.compile("^Discard")).click()
    expect(app.get_by_role("heading", name="Every face has a decision")).to_be_visible()
    _best_effort(reference, lambda: reference.get_by_text("Every face has a decision").first.wait_for(timeout=500))
    capture.record("A3 · Every face has a decision: decided faces and Continue to Relations, not an empty queue",
                   seconds=5, chapter=True, screenshot="a3-every-face-decided")
    app.reload()
    expect(app.get_by_role("heading", name="Every face has a decision")).to_be_visible()
    capture.record("A3 · After a reload the same step returns; no Review Queue screen appears")
    button(app, "Batches").click()
    expect(app.get_by_role("heading", name="Recently finished")).to_be_visible()
    nav(reference, app, "Review photos")
    capture.record("A3 · Batches returns to the Review photos landing with Continue and Discard", screenshot="a3-landing")


def corrections_library(capture, reference, app, root, prototype, server):
    """A1, A2, A4, A5 and A6: profile, graph, forms and World views."""
    nav(reference, app, "People")
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill("Karim")
    reference.get_by_role("textbox", name="Search people").fill("Karim")
    for page in (reference, app):
        page.get_by_text("Karim Haddad", exact=True).first.click()
    expect(app.get_by_role("heading", name="Karim Haddad", exact=True, level=2)).to_be_visible()
    capture.record("A2 · Recent sightings quote this person's own Sighting Note", seconds=5, chapter=True,
                   screenshot="a2-recent-sightings")
    _app_more(app, "Open Person Graph")
    _best_effort(reference, lambda: _reference_more(reference, "Open connections graph"))
    app.wait_for_timeout(1500)
    capture.record("A1 · Connections graph: circular portraits, weighted edges, full-width canvas", seconds=5,
                   chapter=True, screenshot="a1-graph")
    app.get_by_role("complementary", name="Connection details").get_by_role("button", name=re.compile("^Leyla Demir")).click()
    _best_effort(reference, lambda: reference.locator(".conn").filter(has_text="Leyla Demir").first.click())
    capture.record("A1 · A connection: both portraits, evidence count and the records behind it", seconds=5,
                   screenshot="a1-connection")
    app.locator(".pg-bar label", has_text="Stronger only").click()
    _best_effort(reference, lambda: button(reference, "Stronger only").click())
    capture.record("A1 · Stronger only keeps the same camera and inspector")
    button(app, "Zoom in").click()
    button(app, "Zoom in").click()
    capture.record("A1 · Zoom in")
    button(app, "Fit graph").click()
    capture.record("A1 · Fit returns the whole graph to view")

    nav(reference, app, "People")
    button(app, "Add person").click()
    app.get_by_role("menuitem", name="Add without photo").click()
    _best_effort(reference, lambda: reference.evaluate("SF.addNoPhoto && SF.addNoPhoto()"))
    capture.record("B1 · Add a person without a photo: r4 Who / Where they were seen, Name before Rank, Somebody N placeholder", chapter=True,
                   screenshot="b1-no-photo")
    button(app.get_by_role("dialog", name="Add a person without a photo"), "Add person").click()
    capture.record("A4 · With errors the paired fields still line up", screenshot="a4-no-photo-errors")
    app.keyboard.press("Escape")
    _close_reference(reference)

    nav(reference, app, "World")
    button(reference, "Connections").click()
    app.locator("label.mantine-SegmentedControl-label", has_text="Connections").click()
    reference.get_by_role("tab", name=re.compile("^Clusters")).click()
    app.locator(".world-collection-bar label", has_text="Clusters").click()
    _best_effort(reference, lambda: reference.get_by_role("button", name=re.compile("Open cluster", re.I)).first.click())
    app.locator(".world-cluster-row").first.click()
    expect(app.locator(".world-cluster-member-row").first).to_be_visible()
    capture.record("A5 · Cluster Inspector: metric cards, collapsed explanation, tabs with counts, compact rows",
                   seconds=5, chapter=True, screenshot="a5-cluster")
    app.get_by_text("Why this cluster exists").click()
    _best_effort(reference, lambda: reference.locator(".xwhy summary").first.click())
    capture.record("A5 · Why this cluster exists, in plain words; activity counts Event appearances", seconds=5,
                   screenshot="a5-cluster-why")
    app.get_by_role("tablist", name="Cluster collection").get_by_role("tab", name=re.compile("^Relationships")).click()
    _best_effort(reference, lambda: reference.locator(".xtabs button", has_text="Relationships").first.click())
    capture.record("A5 · Cluster relationships")
    app.keyboard.press("Escape")
    _close_reference(reference)
    reference.get_by_role("tab", name=re.compile("^Relationships")).click()
    app.locator(".world-collection-bar label", has_text="Relationships").click()
    _best_effort(reference, lambda: reference.locator(".conn[role=button]").first.click())
    app.locator(".world-relationship-row").first.click()
    proof = app.get_by_role("region", name="World supporting proof")
    proof.get_by_role("button", name=re.compile("Seen together")).first.click()
    _best_effort(reference, lambda: reference.locator(".xrows button").filter(has_text=re.compile("Seen together|Co-observed", re.I)).first.click())
    button(proof, "View supporting media").click()
    proof.locator(".world-evidence-media-card").first.click()
    expect(app.locator(".world-media-modal").get_by_text("Supports", exact=True)).to_be_visible()
    _best_effort(reference, lambda: reference.locator(".xrows button").first.click())
    capture.record("A6 · Supporting photograph: date, place and the evidence sentence; no record identifiers",
                   seconds=5, chapter=True, screenshot="a6-photo")
    app.keyboard.press("Escape")
    _close_reference(reference)


def corrections_models(capture, reference, app, root, prototype, server):
    """A8: real ONNX model admission, failure and retry, activation, status and replacement."""
    models = Path(os.environ["SENTRIFACE_QA_MODELS"])
    detector, recognizer = models / os.environ.get("SENTRIFACE_QA_DETECTOR", "det_500m.onnx"), models / os.environ.get("SENTRIFACE_QA_RECOGNIZER", "w600k_r50.onnx")
    damaged = root / "damaged" / "detector.onnx"
    damaged.parent.mkdir()
    damaged.write_bytes(detector.read_bytes()[:400_000])
    unsupported = root / "notes.onnx"
    unsupported.write_text("meeting notes, not a model\n", encoding="utf-8")

    def choose(title, path):
        with app.expect_file_chooser() as chooser:
            app.get_by_role("button", name=re.compile(f"(Choose file…|Choose a different file) for {title}$")).click()
        with app.expect_response(lambda reply: "/api/models/upload" in reply.url, timeout=600000):
            chooser.value.set_files(str(path))

    _field(app, "Account name").fill("smoke-owner")
    _field(app, "Password").fill(PASSWORD)
    _field(app, "Confirm password").fill(PASSWORD)
    button(app, "Create account").click()
    expect(app.get_by_role("heading", name="Set up face recognition")).to_be_visible()
    reference.evaluate("SF.setGate('models')")
    capture.record("A8 · Missing models: the setup gate with r4's steps", chapter=True, screenshot="a8-missing")
    button(app, text("Non-commercial research")).click()
    _best_effort(reference, lambda: button(reference, text("Personal or research")).click())
    choose("Face finder file", detector)
    choose("Face matching file", unsupported)
    _best_effort(reference, lambda: (reference.locator(".r").filter(has_text="Face finder file").get_by_role("button").click(),
                                     button(reference, "Prototype: simulate a wrong file").click(),
                                     reference.locator(".r").filter(has_text="Face matching file").get_by_role("button").click()))
    capture.record("A8 · A file that is not a supported pair is named plainly", screenshot="a8-unsupported")
    choose("Face finder file", damaged)
    choose("Face matching file", recognizer)
    app.get_by_label(re.compile("^I confirm that I am allowed")).check()
    with app.expect_response(lambda reply: reply.url.endswith("/api/models/install"), timeout=600000):
        button(app, "Prepare setup").click()
    expect(app.get_by_text("One of the files is not a usable model file", exact=False)).to_be_visible()
    _best_effort(reference, lambda: button(reference, "Prototype: use a valid pair").click())
    capture.record("A8 · A12 · A damaged file fails the real ONNX check: a plain message from a stable code, no runtime text or paths",
                   seconds=5, chapter=True, screenshot="a8-failed-check")
    app.reload()
    expect(app.get_by_text("Model files were copied earlier", exact=False)).to_be_visible()
    capture.record("A8 · A12 · After a reload the copied pair is offered as a structured candidate to check again",
                   screenshot="a12-candidate")
    button(app, "Choose different files").click()
    button(app, text("Non-commercial research")).click()
    choose("Face finder file", detector)
    choose("Face matching file", recognizer)
    if not app.get_by_label(re.compile("^I confirm that I am allowed")).is_checked():
        app.get_by_label(re.compile("^I confirm that I am allowed")).check()
    capture.record("A8 · Retry with the authorized local files", screenshot="a8-retry")
    with app.expect_response(lambda reply: reply.url.endswith("/api/models/install"), timeout=600000):
        button(app, "Prepare setup").click()
    dialog = app.get_by_role("dialog", name="Activate this model?")
    expect(dialog).to_be_visible()
    capture.record("A8 · Every check passed; activation needs confirmation", screenshot="a8-confirm")
    with app.expect_response(lambda reply: reply.url.endswith("/api/models/activation/execute"), timeout=600000):
        button(dialog, "Activate model").click()
    expect(app.get_by_role("heading", name="Set up a safety copy")).to_be_visible()
    assert server.model_ready
    reference.evaluate("SF.setGate('backupgate')")
    capture.record("A8 · Activated: setup continues to the safety copy", chapter=True)
    _field(app, "I understand that my data may not be recoverable without a safety copy.").check()
    button(app, "Skip for now").click()
    expect(app.get_by_role("navigation", name="Main navigation")).to_be_visible()
    _clear_toasts(app)
    reference.goto(reference.url.split("#")[0])
    _settings(app, "System details")
    _best_effort(reference, lambda: (reference.locator("button.nav-item").filter(has_text=text("Settings")).first.click(),
                                     button(reference.get_by_role("navigation", name="Settings sections"), "System details").click()))
    app.get_by_role("heading", name="Face recognition").scroll_into_view_if_needed()
    capture.record("A8 · System details: recognition is ready, with the installed files", seconds=5,
                   screenshot="a8-status")
    button(app, "Show install screen").click()
    button(app, text("Non-commercial research")).click()
    choose("Face finder file", detector)
    choose("Face matching file", recognizer)
    app.get_by_label("Organization or owner (optional)").fill("Replacement check")
    app.get_by_label(re.compile("^I confirm that I am allowed")).check()
    capture.record("A8 · Replace model files: the same verified screen; current files stay active", chapter=True,
                   screenshot="a8-replace")
    with app.expect_response(lambda reply: reply.url.endswith("/api/models/install"), timeout=600000):
        button(app, "Prepare setup").click()
    with app.expect_response(lambda reply: reply.url.endswith("/api/models/activation/execute"), timeout=600000):
        button(app.get_by_role("dialog", name="Activate this model?"), "Activate model").click()
    expect(app.get_by_text("Yes, the previous pair is kept")).to_be_visible()
    _clear_toasts(app)
    app.get_by_text("Yes, the previous pair is kept").scroll_into_view_if_needed()
    capture.record("A8 · Replaced: the earlier pair is kept", screenshot="a8-replaced")
    use = button(app.get_by_role("region", name="Face recognition"), "Use previous model files…")
    use.scroll_into_view_if_needed()
    use.click()
    rollback = app.get_by_role("dialog", name="Use the previous model files?")
    expect(rollback).to_be_visible(timeout=600000)
    capture.record("A13 · Use previous model files…: the r4 caution confirmation; current files stay active until it succeeds",
                   seconds=5, chapter=True, screenshot="a13-confirm")
    with app.expect_response(lambda reply: reply.url.endswith("/api/models/rollback/execute"), timeout=600000) as executed:
        button(rollback, "Use previous files").click()
    assert executed.value.ok and executed.value.json()["result"]["committed"]
    expect(rollback).to_be_hidden()
    expect(app.get_by_text("Recognition is ready")).to_be_visible()
    _clear_toasts(app)
    capture.record("A13 · The previous pair is active again and the replaced pair is kept", screenshot="a13-done")
    _tab(app, "Check a photo")
    nav(reference, app, "Check a photo")
    with app.expect_response(lambda reply: "/api/recognize" in reply.url, timeout=600000):
        app.locator("input[type=file]").first.set_input_files(str(prototype / "assets" / "img" / "n3.jpg"))
    expect(app.get_by_role("heading", name="Face 1 of 2")).to_be_visible()
    capture.record("A8 · The real detector finds both faces in an r4 photograph", seconds=5, chapter=True,
                   screenshot="a8-real-detection")


def corrections_compact(capture, reference, app, root, prototype, server):
    """A9 and compact checks of A1-A8 surfaces at 390 px."""
    path = _a7_batch(server, root, prototype)
    for page in (reference, app):
        page.set_viewport_size({"width": 390, "height": 844})
    nav(reference, app, "Review photos")
    app.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(path))
    button(app, "Confirm Event grouping").click()
    _event_details(app, app.get_by_role("region", name="Event details"), "Loading bay check", "Loading bay north")
    expect(app.get_by_role("heading", name="Face 1 of 6")).to_be_visible()
    capture.record("A9 · 390 px Review photos: the bar wraps instead of cutting its buttons", chapter=True,
                   screenshot="a9-review-compact")
    nav(reference, app, "People")
    capture.record("A9 · 390 px People toolbar fits; Find keeps its icon and shortcut", screenshot="a9-people-compact")
    _settings(app, "User accounts")
    _best_effort(reference, lambda: (reference.locator("button.nav-item").filter(has_text=text("Settings")).first.click(),
                                     button(reference.get_by_role("navigation", name="Settings sections"), "User accounts").click()))
    assert app.evaluate("document.scrollingElement.scrollWidth") <= 391
    capture.record("A9 · 390 px User accounts: the table scrolls inside its card; the page does not",
                   screenshot="a9-accounts-compact")
    nav(reference, app, "People")
    app.get_by_role("button", name="Add person").click()
    app.get_by_role("menuitem", name="Add without photo").click()
    capture.record("A4 · 390 px the no-photo form stacks into one column")
    app.keyboard.press("Escape")
    nav(reference, app, "World")
    button(reference, "Connections").click()
    app.locator("label.mantine-SegmentedControl-label", has_text="Connections").click()
    app.locator(".world-collection-bar label", has_text="Clusters").click()
    app.locator(".world-cluster-row").first.click()
    expect(app.locator(".world-cluster-member-row").first).to_be_visible()
    capture.record("A5 · 390 px cluster Inspector", chapter=True)
    app.keyboard.press("Escape")
    for page in (reference, app):
        page.set_viewport_size(VIEWPORT)
    nav(reference, app, "People")
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill("Karim")
    app.get_by_text("Karim Haddad", exact=True).first.click()
    _app_more(app, "Open Person Graph")
    expect(app.get_by_text("Connections graph", exact=True)).to_be_visible()
    capture.record("A9 · From the Connections graph ...", seconds=2, chapter=True)
    nav(reference, app, "People")
    expect(app.get_by_role("heading", name="All people")).to_be_visible()
    capture.record("A9 · ... People in the sidebar returns to the list, as in r4", screenshot="a9-people-from-graph")


def _variant(path, name):
    """A copy with different bytes, so a second flow does not reuse the first flow's retained photo."""
    image = cv2.imread(str(path))
    image[0, 0] = (image[0, 0].astype(int) + 7) % 256
    target = path.with_name(name)
    if not cv2.imwrite(str(target), image):
        raise OSError(f"Could not write {name}")
    return target


def _viewports(reference, app, size):
    for page in (reference, app):
        page.set_viewport_size(size)
    app.wait_for_timeout(400)


def _open_inspect_sheet(reference, app):
    button(app, "Browse People").click()
    dialog = app.get_by_role("dialog", name="Browse People")
    expect(dialog).to_be_visible()
    _best_effort(reference, lambda: button(reference, text("Someone else")).first.click())
    inspect = dialog.get_by_role("button", name=re.compile("^Inspect ")).first
    inspect.click()
    _best_effort(reference, lambda: button(reference, text("View photos")).first.click())
    return inspect


def _r4_open_batch(reference):
    _best_effort(reference, lambda: reference.get_by_text("Dock 7 camera export").first.click())


def _r4_check_faces(reference):
    """r4 Check a photo: choose its sample photo, save it as an Event and continue to the faces."""
    _best_effort(reference, lambda: button(reference, "Choose a photo…").click())
    _best_effort(reference, lambda: button(reference, text("Save as an Event")).click())

    def event():
        reference.get_by_label("What was happening?").first.fill("Gate check")
        place = reference.get_by_label("Place").first
        place.fill("Barrier Lane 3")
        place.press("Enter")
        button(reference, "Continue to decisions").click()
    _best_effort(reference, event)


def _r4_settings(reference, section):
    _best_effort(reference, lambda: (reference.locator("button.nav-item").filter(has_text=text("Settings")).first.click(),
                                     button(reference.get_by_role("navigation", name="Settings sections"), section).click()))


def _new_person_without_name(app, rank):
    form = app.get_by_role("dialog", name="New person")
    expect(form).to_be_visible()
    _field(form, "Rank").fill(rank)
    country = _field(form, "Country")
    country.click()
    country.press_sequentially("India")
    app.get_by_role("option", name="India", exact=True).click()
    _field(form, "Tag").click()
    app.get_by_role("option").first.click()
    return form


def _cluster_drawer(reference, app):
    nav(reference, app, "World")
    button(reference, "Connections").click()
    app.locator("label.mantine-SegmentedControl-label", has_text="Connections").click()
    reference.get_by_role("tab", name=re.compile("^Clusters")).click()
    app.locator(".world-collection-bar label", has_text="Clusters").click()
    _best_effort(reference, lambda: reference.get_by_role("button", name=re.compile("Open cluster", re.I)).first.click())
    app.locator(".world-cluster-row").first.click()
    # The proof drawer is a region in wide windows and a dialog in compact ones; scope to the page.
    tabs = app.get_by_role("tablist", name="Cluster collection")
    expect(tabs).to_be_visible()
    return app, tabs


def _cluster_tab(reference, tabs, label, r4_label):
    tabs.get_by_role("tab", name=re.compile("^" + re.escape(label))).click()
    _best_effort(reference, lambda: reference.locator(".xtabs button", has_text=r4_label).first.click())


def followup_123(capture, reference, app, root, prototype, server):
    """Issue #123 A10, A11, B1, A14 and B2 on the current candidate (A12 and A13 are in corrections-models)."""
    path = _a7_batch(server, root, prototype)
    # Check a photo ranks against the in-memory index; include the seeded reference vectors.
    server.engine._rebuild_index()

    # A10: the shared comparison sheet at the normal, short and compact sizes.
    nav(reference, app, "Review photos")
    _r4_open_batch(reference)
    app.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(path))
    button(app, "Confirm Event grouping").click()
    _event_details(app, app.get_by_role("region", name="Event details"), "Loading bay check", "Loading bay north")
    expect(app.get_by_role("heading", name="Face 1 of 6")).to_be_visible()
    _a7_face(app, 1)
    _r4_face(reference, 3, 2)
    inspect = _open_inspect_sheet(reference, app)
    sheet = app.get_by_role("dialog").filter(has=app.get_by_role("button", name="Choose this Person"))
    expect(sheet).to_be_visible()
    capture.record("A10 · Comparison sheet at 1440 × 900: 4:5 face, fixed photo stage, facts, actions on the right",
                   seconds=6, chapter=True, screenshot="a10-1440x900")
    _viewports(reference, app, {"width": 1280, "height": 640})
    capture.record("A10 · Short window 1280 × 640: smaller photo stage; faces uncropped and actions reachable",
                   seconds=5, screenshot="a10-1280x640")
    _viewports(reference, app, {"width": 390, "height": 844})
    capture.record("A10 · Compact 390 × 844: one column; names readable and actions reachable", seconds=5,
                   screenshot="a10-390x844")
    _viewports(reference, app, VIEWPORT)
    app.keyboard.press("Escape")
    expect(inspect).to_be_focused()
    capture.record("A10 · Escape closes the sheet and returns focus to the Inspect button")
    app.keyboard.press("Escape")
    _close_reference(reference)

    # A11 in Check a photo, then B1 for a new person in the same review.
    check = _variant(path, "issue123-check.png")
    nav(reference, app, "Check a photo")
    _check_photo(app, check, occasion="Gate check", location="Barrier Lane 3")
    expect(app.get_by_role("heading", name="Face 1 of 6")).to_be_visible()
    _r4_check_faces(reference)
    button(app, text("Yes, this is")).click()
    _best_effort(reference, lambda: button(reference, text("Yes, this is")).first.click())
    sighting = app.locator("form.review-sighting-inline")
    expect(sighting).to_be_visible()
    note = sighting.get_by_label("Sighting note (optional)")
    note.fill("Waiting at the barrier with @Ada")
    app.wait_for_timeout(300)
    sighting.get_by_role("listbox", name="People to mention").get_by_role("option").first.click()
    capture.record("A11 · Check a photo: Yes shows the decision inline with Change, Sighting note and a chosen mention",
                   seconds=6, chapter=True, screenshot="a11-check-photo-inline")
    app.reload()
    sighting = app.locator("form.review-sighting-inline")
    expect(sighting.get_by_label("Sighting note (optional)")).to_have_value(re.compile("^Waiting at the barrier with @"))
    capture.record("A11 · After a reload the inline note and mention are still there; nothing is staged yet")
    button(sighting, "Next face").click()
    expect(app.get_by_role("heading", name="Face 2 of 6")).to_be_visible()
    capture.record("A11 · Next face stages the sighting and opens the next face; nothing is saved until Complete")
    # Check a photo keeps a skipped face selected, so open the face without a suggestion directly.
    _a7_face(app, 5)
    expect(app.get_by_role("heading", name="Face 5 of 6")).to_be_visible()
    button(app, text("Create new person")).click()
    _best_effort(reference, lambda: (reference.locator('.fthumb[title^="Photo 1, face 3"]').first.click(),
                                     button(reference, text("New person")).first.click()))
    form = _new_person_without_name(app, "Driver")
    expect(_field(form, "Name")).to_have_attribute("placeholder", re.compile(r"^Somebody \d+$"))
    capture.record("B1 · New person: the Name placeholder proposes the next Somebody N; leave blank to use it",
                   seconds=5, chapter=True, screenshot="b1-new-person-placeholder")
    _close_reference(reference)
    form.get_by_role("button", name="Confirm", exact=True).click()
    confirm = app.get_by_role("dialog", name="Save with a temporary name?")
    expect(confirm).to_be_visible()
    proposed = re.search(r"saved as (Somebody \d+)\.", confirm.inner_text()).group(1)
    capture.record(f"B1 · Save with a temporary name? names {proposed}; Edit name or Use temporary name",
                   seconds=6, screenshot="b1-confirm-review")
    button(confirm, "Use temporary name").click()
    expect(app.get_by_role("heading", name="Face 5 of 6")).to_have_count(0)
    _a7_face(app, 5)
    decided = app.get_by_role("status").filter(has_text=f"You chose: new person, {proposed}")
    expect(decided).to_be_visible()
    capture.record(f"B1 · Staged as {proposed}; no Person exists until the review is completed")
    decided.get_by_role("button", name="Change this face decision").click()
    editor = app.get_by_role("dialog", name="Edit face decision")
    expect(_field(editor, "Name")).to_have_value(proposed)
    _field(editor, "Rank").fill("Night driver")
    capture.record(f"B1 · Editing the staged person keeps {proposed}; no second number is taken", screenshot="b1-edit-keeps")
    button(editor, "Save face decision").click()
    expect(editor).to_be_hidden()
    expect(app.get_by_role("dialog", name="Save with a temporary name?")).to_have_count(0)

    # B1: the r4 no-photo form and its confirmation.
    nav(reference, app, "People")
    button(app, "Add person").click()
    app.get_by_role("menuitem", name="Add without photo").click()
    _best_effort(reference, lambda: reference.evaluate("SF.addNoPhoto && SF.addNoPhoto()"))
    dialog = app.get_by_role("dialog", name="Add a person without a photo")
    _field(dialog, "Rank").fill("Courier")
    country = _field(dialog, "Country")
    country.click()
    country.press_sequentially("India")
    app.get_by_role("option", name="India", exact=True).click()
    _field(dialog, "Event or occasion").fill("Gate visit")
    _field(dialog, "Place seen").fill("Pune Gate")
    capture.record("B1 · Add a person without a photo: Who, then Where they were seen; Name blank", chapter=True,
                   seconds=5, screenshot="b1-no-photo-form")
    button(dialog, "Add person").click()
    confirm = app.get_by_role("dialog", name="Save with a temporary name?")
    expect(confirm).to_be_visible()
    capture.record("B1 · The same confirmation before the no-photo person is saved", screenshot="b1-confirm-no-photo")
    with app.expect_response(lambda reply: reply.url.endswith("/api/person-create")) as created:
        button(confirm, "Use temporary name").click()
    assert created.value.ok
    saved = created.value.request.post_data_json["name"]
    expect(dialog).to_be_hidden()
    _close_reference(reference)
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill(saved)
    expect(app.get_by_text(saved, exact=True).first).to_be_visible()
    capture.record(f"B1 · Saved as {saved}; the name can be updated later and the number is never reused")
    app.get_by_placeholder("Search name, ID, role, country or Labels").fill("")

    # A14: cluster Evidence and Event contributions.
    drawer, tabs = _cluster_drawer(reference, app)
    _cluster_tab(reference, tabs, "Evidence", "Evidence")
    expect(drawer.locator(".world-cluster-evidence-row").first).to_be_visible()
    capture.record("A14 · Cluster Evidence: newest first, plain findings, total equals the evidence basis",
                   seconds=6, chapter=True, screenshot="a14-evidence")
    drawer.locator(".world-cluster-evidence-row").first.click()
    expect(drawer.get_by_role("navigation", name="Proof breadcrumb")).to_contain_text("Evidence")
    _best_effort(reference, lambda: reference.locator(".xrows button").first.click())
    capture.record("A14 · An evidence row opens its proof")
    button(drawer, "Back to Cluster").click()
    _close_reference(reference)
    _best_effort(reference, lambda: reference.get_by_role("button", name=re.compile("Open cluster", re.I)).first.click())
    _cluster_tab(reference, tabs, "Event contributions", "Event contributions")
    expect(drawer.locator(".world-cluster-event-row").first).to_be_visible()
    capture.record("A14 · Event contributions: each co-observed Event once, newest first, with participants",
                   seconds=6, screenshot="a14-event-contributions")
    first_event = drawer.locator(".world-cluster-event-row").first.inner_text().split("\n")[0]
    drawer.locator(".world-cluster-event-row").first.click()
    expect(app.get_by_role("main", name="Events").get_by_role("heading", name=first_event)).to_be_visible()
    capture.record("A14 · An Event row opens the saved Event with a way back to World (recorded deviation)")
    button(app, "Back to World").click()
    expect(tabs.get_by_role("tab", name=re.compile("^Event contributions"))).to_have_attribute("aria-selected", "true")
    capture.record("A14 · Back to World returns to the same cluster tab")
    app.keyboard.press("Escape")
    _close_reference(reference)

    # B2: the diagnostic package from About & support.
    _settings(app, "About & support")
    _r4_settings(reference, "About & support")
    capture.record("B2 · About & support: Diagnostic report with Copy report and Save support file…", chapter=True,
                   seconds=5, screenshot="b2-about-support")
    with app.expect_download(timeout=120000) as download:
        button(app, "Save support file…").click()
    archive = root / "support.zip"
    download.value.save_as(archive)
    size = archive.stat().st_size
    assert size < 100_000_000
    import zipfile
    with zipfile.ZipFile(archive) as package:
        names = package.namelist()
        html = package.read("START-HERE.html").decode()
    capture.record(f"B2 · Saved {download.value.suggested_filename}: {size:,} bytes, strictly under 100,000,000",
                   screenshot="b2-saved")
    (root / "b2-files.json").write_text(json.dumps({"bytes": size, "files": names}, indent=2), encoding="utf-8")
    copyfile(root / "b2-files.json", capture.output / "b2-package-files.json")
    app.set_content(html)
    capture.record("B2 · START-HERE opens offline: each area Passed, Failed, Not run, Unavailable or Partial",
                   seconds=6, screenshot="b2-start-here")
    app.mouse.wheel(0, 900)
    capture.record("B2 · Newest records first, grouped Today, Yesterday and Earlier, with limits and omissions",
                   seconds=6, screenshot="b2-start-here-timeline")


def followup_123_compact(capture, reference, app, root, prototype, server):
    """Issue #123 changed layouts in the dark appearance at 390 × 844."""
    path = _a7_batch(server, root, prototype)
    button(app, "Switch to dark mode").click()
    _best_effort(reference, lambda: button(reference, "Switch to dark appearance").click())
    _viewports(reference, app, {"width": 390, "height": 844})
    nav(reference, app, "Review photos")
    _r4_open_batch(reference)
    app.locator("input[type=file][multiple]:not([webkitdirectory])").set_input_files(str(path))
    button(app, "Confirm Event grouping").click()
    _event_details(app, app.get_by_role("region", name="Event details"), "Loading bay check", "Loading bay north")
    expect(app.get_by_role("heading", name="Face 1 of 6")).to_be_visible()
    _a7_face(app, 1)
    _r4_face(reference, 3, 2)
    _open_inspect_sheet(reference, app)
    capture.record("A10 · Dark 390 × 844 comparison sheet", chapter=True, seconds=5, screenshot="a10-dark-390")
    app.keyboard.press("Escape")
    app.wait_for_timeout(200)
    app.keyboard.press("Escape")
    _close_reference(reference)
    button(app, text("Yes, this is")).click()
    _best_effort(reference, lambda: button(reference, text("Yes, this is")).first.click())
    sighting = app.locator("form.review-sighting-inline")
    sighting.get_by_label("Sighting note (optional)").fill("By the loading bay door")
    capture.record("A11 · Dark 390 × 844 inline sighting", chapter=True, seconds=5, screenshot="a11-dark-390")
    button(sighting, "Next face").click()
    for number in (2, 3, 4):
        expect(app.get_by_role("heading", name=f"Face {number} of 6")).to_be_visible()
        button(app, "Skip for now").click()
    expect(app.get_by_role("heading", name="Face 5 of 6")).to_be_visible()
    button(app, "Create new person").click()
    form = _new_person_without_name(app, "Driver")
    capture.record("B1 · Dark 390 × 844 New person with the Somebody N placeholder", chapter=True, screenshot="b1-dark-390-form")
    form.get_by_role("button", name="Confirm", exact=True).click()
    expect(app.get_by_role("dialog", name="Save with a temporary name?")).to_be_visible()
    capture.record("B1 · Dark 390 × 844 temporary-name confirmation", screenshot="b1-dark-390-confirm")
    button(app.get_by_role("dialog", name="Save with a temporary name?"), "Edit name").click()
    app.keyboard.press("Escape")
    nav(reference, app, "People")
    button(app, "Add person").click()
    app.get_by_role("menuitem", name="Add without photo").click()
    _best_effort(reference, lambda: reference.evaluate("SF.addNoPhoto && SF.addNoPhoto()"))
    capture.record("B1 · Dark 390 × 844 no-photo form stacks into one column", screenshot="b1-dark-390-no-photo")
    app.keyboard.press("Escape")
    _close_reference(reference)
    drawer, tabs = _cluster_drawer(reference, app)
    _cluster_tab(reference, tabs, "Evidence", "Evidence")
    expect(drawer.locator(".world-cluster-evidence-row").first).to_be_visible()
    capture.record("A14 · Dark 390 × 844 cluster Evidence", chapter=True, screenshot="a14-dark-390-evidence")
    _cluster_tab(reference, tabs, "Event contributions", "Event contributions")
    expect(drawer.locator(".world-cluster-event-row").first).to_be_visible()
    capture.record("A14 · Dark 390 × 844 Event contributions", screenshot="a14-dark-390-events")
    app.keyboard.press("Escape")
    _close_reference(reference)
    _settings(app, "About & support")
    _r4_settings(reference, "About & support")
    capture.record("B2 · Dark 390 × 844 About & support", chapter=True, screenshot="b2-dark-390")
    _viewports(reference, app, VIEWPORT)


GROUPS = {
    "followup-123": followup_123, "followup-123-compact": followup_123_compact,
    "corrections-review": corrections_review, "corrections-library": corrections_library,
    "corrections-models": corrections_models, "corrections-compact": corrections_compact,
    "finishing": finishing,
    "world": world, "people": people, "intake-events": finish_ingest, "shell-recovery": recovery,
    "photo-authority": photo_authority, "authorization": authorization, "error-recovery": error_recovery,
    "system-settings": system_settings, "first-run-drive": first_run_drive, "collection-pages": collection_pages,
    "collection-audit": collection_audit, "settings-roles": settings_roles, "management": management,
    "account-settings": account_settings, "review-edges": review_edges,
    "admission-edges": admission_edges, "check-edges": check_edges, "model-gate": model_gate,
    "grouped-face": grouped_face,
}


def detect_check_fixture(detector, image_path):
    width, height = _image_size(image_path, detector.storage_key)
    # The named 720-by-360 synthetic photo has three staged detections.
    count = 3 if width == 720 and height in (240, 360) else 1
    box_width = width // count
    return [DetectedFace(FaceBox(index * box_width, 0, box_width, height, 1), 1)
            for index in range(count)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("--prototype", required=True, type=Path, help="Path to the immutable r4 prototype")
    parser.add_argument("--reference-url", default="http://127.0.0.1:4173/")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--dwell", type=float, default=1, help="Multiplier for operator reading time")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="sentriface-m8-record-") as temporary:
        root = Path(temporary)
        server = create_server(port=0, data_dir=root / "data", runtime="onnx" if args.group in {"model-gate", "corrections-models"} else "dev")
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            people_seeded, events_seeded = seed_frozen_fixture(server, root, args.prototype)
            print(f"Seeded {len(people_seeded)} People and {len(events_seeded)} Events", flush=True)
            if args.group == "collection-pages":
                seed_page_boundaries(server.engine.store)
            if args.group == "intake-events":
                detector = server.engine.detector
                detector.detect = MethodType(detect_check_fixture, detector)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.environ.get("SENTRIFACE_QA_CHROMIUM"))
                capture_path = root / "streams"
                contexts = [browser.new_context(viewport=VIEWPORT, record_video_dir=capture_path,
                                                 record_video_size=VIEWPORT) for _ in range(2)]
                for context in contexts:
                    context.grant_permissions(["clipboard-read", "clipboard-write"])
                reference, app = [context.new_page() for context in contexts]
                capture = Capture(reference, app, root, args.output, args.group, args.dwell)
                streams = [page.video.path() for page in (reference, app)]
                for page in (reference, app):
                    page.set_default_timeout(10000)
                    page.add_init_script(CURSOR_SCRIPT)
                reference.goto(args.reference_url)
                app.goto(f"http://127.0.0.1:{server.server_port}/")
                completed = False
                try:
                    if args.group == "shell-recovery":
                        reference.evaluate("SF.setGate('first')")
                        expect(app.get_by_role("heading", name="Create the owner account for this computer")).to_be_visible()
                        capture.record("First-run owner account gate", chapter=True, screenshot="paired-first-run")
                        reference.evaluate("SF.setGate('backupgate')")
                    if args.group == "shell-recovery":
                        app.get_by_role("textbox", name="Account name").fill("smoke-owner")
                        app.get_by_role("textbox", name="Password", exact=True).fill(PASSWORD)
                        app.get_by_role("textbox", name="Confirm password", exact=True).fill(PASSWORD)
                        button(app, "Create account").click()
                        risk = re.compile("I understand that my data may not be recoverable")
                        for page in (reference, app):
                            page.get_by_role("checkbox", name=risk).check()
                        capture.record("First-run skip requires visible acknowledgment", screenshot="paired-safety-copy-skip")
                        for page in (reference, app):
                            button(page, "Skip for now").click()
                    elif args.group not in {"first-run-drive", "model-gate", "corrections-models"}:
                        _sign_up(app)
                    _clear_toasts(app)
                    flow = GROUPS[args.group]
                    if args.group.startswith(("corrections-", "followup-")) or args.group in {"finishing", "error-recovery", "first-run-drive", "collection-pages", "collection-audit", "review-edges", "admission-edges", "check-edges", "model-gate", "grouped-face"}:
                        flow(capture, reference, app, root, args.prototype, server)
                    else:
                        flow(capture, reference, app, root, args.prototype)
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
