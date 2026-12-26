"""Generated inputs only. Do not load an engine or read a historical manifest."""
import json
from pathlib import Path
import sys

import pytest

from test_phase2_validation import inventory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
import historical_replay as replay  # noqa: E402


def test_ci_refuses_private_execution(monkeypatch):
    monkeypatch.setenv("CI", "true")
    with pytest.raises(RuntimeError, match="disabled"):
        replay.run_once("muct", None, None, None, None, None)


def test_historical_sitting_is_never_independent(tmp_path):
    data = inventory(tmp_path)
    data.pop("independent_review")
    for row in data["photos"]:
        row["faces"][0]["session"] = "one"
    path = tmp_path / "generated.json"
    path.write_text(json.dumps(data))
    expected = ((1, 1, 1, 1, 1, 1),) * 2
    selected = replay.historical_inventory(path, expected)
    assert len(selected) == 3 and all(p["split"] == "validation" for p in selected)
    with pytest.raises(ValueError, match="population mismatch"):
        replay.historical_inventory(path, replay.EXPECTED["muct"])
    with pytest.raises(ValueError, match="independent identity"):
        replay.v.screen(path)
    data["photos"][0]["reviewed"] = False
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="unreviewed"):
        replay.historical_inventory(path, expected)


@pytest.mark.parametrize("change", [*replay.CHECKS, "cohort", "manifest_sha256",
                                    "original_lock_sha256", "approval_reference"])
def test_fresh_receipt_and_frozen_manifest_required(tmp_path, change):
    manifest, old, receipt = (tmp_path / name for name in ("generated", "old", "attestation"))
    manifest.write_text(json.dumps(inventory(tmp_path)))
    digest = replay.v.digest(manifest)
    old.write_text(json.dumps({"manifest": digest}))
    record = dict.fromkeys(replay.CHECKS, True)
    record.update(cohort="muct", manifest_sha256=digest, original_lock_sha256=replay.v.digest(old),
                  approval_reference="synthetic fixture only")
    receipt.write_text(json.dumps(record))
    replay.check_receipt("muct", manifest, old, receipt)
    record[change] = False
    receipt.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="custodian"):
        replay.check_receipt("muct", manifest, old, receipt)
