"""Report the path lengths the upload flow creates under a data directory (#199).

Standard library only. Prints lengths and outcomes, never the paths themselves.
`--exercise` (Windows only) repeats the same directory, write, hard-link and
stat operations with dummy bytes in a new disposable folder at a short depth
and at the measured depth. This separates operating-system path handling from
application, browser and harness causes without starting SentriFace.
"""

import argparse
import json
import os
import sys
import tempfile
import uuid
from pathlib import Path

MAX_PATH = 260             # Includes the terminating NUL, so 259 usable characters.
DIRECTORY_LIMIT = 248      # CreateDirectoryW keeps room for an 8.3 file name.
LONG_PATH_THRESHOLD = 240  # secure_files.win_long_path switches to \\?\ at this length.
DIGEST, UPLOAD_ID, STAGE_ID, CROP_ID, TEMP = 64, 32, 32, 36, 12


def lengths(data_dir_length, relative_parent_length=0, suffix=".jpg"):
    """Character counts for each managed path, mirroring api_server and secure_files."""
    objects = data_dir_length + len("\\uploads\\objects")
    batch = data_dir_length + len("\\uploads\\batches\\") + UPLOAD_ID
    stage = batch + (1 + relative_parent_length if relative_parent_length else 0)
    return {
        "upload_object": objects + 1 + DIGEST + len(suffix),
        "upload_object_temporary": objects + 2 + DIGEST + len(suffix) + 1 + TEMP + len(".tmp"),
        "stage_directory": stage,
        "staged_hard_link": stage + 1 + DIGEST + 1 + STAGE_ID + len(suffix),
        "pending_face_crop": data_dir_length + len("\\faces\\pending\\") + CROP_ID + len(".jpg"),
    }


def classify(values):
    out = {}
    for name, length in values.items():
        limit = DIRECTORY_LIMIT if name.endswith("directory") else MAX_PATH
        out[name] = {"length": length, "exceeds_limit_without_prefix": length >= limit,
                     "secure_files_prefix_applies": length >= LONG_PATH_THRESHOLD}
    return out


def failing_depth(relative_parent_length=0):
    """Smallest data directory length at which the staged hard link exceeds MAX_PATH."""
    return MAX_PATH - lengths(0, relative_parent_length)["staged_hard_link"]


def long_paths_enabled():
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            return bool(winreg.QueryValueEx(key, "LongPathsEnabled")[0])
    except OSError:
        return False


def exercise(root, target_length, suffix=".jpg"):
    """Create an object and its staged hard link exactly as _stage_upload_object does."""
    result = {}
    with tempfile.TemporaryDirectory(dir=root, ignore_cleanup_errors=True) as temp:
        data_dir = Path(temp)
        while len(os.path.abspath(data_dir)) + 1 < target_length:
            step = min(40, target_length - len(os.path.abspath(data_dir)) - 1)
            data_dir = data_dir / ("d" * step)
        stored = data_dir / "uploads" / "objects" / (("0" * DIGEST) + suffix)
        stage_dir = data_dir / "uploads" / "batches" / uuid.uuid4().hex
        staged = stage_dir / f"{stored.stem}-{uuid.uuid4().hex}{suffix}"
        result["data_dir_length"] = len(os.path.abspath(data_dir))
        result["staged_hard_link_length"] = len(os.path.abspath(staged))
        steps = (("object_directory", lambda: stored.parent.mkdir(parents=True)),
                 ("object_write", lambda: stored.write_bytes(b"dummy")),
                 ("stage_directory", lambda: stage_dir.mkdir(parents=True, exist_ok=True)),
                 ("staged_hard_link", lambda: os.link(stored, staged)),
                 ("staged_stat", lambda: staged.stat()))
        failed = False
        for name, action in steps:
            if failed:
                result[name] = "skipped"
                continue
            try:
                action()
                result[name] = "ok"
            except OSError as exc:
                failed = True
                result[name] = f"{type(exc).__name__} winerror={getattr(exc, 'winerror', None)}"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path, help="Data directory to measure. Only its length is reported.")
    parser.add_argument("--relative-parent-length", type=int, default=0,
                        help="Folder-upload relative directory length, 0 for single files")
    parser.add_argument("--exercise", action="store_true",
                        help="Windows only: reproduce the operations in a disposable folder")
    parser.add_argument("--exercise-root", type=Path, default=Path(tempfile.gettempdir()))
    args = parser.parse_args()
    length = len(os.path.abspath(args.data_dir))
    report = {"platform": sys.platform, "data_dir_length": length, "long_paths_enabled": long_paths_enabled(),
              "first_failing_data_dir_length": failing_depth(args.relative_parent_length),
              "operations": classify(lengths(length, args.relative_parent_length))}
    if args.exercise:
        if sys.platform != "win32":
            parser.error("--exercise reproduces Windows path handling only")
        report["exercise"] = {"short": exercise(args.exercise_root, 0),
                              "measured_depth": exercise(args.exercise_root, length)}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
