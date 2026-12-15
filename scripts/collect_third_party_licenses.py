from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any


LICENSE_NAME_RE = re.compile(
    r"(?:^|[^a-z])(?:license|licence|copying|notice|unlicense|third[_-]?party)",
    re.IGNORECASE,
)
SKIP_SUFFIXES = {".xml", ".py", ".pyc", ".pyd", ".dll", ".exe", ".so", ".js", ".mjs", ".cjs", ".ts", ".map"}
INNO_PURCHASE_FAQ_URL = "https://jrsoftware.org/inno-setup/purchase"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_segment(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip()).strip("_") or "package"


def _is_license_file(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.suffix.casefold() in SKIP_SUFFIXES:
        return False
    return bool(LICENSE_NAME_RE.search(path.name))


def _copy_unique(source: Path, dest_dir: Path, seen_hashes: set[str]) -> Path | None:
    digest = _sha256(source)
    if digest in seen_hashes:
        return None
    seen_hashes.add(digest)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / source.name
    if target.exists():
        stem = source.stem
        suffix = source.suffix
        index = 2
        while (dest_dir / f"{stem}-{index}{suffix}").exists():
            index += 1
        target = dest_dir / f"{stem}-{index}{suffix}"
    shutil.copy2(source, target)
    return target


def _find_supplemental_package_license(
    supplemental_dir: Path,
    name: str,
    version: str,
) -> Path | None:
    candidate = supplemental_dir / "packages" / f"{_safe_segment(name)}-{_safe_segment(version)}-LICENSE.txt"
    return candidate if candidate.is_file() else None


def _collect_python_package(
    name: str,
    version: str,
    license_expr: str,
    output_dir: Path,
    supplemental_dir: Path,
) -> dict[str, Any]:
    pkg_dir = output_dir / "python" / f"{_safe_segment(name)}-{_safe_segment(version)}"
    collected: list[dict[str, str]] = []
    seen_hashes: set[str] = set()
    dist = importlib.metadata.distribution(name)
    for rel in sorted(dist.files or [], key=lambda item: str(item).casefold()):
        located = Path(dist.locate_file(rel))
        if not _is_license_file(located):
            continue
        copied = _copy_unique(located, pkg_dir, seen_hashes)
        if copied is not None:
            collected.append(
                {
                    "path": str(copied.relative_to(output_dir)).replace("\\", "/"),
                    "sha256": _sha256(copied),
                }
            )
    license_source = "wheel"
    has_copyright_license_file = bool(collected)
    if not has_copyright_license_file:
        supp = _find_supplemental_package_license(supplemental_dir, name, version)
        if supp is not None:
            copied = _copy_unique(supp, pkg_dir, seen_hashes)
            if copied is not None:
                collected.append(
                    {
                        "path": str(copied.relative_to(output_dir)).replace("\\", "/"),
                        "sha256": _sha256(copied),
                    }
                )
            license_source = "supplemental_package_license"
            has_copyright_license_file = True
        else:
            license_source = "metadata_only_missing_copyright"
            pkg_dir.mkdir(parents=True, exist_ok=True)
            meta = dist.metadata
            notice_lines = [
                f"Package: {name}",
                f"Version: {dist.version}",
                f"Declared License: {license_expr}",
            ]
            for field in ("Author", "Author-email", "Maintainer", "Home-page"):
                value = str(meta.get(field) or "").strip()
                if value:
                    notice_lines.append(f"{field}: {value}")
            notice_lines.extend(
                [
                    "",
                    "WARNING: No standalone upstream LICENSE/copyright file was found in",
                    "the wheel or packaging/licenses/packages/. Supply the exact upstream",
                    "copyright notice and license text before external redistribution.",
                    "",
                ]
            )
            fallback = pkg_dir / "METADATA-LICENSE.txt"
            fallback.write_text("\n".join(notice_lines), encoding="utf-8")
            collected.append(
                {
                    "path": str(fallback.relative_to(output_dir)).replace("\\", "/"),
                    "sha256": _sha256(fallback),
                }
            )
    return {
        "name": name,
        "version": version,
        "declared_license": license_expr,
        "license_source": license_source,
        "has_copyright_license_file": has_copyright_license_file,
        "license_files": collected,
    }


def _collect_frontend_package(
    name: str,
    version: str,
    license_expr: str,
    frontend_dir: Path,
    output_dir: Path,
    supplemental_dir: Path,
) -> dict[str, Any]:
    pkg_dir = output_dir / "frontend" / f"{_safe_segment(name)}-{_safe_segment(version)}"
    node_pkg_dir = frontend_dir / "node_modules" / Path(*name.split("/"))
    collected: list[dict[str, str]] = []
    seen_hashes: set[str] = set()
    if node_pkg_dir.is_dir():
        for child in sorted(node_pkg_dir.iterdir(), key=lambda item: item.name.casefold()):
            if not _is_license_file(child):
                continue
            copied = _copy_unique(child, pkg_dir, seen_hashes)
            if copied is not None:
                collected.append(
                    {
                        "path": str(copied.relative_to(output_dir)).replace("\\", "/"),
                        "sha256": _sha256(copied),
                    }
                )
    license_source = "npm_tarball"
    has_copyright_license_file = bool(collected)
    if not has_copyright_license_file:
        supp = _find_supplemental_package_license(supplemental_dir, name, version)
        if supp is not None:
            copied = _copy_unique(supp, pkg_dir, seen_hashes)
            if copied is not None:
                collected.append(
                    {
                        "path": str(copied.relative_to(output_dir)).replace("\\", "/"),
                        "sha256": _sha256(copied),
                    }
                )
            license_source = "supplemental_package_license"
            has_copyright_license_file = True
        else:
            license_source = "metadata_only_missing_copyright"
            pkg_dir.mkdir(parents=True, exist_ok=True)
            pkg_json_path = node_pkg_dir / "package.json"
            meta = json.loads(pkg_json_path.read_text(encoding="utf-8")) if pkg_json_path.is_file() else {}
            notice_lines = [
                f"Package: {name}",
                f"Version: {version}",
                f"Declared License: {license_expr}",
            ]
            for field in ("author", "homepage", "repository"):
                value = meta.get(field)
                if value:
                    notice_lines.append(f"{field}: {json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value}")
            notice_lines.extend(
                [
                    "",
                    "WARNING: No standalone upstream LICENSE/copyright file was found in",
                    "the npm tarball or packaging/licenses/packages/. Supply the exact",
                    "upstream copyright notice and license text before external redistribution.",
                    "",
                ]
            )
            fallback = pkg_dir / "PACKAGE-METADATA-LICENSE.txt"
            fallback.write_text("\n".join(notice_lines), encoding="utf-8")
            collected.append(
                {
                    "path": str(fallback.relative_to(output_dir)).replace("\\", "/"),
                    "sha256": _sha256(fallback),
                }
            )
    return {
        "name": name,
        "version": version,
        "declared_license": license_expr,
        "license_source": license_source,
        "has_copyright_license_file": has_copyright_license_file,
        "license_files": collected,
    }


def _detect_lgpl_native_libraries(
    distribution_dir: Path,
    python_versions: dict[str, str],
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(distribution_dir.rglob("*.dll"), key=lambda item: str(item.relative_to(distribution_dir)).casefold()):
        rel = str(path.relative_to(distribution_dir)).replace("\\", "/")
        lower = path.name.casefold()
        if lower.startswith("opencv_videoio_ffmpeg"):
            wheel_ver = python_versions.get("opencv-python-headless", "UNKNOWN")
            records.append(
                {
                    "relative_path": rel,
                    "size_bytes": path.stat().st_size,
                    "sha256": _sha256(path),
                    "parent_package": f"opencv-python-headless=={wheel_ver}",
                    "license": "LGPL-2.1-or-later (FFmpeg video I/O plugin)",
                    "bundled_license_text": f"python/opencv-python-headless-{_safe_segment(wheel_ver)}/LICENSE-3RD-PARTY.txt",
                    "upstream_source_coordinates": (
                        f"opencv-python-headless=={wheel_ver} (OpenCV 4.11.0 / "
                        "FFmpeg 4.4.5 [avcodec 58.134.100, avformat 58.76.100]: "
                        "https://ffmpeg.org/releases/ffmpeg-4.4.5.tar.xz)"
                    ),
                    "replacement_mechanism": (
                        f"Dynamically loaded DLL at {{app}}\\{rel.replace('/', chr(92))}. "
                        "Recipients may replace this DLL with a binary-compatible modified build "
                        "without relinking SentriFaceEdge.exe."
                    ),
                }
            )
        elif lower.startswith("libopenblas") or lower.startswith("libquadmath"):
            wheel_ver = python_versions.get("numpy", "UNKNOWN")
            records.append(
                {
                    "relative_path": rel,
                    "size_bytes": path.stat().st_size,
                    "sha256": _sha256(path),
                    "parent_package": f"numpy=={wheel_ver}",
                    "license": "BSD-3-Clause (OpenBLAS/LAPACK) + GPL-3.0-with-GCC-exception (libgfortran) + LGPL-2.1-or-later (statically linked libquadmath)",
                    "bundled_license_text": f"python/numpy-{_safe_segment(wheel_ver)}/LICENSE.txt",
                    "upstream_source_coordinates": (
                        f"numpy=={wheel_ver} Windows wheel OpenBLAS/GCC toolchain "
                        "(OpenBLAS v0.3.23-293-gc2f4bdbb; GCC 10.3.0 libquadmath: "
                        "https://gcc.gnu.org/git/?p=gcc.git;a=tree;f=libquadmath)"
                    ),
                    "replacement_mechanism": (
                        f"Dynamically loaded DLL at {{app}}\\{rel.replace('/', chr(92))}. "
                        "Recipients may replace this DLL with a binary-compatible modified build "
                        "without relinking SentriFaceEdge.exe."
                    ),
                }
            )
    return records


def _render_lgpl_document(lgpl_libraries: list[dict[str, Any]]) -> str:
    lines = [
        "# LGPL-2.1+ Corresponding Source and Library Replacement",
        "",
        "This document records the exact LGPL-bearing native libraries present in this",
        "installed SentriFace Edge distribution, how recipients can replace them, and",
        "the exact-version corresponding-source obligation that applies to external",
        "commercial redistribution.",
        "",
        "## Inventory vs. Redistribution Compliance",
        "",
        "Listing dependencies in `dependency-inventory.json` is an engineering inventory,",
        "not sufficient redistribution compliance on its own. Redistribution compliance",
        "requires shipping verbatim upstream license texts and copyright notices (in this",
        "`third_party_licenses/` directory) AND satisfying LGPL-2.1 Section 6",
        "corresponding-source and relinking/replacement conditions for every distributed",
        "LGPL library below.",
        "",
        "## Distributed LGPL Native Libraries Detected in This Installation",
        "",
    ]
    if not lgpl_libraries:
        lines.append("No LGPL-bearing native DLLs were detected in this distribution.")
        lines.append("")
    else:
        for item in lgpl_libraries:
            lines.extend(
                [
                    f"### `{item['relative_path']}`",
                    f"- **Parent wheel:** `{item['parent_package']}`",
                    f"- **Size (bytes):** `{item['size_bytes']}`",
                    f"- **SHA-256:** `{item['sha256']}`",
                    f"- **Applicable license(s):** {item['license']}",
                    f"- **Installed full license text:** `{item['bundled_license_text']}`",
                    f"- **Exact upstream source coordinates:** {item['upstream_source_coordinates']}",
                    f"- **Replacement mechanism:** {item['replacement_mechanism']}",
                    "",
                ]
            )
    lines.extend(
        [
            "## Library Replacement and Debugging Permission (LGPL-2.1 Section 6)",
            "",
            "Each LGPL native library listed above is shipped as a separate dynamically",
            "loaded `.dll` file inside the installation directory. Recipients may replace",
            "any listed `.dll` with a binary-compatible modified version without relinking",
            "`SentriFaceEdge.exe`. To the extent required by LGPL-2.1 Section 6,",
            "modification of the work for the recipient's own use and reverse engineering",
            "for debugging such modifications to those LGPL libraries is permitted,",
            "notwithstanding any general reverse-engineering restriction in SentriFace's",
            "proprietary `LICENSE`.",
            "",
            "## Exact-Version Corresponding Source Mechanism (Pre-Distribution Release Gate)",
            "",
            "This distribution does **not** make an unsupported three-year written-offer",
            "commitment on the distributor's behalf. Under LGPL-2.1 Section 6(a)/(d),",
            "before any external commercial distribution of this installer, the distributor",
            "must either:",
            "",
            "1. **Accompany the installer with the exact-version corresponding source",
            "   companion bundle** on the same download page or physical distribution",
            "   medium (matching the exact wheel versions and DLL hashes recorded above:",
            "   the FFmpeg/OpenCV source corresponding to `opencv-python-headless` and the",
            "   OpenBLAS + GCC 10.3.0 `libquadmath` source corresponding to `numpy`), OR",
            "2. **Remove or replace the LGPL-bearing DLLs** with permissively licensed",
            "   builds prior to commercial release.",
            "",
            "Upstream repository URLs alone are provided for provenance and reproducibility;",
            "they do not by themselves satisfy LGPL-2.1 Section 6(a)/(d) unless the",
            "distributor accompanies the binary distribution with the exact corresponding",
            "source from the same place.",
            "",
        ]
    )
    return "\n".join(lines)


def collect_compliance_bundle(
    *,
    inventory_path: Path,
    distribution_dir: Path,
    frontend_dir: Path,
    output_dir: Path,
    supplemental_dir: Path,
    inno_license_path: Path | None = None,
    manifest_output: Path | None = None,
) -> dict[str, Any]:
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. CPython runtime license
    cpython_src = Path(sys.base_prefix) / "LICENSE.txt"
    cpython_record: dict[str, Any]
    if cpython_src.is_file():
        cpython_dest = output_dir / "python" / "CPython-LICENSE.txt"
        cpython_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cpython_src, cpython_dest)
        cpython_record = {
            "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "license": "PSF-2.0",
            "path": "python/CPython-LICENSE.txt",
            "sha256": _sha256(cpython_dest),
            "present": True,
        }
    else:
        cpython_record = {
            "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "license": "PSF-2.0",
            "path": None,
            "sha256": None,
            "present": False,
        }

    # 2. Supplemental canonical license texts tracked in packaging/licenses/
    supplemental_records: list[dict[str, str]] = []
    if supplemental_dir.is_dir():
        supp_dest_dir = output_dir / "supplemental"
        supp_dest_dir.mkdir(parents=True, exist_ok=True)
        for item in sorted(supplemental_dir.iterdir(), key=lambda p: p.name.casefold()):
            if item.is_file():
                target = supp_dest_dir / item.name
                shutil.copy2(item, target)
                supplemental_records.append(
                    {
                        "path": f"supplemental/{item.name}",
                        "sha256": _sha256(target),
                    }
                )

    # 3. Inno Setup 7.1.1 verbatim license text
    tooling_dir = output_dir / "tooling"
    tooling_dir.mkdir(parents=True, exist_ok=True)
    resolved_inno = inno_license_path if (inno_license_path and inno_license_path.is_file()) else (
        supplemental_dir / "InnoSetup-7.1.1-license.txt"
    )
    inno_record: dict[str, Any] = {
        "compiler": "Inno Setup 7.1.1",
        "official_purchase_faq": INNO_PURCHASE_FAQ_URL,
        "compiler_banner_note": (
            "Installed Inno Setup 7.1.1 license.txt permits commercial use subject to "
            "copyright/notice retention; ISCC 7.1.1 banner prints 'Non-commercial use only'. "
            "JR Software's official purchase FAQ states commercial purchase is requested "
            "but not strictly required."
        ),
        "license_file": None,
        "sha256": None,
    }
    if resolved_inno.is_file():
        inno_dest = tooling_dir / "InnoSetup-license.txt"
        shutil.copy2(resolved_inno, inno_dest)
        inno_record["license_file"] = "tooling/InnoSetup-license.txt"
        inno_record["sha256"] = _sha256(inno_dest)

    # 4. Bundled Python packages
    python_records: list[dict[str, Any]] = []
    python_versions: dict[str, str] = {}
    for entry in inventory.get("bundled_packages", []):
        name = str(entry["name"])
        version = str(entry["version"])
        license_expr = str(entry.get("license") or "UNKNOWN")
        if name.casefold() == "sentriface-edge":
            continue
        python_versions[name.casefold()] = version
        python_records.append(
            _collect_python_package(name, version, license_expr, output_dir, supplemental_dir)
        )

    # 5. Frontend runtime packages
    frontend_records: list[dict[str, Any]] = []
    for entry in inventory.get("frontend_runtime_packages", []):
        name = str(entry["name"])
        version = str(entry["version"])
        license_expr = str(entry.get("license") or "UNKNOWN")
        frontend_records.append(
            _collect_frontend_package(
                name, version, license_expr, frontend_dir, output_dir, supplemental_dir
            )
        )

    # 6. LGPL native DLL detection and replacement/source-mechanism record
    lgpl_libraries = _detect_lgpl_native_libraries(distribution_dir, python_versions)
    lgpl_doc_path = output_dir / "LGPL_SOURCE_AND_REPLACEMENT.md"
    lgpl_doc_path.write_text(_render_lgpl_document(lgpl_libraries), encoding="utf-8")

    missing_py = [item["name"] for item in python_records if not item["has_copyright_license_file"]]
    missing_fe = [item["name"] for item in frontend_records if not item["has_copyright_license_file"]]
    without_wheel_py = [item["name"] for item in python_records if item["license_source"] != "wheel"]
    without_tarball_fe = [item["name"] for item in frontend_records if item["license_source"] != "npm_tarball"]

    unresolved_obligations: list[dict[str, str]] = [
        {
            "id": "lgpl-companion-corresponding-source",
            "severity": "release_gate_before_external_commercial_distribution",
            "summary": (
                "Host or accompany exact-version LGPL-2.1+ corresponding source archives "
                "alongside the Commercial installer on the same distribution channel "
                "(LGPL-2.1 Section 6(a)/(d)) for the detected LGPL DLLs, or replace/remove "
                "those DLLs before external distribution. No 3-year written-offer commitment "
                "is assumed on the owner's behalf."
            ),
        },
        {
            "id": "commercial-customer-eula",
            "severity": "owner_legal_review_before_commercial_sale",
            "summary": (
                "Commercial EULA.txt is displayed by the installer (requiring explicit "
                "acceptance) and installed beside LICENSE and THIRD_PARTY_NOTICES.md; "
                "final owner legal sign-off is required before external commercial sale."
            ),
        },
        {
            "id": "inno-setup-7-banner-vs-license-evidence",
            "severity": "owner_acknowledged_evidence",
            "summary": (
                "Inno Setup 7.1.1 retained per owner decision; verbatim license.txt and "
                "official purchase FAQ URL (https://jrsoftware.org/inno-setup/purchase) are "
                "preserved alongside the observed ISCC 'Non-commercial use only' banner."
            ),
        },
    ]
    if missing_py or missing_fe:
        unresolved_obligations.append(
            {
                "id": "missing-upstream-copyright-notice-and-license-file",
                "severity": "action_required_before_external_redistribution",
                "summary": (
                    "The following bundled packages lack a standalone upstream copyright "
                    f"notice and license file (Python: {missing_py}; Frontend: {missing_fe}). "
                    "Add exact package-specific upstream license files under "
                    "packaging/licenses/packages/ before external commercial redistribution."
                ),
            }
        )

    manifest: dict[str, Any] = {
        "contract": "sentriface.distribution-compliance-manifest",
        "contract_version": 1,
        "inventory_vs_compliance_distinction": (
            "dependency-inventory.json lists build-detected packages; this compliance "
            "manifest verifies the installed verbatim upstream license texts, copyright "
            "notices, exact LGPL DLL hashes, replacement documentation, and remaining "
            "pre-distribution legal obligations."
        ),
        "cpython_license": cpython_record,
        "inno_setup_evidence": inno_record,
        "supplemental_canonical_licenses": supplemental_records,
        "python_packages": python_records,
        "frontend_packages": frontend_records,
        "lgpl_native_libraries": lgpl_libraries,
        "lgpl_document": {
            "path": "LGPL_SOURCE_AND_REPLACEMENT.md",
            "sha256": _sha256(lgpl_doc_path),
        },
        "packages_without_wheel_license_file": without_wheel_py,
        "frontend_packages_without_tarball_license_file": without_tarball_fe,
        "packages_missing_copyright_license_file": missing_py,
        "frontend_packages_missing_copyright_license_file": missing_fe,
        "unresolved_pre_distribution_obligations": unresolved_obligations,
    }

    installed_manifest = output_dir / "compliance-manifest.json"
    rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    installed_manifest.write_text(rendered, encoding="utf-8")
    if manifest_output is not None:
        manifest_output.parent.mkdir(parents=True, exist_ok=True)
        manifest_output.write_text(rendered, encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--distribution", type=Path, required=True)
    parser.add_argument("--frontend-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--supplemental-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "packaging" / "licenses",
    )
    parser.add_argument("--inno-license", type=Path, default=None)
    parser.add_argument("--manifest-output", type=Path, default=None)
    args = parser.parse_args()
    collect_compliance_bundle(
        inventory_path=args.inventory,
        distribution_dir=args.distribution,
        frontend_dir=args.frontend_dir,
        output_dir=args.output_dir,
        supplemental_dir=args.supplemental_dir,
        inno_license_path=args.inno_license,
        manifest_output=args.manifest_output,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
