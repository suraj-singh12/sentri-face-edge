#!/usr/bin/env python3
"""Collect bounded, sanitized campaign timing records for specified Actions runs."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import json
import math
from pathlib import Path
import re
import subprocess

REPOSITORY = "suraj-singh12/sentri-face-edge"
RUNNER_RATES = {"linux": Decimal("0.006"), "windows": Decimal("0.010"), "macos": Decimal("0.062")}
JOB_NAMES = {
    "packaging-scope", "backend", "backend (ubuntu-latest)", "backend (windows-latest)",
    "backend (macos-latest)", "frontend", "lint-and-browser-smoke",
    "commercial-candidate", "windows-package", "decide", "validate",
    "formal-commercial-release", "formal-commercial-release / preflight",
    "formal-commercial-release / commercial", "formal-commercial-release / publish",
}
ARTIFACT_NAMES = {
    "commercial-release-assets": "formal-archive",
    "SentriFaceEdge-Windows-x64-Commercial-unsigned-engineering-candidate": "engineering-candidate",
    "SentriFaceEdge-Windows-x64-Commercial-evidence": "engineering-receipt",
    "commercial-lifecycle-diagnostics": "lifecycle-diagnostics",
}


def api(path):
    return json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPOSITORY}/actions/runs/{path}"], text=True, timeout=45,
    ))


def timestamp(value):
    return datetime.fromisoformat(value) if value else None


def seconds(start, end):
    if start is None or end is None or end < start:
        return None
    return (end - start).total_seconds()


def platform(labels):
    for label in labels:
        for prefix, name in (("ubuntu-", "linux"), ("windows-", "windows"), ("macos-", "macos")):
            if label.startswith(prefix):
                return name
    return "unclassified"


def phase(name):
    name = name.lower()
    for keys, group in (
        (("download-artifact", "recover originally qualified bytes"), "retrieve"),
        (("upload", "checkpoint exact qualified assets"), "upload"),
        (("corresponding-source", "assemble"), "compliance-assembly"),
        (("windows-acceptance",), "windows-composite"),
        (("install chromium",), "browser-setup"),
        (("browser smoke",), "browser-test"),
        (("install dev markdown", "install exact", "pip install", "npm ci"), "dependencies"),
        (("setup-python", "setup-node", "checkout", "set up job"), "setup"),
        (("pytest", "npm run test"), "tests"),
        (("identify required windows",), "scope"),
        (("build",), "build"),
    ):
        if any(key in name for key in keys):
            return group
    return "other"


def normalized_job(job, attempt, cutoff):
    start, end = timestamp(job["started_at"]), timestamp(job["completed_at"])
    assigned = bool(job.get("runner_id")) and job["conclusion"] != "skipped"
    duration = seconds(start, end) if assigned and end and end <= cutoff else None
    steps = []
    for step in job.get("steps", []):
        step_end = timestamp(step["completed_at"])
        elapsed = seconds(timestamp(step["started_at"]), step_end) if (
            step_end and step_end <= cutoff and step["conclusion"] != "skipped"
        ) else None
        steps.append({"number": step["number"], "phase": phase(step["name"]),
                      "conclusion": step["conclusion"], "seconds": elapsed})
    return {
        "id": job["id"], "attempt": attempt,
        "name": job["name"] if job["name"] in JOB_NAMES else "unclassified",
        "os": platform(job.get("labels", [])), "assigned": assigned,
        "conclusion": job["conclusion"], "started_at": job["started_at"],
        "completed_at": job["completed_at"], "seconds": duration, "steps": steps,
    }


def normalized_artifact(artifact):
    name = artifact["name"]
    if name.startswith("qa-"):
        kind = "qa-report"
    elif re.fullmatch(r"commercial-release-receipt-[0-9]+", name):
        kind = "formal-receipt"
    else:
        kind = ARTIFACT_NAMES.get(name, "other")
    digest = artifact.get("digest")
    return {
        "id": artifact["id"], "kind": kind, "bytes": artifact["size_in_bytes"],
        "created_at": artifact["created_at"], "expires_at": artifact["expires_at"],
        "expired": artifact["expired"],
        "digest": digest if digest and re.fullmatch(r"sha256:[a-f0-9]{64}", digest) else None,
    }



def completed_signature(job):
    if job["conclusion"] != "success" or not job["started_at"] or not job["completed_at"] or not job["steps"]:
        return None
    return (
        job["name"], tuple(job.get("labels", [])), job["started_at"], job["completed_at"],
        tuple(tuple(step.get(field) for field in ("number", "name", "started_at", "completed_at", "conclusion"))
              for step in job["steps"]),
    )


def collect(run_id, cutoff):
    run = api(str(run_id))
    jobs = []
    observed_ids = set()
    completed = {}
    for attempt in range(1, run["run_attempt"] + 1):
        result = api(f"{run_id}/attempts/{attempt}/jobs?per_page=100")
        if result["total_count"] != len(result["jobs"]):
            raise ValueError(f"Incomplete timing data for run {run_id} attempt {attempt}")
        for job in result["jobs"]:
            if job["id"] not in observed_ids:
                observed_ids.add(job["id"])
                normalized = normalized_job(job, attempt, cutoff)
                signature = completed_signature(job)
                if signature is not None:
                    original_attempt, original_id = completed.setdefault(signature, (attempt, job["id"]))
                    if original_attempt < attempt:
                        normalized["inherited_from_job_id"] = original_id
                        normalized["seconds"] = None
                jobs.append(normalized)
    assets = api(f"{run_id}/artifacts?per_page=100")
    if assets["total_count"] != len(assets["artifacts"]):
        raise ValueError(f"Incomplete artifact metadata for run {run_id}")
    elapsed_end = max((timestamp(job["completed_at"]) for job in jobs if job["seconds"] is not None), default=None)
    return {
        "id": run_id, "event": run["event"], "workflow": run["name"],
        "head_sha": run["head_sha"], "attempts": run["run_attempt"],
        "created_at": run["created_at"], "status": run["status"], "conclusion": run["conclusion"],
        "elapsed_seconds": seconds(timestamp(run["created_at"]), elapsed_end) if run["status"] == "completed" else None,
        "jobs": jobs, "artifacts": [normalized_artifact(asset) for asset in assets["artifacts"]],
    }


def totals(runs):
    platform_seconds = defaultdict(float)
    rounded = defaultdict(int)
    phase_seconds = defaultdict(float)
    retry_seconds = cancelled_seconds = 0.0
    censored = 0
    inherited = 0
    for run in runs:
        for job in run["jobs"]:
            if "inherited_from_job_id" in job:
                inherited += 1
                continue
            amount = job["seconds"]
            if amount is None:
                censored += job["assigned"]
                continue
            platform_seconds[job["os"]] += amount
            rounded[job["os"]] += math.ceil(amount / 60)
            retry_seconds += amount if job["attempt"] > 1 else 0
            cancelled_seconds += amount if run["conclusion"] == "cancelled" else 0
            for step in job["steps"]:
                if step["seconds"] is not None:
                    phase_seconds[step["phase"]] += step["seconds"]
    return {
        "seconds_by_os": dict(platform_seconds), "rounded_job_minutes_by_os": dict(rounded),
        "phase_seconds": dict(phase_seconds), "retry_seconds": retry_seconds,
        "cancelled_run_seconds": cancelled_seconds, "censored_assigned_jobs": censored, "inherited_success_records": inherited,
        "counterfactual_private_compute_usd": str(sum(
            rate * rounded.get(name, 0) for name, rate in RUNNER_RATES.items()
        )),
    }


def reviewed_decisions(path, runs):
    if path is None:
        return []
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Decision records must be a list")
    by_id = {entry["id"]: entry for entry in runs}
    allowed = {
        "retry": {"known-browser-focus", "infrastructure", "unclassified"},
        "cancellation": {"superseded-revision", "operator-cancellation", "infrastructure", "unclassified"},
    }
    seen = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"run_id", "attempt", "action", "reason"}:
            raise ValueError("Review decisions must contain only run ID, attempt, action and reason")
        rid = record["run_id"]
        attempt, action, reason = (record[key] for key in ("attempt", "action", "reason"))
        if (type(rid) is not int or rid not in by_id or type(attempt) is not int
                or not 1 <= attempt <= by_id[rid]["attempts"]
                or not isinstance(action, str) or not isinstance(reason, str)
                or reason not in allowed.get(action, set()) or (rid, attempt, action) in seen):
            raise ValueError("Unknown, repeated or unrestricted decision record")
        seen.add((rid, attempt, action))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", type=int, nargs="+")
    parser.add_argument("--decisions", type=Path)
    args = parser.parse_args()
    ids = list(dict.fromkeys(args.run_id))
    if any(run_id <= 0 for run_id in ids):
        parser.error("Provide positive Actions run IDs")
    cutoff = datetime.now(timezone.utc)
    runs = [collect(run_id, cutoff) for run_id in ids]
    decisions = reviewed_decisions(args.decisions, runs)
    print(json.dumps({"cutoff": cutoff.isoformat(), "runs": runs, "reviewed_decisions": decisions,
                      "total": totals(runs)}, indent=2))


if __name__ == "__main__":
    main()
