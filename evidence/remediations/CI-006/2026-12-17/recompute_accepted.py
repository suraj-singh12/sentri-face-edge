#!/usr/bin/env python3
"""Recalculate known accepted-change attributions using corrected run totals."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path


def run_metrics(ids, per_run):
    minutes = packaging = 0.0
    for run_id in ids.split():
        for attempt in per_run.get(run_id, []):
            minutes += attempt["runner_min"]
            jobs = attempt["jobs"]
            packaging += jobs.get("commercial-candidate", jobs.get("windows-package", 0) if jobs.get("windows-package", 0) > 1 else 0)
    return round(minutes, 2), round(packaging, 2)


def summarize(assignments, per_run):
    groups = defaultdict(lambda: {"accepted": 0, "matched_tree_pairs": 0, "runner_min": 0.0,
                                  "matched_landed_packaging_min": 0.0})
    for row in assignments:
        group = groups[row["target"]]
        group["accepted"] += 1
        all_pr, _ = run_metrics(row["all_pr_runs"], per_run)
        landed, landed_packaging = run_metrics(row["landed_runs"], per_run)
        group["runner_min"] += all_pr + landed
        if (row["source_tree"] and row["source_tree"] == row["landed_tree"]
                and row["terminal_pr_runs"] and row["landed_runs"]):
            group["matched_tree_pairs"] += 1
            _, terminal_packaging = run_metrics(row["terminal_pr_runs"], per_run)
            if terminal_packaging > 1:
                group["matched_landed_packaging_min"] += landed_packaging
    for group in groups.values():
        group["runner_min"] = round(group["runner_min"], 2)
        group["matched_landed_packaging_min"] = round(group["matched_landed_packaging_min"], 2)
    return dict(groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_accepted_changes", type=Path)
    parser.add_argument("corrected_full_summary", type=Path)
    args = parser.parse_args()
    with args.original_accepted_changes.open(encoding="utf-8", newline="") as stream:
        original = list(csv.DictReader(stream))
    actual = json.loads(args.corrected_full_summary.read_text(encoding="utf-8"))
    print(json.dumps(summarize(original, actual["per_run"]), indent=2, sort_keys=True))
