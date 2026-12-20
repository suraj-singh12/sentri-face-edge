"""Post-hoc YuNet sensitivity analysis. No recognition, enrollment or library writes."""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from benchmark import digest
from compare import inventory
from sentriface.components import yunet_auraface as adapter
from sentriface.engine import _box_iou
from sentriface.models import FaceBox
from sentriface.offline_guard import install_offline_guard
from sentriface.phase2_models import YUNET_SHA256

CUTS = (0.60, 0.70, 0.75, 0.80, 0.85, 0.875, 0.90, 0.92, 0.95)


def sweep(path, photos):
    if digest(path) != YUNET_SHA256:
        raise ValueError("Expected pinned YuNet")
    output = {
        split: {cut: {"detected": 0, "extra": 0, "known_detected": 0} for cut in CUTS}
        for split in ("calibration", "validation")
    }
    # Lower both OpenCV's floor and the adapter's post-filter in this process only.
    with patch.object(adapter, "DETECTOR_CONFIDENCE", min(CUTS)), patch.object(
        adapter.YuNetDetector, "confidence_threshold", min(CUTS)
    ):
        detector = adapter.YuNetDetector(path)
        for photo in photos:
            face, = photo["faces"]
            if face["role"] == "gallery":
                continue
            box = FaceBox(*face["box"], 1.0)
            detections = detector.detect(photo["file"])
            for cut, counts in output[photo["split"]].items():
                above = [d for d in detections if d.box.confidence >= float(np.float32(cut))]
                found = any(_box_iou(d.box, box) >= 0.5 for d in above)
                counts["detected"] += int(found)
                counts["known_detected"] += int(found and face["role"] == "known")
                counts["extra"] += len(above) - int(found)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("detector", type=Path)
    args = parser.parse_args()
    install_offline_guard()
    cv2.setNumThreads(1)
    print(json.dumps(sweep(args.detector, inventory(args.manifest)), indent=2))
