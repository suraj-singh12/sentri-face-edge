"""Corresponding source for the experimental desktop installers (#236 W3, #251).

Produces, next to each other:

* the existing LGPL companion for the compiled service's native libraries,
  unchanged (``build_lgpl_companion_source.build_companion_source_package``);
* ``SentriFaceEdgeDesktop-<version>-FFmpeg-Corresponding-Source-Electron-<electron>.zip``
  for the ``ffmpeg.dll`` the desktop package ships: the exact Chromium
  ``third_party/ffmpeg`` revision pinned by the Chromium release inside the
  pinned Electron, Electron's FFmpeg patches and build arguments for that tag,
  checksums, and build and replacement instructions;
* ``desktop-corresponding-source-manifest.json`` binding both to the shipped
  binaries' pinned hashes.

Needs network access to chromium.googlesource.com and github.com, and git. Runs on
the hosted packaging runner. Nothing here is protected: the output is public
source, and may be published with the installers it accompanies.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import build_lgpl_companion_source as lgpl

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "desktop" / "runtime.json"
TARGET = "win32-x64"
CHROMIUM_DEPS = "https://chromium.googlesource.com/chromium/src/+/refs/tags/{chromium}/DEPS?format=TEXT"
FFMPEG_GIT = "https://chromium.googlesource.com/chromium/third_party/ffmpeg"
ELECTRON_RAW = "https://raw.githubusercontent.com/electron/electron/v{electron}/{path}"
# Electron files that define how its ffmpeg.dll is built.
ELECTRON_FILES = ("build/args/ffmpeg.gn", "build/args/all.gn", "build/args/release.gn", "patches/config.json", "LICENSE")
DEPS_PATTERN = re.compile(r"chromium/third_party/ffmpeg\.git'\s*\+\s*'@'\s*\+\s*'([0-9a-f]{40})'")


def sha256(path: Path) -> str:
    return lgpl._sha256(path)


def ffmpeg_revision(deps_text: str) -> str:
    revisions = set(DEPS_PATTERN.findall(deps_text))
    if len(revisions) != 1:
        raise SystemExit("Chromium DEPS does not name exactly one third_party/ffmpeg revision")
    return revisions.pop()


def fetch_source(revision: str, cache: Path) -> tuple[Path, str]:
    """Exact revision as a git archive, plus its tree id (the content address)."""
    archive = cache / f"chromium-third_party-ffmpeg-{revision}.tar.gz"
    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp) / "ffmpeg"

        def run(*args: str) -> subprocess.CompletedProcess:
            return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)

        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        run("fetch", "--depth", "1", "--no-tags", FFMPEG_GIT, revision)
        fetched = run("rev-parse", "FETCH_HEAD").stdout.strip()
        if fetched != revision:
            raise SystemExit("Fetched FFmpeg revision does not match DEPS")
        tree = run("rev-parse", "FETCH_HEAD^{tree}").stdout.strip()
        if not archive.is_file():
            run("-c", "core.autocrlf=false", "archive", "--format=tar.gz", f"--prefix=ffmpeg-{revision[:12]}/",
                "-o", str(archive), "FETCH_HEAD")
    return archive, tree


def build(dist: Path, output: Path, cache: Path, version: str, notices: Path | None, download=lgpl._download_file) -> dict:
    pin = json.loads(RUNTIME.read_text(encoding="utf-8"))
    electron, chromium = pin["electron"], pin["chromium"]
    output.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)

    # 1. The service's existing LGPL companion, built exactly as for the browser installer.
    service = lgpl.build_companion_source_package(
        compliance_manifest_path=dist / "compliance-manifest.json", output_dir=output, cache_dir=cache / "service",
        version=version, notices_path=notices, recipes_dir=ROOT / "packaging" / "lgpl", download_fn=download,
    )

    # 2. Electron's FFmpeg: revision from Chromium's DEPS at the release Electron pins.
    deps = cache / f"chromium-{chromium}-DEPS"
    download(CHROMIUM_DEPS.format(chromium=chromium), deps.with_suffix(".b64"))
    deps.write_bytes(base64.b64decode(deps.with_suffix(".b64").read_bytes()))
    revision = ffmpeg_revision(deps.read_text(encoding="utf-8"))
    source, tree = fetch_source(revision, cache)

    electron_dir = cache / f"electron-{electron}"
    patch_list = electron_dir / "patches" / "ffmpeg" / ".patches"
    patch_list.parent.mkdir(parents=True, exist_ok=True)
    download(ELECTRON_RAW.format(electron=electron, path="patches/ffmpeg/.patches"), patch_list)
    patches = [line.strip() for line in patch_list.read_text(encoding="utf-8").splitlines() if line.strip()]
    electron_files = [*ELECTRON_FILES, *(f"patches/ffmpeg/{name}" for name in patches)]
    recorded = []
    for relative in electron_files:
        target = electron_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        download(ELECTRON_RAW.format(electron=electron, path=relative), target)
        recorded.append({"path": f"electron/{relative}", "sha256": sha256(target), "size_bytes": target.stat().st_size})
    recorded.append({"path": "electron/patches/ffmpeg/.patches", "sha256": sha256(patch_list), "size_bytes": patch_list.stat().st_size})
    args = (electron_dir / "build" / "args" / "ffmpeg.gn").read_text(encoding="utf-8")
    for setting in ('ffmpeg_branding = "Chromium"', "proprietary_codecs = false", "is_component_ffmpeg = true"):
        if setting not in args:
            raise SystemExit(f"Electron's ffmpeg.gn no longer sets {setting}")

    dll = pin["ffmpeg"]["library"][TARGET]
    archive_url = pin["ffmpeg"]["url"].format(version=electron, target=TARGET)
    readme = f"""# FFmpeg corresponding source · SentriFace Edge Desktop (Experimental) {version}

This archive accompanies the experimental SentriFace Edge Desktop and SentriFace Edge Flex
Desktop installers. It is the corresponding source of the one LGPL library those installers
add to the browser edition: `ffmpeg.dll` in the installation folder. The service's own LGPL
libraries are covered by the separate companion
`{service['bundle_filename']}`.

## Shipped binary

| | |
|---|---|
| File | `ffmpeg.dll` (installation folder) |
| SHA-256 | `{dll}` |
| Obtained from | `{archive_url}` (SHA-256 `{pin['ffmpeg']['archives'][TARGET]}`), Electron's own FFmpeg build |
| Licence | GNU Lesser General Public License version 2.1 or later (see `COPYING.LGPLv2.1` inside the source) |
| Codecs | Built with `ffmpeg_branding = "Chromium"` and `proprietary_codecs = false`: no H.264, H.265 or AAC |

SentriFace does not modify FFmpeg and plays no audio or video.

## Source in this archive

| File | What it is |
|---|---|
| `sources/{source.name}` | `{FFMPEG_GIT}` at revision `{revision}` (git tree `{tree}`), the revision pinned by Chromium {chromium} `DEPS`, the Chromium release inside Electron {electron}. SHA-256 `{sha256(source)}` |
| `electron/patches/ffmpeg/` | The {len(patches)} patches Electron v{electron} applies to that tree, in the order listed in `.patches` |
| `electron/build/args/ffmpeg.gn`, `all.gn`, `release.gn` | The build arguments of Electron's FFmpeg build |
| `electron/patches/config.json`, `electron/LICENSE` | Where each patch directory applies; Electron's licence |
| `chromium-DEPS` | Chromium {chromium} `DEPS`, naming the FFmpeg revision |
| `SHA256SUMS.txt` | Digests of every file above |

## Rebuilding

Follow Electron's build documentation for tag `v{electron}` (depot_tools, `gclient` with
`src/electron` at `v{electron}`, which syncs Chromium {chromium} and applies the patches above), then:

```
gn gen out/ffmpeg --args="import(\\"//electron/build/args/ffmpeg.gn\\") target_cpu=\\"x64\\""
ninja -C out/ffmpeg electron:electron_ffmpeg_zip
```

The result `ffmpeg.zip` contains `ffmpeg.dll`. Its bytes will not match the shipped file exactly
unless the toolchain matches Electron's release builders; its interface does.

## Replacing the library

1. Close SentriFace (the installer and uninstaller do this for you; otherwise close its window).
2. As an administrator, replace `C:\\Program Files\\SentriFace Edge Desktop Experimental\\ffmpeg.dll`
   with your build of the same FFmpeg interface for Chromium {chromium}.
3. Open SentriFace. The application's integrity check covers its own scripts (`resources\\app.asar`),
   not `ffmpeg.dll`, so a replaced library loads. Reinstalling restores the original.

You may modify the library for your own use and reverse engineer the combination to debug such
modifications, as the LGPL permits.
"""
    sums = [f"{sha256(source)}  sources/{source.name}", f"{sha256(deps)}  chromium-DEPS"]
    sums += [f"{item['sha256']}  {item['path']}" for item in recorded]
    name = f"SentriFaceEdgeDesktop-{version}-FFmpeg-Corresponding-Source-Electron-{electron}.zip"
    bundle = output / name
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("README.md", readme)
        zf.writestr("SHA256SUMS.txt", "\n".join(sums) + "\n")
        zf.write(source, f"sources/{source.name}")
        zf.write(deps, "chromium-DEPS")
        for item in recorded:
            zf.write(electron_dir / item["path"].removeprefix("electron/"), item["path"])
        if notices and notices.is_file():
            zf.write(notices, "THIRD_PARTY_NOTICES.md")

    manifest = {
        "contract": "sentriface.desktop-corresponding-source", "contract_version": 1, "version": version,
        "electron": electron, "chromium": chromium,
        "service_companion": {key: service[key] for key in ("bundle_filename", "bundle_sha256", "bundle_size_bytes")},
        "ffmpeg_companion": {
            "bundle_filename": name, "bundle_sha256": sha256(bundle), "bundle_size_bytes": bundle.stat().st_size,
            "shipped_dll_sha256": dll, "shipped_from": archive_url, "ffmpeg_git": FFMPEG_GIT,
            "ffmpeg_revision": revision, "ffmpeg_tree": tree, "source_archive": source.name,
            "source_archive_sha256": sha256(source), "chromium_deps_sha256": sha256(deps),
            "electron_files": recorded, "patches": patches,
            "build_args": {"ffmpeg_branding": "Chromium", "proprietary_codecs": False, "is_component_ffmpeg": True},
        },
        "legal_clearance_claimed": False,
    }
    (output / "desktop-corresponding-source-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                                                      encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dist", type=Path, required=True, help="Folder holding the build's compliance-manifest.json")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--notices", type=Path, default=ROOT / "THIRD_PARTY_NOTICES.md")
    args = parser.parse_args()
    manifest = build(args.dist, args.output_dir, args.cache_dir, args.version, args.notices)
    print(json.dumps({k: manifest["ffmpeg_companion"][k] for k in ("bundle_filename", "ffmpeg_revision", "bundle_sha256")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
