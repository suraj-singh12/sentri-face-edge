"""Assemble the experimental Windows desktop application folder (#236 W3).

Called by ``build_release.ps1 -DesktopExperimental`` after the Nuitka backend has
passed its smoke test, payload authorization and licence collection. Produces:

    <output>/SentriFaceEdgeDesktop.exe      Electron host (renamed, fused, unsigned)
    <output>/resources/app.asar             the host scripts only, integrity-checked
    <output>/ffmpeg.dll                     Electron's open-codec FFmpeg build
    <output>/backend/...                    the compiled backend distribution
    <output>/licenses/desktop-runtime/...   Electron, Chromium and FFmpeg notices

and ``desktop-build-manifest.json`` beside it with every input and output hash.
Inputs are downloaded once into ``.desktop-runtime`` and verified by SHA-256 before
use. Nothing here signs, uploads or publishes anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
TOOLS = DESKTOP / "packaging"
CACHE = ROOT / ".desktop-runtime"
TARGET = "win32-x64"
HOST_EXECUTABLE = "SentriFaceEdgeDesktop.exe"
BACKEND_EXECUTABLE = "SentriFaceEdge.exe"
PRODUCTS = {"edge": "SentriFace Edge Desktop (Experimental)", "flex": "SentriFace Edge Flex Desktop (Experimental)"}
# Electron runtime files that are notices, not code. Moved so they cannot be mistaken
# for the SentriFace licence installed beside them.
RUNTIME_NOTICES = ("LICENSE", "LICENSES.chromium.html")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def pins() -> dict:
    return json.loads((DESKTOP / "runtime.json").read_text(encoding="utf-8"))


def verified_archive(url: str, expected: str, name: str, supplied: Path | None = None) -> Path:
    """Return a cached archive whose SHA-256 matches the pin, downloading it once."""
    CACHE.mkdir(exist_ok=True)
    cached = CACHE / name
    if cached.is_file() and sha256(cached) == expected:
        return cached
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        download = Path(temp) / name
        if supplied is not None:
            shutil.copyfile(supplied, download)
        else:
            print(f"Downloading {name}...")
            with urllib.request.urlopen(url, timeout=300) as response, download.open("wb") as out:
                shutil.copyfileobj(response, out)
        if sha256(download) != expected:
            raise SystemExit(f"{name} failed SHA-256 verification. Nothing was used.")
        os.replace(download, cached)
    return cached


def extract(archive: Path, destination: Path) -> None:
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.namelist():
            target = (destination / member).resolve()
            if not target.is_relative_to(destination.resolve()):
                raise SystemExit("Refusing an archive entry outside the extraction folder")
        bundle.extractall(destination)


def identity(edition: str, commit: str, version: str) -> dict:
    if edition not in PRODUCTS:
        raise SystemExit("Unsupported edition")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SystemExit("The build commit must be a full lowercase SHA-1")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("The application version is invalid")
    return {
        "product": PRODUCTS[edition], "edition": edition, "commit": commit, "version": version,
        "versionQuad": version + ".0", "executable": HOST_EXECUTABLE,
    }


def ffmpeg_notice(pin: dict) -> str:
    return (
        "FFmpeg in SentriFace Edge Desktop (Experimental)\n\n"
        f"ffmpeg.dll is Electron {pin['electron']}'s FFmpeg build for {TARGET}, downloaded from\n"
        f"{pin['ffmpeg']['url'].format(version=pin['electron'], target=TARGET)}\n"
        f"archive SHA-256 {pin['ffmpeg']['archives'][TARGET]}\n"
        f"ffmpeg.dll SHA-256 {pin['ffmpeg']['library'][TARGET]}\n\n"
        "It is built from Chromium's third_party/ffmpeg with ffmpeg_branding=\"Chromium\" and\n"
        "proprietary_codecs=false, so it contains no H.264, H.265 or AAC decoders. It is\n"
        "licensed under the GNU Lesser General Public License version 2.1 or later; the\n"
        "licence text is in LICENSES.chromium.html in this folder.\n\n"
        f"Corresponding source: Chromium {pin['chromium']} third_party/ffmpeg, as used by\n"
        f"Electron v{pin['electron']} (https://github.com/electron/electron/tree/v{pin['electron']}).\n"
        "SentriFace does not modify FFmpeg. You may replace ffmpeg.dll in the installation\n"
        "folder with a compatible build of your own; SentriFace plays no audio or video.\n"
    )


def assemble(backend: Path, output: Path, edition: str, commit: str, version: str,
             runtime_archive: Path | None = None, ffmpeg_archive: Path | None = None,
             node: str = "node", npm: str = "npm") -> dict:
    pin = pins()
    electron = pin["electron"]
    backend_exe = backend / BACKEND_EXECUTABLE
    if not backend_exe.is_file():
        raise SystemExit("The compiled backend distribution is missing SentriFaceEdge.exe")
    if output.exists():
        raise SystemExit("The desktop output folder already exists")
    build_identity = identity(edition, commit, version)
    runtime_zip = verified_archive(pin["url"].format(version=electron, target=TARGET), pin["archives"][TARGET],
                                   f"electron-v{electron}-{TARGET}.zip", runtime_archive)
    ffmpeg_zip = verified_archive(pin["ffmpeg"]["url"].format(version=electron, target=TARGET),
                                  pin["ffmpeg"]["archives"][TARGET], f"ffmpeg-v{electron}-{TARGET}.zip", ffmpeg_archive)
    work = Path(tempfile.mkdtemp(prefix="desktop-package-", dir=output.parent))
    try:
        runtime = work / "runtime"
        extract(runtime_zip, runtime)
        codecs = work / "ffmpeg"
        extract(ffmpeg_zip, codecs)
        library = codecs / "ffmpeg.dll"
        if not library.is_file() or sha256(library) != pin["ffmpeg"]["library"][TARGET]:
            raise SystemExit("The open-codec ffmpeg.dll failed SHA-256 verification")
        bundled_ffmpeg = sha256(runtime / "ffmpeg.dll")
        # Build-only tools, exactly as locked. Install scripts never run.
        subprocess.run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=TOOLS, check=True,
                       shell=sys.platform == "win32")
        request = {"runtime": str(runtime), "ffmpeg": str(library), "output": str(output), "app": str(DESKTOP),
                   "icon": str(ROOT / "packaging" / "windows" / "SentriFace.ico"), "identity": build_identity}
        subprocess.run([node, str(TOOLS / "assemble.mjs"), json.dumps(request)], check=True)
        assembly = json.loads((output.parent / "desktop-assembly.json").read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(work, ignore_errors=True)

    notices = output / "licenses" / "desktop-runtime"
    notices.mkdir(parents=True)
    for name in RUNTIME_NOTICES:
        shutil.move(str(output / name), str(notices / name))
    (notices / "FFMPEG.txt").write_text(ffmpeg_notice(pin), encoding="utf-8")
    shutil.copytree(backend, output / "backend")

    files = [path for path in output.rglob("*") if path.is_file()]
    manifest = {
        "contract": "sentriface.desktop-experimental-build",
        "contract_version": 1,
        "channel": "experimental",
        "signed": False,
        **{key: build_identity[key] for key in ("product", "edition", "commit", "version")},
        "runtime": {
            "electron": electron, "chromium": pin["chromium"], "node": pin["node"], "v8": pin["v8"],
            "archive": runtime_zip.name, "archive_sha256": pin["archives"][TARGET],
            "ffmpeg_archive": ffmpeg_zip.name, "ffmpeg_archive_sha256": pin["ffmpeg"]["archives"][TARGET],
            "ffmpeg_replaced_sha256": bundled_ffmpeg,
        },
        "host": {"executable": HOST_EXECUTABLE, "sha256": assembly["executable_sha256"], "fuses": assembly["fuses"],
                 "asar": assembly["asar"], "ffmpeg_sha256": assembly["ffmpeg_sha256"]},
        "backend": {"executable": "backend/" + BACKEND_EXECUTABLE, "sha256": sha256(output / "backend" / BACKEND_EXECUTABLE)},
        "files": len(files),
        "bytes": sum(path.stat().st_size for path in files),
        "models_bundled": any(path.suffix.casefold() == ".onnx" for path in files),
    }
    if manifest["models_bundled"]:
        raise SystemExit("A model file reached the desktop package")
    if assembly["ffmpeg_sha256"] != pin["ffmpeg"]["library"][TARGET]:
        raise SystemExit("The assembled ffmpeg.dll is not the open-codec build")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--backend", type=Path, required=True, help="Nuitka distribution folder")
    parser.add_argument("--output", type=Path, required=True, help="Application folder to create")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--edition", choices=sorted(PRODUCTS), required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--runtime-archive", type=Path, help="Local copy of the pinned Electron archive")
    parser.add_argument("--ffmpeg-archive", type=Path, help="Local copy of the pinned FFmpeg archive")
    args = parser.parse_args(argv)
    manifest = assemble(args.backend.resolve(), args.output.resolve(), args.edition, args.commit, args.version,
                        args.runtime_archive, args.ffmpeg_archive)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"product": manifest["product"], "files": manifest["files"], "bytes": manifest["bytes"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
