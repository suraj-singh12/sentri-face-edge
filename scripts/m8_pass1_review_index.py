"""Create the review index from completed Pass 1 comparison chapters."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# Individual chapters establish the named interaction only. An inventory row can
# also include variants that the chapter does not exercise.
COVERAGE = {
    "shell-recovery": (
        ("Global Find", "FI01"), ("Find results for Halima", "FI02"), ("Find results for Dock 7", "FI04"),
        ("Create a restorable", "SH05 SE05"), ("Restore begins", "SE07"),
        ("Incorrect confirmation", "SE07"), ("Both stages", "SE07"),
        ("Successful restore", "SE08"), ("Safety Copy drive picker", "SE10"),
        ("First-run owner", "GA01"), ("First-run skip", "GA02"),
    ),
    "system-settings": (
        ("Settings:", "SH01 SE01"), ("Settings: Activity", "SE02"), ("Settings: Integrity", "SE03"),
        ("Toolbar notification", "SH02 SH08"), ("Dismiss one advisory", "SH03"),
        ("Change password dialog", "SH04 GA06"), ("Lock from General", "GA07"),
        ("Reauthentication", "GA07"), ("Create account", "SE04"),
        ("Manage account", "SE04"), ("Disabled account", "SE04 GA05"),
    ),
    "account-settings": (
        ("Create account", "SE04"), ("Manage account", "SE04"), ("Disabled account", "SE04 GA05"),
    ),
    "first-run-drive": (
        ("Create the first", "GA01"), ("Safety Copy first-run", "GA02"),
        ("No mount", "SE10"), ("Refresh, select", "SE10"),
        ("Save revalidates", "SE11"), ("Saving creates", "GA02 SE10 SE12"),
        ("Safety Copy Settings", "SE10"),
    ),
    "authorization": (
        ("A real second", "GA04"), ("Use this window", "GA04"), ("Administrator account", "SE04"),
        ("Sign-in gate", "SH04 GA03"), ("Administrator-set password", "GA03"),
        ("Viewer can check", "CH09"), ("Viewer Settings", "SE04"),
        ("Viewer lock", "GA07"),
    ),
    "error-recovery": (
        ("Find keeps", "SH06 FI01"), ("Encrypted import", "SE06"),
        ("The correct passphrase", "SE06"), ("Export encrypted", "SE05"),
        ("Delete the", "SE09"), ("Activation required", "SE13"), ("A malformed", "SE13"),
        ("Valid test-only", "SE13"), ("Expired subscription", "SE13"),
    ),
    "intake-events": (
        ("Check a photo", "CH01"), ("Preview recognition", "CH02"),
        ("Detection and sorting", "CH03"), ("Enter shared", "CH10 RV03"),
        ("Individual results", "CH02"), ("One accepted", "CH02 CH05 RV07"),
        ("Complete Review", "CH10 RV06"), ("Batch grouping: one", "RV01 RV02"),
        ("Batch grouping: manually", "RV02"), ("Batch grouping: starting", "RV01 RV02"),
        ("Confirm grouping", "RV06"), ("Event details", "EV01 EV02"), ("Event corrections", "EV03"),
        ("Attach Media", "EV05"), ("Attachment cancellation", "EV06"),
    ),
    "people": (
        ("People library", "PE01 PE02 PE03"), ("Person Overview", "CH04 PP01"),
        ("Person profile: Photos", "PP02"), ("Person profile: Sightings", "PP03"),
        ("Person profile: Connections", "PP04"), ("Person profile: History", "PP05"),
        ("Archive confirmation", "PE05 PP10"), ("Archived Person", "PP10"),
        ("Restore the archived", "PP10"), ("Confirmation explains", "PP11"),
        ("Bin keeps", "PP11"), ("Recover the eligible", "PP11"),
    ),
    "photo-authority": (
        ("Inspect a Person", "PP02"), ("Person profile with records: Overview", "PP01 PP06"),
        ("Person profile with records: Sightings", "PP03 CH06"),
        ("Person profile with records: Connections", "PP04"),
        ("Person profile with records: History", "PP05"),
        ("Person profile with records: Photos", "PP02"),
        ("Reference Only", "PP08"), ("Reference intake", "PP08"),
        ("Review the prepared", "PP08"), ("Retire suspends", "PP08"),
        ("Restore the reference", "PP08"), ("Select a representative", "PP07"),
        ("Move Photo", "PP09"),
    ),
    "world": (
        ("Explore and", "WO01"), ("Connections overview", "WO03 WO04"), ("Connections:", "WO04"),
        ("Cluster members", "WO05"), ("Relationship inspector", "WO06 WO07"),
        ("Open an authorized", "WO10 WO11"), ("Return to the originating", "WO10"),
        ("Individual evidence", "WO08"), ("Supporting photographs", "WO09"),
        ("Open the actual", "WO09"), ("Source and evidence identifiers", "WO09 WO11"),
        ("Dark appearance", "SH07"), ("Compact Connections", "SH07"),
        ("Explore camera", "WO02"), ("Fit restores", "WO02"),
    ),
    "collection-pages": (
        ("People: reveal", "PE01"), ("Events:", "EV01"), ("Person Sightings:", "PP03"),
    ),
    "collection-audit": (("Activity log:", "SE02"), ("World:", "WO04")),
    "settings-roles": (("Settings sections", "SE04"),),
    "grouped-face": (("Grouped review", "RV04"), ("Direct selection", "RV04")),
    "review-edges": (("Regroup", "RV06 RV08"), ("Review Relations", "RV05")),
    "admission-edges": (
        ("Change password", "SH04 GA06"), ("Password change", "GA06"), ("Expired session", "GA05 GA07"),
    ),
    "check-edges": (
        ("Find opens", "FI03"), ("Find destination", "FI05"),
        ("Check a photo refuses", "CH08"), ("No-face", "CH08"),
        ("Low-quality admission", "CH07"), ("Proof-only decision", "CH07"),
    ),
    "model-gate": (("Missing ONNX", "GA08"), ("Model licensing", "SE14")),
    "management": (
        ("Add Person", "PE04"), ("New Person", "PE04"),
        ("Merge preview", "PP12"), ("Merge commits", "PP12"),
        ("Participant correction", "EV04"), ("Event relation correction", "EV04"),
        ("Correction history", "EV03 EV04"), ("Delete the backup", "SE09"),
        ("The authorized", "SE09"),
    ),
}


def timestamp(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes:02}:{seconds:02}"


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip("|\n").split("|")]


def escape(value: str) -> str:
    return value.replace("|", r"\|")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--inventory", type=Path, default=Path("qa-evidence/m8/operation-register.md"))
    args = parser.parse_args()
    chapters = ["# Comparison chapters", "", "Frozen r4 is on the left. The running application is on the right.", ""]
    actual = {}
    for chapter_file in sorted(args.recordings.glob("*-chapters.json")):
        stem = chapter_file.name.removesuffix("-chapters.json")
        video = f"{stem}.mp4"
        if stem.endswith("-partial") or not (args.recordings / video).is_file():
            continue
        chapters.extend((f"## {video}", "", "| Time | Interaction or state |", "| --- | --- |"))
        for item in json.loads(chapter_file.read_text(encoding="utf-8")):
            at, interaction = timestamp(item["seconds"]), item["title"]
            chapters.append(f"| {at} | {escape(interaction)} |")
            for prefix, operation_ids in COVERAGE.get(stem, ()):
                if interaction.startswith(prefix) or (stem == "settings-roles" and prefix in interaction):
                    candidate = interaction.split()[0]
                    role = candidate if candidate in {"Viewer", "Operator", "Custodian", "Technician"} else "Administrator"
                    actual.setdefault(operation_ids, []).append((video, at, role, interaction))
        chapters.append("")
    coverage = [
        "# Reconstructed operation coverage",
        "",
        "The 92 grouped operations come from the available reference register. The original 152-operation register was unavailable. Video links only establish the displayed action and state. A chapter for one variant does not qualify the other variants in the same row.",
        "",
        "| ID | Operation | Actual comparison evidence | Prior verification or qualification boundary |",
        "| --- | --- | --- | --- |",
    ]
    for line in args.inventory.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| [A-Z]+\d+ \|", line):
            continue
        operation_id, operation, _, prior = cells(line)
        hits = [hit for ids, entries in actual.items() if operation_id in ids.split() for hit in entries]
        comparison = "<br>".join(f"`{clip}` {at} ({role}) — {escape(action)}" for clip, at, role, action in hits)
        coverage.append(f"| {operation_id} | {operation} | {comparison or 'No chapter mapped'} | {prior} |")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "CHAPTERS.md").write_text("\n".join(chapters) + "\n", encoding="utf-8")
    (args.output / "OPERATION-COVERAGE.md").write_text("\n".join(coverage) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
