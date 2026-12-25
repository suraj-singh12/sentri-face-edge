"""Qualification runner contracts, with no private inputs or runtime model dependency."""

import hashlib
import json
import sys
import weakref
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
import compare  # noqa: E402
from benchmark import load_manifest  # noqa: E402
from mapir import face_signature  # noqa: E402
from operating_points import Policy, Probe, evaluate, fit, pair_sweep  # noqa: E402
from sentriface.api_server import _match_policy  # noqa: E402
from sentriface.cli import _apply_similarity_calibration, _phase2_space  # noqa: E402
from sentriface.config import RuntimeConfig  # noqa: E402


def test_validation_loads_after_calibration_engine_is_released(tmp_path, monkeypatch):
    fingerprint, calibration = compare.PINS["baseline"]
    engines = []

    class Engine:
        def __init__(self, config):
            assert all(ref() is None for ref in engines)
            engines.append(weakref.ref(self))
            self.config = config
            self.embedding_space = SimpleNamespace(fingerprint=fingerprint, serialize=lambda: "{}")
            self.callback = self.initialize  # Keep a cycle like a bound service callback.

        def initialize(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(compare, "install_offline_guard", lambda: None)
    monkeypatch.setattr(compare, "digest", lambda path: calibration)
    monkeypatch.setattr(compare, "inventory", lambda path: [])
    monkeypatch.setattr(compare, "build_onnx_engine", Engine)
    monkeypatch.setattr(compare, "enroll", lambda *args: ({}, [], {}))
    monkeypatch.setattr(compare, "measure", lambda *args: ([], {}))
    monkeypatch.setattr(compare, "peak_memory_mib", lambda: 0)
    compare.run("baseline", tmp_path, tmp_path / "manifest.json", tmp_path)
    assert len(engines) == 2
    assert all(ref() is None for ref in engines)


def test_manifest_authority_and_capture_separation(tmp_path):
    manifest = tmp_path / "manifest.json"
    photos = []
    for i in range(2):
        image = tmp_path / f"{i}.jpg"
        image.write_bytes(bytes([i]))
        photos.append({
            "file": image.name, "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
            "reviewed": True, "split": "calibration", "condition": "central",
            "faces": [{"id": "a", "role": ("gallery", "known")[i], "box": [0, 0, 5, 5], "capture": "same"}],
        })
    data = {"photos": photos}
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="authorization"):
        load_manifest(manifest)
    data["biometric_use_authorization"] = {"reviewed": True, "reference": "fixture"}
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="capture"):
        load_manifest(manifest)
    photos[1]["faces"][0]["capture"] = "another"
    photos[1]["split"] = "validation"
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="crosses"):
        load_manifest(manifest)
    photos[1]["split"] = "calibration"
    manifest.write_text(json.dumps(data))
    assert len(load_manifest(manifest)) == 2


def test_perceptual_screen_catches_brightness_copy():
    face = np.random.default_rng(177).integers(0, 200, size=(80, 80), dtype=np.uint8)
    assert face_signature(face) == face_signature(face + 30)


def test_acquisition_failure_wrong_rank_and_abstention_stay_in_denominators():
    probes = [
        Probe("a", True, 1, .8, .5, .3),
        Probe("b", True),
        Probe("b", True, 2, .7, .3, .7),
        Probe("c", False, None, .65, .02, .65),
        Probe("d", False, None, .6, .2, .6),
        Probe("d", False),
    ]
    output = evaluate(probes, Policy(.6, .7, .8, .1))
    assert output["fpir"]["n"] == output["fnir"]["n"] == 3
    assert output["fpir"]["errors"] == 1
    assert output["fnir"]["errors"] == 2
    counts = output["counts"]
    assert counts["review"] == 4 and counts["ambiguous"] == 1
    assert counts["unknown_suggested"] == 2 and counts["likely_wrong"] == 1
    assert counts["strong"] == 1 and counts["correct"] == 1


def test_calibration_only_fit_frozen_before_disjoint_evaluation():
    calibration = [Probe("a", True, 1, .8, .6, .2), Probe("b", False, None, .3, .1, .3)]
    policies = fit(calibration)
    assert policies["balanced"].possible == .31
    assert policies["conservative"].possible == .36
    for point in policies.values():
        assert point.possible < point.likely < point.strong < 1
        result = evaluate([Probe("held", False, None, .9, .5, .9)], point)
        assert result["fpir"]["errors"] == 1
    assert policies == fit(calibration)
    with pytest.raises(ValueError):
        fit(calibration[:1])


def test_pair_sweep_inclusive_and_undefined_precision():
    sweep = pair_sweep([.3, .7], [.1, .3])["rows"]
    assert sweep[130] == [.3, 1, 0, .5, 0, 1, .666667]
    assert sweep[-1][-1] is None


def test_conservative_profile_is_bound_and_matches_gallery_cutoffs(tmp_path):
    path = Path(__file__).resolve().parents[1] / "qa-evidence/phase2/mapir-conservative-v1.json"
    (tmp_path / "calibration.json").write_bytes(path.read_bytes())
    config = RuntimeConfig(data_dir=tmp_path, recognizer_model=tmp_path / "recognizer.onnx")
    effective = _apply_similarity_calibration(config, _phase2_space())
    assert effective.phase2_calibration_version == "mapir-conservative-v1"
    engine = SimpleNamespace(config=effective)
    # Reconstruct the empirical tail and gap boundaries with synthetic scores.
    point = fit([Probe("known", True, 1, .8, .6, .2),
                 Probe("unknown", False, None, .417, .202, .417)])["conservative"]
    assert point == Policy(.47, .52, .57, .21)
    for cut, tier in ((point.possible, "possible"), (point.likely, "likely"), (point.strong, "strong")):
        assert _match_policy(engine, cut)["classification"] == tier
        assert _match_policy(engine, cut - .001)["classification"] != tier
    assert not _match_policy(engine, .469)["is_known"]


def test_reference_quality_rejections_record_app_status_and_reasons(tmp_path):
    """Decision unchanged: only GOOD is confirmed. WARN and BAD are kept apart with their reasons."""
    from sentriface.models import FaceBox, QualityReport, QualityStatus

    reports = {"good": QualityReport(QualityStatus.GOOD, .9),
               "warn": QualityReport(QualityStatus.WARN, .65, ("too_blurry",)),
               "bad": QualityReport(QualityStatus.BAD, .4, ("too_blurry", "too_dark"))}
    order = ["good", "warn", "bad", "warn"]
    photos = []
    for i, status in enumerate(order):
        path = tmp_path / f"{i}.png"
        path.write_bytes(bytes([i]) * 8)
        photos.append({"file": path, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                       "faces": [{"id": "person", "role": "gallery", "box": [0, 0, 10, 10]}]})
    confirmed, cancelled = [], []
    pending = {}

    def prepare(path, person):
        status = order[len(pending)]
        pending[f"r{len(pending)}"] = SimpleNamespace(face=SimpleNamespace(box=FaceBox(0, 0, 10, 10, .95)),
                                                      quality=reports[status])
        return {"review_id": f"r{len(pending) - 1}", "quality": status}

    engine = SimpleNamespace(
        config=SimpleNamespace(data_dir=tmp_path / "db", storage_key=None),
        store=SimpleNamespace(create_person=lambda name: SimpleNamespace(person_id="p1"),
                              get_pending_addition=lambda staged: pending[staged],
                              list_embeddings=lambda: [SimpleNamespace(person_id="p1")]),
        graph=SimpleNamespace(get_photo_review=lambda review: SimpleNamespace(
            faces=[SimpleNamespace(staged_face_id=review)])),
        prepare_reference_review=prepare,
        cancel_reference_review=cancelled.append,
        confirm_reference=lambda review, *args, **kwargs: confirmed.append(review) or {"created_reference_ids": ["x"]},
    )
    people, gallery, counts = compare.enroll(engine, photos)
    assert confirmed == ["r0"] and cancelled == ["r1", "r2", "r3"]
    assert counts["confirmed"] == 1 and counts["quality_failed"] == 3
    assert counts["quality_failed_warn"] == 2 and counts["quality_failed_bad"] == 1
    assert counts["quality_reason_too_blurry"] == 3 and counts["quality_reason_too_dark"] == 1


def test_enrollment_skips_group_probes_before_unpacking_gallery_faces():
    engine = SimpleNamespace(store=SimpleNamespace(list_embeddings=lambda: []))
    probes = [{"faces": [{"role": "known"}, {"role": "unknown"}]}]
    assert compare.enroll(engine, probes) == ({}, [], {"enrolled_people": 0})


@pytest.mark.parametrize("roles", [[], ["gallery", "known"], ["unknown", "gallery"], ["gallery", "gallery"]])
def test_enrollment_refuses_empty_or_mixed_gallery_photos(roles):
    with pytest.raises(ValueError, match="annotated face|single-face gallery"):
        compare.enroll(None, [{"faces": [{"role": role} for role in roles]}])
