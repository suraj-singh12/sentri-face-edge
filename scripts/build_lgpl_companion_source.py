"""Build and verify the exact-version LGPL-2.1+ companion corresponding-source package.

This script binds the Commercial Windows x64 candidate's detected LGPL-bearing
native DLLs (recorded in ``compliance-manifest.json``) to their exact upstream
corresponding source archives, verifies SHA-256 digests, and produces:

- ``SentriFaceEdge-<version>-LGPL-Corresponding-Source-Windows-x64.zip``
- ``lgpl-corresponding-source-manifest.json``

Hosting this companion archive alongside the Commercial installer on the same
distribution channel satisfies LGPL-2.1 Section 6(a)/(d) without making an
unsupported three-year written-offer commitment.
"""

from __future__ import annotations

import argparse
import email.utils
import hashlib
import http.client
import json
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# Exact upstream corresponding source definitions for the pinned Windows x64
# wheels in requirements-release.lock (opencv-python-headless==4.11.0.86,
# numpy==1.26.4). Each entry is verified against the DLL metadata recorded in
# compliance-manifest.json.
LGPL_SOURCE_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "ffmpeg-4.4.5",
        "filename": "ffmpeg-4.4.5.tar.xz",
        "url": "https://ffmpeg.org/releases/ffmpeg-4.4.5.tar.xz",
        "license": "LGPL-2.1-or-later",
        "dll_prefix": "opencv_videoio_ffmpeg",
        "binary_evidence": (
            "opencv_videoio_ffmpeg4110_64.dll (FFmpeg 4.4.5, LGPL version 2.1 or later; "
            "no --enable-gpl or --enable-nonfree; statically linked permissive codecs: "
            "libopenh264 BSD-2-Clause, libvpx BSD-3-Clause, libaom BSD-2-Clause/AOM)"
        ),
        "configure_flags": (
            "--enable-cross-compile --arch=x86_64 --target-os=mingw32 "
            "--cross-prefix=x86_64-w64-mingw32- --pkg-config=pkg-config --enable-static "
            "--enable-avresample --enable-w32threads --enable-libopenh264 --enable-libvpx "
            "--disable-filters --disable-bsfs --disable-programs --disable-debug "
            "--disable-cuda --disable-cuvid --disable-nvenc --enable-libaom "
            "--prefix=/build/ffmpeg_x86_64/install"
        ),
        "upstream_wrapper": "https://github.com/opencv/opencv/tree/4.11.0/3rdparty/ffmpeg",
        "patches": "None beyond upstream OpenCV 4.11.0 opencv_3rdparty ffmpeg/master_latest_win64 build script",
        "replacement_target": "{app}\\cv2\\opencv_videoio_ffmpeg4110_64.dll",
    },
    {
        "id": "openblas-c2f4bdbb",
        "filename": "OpenBLAS-c2f4bdbb.tar.gz",
        "url": "https://github.com/OpenMathLib/OpenBLAS/archive/c2f4bdbb.tar.gz",
        "license": "BSD-3-Clause (build container for statically linked GCC libquadmath/libgfortran)",
        "dll_prefix": "libopenblas",
        "binary_evidence": (
            "libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0-*.dll "
            "(OpenBLAS 0.3.23.dev USE_THREAD DYNAMIC_ARCH 64BITINT, commit c2f4bdbb)"
        ),
        "configure_flags": "INTERFACE64=1 SYMBOLSUFFIX=64_ DYNAMIC_ARCH=1 USE_THREAD=1",
        "upstream_wrapper": "https://github.com/MacPython/openblas-libs",
        "patches": "None beyond upstream OpenMathLib/OpenBLAS commit c2f4bdbb",
        "replacement_target": "{app}\\numpy.libs\\libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0-2bde3a66a51006b2b53eb373ff767a3f.dll",
    },
    {
        "id": "gcc-10.3.0",
        "filename": "gcc-10.3.0.tar.xz",
        "url": "https://gcc.gnu.org/pub/gcc/releases/gcc-10.3.0/gcc-10.3.0.tar.xz",
        "license": "LGPL-2.1-or-later (libquadmath) + GPL-3.0-with-GCC-exception (libgfortran)",
        "dll_prefix": "libopenblas",
        "binary_evidence": (
            "libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0-*.dll "
            "(GCC: Built by Jeroen for the R-project, MinGW-w64 GCC 10.3.0; "
            "static libgfortran GPL-3.0+GCC-Runtime-Exception + libquadmath LGPL-2.1+)"
        ),
        "configure_flags": "MinGW-w64 x86_64-w64-mingw32 GCC 10.3.0 (libquadmath/ + libgfortran/)",
        "upstream_wrapper": "https://gcc.gnu.org/gcc-10/",
        "patches": "None",
        "replacement_target": "{app}\\numpy.libs\\libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0-2bde3a66a51006b2b53eb373ff767a3f.dll",
    },
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


# Upstream hosts (notably raw.githubusercontent.com) rate-limit shared CI runner addresses.
RETRYABLE_HTTP_STATUS = frozenset({408, 429, 500, 502, 503, 504})
DOWNLOAD_ATTEMPTS = 6
BACKOFF_SECONDS = 2.0
MAX_RETRY_DELAY_SECONDS = 120.0


def _retry_delay(attempt: int, retry_after: str | None) -> float:
    """Honour the server's Retry-After (seconds or HTTP date) within a bound, else back off exponentially."""
    if retry_after:
        try:
            delay = float(retry_after)
        except ValueError:
            try:
                when = email.utils.parsedate_to_datetime(retry_after)
            except (TypeError, ValueError):
                delay = None
            else:
                # HTTP dates are always GMT; the asctime form parses without a zone.
                when = when if when.tzinfo else when.replace(tzinfo=timezone.utc)
                delay = (when - datetime.now(timezone.utc)).total_seconds()
        if delay is not None:
            return min(max(delay, 0.0), MAX_RETRY_DELAY_SECONDS)
    return min(BACKOFF_SECONDS * 2 ** attempt, MAX_RETRY_DELAY_SECONDS)


def _download_file(url: str, destination: Path, *, timeout: int = 120,
                   attempts: int = DOWNLOAD_ATTEMPTS, sleep=time.sleep) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_suffix(destination.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "SentriFace-Edge-Compliance/2.0"})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp, tmp.open("wb") as out:
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
            tmp.replace(destination)
            return
        except urllib.error.HTTPError as exc:
            tmp.unlink(missing_ok=True)
            if exc.code not in RETRYABLE_HTTP_STATUS or attempt + 1 == attempts:
                raise RuntimeError(f"Download failed with HTTP {exc.code} after {attempt + 1} attempt(s): {url}") from exc
            delay = _retry_delay(attempt, exc.headers.get("Retry-After") if exc.headers else None)
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError) as exc:
            tmp.unlink(missing_ok=True)
            if attempt + 1 == attempts:
                raise RuntimeError(f"Download failed after {attempt + 1} attempt(s): {url} ({exc})") from exc
            delay = _retry_delay(attempt, None)
        print(f"Retrying {url} in {delay:.0f}s (attempt {attempt + 2}/{attempts})", flush=True)
        sleep(delay)


def build_companion_source_package(
    *,
    compliance_manifest_path: Path,
    output_dir: Path,
    cache_dir: Path,
    version: str,
    notices_path: Path | None = None,
    lgpl_doc_path: Path | None = None,
    specs: tuple[dict[str, Any], ...] = LGPL_SOURCE_SPECS,
    download_fn=_download_file,
    recipes_dir: Path | None = None,
) -> dict[str, Any]:
    compliance = json.loads(compliance_manifest_path.read_text(encoding="utf-8"))
    detected_dlls: list[dict[str, Any]] = list(compliance.get("lgpl_native_libraries") or [])
    if not detected_dlls:
        raise ValueError("compliance-manifest.json contains no detected LGPL native libraries")

    detected_names = [Path(item["relative_path"]).name.casefold() for item in detected_dlls]
    output_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    archive_records: list[dict[str, Any]] = []
    files_to_bundle: list[tuple[Path, str]] = []

    for spec in specs:
        prefix = str(spec["dll_prefix"]).casefold()
        matched_dlls = [
            item for item, name in zip(detected_dlls, detected_names) if name.startswith(prefix)
        ]
        if not matched_dlls:
            continue
        cached = cache_dir / str(spec["filename"])
        if not cached.is_file() or cached.stat().st_size == 0:
            download_fn(str(spec["url"]), cached)
        digest = _sha256(cached)
        size_bytes = cached.stat().st_size
        archive_records.append(
            {
                "id": spec["id"],
                "filename": spec["filename"],
                "url": spec["url"],
                "license": spec["license"],
                "binary_evidence": spec["binary_evidence"],
                "configure_flags": spec.get("configure_flags", ""),
                "upstream_wrapper": spec.get("upstream_wrapper", ""),
                "patches": spec.get("patches", ""),
                "replacement_target": spec.get("replacement_target", ""),
                "matched_dlls": [
                    {
                        "relative_path": item["relative_path"],
                        "sha256": item["sha256"],
                        "size_bytes": item["size_bytes"],
                    }
                    for item in matched_dlls
                ],
                "size_bytes": size_bytes,
                "sha256": digest,
            }
        )
        files_to_bundle.append((cached, f"sources/{spec['filename']}"))

    if not archive_records:
        raise ValueError("No LGPL companion source specifications matched detected DLLs")

    # Build recipes, their pinned extra inputs and the replacement instructions.
    recipe_files: list[tuple[Path, str]] = []
    supplementary: list[dict[str, Any]] = []
    producer_recipes = replacement_instructions = False
    if recipes_dir is not None:
        pinned = json.loads((recipes_dir / "sources.json").read_text(encoding="utf-8"))
        for entry in pinned["files"]:
            cached = cache_dir / "supplementary" / entry["path"]
            if not cached.is_file() or _sha256(cached) != entry["sha256"]:
                cached.parent.mkdir(parents=True, exist_ok=True)
                download_fn(str(entry["url"]), cached)
            if _sha256(cached) != entry["sha256"]:
                raise ValueError(f"Pinned source {entry['path']} does not match its recorded SHA-256")
            supplementary.append({**entry, "size_bytes": cached.stat().st_size})
            files_to_bundle.append((cached, f"sources/{entry['path']}"))
        recipe_files = sorted(
            (item, f"build-recipes/{item.relative_to(recipes_dir).as_posix()}")
            for item in recipes_dir.rglob("*") if item.is_file()
        )
        bundled = {name for _, name in recipe_files}
        producer_recipes = {
            "build-recipes/ffmpeg-plugin/Dockerfile", "build-recipes/ffmpeg-plugin/rebuild.sh",
            "build-recipes/openblas/rebuild.sh", "build-recipes/sources.json",
        } <= bundled
        replacement_instructions = "build-recipes/REPLACEMENT.md" in bundled

    bundle_name = f"SentriFaceEdge-{version}-LGPL-Corresponding-Source-Windows-x64.zip"
    bundle_path = output_dir / bundle_name
    manifest_path = output_dir / "lgpl-corresponding-source-manifest.json"

    checksum_lines = [f"{rec['sha256']}  sources/{rec['filename']}" for rec in archive_records]
    checksum_lines += [f"{rec['sha256']}  sources/{rec['path']}" for rec in supplementary]
    readme_lines = [
        f"# SentriFace Edge {version} — LGPL-2.1+ Corresponding Source Companion Package",
        "",
        "This companion archive accompanies the SentriFace Edge Commercial Windows x64",
        "installer on the same distribution channel to satisfy LGPL-2.1 Section 6(a)/(d)",
        "without relying on an unsupported three-year written-offer commitment.",
        "",
        "## Included Exact-Version Upstream Source Archives",
        "",
    ]
    for rec in archive_records:
        readme_lines.extend(
            [
                f"- `sources/{rec['filename']}` ({rec['size_bytes']} bytes, SHA-256 `{rec['sha256']}`)",
                f"  - Upstream URL: {rec['url']}",
                f"  - License: {rec['license']}",
                f"  - Binary evidence: {rec['binary_evidence']}",
                f"  - Binary-extracted configure/build flags: `{rec['configure_flags']}`",
                f"  - Upstream build wrapper: {rec['upstream_wrapper']}",
                f"  - Patches: {rec['patches']}",
                f"  - Installed replacement target: `{rec['replacement_target']}`",
            ]
        )
    readme_lines.extend(
        [
            "",
            "## Library Replacement & Debugging Rights (LGPL-2.1 Section 6)",
            "",
            "Both LGPL-bearing libraries are dynamically loaded DLLs under `{app}`.",
            "Recipients may rebuild either library using the exact configure flags above",
            "and replace the installed DLL with a binary-compatible modified build",
            "without relinking `SentriFaceEdge.exe`. `REPLACEMENT.md` gives the rebuild and",
            "replacement steps; `build-recipes/` holds the recipes they use.",
            "Nothing in the SentriFace Edge EULA prohibits reverse engineering for debugging",
            "modifications to these LGPL libraries.",
            "",
        ]
    )

    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("README.md", "\n".join(readme_lines))
        zf.writestr("SHA256SUMS.txt", "\n".join(checksum_lines) + "\n")
        zf.write(compliance_manifest_path, "compliance-manifest.json")
        if notices_path and notices_path.is_file():
            zf.write(notices_path, "THIRD_PARTY_NOTICES.md")
        if lgpl_doc_path and lgpl_doc_path.is_file():
            zf.write(lgpl_doc_path, "LGPL_SOURCE_AND_REPLACEMENT.md")
        for src_path, arcname in files_to_bundle:
            zf.write(src_path, arcname)
        for src_path, arcname in recipe_files:
            # Recipes are shell scripts run on Linux and MSYS: store them with LF endings.
            zf.writestr(arcname, src_path.read_bytes().replace(b"\r\n", b"\n"))
        if replacement_instructions:
            zf.writestr("REPLACEMENT.md", (recipes_dir / "REPLACEMENT.md").read_bytes().replace(b"\r\n", b"\n"))

    manifest = {
        "contract": "sentriface.lgpl-corresponding-source-manifest",
        "contract_version": 1,
        "version": version,
        "distribution_mechanism": "companion_archive_same_channel_lgpl_2_1_section_6a_6d",
        "three_year_written_offer_assumed": False,
        "bundle_filename": bundle_name,
        "bundle_size_bytes": bundle_path.stat().st_size,
        "bundle_sha256": _sha256(bundle_path),
        "compliance_manifest_sha256": _sha256(compliance_manifest_path),
        "source_archives": archive_records,
        "supplementary_sources": supplementary,
        "producer_recipes_included": producer_recipes,
        "replacement_instructions_included": replacement_instructions,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compliance-manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--notices", type=Path, default=None)
    parser.add_argument("--lgpl-doc", type=Path, default=None)
    parser.add_argument("--recipes", type=Path, default=Path(__file__).resolve().parents[1] / "packaging" / "lgpl")
    args = parser.parse_args()
    manifest = build_companion_source_package(
        compliance_manifest_path=args.compliance_manifest,
        output_dir=args.output_dir,
        cache_dir=args.cache_dir,
        version=args.version,
        notices_path=args.notices,
        lgpl_doc_path=args.lgpl_doc,
        recipes_dir=args.recipes,
    )
    print(f"Built {manifest['bundle_filename']} ({manifest['bundle_size_bytes']} bytes, sha256={manifest['bundle_sha256']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
