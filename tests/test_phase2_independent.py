"""Prospective gallery, sampling and uncertainty tests. No photographic data."""

import json
import math
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
import validate  # noqa: E402
from operating_points import Probe, cluster_interval  # noqa: E402
from trial import Scores, components, gallery_plan, select_gallery, summarize, upper95  # noqa: E402


def photo(role, *ids):
    return {"faces": [{"id": key, "role": role} for key in ids]}


def test_locked_nested_gallery_keeps_same_probes_and_all_known_references():
    gallery = [photo("gallery", str(i)) for i in range(52)] + [photo("gallery", "51")]
    probes = [photo("known", "51", "50"), photo("unknown", "other")]
    photos = gallery + probes
    sizes = gallery_plan(photos)
    assert list(sizes) == [10, 50, 52]
    assert sizes[10] < sizes[50] < sizes[52]
    assert sizes[10] == {"51", "50", *map(str, range(8))}
    assert select_gallery(photos, None) == photos
    small = select_gallery(photos, 10)
    assert small[-2:] == probes and len(small) == 13
    with pytest.raises(ValueError, match="locked plan"):
        select_gallery(photos, 3)
    with pytest.raises(ValueError, match="gallery attempt"):
        gallery_plan(probes)


def test_dispositions_and_transitive_shared_capture_clusters():
    photos = [photo("unknown", "a", "b"), photo("unknown", "c", "d"), photo("unknown", "b", "c"),
              photo("unknown", "e"), photo("known", "k")]
    clusters = components(photos)
    assert len(set(clusters.values())) == 3
    probes = [Probe("a", False), Probe("b", False, None, .58, .05),
              Probe("e", False, None, .48, .23), Probe("k", True, 1, .51, .3)]
    result = summarize(probes, validate.CANDIDATE, clusters)
    assert result["evaluator"]["fpir"]["components"] == 2
    assert result["evaluator"]["counts"]["unknown_defer"] == 1
    assert result["evaluator"]["scored_only"]["fpir"] == {"n": 2, "errors": 1}
    assert result["possible_without_guard"]["fpir"]["errors"] == 2
    assert result["check_primary"]["fnir"]["errors"] == 1
    assert result["check_primary"]["fpir"]["errors"] == 1
    assert result["evaluator"]["index_search_fpir"] == {"n": 2, "errors": 1, "upper95": None}
    verified = summarize(probes, validate.CANDIDATE, clusters, independent=True)
    assert verified["check_primary"]["index_search_fpir"]["errors"] == 0
    assert verified["check_primary"]["index_search_fpir"]["upper95"] == pytest.approx(1 - math.sqrt(.05))
    assert "identity" not in json.dumps(result)


def test_exact_upper_limit_and_no_false_precision():
    assert upper95(0, 0) is None
    assert upper95(0, 2995) < .001 < upper95(0, 2994)
    assert upper95(1, 2) == pytest.approx(math.sqrt(.95))
    assert upper95(2, 2) == 1.
    with pytest.raises(ValueError):
        upper95(3, 2)
    report = summarize([Probe("u", False, None, .3, .01)] * 3000, validate.CANDIDATE,
                       {"u": "group"}, independent=True)["evaluator"]
    assert report["index_search_fpir"] == {"errors": 0, "n": 1, "upper95": .95}
    assert report["fpir"]["component_bootstrap_95"] is None


def test_bounded_bootstrap_preserves_original_draw_order():
    errors = {str(i): [i % 2, 1, 0][:1 + i % 3] for i in range(33)}
    rows = np.array([(sum(values), len(values)) for values in errors.values()])
    draws = np.random.default_rng(177).integers(len(rows), size=(2000, len(rows)))
    totals = rows[draws].sum(axis=1)
    expected = np.percentile(totals[:, 0] / totals[:, 1], [2.5, 97.5]).round(4).tolist()
    assert cluster_interval(errors) == expected


def test_pair_histograms_use_archived_bin_edges_and_normalized_range():
    scores = Scores()
    points = np.linspace(-1, 1, 41)
    for point in points:
        scores.add(point)
    assert scores.export()["bins_from_minus_one_width_0.05"] == np.histogram(points, 40, (-1, 1))[0].tolist()
    assert scores.export()["n"] == 41
    for value in (1.1, np.nan):
        with pytest.raises(ValueError):
            scores.add(value)


def test_preregistered_policy_and_distinct_calibration_artifacts():
    arms = json.loads(validate.SPEC.read_bytes())["arms"]
    for name, (space, policy) in validate.CONFIGS.items():
        assert arms[name]["fingerprint"] == space
        assert arms[name]["policy"] == asdict(policy)
    assert arms["exploratory_080"]["pipeline"]["detector_confidence"] == .8
    assert arms["candidate_090"]["pipeline"]["detector_confidence"] == .9
    assert len({arm["trial_calibration_sha256"] for arm in arms.values()}) == 3
    assert arms["exploratory_080"]["source_calibration_sha256"] != arms["exploratory_080"]["trial_calibration_sha256"]


def test_r2_diagnostic_rebind_uses_original_evaluation_profile():
    from trial_record import diagnostic_hash

    arm = json.loads(validate.SPEC.read_bytes())["arms"]["exploratory_080"]
    assert diagnostic_hash(arm["fingerprint"]) == arm["source_calibration_sha256"]
    assert diagnostic_hash(arm["fingerprint"]) != arm["trial_calibration_sha256"]
