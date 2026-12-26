"""Build the offline desktop report from downloaded acceptance artifacts (#236).

    python docs/desktop/report.py --windows DIR --linux DIR [--linux24 DIR] [--mac DIR] \
        --out docs/desktop/SentriFace-Desktop-W05-W1-W2.html

Each DIR is an extracted `desktop-<runner>-<attempt>` artifact. Screenshots are
embedded, so the file opens offline with no external requests.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
from pathlib import Path

W0 = {  # Historical Windows Server medians, W0 at c5cc246f. Reference only.
    "gate_ms": (4422, 2392.5), "idle_rss_mib": (530, 408), "idle_cpu_pct": (0.9, 0.6),
    "review_total_ms": (437, 214), "shutdown_ms": (797, 197),
}
LABELS = {
    "ready_ms": "Backend ready · ms", "gate_ms": "Usable sign-in · ms", "workspace_ms": "Workspace · ms",
    "idle_rss_mib": "Idle process tree · MiB", "idle_cpu_pct": "Idle CPU · % of one core", "active_rss_mib": "After review · MiB",
    "peak_rss_mib": "Sampled peak · MiB", "review_total_ms": "Synthetic review, UI total · ms",
    "review_api_ms": "Synthetic review, server and transport · ms", "shutdown_ms": "Shutdown · ms", "idle_processes": "Processes idle",
}
SHOTS = ["first-run-setup", "first-run-workspace", "first-run-review", "first-run-draft", "first-run-locked",
         "restart-restore-restore-offer", "restart-restore-restored", "renderer-crash-renderer-recovered",
         "os-lock-os-locked", "parity-find", "first-run-small-window", "first-run-people"]


def load(directory: Path | None) -> dict | None:
    if not directory or not (directory / "summary.json").exists():
        return None
    data = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    data["dir"] = directory
    return data


def cell(stat) -> str:
    if not stat:
        return "—"
    return f"{stat['median']:g} <small>({stat['min']:g}–{stat['max']:g}) · {stat['n']}</small>"


def metrics(win: dict) -> str:
    arms = win["summary"].get("arms", {})
    rows = []
    for key, label in LABELS.items():
        w0 = W0.get(key)
        rows.append(f"<tr><td>{label}</td><td>{cell(arms.get('browser', {}).get(key))}</td><td>{cell(arms.get('desktop', {}).get(key))}</td>"
                    f"<td>{'%g / %g' % w0 if w0 else '—'}</td></tr>")
    return ("<table><tr><th>Metric</th><th>Browser · Chrome</th><th>Desktop · Electron</th><th>W0 browser / desktop</th></tr>"
            + "".join(rows) + "</table>")


def checks(platforms: dict) -> str:
    names = sorted({name for data in platforms.values() if data for name in data.get("checks", {})})
    head = "".join(f"<th>{html.escape(p)}</th>" for p in platforms)
    rows = []
    for name in names:
        cells = []
        for data in platforms.values():
            value = (data or {}).get("checks", {}).get(name)
            cells.append("<td class=na>not run</td>" if value is None else f"<td class={'ok' if value else 'bad'}>{'pass' if value else 'FAIL'}</td>")
        rows.append(f"<tr><td>{html.escape(name.replace('_', ' '))}</td>{''.join(cells)}</tr>")
    return f"<table><tr><th>Check</th>{head}</tr>{''.join(rows)}</table>"


def embed(path: Path) -> tuple[str, str]:
    """JPEG keeps the offline report small. Fall back to the original PNG."""
    try:
        import cv2
        import numpy as np

        image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
        ok, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ok:
            return base64.b64encode(data.tobytes()).decode("ascii"), "jpeg"
    except ImportError:
        pass
    return base64.b64encode(path.read_bytes()).decode("ascii"), "png"


def gallery(data: dict) -> str:
    figures = []
    for name in SHOTS:
        path = data["dir"] / f"{name}.png"
        if path.exists():
            encoded, kind = embed(path)
            figures.append(f"<figure><img alt='{name}' src='data:image/{kind};base64,{encoded}'><figcaption>{html.escape(name.replace('-', ' '))}</figcaption></figure>")
    return "".join(figures) or "<p>No screenshots in this artifact.</p>"


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("windows", "linux", "linux24", "mac"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--revision", default="")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    platforms = {"Windows Server x64": load(args.windows), "Ubuntu 22.04 x64": load(args.linux),
                 "Ubuntu 24.04 x64": load(args.linux24), "macOS arm64": load(args.mac)}
    platforms = {k: v for k, v in platforms.items() if v is not None or k != "Ubuntu 24.04 x64"}
    win = platforms.get("Windows Server x64")
    cycles = "".join(f"<li>{html.escape(p)}: {d['summary']['cycles']['clean']} of {d['summary']['cycles']['count']} clean cycles, "
                     f"{d['summary']['survivors']} surviving processes</li>" for p, d in platforms.items() if d)
    page = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>SentriFace Desktop · W0.5, W1, W2</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:auto;padding:24px;color:#1f2933}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}td,th{{border:1px solid #d9dee3;padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:#f3f5f7}}.ok{{color:#0b6b3a}}.bad{{color:#b42318;font-weight:600}}.na{{color:#667085}}small{{color:#667085}}
figure{{display:inline-block;width:48%;margin:0 1% 16px 0;vertical-align:top}}img{{width:100%;border:1px solid #d9dee3}}
.banner{{background:#fff7e6;border:1px solid #f5c26b;padding:10px 14px}}</style>
<h1>SentriFace Edge · standalone desktop · W0.5, W1, W2</h1>
<p class=banner><strong>Unreleased opt-in engineering feature.</strong> Browser mode remains the default and only shipped mode. Synthetic recognition and generated credentials only. Hosted-runner results are not Windows 11, physical-hardware or disconnected-machine acceptance.</p>
<p>Revision <code>{html.escape(args.revision)}</code> · Issues #236, #237, #239, #238 · Electron 45.8.2 (Chromium 156.0.8078.159)</p>
<h2>What changed</h2><ul>
<li><strong>W0.5 #237.</strong> Automatic polling no longer extends unattended sessions. Draft loss traced to origin-scoped browser storage. Profile, timing and dependency findings recorded.</li>
<li><strong>W1 #239.</strong> Opt-in Electron host: one sandboxed window, launch-proof backend on an OS-assigned loopback port, single instance, supervised start and stop, fail-closed renderer and backend recovery, ephemeral application-owned profile.</li>
<li><strong>W2 #238.</strong> Encrypted per-account draft checkpoints with explicit Restore or Discard, owner and capability isolation, OS lock and suspend concealment.</li></ul>
<h2>Acceptance matrix</h2>{checks(platforms)}<ul>{cycles}</ul>
<h2>Windows paired comparison</h2>{metrics(win) if win else '<p>Windows results unavailable.</p>'}
<p>Median (min–max) · samples. Seven alternating pairs after one warm-up per arm on one hosted Windows Server runner. Review rows exclude the first upload of each launch. W0 figures are historical references from a different runner and revision, not guarantees.</p>
<h2>Screenshots · Windows</h2>{gallery(win) if win else ''}
<h2>Outstanding</h2><ul>
<li>W3: fused, renamed host and compiled backend in Program Files, packaged-mode configuration, firewall rule for the host path, Chromium notices and FFmpeg corresponding source, paired Edge and Flex installs.</li>
<li>Windows 11 standard-user VM, disconnected and monitored network, native picker and cancel, OS lock and resume, DPI and Snap.</li>
<li>Physical 8 GB PC trial with an agreed workload envelope. Redistribution clearance. W4 controlled pilot and rollback drill.</li></ul>
</html>"""
    args.out.write_text(page, encoding="utf-8")
    print(args.out, len(page))


if __name__ == "__main__":
    main()
