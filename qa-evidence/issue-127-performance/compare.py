"""Write the before/after matrix from the sanitized campaign directories."""
import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
from statistics import median, stdev

parser = argparse.ArgumentParser()
parser.add_argument("before", type=Path)
parser.add_argument("after", type=Path)
parser.add_argument("out", type=Path)
args = parser.parse_args()


def read(folder):
    return [(path.stem, json.loads(line))
            for path in sorted(folder.glob("*.jsonl")) for line in path.read_text().splitlines()]


def p95(values):
    return sorted(values)[math.ceil(.95 * len(values)) - 1] if len(values) >= 20 else None


def column(values, field):
    return [r[field] for r in values if r.get(field) is not None]


def median_or_none(values):
    return round(median(values), 3) if values else None


def stats(rows):
    good = [r for r in rows if r.get("ok")]
    ms = column(good, "ms")
    traces = [r["trace"] for r in good if "trace" in r]
    return {
        "attempts": len(rows), "n": len(ms), "p50": median_or_none(ms), "p95": p95(ms),
        "max": max(ms, default=None), "stdev": round(stdev(ms), 3) if len(ms) > 1 else None,
        "errors": len(rows) - len(good),
        "timeouts": sum("timeout" in str(r.get("error", "")).lower() for r in rows if not r.get("ok")),
        "bytes_p50": median_or_none(column(good, "bytes")),
        "feedback_p50": median_or_none(column(good, "feedback_ms")),
        "committed_toast_p50": median_or_none(column([r.get("frame_ms", {}) for r in good], "committed_toast")),
        "server_p50": median_or_none(column(traces, "server_ms")),
        "connections_p50": median_or_none([t["calls"].get("driver_open", 0) for t in traces]),
        "statements_p50": median_or_none(column(traces, "sql_trace_statements")),
        "individual_ms": ";".join(str(value) for value in ms) if len(ms) <= 5 else "",
    }


def summarize(rows):
    groups = defaultdict(list)
    for run, row in rows:
        if row.get("phase") == "sample" and "ok" in row:
            groups[run, row["kind"], row["fixture"], row["case"]].append(row)
    return {key: stats(group) for key, group in groups.items()}


def write_csv(path, rows):
    if rows:
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def resource_rows(arms):
    for arm, rows in arms.items():
        for run, row in rows:
            if row["kind"] != "resources":
                continue
            first, last = row["before"], row["after"]
            yield dict(arm=arm, phase=run, fixture=row["fixture"], elapsed_ms=row.get("duration_ms"),
                       cpu_ms=round(last["cpu_ms"]-first["cpu_ms"], 3), max_rss_kib=last["VmHWM"],
                       kernel_read_bytes=last["read_bytes"]-first["read_bytes"],
                       kernel_write_bytes=last["write_bytes"]-first["write_bytes"])


def matched_rows(arms):
    for arm, rows in arms.items():
        groups = defaultdict(list)
        for run, row in rows:
            if run == "matched" and row.get("phase") == "sample":
                groups[row["fixture"]].append(row)
        for fixture, batch in sorted(groups.items()):
            reads = [r for r in batch if r["case"] == "matched-read" and r["ok"]]
            first = [r["ms"] for r in reads if r["i"] % 3 == 0]
            backup = next((r for r in batch if r["case"] == "backup-create"), None)
            overlap = [r for r in reads if backup and
                       r["start_ms"] < backup["end_ms"] and r["end_ms"] > backup["start_ms"]]
            yield dict(arm=arm, fixture=fixture, read_n=len(reads), read_p50=median_or_none(column(reads, "ms")),
                       first_wave_p50=median_or_none(first), read_max=max(column(reads, "ms"), default=None),
                       backup_ms=backup["ms"] if backup else None, backup_complete=backup.get("archive_complete") if backup else None,
                       readers_overlapping_backup=len(overlap) if backup else None)


arms = {"before": read(args.before), "after": read(args.after)}
before, after = (summarize(raw) for raw in arms.values())
rows = []
for key in sorted(before.keys() | after.keys()):
    b, a = before.get(key, stats([])), after.get(key, stats([]))
    b50, a50 = b["p50"], a["p50"]
    name = dict(zip(("phase","layer","fixture","operation"), key))
    result = ("complete" if b["n"] and a["n"] else "incomplete")
    rows.append({**name, "result": result, **{f"before_{k}": v for k, v in b.items()},
                 **{f"after_{k}": v for k, v in a.items()},
                 "improvement_percent": round((b50 - a50) / b50 * 100, 2) if b50 and a50 else None,
                 "speedup": round(b50 / a50, 2) if b50 and a50 else None})
args.out.mkdir(parents=True, exist_ok=True)
write_csv(args.out / "comparison.csv", rows)
write_csv(args.out / "resources.csv", list(resource_rows(arms)))
write_csv(args.out / "matched.csv", list(matched_rows(arms)))
failures = [dict(arm=arm, phase_file=run, **r) for arm, rows in arms.items()
            for run, r in rows if r.get("ok") is False]
(args.out / "failures.json").write_text(json.dumps(failures, indent=2) + "\n")
