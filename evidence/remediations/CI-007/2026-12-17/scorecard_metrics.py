#!/usr/bin/env python3
"""Produce a compact comparison from integrity-checked campaign timing exports."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

OS = ("linux", "windows", "macos")


def lane(run):
    jobs = [job for job in run["jobs"] if job["seconds"] is not None]
    platforms = Counter()
    per_job = Counter()
    for job in jobs:
        platforms[job["os"]] += job["seconds"]
        per_job[job["name"]] += job["seconds"]
    first = min(jobs, key=lambda job: job["started_at"], default=None)
    last = max(jobs, key=lambda job: job["completed_at"], default=None)
    packages = [item for item in run["artifacts"] if item["kind"] in {"engineering-candidate", "engineering-receipt"}]
    return {
        "id": run["id"], "event": run["event"], "head_sha": run["head_sha"],
        "conclusion": run["conclusion"], "attempts": run["attempts"],
        "elapsed_seconds": run["elapsed_seconds"],
        "physical_seconds_by_os": {name: platforms[name] for name in OS},
        "physical_seconds_total": sum(platforms.values()),
        "physical_seconds_by_job": dict(per_job),
        "queue_observation": first["started_at"] if first else None,
        "last_assigned_context": last["name"] if last else None,
        "execution_attempts": sorted({job["attempt"] for job in jobs}),
        "qa_archive_bytes": sum(item["bytes"] for item in run["artifacts"] if item["kind"] == "qa-report"),
        "engineering_artifacts": [{"id": item["id"], "bytes": item["bytes"], "digest": item["digest"]}
                                  for item in packages],
        "physical_engineering_attempts": sum(job["name"] == "commercial-candidate" for job in jobs),
        "completed_engineering_producers": sum(job["name"] == "commercial-candidate" and job["conclusion"] == "success"
                                               for job in jobs),
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("metrics", type=Path)
    args = parser.parse_args()
    source = json.loads(args.metrics.read_bytes())
    runs = [lane(run) for run in source["runs"]]
    print(json.dumps({
        "capture_utc": source["cutoff"], "campaign_runs": runs, "campaign_total": source["total"],
        "cost_note": "USD totals are per-job rounded private counterfactual, excluding storage and subscriptions.",
    }, indent=2))


if __name__ == "__main__":
    main()
