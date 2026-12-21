"""#199 path arithmetic. Standard library only; the exercise itself is Windows-only."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import windows_path_depth_probe as probe  # noqa: E402

# Default pytest data directory length for the parametrized Phase 2 browser test on
# Windows Server as Administrator: C:\Users\Administrator\AppData\Local\Temp (41)
# \pytest-of-Administrator (24) \pytest-0 (9) \test_phase2_browser_onboards_c0 (32)
# \only-phase2 (12).
PYTEST_DATA_DIR = 41 + 24 + 9 + 32 + 12


def test_staged_link_crosses_max_path_at_the_reported_browser_depth():
    assert PYTEST_DATA_DIR == 118
    assert probe.failing_depth() == 109
    values = probe.classify(probe.lengths(PYTEST_DATA_DIR))
    assert values["staged_hard_link"]["length"] == 269
    assert values["staged_hard_link"]["exceeds_limit_without_prefix"]
    # The encrypted upload object and its temporary stay below both limits.
    for name in ("upload_object", "upload_object_temporary", "pending_face_crop", "stage_directory"):
        assert not values[name]["exceeds_limit_without_prefix"], name
    assert not probe.classify(probe.lengths(30))["staged_hard_link"]["exceeds_limit_without_prefix"]


def test_folder_uploads_reach_the_limit_under_a_default_installed_data_directory():
    # %LOCALAPPDATA%\SentriFace for a 13-character account name is 47 characters.
    installed = len("C:\\Users\\") + 13 + len("\\AppData\\Local\\SentriFace")
    assert installed == 47
    assert probe.failing_depth(relative_parent_length=61) == installed
    assert not probe.classify(probe.lengths(installed))["staged_hard_link"]["exceeds_limit_without_prefix"]


def test_cli_reports_lengths_only(tmp_path):
    secret = tmp_path / "private-account-name"
    output = subprocess.check_output([sys.executable, str(ROOT / "scripts/windows_path_depth_probe.py"), str(secret)])
    assert "private-account-name" not in output.decode()
    report = json.loads(output)
    assert report["data_dir_length"] == len(os.path.abspath(secret))
    assert set(report["operations"]) == {"upload_object", "upload_object_temporary", "stage_directory",
                                         "staged_hard_link", "pending_face_crop"}


@pytest.mark.skipif(sys.platform != "win32", reason="Reproduces Windows MAX_PATH handling only")
def test_windows_exercise_separates_os_path_handling(tmp_path):
    short = probe.exercise(tmp_path, 0)
    assert short["staged_hard_link"] == "ok"
    deep = probe.exercise(tmp_path, 118)
    assert deep["staged_hard_link_length"] >= 260
    if probe.long_paths_enabled():
        assert deep["staged_hard_link"] == "ok"
    else:
        assert deep["staged_hard_link"].startswith("FileNotFoundError winerror=3")
