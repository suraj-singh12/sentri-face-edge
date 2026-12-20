"""Reconcile immutable R2 aggregates without accessing any individual scores."""

import argparse
import json
from pathlib import Path

from benchmark import digest

EXPECTED = {
    "comparison.json": "733f0203ad046787bb38fedd0d4141f71889d730997acf6c1433cd9edf1b7fe7",
    "diagnostic-080.json": "c2318e1e61b100eec3c0a5d7398a0b7080fc672298d70de2437a9370bbb66a7f",
}


def reconcile(data, policy):
    v = data["validation"]
    outcome = v["policies"][policy]
    c = outcome["counts"]
    known, unknown = c["known"], c["unknown"]
    missed = sum(row.get("no_detection", 0) for row in v["conditions"].values())
    km, um = c.get("known_failure", 0), c.get("unknown_failure", 0)
    # These inferences require every acquired known rank 1, no deferrals,
    # no wrong-person prompts and all unscored cases accounted for by detection.
    if (km + um != missed or v["rank1"] != known - km or c["ambiguous"]
            or c["wrong_known"] or c["unknown_suggested"] or c["review"] != c["correct"]):
        raise ValueError("R2 reconstruction assumptions do not hold")
    cut = outcome["thresholds"]["possible"]
    _, fp, fn, *_ = next(row for row in v["pairs"]["rows"] if row[0] == cut)
    timings = v["timings_ms"]
    return {
        "pipeline": data["pipeline"], "fingerprint": data["fingerprint"],
        "source_calibration_sha256": data["calibration_sha256"],
        "policy": outcome["thresholds"], "enrollment": v["enrollment"],
        "conditions": v["conditions"], "detected": known + unknown - missed, "all": known + unknown,
        "extra_boxes": sum(row["extra"] for row in v["conditions"].values()),
        "known": known, "rank1": v["rank1"], "rank5": v["rank5"],
        "known_no_detection": km, "known_threshold_rejections": known - km - c["correct"],
        "correct": c["correct"], "wrong_known": c["wrong_known"], "deferrals": c["ambiguous"],
        "unknown": unknown, "unknown_no_detection": um, "unknown_scored_rejections": unknown - um,
        "fnir": outcome["fnir"], "fpir": outcome["fpir"],
        "fmr": {"errors": fp, "n": v["scores"]["impostor"]["n"]},
        "fnmr": {"errors": fn, "n": v["scores"]["genuine"]["n"]},
        "evaluator_review": c["review"], "check_primary_inferred": c["review"] - c.get("possible", 0),
        "peak_mib": data["peak_mib"], "all_ms": timings["total_recognize_ms"],
        "successful_ms": timings["total_recognize_ms"] if missed == 0 else None,
        "embedding_stage_ms": timings["embed_ms"],
    }


def load(directory):
    for name, expected in EXPECTED.items():
        if digest(directory / name) != expected:
            raise ValueError("Expected Revision 2 Git blob bytes")
    paired, diagnostic = [json.loads((directory / name).read_bytes()) for name in EXPECTED]
    return {"source": "e895ae7a866cd6ac2b267407d912be1f54763059", "runtime": paired["runtime"],
            "baseline": reconcile(paired["baseline"], "current"),
            "candidate_090": reconcile(paired["candidate"], "conservative"),
            "exploratory_080": reconcile(diagnostic, "conservative")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(load(parser.parse_args().directory), indent=2, allow_nan=False))
