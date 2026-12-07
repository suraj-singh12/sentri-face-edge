from __future__ import annotations

import base64
import subprocess
from unittest.mock import patch

import pytest

from sentriface.folder_picker import FolderPickerUnavailable, select_safety_copy_folder


@pytest.mark.parametrize("system,output,expected", [
    ("Darwin", "/Volumes/安全 Copy/\n", "/Volumes/安全 Copy/"),
    ("Darwin", "\n", None),
    ("Darwin", "/Volumes/Copy\n\n", "/Volumes/Copy\n"),
    ("Windows", "C:\\Safety Copy\\é", "C:\\Safety Copy\\é"),
    ("Windows", "\\\\server\\share\\Safety", "\\\\server\\share\\Safety"),
    ("Windows", "", None),
])
def test_native_result_and_cancellation(system, output, expected):
    with patch("sentriface.folder_picker.platform.system", return_value=system), patch(
        "sentriface.folder_picker.subprocess.run", return_value=subprocess.CompletedProcess([], 0, output, "")
    ) as run:
        assert select_safety_copy_folder() == expected
    command = run.call_args.args[0]
    assert run.call_args.kwargs["timeout"] == 300
    assert "shell" not in run.call_args.kwargs
    if system == "Windows":
        assert "-STA" in command
        script = base64.b64decode(command[-1]).decode("utf-16-le")
        assert "FolderBrowserDialog" in script
        assert "$dialog.Dispose()" in script
        assert "$owner.TopMost = $true" in script
    else:
        assert command[0] == "/usr/bin/osascript"
        assert "on error number -128" in command[-1]


@pytest.mark.parametrize("failure", [OSError("unavailable"), subprocess.TimeoutExpired("dialog", 300), subprocess.CalledProcessError(1, "dialog")])
def test_native_failure_provides_typed_fallback(failure):
    with patch("sentriface.folder_picker.platform.system", return_value="Darwin"), patch(
        "sentriface.folder_picker.subprocess.run", side_effect=failure
    ), pytest.raises(FolderPickerUnavailable, match="Type a folder location"):
        select_safety_copy_folder()


def test_unsupported_desktop_and_invalid_result():
    with patch("sentriface.folder_picker.platform.system", return_value="Linux"), patch(
        "sentriface.folder_picker.subprocess.run"
    ) as run, pytest.raises(FolderPickerUnavailable, match="Type a folder location"):
        select_safety_copy_folder()
    run.assert_not_called()
    with patch("sentriface.folder_picker.platform.system", return_value="Darwin"), patch(
        "sentriface.folder_picker.subprocess.run", return_value=subprocess.CompletedProcess([], 0, "relative", "")
    ), pytest.raises(FolderPickerUnavailable, match="invalid location"):
        select_safety_copy_folder()
