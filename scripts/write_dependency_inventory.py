from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path


BUILD_TOOL_NAMES = {"Nuitka", "pip", "setuptools", "wheel", "zstandard", "ordered-set"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _compiled_top_level_modules(build_dir: Path, distribution: Path) -> set[str]:
    modules: set[str] = set()
    for source in build_dir.glob("module.*.c"):
        module = source.name[len("module.") : -len(".c")]
        top = module.split(".", 1)[0]
        if top and not top.startswith("__"):
            modules.add(top)
    for child in distribution.iterdir():
        if child.name.startswith("_") and child.suffix.casefold() not in {".pyd", ".dll"}:
            continue
        if child.is_dir():
            modules.add(child.name)
        elif child.suffix.casefold() == ".pyd":
            modules.add(child.stem)
    modules.add("sentriface")
    return modules


def _package_record(distribution: importlib.metadata.Distribution) -> dict[str, str]:
    metadata = distribution.metadata
    license_expression = metadata.get("License-Expression") or metadata.get("License")
    if not str(license_expression or "").strip():
        classifiers = {
            str(value).rsplit(" :: ", 1)[-1].strip()
            for value in metadata.get_all("Classifier", [])
            if str(value).startswith("License :: ")
        }
        license_expression = " OR ".join(sorted(classifiers)) or "UNKNOWN"
    return {
        "name": metadata.get("Name") or "UNKNOWN",
        "version": distribution.version,
        "license": str(license_expression)[:500],
    }


def _frontend_runtime_packages(frontend_lockfile: Path) -> list[dict[str, str]]:
    data = json.loads(frontend_lockfile.read_text(encoding="utf-8"))
    packages = data.get("packages") or {}
    seen: dict[tuple[str, str], dict[str, str]] = {}
    for key, entry in packages.items():
        if not key or not isinstance(entry, dict) or entry.get("dev", False):
            continue
        name = key.rsplit("node_modules/", 1)[-1]
        version = str(entry.get("version") or "UNKNOWN")
        license_expr = str(entry.get("license") or "UNKNOWN")[:500]
        seen[(name.casefold(), version)] = {
            "name": name,
            "version": version,
            "license": license_expr,
        }
    return sorted(seen.values(), key=lambda item: (item["name"].casefold(), item["version"]))


def build_inventory(
    build_dir: Path,
    distribution_dir: Path,
    lockfile: Path,
    frontend_lockfile: Path | None = None,
) -> dict:
    if not build_dir.is_dir():
        raise FileNotFoundError(f"Nuitka build directory is missing: {build_dir}")
    if not distribution_dir.is_dir():
        raise FileNotFoundError(
            f"Standalone distribution is missing: {distribution_dir}"
        )
    modules = _compiled_top_level_modules(build_dir, distribution_dir)
    package_map = {
        package.casefold(): names
        for package, names in importlib.metadata.packages_distributions().items()
    }
    included_names: set[str] = {"sentriface-edge"}
    evidence: dict[str, list[str]] = {}
    for module in sorted(modules, key=str.casefold):
        names = package_map.get(module.casefold(), [])
        if names:
            evidence[module] = sorted(set(names), key=str.casefold)
            included_names.update(names)

    bundled = []
    for name in sorted(included_names, key=str.casefold):
        try:
            bundled.append(_package_record(importlib.metadata.distribution(name)))
        except importlib.metadata.PackageNotFoundError:
            if name == "sentriface-edge":
                raise RuntimeError(
                    "The release environment must install the local SentriFace package"
                )
            raise

    build_tools = []
    for name in sorted(BUILD_TOOL_NAMES, key=str.casefold):
        try:
            build_tools.append(_package_record(importlib.metadata.distribution(name)))
        except importlib.metadata.PackageNotFoundError:
            continue

    payload: dict = {
        "contract": "sentriface.release-dependency-inventory",
        "contract_version": 3,
        "scope": (
            "Python packages mapped from modules compiled by Nuitka or copied into "
            "the standalone distribution, plus bundled frontend runtime packages "
            "from frontend/package-lock.json; build tools are reported separately."
        ),
        "release_lock": {
            "filename": lockfile.name,
            "sha256": _sha256(lockfile),
        },
        "bundled_packages": sorted(
            bundled,
            key=lambda item: item["name"].casefold(),
        ),
        "build_tools": sorted(
            build_tools,
            key=lambda item: item["name"].casefold(),
        ),
        "module_distribution_evidence": evidence,
        "compiled_top_level_modules": sorted(modules, key=str.casefold),
    }
    if frontend_lockfile is not None:
        if not frontend_lockfile.is_file():
            raise FileNotFoundError(
                f"Frontend lockfile is missing: {frontend_lockfile}"
            )
        payload["frontend_lock"] = {
            "filename": frontend_lockfile.name,
            "sha256": _sha256(frontend_lockfile),
        }
        payload["frontend_runtime_packages"] = _frontend_runtime_packages(
            frontend_lockfile
        )
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--distribution", type=Path, required=True)
    parser.add_argument("--lockfile", type=Path, required=True)
    parser.add_argument("--frontend-lockfile", type=Path, default=None)
    args = parser.parse_args()
    payload = build_inventory(
        args.build_dir,
        args.distribution,
        args.lockfile,
        frontend_lockfile=args.frontend_lockfile,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
