#!/usr/bin/env python3
"""Correct inherited successful-job rows without rewriting the original audit."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import shutil


def load(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def export(source, output):
    steps = defaultdict(list)
    for row in load(source / "steps.csv"):
        steps[row["job_id"]].append(tuple(row[key] for key in (
            "index", "phase", "conclusion", "started", "completed",
        )))
    jobs = load(source / "jobs.csv")
    ordered = sorted(jobs, key=lambda row: (int(row["run_id"]), int(row["attempt"]), int(row["id"])))
    seen, inherited = {}, {}
    for row in ordered:
        if (row["assigned"] != "1" or row["conclusion"] != "success"
                or not row["started"] or not row["completed"] or not steps[row["id"]]):
            continue
        fingerprint = tuple(row[key] for key in (
            "run_id", "job", "os", "started", "completed", "conclusion",
        )) + (tuple(steps[row["id"]]),)
        original = seen.setdefault(fingerprint, row)
        if int(original["attempt"]) < int(row["attempt"]):
            inherited[row["id"]] = {
                "run_id": row["run_id"], "inherited_attempt": row["attempt"],
                "original_job_id": original["id"], "original_attempt": original["attempt"],
            }
    output.mkdir(parents=True, exist_ok=True)
    for name in ("runs.csv", "steps.csv", "window.json"):
        shutil.copyfile(source / name, output / name)
    with (output / "jobs.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(jobs[0]))
        writer.writeheader()
        writer.writerows(row for row in jobs if row["id"] not in inherited)
    (output / "inherited-job-records.json").write_text(json.dumps(inherited, indent=2) + "\n", encoding="utf-8")
    print(f"Excluded {len(inherited)} later-attempt records with identical successful job and step timestamps.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.original.resolve() == args.output.resolve():
        parser.error("Output must be separate from the immutable original")
    export(args.original, args.output)
