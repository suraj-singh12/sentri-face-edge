"""Reconcile R2 with the prospective registration. Never convert controls to trial results."""

import argparse
import hashlib
import json
from pathlib import Path

from benchmark import digest
from reconcile import load
from trial import upper95
from validate import QA, SPEC


def diagnostic_hash(space):
    # Reconstruct the exact diagnostic.py serialization, which started from evaluation v1.
    profile = json.loads((QA.parents[1] / "models" / "phase2-evaluation-v1.json").read_bytes())
    profile.update(embedding_space_id=space, calibration_version="diagnostic-080-v1")
    return hashlib.sha256(json.dumps(profile, sort_keys=True).encode()).hexdigest()


def record(directory):
    historic = load(directory)
    paired = json.loads((directory / "comparison.json").read_bytes())
    diagnostic = json.loads((directory / "diagnostic-080.json").read_bytes())
    frozen = json.loads(SPEC.read_bytes())
    if diagnostic_hash(diagnostic["fingerprint"]) != diagnostic["calibration_sha256"]:
        raise ValueError("R2 diagnostic source bytes disagree")
    for name, data in (("baseline", paired["baseline"]), ("candidate_090", paired["candidate"]),
                       ("exploratory_080", diagnostic)):
        row = historic[name]
        arm = frozen["arms"][name]
        if any(row[k] != arm[k] for k in ("fingerprint", "pipeline", "source_calibration_sha256", "policy")):
            raise ValueError("Preregistered arm diverges from the R2 record")
        policy = "current" if name == "baseline" else "conservative"
        for split in ("calibration", "validation"):
            if data[split]["policies"][policy]["thresholds"] != arm["policy"]:
                raise ValueError("Partition thresholds differ from registration")
        # Reconcile already aggregated R2 tiers only. No new inference or threshold sweep.
        row["scores"] = {k: data["validation"]["scores"][k] for k in ("genuine", "impostor", "unknown_top")}
        row["check_primary_fnir_inferred"] = {
            "errors": row["known"] - row["check_primary_inferred"], "n": row["known"]}
        row["possible_before_guard"] = row["evaluator_review"]
        row["unknown_scored_fpir"] = {"errors": 0, "n": row["unknown_scored_rejections"]}
        row["early_exit_ms"] = None
    return {
        "registration_sha256": digest(SPEC),
        "independent_photographic_trial": {"status": "blocked", "partitions": None, "results": None,
                                           "blockers": [211, 212], "new_participant_data_bytes": 0},
        "historical_windows_only": historic,
        "planning_only": {"independent_zero_error_searches_required": 2995,
                          "hypothetical_upper95_if_24_independent": upper95(0, 24),
                          "any_error_per_person_upper95_if_two_independent": upper95(0, 2),
                          "known_successes_required_at_n65": 62},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("r2", type=Path)
    print(json.dumps(record(parser.parse_args().r2), indent=2, allow_nan=False))
