"""#212 prerequisite check. Standard library only; synthetic bytes stand in for the weights."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import verify_baseline_bundle as verify  # noqa: E402


def test_pins_match_the_tracked_calibration_and_preregistered_space():
    assert verify.space_fingerprint(verify.PIPELINE) == verify.SPACE
    assert verify.digest(ROOT / "models/calibration.json") == verify.PINS["calibration.json"]
    spec = json.loads((ROOT / "qa-evidence/phase2/independent-v1.json").read_bytes())["arms"]["baseline"]
    assert spec["fingerprint"] == verify.SPACE
    assert spec["source_calibration_sha256"] == spec["trial_calibration_sha256"] == verify.PINS["calibration.json"]
    calibration = json.loads((ROOT / "models/calibration.json").read_bytes())
    assert calibration["recognizer_sha256"] == verify.PINS["recognizer.onnx"]
    assert calibration["thresholds"] == {"possible": .40, "likely": .50, "strong": .60}


def test_empty_directory_lists_every_missing_prerequisite(tmp_path):
    report = verify.check(tmp_path)
    assert report["files"] == dict.fromkeys(verify.PINS, "absent")
    assert len(report["missing"]) == 4 and report["derived_space_matches"]


@pytest.mark.parametrize("change", ["basis", "hash", "declaration", None])
def test_declaration_must_match_research_use_and_pinned_hashes(tmp_path, monkeypatch, change):
    for name in verify.PINS:
        (tmp_path / name).write_bytes(name.encode())
    monkeypatch.setattr(verify, "PINS", {name: verify.digest(tmp_path / name) for name in verify.PINS})
    usage = {"usage_basis": verify.RESEARCH_BASIS, "operator_declaration": "Operator accepts responsibility",
             "authorized_by": "operator", "accepted_at": "2026-12-21T00:00:00+00:00",
             "models": {name: {"sha256": verify.PINS[name]} for name in ("detector.onnx", "recognizer.onnx")}}
    if change == "basis":
        usage["usage_basis"] = "commercial"
    elif change == "hash":
        usage["models"]["detector.onnx"]["sha256"] = "0" * 64
    elif change == "declaration":
        usage["operator_declaration"] = " "
    (tmp_path / "model-usage.json").write_text(json.dumps(usage))
    report = verify.check(tmp_path)
    assert set(report["files"].values()) == {"verified"}
    assert (report["missing"] == []) is (change is None)


def test_different_bytes_are_refused_without_printing_paths(tmp_path):
    (tmp_path / "detector.onnx").write_bytes(b"not the pinned detector")
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_baseline_bundle.py"), str(tmp_path)],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert str(tmp_path) not in result.stdout
    report = json.loads(result.stdout)
    assert report["files"]["detector.onnx"] == "different bytes" and not report["ready"]


def test_tracked_development_declaration_is_not_an_operator_declaration(tmp_path, monkeypatch):
    """Copying models/model-usage.json from the repository must not satisfy #212."""
    for name in verify.PINS:
        (tmp_path / name).write_bytes(name.encode())
    template = json.loads((ROOT / "models/model-usage.json").read_bytes())
    pins = {name: verify.digest(tmp_path / name) for name in verify.PINS}
    for name in ("detector.onnx", "recognizer.onnx"):
        pins[name] = template["models"][name]["sha256"]
    monkeypatch.setattr(verify, "PINS", pins)
    (tmp_path / "model-usage.json").write_text(json.dumps(template, indent=4))
    report = verify.check(tmp_path)
    assert report["declaration"]["not_repository_template"] is False
    assert report["missing"] == [
        "detector.onnx differs from the pinned bytes; no substitution permitted",
        "recognizer.onnx differs from the pinned bytes; no substitution permitted",
        "model-usage.json: not_repository_template failed",
    ]
