"""Join every paired recording of the current candidate into one chaptered whole-application video.

Inputs are the per-group MP4 and chapter JSON files from scripts/m8_record_acceptance.py, all
recorded on the same candidate. Order: the whole-application tour (the finishing sections), the
Issue #122 correction groups, then the Issue #123 follow-up groups. The groups are encoded
identically, so the master is a lossless concatenation with global chapters.

Indexes written beside the video:
- CHAPTERS.md / master-chapters.json: every chapter with its global time.
- OPERATION-COVERAGE.md: the reconstructed 92-group operation register mapped to chapters.
- REQUIREMENTS.md: each #123 requirement mapped to its chapters, with a paired frame.
- SS-DISPOSITIONS.md and A1-A9.md: the earlier findings mapped to their current chapters.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from scripts.issue122_corrections_master import ITEMS as A_ITEMS
from scripts.issue122_corrections_master import SECTIONS as CORRECTION_SECTIONS
from scripts.m8_finishing_master import FFMPEG, SS_CHAPTERS, duration
from scripts.m8_finishing_master import SECTIONS as TOUR_SECTIONS
from scripts.m8_pass1_review_index import COVERAGE, cells, escape, timestamp

FOLLOWUP_SECTIONS = (
    ("followup-123", "Issue #123: comparison sheet, inline sightings, temporary names, cluster tabs, diagnostics"),
    ("followup-123-compact", "Issue #123: dark appearance at 390 × 844"),
)
SECTIONS = TOUR_SECTIONS + CORRECTION_SECTIONS + FOLLOWUP_SECTIONS

# Issue #123 requirement -> chapters that show it (group, text the title contains).
REQUIREMENTS = (
    ("Recovery integration (#115 in M8)", (
        ("shell-recovery", "Create a restorable"), ("shell-recovery", "Restore begins"), ("shell-recovery", "Successful restore"),
        ("shell-recovery", "Safety Copy drive picker"), ("first-run-drive", "Saving creates"), ("first-run-drive", "Safety Copy Settings"),
    )),
    ("A10 Comparison sheet", (("followup-123", "A10 ·"), ("followup-123-compact", "A10 ·"), ("corrections-review", "Inspect a person"))),
    ("A11 Inline existing-person sighting", (("corrections-review", "A11 ·"), ("followup-123", "A11 ·"), ("followup-123-compact", "A11 ·"))),
    ("A12 Safe model errors", (("corrections-models", "A12 ·"),)),
    ("A13 Use previous model files", (("corrections-models", "A13 ·"),)),
    ("A14 Cluster Evidence and Event contributions", (("followup-123", "A14 ·"), ("followup-123-compact", "A14 ·"))),
    ("B1 Temporary names and the no-photo form", (("followup-123", "B1 ·"), ("corrections-library", "B1 ·"), ("followup-123-compact", "B1 ·"))),
    ("B2 Diagnostic package", (("followup-123", "B2 ·"), ("followup-123-compact", "B2 ·"))),
)


def frame(master: Path, seconds: float, target: Path) -> None:
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{seconds:.2f}",
                    "-i", str(master), "-frames:v", "1", str(target)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--inventory", type=Path, default=Path("qa-evidence/m8/operation-register.md"))
    parser.add_argument("--name", default="SentriFace-Edge-Issue-123-Whole-Application.mp4")
    parser.add_argument("--revision", required=True, help="Candidate commit the recordings were made on")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    chapters, playlist, offset = [], [], 0.0
    for group, section in SECTIONS:
        video = args.recordings / f"{group}.mp4"
        items = json.loads((args.recordings / f"{group}-chapters.json").read_text(encoding="utf-8"))
        playlist.append(f"file '{video.resolve()}'")
        for index, item in enumerate(items):
            chapters.append({"start": round(offset + (0 if index == 0 else item["seconds"]), 1), "group": group,
                             "section": section, "title": item["title"]})
        offset += duration(video)
    total = offset

    metadata = [";FFMETADATA1", f"title=SentriFace Edge {args.revision[:7]}: frozen r4 (left) and running application (right)"]
    for chapter, following in zip(chapters, chapters[1:] + [{"start": total}], strict=True):
        title = f"{chapter['section']} — {chapter['title']}".replace("=", "\\=").replace(";", "\\;").replace("#", "\\#")
        metadata += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(chapter['start'] * 1000)}",
                     f"END={int(following['start'] * 1000) - 1}", f"title={title}"]
    work = args.output / ".master-work"
    work.mkdir(exist_ok=True)
    (work / "list.ffconcat").write_text("ffconcat version 1.0\n" + "\n".join(playlist) + "\n", encoding="utf-8")
    (work / "chapters.ffmetadata").write_text("\n".join(metadata) + "\n", encoding="utf-8")
    master = args.output / args.name
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(work / "list.ffconcat"), "-i", str(work / "chapters.ffmetadata"),
                    "-map", "0:v", "-map_metadata", "1", "-map_chapters", "1", "-c", "copy",
                    "-movflags", "+faststart", str(master)], check=True)
    for leftover in work.iterdir():
        leftover.unlink()
    work.rmdir()

    def find(group: str, needle: str):
        return [c for c in chapters if c["group"] == group and (c["title"].startswith(needle) or needle in c["title"])]

    header = f"`{args.name}` · {timestamp(total)} · {len(chapters)} chapters · recorded on `{args.revision}` · frozen r4 on the left, the running application on the right."
    lines = ["# Whole-application comparison chapters", "", header, "",
             "| Time | Section | Interaction or state |", "| --- | --- | --- |"]
    lines += [f"| {timestamp(c['start'])} | {escape(c['section'])} | {escape(c['title'])} |" for c in chapters]
    (args.output / "CHAPTERS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (args.output / "master-chapters.json").write_text(json.dumps(chapters, indent=2) + "\n", encoding="utf-8")

    frames = args.output / "paired-frames"
    frames.mkdir(exist_ok=True)
    rows = ["# Issue #123 requirements in the video", "", header, "",
            "Each paired PNG is taken from the video 2.5 seconds after the requirement's first chapter starts.", "",
            "| Requirement | Chapters | Paired PNG |", "| --- | --- | --- |"]
    for requirement, targets in REQUIREMENTS:
        hits = [hit for group, needle in targets for hit in find(group, needle)]
        if not hits:
            raise SystemExit(f"{requirement}: no chapter")
        slug = re.sub(r"[^a-z0-9]+", "-", requirement.lower()).strip("-")[:40]
        frame(master, hits[0]["start"] + 2.5, frames / f"{slug}.png")
        times = "<br>".join(f"{timestamp(hit['start'])} {escape(hit['title'])}" for hit in hits)
        rows.append(f"| {escape(requirement)} | {times} | `paired-frames/{slug}.png` |")
    (args.output / "REQUIREMENTS.md").write_text("\n".join(rows) + "\n", encoding="utf-8")

    ss = ["# SS01–SS35 in the current video", "", header, "", "| ID | Chapters | Paired PNG |", "| --- | --- | --- |"]
    for ss_id, targets in SS_CHAPTERS.items():
        hits = [next(iter(find(group, prefix)), None) for group, prefix in targets]
        missing = [f"{group}:{prefix}" for (group, prefix), hit in zip(targets, hits, strict=True) if hit is None]
        if missing:
            raise SystemExit(f"{ss_id}: no chapter for {missing}")
        frame(master, hits[0]["start"] + 2.5, frames / f"{ss_id}.png")
        ss.append(f"| {ss_id} | " + "<br>".join(f"{timestamp(h['start'])} {escape(h['title'])}" for h in hits) + f" | `paired-frames/{ss_id}.png` |")
    (args.output / "SS-DISPOSITIONS.md").write_text("\n".join(ss) + "\n", encoding="utf-8")

    items = ["# A1–A9 in the current video", "", header, "", "| Item | Chapters | Paired PNG |", "| --- | --- | --- |"]
    for item in A_ITEMS:
        hits = [c for c in chapters if c["group"].startswith("corrections-") and c["title"].startswith(f"{item} ")]
        if not hits:
            raise SystemExit(f"{item}: no chapter")
        frame(master, hits[0]["start"] + 2.5, frames / f"{item}.png")
        items.append(f"| {item} | " + "<br>".join(f"{timestamp(h['start'])} {escape(h['title'])}" for h in hits) + f" | `paired-frames/{item}.png` |")
    (args.output / "A1-A9.md").write_text("\n".join(items) + "\n", encoding="utf-8")

    actual = {}
    for chapter in chapters:
        for prefix, operation_ids in COVERAGE.get(chapter["group"], ()):
            title = chapter["title"]
            if title.startswith(prefix) or (chapter["group"] == "settings-roles" and prefix in title):
                candidate = title.split()[0]
                role = candidate if candidate in {"Viewer", "Operator", "Custodian", "Technician"} else "Administrator"
                actual.setdefault(operation_ids, []).append((timestamp(chapter["start"]), role, title))
    coverage = ["# Operation coverage in the whole-application video", "", header, "",
                "Rows come from the reconstructed 92-group operation register; the original 152-operation register was unavailable and is not claimed. A chapter establishes the displayed action and state only; a row can contain variants verified by tests instead.", "",
                "| ID | Operation | Video | Prior verification or qualification boundary |", "| --- | --- | --- | --- |"]
    unmapped = 0
    for line in args.inventory.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| [A-Z]+\d+ \|", line):
            continue
        operation_id, operation, _, prior = cells(line)
        hits = [hit for ids, entries in actual.items() if operation_id in ids.split() for hit in entries]
        unmapped += not hits
        shown = "<br>".join(f"{when} ({role}) — {escape(title)}" for when, role, title in hits)
        coverage.append(f"| {operation_id} | {operation} | {shown or 'No chapter mapped'} | {prior} |")
    (args.output / "OPERATION-COVERAGE.md").write_text("\n".join(coverage) + "\n", encoding="utf-8")
    print(f"{master} {timestamp(total)} {len(chapters)} chapters; {unmapped} register rows without a chapter")


if __name__ == "__main__":
    main()
