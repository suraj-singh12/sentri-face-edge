"""Prospective fixed-policy validation. Run one configuration and split per fresh process."""

import argparse
import hashlib
import json
import platform
import secrets
import shutil
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import cv2
import numpy as np
import onnxruntime as ort

from benchmark import digest, load_manifest, peak_memory_mib, summary
from compare import PINS, Capture, enroll
from funnel import Funnel, bands, contained, iou
from mapir import face_signature
from operating_points import Policy, Probe, decision
from trial import Scores, components, detection_interval, gallery_plan, select_gallery, summarize
from sentriface import cli
from sentriface.api_server import UPLOAD_RESIZE_LIMIT_BYTES, _decode_upload_image, _match_policy
from sentriface.components import yunet_auraface as adapter
from sentriface.components.linear_index import _cosine
from sentriface.config import RuntimeConfig
from sentriface.engine import _box_iou
from sentriface.errors import InputImageError
from sentriface.models import FaceBox
from sentriface.offline_guard import install_offline_guard

QA = Path(__file__).resolve().parent
SPEC = QA / "independent-v1.json"
SOURCE = QA.parents[1] / "src" / "sentriface"
CANDIDATE = Policy(.47, .52, .57, .21)
CONFIGS = {
    "baseline": (PINS["baseline"][0], Policy(.40, .50, .60)),
    "candidate_090": (PINS["candidate"][0], CANDIDATE),
    "exploratory_080": ("bf3b350b629e94f2f05680adfaed24b4e9382df919449122f7a728a1eb3727f9", CANDIDATE),
}
PROFILE = "0738704e1008ab948e2af128387c8197b0a43bb6aee63f6abf32fe8805a5c856"
CONDITIONS = {"central", "moderate", "tilted", "extreme", "lighting", "appearance", "expression",
              "group", "lookalike", "other"}


def check_duplicate(image, seen):
    normal = face_signature(image)
    mirror = face_signature(cv2.flip(image, 1))
    if any(min((old ^ normal).bit_count(), (old ^ mirror).bit_count()) <= 6 for old in seen):
        raise ValueError("Possible near duplicate or mirror requires exclusion")
    seen.add(normal)


def screen(path):
    record = json.loads(path.read_bytes()).get("independent_review", {})
    if not all(record.get(field) is True for field in (
        "absent_from_prior_studies", "labels_verified", "sessions_verified", "derivatives_excluded",
    )):
        raise ValueError("Require independent identity, session, label and derivative review")
    photos = load_manifest(path)
    signatures = set()
    captures = set()
    sessions = {}
    capture_ids = set()
    roles = defaultdict(set)
    references = Counter()
    for photo in photos:
        if photo["condition"] not in CONDITIONS or not photo["faces"]:
            raise ValueError("Use a controlled condition and annotate every face")
        raw = photo["file"].read_bytes()
        if len(raw) > UPLOAD_RESIZE_LIMIT_BYTES:
            raise ValueError("Review and annotate the reduced upload bytes first")
        image = _decode_upload_image(raw)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        check_duplicate(gray, captures)
        photo_ids = {face["capture"] for face in photo["faces"]}
        if len(photo_ids) != 1 or capture_ids & photo_ids:
            raise ValueError("Use a globally unique capture per photograph")
        capture_ids.update(photo_ids)
        for face in photo["faces"]:
            role = face["role"]
            session = face.get("session")
            if (not isinstance(session, str) or not session.strip() or role == "challenge"
                    or (role == "gallery" and len(photo["faces"]) != 1)):
                raise ValueError("Require sessions and single-face gallery photos")
            if role == "gallery":
                references[face["id"]] += 1
                if references[face["id"]] > 4:
                    raise ValueError("Reference Only supports at most four gallery sources per person")
            if sessions.setdefault((face["id"], session), role) != role:
                raise ValueError("Gallery and probe sessions overlap")
            roles[photo["split"]].add(role)
            x, y, w, h = face["box"]
            if x + w > gray.shape[1] or y + h > gray.shape[0]:
                raise ValueError("Box outside oriented image")
            check_duplicate(gray[y:y+h, x:x+w], signatures)
    for split in ("calibration", "validation"):
        if roles[split] != {"gallery", "known", "unknown"}:
            raise ValueError("Both splits require gallery, known and unknown cases")
    return photos


def protocol(manifest):
    files = sorted(QA.glob("*.py")) + sorted(SOURCE.rglob("*.py"))
    code = hashlib.sha256("".join(digest(p) for p in files).encode()).hexdigest()
    return {"spec_sha256": digest(SPEC), "manifest": digest(manifest), "code": code, "candidate_profile": PROFILE,
            "baseline_profile": PINS["baseline"][1],
            "configs": {k: [space, asdict(policy)] for k, (space, policy) in CONFIGS.items()},
            "runtime": {"platform": platform.platform(), "python": platform.python_version(),
                        "opencv": cv2.__version__, "ort": ort.__version__, "numpy": np.__version__}}


def assign(annotations, results):
    """One box per label, strongest detection first, IoU inclusive at .50."""
    remaining = set(range(len(annotations)))
    matched = {}
    for i in sorted(range(len(results)), key=lambda j: -results[j].face.box.confidence):
        def overlap(j):
            return _box_iou(results[i].face.box, FaceBox(*annotations[j]["box"], 1.))

        index = max(sorted(remaining), key=overlap, default=None)
        if index is not None and overlap(index) >= .5:
            matched[index] = i
            remaining.remove(index)
    return matched


def assign_secondary(annotations, matched, boxes, results):
    """Pair spare boxes to missed labels once, without changing primary matches."""
    remaining = set(range(len(annotations))) - matched.keys()
    secondary = {}
    for i in sorted(boxes, key=lambda idx: (-results[idx].face.box.confidence, idx)):
        eligible = [j for j in sorted(remaining) if contained(boxes[i], annotations[j]["box"])]
        if eligible:
            j = max(eligible, key=lambda idx: iou(boxes[i], annotations[idx]["box"]))
            secondary[j] = i
            remaining.remove(j)
    return secondary


def measure(engine, photos, policy, *, independent=False):
    people, gallery, enrollment = enroll(engine, photos)
    enrollment["references_failed"] = enrollment["attempted"] - enrollment.get("confirmed", 0)
    enrollment["people_attempted"] = len(people)
    if not gallery:
        raise ValueError("No eligible gallery. Record enrollment failure before proceeding.")
    engine.embedder = Capture(engine.embedder)
    try:
        plan = gallery_plan(photos)
    except ValueError:
        plan = {}
    enrolled = {item.person_id for item in gallery}
    band = bands(plan, people)
    funnels = defaultdict(lambda: Funnel(enrolled, band))
    conditions = defaultdict(Counter)
    clusters = components(photos)
    probes = defaultdict(list)
    ordered = []
    locations = []
    distributions = {key: Scores() for key in ("genuine", "impostor")}
    early, partial, aborted = [], [], []

    def record(probe):
        ordered.append(probe)
        probes[condition].append(probe)

    pairs = Counter(fmr_n=0, fmr_errors=0, fnmr_n=0, fnmr_errors=0)
    elapsed, successful = [], []
    for photo in photos:
        labels = photo["faces"]
        if labels[0]["role"] == "gallery":
            continue
        condition = photo["condition"]
        counts = conditions[condition]
        engine.embedder.vectors.clear()
        engine.reset_metrics()
        start = perf_counter()
        try:
            results = engine.recognize(photo["file"])
        except InputImageError:
            # The app aborts the entire call. Never credit a scored rejection.
            elapsed.append((perf_counter() - start) * 1000)
            aborted.append(elapsed[-1])
            for face in labels:
                counts[face["role"] + "_input_error"] += 1
                record(Probe(face["id"], face["role"] == "known"))
                for tracker in (funnels[None], funnels[condition]):
                    tracker.input_error(face["role"], people.get(face["id"]))
            continue
        elapsed.append((perf_counter() - start) * 1000)
        matched = assign(labels, results)
        counts["extra"] += len(results) - len(matched)
        counts["extra_primary"] += sum(
            i not in matched.values() and result.decision.value != "unknown"
            for i, result in enumerate(results)
        )
        counts["detected"] += len(matched)
        if len(matched) == len(labels):
            successful.append(elapsed[-1])
        elif not results:
            early.append(elapsed[-1])
        else:
            partial.append(elapsed[-1])
        boxes = {}
        if len(matched) < len(labels):
            for i, result in enumerate(results):
                if i not in matched.values():
                    box = result.face.box
                    boxes[i] = (box.x, box.y, box.width, box.height)
        secondary = assign_secondary(labels, matched, boxes, results)
        for j, face in enumerate(labels):
            key, role = face["id"], face["role"]
            known = role == "known"
            locations.append((clusters[key], j in matched))
            if j not in matched:
                counts[role + "_missed"] += 1
                record(Probe(key, known))
                label = tuple(face["box"])
                truth = people.get(key)
                for tracker in (funnels[None], funnels[condition]):
                    tracker.missed(role, truth, label, list(boxes.values()))
                # The original funnel's no_box means no contained spare, even if the
                # detector emitted a box. Record mutually exclusive contexts per miss.
                if not results:
                    context = "no_detections"
                elif not boxes:
                    context = "all_boxes_assigned"
                elif j in secondary:
                    context = "secondary_match"
                elif any(contained(box, label) for box in boxes.values()):
                    context = "secondary_conflict"
                else:
                    context = "outside_secondary_rule"
                counts[f"{role}_missed_{context}"] += 1
                if j in secondary:
                    other = results[secondary[j]].matches
                    ids = [m.person_id for m in other]
                    alt = Probe(key, known, ids.index(truth) + 1 if truth in ids else None,
                                other[0].score if other else None,
                                other[0].score - other[1].score if len(other) > 1 else None)
                    for tracker in (funnels[None], funnels[condition]):
                        tracker.secondary(role, truth, alt.rank, decision(alt, policy))
                continue
            index = matched[j]
            result = results[index]
            vector = engine.embedder.vectors[index]
            truth = people.get(key)
            scores = {}
            for ref in gallery:
                score = _cosine(vector, ref.vector)
                genuine = ref.person_id == truth
                distributions["genuine" if genuine else "impostor"].add(score)
                metric = "fnmr" if genuine else "fmr"
                pairs[metric + "_n"] += 1
                pairs[metric + "_errors"] += int((score < policy.possible) == genuine)
                scores[ref.person_id] = max(scores.get(ref.person_id, -np.inf), score)
            ranked = result.matches
            ids = [m.person_id for m in ranked]
            if (len(set(ids)) != len(ids) or len(ids) != min(5, len(scores))
                    or any(abs(m.score - scores[m.person_id]) > 1e-6 for m in ranked)
                    or not np.allclose([m.score for m in ranked], sorted(scores.values(), reverse=True)[:5],
                                       atol=1e-6, rtol=0)):
                raise ValueError("Distinct-person app ranking diverged from exhaustive gallery")
            rank = ids.index(truth) + 1 if truth in ids else None
            top = ranked[0].score
            gap = top - ranked[1].score if len(ranked) > 1 else None
            record(Probe(key, known, rank, top, gap))
            tier = decision(ordered[-1], policy)
            for tracker in (funnels[None], funnels[condition]):
                tracker.scored(role, truth, rank, tier, key, ranked[0].person_id)
            counts["rank1"] += int(rank == 1)
            counts["rank5"] += int(rank is not None)
            if result.decision.value != "unknown" and _match_policy(engine, top)["is_known"]:
                counts["check_primary"] += 1
                counts["check_correct" if rank == 1 else "check_wrong_" + role] += 1
    by_condition = {}
    for condition, subset in probes.items():
        # Condition rows are descriptive. The index-search bound is for the primary trial.
        by_condition[condition] = summarize(subset, policy, clusters)
        conditions[condition].update(by_condition[condition]["evaluator"]["counts"])
    total = Counter()
    for counts in conditions.values():
        total.update(counts)
    policies = summarize(ordered, policy, clusters, independent)
    primary = policies["check_primary"]["counts"]
    if (primary["correct"] != total["check_correct"] or primary["review"] != total["check_primary"]
            or primary["wrong_known"] != total["check_wrong_known"]
            or primary["unknown_suggested"] != total["check_wrong_unknown"]):
        raise ValueError("Check primary projection disagrees with engine and API")
    # Additive diagnostics. The frozen measures above are unchanged.
    funnel = funnels.pop(None, Funnel(enrolled, band)).export()
    funnel["by_condition"] = {name: tracker.export() for name, tracker in sorted(funnels.items())}
    return {"enrollment": enrollment, "conditions": conditions, "pairs": pairs, "funnel": funnel,
            "total": total, **policies, "policies_by_condition": by_condition,
            "pair_distributions": {k: v.export() for k, v in distributions.items()},
            "detection_excluding_input_errors": detection_interval(locations),
            "no_detection_ms": summary(early), "incomplete_localization_ms": summary(partial),
            "input_error_ms": summary(aborted),
            "all_ms": summary(elapsed), "all_labels_scored_ms": summary(successful)}


def run(name, bundle, scratch, photos, *, independent=False):
    arm = json.loads(SPEC.read_bytes())["arms"][name]
    space, policy = CONFIGS[name]
    candidate = name != "baseline"
    expected = PINS["candidate" if candidate else "baseline"][1]
    if digest(bundle / "calibration.json") != expected:
        raise ValueError("Expected original pinned source profile")
    confidence = .80 if name == "exploratory_080" else .90
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        directory = Path(temp)
        for file in ("detector.onnx", "recognizer.onnx", "model-usage.json"):
            shutil.copyfile(bundle / file, directory / file)
        profile = directory / "calibration.json"
        if candidate:
            source = QA / "mapir-conservative-v1.json"
            if digest(source) != PROFILE:
                raise ValueError("Conservative source profile changed")
            data = json.loads(source.read_bytes())
            if confidence == .80:
                data.update(embedding_space_id=space, calibration_version="validation-080-v1",
                            note="Isolated prospective 0.80 diagnostic only. Margin applied in evaluator.")
            profile.write_bytes(json.dumps(data, sort_keys=True).encode() if confidence == .80 else source.read_bytes())
        else:
            shutil.copyfile(bundle / "calibration.json", profile)
        if digest(profile) != arm["trial_calibration_sha256"] or asdict(policy) != arm["policy"]:
            raise ValueError("Effective calibration or ambiguity policy differs from preregistration")
        config = RuntimeConfig(data_dir=directory / "db", detector_model=directory / "detector.onnx",
                               recognizer_model=directory / "recognizer.onnx", top_k=5,
                               storage_key=secrets.token_bytes(32))
        with (patch.object(cli, "DETECTOR_CONFIDENCE", confidence),
              patch.object(adapter, "DETECTOR_CONFIDENCE", confidence),
              patch.object(adapter.YuNetDetector, "confidence_threshold", confidence),
              closing(cli.build_onnx_engine(config)) as engine):
            cfg = engine.config
            if (engine.embedding_space.fingerprint != space or space != arm["fingerprint"]
                    or json.loads(engine.embedding_space.serialize()) != arm["pipeline"]
                    or (cfg.possible_confidence, cfg.medium_confidence, cfg.high_confidence)
                    != (policy.possible, policy.likely, policy.strong)):
                raise ValueError("Model, preprocessing or policy drift")
            engine.initialize()
            result = measure(engine, photos, policy, independent=independent)
            result.update(fingerprint=space, pipeline=json.loads(engine.embedding_space.serialize()),
                          calibration_sha256=digest(profile), peak_mib=round(peak_memory_mib(), 2))
            return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("lock", type=Path, help="Private freeze record")
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--config", choices=CONFIGS)
    parser.add_argument("--split", choices=["calibration", "validation"])
    parser.add_argument("--gallery-size", type=int, help="Locked size, defaults to full primary gallery")
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    install_offline_guard()
    cv2.setNumThreads(1)
    frozen = protocol(args.manifest)
    if args.freeze:
        inventory = screen(args.manifest)
        for split in ("calibration", "validation"):
            subset = [p for p in inventory if p["split"] == split]
            print(split, "eligible gallery sizes", sorted(gallery_plan(subset)))
        if protocol(args.manifest) != frozen:
            parser.error("Inputs changed during screening")
        with args.lock.open("x") as file:
            json.dump(frozen, file, indent=2)
        return
    if not all((args.config, args.split, args.bundle, args.scratch)):
        parser.error("Provide configuration, split, bundle and scratch directory")
    if json.loads(args.lock.read_bytes()) != frozen:
        parser.error("Freeze mismatch")
    photos = [photo for photo in screen(args.manifest) if photo["split"] == args.split]
    if protocol(args.manifest) != frozen:
        parser.error("Inputs changed before measurement")
    review = json.loads(args.manifest.read_bytes())["independent_review"]
    primary = args.gallery_size in (None, max(gallery_plan(photos)))
    independent = review.get("independent_index_sampling_verified") is True
    photos = select_gallery(photos, args.gallery_size)
    result = run(args.config, args.bundle, args.scratch, photos,
                 independent=independent and primary and args.split == "validation")
    result.update(primary_gallery=primary, spec_sha256=frozen["spec_sha256"])
    if protocol(args.manifest) != frozen:
        parser.error("Inputs changed during measurement")
    result.update(runtime=frozen["runtime"], split=args.split, configuration=args.config)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
