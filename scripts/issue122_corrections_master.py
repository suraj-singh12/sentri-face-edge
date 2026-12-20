"""Join the Issue #122 correction recordings into one chaptered video and write its indexes.

Inputs are the corrections-* MP4 and chapter JSON files from scripts/m8_record_acceptance.py. Every
chapter title starts with its item (A1-A9). The video is a lossless concatenation with global
chapters; the ledger index links each item to its chapters and to a paired frame from the video.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from scripts.m8_finishing_master import FFMPEG, duration
from scripts.m8_pass1_review_index import cells, escape, timestamp

SECTIONS = (
    ("corrections-review", "Review photos: empty queue removed and Faces states (A3, A7)"),
    ("corrections-library", "Profile, graph, forms and World (A1, A2, A4, A5, A6)"),
    ("corrections-models", "Real ONNX model admission (A8)"),
    ("corrections-compact", "Compact and previously unseen states (A4, A5, A9)"),
)
ITEMS = ("A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9")


def ledger(state: Path) -> dict[str, tuple[str, str]]:
    rows = {}
    for line in state.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\| (A\d) ([^|]+)\|", line)
        if match:
            values = cells(line)
            rows[match.group(1)] = (match.group(2).strip(), values[-1])
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--state", type=Path, default=Path("docs/historical/FINAL-CORRECTIONS-STATE.md"))
    parser.add_argument("--name", default="SentriFace-Edge-Final-Corrections.mp4")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    chapters, playlist, offset = [], [], 0.0
    for group, section in SECTIONS:
        video = args.recordings / f"{group}.mp4"
        items = json.loads((args.recordings / f"{group}-chapters.json").read_text(encoding="utf-8"))
        playlist.append(f"file '{video.resolve()}'")
        for index, item in enumerate(items):
            chapters.append({"start": offset + (0 if index == 0 else item["seconds"]), "group": group,
                             "section": section, "title": item["title"]})
        offset += duration(video)
    total = offset

    metadata = [";FFMETADATA1", "title=SentriFace Edge Issue #122: frozen r4 (left) and running application (right)"]
    for chapter, following in zip(chapters, chapters[1:] + [{"start": total}], strict=True):
        title = chapter["title"].replace("=", "\\=").replace(";", "\\;").replace("#", "\\#")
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

    lines = ["# Issue #122 correction chapters", "",
             f"`{args.name}` · {timestamp(total)} · frozen r4 on the left, the running application on the right.", "",
             "| Time | Section | Interaction or state |", "| --- | --- | --- |"]
    lines += [f"| {timestamp(c['start'])} | {escape(c['section'])} | {escape(c['title'])} |" for c in chapters]
    (args.output / "CORRECTIONS-CHAPTERS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    frames = args.output / "item-final-pairs"
    frames.mkdir(exist_ok=True)
    rows = ledger(args.state)
    index = ["# A1–A9 final dispositions", "",
             "Each row links the ledger item to its chapters. The paired PNG is taken from the video 2.5 seconds after the item's first chapter starts.", "",
             "| Item | Ledger status | Chapters | Paired final PNG |", "| --- | --- | --- | --- |"]
    for item in ITEMS:
        hits = [c for c in chapters if c["title"].startswith(f"{item} ")]
        if not hits:
            raise SystemExit(f"{item}: no chapter")
        png = frames / f"{item}.png"
        subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{hits[0]['start'] + 2.5:.2f}",
                        "-i", str(master), "-frames:v", "1", str(png)], check=True)
        name, status = rows.get(item, ("", ""))
        times = "<br>".join(f"{timestamp(hit['start'])} {escape(hit['title'])}" for hit in hits)
        index.append(f"| {item} {escape(name)} | {escape(status)} | {times} | `item-final-pairs/{item}.png` |")
    (args.output / "ITEM-DISPOSITIONS.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    (args.output / "corrections-chapters.json").write_text(json.dumps(chapters, indent=2) + "\n", encoding="utf-8")
    for leftover in work.iterdir():
        leftover.unlink()
    work.rmdir()
    print(f"{master} {timestamp(total)} {len(chapters)} chapters")


if __name__ == "__main__":
    main()
