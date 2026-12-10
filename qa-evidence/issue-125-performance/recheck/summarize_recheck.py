"""Summarize the independent run without mixing it with the published campaign."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from summarize import read, stats_row


def csv_rows(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def matched(blocks):
    for name, samples in sorted(blocks.items()):
        reads = [row for row in samples if row["case"] == "matched-read"]
        valid = [row for row in reads if row["ok"]]
        first = [row for row in valid if row["i"] % 3 == 0]
        backup = next((row for row in samples if row["case"] == "backup-create"), None)
        overlapping = [row for row in valid if backup and
                       row["start_ms"] < backup["end_ms"] and row["end_ms"] > backup["start_ms"]]
        values = [row["ms"] for row in valid]
        yield {
            "fixture": name, "reads": len(valid), "read_attempts": len(reads),
            "read_p50_ms": median(values) if values else None,
            "read_max_ms": max(values, default=None),
            "first_read_p50_ms": median(row["ms"] for row in first) if first else None,
            "backup_ms": backup["ms"] if backup else None,
            "backup_complete": backup.get("archive_complete") if backup else None,
            "reads_overlapping_backup": len(overlapping) if backup else None,
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    groups, blocks = defaultdict(list), defaultdict(list)
    rows = read(args.raw)
    for row in rows:
        if row.get("phase") == "sample" and "ok" in row:
            groups[row["run"], row["kind"], row["fixture"], row["case"]].append(row)
            if row["run"] == "matched":
                blocks[row["fixture"]].append(row)
    csv_rows(args.out / "latency.csv", [stats_row(key, values) for key, values in sorted(groups.items())])
    csv_rows(args.out / "matched.csv", list(matched(blocks)))
    failures = [row for row in rows if row.get("ok") is False]
    (args.out / "failures.json").write_text(json.dumps(failures, indent=2) + "\n")


if __name__ == "__main__":
    main()
