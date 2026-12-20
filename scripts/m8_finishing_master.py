"""Join the paired finishing recordings into one chaptered master video and write its indexes.

Inputs are the per-group MP4 and chapter JSON files from scripts/m8_record_acceptance.py. The
groups are encoded identically, so the master is a lossless concatenation with global chapters.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

from scripts.m8_pass1_review_index import COVERAGE, cells, escape, timestamp

FFMPEG = os.environ.get("SENTRIFACE_FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("SENTRIFACE_FFPROBE", "ffprobe")

# Master order: first run and shell, Settings and admission, intake, library, World, edge cases.
SECTIONS = (
    ("shell-recovery", "First run, Find, backup and restore"),
    ("first-run-drive", "Safety Copy first run"),
    ("system-settings", "Settings tour, notifications and lock"),
    ("account-settings", "User accounts"),
    ("authorization", "Windows, sign-in and Viewer scope"),
    ("settings-roles", "Role-scoped Settings"),
    ("admission-edges", "Password change and expired session"),
    ("error-recovery", "Find retry, encrypted import and licensing"),
    ("model-gate", "Model setup gate"),
    ("intake-events", "Check a photo, Review photos and Events"),
    ("grouped-face", "Grouped face review"),
    ("review-edges", "Regroup recovery and relations"),
    ("check-edges", "Find to Event and Check a photo edges"),
    ("people", "People library and profile lifecycle"),
    ("photo-authority", "Photos and Reference photos"),
    ("management", "Add, merge, Event corrections and backup deletion"),
    ("collection-pages", "Paging: People, Events and Sightings"),
    ("collection-audit", "Paging: Activity log and World"),
    ("world", "World Explore and Connections"),
    ("finishing", "Finishing: SS states and unique dialogs"),
)

# Each operator finding maps to the chapters that show its final state (group, chapter title prefix).
SS_CHAPTERS = {
    "SS01": (("finishing", "SS01 · Event People"), ("finishing", "SS01 · Profile header"), ("finishing", "SS01 · Profile Connections"), ("world", "Cluster members")),
    "SS02": (("check-edges", "Low-quality admission"), ("check-edges", "Proof-only decision")),
    "SS03": (("finishing", "SS03"), ("system-settings", "Settings: Activity log"), ("collection-audit", "Activity log: current")),
    "SS04": (("finishing", "SS04"),),
    "SS05": (("system-settings", "Settings: Backups"), ("finishing", "SS05"), ("shell-recovery", "Create a restorable")),
    "SS06": (("error-recovery", "Activation required"), ("error-recovery", "A malformed")),
    "SS07": (("shell-recovery", "First-run owner"), ("first-run-drive", "Create the first")),
    "SS08": (("first-run-drive", "No mount"), ("first-run-drive", "Refresh, select"), ("first-run-drive", "Save revalidates"), ("shell-recovery", "Safety Copy drive picker")),
    "SS09": (("first-run-drive", "Saving creates"),),
    "SS10": (("system-settings", "Settings: System details"), ("first-run-drive", "Safety Copy Settings")),
    "SS11": (("intake-events", "SS11"), ("grouped-face", "Grouped review"), ("intake-events", "Individual results")),
    "SS12": (("finishing", "SS12"),),
    "SS13": (("intake-events", "Batch grouping: starting"), ("intake-events", "Batch grouping: manually")),
    "SS14": (("management", "Merge preview"), ("management", "Merge commits")),
    "SS15": (("management", "Event relation correction"), ("review-edges", "Review Relations: explicit")),
    "SS16": (("management", "Delete the backup"),),
    "SS17": (("people", "Person profile: History"), ("photo-authority", "Person profile with records: History")),
    "SS18": (("people", "Archive confirmation"),),
    "SS19": (("photo-authority", "Reference Only and recognition"),),
    "SS20": (("photo-authority", "Reference intake"),),
    "SS21": (("photo-authority", "Review the prepared"),),
    "SS22": (("photo-authority", "Reference Only becomes"), ("photo-authority", "Retire suspends"), ("photo-authority", "Restore the reference")),
    "SS23": (("finishing", "SS12"),),
    "SS24": (("intake-events", "SS24"), ("review-edges", "Regroup cancellation")),
    "SS25": (("finishing", "SS12"),),
    "SS26": (("intake-events", "Enter shared Event details"), ("intake-events", "Event corrections start")),
    "SS27": (("account-settings", "Create account"), ("finishing", "SS27"), ("system-settings", "Settings: User accounts")),
    "SS28": (("system-settings", "Settings: Backups"), ("shell-recovery", "Create a restorable")),
    "SS29": (("shell-recovery", "Restore begins"),),
    "SS30": (("shell-recovery", "Incorrect confirmation"), ("shell-recovery", "Both stages")),
    "SS31": (("authorization", "Viewer Settings"), ("settings-roles", "Operator Settings"), ("finishing", "SS27")),
    "SS32": (("error-recovery", "Valid test-only"),),
    "SS33": (("system-settings", "Settings: System details"),),
    "SS34": (("system-settings", "Settings: About"),),
    "SS35": (("world", "Connections: Clusters"), ("world", "Cluster members")),
}


def duration(path: Path) -> float:
    output = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                            check=True, capture_output=True, text=True).stdout
    return float(output.strip())


def ledger(state: Path) -> dict[str, str]:
    rows = {}
    for line in state.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| SS\d\d \|", line):
            values = cells(line)
            rows[values[0]] = values[2]
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--state", type=Path, default=Path("docs/historical/FINISHING-EXECUTION-STATE.md"))
    parser.add_argument("--inventory", type=Path, default=Path("qa-evidence/m8/operation-register.md"))
    parser.add_argument("--name", default="SentriFace-Edge-Finishing-Master.mp4")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    chapters, playlist, offset = [], [], 0.0
    for group, section in SECTIONS:
        video = args.recordings / f"{group}.mp4"
        items = json.loads((args.recordings / f"{group}-chapters.json").read_text(encoding="utf-8"))
        length = duration(video)
        playlist.append(f"file '{video.resolve()}'")
        for index, item in enumerate(items):
            start = offset + (0 if index == 0 else item["seconds"])
            chapters.append({"start": start, "group": group, "section": section, "title": item["title"]})
        offset += length
    total = offset

    metadata = [";FFMETADATA1", "title=SentriFace Edge finishing: frozen r4 (left) and running application (right)"]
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

    def at(group: str, prefix: str):
        return next((c for c in chapters if c["group"] == group and c["title"].startswith(prefix)), None)

    lines = ["# Master comparison chapters", "",
             f"`{args.name}` · {timestamp(total)} · frozen r4 on the left, the running application on the right.", "",
             "| Time | Section | Interaction or state |", "| --- | --- | --- |"]
    lines += [f"| {timestamp(c['start'])} | {escape(c['section'])} | {escape(c['title'])} |" for c in chapters]
    (args.output / "MASTER-CHAPTERS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    frames = args.output / "ss-final-pairs"
    frames.mkdir(exist_ok=True)
    dispositions = ledger(args.state)
    ss = ["# SS01–SS35 final dispositions", "",
          "The owner's 35 screenshots were not available (the handoff ZIP returned HTTP 404), so each row follows the written finding, frozen r4 and the reproduced product state. Each paired PNG is taken from the master video 2.5 seconds after the first listed chapter starts.", "",
          "| ID | Disposition (implementation) | Master video | Paired final PNG |", "| --- | --- | --- | --- |"]
    for ss_id, targets in SS_CHAPTERS.items():
        hits = [at(group, prefix) for group, prefix in targets]
        missing = [f"{group}:{prefix}" for (group, prefix), hit in zip(targets, hits) if hit is None]
        if missing:
            raise SystemExit(f"{ss_id}: no chapter for {missing}")
        png = frames / f"{ss_id}.png"
        subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{hits[0]['start'] + 2.5:.2f}",
                        "-i", str(master), "-frames:v", "1", str(png)], check=True)
        times = "<br>".join(f"{timestamp(hit['start'])} {escape(hit['title'])}" for hit in hits)
        ss.append(f"| {ss_id} | {escape(dispositions.get(ss_id, ''))} | {times} | `ss-final-pairs/{ss_id}.png` |")
    (args.output / "SS-DISPOSITIONS.md").write_text("\n".join(ss) + "\n", encoding="utf-8")

    actual = {}
    for chapter in chapters:
        for prefix, operation_ids in COVERAGE.get(chapter["group"], ()):
            title = chapter["title"]
            if title.startswith(prefix) or (chapter["group"] == "settings-roles" and prefix in title):
                candidate = title.split()[0]
                role = candidate if candidate in {"Viewer", "Operator", "Custodian", "Technician"} else "Administrator"
                actual.setdefault(operation_ids, []).append((timestamp(chapter["start"]), role, title))
    coverage = ["# Operation coverage in the master video", "",
                "Rows come from the reconstructed 92-group operation register. A chapter establishes the displayed action and state only; a row can contain variants verified by tests instead.", "",
                "| ID | Operation | Master video | Prior verification or qualification boundary |", "| --- | --- | --- | --- |"]
    for line in args.inventory.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| [A-Z]+\d+ \|", line):
            continue
        operation_id, operation, _, prior = cells(line)
        hits = [hit for ids, entries in actual.items() if operation_id in ids.split() for hit in entries]
        shown = "<br>".join(f"{when} ({role}) — {escape(title)}" for when, role, title in hits)
        coverage.append(f"| {operation_id} | {operation} | {shown or 'No chapter mapped'} | {prior} |")
    (args.output / "OPERATION-COVERAGE.md").write_text("\n".join(coverage) + "\n", encoding="utf-8")
    (args.output / "master-chapters.json").write_text(json.dumps(chapters, indent=2) + "\n", encoding="utf-8")
    for leftover in work.iterdir():
        leftover.unlink()
    work.rmdir()
    print(f"{master} {timestamp(total)} {len(chapters)} chapters")


if __name__ == "__main__":
    main()
