"""Re-derive Phase 2 findings from archived public aggregates only.

Standard library only. The input is the sanitized consolidated summary.json
already on the evidence branch. No photographs, identities, vectors or
individual scores are needed or produced. Every number is either copied from
the archive or derived from it with the bounds documented below. Derived
bounds are not new measurements and never replace the frozen results.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

POLICIES = ("evaluator", "possible_without_guard", "check_primary")


# Exact binomial helpers. Independence is assumed, which the photographic
# cohorts do not satisfy, so these are optimistic and shown beside the
# archived identity-cluster bootstrap intervals rather than instead of them.
def _cdf(k, n, p):
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0 if k < n else 1.0
    logs = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
            + i * math.log(p) + (n - i) * math.log1p(-p) for i in range(k + 1)]
    top = max(logs)
    return min(1.0, math.exp(top) * sum(math.exp(v - top) for v in logs))


def upper(k, n, alpha=.05):
    """One-sided exact upper bound for k events in n independent trials."""
    if not 0 <= k <= n or n == 0:
        raise ValueError("Invalid binomial counts")
    if k == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if _cdf(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def lower(k, n, alpha=.05):
    if not 0 <= k <= n or n == 0:
        raise ValueError("Invalid binomial counts")
    return 0.0 if k == 0 else 1.0 - upper(n - k, n, alpha)


def interval(k, n):
    """Two-sided 95% Clopper-Pearson interval."""
    return [round(lower(k, n, .025), 4), round(upper(k, n, .025), 4)]


def zero_event_trials(bound=.001, alpha=.05):
    """Independent error-free trials needed for a one-sided upper bound."""
    return math.ceil(math.log(alpha) / math.log1p(-bound))


def rate(k, n):
    return {"errors": k, "n": n, "rate": round(k / n, 6) if n else None,
            "exact_95": interval(k, n) if n else None,
            "upper_one_sided_95": round(upper(k, n), 6) if n else None}


def checksum_status(directory):
    """Compare SHA256SUMS with the blob bytes and with CRLF-expanded bytes."""
    directory = Path(directory)
    result = {}
    for line in (directory / "SHA256SUMS").read_text().splitlines():
        if not line.strip():
            continue
        expected, name = line.split()[0], line.split()[-1].lstrip("*")
        path = directory / name
        if not path.is_file():
            result[name] = "missing"
            continue
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() == expected:
            result[name] = "exact"
        elif b"\r\n" not in data and hashlib.sha256(data.replace(b"\n", b"\r\n")).hexdigest() == expected:
            result[name] = "crlf_only"
        else:
            result[name] = "mismatch"
    return result


def unenrolled_detected_bounds(detected, rank1, rank5, correct, defer, wrong, low_pairs, genuine_pairs):
    """Bound detected known probes whose identity has no confirmed reference.

    An unenrolled identity can never appear in the ranked list. Probes ranked
    2-5 therefore belong to enrolled identities. A rejected probe of an
    enrolled identity contributes at least one genuine pair below Possible, so
    the archived genuine-pair error count caps how many detected probes of
    enrolled identities can sit outside rank 1. Each detected probe of an
    enrolled identity also contributes at least one genuine pair.
    """
    if not 0 <= correct <= rank1 <= rank5 <= detected:
        raise ValueError("Inconsistent ranking aggregates")
    outside = detected - rank1
    most = None
    for rank1_deferred in range(min(defer, rank1 - correct) + 1):
        rank1_rejected = rank1 - correct - rank1_deferred
        if rank1_rejected > low_pairs:
            continue
        enrolled_outside = (low_pairs - rank1_rejected) + (defer - rank1_deferred) + wrong
        most = enrolled_outside if most is None else max(most, enrolled_outside)
    if most is None:
        raise ValueError("Genuine pair errors cannot explain the rank-1 rejections")
    low = max(0, outside - min(outside, most), detected - genuine_pairs)
    high = detected - rank5
    if low > high:
        raise ValueError("Inconsistent aggregates")
    return low, high


def funnel(run, smallest=None, photos_per_identity=10):
    """Known-probe funnel with enrollment, detection and recognition separated."""
    counts = run["evaluator"]["counts"]
    total, enrollment, pairs = run["total"], run["enrollment"], run["pairs"]
    known = counts["known"]
    unscored = counts.get("known_unscored", 0)
    detected = known - unscored
    correct = counts["correct"]
    lo, hi = unenrolled_detected_bounds(
        detected, total["rank1"], total["rank5"], correct, counts.get("known_defer", 0),
        counts.get("wrong_known", 0), pairs["fnmr_errors"], pairs["fnmr_n"],
    )
    errors = known - correct
    unenrolled_people = enrollment["people_attempted"] - enrollment["enrolled_people"]
    ceiling = unenrolled_people
    if smallest is not None:
        # Known people come first in every nested gallery, so the smallest
        # gallery already contains every unenrolled known identity.
        ceiling = smallest["enrollment"]["people_attempted"] - smallest["enrollment"]["enrolled_people"]
    per_identity = photos_per_identity - 1
    known_people = run.get("known_people")
    least_unenrolled = math.ceil(lo / per_identity) if lo else 0
    result = {
        "known_probes": known,
        "label_missed": unscored,
        "label_detected": detected,
        "rank1": total["rank1"],
        "rank5": total["rank5"],
        "correct_permitted": correct,
        "wrong_known": counts.get("wrong_known", 0),
        "fnir": rate(errors, known),
        "detected_unenrolled_bounds": [lo, hi],
        "detected_enrolled_bounds": [detected - hi, detected - lo],
        "recognition_among_enrolled_detected_bounds": [
            round(correct / (detected - lo), 4) if detected - lo else None,
            round(correct / (detected - hi), 4) if detected - hi else None,
        ],
        # Hierarchical attribution, enrollment first. Probes of unenrolled
        # identities that also lacked a detection are assigned to enrollment
        # only when they are known to be unenrolled, hence the open interval.
        "attribution_enrollment_first": {
            "unavailable_reference": [lo, hi + unscored],
            "detection_enrolled": [0, unscored],
            "recognition_enrolled": [detected - hi - correct, detected - lo - correct],
            "total": errors,
        },
        "attribution_detection_first": {
            "detection": unscored,
            "unavailable_reference_detected": [lo, hi],
            "recognition_enrolled": [detected - hi - correct, detected - lo - correct],
            "total": errors,
        },
        "fnir_points_explained_by_unavailable_reference": [
            round(100 * lo / known, 2), round(100 * (hi + unscored) / known, 2)],
        "unenrolled_people_in_gallery": unenrolled_people,
        "unenrolled_known_people_bounds": [least_unenrolled, min(ceiling, known_people or ceiling)],
    }
    if known_people is not None:
        result["enrolled_known_people_bounds"] = [
            known_people - result["unenrolled_known_people_bounds"][1],
            known_people - least_unenrolled]
    return result


def detection(run):
    """Unmatched boxes per condition bound the misses that may be box-rule penalties."""
    rows = {}
    labels = matched = penalized = 0
    for condition, counts in sorted(run["conditions"].items()):
        missed = counts.get("known_missed", 0) + counts.get("unknown_missed", 0)
        found = counts.get("detected", 0)
        extra = counts.get("extra", 0)
        rows[condition] = {"labels": found + missed, "matched": found, "missed": missed,
                           "unmatched_boxes": extra, "unmatched_boxes_with_suggestion": counts.get("extra_primary", 0),
                           "misses_possibly_box_rule": min(missed, extra),
                           "misses_without_any_box_lower_bound": max(0, missed - extra)}
        labels += found + missed
        matched += found
        penalized += min(missed, extra)
    scored = run.get("all_labels_scored_ms", {}).get("n")
    return {"conditions": rows, "labels": labels, "matched_iou50": matched,
            "photos_with_unmatched_label": None if scored is None else run["all_ms"]["n"] - scored,
            "acquisition_bounds": [round(matched / labels, 4), round((matched + penalized) / labels, 4)],
            "matched_rate": rate(matched, labels)}


def policies(run):
    rows = {}
    for name in POLICIES:
        counts = run[name]["counts"]
        rows[name] = {
            "thresholds": run[name]["thresholds"],
            "correct": counts.get("correct", 0),
            "wrong_known": counts.get("wrong_known", 0),
            "false_unknown_suggestions": run[name]["fpir"]["errors"],
            "unknown": run[name]["fpir"]["n"],
            "known_deferred": counts.get("known_defer", 0),
            "unknown_deferred": counts.get("unknown_defer", 0),
            "operator_reviews": counts.get("review", 0),
            "fnir": rate(run[name]["fnir"]["errors"], run[name]["fnir"]["n"]),
            "fpir": rate(run[name]["fpir"]["errors"], run[name]["fpir"]["n"]),
            "component_bootstrap_fpir": run[name]["fpir"].get("component_bootstrap_95"),
        }
    guard, queue, check = (rows[k] for k in POLICIES)
    rows["guard_effect"] = {
        "false_suggestions_prevented_vs_possible": queue["false_unknown_suggestions"] - guard["false_unknown_suggestions"],
        "correct_deferred_vs_possible": queue["correct"] - guard["correct"],
        "false_suggestions_prevented_vs_check": check["false_unknown_suggestions"] - guard["false_unknown_suggestions"],
        "correct_difference_vs_check": guard["correct"] - check["correct"],
        "extra_reviews_vs_check": guard["operator_reviews"] - check["operator_reviews"],
    }
    return rows


def nested(small, large):
    """What changed when only gallery-only distractors were added."""
    refs = large["enrollment"]["confirmed"] - small["enrollment"]["confirmed"]
    probes = large["total"]["detected"]
    added_pairs = large["pairs"]["fmr_n"] - small["pairs"]["fmr_n"]
    if added_pairs != probes * refs:
        raise ValueError("Nested galleries must keep identical probes")
    fp = large["evaluator"]["fpir"]["errors"] - small["evaluator"]["fpir"]["errors"]
    n = large["evaluator"]["fpir"]["n"]
    high = large["pairs"]["fmr_errors"] - small["pairs"]["fmr_errors"]
    conditions = {}
    for condition, counts in large["conditions"].items():
        before = small["conditions"].get(condition, {})
        delta = counts.get("unknown_strong", 0) - before.get("unknown_strong", 0)
        if delta:
            conditions[condition] = delta
    errors = large["evaluator"]["fpir"]["errors"]
    return {
        "added_gallery_people": large["enrollment"]["people_attempted"] - small["enrollment"]["people_attempted"],
        "added_enrolled_people": large["enrollment"]["enrolled_people"] - small["enrollment"]["enrolled_people"],
        "added_confirmed_references": refs,
        "added_impostor_pairs": added_pairs,
        "added_impostor_pairs_at_or_above_possible": high,
        "added_false_unknown_suggestions": fp,
        "added_strong_unknown_suggestions": large["evaluator"]["counts"].get("unknown_strong", 0)
        - small["evaluator"]["counts"].get("unknown_strong", 0),
        "added_index_search_errors": large["evaluator"]["index_search_fpir"]["errors"]
        - small["evaluator"]["index_search_fpir"]["errors"],
        "known_correct_change": large["evaluator"]["counts"]["correct"] - small["evaluator"]["counts"]["correct"],
        "strong_unknown_change_by_condition": conditions,
        "each_new_false_suggestion_has_one_new_high_pair": high == fp,
        "fpir_small_gallery": rate(small["evaluator"]["fpir"]["errors"], small["evaluator"]["fpir"]["n"]),
        "fpir_large_gallery_original": rate(errors, n),
        "fpir_large_gallery_quarantined": rate(errors - fp, n - fp),
    }


def arm_difference(first, second):
    keys = ("detected", "extra", "rank1", "correct")
    out = {k: second["total"].get(k, 0) - first["total"].get(k, 0) for k in keys if k != "correct"}
    out["correct"] = second["evaluator"]["counts"]["correct"] - first["evaluator"]["counts"]["correct"]
    out["fpir_errors"] = second["evaluator"]["fpir"]["errors"] - first["evaluator"]["fpir"]["errors"]
    out["references_confirmed"] = second["enrollment"]["confirmed"] - first["enrollment"]["confirmed"]
    out["p50_ms"] = round(second["all_ms"]["p50"] - first["all_ms"]["p50"], 2)
    out["p95_ms"] = round(second["all_ms"]["p95"] - first["all_ms"]["p95"], 2)
    out["peak_mib"] = round(second["peak_mib"] - first["peak_mib"], 2)
    return out


def by_condition(run):
    rows = {}
    for condition, report in sorted(run["policies_by_condition"].items()):
        evaluator = report["evaluator"]
        rows[condition] = {"fnir": rate(evaluator["fnir"]["errors"], evaluator["fnir"]["n"]) if evaluator["fnir"]["n"]
                           else None,
                           "fpir": rate(evaluator["fpir"]["errors"], evaluator["fpir"]["n"]) if evaluator["fpir"]["n"]
                           else None}
    return rows


def run_row(run):
    e, ev = run["enrollment"], run["evaluator"]
    return {
        "conditions": by_condition(run),
        "references": [e.get("confirmed", 0), e["attempted"]],
        "quality_failed": e.get("quality_failed", 0),
        "localization_failed": e.get("localization_failed", 0),
        "people_enrolled": [e["enrolled_people"], e["people_attempted"]],
        "labels_matched": [run["detection_excluding_input_errors"]["found"], run["detection_excluding_input_errors"]["n"]],
        "detection_component_bootstrap": run["detection_excluding_input_errors"].get("component_bootstrap_95"),
        "correct": ev["counts"]["correct"],
        "known": ev["fnir"]["n"],
        "fnir": rate(ev["fnir"]["errors"], ev["fnir"]["n"]),
        "fnir_component_bootstrap": ev["fnir"].get("component_bootstrap_95"),
        "fpir": rate(ev["fpir"]["errors"], ev["fpir"]["n"]),
        "fpir_component_bootstrap": ev["fpir"].get("component_bootstrap_95"),
        "index_search_fpir": ev["index_search_fpir"],
        "wrong_known": ev["counts"].get("wrong_known", 0),
        "p50_ms": round(run["all_ms"]["p50"], 1),
        "p95_ms": round(run["all_ms"]["p95"], 1),
        "completed_search_p50_ms": round(run["all_labels_scored_ms"]["p50"], 1),
        "completed_search_n": run["all_labels_scored_ms"]["n"],
        "peak_mib": run["peak_mib"],
    }


def build(summary):
    out = {"source": {"date_utc": summary["date_utc"], "branch": summary["branch"],
                      "recommendation": summary["recommendation"]},
           "historical_mapir": {}, "cohorts": {}}
    for arm, row in summary["historical_mapir"].items():
        out["historical_mapir"][arm] = {
            "located": [row["detected"], row["all"]],
            "correct": row["known"] - row["fnir"]["errors"], "known": row["known"],
            "fnir": rate(row["fnir"]["errors"], row["fnir"]["n"]),
            "fpir": rate(row["fpir"]["errors"], row["fpir"]["n"]),
            "wrong_known": row["wrong_known"], "p50_ms": row["all_ms"]["p50"], "peak_mib": row["peak_mib"]}
    for cohort in ("muct", "pics_2d_colour"):
        data = summary[cohort]
        runs = data["runs"]
        inventory = data["inventory"]
        cohort_out = {"source": data["source"], "inventory": inventory, "runs": {}, "funnel": {},
                      "detection": {}, "policies": {}, "nested": {}, "arms": {}}
        for name, run in runs.items():
            cohort_out["runs"][name] = run_row(run)
            cohort_out["policies"][name] = policies(run)
            cohort_out["detection"][name] = detection(run)
            split, size, arm = name.split("-", 2)
            sizes = sorted(int(n.split("-")[1]) for n in runs if n.startswith(split + "-") and n.endswith(arm))
            smallest = runs[f"{split}-{sizes[0]}-{arm}"]
            # Copy the archived person count without altering the run record.
            scoped = dict(run, known_people=inventory[split]["known"]["people"])
            cohort_out["funnel"][name] = funnel(scoped, smallest)
            if int(size) != sizes[0]:
                cohort_out["nested"][name] = nested(smallest, run)
            if arm == "exploratory_080":
                cohort_out["arms"][f"{split}-{size}"] = arm_difference(runs[f"{split}-{size}-candidate_090"], run)
        out["cohorts"][cohort] = cohort_out
    known = {"mapir": summary["historical_mapir"]["candidate_090"]["known"]}
    wrong = {"mapir": max(r["wrong_known"] for r in summary["historical_mapir"].values())}
    for cohort in ("muct", "pics_2d_colour"):
        primary = [r for n, r in summary[cohort]["runs"].items() if n.startswith("validation") and r.get("primary_gallery")]
        known[cohort] = primary[0]["evaluator"]["fnir"]["n"]
        wrong[cohort] = max(r["evaluator"]["counts"].get("wrong_known", 0) for r in summary[cohort]["runs"].values())
    out["wrong_known_validation"] = {"known_probes": known, "total_known": sum(known.values()),
                                     "wrong_known_max_per_cohort": wrong}
    out["zero_event_trials_for_0.1pct"] = zero_event_trials()
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path, help="Archived consolidated summary.json")
    parser.add_argument("--checksums", type=Path, action="append", default=[],
                        help="Archived evidence directory to verify; repeatable")
    args = parser.parse_args()
    result = build(json.loads(args.summary.read_bytes()))
    result["checksums"] = {path.name: checksum_status(path) for path in args.checksums}
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
