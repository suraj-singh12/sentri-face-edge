"""Verify an operator-supplied InsightFace research bundle before any comparison (#212).

Standard library only for the file checks. It reads the local bundle, never
downloads, never activates a model and prints no paths. Exit status 0 means
every prerequisite passed. `--engine` additionally builds the application
engine on a new empty encrypted library in a temporary directory and compares
its embedding space, then deletes that library.

    python scripts/verify_baseline_bundle.py "$PRIVATE/base"
    python scripts/verify_baseline_bundle.py "$PRIVATE/base" --engine
"""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# R2 evidence e895ae7a, comparison.json baseline pipeline, and the tracked bytes.
PINS = {
    "detector.onnx": "5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a",
    "recognizer.onnx": "4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43",
    "calibration.json": "37e4b50752594e7474db5f6a7de461c2eedfb90c62c9e16a0bd013e22a984dff",
}
SPACE = "077ea1d5b5591fab04394645ff15822f3b98af699403a5b59e22c7d04a5a242b"
PIPELINE = {"detector_confidence": 0.55, "detector_input_height": 640, "detector_input_width": 640,
            "detector_sha256": PINS["detector.onnx"], "dimension": 512, "pipeline": "scrfd-arcface-cpu-v1",
            "recognizer_crop_size": 112, "recognizer_sha256": PINS["recognizer.onnx"]}
RESEARCH_BASIS = "noncommercial-research"


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def space_fingerprint(record):
    """Same canonical form as sentriface.embedding_space.EmbeddingSpace.fingerprint."""
    raw = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def check(bundle):
    bundle = Path(bundle)
    report = {"files": {}, "declaration": {}, "expected_space": SPACE,
              "derived_space_matches": space_fingerprint(PIPELINE) == SPACE, "missing": []}
    for name, expected in PINS.items():
        path = bundle / name
        if not path.is_file():
            report["files"][name] = "absent"
            report["missing"].append(f"{name} absent")
        elif digest(path) != expected:
            report["files"][name] = "different bytes"
            report["missing"].append(f"{name} differs from the pinned bytes; no substitution permitted")
        else:
            report["files"][name] = "verified"
    usage = bundle / "model-usage.json"
    if not usage.is_file():
        report["declaration"]["model-usage.json"] = "absent"
        report["missing"].append("model-usage.json absent: the operator's local research-use declaration")
        return report
    try:
        record = json.loads(usage.read_bytes())
    except (OSError, ValueError):
        record = None
    if not isinstance(record, dict):
        report["declaration"]["model-usage.json"] = "unreadable"
        report["missing"].append("model-usage.json is not a JSON object")
        return report
    models = record.get("models") if isinstance(record.get("models"), dict) else {}
    try:
        template = json.loads((ROOT / "models" / "model-usage.json").read_bytes())
    except (OSError, ValueError):
        template = None
    checks = {
        # The tracked development record is not this operator's declaration for #212.
        "not_repository_template": record != template,
        "usage_basis_research": record.get("usage_basis") == RESEARCH_BASIS,
        "operator_declaration_present": bool(str(record.get("operator_declaration", "")).strip()),
        "authorized_by_present": bool(str(record.get("authorized_by", "")).strip()),
        "accepted_at_present": bool(str(record.get("accepted_at", "")).strip()),
        "declared_hashes_match": all(
            isinstance(models.get(name), dict) and models[name].get("sha256") == PINS[name]
            for name in ("detector.onnx", "recognizer.onnx")),
    }
    report["declaration"] = checks
    report["missing"].extend(f"model-usage.json: {name} failed" for name, ok in checks.items() if not ok)
    return report


def engine_space(bundle):
    """Build the real engine on an empty disposable encrypted library."""
    import secrets
    import tempfile
    from contextlib import closing

    sys.path.insert(0, str(ROOT / "src"))
    from sentriface import cli
    from sentriface.config import RuntimeConfig
    from sentriface.offline_guard import install_offline_guard

    install_offline_guard()
    with tempfile.TemporaryDirectory() as temp:
        models = Path(temp) / "models"
        models.mkdir()
        for name in (*PINS, "model-usage.json"):
            shutil.copyfile(Path(bundle) / name, models / name)
        config = RuntimeConfig(data_dir=Path(temp) / "library", detector_model=models / "detector.onnx",
                               recognizer_model=models / "recognizer.onnx",
                               storage_key=secrets.token_bytes(32))
        with closing(cli.build_onnx_engine(config)) as engine:
            engine.initialize()
            people = len(engine.store.list_persons())
            return {"fingerprint": engine.embedding_space.fingerprint, "empty_library_people": people,
                    "thresholds": [engine.config.possible_confidence, engine.config.medium_confidence,
                                   engine.config.high_confidence]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bundle", type=Path, help="Private directory holding the operator-supplied quartet")
    parser.add_argument("--engine", action="store_true", help="Also check the space with a disposable library")
    args = parser.parse_args()
    report = check(args.bundle)
    if args.engine and not report["missing"]:
        report["engine"] = engine_space(args.bundle)
        if report["engine"]["fingerprint"] != SPACE or report["engine"]["empty_library_people"]:
            report["missing"].append("engine space or disposable library differs from the expectation")
        if report["engine"]["thresholds"] != [.40, .50, .60]:
            report["missing"].append("original calibration tiers .40/.50/.60 not in effect")
    report["ready"] = not report["missing"]
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
