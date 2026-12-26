"""Build the offline report for W2 closure and W3 experimental packaging (#236, #248-#251).

    python docs/desktop/report_w3.py --windows DIR --linux DIR --linux24 DIR --mac DIR [--idle DIR] \
        --edge DIR --flex DIR --revision SHA --w2-revision SHA \
        --out docs/desktop/SentriFace-Desktop-W2-Closure-W3.html

The platform DIRs are extracted desktop-<runner>-<attempt> artifacts of the
desktop validation. --edge and --flex are extracted desktop-packaging-<edition>
artifacts (JSON, hashes and screenshots only; installers are never uploaded).
Screenshots are embedded so the file opens offline with no external requests.
Earlier reports are kept unchanged.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from report import embed

LABELS = {
    "native_picker_cancel": "Windows native chooser, Cancel (30 s bounded wait, one retry)",
    "native_picker_select": "Windows native chooser, select a photo",
    "encrypted_backup_export": "Encrypted backup export (macOS row-menu synchronization)",
    "shutdown_during_backup_and_checkpoint": "Close during a backup and a checkpoint: drain, exit 0, checkpoints intact",
    "interrupted_upload_drains": "Close during an upload: drain, exit 0",
    "civilian_hides_rank_country": "Civilian hides Rank and Country, Defence draft fields kept",
    "draft_restored_for_owner": "No false restore prompt; owner restores the draft",
    "defence_profile_simulated": "--profile defence",
    "civilian_profile_simulated": "--profile civilian",
    "already_running_refused": "Retry not offered when it cannot help",
}
METRICS = [
    ("installer_bytes", "Installer size", lambda v: f"{v / 2**20:.1f} MiB"),
    ("installed_bytes", "Installed footprint", lambda v: f"{v / 2**20:.1f} MiB"),
    ("installed_files", "Installed files", str),
    ("install_seconds", "Silent install", lambda v: f"{v} s"),
    ("first_start_seconds", "First start to owner-account screen", lambda v: f"{v} s"),
    ("warm_start_seconds", "Warm start to sign-in", lambda v: f"{v} s"),
    ("start_after_reinstall_seconds", "Start after reinstall", lambda v: f"{v} s"),
    ("shutdown_seconds_window_close", "Shutdown after closing the window", lambda v: f"{v} s"),
    ("shutdown_seconds_external_request", "Shutdown on the installer's request", lambda v: f"{v} s"),
    ("uninstall_seconds", "Silent uninstall with the app open", lambda v: f"{v} s"),
]


def load_summary(directory: Path | None) -> dict | None:
    if not directory or not (directory / "summary.json").exists():
        return None
    data = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    data["dir"] = directory
    return data


def load_package(directory: Path | None, edition: str) -> dict | None:
    if not directory:
        return None
    report = directory / f"installer-qualification-{edition}.json"
    if not report.exists():
        return None
    data = json.loads(report.read_text(encoding="utf-8"))
    data["dir"] = directory
    manifest = directory / f"{edition}-desktop-build-manifest.json"
    data["manifest"] = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    return data


def cell(value) -> str:
    if value is None:
        return "<td class=na>not run</td>"
    return f"<td class={'ok' if value else 'bad'}>{'pass' if value else 'FAIL'}</td>"


def figure(path: Path, caption: str) -> str:
    if not path.exists():
        return ""
    encoded, kind = embed(path)
    return (f"<figure><img alt='{html.escape(caption)}' src='data:image/{kind};base64,{encoded}'>"
            f"<figcaption>{html.escape(caption)}</figcaption></figure>")


def usage(value: dict | None) -> str:
    if not value:
        return "not measured"
    return (f"{value['processes']} processes, CPU {value['cpu_percent_total']} % of one core "
            f"({value['cpu_cores']} cores), private {value['private_mb']} MiB, service {value['backend_private_mb']} MiB")


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("windows", "linux", "linux24", "mac", "idle", "edge", "flex"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--revision", default="")
    parser.add_argument("--w2-revision", default="")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    platforms = {"Windows Server x64": load_summary(args.windows), "Ubuntu 22.04 x64": load_summary(args.linux),
                 "Ubuntu 24.04 x64": load_summary(args.linux24), "macOS arm64": load_summary(args.mac)}
    platforms = {name: data for name, data in platforms.items() if data}
    head = "".join(f"<th>{html.escape(name)}</th>" for name in platforms)
    rows = [f"<tr><td>{html.escape(label)}</td>{''.join(cell(d.get('checks', {}).get(key)) for d in platforms.values())}</tr>"
            for key, label in LABELS.items()]
    totals = "".join(
        f"<td>{sum(1 for v in d.get('checks', {}).values() if v)} of {len(d.get('checks', {}))}</td>" for d in platforms.values())
    rows.append(f"<tr><th>All checks</th>{totals}</tr>")

    idle = load_summary(args.idle)
    idle_html = "<p>No idle trial in this report.</p>"
    if idle:
        verdicts = "".join(f"<li>{html.escape(k.replace('_', ' '))}: <b class={'ok' if v else 'bad'}>{'pass' if v else 'FAIL'}</b></li>"
                           for k, v in idle.get("checks", {}).items())
        idle_html = f"<ul>{verdicts}</ul>" + figure(idle["dir"] / "idle-idle-expired.png", "Signed out after inactivity")

    packages = []
    for edition in ("edge", "flex"):
        data = load_package(getattr(args, edition), edition)
        if not data:
            packages.append(f"<h3>{edition}</h3><p class=bad>No qualification record.</p>")
            continue
        checks = data["checks"]
        failed = [c for c in checks if not c["passed"]]
        table = "".join(f"<tr><td>{html.escape(c['name'])}</td>{cell(c['passed'])}</tr>" for c in checks)
        metrics = data.get("metrics", {})
        metric_rows = "".join(
            f"<tr><td>{label}</td><td>{fmt(metrics[key]) if metrics.get(key) is not None else 'not measured'}</td></tr>"
            for key, label, fmt in METRICS)
        metric_rows += f"<tr><td>Idle after first start (15 s)</td><td>{usage(metrics.get('idle_after_first_start'))}</td></tr>"
        metric_rows += f"<tr><td>Idle after warm start (10 s)</td><td>{usage(metrics.get('idle_after_warm_start'))}</td></tr>"
        # Captions say what the screen shows when a step was not reached.
        reached = all(c["passed"] for c in checks if c["name"].startswith("owner account created"))
        captions = {} if reached else {"licence-entry": "after Create account: licence screen not reached (harness click missed)",
                                       "warm-launch-sign-in": "warm launch (no account yet, so the owner-account screen)"}
        shots = "".join(figure(data["dir"] / name, captions.get(name.removesuffix(".png"), name.removesuffix(".png").replace("-", " ")))
                        for name in data.get("screenshots", []))
        manifest = data["manifest"]
        fuses = ", ".join(f"{k} {v}" for k, v in sorted((manifest.get("host") or {}).get("fuses", {}).items()))
        packages.append(
            f"<h3>{html.escape(data['product'])}</h3>"
            f"<p>Installer <code>{html.escape(data['installer'])}</code> · SHA-256 <code>{html.escape(data['installer_sha256'])}</code>"
            f" · commit <code>{html.escape(data['commit'])}</code> · {data['summary']['passed']} of {data['summary']['total']} checks"
            f"{' · <b class=bad>' + html.escape(', '.join(c['name'] for c in failed)) + '</b>' if failed else ''}</p>"
            f"<p>Fuses: {html.escape(fuses)}</p>"
            f"<table><tr><th>Measure</th><th>Value</th></tr>{metric_rows}</table>"
            f"<details><summary>All checks</summary><table><tr><th>Check</th><th>Result</th></tr>{table}</table></details>"
            f"{shots}")

    page = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>SentriFace Desktop · W2 closure and W3 experimental packaging</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:auto;padding:24px;color:#1f2933}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}td,th{{border:1px solid #d9dee3;padding:6px 8px;text-align:left}}
th{{background:#f3f5f7}}.ok{{color:#0b6b3a}}.bad{{color:#b42318;font-weight:600}}.na{{color:#667085}}
figure{{display:inline-block;width:48%;margin:0 1% 16px 0;vertical-align:top}}img{{width:100%;border:1px solid #d9dee3}}
.banner{{background:#fff7e6;border:1px solid #f5c26b;padding:10px 14px}}</style>
<h1>SentriFace Edge · desktop W2 closure and W3 experimental packaging</h1>
<p class=banner><strong>Unreleased engineering work.</strong> The installers are unsigned experimental builds, built and discarded on
hosted Windows Server runners. They are not releases and were not uploaded. Synthetic data and generated credentials only. Not
Windows 11, standard-user, licensed, real-model, physical-hardware or disconnected-machine acceptance.</p>
<p>W2 revision <code>{html.escape(args.w2_revision)}</code> · W3 revision <code>{html.escape(args.revision)}</code> ·
integration branch <code>integration/standalone-desktop</code></p>
<h2>W2 closure · synthetic engineering acceptance in the desktop window</h2>
<table><tr><th>Check</th>{head}</tr>{''.join(rows)}</table>
<h2>Real-time inactivity lock · Windows</h2>{idle_html}
<h2>W3 · production-candidate installer qualification</h2>
<p>Each installer was installed, opened, refused development and debugging use, failed closed with each firewall rule removed,
closed by window and by installer request, reinstalled twice and uninstalled while open, on a fresh runner.</p>
{''.join(packages)}
<h2>Still outside this run</h2><ul>
<li>Windows 11, standard user, real licence and models, monitored and disconnected networks, DPI, Snap, SmartScreen.</li>
<li>Code signing, FFmpeg corresponding-source companion, redistribution review, physical 8 GB PC, W4 pilot.</li></ul>
</html>"""
    args.out.write_text(page, encoding="utf-8")
    print(args.out, len(page))


if __name__ == "__main__":
    main()
