"""Offline, single-cell comparison for the Phase 1 matrix in ROADMAP.md."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

REFERENCE = {
    "source": "461759dbd62420e599a00ce7f2e028488594ec3f",
    "installer": "6d6a172f3cb424419f6a73de71f6d9a255097c0e93e0d766c2322c1a8cd9c687",
    "manifest": "c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b",
    "app": "704419a7e20118eb5b2f3bf320b74a8bb8960c1dd529563caa2bedce42098480",
}
CONTEXT = {"environment", "authorization", "detector", "recognizer", "bundle",
           "calibration", "usage", "snapshot", "corpus", "case"}
CEILINGS = {"api250": 500, "cards250": 750, "api1000": 1200, "cards1000": 1500}
PERF = {"ms", "bytes", "per_second", *CEILINGS}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate key")
    return obj


def read(path):
    data = path.read_bytes()
    return json.loads(data, object_pairs_hook=unique), hashlib.sha256(data).hexdigest()


def hashes(obj, keys):
    require(type(obj) is dict and obj.keys() == set(keys), "identity fields")
    for key, value in obj.items():
        size = 40 if key == "source" else 64
        require(isinstance(value, str) and re.fullmatch("[a-f0-9]+", value)
                and len(value) == size and int(value, 16), "invalid digest")


def validate(row):
    require(type(row) is dict and set(row) == {"build", "context", "metric", "blocks"},
            "cell fields")
    hashes(row["build"], REFERENCE)
    hashes(row["context"], CONTEXT)
    metric, blocks = row["metric"], row["blocks"]
    require(isinstance(metric, str) and metric in PERF | {"exact", "scalar"}, "metric")
    require(type(blocks) is list and len(blocks) == 3, "need three blocks")
    for block in blocks:
        if metric == "exact":
            hashes({"outcome": block}, {"outcome"})
        elif metric == "scalar":
            require(type(block) in (float, int) and math.isfinite(block), "invalid scalar")
        else:
            require(type(block) is list and len(block) == 40, "need 40 measurements")
            if metric == "bytes":
                require(all(type(x) is int for x in block), "whole bytes required")
            require(all(type(x) in (float, int) and math.isfinite(x) and 0 < x <= 2**53
                        for x in block), "invalid observation")


def summarize(blocks, metric):
    # Lower throughput is worse. Nearest rank, including the slow tail.
    tail = 1 if metric == "per_second" else 37
    return {"p50": [statistics.median(b) for b in blocks],
            "p05" if tail == 1 else "p95": [sorted(b)[tail] for b in blocks]}


def evaluate(control, candidate=None, expected=None):
    validate(control)
    require(control["build"] == REFERENCE, "reference mismatch")
    metric = control["metric"]
    require((candidate is None) == (expected is None), "incomplete comparison")
    if candidate is not None:
        validate(candidate)
        hashes(expected, REFERENCE)
        require(candidate["build"] == expected and
                all(expected[k] != REFERENCE[k] for k in REFERENCE), "candidate mismatch")
        require(candidate["context"] == control["context"] and candidate["metric"] == metric,
                "comparison context mismatch")

    result = {"metric": metric, "context": control["context"], "reference": REFERENCE,
              "candidate": expected, "status": "NOT RUN"}
    if metric not in PERF:
        if len(set(control["blocks"])) != 1:
            result.update(status="BLOCKED", reason="unstable control")
        elif candidate is not None:
            result["status"] = "PASS" if control["blocks"] == candidate["blocks"] else "FAIL"
        return result

    higher = metric == "per_second"
    stats = summarize(control["blocks"], metric)
    observed = summarize(candidate["blocks"], metric) if candidate is not None else {}
    result["percentiles"] = {}
    noisy = failed = False
    for name, values in stats.items():
        center = statistics.median(values)
        spread = max(values) - min(values)
        noisy |= spread > center * 0.10
        limit = center - spread if higher else center + spread
        if name == "p95" and metric in CEILINGS:
            limit = min(limit, CEILINGS[metric])
        entry = {"control": values, "spread": spread, "limit": limit}
        if candidate is not None:
            actual = observed[name]
            entry["candidate"] = actual
            entry["outside"] = [i + 1 for i, x in enumerate(actual)
                                if (x < limit if higher else x > limit)]
            failed |= bool(entry["outside"])
        result["percentiles"][name] = entry
    if noisy:
        result.update(status="BLOCKED", reason="control spread exceeds 10%")
    elif candidate is not None:
        result["status"] = "FAIL" if failed else "PASS"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--expected", type=Path)
    parser.add_argument("--pin", help="previously frozen control file SHA-256")
    args = parser.parse_args(argv)
    try:
        control, digest = read(args.control)
        if args.candidate is None:
            require(args.expected is None and args.pin is None, "incomplete comparison")
            report = evaluate(control)
        else:
            require(args.expected and args.pin == digest, "missing identity or wrong pin")
            candidate, candidate_digest = read(args.candidate)
            expected, _ = read(args.expected)
            require(candidate is not None and expected is not None, "null comparison")
            report = evaluate(control, candidate, expected)
            report["candidate_sha256"] = candidate_digest
        report["control_sha256"] = digest
    except (ValueError, OSError, OverflowError, RecursionError) as error:
        report = {"status": "BLOCKED", "reason": str(error)}
    print(json.dumps(report, indent=2, allow_nan=False))
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "NOT RUN": 3}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
