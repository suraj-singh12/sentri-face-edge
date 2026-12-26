"""Private historical diagnostic only. Never counts as independent validation."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

import cv2

import validate as v
from sentriface.phase2_models import AURAFACE_SHA256, YUNET_SHA256

# (gallery, known, unknown) photo counts, followed by distinct person counts.
EXPECTED = {
    "muct": ((84, 51, 12, 47, 11, 2), (178, 249, 173, 97, 49, 26)),
    "pics": ((26, 64, 57, 23, 9, 7), (94, 228, 209, 77, 36, 28)),
}
PICS = "e42b9997656d8956a463a7c0fe479d956a06046626d98cd914920114fb55dab0"
ROLES = ("gallery", "known", "unknown")
CHECKS = ("private_offline_use", "rights_current", "labels_and_boxes_checked",
          "session_limits_recorded", "original_lock_verified", "derivatives_reviewed")


def check_receipt(cohort, manifest, original, receipt):
    old = json.loads(original.read_bytes())
    review = json.loads(receipt.read_bytes())
    digest = v.digest(manifest)
    if (review.get("cohort") != cohort or review.get("original_lock_sha256") != v.digest(original)
            or review.get("manifest_sha256") != digest or old.get("manifest") != digest
            or not isinstance(review.get("approval_reference"), str)
            or not review["approval_reference"].strip()
            or not all(review.get(k) is True for k in CHECKS)):
        raise ValueError("Missing custodian checks or historical input mismatch")
    if cohort == "pics" and digest != PICS:
        raise ValueError("PICS bytes differ from the archived digest")


def historical_inventory(manifest, expected):
    # Preserve the exact archived bytes. Historical independence flags do not
    # authorize use, prove session separation or enable index inference.
    for item in json.loads(manifest.read_bytes())["photos"]:
        path = manifest.parent / item["file"]
        if not path.resolve(strict=True).is_relative_to(manifest.parent.resolve()):
            raise ValueError("Store the archived tree under the manifest directory")
    photos = v.load_manifest(manifest)
    seen_images, seen_faces, captures = set(), set(), set()
    references = Counter()
    for photo in photos:
        if len(photo["faces"]) != 1 or photo["condition"] not in v.CONDITIONS:
            raise ValueError("Expected historical single-face labels")
        face, = photo["faces"]
        if face["capture"] in captures or face["role"] not in ROLES:
            raise ValueError("Invalid role or reused capture")
        captures.add(face["capture"])
        if face["role"] == "gallery":
            references[face["id"]] += 1
            if references[face["id"]] > 4:
                raise ValueError("Gallery cap exceeded")
        raw = photo["file"].read_bytes()
        if len(raw) > v.UPLOAD_RESIZE_LIMIT_BYTES:
            raise ValueError("Unexpected upload resizing")
        gray = cv2.cvtColor(v._decode_upload_image(raw), cv2.COLOR_BGR2GRAY)
        x, y, w, h = face["box"]
        if x + w > gray.shape[1] or y + h > gray.shape[0]:
            raise ValueError("Box outside oriented image")
        v.check_duplicate(gray, seen_images)
        v.check_duplicate(gray[y:y+h, x:x+w], seen_faces)
    for split, counts in zip(("calibration", "validation"), expected, strict=True):
        subset = [p for p in photos if p["split"] == split]
        groups = [[p["faces"][0]["id"] for p in subset if p["faces"][0]["role"] == role]
                  for role in ROLES]
        if tuple([len(g) for g in groups] + [len(set(g)) for g in groups]) != counts:
            raise ValueError("Historical population mismatch")
    return v.select_gallery(subset, expected[1][3])


def run_once(cohort, manifest, original, receipt, bundle, output):
    if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"):
        raise RuntimeError("Private offline replay is disabled in CI")
    v.install_offline_guard()
    cv2.setNumThreads(1)
    check_receipt(cohort, manifest, original, receipt)
    pins = {"detector.onnx": YUNET_SHA256, "recognizer.onnx": AURAFACE_SHA256,
            "calibration.json": v.PINS["candidate"][1]}

    def freeze():
        hashes = {name: v.digest(bundle / name) for name in (*pins, "model-usage.json")}
        if any(hashes[name] != value for name, value in pins.items()):
            raise ValueError("Candidate pins differ")
        return dict(purpose="exploratory historical replay", cohort=cohort, independent=False,
                    config="candidate_090", protocol=v.protocol(manifest), bundle=hashes,
                    original_lock=v.digest(original), receipt=v.digest(receipt))

    lock = freeze()
    photos = historical_inventory(manifest, EXPECTED[cohort])
    if lock != freeze():
        raise ValueError("Inputs changed during preflight")
    output.mkdir(mode=0o700, exist_ok=False)
    with (output / "exploratory.lock").open("x") as handle:
        json.dump(lock, handle, indent=2)
    result = v.run("candidate_090", bundle, output, photos, independent=False)
    if lock != freeze():
        raise ValueError("Inputs changed during diagnostic")
    with (output / "private.json").open("x") as handle:
        json.dump({k: result[k] for k in ("enrollment", "funnel", "total", "evaluator")},
                  handle, allow_nan=False, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", choices=EXPECTED)
    for name in ("manifest", "original", "receipt", "bundle", "output"):
        parser.add_argument(name, type=Path)
    run_once(**vars(parser.parse_args()))
