"""Archive re-analysis checks. Standard library only; synthetic counts, no participant data."""

import hashlib
import json
import os
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
import archive_audit as audit  # noqa: E402

POSSIBLE, MARGIN = .47, .21


def simulate(rng):
    """Mirror validate.measure: distinct-person top five, best reference per person."""
    known = [rng.choice((0, 0, 1, 1, 2)) for _ in range(rng.randint(3, 9))]
    distractors = [rng.randint(1, 2) for _ in range(rng.randint(1, 6))]
    refs = {f"k{i}": n for i, n in enumerate(known)} | {f"d{i}": n for i, n in enumerate(distractors)}
    enrolled = [p for p, n in refs.items() if n]
    totals = dict(detected=0, rank1=0, rank5=0, correct=0, defer=0, wrong=0, low=0, genuine=0, unenrolled=0)
    for person, count in refs.items():
        if not person.startswith("k"):
            continue
        for _ in range(rng.randint(3, 8)):
            if rng.random() < .2:
                continue
            totals["detected"] += 1
            totals["unenrolled"] += int(count == 0)
            best = {}
            for other in enrolled:
                genuine = other == person
                for _ in range(refs[other]):
                    score = rng.uniform(.2, .95) if genuine else rng.uniform(-.1, .62)
                    if genuine:
                        totals["genuine"] += 1
                        totals["low"] += int(score < POSSIBLE)
                    best[other] = max(best.get(other, -1.), score)
            ranked = sorted(best.items(), key=lambda item: -item[1])[:5]
            ids = [p for p, _ in ranked]
            rank = ids.index(person) + 1 if person in ids else None
            totals["rank1"] += int(rank == 1)
            totals["rank5"] += int(rank is not None)
            top = ranked[0][1] if ranked else None
            gap = ranked[0][1] - ranked[1][1] if len(ranked) > 1 else None
            if top is None or top < POSSIBLE:
                continue
            if gap is None or gap < MARGIN:
                totals["defer"] += 1
            elif rank == 1:
                totals["correct"] += 1
            else:
                totals["wrong"] += 1
    return totals


def test_unenrolled_bounds_always_contain_the_true_count():
    rng = random.Random(218)
    tight = 0
    for _ in range(4000):
        t = simulate(rng)
        if not t["detected"]:
            continue
        lo, hi = audit.unenrolled_detected_bounds(
            t["detected"], t["rank1"], t["rank5"], t["correct"], t["defer"], t["wrong"], t["low"], t["genuine"])
        assert lo <= t["unenrolled"] <= hi
        tight += lo == hi
    assert tight > 100


def test_inconsistent_rank_aggregates_are_refused():
    with pytest.raises(ValueError):
        audit.unenrolled_detected_bounds(10, 5, 4, 3, 0, 0, 5, 10)
    with pytest.raises(ValueError):
        audit.unenrolled_detected_bounds(10, 8, 8, 2, 0, 0, 1, 10)


def test_exact_bounds_and_zero_event_requirement():
    assert audit.zero_event_trials() == 2995
    assert audit.upper(0, 2995) <= .001 < audit.upper(0, 2994)
    assert audit.upper(0, 100) == pytest.approx(1 - .05 ** (1 / 100), abs=1e-9)
    lo, hi = audit.interval(6, 173)
    assert 0 < lo < 6 / 173 < hi < .1
    assert audit.lower(0, 10) == 0 and audit.upper(10, 10) == 1
    with pytest.raises(ValueError):
        audit.upper(3, 2)


def test_crlf_only_checksums_are_distinguished(tmp_path):
    lf = b'{"a": 1,\n "b": 2}'
    (tmp_path / "lf.json").write_bytes(lf)
    (tmp_path / "exact.json").write_bytes(b"x\n")
    (tmp_path / "bad.json").write_bytes(b"y\n")
    sums = [hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest() + "  lf.json",
            hashlib.sha256(b"x\n").hexdigest() + "  exact.json",
            "0" * 64 + "  bad.json", "1" * 64 + "  gone.json"]
    (tmp_path / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    assert audit.checksum_status(tmp_path) == {
        "lf.json": "crlf_only", "exact.json": "exact", "bad.json": "mismatch", "gone.json": "missing"}


def _run(**overrides):
    run = {
        "enrollment": {"attempted": 10, "confirmed": 8, "people_attempted": 8, "enrolled_people": 7},
        "pairs": {"fmr_n": 400, "fmr_errors": 1, "fnmr_n": 30, "fnmr_errors": 2},
        "total": {"detected": 50, "rank1": 25, "rank5": 25, "extra": 4},
        "conditions": {"tilted": {"detected": 20, "known_missed": 5, "unknown_missed": 3, "extra": 4,
                                  "unknown_strong": 0}},
        "all_ms": {"n": 58, "p50": 150., "p95": 170.}, "all_labels_scored_ms": {"n": 50, "p50": 151.},
        "peak_mib": 500.,
    }
    for name in audit.POLICIES:
        run[name] = {"thresholds": {}, "counts": {"known": 30, "known_unscored": 2, "correct": 23,
                                                  "known_defer": 0, "wrong_known": 0, "review": 24,
                                                  "unknown_strong": 1},
                     "fnir": {"errors": 7, "n": 30}, "fpir": {"errors": 1, "n": 28},
                     "index_search_fpir": {"errors": 0, "n": 5}}
    run.update(overrides)
    return run


def test_funnel_attribution_is_exhaustive_without_double_counting():
    result = audit.funnel(dict(_run(), known_people=6), photos_per_identity=10)
    assert result["label_detected"] == 28
    lo, hi = result["detected_unenrolled_bounds"]
    # Two genuine pairs below Possible are fully used by the two rank-1 rejections.
    assert (lo, hi) == (3, 3)
    first = result["attribution_enrollment_first"]
    for side in (0, 1):
        assert first["unavailable_reference"][side] + first["detection_enrolled"][1 - side] \
            + first["recognition_enrolled"][1 - side] == first["total"] == 7
    assert result["enrolled_known_people_bounds"] == [5, 5]


def test_detection_bounds_use_unmatched_boxes_per_condition():
    result = audit.detection(_run())
    row = result["conditions"]["tilted"]
    assert row["misses_possibly_box_rule"] == 4 and row["misses_without_any_box_lower_bound"] == 4
    assert result["photos_with_unmatched_label"] == 8
    assert result["acquisition_bounds"] == [round(20 / 28, 4), round(24 / 28, 4)]


def test_nested_gallery_requires_identical_probes_and_quarantines_new_errors():
    small = _run()
    large = _run(enrollment=dict(small["enrollment"], confirmed=10, people_attempted=10, enrolled_people=9),
                 pairs=dict(small["pairs"], fmr_n=500, fmr_errors=3))
    large["evaluator"] = dict(large["evaluator"], fpir={"errors": 3, "n": 28},
                              counts=dict(large["evaluator"]["counts"], unknown_strong=3))
    large["conditions"] = {"tilted": dict(small["conditions"]["tilted"], unknown_strong=2)}
    result = audit.nested(small, large)
    assert result["added_false_unknown_suggestions"] == result["added_impostor_pairs_at_or_above_possible"] == 2
    assert result["each_new_false_suggestion_has_one_new_high_pair"]
    assert result["fpir_large_gallery_quarantined"]["errors"] == 1
    assert result["fpir_large_gallery_quarantined"]["n"] == 26
    with pytest.raises(ValueError):
        audit.nested(small, _run(enrollment=dict(small["enrollment"], confirmed=9)))


@pytest.mark.skipif(not os.environ.get("SENTRIFACE_PHASE2_SUMMARY"),
                    reason="Set to the archived 2026-12-21-windows-consolidated/summary.json")
def test_archived_consolidated_summary_reproduces_recorded_findings():
    result = audit.build(json.loads(Path(os.environ["SENTRIFACE_PHASE2_SUMMARY"]).read_bytes()))
    mapir = result["historical_mapir"]
    assert [mapir[a]["correct"] for a in ("baseline", "candidate_090", "exploratory_080")] == [62, 44, 52]
    pics = result["cohorts"]["pics_2d_colour"]
    for arm in ("candidate_090", "exploratory_080"):
        row = pics["funnel"][f"validation-77-{arm}"]
        assert row["fnir"]["errors"] == 99 and row["known_probes"] == 228
        assert row["detected_unenrolled_bounds"] == [53, 56]
        assert row["enrolled_known_people_bounds"] == [25, 30]
    nested = pics["nested"]["validation-77-candidate_090"]
    assert nested["added_false_unknown_suggestions"] == 10 and nested["added_impostor_pairs"] == 379 * 31
    assert nested["fpir_large_gallery_quarantined"]["errors"] == 1
    assert pics["funnel"]["calibration-23-candidate_090"]["detected_unenrolled_bounds"] == [5, 5]
    rows = pics["runs"]["validation-77-candidate_090"]["conditions"]
    assert [rows[c]["fnir"]["errors"] for c in ("extreme", "tilted", "moderate")] == [11, 56, 1]
    assert rows["moderate"]["fpir"]["errors"] == 11 and rows["appearance"]["fpir"] is None
    muct = result["cohorts"]["muct"]["policies"]["validation-97-candidate_090"]["guard_effect"]
    assert muct["false_suggestions_prevented_vs_possible"] == 6 and muct["correct_deferred_vs_possible"] == 0
    assert result["wrong_known_validation"]["total_known"] == 542
