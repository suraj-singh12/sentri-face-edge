"""Build the supplementary offline report for the W2 completion run (#238, #240).

    python docs/desktop/report_w2.py --windows DIR --linux DIR [--linux24 DIR] [--mac DIR] \
        --idle DIR --revision SHA --out docs/desktop/SentriFace-Desktop-W2-Completion.html

Each DIR is an extracted desktop-<runner>-<attempt> artifact. Screenshots are
embedded, so the file opens offline with no external requests. The original
W0.5-W2 report (SentriFace-Desktop-W05-W1-W2.html) is kept unchanged.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from report import embed

WORKFLOWS = [
    ("person_registration", "Person registration (Defence fields)"),
    ("reference_photo", "Reference photograph added"),
    ("search", "Find (Ctrl+Space) search"),
    ("filtering", "People filter"),
    ("native_picker_cancel", "Native file chooser, Cancel"),
    ("native_picker_select", "Native file chooser, select a photo"),
    ("draft_checkpointed", "Event draft checkpointed"),
    ("encrypted_backup_export", "Encrypted backup export saved"),
    ("queue_folder_upload", "Nested folder through Review photos"),
    ("multi_face_review_completed", "Three-face Event completed, one person saved"),
    ("cross_account_isolation", "Second account sees no owner draft"),
    ("draft_restored_for_owner", "Owner restores the draft after the other account"),
    ("no_duplicate_people", "No duplicate people after restore"),
    ("defence_profile_simulated", "Defence profile simulated"),
    ("civilian_profile_simulated", "Civilian profile simulated"),
    ("civilian_hides_rank_country", "Civilian hides Rank and Country"),
    ("civilian_licence_panel", "Licence panel shows the simulated profile"),
    ("interrupted_upload_drains", "Close during upload drains and exits 0"),
]
SHOTS = ["workflows-register", "workflows-reference", "workflows-search", "workflows-filter", "workflows-picker-selected",
         "workflows-backup-export", "workflows-queue-grouping", "workflows-queue-completed", "workflows-events",
         "workflows-operator-workspace", "workflows-owner-restore-offer", "workflows-civilian-civilian-add-person",
         "workflows-civilian-civilian-licence"]


def load(directory: Path | None) -> dict | None:
    if not directory or not (directory / "summary.json").exists():
        return None
    data = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    data["dir"] = directory
    return data


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("windows", "linux", "linux24", "mac", "idle"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--revision", default="")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    platforms = {"Windows Server x64": load(args.windows), "Ubuntu 22.04 x64": load(args.linux),
                 "Ubuntu 24.04 x64": load(args.linux24), "macOS arm64": load(args.mac)}
    platforms = {name: data for name, data in platforms.items() if data}
    head = "".join(f"<th>{html.escape(name)}</th>" for name in platforms)
    rows = []
    for key, label in WORKFLOWS:
        cells = []
        for data in platforms.values():
            value = data.get("checks", {}).get(key)
            cells.append("<td class=na>not run</td>" if value is None else f"<td class={'ok' if value else 'bad'}>{'pass' if value else 'FAIL'}</td>")
        rows.append(f"<tr><td>{html.escape(label)}</td>{''.join(cells)}</tr>")
    life = []
    for name, data in platforms.items():
        checks = data.get("checks", {})
        lifecycle = [k for k in checks if k not in dict(WORKFLOWS)]
        passed = sum(1 for k in lifecycle if checks[k])
        cycles = data["summary"]["cycles"]
        life.append(f"<li>{html.escape(name)}: {passed} of {len(lifecycle)} lifecycle and security checks, "
                    f"{cycles['clean']} of {cycles['count']} clean cycles, {data['summary']['survivors']} surviving processes</li>")
    idle = load(args.idle)
    idle_html = "<p>Idle trial unavailable.</p>"
    if idle:
        record = json.loads((idle["dir"] / "records.jsonl").read_text(encoding="utf-8").splitlines()[0])
        events = record.get("events", {})
        requests = "".join(f"<li><code>{html.escape(k)}</code> × {v}</li>" for k, v in sorted((events.get("idle-requests") or {}).items()))
        verdicts = "".join(f"<li>{html.escape(k.replace('_', ' '))}: <b class={'ok' if v else 'bad'}>{'pass' if v else 'FAIL'}</b></li>"
                           for k, v in idle.get("checks", {}).items())
        shot = idle["dir"] / "idle-idle-expired.png"
        image = ""
        if shot.exists():
            encoded, kind = embed(shot)
            image = f"<figure><img alt='Signed out after inactivity' src='data:image/{kind};base64,{encoded}'><figcaption>After {html.escape(str((events.get('idle-expired') or {}).get('minutes')))} minutes untouched</figcaption></figure>"
        idle_html = f"<ul>{verdicts}</ul><p>API requests while untouched:</p><ul>{requests}</ul>{image}"
    gallery = ""
    windows = platforms.get("Windows Server x64")
    if windows:
        for name in SHOTS:
            path = windows["dir"] / f"{name}.png"
            if path.exists():
                encoded, kind = embed(path)
                gallery += f"<figure><img alt='{name}' src='data:image/{kind};base64,{encoded}'><figcaption>{html.escape(name.replace('workflows-', '').replace('-', ' '))}</figcaption></figure>"
    page = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>SentriFace Desktop · W2 completion</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:auto;padding:24px;color:#1f2933}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}td,th{{border:1px solid #d9dee3;padding:6px 8px;text-align:left}}
th{{background:#f3f5f7}}.ok{{color:#0b6b3a}}.bad{{color:#b42318;font-weight:600}}.na{{color:#667085}}
figure{{display:inline-block;width:48%;margin:0 1% 16px 0;vertical-align:top}}img{{width:100%;border:1px solid #d9dee3}}
.banner{{background:#fff7e6;border:1px solid #f5c26b;padding:10px 14px}}</style>
<h1>SentriFace Edge · desktop W2 completion</h1>
<p class=banner><strong>Unreleased opt-in engineering feature.</strong> Supplement to the W0.5, W1 and W2 report. Synthetic recognition, generated credentials and disposable encrypted libraries on standard hosted runners. Not Windows 11, physical-hardware or disconnected-machine acceptance.</p>
<p>Revision <code>{html.escape(args.revision)}</code> · PR #240 · after merging dev <code>94a7eca0</code> (Civilian and Defence development profiles, #242)</p>
<h2>Workflows in the real desktop window</h2>
<table><tr><th>Workflow</th>{head}</tr>{''.join(rows)}</table>
<ul>{''.join(life)}</ul>
<h2>Real-time inactivity lock · Windows</h2>{idle_html}
<h2>Windows captures</h2>{gallery}
<h2>Still outside this run</h2><ul>
<li>Windows 11 standard-user VM, disconnected and monitored networks, real OS lock and sleep, DPI and Snap.</li>
<li>Physical 8 GB PC, redistribution clearance, W3 packaging and W4 pilot.</li></ul>
</html>"""
    args.out.write_text(page, encoding="utf-8")
    print(args.out, len(page))


if __name__ == "__main__":
    main()
