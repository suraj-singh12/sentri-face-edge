"""Prospective screening, denominator and local fictional execution checks."""

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from sentriface.model_setup import install_local_model_bundle
from sentriface.models import FaceBox, MatchDecision, PersonMatch
from sentriface.phase2_models import AURAFACE_FILENAME, AURAFACE_SHA256, YUNET_FILENAME, YUNET_SHA256

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
import validate  # noqa: E402
from benchmark import digest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def inventory(root):
    photos = []
    rng = np.random.default_rng(197)
    for split in ("calibration", "validation"):
        for role in ("gallery", "known", "unknown"):
            path = root / f"{split}-{role}.png"
            cv2.imwrite(str(path), rng.integers(0, 200, (80, 80), dtype=np.uint8))
            photos.append({"file": path.name, "condition": "central", "reviewed": True,
                           "sha256": digest(path), "split": split, "faces": [{
                               "id": split + str(role == "unknown"), "capture": path.stem,
                               "role": role, "box": [10, 10, 60, 60], "session": role,
                           }]})
    return {"biometric_use_authorization": {"reviewed": True, "reference": "generated fixture"},
            "independent_review": dict(absent_from_prior_studies=True, labels_verified=True,
                                       sessions_verified=True, derivatives_excluded=True),
            "photos": photos}


@pytest.mark.parametrize("failure", ["mirror", "brightness", "session", "capture", "review", "bounds"])
def test_frozen_inventory_and_cross_split_screen(tmp_path, failure):
    data = inventory(tmp_path)
    path = tmp_path / "private.json"
    path.write_text(json.dumps(data))
    assert len(validate.screen(path)) == 6
    before = validate.protocol(path)
    first, *_, last = data["photos"]
    if failure in {"mirror", "brightness"}:
        image = cv2.imread(str(tmp_path / first["file"]))
        target = tmp_path / last["file"]
        cv2.imwrite(str(target), cv2.flip(image, 1) if failure == "mirror" else image + 20)
        last["sha256"] = digest(target)
    elif failure == "session":
        first["faces"][0]["session"] = "known"
    elif failure == "capture":
        last["faces"][0]["capture"] = first["faces"][0]["capture"]
    elif failure == "review":
        data["independent_review"]["labels_verified"] = False
    else:
        last["faces"][0]["box"][2] = 100
    path.write_text(json.dumps(data))
    assert validate.protocol(path) != before
    with pytest.raises(ValueError):
        validate.screen(path)


def test_group_matching_scored_reject_and_early_exit(monkeypatch):
    labels = [{"role": "known", "id": "a", "box": [0, 0, 10, 10]},
              {"role": "unknown", "id": "b", "box": [20, 0, 10, 10]}]
    photos = [{"faces": labels, "condition": "group", "file": i} for i in range(2)]
    reference = SimpleNamespace(person_id="one", vector=(1., 0.))
    monkeypatch.setattr(validate, "enroll", lambda *args: ({"a": "one"}, [reference],
                                                         dict(attempted=1, confirmed=1)))
    engine = SimpleNamespace(embedder=None, reset_metrics=lambda: None,
                             config=SimpleNamespace(high_confidence=.57, medium_confidence=.52,
                                                    possible_confidence=.47))

    def recognize(i):
        if i:
            return []
        engine.embedder.vectors.extend([(0., 1.), (1., 0.), (1., 0.)])
        return [SimpleNamespace(face=SimpleNamespace(box=FaceBox(x, 0, 10, 10, conf)),
                                decision=MatchDecision.STRONG if score else MatchDecision.UNKNOWN,
                                matches=[PersonMatch("one", score, (), 1)])
                for x, conf, score in [(20, .9, 0), (0, .95, 1), (0, .92, 1)]]

    engine.recognize = recognize
    report = validate.measure(engine, photos, validate.CANDIDATE)
    totals = report["total"]
    assert totals["extra"] == totals["extra_primary"] == 1
    assert totals["known_missed"] == totals["unknown_missed"] == totals["unknown_reject"] == 1
    assert totals["check_correct"] == totals["known_defer"] == 1
    assert totals["known_missed_no_detections"] == totals["unknown_missed_no_detections"] == 1
    assert report["evaluator"]["fnir"]["errors"] == 2
    assert report["all_ms"]["n"] == 2 and report["all_labels_scored_ms"]["n"] == 1
    assert report["no_detection_ms"]["n"] == 1
    assert report["incomplete_localization_ms"]["n"] == report["input_error_ms"]["n"] == 0
    assert report["check_primary"]["fnir"]["errors"] == 1
    assert report["possible_without_guard"]["fnir"]["errors"] == 1
    assert report["detection_excluding_input_errors"]["components"] == 1
    assert report["policies_by_condition"]["group"]["evaluator"]["counts"]["known_defer"] == 1
    assert report["pair_distributions"]["genuine"]["n"] == report["pair_distributions"]["impostor"]["n"] == 1
    assert report["pairs"] == {"fmr_errors": 0, "fmr_n": 1, "fnmr_errors": 0, "fnmr_n": 1}
    # Additive funnel: the deferred known, the known with no box and the unknown cases.
    stages = report["funnel"]
    assert stages["known"]["deferred"] == stages["known"]["no_box"] == 1
    assert stages["unknown"]["no_box"] == stages["unknown"]["rejected"] == 1
    assert stages["by_condition"]["group"]["known"] == stages["known"]


@pytest.mark.skipif(not os.getenv("PHASE2_FIXTURE_CONFIG"), reason="One isolated fictional worker per invocation")
def test_fictional_worker(tmp_path):
    """Same fixture roles as browser smoke, including a derived positive. No qualification credit."""
    weights = Path(os.environ["SENTRIFACE_PHASE2_MODELS"])
    assets = Path(os.environ["SENTRIFACE_PHASE2_SYNTHETIC"])
    name = os.environ["PHASE2_FIXTURE_CONFIG"]
    assert name in ("candidate_090", "exploratory_080")
    bundle = tmp_path / "bundle"
    install_local_model_bundle(
        bundle, detector_source=weights / YUNET_FILENAME, detector_sha256=YUNET_SHA256,
        recognizer_source=weights / AURAFACE_FILENAME, recognizer_sha256=AURAFACE_SHA256,
        calibration_source=ROOT / "models/phase2-evaluation-v1.json",
        calibration_sha256=validate.PINS["candidate"][1], usage_basis="permissive-license",
        license_name="MIT / Apache-2.0", authorized_by="Test operator",
    )
    photos = []
    for file, role, box in (("p29.jpg", "gallery", [55, 55, 134, 162]),
                            ("p29v2.jpg", "known", [32, 48, 172, 206]),
                            ("u1.jpg", "unknown", [54, 57, 130, 156])):
        photos.append({"file": assets / file, "sha256": digest(assets / file), "condition": "other",
                       "faces": [{"id": str(role == "unknown"), "role": role, "box": box}]})
    cv2.setNumThreads(1)
    result = validate.run(name, bundle, tmp_path, photos)
    assert result["total"]["known_defer"] == result["total"]["check_correct"] == 1
    assert result["total"]["unknown_reject"] == 1
    assert result["enrollment"]["confirmed"] == 1
    assert result["all_labels_scored_ms"]["n"] == 2


def test_freeze_rejects_changed_protocol_before_loading_engine(tmp_path, monkeypatch):
    path = tmp_path / "private.json"
    lock = tmp_path / "private.lock"
    data = inventory(tmp_path)
    path.write_text(json.dumps(data))
    monkeypatch.setattr(validate, "install_offline_guard", lambda: None)
    base = ["validate", str(path), str(lock)]
    monkeypatch.setattr(sys, "argv", base + ["--freeze"])
    validate.main()
    with pytest.raises(FileExistsError):
        validate.main()
    data["photos"][0]["condition"] = "lighting"
    path.write_text(json.dumps(data))
    monkeypatch.setattr(sys, "argv", base + [
        "--config", "baseline", "--split", "validation", "--bundle", str(tmp_path), "--scratch", str(tmp_path),
    ])
    monkeypatch.setattr(validate, "run", lambda *args: pytest.fail("Must fail before inference"))
    with pytest.raises(SystemExit) as error:
        validate.main()
    assert error.value.code == 2


@pytest.mark.parametrize("orientation", range(1, 9))
def test_screening_upload_plain_and_encrypted_match_for_exif(tmp_path, orientation):
    from sentriface.api_server import _decode_upload_image
    from sentriface.components.image_ops import load_bgr_image
    from sentriface.secure_files import write_protected_bytes
    from test_encounter_display_read import photograph

    path = photograph(tmp_path / "original.jpg", orientation)
    raw = path.read_bytes()
    protected = tmp_path / "protected.jpg"
    key = os.urandom(32)
    write_protected_bytes(protected, raw, key)
    expected = _decode_upload_image(raw)
    assert expected.shape[:2] == ((80, 48) if orientation >= 5 else (48, 80))
    np.testing.assert_array_equal(load_bgr_image(path), expected)
    np.testing.assert_array_equal(load_bgr_image(protected, key), expected)


def test_secondary_boxes_are_exclusive_and_cannot_displace_primary_matches():
    labels = [{"box": [0, 0, 100, 100]}, {"box": [10, 10, 70, 70]}]
    results = [SimpleNamespace(face=SimpleNamespace(box=FaceBox(20, 20, 30, 30, score)))
               for score in (.8, .9)]
    box = (20, 20, 30, 30)
    # Both labels contain the same spare. The higher IoU wins it, once.
    assert validate.assign_secondary(labels, {}, {0: box}, results) == {1: 0}
    assert validate.assign_secondary(labels, {}, {0: box, 1: box}, results) == {1: 1, 0: 0}
    assert validate.assign_secondary(labels, {1: 1}, {0: box}, results) == {0: 0}
    assert validate.assign_secondary(labels, {}, {0: (150, 150, 10, 10)}, results) == {}
