"""Create a compact machine-readable comparison from retained JSONL samples."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median

SCALES = (250, 1000, 5000, 10000)
RESOURCE_KEYS = ("cpu_ms", "rchar", "read_bytes", "write_bytes", "wchar")


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def pick(rows, fixture, kind, case, phase="sample"):
    return [row for row in rows if row.get("fixture") == fixture and row.get("kind") == kind
            and row.get("case") == case and row.get("phase") == phase]


def stats(samples):
    values = sorted(row["ms"] for row in samples if row.get("ok") and isinstance(row.get("ms"), (int, float)))
    outcome = {"sample_count": len(samples), "successful": len(values), "failed": len(samples) - len(values)}
    if values:
        outcome.update(p50=median(values), max=values[-1])
        if len(values) >= 20:
            outcome["p95"] = values[math.ceil(.95 * len(values)) - 1]
    if len(values) < len(samples):
        outcome["failures"] = dict(Counter(str(row.get("error", "unknown")) for row in samples if not row.get("ok")))
    resources = [row["process_deltas"] for row in samples if row.get("process_deltas")]
    if resources:
        outcome["process_delta_median"] = {key: median([row[key] for row in resources if key in row])
                                            for key in RESOURCE_KEYS if any(key in row for row in resources)}
    return outcome


def db_work(records):
    return [{
        "opens": row["trace"]["calls"].get("driver_open", 0),
        "statements": row["trace"]["sql_trace_statements"],
    } for row in records if row.get("trace")]


def comparison(baseline, candidate, phase, scale, fixture, before_kind, after_kind, case, final_extra=None):
    previous = read_rows(baseline)
    current = read_rows(candidate / f"{phase}-{scale}.jsonl")
    extra = (final_extra or candidate) / "secondary-extra-5000.jsonl"
    if phase == "api" and scale == 5000 and case in {"person-detail", "review-sessions"} and extra.exists():
        current.extend(read_rows(extra))
    return {
        "baseline": stats(pick(previous, fixture, before_kind, case)),
        "candidate": stats(pick(current, fixture, after_kind, case)),
        "baseline_db": db_work(pick(previous, fixture, "profile", case)),
        "candidate_db": db_work(pick(current, fixture, "profile", case)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="Preserved audit raw directory")
    parser.add_argument("remeasured", type=Path, help="New baseline payload anchor directory")
    parser.add_argument("candidate", type=Path, help="Final UI and reliability results")
    parser.add_argument("preliminary", type=Path, help="API results from the identical Python backend at the earlier UI revision")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = {}
    for scale in SCALES:
        fixture = f"mixed-{scale}"
        baseline_ladder = args.baseline / f"ladder-{scale}.jsonl"
        report[str(scale)] = {
            case: comparison(baseline_ladder, args.preliminary, "api", scale, fixture, before_kind, "paired-control", case, args.candidate)
            for case, before_kind in (("people-full", "paired-control"), ("person-detail", "api"), ("review-sessions", "api"))
        }
        report[str(scale)]["people-first"] = comparison(
            args.baseline / f"people-cold-{scale}.jsonl", args.candidate, "people-ui", scale,
            f"{fixture}-cold", "browser", "browser", "people-first",
        )
    report["events-picker"] = {
        k: {label: stats(pick(read_rows(directory / file), f"events-enrichment-{k}", "interaction",
                              "event-participant-picker-enabled"))
            for label, directory, file in (("baseline", args.baseline, "event-enrichment.jsonl"),
                                           ("candidate", args.candidate, "picker-250.jsonl"))}
        for k in (250, 1000)
    }
    report["focus"] = {}
    focus_rows = read_rows(args.candidate / "focus-250.jsonl")
    for width in (1440, 620, 390):
        report["focus"][width] = {}
        for mode in ("held-detail-no-input", "focus-moved-during-detail", "changed-revision"):
            samples = [row | {"ms": max(0, row["active_ms"] - row["proof_ms"])}
                       for row in focus_rows if row.get("width") == width and row.get("mode") == mode]
            report["focus"][width][mode] = stats(samples)
    report["payload"] = {}
    for label, directory in (("baseline", args.remeasured), ("candidate", args.preliminary)):
        report["payload"][label] = {row["fixture"]: row["sha256"]
                                      for row in read_rows(directory / "payload-250.jsonl") if row["kind"] == "contract"}
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
