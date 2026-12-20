"""Replay a difficult unknown through local review, cancellation and restart."""

import argparse
import json
import secrets
import shutil
import tempfile
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import cv2

from compare import PINS, enroll, inventory
from sentriface.api_server import _match_policy
from sentriface.cli import build_onnx_engine
from sentriface.config import RuntimeConfig
from sentriface.errors import ModelSetupError
from sentriface.offline_guard import install_offline_guard
from sentriface.secure_files import write_protected_bytes


def replay(engine, photos):
    people, gallery, counts = enroll(engine, photos)
    if counts["confirmed"] != 12 or len(gallery) != 12:
        raise RuntimeError("Expected two enrolled references for each of six identities")
    for photo in photos:
        if photo["faces"][0]["role"] != "unknown":
            continue
        results = engine.recognize(photo["file"])
        if len(results) != 1:
            continue
        top, second = results[0].matches[:2]
        if top.score >= 0.36 and top.score - second.score >= 0.08:
            break
    else:
        raise RuntimeError("Expected a sensitive-policy false suggestion")
    if _match_policy(engine, top.score)["is_known"]:
        raise RuntimeError("Conservative profile failed to reject the negative")

    # Stage the same nonmate as a possible suggestion under the sensitive cuts.
    path = engine.config.data_dir / "uploads" / "objects" / (photo["sha256"] + ".png")
    write_protected_bytes(path, photo["file"].read_bytes(), engine.config.storage_key)
    original = engine.config
    engine.config = replace(original, possible_confidence=0.36, medium_confidence=0.43, high_confidence=0.48)
    try:
        review, pending = engine.prepare_photo_review(path)
        if not review or _match_policy(engine, pending[0].matches[0].score)["classification"] != "possible":
            raise RuntimeError("Expected a reviewable nonmate")
        engine.set_photo_review_face_decision(review.review_id, review.faces[0].face_id, "SKIP")
        engine.cancel_photo_review(review.review_id)
    finally:
        engine.config = original

    source = next(p["file"] for p in photos if p["faces"][0]["role"] == "gallery")
    blurred = cv2.GaussianBlur(cv2.imread(str(source)), (31, 31), 6)
    degraded = engine.config.data_dir / "blur.png"
    write_protected_bytes(degraded, cv2.imencode(".png", blurred)[1].tobytes(), original.storage_key)
    results = engine.recognize(degraded)
    quality = results[0].quality.status.value if results else "no_detection"
    if quality == "good":
        raise RuntimeError("Blur challenge failed to trigger quality handling")
    return people, review.review_id, quality


def check(args, root):
    photos = [p for p in inventory(args.manifest) if p["split"] == "calibration"]
    for name in ("detector.onnx", "recognizer.onnx", "model-usage.json"):
        shutil.copyfile(args.candidate / name, root / name)
    shutil.copyfile(Path(__file__).with_name("mapir-conservative-v1.json"), root / "calibration.json")
    config = RuntimeConfig(data_dir=root / "data", detector_model=root / "detector.onnx",
                           recognizer_model=root / "recognizer.onnx", storage_key=secrets.token_bytes(32))
    with closing(build_onnx_engine(config)) as engine:
        engine.initialize()
        people, review_id, quality = replay(engine, photos)
    incompatible = replace(config, detector_model=args.baseline / "detector.onnx",
                           recognizer_model=args.baseline / "recognizer.onnx")
    with closing(build_onnx_engine(incompatible)) as engine:
        engine.initialize()
        try:
            engine.require_recognition()
        except ModelSetupError:
            pass
        else:
            raise RuntimeError("Incompatible engine was allowed recognition")
    with closing(build_onnx_engine(config)) as engine:
        engine.initialize()
        engine.require_recognition()
        if (engine.store.library_embedding_space().fingerprint != PINS["candidate"][0]
                or engine.get_photo_review(review_id).status != "CANCELLED"
                or len(engine.store.list_embeddings()) != 12
                or any(engine.list_observations_for_person(person) for person in people.values())):
            raise RuntimeError("Unexpected persistent state after cancellation and restart")
    return {"conservative_rejected": True, "sensitive_skipped_and_cancelled": True,
            "degraded_probe": quality, "other_pipeline_blocked": True, "restart_references": 12}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    install_offline_guard()
    cv2.setNumThreads(1)
    with tempfile.TemporaryDirectory(dir=args.scratch) as folder:
        print(json.dumps(check(args, Path(folder)), indent=2))
