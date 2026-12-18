import json
import math
import os
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest

from sentriface.cli import _apply_similarity_calibration, build_onnx_recognition_runtime_from_config
from sentriface.components.image_ops import ARCFACE_TEMPLATE
from sentriface.components.yunet_auraface import (
    AuraFaceEmbedder, YuNetDetector, align_auraface, auraface_tensor, decode_yunet_faces,
)
from sentriface.config import RuntimeConfig
from sentriface.embedding_space import EmbeddingSpace
from sentriface.errors import InputImageError, ModelSetupError
from sentriface.model_setup import install_local_model_bundle
from sentriface.models import DetectedFace, FaceBox, PersonMatch
from sentriface.phase2_models import AURAFACE_FILENAME, AURAFACE_SHA256, PIPELINE, YUNET_FILENAME, YUNET_SHA256
from sentriface.storage.sqlite_store import SQLiteIdentityStore

CALIBRATION = Path(__file__).resolve().parents[1] / "models" / "phase2-evaluation-v1.json"
SPACE = EmbeddingSpace(PIPELINE, 512, YUNET_SHA256, AURAFACE_SHA256, 640, 640, 112, 0.90)


def test_yunet_native_rows_restore_axes_clip_boxes_and_keep_landmark_order():
    row = [8, -1, 16, 20, 12, 4, 21, 4, 16, 9, 13, 14, 20, 14, 0.9]
    face, = decode_yunet_faces(np.asarray([row], dtype=np.float32), (32, 25), (96, 100))
    assert (face.box.x, face.box.y, face.box.width, face.box.height) == (24, 0, 48, 76)
    assert face.box.confidence == pytest.approx(0.90)
    assert face.landmarks == ((36, 16), (63, 16), (48, 36), (39, 56), (60, 56))
    row[-1] = 0.899
    assert decode_yunet_faces(np.asarray([row], dtype=np.float32), (32, 25), (96, 100)) == []
    assert decode_yunet_faces(None, (32, 25), (96, 100)) == []


@pytest.mark.parametrize("rows", [np.zeros((1, 14)), np.full((1, 15), np.nan), np.zeros((1, 15))])
def test_yunet_rejects_invalid_native_rows(rows):
    with pytest.raises(ModelSetupError, match="YuNet returned invalid"):
        decode_yunet_faces(rows, (32, 25), (96, 100))


def test_auraface_uses_all_five_points_in_template_order_and_reference_blob():
    image = np.random.default_rng(248).integers(0, 256, (112, 112, 3), dtype=np.uint8)
    translated = cv2.copyMakeBorder(image, 7, 5, 11, 3, cv2.BORDER_CONSTANT)
    points = tuple((x + 11, y + 7) for x, y in ARCFACE_TEMPLATE)
    face = DetectedFace(FaceBox(0, 0, 112, 112, 1), 1, points)
    assert np.array_equal(align_auraface(translated, face), image)
    actual = auraface_tensor(image)
    reference = cv2.dnn.blobFromImage(image, 1 / 127.5, (112, 112), (127.5,) * 3, swapRB=True)
    np.testing.assert_array_equal(actual, reference)
    assert actual.dtype == np.float32 and actual.flags.c_contiguous
    with pytest.raises(InputImageError, match="alignment"):
        align_auraface(image, replace(face, landmarks=((0.0, 0.0),) * 5))


def test_auraface_rejects_invalid_or_incompatible_graphs_and_vectors(tmp_path):
    invalid = tmp_path / "invalid.onnx"
    invalid.write_bytes(b"invalid")
    with pytest.raises(ModelSetupError, match="YuNet"):
        YuNetDetector(invalid)

    class InvalidRuntime:
        def run(self, tensor):
            return [self.output]

    embedder = AuraFaceEmbedder.__new__(AuraFaceEmbedder)
    embedder.runtime = InvalidRuntime()
    crop = np.zeros((112, 112, 3), np.uint8)
    for output in (np.ones((512, 1)), np.zeros((1, 512)), np.full((1, 512), np.inf)):
        embedder.runtime.output = output
        with pytest.raises(ModelSetupError):
            embedder.encode_aligned(crop)
    embedder.runtime.output = np.ones((1, 512), dtype=np.float32)
    assert math.hypot(*embedder.encode_aligned(crop)) == pytest.approx(1)


def test_calibration_is_bound_to_both_weights_and_pipeline(tmp_path):
    payload = json.loads(CALIBRATION.read_text())
    path = tmp_path / "calibration.json"
    path.write_text(json.dumps(payload))
    config = RuntimeConfig(recognizer_model=tmp_path / "recognizer.onnx", data_dir=tmp_path)
    effective = _apply_similarity_calibration(config, SPACE)
    from sentriface.api_server import _match_policy
    from sentriface.engine import FaceEngine
    from sentriface.models import MatchDecision

    engine = FaceEngine(effective, None, None, None, None)
    for score, expected in [(0.799999, MatchDecision.UNKNOWN), (0.8, MatchDecision.AMBIGUOUS),
                            (0.999999, MatchDecision.AMBIGUOUS), (1.0, MatchDecision.STRONG)]:
        assert engine._decide([PersonMatch("a", score, (), 1)]) == expected
    assert _match_policy(engine, 0.649999)["classification"] == "unknown"
    assert _match_policy(engine, 0.65)["classification"] == "possible"
    assert _match_policy(engine, 0.9999)["classification"] == "duplicate"
    assert engine._queue_possible_threshold() == 0.65
    engine.config = config
    assert engine._queue_possible_threshold() == 0.4
    for key in ("detector_sha256", "recognizer_sha256", "embedding_space_id", "pipeline"):
        path.write_text(json.dumps({**payload, key: "0" * 64}))
        with pytest.raises(ModelSetupError):
            _apply_similarity_calibration(config, SPACE)


def test_phase2_space_cannot_relabel_a_populated_legacy_library(tmp_path):
    store = SQLiteIdentityStore(tmp_path / "test.db", 512)
    store.initialize()
    person = store.create_person("Old")
    store.add_embedding(person.person_id, (1.0,) + (0.0,) * 511, 1.0)
    with pytest.raises(ModelSetupError, match="compatibility"):
        store.require_library_space(
            SPACE, bind=True, evidence="Verified reference",
            verified_inventory=store.embedding_inventory_fingerprint(),
        )
    assert store.library_embedding_space() is None
    legacy = replace(SPACE, pipeline="scrfd-arcface-cpu-v1")
    store.require_library_space(
        legacy, bind=True, evidence="Verified reference",
        verified_inventory=store.embedding_inventory_fingerprint(),
    )
    with pytest.raises(ModelSetupError, match="compatibility"):
        store.require_library_space(SPACE)
    assert SQLiteIdentityStore(tmp_path / "test.db", 512).library_embedding_space() == legacy


@pytest.fixture
def real_weights():
    directory = os.environ.get("SENTRIFACE_PHASE2_MODELS")
    if not directory:
        pytest.skip("Set SENTRIFACE_PHASE2_MODELS to the verified local weights for real-model tests")
    return Path(directory)


def test_real_phase2_runtime_matches_reference_tensor_and_loads_both_models(tmp_path, real_weights):
    import hashlib

    from sentriface.cli import build_onnx_engine

    install_local_model_bundle(
        tmp_path, detector_source=real_weights / YUNET_FILENAME, detector_sha256=YUNET_SHA256,
        recognizer_source=real_weights / AURAFACE_FILENAME, recognizer_sha256=AURAFACE_SHA256,
        calibration_source=CALIBRATION, calibration_sha256=hashlib.sha256(CALIBRATION.read_bytes()).hexdigest(),
        usage_basis="permissive-license", license_name="MIT / Apache-2.0", authorized_by="Test operator",
    )
    config = RuntimeConfig(data_dir=tmp_path, detector_model=tmp_path / "detector.onnx",
                           recognizer_model=tmp_path / "recognizer.onnx")
    from sentriface.model_activation import _validate_runtime_facts

    runtime = build_onnx_recognition_runtime_from_config(config)
    assert _validate_runtime_facts(runtime.facts)["detector_outputs"] == 12
    del runtime
    engine = build_onnx_engine(config)
    engine.initialize()
    assert engine.embedding_space == SPACE
    assert engine.store.library_embedding_space() == SPACE
    assert SQLiteIdentityStore(config.db_path, 512).library_embedding_space() == SPACE
    ramp = np.arange(112 * 112 * 3, dtype=np.uint32).astype(np.uint8).reshape(112, 112, 3)
    embedder = engine.embedder
    reference = cv2.dnn.blobFromImage(
        ramp, 1 / 127.5, (112, 112), (127.5,) * 3, swapRB=True,
    )
    raw = embedder.runtime.run(reference)[0][0].astype(np.float64)
    np.testing.assert_allclose(embedder.encode_aligned(ramp), raw / np.linalg.norm(raw), atol=1e-14)
    assert engine.detector.detect_image(np.zeros((901, 611, 3), dtype=np.uint8)) == []
    with pytest.raises(ModelSetupError):
        AuraFaceEmbedder(real_weights / YUNET_FILENAME)
    (tmp_path / "recognizer.onnx").write_bytes(b"tampered")
    with pytest.raises(ModelSetupError, match="changed"):
        build_onnx_recognition_runtime_from_config(config)
