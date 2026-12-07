"""Native desktop folder selection for an authenticated Safety Copy request."""

from __future__ import annotations

import base64
import platform
from pathlib import PurePosixPath, PureWindowsPath
import subprocess


class FolderPickerUnavailable(RuntimeError):
    pass


def select_safety_copy_folder() -> str | None:
    system = platform.system()
    if system == "Darwin":
        # osascript runs the dialog in the signed-in desktop session.
        script = '''
try
    activate
    set chosenFolder to choose folder with prompt "Choose a Safety Copy folder for SentriFace Edge"
    return POSIX path of chosenFolder
on error number -128
    return ""
end try
'''
        command = ["/usr/bin/osascript", "-e", script]
    elif system == "Windows":
        # Windows PowerShell and WinForms ship with supported Windows desktops.
        # A topmost owner keeps the dialog above the browser without a new GUI runtime.
        script = '''
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$owner = New-Object System.Windows.Forms.Form
$dialog = New-Object System.Windows.Forms.FolderBrowserDialog
try {
    $owner.TopMost = $true
    $owner.ShowInTaskbar = $false
    $owner.Opacity = 0
    $owner.Show()
    $owner.Activate()
    $dialog.Description = 'Choose a Safety Copy folder for SentriFace Edge'
    $dialog.ShowNewFolderButton = $true
    if ($dialog.ShowDialog($owner) -eq [System.Windows.Forms.DialogResult]::OK) {
        [Console]::Write($dialog.SelectedPath)
    }
} finally {
    $dialog.Dispose()
    $owner.Dispose()
}
'''
        encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
        command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-EncodedCommand", encoded]
    else:
        raise FolderPickerUnavailable("Folder selection is unavailable here. Type a folder location instead.")
    try:
        result = subprocess.run(
            command, capture_output=True, encoding="utf-8", timeout=300, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if system == "Windows" else 0,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        raise FolderPickerUnavailable(
            "The folder dialog could not complete. Type a folder location or try Browse again."
        ) from exc
    selected = result.stdout.removesuffix("\n") if system == "Darwin" else result.stdout
    if not selected:
        return None
    path_type = PureWindowsPath if system == "Windows" else PurePosixPath
    if not path_type(selected).is_absolute():
        raise FolderPickerUnavailable("The folder dialog returned an invalid location. Type a folder location instead.")
    return selected
