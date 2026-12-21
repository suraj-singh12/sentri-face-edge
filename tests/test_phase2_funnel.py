"""Funnel stage assignment and secondary box diagnostic. Standard library only."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
import funnel  # noqa: E402


def test_iou_and_containment_rules():
    assert funnel.iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1
    assert funnel.iou((0, 0, 10, 10), (20, 20, 5, 5)) == 0
    assert funnel.iou((0, 0, 0, 0), (0, 0, 0, 0)) == 0
    # A tight detector box inside a large square label fails IoU .50 but is contained.
    tight, label = (30, 30, 40, 50), (0, 0, 100, 100)
    assert funnel.iou(tight, label) < .5
    assert funnel.contained(tight, label)
    assert not funnel.contained((90, 90, 40, 40), label)
    assert not funnel.contained((0, 0, 0, 0), label)


def test_every_probe_has_one_primary_stage_and_overlaps_are_separate():
    tracker = funnel.Funnel(enrolled={"p1", "p2"}, band={"p1": 2, "p2": 2, "d1": 3})
    # Known, enrolled: correct, wrong person, below Possible, deferred, not retrieved.
    tracker.scored("known", "p1", 1, "strong")
    tracker.scored("known", "p1", 2, "likely")
    tracker.scored("known", "p2", 1, "reject")
    tracker.scored("known", "p2", 1, "defer")
    tracker.scored("known", "p2", None, "reject")
    # Known without any confirmed reference: always unavailable, whatever happens next.
    tracker.scored("known", "p3", None, "reject")
    tracker.missed("known", "p3", (0, 0, 100, 100), [(30, 30, 40, 50)])
    tracker.input_error("known", "p3")
    # Known enrolled label misses: one box disagreement, one with no box.
    tracker.missed("known", "p1", (0, 0, 100, 100), [(30, 30, 40, 50)])
    tracker.missed("known", "p1", (0, 0, 100, 100), [])
    tracker.input_error("known", "p1")
    # Unknown outcomes, including suggestions located by nested gallery band.
    tracker.scored("unknown", None, None, "reject", "u1", "p1")
    tracker.scored("unknown", None, None, "defer", "u1", "p1")
    tracker.scored("unknown", None, None, "strong", "u2", "d1")
    tracker.scored("unknown", None, None, "strong", "u2", "d1")
    tracker.scored("unknown", None, None, "possible", "u3", "p2")
    tracker.scored("unknown", None, None, "strong", "u4", "ghost")
    tracker.missed("unknown", None, (0, 0, 10, 10), [(50, 50, 5, 5)])
    report = tracker.export()
    assert report["known"] == {"unavailable_reference": 3, "input_error": 1, "no_box": 1,
                               "box_disagreement": 1, "not_retrieved": 1, "below_possible": 1,
                               "deferred": 1, "wrong_person": 1, "correct": 1}
    assert sum(report["known"].values()) == 11
    assert report["overlap"] == {"unavailable_reference_and_box_disagreement": 1,
                                 "unavailable_reference_and_input_error": 1,
                                 "unavailable_reference_and_reject": 1}
    assert report["unknown"] == {"input_error": 0, "no_box": 1, "box_disagreement": 0, "rejected": 1,
                                 "deferred": 1, "suggested": 4}
    assert report["unknown_suggestions_by_gallery_band"] == {
        "first_in_gallery_2": 1, "first_in_gallery_3": 2, "unplaced": 1}
    assert report["unknown_suggestion_identity_pairs_by_band"] == {
        "first_in_gallery_2": 1, "first_in_gallery_3": 1, "unplaced": 1}
    assert report["unknown_suggestion_probe_identities"] == 3
    bins = report["missed_label_best_unmatched_iou_bins_width_0.05"]
    # IoU of the contained boxes is 2,000 / 10,000 = .20, the fifth bin.
    assert len(bins) == 10 and sum(bins) == 4 and bins[0] == 2 and bins[4] == 2


def test_secondary_box_outcomes_stay_out_of_the_primary_stages():
    tracker = funnel.Funnel(enrolled={"p1"})
    tracker.missed("known", "p1", (0, 0, 100, 100), [(30, 30, 40, 50)])
    tracker.secondary("known", "p1", 1, "strong")
    tracker.missed("known", "p1", (0, 0, 100, 100), [(30, 30, 40, 50)])
    tracker.secondary("known", "p1", None, "defer")
    tracker.missed("unknown", None, (0, 0, 100, 100), [(30, 30, 40, 50)])
    tracker.secondary("unknown", None, None, "unscored")
    report = tracker.export()
    assert report["known"]["box_disagreement"] == 2 and report["known"]["correct"] == 0
    assert report["box_rule_secondary"]["known"]["correct"] == 1
    assert report["box_rule_secondary"]["known"]["not_retrieved"] == 1
    assert report["box_rule_secondary"]["unknown"] == {"rejected": 1, "deferred": 0, "suggested": 0}


def test_export_contains_counts_only():
    tracker = funnel.Funnel(enrolled={"secret-person"}, band={"secret-person": 5})
    tracker.scored("unknown", None, None, "strong", "secret-probe", "secret-person")
    text = json.dumps(tracker.export())
    assert "secret" not in text


@pytest.mark.parametrize(("plan", "expected"), [
    ({2: {"a", "b"}, 3: {"a", "b", "c"}}, {"A": 2, "B": 2, "C": 3}),
    ({}, {}),
])
def test_bands_use_the_smallest_locked_gallery(plan, expected):
    assert funnel.bands(plan, {"a": "A", "b": "B", "c": "C", "z": "Z"}) == expected
