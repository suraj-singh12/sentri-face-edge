"""A pinned calibration must survive a native Git checkout byte for byte."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "qa-evidence/phase2/independent-v1.json").read_bytes())["arms"]


@pytest.mark.parametrize(("path", "arm", "key"), [
    ("models/calibration.json", "baseline", "source_calibration_sha256"),
    ("models/phase2-evaluation-v1.json", "candidate_090", "source_calibration_sha256"),
    ("qa-evidence/phase2/mapir-conservative-v1.json", "candidate_090", "trial_calibration_sha256"),
])
def test_checkout_keeps_exact_pinned_bytes(path, arm, key):
    data = (ROOT / path).read_bytes()
    pin = SPEC[arm][key]
    assert hashlib.sha256(data).hexdigest() == pin
    if os.environ.get("GITHUB_ACTIONS") and (ROOT / ".before/.git").is_dir():
        before = (ROOT / ".before" / path).read_bytes()
        previous = subprocess.check_output(["git", "show", "HEAD:" + path], cwd=ROOT / ".before")
        assert previous == data
        print("P2 checkout", path, json.dumps(dict(
            original_matches=before == data, original_crlf=before.count(b"\r\n"),
            lf_restores=before.replace(b"\r\n", b"\n") == data,
            pinned=True, same_blob=True, current_crlf=data.count(b"\r\n"))))
        assert before.replace(b"\r\n", b"\n") == data
