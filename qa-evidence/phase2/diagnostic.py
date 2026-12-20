"""One candidate-only, post-hoc confidence experiment in a disposable process."""

import argparse
import json
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from benchmark import digest
from compare import PINS, run
from sentriface import cli
from sentriface.components import yunet_auraface as adapter


def diagnostic(directory, manifest, scratch):
    profile = directory / "calibration.json"
    if digest(profile) != PINS["candidate"][1]:
        raise ValueError("Use the pinned evaluation-only source profile")
    confidence = 0.80
    space = replace(cli._phase2_space(), detector_confidence=confidence)
    calibration = json.loads(profile.read_bytes())
    calibration.update(embedding_space_id=space.fingerprint, calibration_version="diagnostic-080-v1")
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        bundle = Path(temp)
        for name in ("detector.onnx", "recognizer.onnx", "model-usage.json"):
            shutil.copyfile(directory / name, bundle / name)
        rebound = bundle / "calibration.json"
        rebound.write_bytes(json.dumps(calibration, sort_keys=True).encode())
        # Keep the builder, OpenCV and decoder consistent. Runtime model checks
        # and library binding use the separate space for the whole experiment.
        with (
            patch.object(cli, "DETECTOR_CONFIDENCE", confidence),
            patch.object(adapter, "DETECTOR_CONFIDENCE", confidence),
            patch.object(adapter.YuNetDetector, "confidence_threshold", confidence),
        ):
            return run("candidate", bundle, manifest, scratch, pins=(space.fingerprint, digest(rebound)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(diagnostic(args.candidate, args.manifest, args.scratch), indent=2, allow_nan=False))
