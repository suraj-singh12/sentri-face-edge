"""Compare both installed synthetic bundles in the shared source inference path."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import cv2
import numpy as np

from sentriface.cli import build_onnx_recognition_runtime
from sentriface.config import RuntimeConfig
from sentriface.model_bundle import ModelBundleAuthority
from sentriface.recognition_policy import require_match, restore_profile
from sentriface.secure_storage import load_or_create_master_key
from sentriface.storage.sqlite_store import SQLiteIdentityStore


def predict(data, image):
    store = SQLiteIdentityStore(data / "sentriface.db", database_key=load_or_create_master_key(data))
    policy = store.recognition_policy()
    authority = ModelBundleAuthority(data / "models")
    current = json.loads((authority.root / "active.json").read_text())
    bundle = authority.read_bundle(current["active_bundle_id"])
    config = restore_profile(policy, RuntimeConfig(data_dir=data))
    runtime = build_onnx_recognition_runtime(bundle, config)
    require_match(policy, bundle.components, runtime.usage, runtime.config)
    faces = runtime.detector.detect(image)
    assert len(faces) == 1
    values = runtime.embedder.encode(image, faces[0])
    assert len(values) == 512
    print(policy.split(":")[0], faces, "512D SHA256", hashlib.sha256(np.array(values).tobytes()).hexdigest())
    return faces, values, runtime.embedding_space.fingerprint, runtime.config.high_confidence


with tempfile.TemporaryDirectory() as temp:
    image = Path(temp) / "noise.png"
    assert cv2.imwrite(str(image), np.random.default_rng(205).integers(256, size=(640, 640, 3), dtype=np.uint8))
    print("Synthetic image", hashlib.sha256(image.read_bytes()).hexdigest())
    assert predict(Path(sys.argv[1]), image) == predict(Path(sys.argv[2]), image)
    print("Source inference from both activated installations PASS")
