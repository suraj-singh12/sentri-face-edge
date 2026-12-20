from pathlib import Path
from playwright.sync_api import sync_playwright
import base64
import os
import shutil
from zipfile import ZipFile

root = Path(__file__).resolve().parent
for dirname in ["sheets", "before", "comparisons"]:
    (root / dirname).mkdir(exist_ok=True)
before = root.parent / "issue-202" / "after"
pairs = {
    "setup": ("edge-selected", "Separate file roles", "One selection with a count"),
    "confirm": ("edge-confirm", "Role summary and deadline", "Permanent choice and recovery"),
    "ready": ("flex-available", "Repeated readiness and file details", "One status with administrator actions"),
    "replacement": ("flex-replacement", "Separate selection rows", "Combined selection and licence"),
    "rollback": ("flex-switch", "Previous file details and deadline", "Switch back or cancel"),
    "missing": ("edge-repair", "General recovery guidance", "Original-file repair in protected Edge"),
    "unexpected": ("edge-help", "Help after an error", "Help before selecting files"),
}
groups = {
    "setup": ("Set up face recognition", [
        ("edge-setup","Choose both files"), ("edge-selected","Confirm permitted use"),
        ("edge-checking","Automatic checks"), ("edge-confirm","Confirm the permanent choice"),
        ("edge-activating","Start recognition"), ("edge-safety","Ready and on to Safety Copy")]),
    "editions": ("System details", [("edge-ready","Edge · Protected library with research restriction"),
                                   ("flex-available","Edge Flex · Administrator with a compatible previous pair")]),
    "switch": ("Edge Flex · Use previous files", [
        ("flex-available","Start in Settings"), ("flex-eligibility","Check eligibility"),
        ("flex-switch","Confirm or cancel"), ("flex-applying","Apply"),
        ("flex-success","Verified success"), ("flex-returned","Back in Settings")]),
    "help": ("Help and recovery", [
        ("edge-help","Find the two files"), ("edge-cancel","Cancel with the selection saved"),
        ("edge-repair","Missing original files"), ("edge-repair-refused","Different content refused"),
        ("edge-repair-confirm","Confirm the original files"), ("edge-repaired","Ready after repair")]),
    "selection": ("Choosing files · Narrow layouts", [
        ("edge-narrow","Start"), ("flex-incomplete","Add the other file"), ("edge-duplicate","Same file twice"),
        ("flex-ambiguous","Ambiguous pair"), ("edge-incompatible","Incompatible pair"), ("flex-advanced","Optional settings")]),
    "exceptions": ("Edge Flex · When switching stops", [
        ("flex-ready","No earlier pair"), ("flex-cancel-switch","Cancelled"),
        ("flex-expired","Check expired"), ("flex-failed","Switch failed"),
        ("flex-uncertain","Outcome unknown"), ("flex-switch-dark","Check again and confirm")]),
    "licensing": ("Usage and licence", [
        ("edge-supplier","Supplier licence"), ("flex-permissive","Permissive licence"),
        ("edge-compact","Research · 1024 px"), ("flex-compact","Business use · 1024 px")]),
}
def data(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()

def sheet(page, path, title, items, width=720, height=500, columns=2):
    page.set_viewport_size({"width": 80 + columns * width + 24 * (columns - 1), "height": 200})
    html = """<style>
        body { margin:40px; background:white; color:black; font:400 14px/20px Inter,Arial,sans-serif }
        h1 { font:500 20px/24px Inter,Arial,sans-serif; margin:0 0 24px }
        main { display:grid; gap:24px }
        img { display:block; margin-top:12px; object-fit:contain; border:1px solid rgba(0,0,0,.12) }
        </style>"""
    html += f'<h1>SentriFace · {title}</h1><main style="grid-template-columns:repeat({columns},{width}px)">'
    for source, label in items:
        html += f'<div>{label}<img width="{width-2}" height="{height-2}" src="{data(source)}"></div>'
    page.set_content(html + "</main>")
    page.screenshot(path=path, full_page=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("SENTRIFACE_QA_CHROMIUM"))
    page = browser.new_page()
    for name, (new, old_label, label) in pairs.items():
        old = root / "before" / (name + ".png")
        shutil.copyfile(before / old.name, old)
        sheet(page, root / "comparisons" / old.name, name.capitalize(),
              [(old, "Before · " + old_label), (root / "after" / (new + ".png"), "After · " + label)], 1442, 1002)
    for name, (title, items) in groups.items():
        options = (392, 902, 3) if name == "selection" else (1442, 1002, 2) if name == "editions" else ()
        sheet(page, root / "sheets" / (name + ".png"), title,
              [(root / "after" / (image + ".png"), label) for image, label in items], *options)
    browser.close()

with ZipFile(root / "SentriFace-207.zip", "w") as archive:
    for path in sorted(root.glob("*/*.png")):
        archive.write(path, path.relative_to(root))
with ZipFile(root / "SentriFace-207.zip") as archive:
    assert archive.testzip() is None
    for name in archive.namelist():
        assert (root / name).read_bytes() == archive.read(name)
    print(len(archive.namelist()), "verified PNGs")
