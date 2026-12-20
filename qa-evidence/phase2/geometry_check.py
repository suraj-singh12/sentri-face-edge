"""Detector-only fictional r4 controls. No enrollment, gallery or recognition scores."""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from benchmark import digest, summary
from sentriface.components import yunet_auraface as adapter
from sentriface.components.image_ops import ARCFACE_TEMPLATE, load_bgr_image
from sentriface.offline_guard import install_offline_guard
from sentriface.phase2_models import YUNET_SHA256


def audit(weights, images):
    if digest(weights) != YUNET_SHA256:
        raise ValueError("Expected pinned YuNet")
    cv2.setNumThreads(1)
    # Use the same five inputs as the application smoke. Only vary the detector cutoff.
    originals = [load_bgr_image(images / name) for name in (
        "p29.jpg", "p29v2.jpg", "u1.jpg", "scene1.jpg", "scene2.jpg",
    )]
    result = {}
    prior = []
    for cut in (.90, .80):
        residuals, borders = [], []
        retained = 0
        with (patch.object(adapter, "DETECTOR_CONFIDENCE", cut),
              patch.object(adapter.YuNetDetector, "confidence_threshold", cut)):
            detector = adapter.YuNetDetector(weights)
            for i, image in enumerate(originals):
                faces = detector.detect_image(image)
                if cut == .90:
                    prior.append(faces)
                else:
                    retained += sum(face in faces for face in prior[i])
                for face in faces:
                    # Independent least-squares solution for rotation, scale and translation.
                    matrix, error = reference_transform(face.landmarks)
                    residuals.append(error)
                    reference = cv2.warpAffine(image, matrix, (112, 112))
                    np.testing.assert_array_equal(adapter.align_auraface(image, face), reference)
                    mask = cv2.warpAffine(np.ones(image.shape[:2], np.uint8), matrix, (112, 112))
                    borders.append(float((mask == 0).mean()))
        result[f"{cut:.2f}"] = {"images": len(originals), "boxes": len(residuals),
                                "template_rms_px": summary(residuals), "padding_fraction": summary(borders)}
    result["unchanged_high_confidence_boxes_and_landmarks"] = retained
    return result


def reference_transform(landmarks):
    design = []
    for x, y in landmarks:
        design.extend([[x, -y, 1, 0], [y, x, 0, 1]])
    target = np.asarray(ARCFACE_TEMPLATE).ravel()
    params = np.linalg.lstsq(design, target, rcond=None)[0]
    a, b, tx, ty = params
    rms = np.linalg.norm(design @ params - target) / np.sqrt(5)
    return np.array([[a, -b, tx], [b, a, ty]]), float(rms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("detector", type=Path)
    parser.add_argument("images", type=Path)
    args = parser.parse_args()
    install_offline_guard()
    print(json.dumps(audit(args.detector, args.images), indent=2, allow_nan=False))
