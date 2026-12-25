"""Run the two pinned pipelines sequentially against one private pose inventory."""

import argparse
import gc
import json
import platform
import secrets
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import cv2
import numpy as np
import onnxruntime as ort

from benchmark import digest, load_manifest, peak_memory_mib, summary
from operating_points import Policy, Probe, distribution, evaluate, fit, pair_sweep
from sentriface.cli import build_onnx_engine
from sentriface.components.linear_index import _cosine
from sentriface.config import RuntimeConfig
from sentriface.engine import _box_iou
from sentriface.errors import InputImageError
from sentriface.models import FaceBox
from sentriface.offline_guard import install_offline_guard
from sentriface.secure_files import write_protected_bytes

# Canonical Git blob bytes for the accepted and evaluation-only profiles.
PINS = {
    "baseline": ("077ea1d5b5591fab04394645ff15822f3b98af699403a5b59e22c7d04a5a242b",
                 "37e4b50752594e7474db5f6a7de461c2eedfb90c62c9e16a0bd013e22a984dff"),
    "candidate": ("fec6404e27f90fe71811fd346cb8eb4cd4b2ade4570240f650d816451d0695a3",
                  "a817aff8c1beb3d20fd8e9a9fd12165c486dd9c471e6611d0367afe91a08a9e7"),
}


def inventory(path):
    photos = load_manifest(path)
    groups = defaultdict(set)
    for photo in photos:
        if len(photo["faces"]) != 1 or photo["condition"] not in {"central", "tilted", "moderate", "extreme"}:
            raise ValueError("Expected single-subject pose data")
        face, = photo["faces"]
        if face["role"] not in {"gallery", "known", "unknown"}:
            raise ValueError("Unexpected role")
        groups[photo["split"], face["role"]].add(face["id"])
    for split in ("calibration", "validation"):
        if (len(groups[split, "gallery"]) != 6 or len(groups[split, "unknown"]) != 2
                or groups[split, "known"] != groups[split, "gallery"]):
            raise ValueError("Expected six gallery identities with probes and two unknown identities per split")
    return photos


def enroll(engine, photos):
    people = {}
    counts = Counter()
    for photo in photos:
        faces = photo["faces"]
        if not faces:
            raise ValueError("Expected at least one annotated face")
        if not any(face["role"] == "gallery" for face in faces):
            continue  # Probe photos may contain multiple known and unknown faces.
        if len(faces) != 1:
            raise ValueError("Require single-face gallery photos")
        face = faces[0]
        counts["attempted"] += 1
        key = face["id"]
        if key not in people:
            people[key] = engine.store.create_person(f"Reference {len(people) + 1}").person_id
        # Cleanup may remove a rejected upload. Never submit the source path.
        path = engine.config.data_dir / "uploads" / "objects" / (photo["sha256"] + ".png")
        write_protected_bytes(path, photo["file"].read_bytes(), engine.config.storage_key)
        try:
            review = engine.prepare_reference_review(path, people[key])
        except InputImageError:
            counts["encoding_failed"] += 1
            continue
        except ValueError as exc:
            if not str(exc).startswith(("No usable face", "Multiple faces")):
                raise
            counts["detection_failed"] += 1
            continue
        review_id = review["review_id"]
        staged, = engine.graph.get_photo_review(review_id).faces
        pending = engine.store.get_pending_addition(staged.staged_face_id)
        if _box_iou(pending.face.box, FaceBox(*face["box"], 1.0)) < 0.5:
            counts["localization_failed"] += 1
            engine.cancel_reference_review(review_id)
            continue
        if review["quality"] != "good":
            counts["quality_failed"] += 1
            # Diagnostics only, decision unchanged. The protocol requires GOOD.
            # The app's Reference Only flow confirms WARN as GOOD and asks the
            # operator to choose Proof Only or Accept poor quality for BAD.
            counts["quality_failed_" + str(review["quality"]).lower()] += 1
            for reason in pending.quality.reasons:
                counts["quality_reason_" + reason] += 1
            engine.cancel_reference_review(review_id)
            continue
        result = engine.confirm_reference(
            review_id, people[key], str(uuid4()), no_context_acknowledged=True,
            recognition_state="GOOD", actor={"username": "local-evaluation"},
        )
        counts["confirmed"] += len(result["created_reference_ids"])
    gallery = engine.store.list_embeddings()
    counts["enrolled_people"] = len({item.person_id for item in gallery})
    return people, gallery, dict(counts)


class Capture:
    """Retain only the current image's vectors for exhaustive within-model scoring."""

    def __init__(self, embedder):
        self.embedder = embedder
        self.vectors = []

    def encode(self, path, face):
        vector = self.embedder.encode(path, face)
        if len(vector) != 512 or not np.isclose(np.linalg.norm(vector), 1.0, atol=1e-6, rtol=0):
            raise ValueError("Unexpected vector normalization")
        self.vectors.append(vector)
        return vector


def measure(engine, photos, people, gallery):
    stages = defaultdict(list)
    conditions = defaultdict(Counter)
    scores = defaultdict(list)
    probes = []
    engine.embedder = Capture(engine.embedder)
    for photo in photos:
        face, = photo["faces"]
        if face["role"] == "gallery":
            continue
        key = face["id"]
        known = face["role"] == "known"
        truth = people.get(key)
        counts = conditions[photo["condition"]]
        counts["attempts"] += 1
        engine.embedder.vectors.clear()
        engine.reset_metrics()
        try:
            results = engine.recognize(photo["file"])
        except InputImageError:
            counts["encoding_failed"] += 1
            probes.append(Probe(key, known))
            continue
        for name, value in engine.metrics_snapshot()["timings_ms"].items():
            stages[name].append(value)
        box = FaceBox(*face["box"], 1.0)
        best = max(range(len(results)), key=lambda i: _box_iou(results[i].face.box, box), default=None)
        located = best is not None and _box_iou(results[best].face.box, box) >= 0.5
        counts["extra"] += len(results) - int(located)
        for i, result in enumerate(results):
            category = "detected" if located and i == best else "extra"
            scores[category].append(result.face.box.confidence)
        if not located:
            counts["missed"] += 1
            counts["no_detection"] += int(not results)
            probes.append(Probe(key, known))
            continue
        result = results[best]
        counts["matched"] += 1
        counts[result.quality.status.value] += 1
        vector = engine.embedder.vectors[best]
        per_person = {}
        for item in gallery:
            score = _cosine(vector, item.vector)
            scores["genuine" if item.person_id == truth else "impostor"].append(score)
            per_person[item.person_id] = max(per_person.get(item.person_id, -np.inf), score)
        ranked = result.matches
        if not ranked:
            probes.append(Probe(key, known))
            continue
        if abs(ranked[0].score - max(per_person.values())) > 1e-6:
            raise RuntimeError("Search and eligible gallery disagree")
        ids = [match.person_id for match in ranked]
        if len(set(ids)) != len(ids):
            raise RuntimeError("Ranking must contain distinct people")
        rank = ids.index(truth) + 1 if truth in ids else None
        top = ranked[0].score
        gap = top - ranked[1].score if len(ranked) > 1 else None
        negative = max((v for person, v in per_person.items() if person != truth), default=None)
        if negative is not None:
            scores["hardest"].append(negative)
        if not known:
            scores["unknown_top"].append(top)
        if gap is not None:
            scores["known_gap" if known else "unknown_gap"].append(gap)
        probes.append(Probe(key, known, rank, top, gap, negative))
    detector = {}
    for threshold in sorted({engine.embedding_space.detector_confidence, 0.90, 0.92, 0.95, 0.98}):
        detector[threshold] = {k: sum(s >= threshold for s in scores[k]) for k in ("detected", "extra")}
    return probes, {
        "conditions": dict(conditions), "detector_sweep": detector,
        "rank1": sum(p.rank == 1 for p in probes), "rank5": sum(p.rank is not None for p in probes),
        "timings_ms": {name: summary(values) for name, values in stages.items()},
        "scores": {name: distribution(values) for name, values in scores.items() if name != "extra"},
        "pairs": pair_sweep(scores["genuine"], scores["impostor"]),
    }


def run(name, directory, manifest, scratch, *, pins=None):
    install_offline_guard()
    cv2.setNumThreads(1)
    fingerprint, calibration = pins or PINS[name]
    if digest(directory / "calibration.json") != calibration:
        raise ValueError("Use exact calibration bytes")
    photos = inventory(manifest)
    output = {"calibration_sha256": calibration, "fingerprint": fingerprint}
    policies = {}
    for split in ("calibration", "validation"):
        subset = [photo for photo in photos if photo["split"] == split]
        with tempfile.TemporaryDirectory(dir=scratch) as folder:
            config = RuntimeConfig(data_dir=Path(folder), detector_model=directory / "detector.onnx",
                                   recognizer_model=directory / "recognizer.onnx", top_k=5,
                                   storage_key=secrets.token_bytes(32))
            start = perf_counter()
            with closing(build_onnx_engine(config)) as engine:
                if engine.embedding_space.fingerprint != fingerprint:
                    raise ValueError("Unexpected model pair or preprocessing")
                engine.initialize()
                output["pipeline"] = json.loads(engine.embedding_space.serialize())
                init = (perf_counter() - start) * 1000
                start = perf_counter()
                people, gallery, counts = enroll(engine, subset)
                enrollment = (perf_counter() - start) * 1000
                probes, data = measure(engine, subset, people, gallery)
                if split == "calibration":
                    cfg = engine.config
                    policies["current"] = Policy(cfg.possible_confidence, cfg.medium_confidence, cfg.high_confidence)
                    if name == "candidate":
                        policies.update(fit(probes))
                data["policies"] = {key: evaluate(probes, policy) for key, policy in policies.items()}
                data.update(enrollment=counts, init_ms=round(init, 2), enrollment_ms=round(enrollment, 2))
                output[split] = data
        # close() releases the store only. Drop the runtime and collect cycles
        # before loading the next pair so peak RSS reflects one engine at a time.
        del engine
        gc.collect()
    output["peak_mib"] = round(peak_memory_mib(), 2)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--worker", choices=PINS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(run(args.worker, getattr(args, args.worker), args.manifest, args.scratch), allow_nan=False))
        return
    results = {"runtime": {"os": platform.platform(), "cpu": platform.processor(), "threads": 1,
                           "python": platform.python_version(), "ort": ort.__version__,
                           "opencv": cv2.__version__, "numpy": np.__version__}}
    frozen = digest(args.manifest)
    for name in PINS:
        command = [sys.executable, *sys.argv, "--worker", name]
        results[name] = json.loads(subprocess.check_output(command))
        if digest(args.manifest) != frozen:
            raise ValueError("Manifest changed during measurement")
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
