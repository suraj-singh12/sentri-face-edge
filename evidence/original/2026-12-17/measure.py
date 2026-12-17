#!/usr/bin/env python3
"""Summarize sanitized Actions timing rows with the Python standard library."""
import argparse
import collections
import csv
import datetime
import json
import math
import pathlib
import statistics

RATES = {"Linux": 0.006, "Windows": 0.010, "macOS": 0.062}
ALLOWANCE = 12.0


def date(text):
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None


def seconds(start, end):
    return (date(end) - date(start)).total_seconds()


def load(root, name):
    with (root / f"{name}.csv").open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def metrics(values):
    return {
        "n": len(values),
        "minutes": round(sum(values) / 60, 2),
        "median_min": round(statistics.median(values) / 60, 2) if values else None,
        "p95_min": round(sorted(values)[math.ceil(len(values) * 0.95) - 1] / 60, 2)
        if len(values) >= 20 else None,
    }


def build(root):
    inventory = json.loads((root / "window.json").read_text())
    cutoff = date(inventory["end"])
    runs = {r["id"]: r for r in load(root, "runs")}
    rows = load(root, "jobs")
    included = [
        j for j in rows
        if j["assigned"] == "1" and j["conclusion"] != "skipped"
        and date(j["started"]) and date(j["completed"])
        and date(j["started"]) <= date(j["completed"]) <= cutoff
        and date(j["started"]) < cutoff
    ]
    jobs = collections.defaultdict(list)
    group = collections.defaultdict(list)
    costs = collections.Counter()
    for j in included:
        r = runs[j["run_id"]]
        s = seconds(j["started"], j["completed"])
        jobs[(j["run_id"], j["attempt"])].append(j)
        for tag, key in [
            ("os", j["os"]), ("job", f'{j["os"]} | {j["job"]}'),
            ("workflow_os", f'{r["workflow"]} | {j["os"]}'),
            ("workflow_job", f'{r["workflow"]} | {j["os"]} | {j["job"]}'),
            ("event", r["event"]), ("run_conclusion", r["conclusion"] or "pending"),
            ("job_conclusion", j["conclusion"]), ("attempt", j["attempt"]),
        ]:
            group[(tag, key)].append(s)
        if j["os"] in RATES:
            costs[j["os"]] += math.ceil(s / 60)
    step_groups = collections.defaultdict(list)
    job_ids = {j["id"] for j in included}
    for step in load(root, "steps"):
        if (step["job_id"] in job_ids and step["conclusion"] != "skipped"
                and date(step["started"]) and date(step["completed"])
                and date(step["started"]) <= date(step["completed"]) <= cutoff):
            step_groups[(step["job"], step["os"], step["phase"])].append(seconds(step["started"], step["completed"]))
    pairs = collections.defaultdict(list)
    eligible = collections.Counter()
    for (run_id, attempt), group_jobs in jobs.items():
        run = runs[run_id]
        if run["status"] != "completed" or date(run["updated"]) > cutoff:
            continue
        start = run["created"] if attempt == "1" else min(j["started"] for j in group_jobs)
        end = max(j["completed"] for j in group_jobs)
        if date(end) < date(start):
            continue
        result = {
            "attempt": int(attempt), "wall_min": round(seconds(start, end) / 60, 2),
            "runner_min": round(sum(seconds(j["started"], j["completed"]) for j in group_jobs) / 60, 2),
            "jobs": {j["job"]: round(seconds(j["started"], j["completed"]) / 60, 2) for j in group_jobs},
        }
        pairs[run_id].append(result)
        producer = any(j["job"] in {"commercial-candidate", "formal-commercial-release / commercial", "commercial"}
                       for j in group_jobs)
        group[("elapsed", run["workflow"] + (" | Windows producer" if producer else " | no Commercial producer"))].append(seconds(start, end))
    for row in rows:
        if row["assigned"] == "1" and row["id"] not in job_ids:
            eligible["assigned_excluded"] += 1
    output = {}
    for (tag, key), values in group.items():
        output.setdefault(tag, {})[key] = metrics(values)
    output["step"] = {" | ".join(k): metrics(v) for k, v in step_groups.items()}
    output["per_run"] = dict(pairs)
    output["counts"] = {
        "runs": len(runs), "job_rows": len(rows), "timed_started_jobs": len(included),
        "unassigned_or_skipped": sum(j["assigned"] == "0" for j in rows),
        "assigned_excluded": eligible["assigned_excluded"],
        "run_attempts": sum(int(r["attempts"]) for r in runs.values()),
        "retried_runs": sum(int(r["attempts"]) > 1 for r in runs.values()),
        "conclusions": collections.Counter(r["conclusion"] or "pending" for r in runs.values()),
        "events": collections.Counter(r["event"] for r in runs.values()),
        "total_runner_minutes": round(sum(seconds(j["started"], j["completed"]) for j in included) / 60, 2),
    }
    output["pricing"] = {
        "job_ceiling_minutes": dict(costs),
        "gross_usd": round(sum(costs[os] * rate for os, rate in RATES.items()), 2),
        "rates": RATES, "included_free_usd": ALLOWANCE,
    }
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", type=pathlib.Path, default=pathlib.Path(__file__).parent)
    args = parser.parse_args()
    print(json.dumps(build(args.directory), indent=2, sort_keys=True))
