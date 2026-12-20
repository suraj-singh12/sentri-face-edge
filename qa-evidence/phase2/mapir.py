"""Prepare a private, pose-spaced MAPIR replication from the exact local deposit."""

import argparse
import json
import math
import random
import tarfile
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from benchmark import digest, load_manifest

ARCHIVE = "bd1002f2ede4e4c4fe52b8d0ba0b637d53bee1a4aae3fe4092294492e798eeef"
# Yaw and pitch in the deposit's JSON convention, degrees. First two are references.
POSES = (
    (0, 0), (-37, 0), (37, 0), (0, -30), (0, 30), (19, 10),
    (-19, -10), (-37, 30), (37, -30), (-56, 0), (56, 0), (56, 30), (-56, -30),
)


def face_signature(image):
    gray = cv2.resize(image, (32, 32), interpolation=cv2.INTER_AREA)
    low = cv2.dct(gray.astype(np.float32))[:8, :8].flatten()[1:]
    return int.from_bytes(np.packbits(low > np.median(low)).tobytes())


def select(directory, records, identity, split, enrolled, seen, counts):
    poses = []
    for slot, target in enumerate(POSES):
        def distance(row):
            return math.dist(target, (row["yaw"], row["pitch"]))

        for row in sorted(records, key=distance):
            if distance(row) > 9:
                break
            pose = row["yaw"], row["pitch"]
            if any(math.dist(previous, pose) < 16 for previous in poses):
                continue
            path = directory / row["rgb_image"]
            image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            x, y, right, bottom = row["bbox"]
            if image is None or not (0 <= x < right <= image.shape[1] and 0 <= y < bottom <= image.shape[0]):
                continue
            face = image[y:bottom, x:right]
            signatures = [face_signature(face), face_signature(cv2.flip(face, 1))]
            if any((old ^ new).bit_count() <= 6 for old in seen for new in signatures):
                counts["near_duplicate_candidates"] += 1
                continue
            seen.add(signatures[0])
            poses.append(pose)
            role = "unknown"
            if enrolled:
                role = "gallery" if slot < 2 else "known"
            condition = "extreme" if abs(pose[0]) >= 45 else "moderate"
            if abs(pose[0]) < 25:
                condition = "tilted" if abs(pose[1]) >= 20 else "central"
            counts[f"{split}_{role}"] += 1
            yield {
                "file": str(path.resolve()), "sha256": digest(path), "reviewed": True,
                "condition": condition, "split": split,
                "faces": [{"id": identity, "capture": path.name, "role": role,
                           "box": [x, y, right - x, bottom - y]}],
            }
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("private_dir", type=Path, help="New directory outside the checkout")
    parser.add_argument("--reviewed-authority-and-labels", required=True, metavar="LOCAL_RECORD")
    args = parser.parse_args()
    if not args.reviewed_authority_and_labels.strip() or digest(args.archive) != ARCHIVE:
        parser.error("Expected the reviewed MAPIR deposit and local review reference")
    args.private_dir.mkdir(mode=0o700)
    with tarfile.open(args.archive) as archive:
        archive.extractall(args.private_dir, filter="data")
    files = sorted(args.private_dir.rglob("*.json"), key=lambda path: path.as_posix())
    if len(files) != 16 or len({path.parent for path in files}) != 16:
        raise ValueError("Unexpected participant inventory")
    random.Random(177).shuffle(files)
    seen = set()
    counts = Counter()
    photos = []
    for index, path in enumerate(files):
        split = "calibration" if index < 8 else "validation"
        rows = json.loads(path.read_bytes())
        counts["rgb_inventory"] += len(rows)
        photos.extend(select(path.parent, rows, str(index), split, index % 8 < 6, seen, counts))
    manifest = args.private_dir / "manifest.json"
    manifest.write_text(json.dumps({
        "biometric_use_authorization": {"reviewed": True, "reference": args.reviewed_authority_and_labels},
        "photos": photos,
    }), encoding="utf-8")
    load_manifest(manifest)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
