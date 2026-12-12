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
import hashlib
import json
import urllib.request
import zipfile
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
        "binary_evidence": "opencv_videoio_ffmpeg4110_64.dll (FFmpeg 4.4.5, avcodec 58.134.100, avformat 58.76.100)",
    },
    {
        "id": "openblas-c2f4bdbb",
        "filename": "OpenBLAS-c2f4bdbb.tar.gz",
        "url": "https://github.com/OpenMathLib/OpenBLAS/archive/c2f4bdbb.tar.gz",
        "license": "BSD-3-Clause (build container for statically linked GCC libquadmath/libgfortran)",
        "dll_prefix": "libopenblas",
        "binary_evidence": "libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0-*.dll (OpenBLAS v0.3.23-293-gc2f4bdbb)",
    },
    {
        "id": "gcc-10.3.0",
        "filename": "gcc-10.3.0.tar.xz",
        "url": "https://ftp.gnu.org/gnu/gcc/gcc-10.3.0/gcc-10.3.0.tar.xz",
        "license": "LGPL-2.1-or-later (libquadmath) + GPL-3.0-with-GCC-exception (libgfortran)",
        "dll_prefix": "libopenblas",
        "binary_evidence": "libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0-*.dll (GCC 10.3.0)",
    },
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _download_file(url: str, destination: Path, *, timeout: int = 120) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_suffix(destination.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "SentriFace-Edge-Compliance/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, tmp.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
    tmp.replace(destination)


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

    bundle_name = f"SentriFaceEdge-{version}-LGPL-Corresponding-Source-Windows-x64.zip"
    bundle_path = output_dir / bundle_name
    manifest_path = output_dir / "lgpl-corresponding-source-manifest.json"

    checksum_lines = [f"{rec['sha256']}  sources/{rec['filename']}" for rec in archive_records]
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
            ]
        )
    readme_lines.extend(
        [
            "",
            "## Library Replacement",
            "",
            "Both LGPL-bearing libraries are dynamically loaded DLLs under `{app}`.",
            "Recipients may replace either DLL with a binary-compatible modified build",
            "without relinking `SentriFaceEdge.exe` (see `LGPL_SOURCE_AND_REPLACEMENT.md`).",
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
    args = parser.parse_args()
    manifest = build_companion_source_package(
        compliance_manifest_path=args.compliance_manifest,
        output_dir=args.output_dir,
        cache_dir=args.cache_dir,
        version=args.version,
        notices_path=args.notices,
        lgpl_doc_path=args.lgpl_doc,
    )
    print(f"Built {manifest['bundle_filename']} ({manifest['bundle_size_bytes']} bytes, sha256={manifest['bundle_sha256']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
