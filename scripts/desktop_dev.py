"""Open source-development SentriFace in the opt-in desktop window (#239).

Unreleased engineering feature. Browser operation through run.sh / run.ps1 dev
remains the default. This launcher verifies the pinned Electron runtime by
SHA-256, then starts the host with a sanitized environment. It never uses the
installed-product data directory and never redistributes the runtime.

    ./run.sh desktop            # macOS / Linux
    .\\run.ps1 desktop          # Windows
    python scripts/desktop_dev.py --data-dir PATH [--runtime dev|onnx] [--archive ZIP]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
CACHE = ROOT / ".desktop-runtime"
EXECUTABLES = {
    "win32-x64": "electron.exe",
    "linux-x64": "electron",
    "darwin-arm64": "Electron.app/Contents/MacOS/Electron",
}


def runtime_target() -> str:
    machine = platform.machine().lower()
    if sys.platform == "win32" and machine in {"amd64", "x86_64"}:
        return "win32-x64"
    if sys.platform == "linux" and machine in {"x86_64", "amd64"}:
        return "linux-x64"
    if sys.platform == "darwin" and machine == "arm64":
        return "darwin-arm64"
    raise SystemExit(f"Desktop mode is not available for {sys.platform} {machine}.")


def _digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def ensure_runtime(archive: Path | None = None) -> Path:
    """Return the verified Electron executable, downloading the pinned archive once."""
    pin = json.loads((DESKTOP / "runtime.json").read_text(encoding="utf-8"))
    target = runtime_target()
    version, expected = pin["electron"], pin["archives"][target]
    runtime = CACHE / f"electron-{version}-{target}"
    executable = runtime / EXECUTABLES[target]
    stamp = runtime / ".sentriface-verified"
    if executable.is_file() and stamp.is_file() and stamp.read_text(encoding="ascii").strip() == expected:
        return executable
    CACHE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        download = Path(temp) / "electron.zip"
        if archive is not None:
            shutil.copyfile(archive, download)
        else:
            url = pin["url"].format(version=version, target=target)
            print(f"Downloading the pinned desktop runtime Electron {version} ({target})...")
            with urllib.request.urlopen(url, timeout=300) as response, download.open("wb") as out:
                shutil.copyfileobj(response, out)
        actual = _digest(download)
        if actual != expected:
            raise SystemExit("The desktop runtime archive failed verification. Nothing was extracted.")
        staging = Path(temp) / "runtime"
        if sys.platform == "darwin":
            # ditto preserves the application bundle's links and permissions.
            subprocess.run(["ditto", "-x", "-k", str(download), str(staging)], check=True)
        else:
            with zipfile.ZipFile(download) as bundle:
                bundle.extractall(staging)
            if sys.platform == "linux":
                (staging / "electron").chmod(0o755)
                for helper in ("chrome_crashpad_handler", "chrome-sandbox"):
                    if (staging / helper).exists():
                        (staging / helper).chmod(0o755)
        if runtime.exists():
            shutil.rmtree(runtime)
        staging.replace(runtime)
        stamp.write_text(expected, encoding="ascii")
    return executable


def host_environment(env: dict[str, str]) -> dict[str, str]:
    """Drop variables that change how Electron, Node or Python load code."""
    blocked = ("ELECTRON_", "NODE_", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "SENTRIFACE_")
    return {name: value for name, value in env.items() if not name.upper().startswith(blocked)}


def host_command(executable: Path, data_dir: Path, runtime: str, entry: Path | None = None,
                 profile: str | None = None) -> list[str]:
    command = [
        str(executable),
        str(entry or DESKTOP),
        f"--sentriface-data-dir={data_dir}",
        f"--sentriface-python={Path(sys.executable).absolute()}",
        f"--sentriface-runtime={runtime}",
    ]
    if profile:
        # The backend repeats the eligibility check before opening any data (#242).
        command.append(f"--sentriface-profile={profile}")
    return command


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", type=Path, required=True, help="source-development library location")
    parser.add_argument("--runtime", choices=("dev", "onnx"), default="dev")
    parser.add_argument("--development-profile", choices=("civilian", "defence"),
                        help="simulate Civilian or Defence in unlicensed source development (#242)")
    parser.add_argument("--archive", type=Path, help="pre-downloaded pinned Electron ZIP for offline machines")
    parser.add_argument("--fetch-only", action="store_true", help="verify the runtime and exit")
    args = parser.parse_args(argv)
    executable = ensure_runtime(args.archive)
    if args.fetch_only:
        print(executable)
        return 0
    data_dir = args.data_dir.expanduser().absolute()
    print("SentriFace desktop mode (unreleased engineering feature)")
    print(f"Source-development data: {data_dir}")
    if args.development_profile:
        print(f"Development profile: {args.development_profile} (simulated; no licence is issued or changed)")
    command = host_command(executable, data_dir, args.runtime, profile=args.development_profile)
    return subprocess.call(command, env=host_environment(dict(os.environ)), cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
