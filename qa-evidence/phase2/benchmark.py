"""Run a bounded, local, identity-labelled evaluation without exporting face data."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import secrets
import tempfile
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import onnxruntime as ort

from sentriface.api_server import _match_policy
from sentriface.cli import build_onnx_engine
from sentriface.components.image_ops import load_bgr_image
from sentriface.components.linear_index import LinearFaceIndex
from sentriface.config import RuntimeConfig
from sentriface.engine import _box_iou
from sentriface.errors import InputImageError
from sentriface.models import EmbeddingRecord, FaceBox


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def peak_memory_mib():
    if platform.system() == "Windows":
        import psutil

        return psutil.Process().memory_info().peak_wset / 1024**2
    import resource

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if platform.system() == "Darwin" else 1024
    )


def load_manifest(path):
    manifest = json.loads(path.read_text())
    authorization = manifest.get("biometric_use_authorization") or {}
    if (
        not isinstance(authorization, dict) or authorization.get("reviewed") is not True
        or not isinstance(authorization.get("reference"), str) or not authorization["reference"].strip()
        or not manifest.get("photos")
    ):
        raise ValueError("Record reviewed biometric-use authorization and a labelled photo inventory")
    identity_partition = {}
    capture_role = {}
    gallery = defaultdict(set)
    known = defaultdict(set)
    unknown = defaultdict(set)
    hashes = set()
    for photo in manifest["photos"]:
        photo["file"] = (path.parent / photo["file"]).resolve()
        actual_hash = digest(photo["file"])
        if photo.get("reviewed") is not True or actual_hash != photo["sha256"] or actual_hash in hashes:
            raise ValueError("Photo is unreviewed, has a digest mismatch, or duplicates photo bytes")
        hashes.add(actual_hash)
        split = photo["split"]
        if split not in {"calibration", "validation"} or not photo.get("condition"):
            raise ValueError("Every photo needs a partition and condition")
        for face in photo["faces"]:
            identity, capture, role = face["id"], face["capture"], face["role"]
            if not identity or not capture or identity_partition.setdefault(identity, split) != split:
                raise ValueError("An identity crosses calibration and validation partitions")
            if role not in {"gallery", "known", "unknown", "challenge"}:
                raise ValueError("Invalid face role")
            if role != "challenge" and (identity, capture) in capture_role:
                raise ValueError("A capture may appear only once outside challenge cases")
            if role != "challenge":
                capture_role[identity, capture] = role
                {"gallery": gallery, "known": known, "unknown": unknown}[role][split].add(identity)
            box = face["box"]
            if len(box) != 4 or any(type(v) is not int for v in box) or min(box) < 0 or min(box[2:]) < 1:
                raise ValueError("Expected positive original-pixel [x, y, width, height]")
    for split in set(identity_partition.values()):
        if known[split] - gallery[split] or unknown[split] & gallery[split]:
            raise ValueError("Known probes require a gallery identity and unknown probes must be absent")
    return manifest["photos"]


def summary(values):
    if not values:
        return {"n": 0}
    return {"n": len(values), **{
        name: round(float(np.percentile(values, q)), 6)
        for name, q in (("min", 0), ("p50", 50), ("p95", 95), ("max", 100))
    }}


def evaluate_photo(engine, photo, detection, stages):
    started = perf_counter()
    image = load_bgr_image(photo["file"])
    expected = [FaceBox(*item["box"], 1.0) for item in photo["faces"]]
    height, width = image.shape[:2]
    if any(box.x + box.width > width or box.y + box.height > height for box in expected):
        raise ValueError("Ground-truth box exceeds the loaded photo dimensions")
    detect_started = perf_counter()
    faces = engine.detector.detect(photo["file"])
    stages["detect_ms"].append((perf_counter() - detect_started) * 1000)
    available = set(range(len(expected)))
    matched = {}
    for face in sorted(faces, key=lambda face: -face.box.confidence):
        candidate = max(sorted(available), key=lambda i: _box_iou(face.box, expected[i]), default=None)
        if candidate is None or _box_iou(face.box, expected[candidate]) < 0.5:
            detection["false_detections"] += 1
            continue
        available.remove(candidate)
        matched[candidate] = face
    detection.update({
        "photos": 1, "annotated_faces": len(expected), "detected": len(matched),
        "missed": len(available), "full_photo_success": int(not available and len(faces) == len(expected)),
    })
    samples = []
    for i, annotation in enumerate(photo["faces"]):
        if i not in matched:
            samples.append((annotation, None, None))
            continue
        face = matched[i]
        quality = engine.quality.evaluate(image, face).status.value
        encode_started = perf_counter()
        try:
            vector = engine.embedder.encode(photo["file"], face)
        except InputImageError:
            detection["embedding_rejected"] += 1
            vector = None
        stages["encode_ms"].append((perf_counter() - encode_started) * 1000)
        samples.append((annotation, vector, quality))
    pipeline_ms = (perf_counter() - started) * 1000
    return samples, pipeline_ms


def score_partition(engine, samples, stages):
    counts = Counter()
    person_ids = {}
    gallery = defaultdict(list)
    for annotation, vector, quality in samples:
        identity = annotation["id"]
        if annotation["role"] != "gallery":
            continue
        counts["gallery_expected"] += 1
        if vector is None or quality != "good":
            counts["gallery_unavailable"] += 1
            continue
        if identity not in person_ids:
            person_ids[identity] = engine.store.create_person(f"Benchmark {len(person_ids) + 1}").person_id
        embedding = engine.store.add_embedding(person_ids[identity], vector, 1.0)
        gallery[identity].append(embedding)
        counts["gallery_embedded"] += 1
    counts["gallery_people"] = len(gallery)
    engine._rebuild_index()
    genuine, impostor, difficult_negative, unknown_top = [], [], [], []
    for annotation, vector, quality in samples:
        role, identity = annotation["role"], annotation["id"]
        if role not in {"known", "unknown"}:
            continue
        counts[f"{role}_all"] += 1
        if vector is None:
            counts[f"{role}_acquisition_failure"] += 1
            continue
        counts[f"{role}_embedded"] += 1
        counts[f"probe_quality_{quality}"] += 1
        start = perf_counter()
        ranked = engine.matches_for_vector(vector)
        stages["search_ms"].append((perf_counter() - start) * 1000)
        scores = {
            key: max(sum(a * b for a, b in zip(vector, item.vector)) for item in records)
            for key, records in gallery.items()
        }
        negatives = [score for key, score in scores.items() if key != identity]
        impostor.extend(negatives)
        if negatives:
            difficult_negative.append(max(negatives))
        if identity in scores:
            genuine.append(scores[identity])
        if not ranked:
            counts[f"{role}_no_eligible_candidates"] += 1
            if role == "unknown":
                counts["unknown_rejected"] += 1
            continue
        best = ranked[0]
        tier = _match_policy(engine, best.score)["classification"]
        counts[f"{role}_top_{tier}"] += 1
        ids = [item.person_id for item in ranked]
        if role == "known":
            correct = ids[0] == person_ids.get(identity)
            counts["rank1"] += int(correct)
            counts["top_k"] += int(person_ids.get(identity) in ids)
            counts["known_correct_likely_or_above"] += int(correct and tier in {"likely", "strong", "duplicate"})
            counts["known_wrong_likely_or_above"] += int(not correct and tier in {"likely", "strong", "duplicate"})
        else:
            unknown_top.append(best.score)
            counts["unknown_rejected"] += int(tier == "unknown")
            counts["unknown_confident"] += int(tier in {"likely", "strong", "duplicate"})
    thresholds = {
        "possible": engine.config.possible_confidence,
        "likely": engine.config.medium_confidence,
        "strong": engine.config.high_confidence,
    }
    return {
        "counts": dict(counts), "top_k": engine.config.top_k,
        "genuine_best_reference": summary(genuine), "impostor_best_reference": summary(impostor),
        "hardest_negative_per_probe": summary(difficult_negative), "unknown_top": summary(unknown_top),
        "pair_rates": {
            tier: {
                "threshold": cutoff,
                "false_match": sum(score >= cutoff for score in impostor) / len(impostor) if impostor else None,
                "false_non_match": sum(score < cutoff for score in genuine) / len(genuine) if genuine else None,
            }
            for tier, cutoff in thresholds.items()
        },
    }


def search_scale():
    generator = np.random.default_rng(177)
    vectors = generator.normal(size=(10000, 512))
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    records = [EmbeddingRecord(str(i), str(i), tuple(vector.tolist()), 1.0) for i, vector in enumerate(vectors)]
    index = LinearFaceIndex()
    return {
        str(size): time_index(index, records[:size], [item.vector for item in records[-10:]])
        for size in (100, 1000, 10000)
    }


def time_index(index, records, queries):
    index.rebuild(records)
    elapsed = []
    for vector in queries:
        start = perf_counter()
        index.search(vector, 24)
        elapsed.append((perf_counter() - start) * 1000)
    return summary(elapsed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("models", type=Path, help="Authorized local quartet directory")
    parser.add_argument("--scratch", required=True, type=Path, help="Existing controlled disposable working directory")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    photos = load_manifest(args.manifest)
    model_dir = args.models.resolve()
    config = RuntimeConfig(
        detector_model=model_dir / "detector.onnx", recognizer_model=model_dir / "recognizer.onnx",
        onnx_intra_threads=1, max_workers=1, index_backend="linear", storage_key=secrets.token_bytes(32),
    )
    stages = defaultdict(list)
    detection = defaultdict(Counter)
    partitions = {}
    elapsed = 0.0
    with tempfile.TemporaryDirectory(prefix="benchmark-", dir=args.scratch) as scratch:
        # One pipeline initialization. A fresh store and index per partition avoid cross-partition scores.
        start = perf_counter()
        engine = build_onnx_engine(replace(config, data_dir=Path(scratch) / "calibration"))
        initialization_ms = (perf_counter() - start) * 1000
        try:
            engine.initialize()
            all_samples = {}
            for split in ("calibration", "validation"):
                samples = []
                for photo in photos:
                    if photo["split"] != split:
                        continue
                    result, ms = evaluate_photo(engine, photo, detection[split, photo["condition"]], stages)
                    samples.extend(result)
                    stages["photo_detect_quality_encode_ms"].append(ms)
                    elapsed += ms
                all_samples[split] = samples
            for split, samples in all_samples.items():
                if not samples:
                    continue
                if split != "calibration":
                    previous = engine
                    engine = type(previous)(
                        replace(previous.config, data_dir=Path(scratch) / split),
                        previous.detector, previous.embedder, LinearFaceIndex(),
                        type(previous.store)(Path(scratch) / split / config.db_name, config.embedding_dim,
                                             database_key=config.storage_key),
                        embedding_space=previous.embedding_space, enforce_space=True,
                    )
                    previous.close()
                    engine.initialize()
                partitions[split] = score_partition(engine, samples, stages)
            peak_rss_mib = peak_memory_mib()
            output = {
                "pipeline": json.loads(engine.embedding_space.serialize()),
                "calibration_sha256": digest(model_dir / "calibration.json"),
                "runtime": {"python": platform.python_version(), "os": platform.system(),
                            "architecture": platform.machine(), "opencv": cv2.__version__, "ort": ort.__version__,
                            "numpy": np.__version__, "inference_threads": 1},
                "manifest_sha256": digest(args.manifest),
                "initialization_ms": round(initialization_ms, 3),
                "stage_timings_ms": {key: summary(values) for key, values in stages.items()},
                "pipeline_photos_per_second": round(len(photos) / (elapsed / 1000), 3),
                "pipeline_peak_rss_mib_before_synthetic_index": round(peak_rss_mib, 3),
                "linear_index_synthetic_ms": search_scale(),
                "detection_by_condition": {f"{split}/{condition}": dict(n)
                                           for (split, condition), n in detection.items()},
                "recognition": partitions,
            }
            print(json.dumps(output, indent=2, sort_keys=True))
        finally:
            engine.close()


if __name__ == "__main__":
    main()
