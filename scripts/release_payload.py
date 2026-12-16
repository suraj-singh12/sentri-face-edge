"""Bind the formal model-free Windows payload to its installed and released bytes."""

import argparse
import hashlib
import json
import os
import re
import shutil
import ssl
import stat
import subprocess
from pathlib import Path, PurePosixPath
from typing import BinaryIO

PAYLOAD = "commercial-payload.json"
APP = "SentriFaceEdge.exe"
PUBLIC_CA_BUNDLE = "certifi/cacert.pem"
CERTIFICATE = re.compile(
    rb"-----BEGIN CERTIFICATE-----\r?\n[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----"
)
HEX = re.compile(r"[a-f0-9]{64}")
BLOCKED = {".onnx", ".pem", ".key", ".pfx", ".sfe3", ".pt", ".pth", ".safetensors"}
RUNTIME_POLICY = "packaging/release/commercial-runtime-paths.json"
UI_ROOT = "src/sentriface/ui_static"
INSTALLER_FILES = {
    "EULA.txt": "EULA.txt",
    "LICENSE": "LICENSE",
    "THIRD_PARTY_NOTICES.md": "THIRD_PARTY_NOTICES.md",
    "support/Remove-OfflinePolicy.ps1": "packaging/windows/Remove-OfflinePolicy.ps1",
}
UNINSTALLER_FILES = {"unins000.exe", "unins000.dat", "unins000.msg"}


# Keep upstream licence URLs and producer workflows in the LGPL companion.
PRIVATE_REFERENCES = (
    b"suraj-singh12", b"sentri-face-edge", b"sentriface-edge-installers",
    b"sentriface-edge-research-installers", b"sentriface-license-manager",
    b".github/workflows/release.yml", b".github/workflows/ci.yml",
    b".github/workflows/release-candidates.yml", b".github/workflows/pr-release-validation.yml",
    b"evidence/model-neutrality", b"build_release.ps1",
)


def check_public_content(name: str, source: BinaryIO) -> None:
    """Scan filenames and bytes including UTF-16 Windows resources across reads."""
    overlap = max(map(len, PRIVATE_REFERENCES)) - 1
    tail = b""
    chunk = name.encode() + b"\n"
    while chunk:
        data = tail + chunk.replace(b"\x00", b"").lower().replace(b"\\", b"/")
        if any(token in data for token in PRIVATE_REFERENCES):
            raise ValueError(f"Private distribution reference in {name}")
        tail = data[-overlap:]
        chunk = source.read(1024 * 1024)


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def relative_file(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    reserved = {"con", "prn", "aux", "nul"} | {
        f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
    }
    if (not path.parts or path.as_posix() != name or path.is_absolute()
            or any(part in {".", ".."} or part.endswith((" ", "."))
                   or part.split(".")[0].rstrip(" ").lower() in reserved
                   or not re.fullmatch(r"[a-zA-Z0-9_. +()-]+", part) for part in path.parts)
            or "bundled-models" in name.lower()
            or (path.suffix.lower() in BLOCKED and name != PUBLIC_CA_BUNDLE)):
        raise ValueError(f"Invalid model-free payload path: {name}")
    return path


def validate_files(files: dict) -> None:
    if not isinstance(files, dict) or APP not in files or len(files) > 20000:
        raise ValueError("Model-free payload has no canonical application or too many files")
    seen = set()
    for name, checksum in files.items():
        relative_file(name)
        if name.casefold() in seen or not HEX.fullmatch(str(checksum)):
            raise ValueError("Duplicate path or invalid model-free payload digest")
        seen.add(name.casefold())


def encode_inventory(files: dict[str, str]) -> bytes:
    return (json.dumps(files, indent=2, sort_keys=True) + "\n").encode("utf-8")


def verify_public_certificates(path: Path) -> None:
    content = path.read_bytes()
    # Certifi annotates its public certificates with comment lines.
    without_comments = re.sub(rb"(?m)^#[^\r\n]*", b"", content)
    if (len(content) > 1_000_000 or not CERTIFICATE.search(without_comments)
            or CERTIFICATE.sub(b"", without_comments).strip()):
        raise ValueError("Bundled certifi file must contain only public CA certificates")
    ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cafile=str(path))


def _plain_file_or_directory(path: Path) -> int:
    info = path.lstat()
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Reparse points are forbidden in a release payload")
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ValueError("Only regular files and directories are permitted in a release payload")
    return info.st_mode


def _raise_walk_error(error: OSError) -> None:
    raise error


def snapshot(distribution: Path) -> dict[str, str]:
    if not stat.S_ISDIR(_plain_file_or_directory(distribution)):
        raise ValueError("Release payload root must be a directory")
    files = {}
    seen = set()
    for directory, children, names in os.walk(distribution, onerror=_raise_walk_error):
        for leaf in sorted([*children, *names]):
            path = Path(directory) / leaf
            name = path.relative_to(distribution).as_posix()
            relative_file(name)
            if name.casefold() in seen:
                raise ValueError("Duplicate case-insensitive release payload path")
            seen.add(name.casefold())
            if stat.S_ISREG(_plain_file_or_directory(path)):
                if name == PUBLIC_CA_BUNDLE:
                    verify_public_certificates(path)
                files[name] = digest(path)
    validate_files(files)
    return dict(sorted(files.items()))


def _require_inventory(observed: dict, expected: dict, stage: str) -> None:
    missing = sorted(expected.keys() - observed.keys())
    unexpected = sorted(observed.keys() - expected.keys())
    changed = sorted(name for name in observed.keys() & expected.keys() if observed[name] != expected[name])
    if missing or unexpected or changed:
        raise ValueError(
            f"{stage} inventory mismatch; missing={missing[:20]}, unexpected={unexpected[:20]}, changed={changed[:20]}"
        )


def _tracked_ui(root: Path) -> dict[str, str]:
    listed = subprocess.check_output(
        ["git", "ls-files", "-z", "--", UI_ROOT], cwd=root,
    ).decode("utf-8").split("\0")
    expected = {}
    for name in filter(None, listed):
        path = root / name
        target = name.removeprefix("src/")
        if relative_file(target).suffix.lower() not in {".css", ".html", ".js", ".png"}:
            raise ValueError("Unexpected tracked UI resource type")
        if not stat.S_ISREG(_plain_file_or_directory(path)):
            raise ValueError("Tracked UI assets must be regular files")
        for parent in path.relative_to(root).parents:
            if not stat.S_ISDIR(_plain_file_or_directory(root / parent)):
                raise ValueError("Tracked UI assets must have regular parent directories")
        expected[target] = digest(path)
    if "sentriface/ui_static/index.html" not in expected:
        raise ValueError("No tracked application UI was found")
    return expected


def _approved_licenses(manifest_path: Path) -> dict[str, str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (manifest.get("contract"), manifest.get("contract_version")) != (
        "sentriface.distribution-compliance-manifest", 1,
    ):
        raise ValueError("Unsupported distribution compliance manifest")
    inno = manifest["inno_setup_evidence"]
    expected = {"third_party_licenses/compliance-manifest.json": digest(manifest_path)}

    def authorize_record(record: dict, location: str, *, canonical_name: bool = False) -> None:
        name = record["path"]
        checksum = record["sha256"]
        if not isinstance(name, str) or not isinstance(checksum, str) or not HEX.fullmatch(checksum):
            raise ValueError("Invalid or incomplete compliance file identity")
        path = relative_file(name)
        if canonical_name:
            if name != location:
                raise ValueError("Generated compliance file is outside its approved location")
        elif (path.parts[0] != location
              or path.suffix.lower() not in {"", ".txt", ".md", ".rst", ".apache", ".bsd"}):
            raise ValueError("Collected compliance file is outside its approved resource class")
        target = f"third_party_licenses/{path}"
        if target in expected:
            raise ValueError("Duplicate compliance file identity")
        expected[target] = checksum

    authorize_record(manifest["cpython_license"], "python/CPython-LICENSE.txt", canonical_name=True)
    authorize_record({"path": inno["license_file"], "sha256": inno["sha256"]},
                     "tooling/InnoSetup-license.txt", canonical_name=True)
    authorize_record(manifest["lgpl_document"], "LGPL_SOURCE_AND_REPLACEMENT.md", canonical_name=True)
    for record in manifest["supplemental_canonical_licenses"]:
        authorize_record(record, "supplemental")
    for location in ("python", "frontend"):
        for package in manifest[f"{location}_packages"]:
            for record in package["license_files"]:
                authorize_record(record, location)
    return expected


def authorize_commercial(distribution: Path, root: Path, compliance: Path | None = None) -> dict[str, str]:
    """Classify the clean Commercial build independently of the output snapshot."""
    policy = json.loads((root / RUNTIME_POLICY).read_text(encoding="utf-8"))
    paths = policy.get("approved_runtime_paths")
    pinned = policy.get("approved_runtime_hashes")
    if (policy.get("contract_version") != 1 or not isinstance(paths, list) or not paths
            or not HEX.fullmatch(str(policy.get("reference_release_manifest_sha256")))
            or any(not isinstance(name, str) for name in paths)):
        raise ValueError("Invalid Commercial runtime path policy")
    for name in paths:
        path = relative_file(name)
        if name != PUBLIC_CA_BUNDLE and path.suffix not in {".dll", ".pyd"}:
            raise ValueError("Commercial runtime paths may only declare native runtime files or the public CA bundle")
    if (len({name.casefold() for name in paths}) != len(paths) or not isinstance(pinned, dict) or not pinned
            or not pinned.keys() <= set(paths)
            or any(not isinstance(value, str) or not HEX.fullmatch(value) for value in pinned.values())):
        raise ValueError("Invalid Commercial runtime hash policy")
    observed = snapshot(distribution)
    expected = {name: observed.get(name) for name in [APP, *paths]}
    expected.update(pinned)
    expected.update(_tracked_ui(root))
    if compliance is not None:
        expected.update(_approved_licenses(compliance))
    _require_inventory(observed, expected, "Commercial distribution")
    return observed


def verify_clean_installed(installed: Path, files: dict, root: Path) -> None:
    """Check both directions for the newly built Commercial installer."""
    validate_files(files)
    expected = dict(files)
    for name, source in INSTALLER_FILES.items():
        if name in expected or not stat.S_ISREG(_plain_file_or_directory(root / source)):
            raise ValueError("Invalid or conflicting tracked installer source")
        expected[name] = digest(root / source)
    observed = snapshot(installed)
    if not {"unins000.exe", "unins000.dat"} <= observed.keys():
        raise ValueError("Commercial installation is missing generated uninstaller files")
    for name in observed:
        with (installed / name).open("rb") as source:
            check_public_content(name, source)
    for name in UNINSTALLER_FILES:
        observed.pop(name, None)
    _require_inventory(observed, expected, "Clean Commercial installation")


def verify_installed(installed: Path, files: dict) -> None:
    validate_files(files)
    for name, checksum in files.items():
        source = installed / name
        if (any(path.is_symlink() or path.is_junction()
                for path in [source, *source.parents] if path != installed.parent)
                or not source.is_file() or digest(source) != checksum):
            raise ValueError(f"Installed payload does not match qualified bytes: {name}")
        if name == PUBLIC_CA_BUNDLE:
            verify_public_certificates(source)


def restore(installed: Path, destination: Path, files: dict) -> None:
    if destination.exists():
        raise ValueError("Payload destination already exists")
    verify_installed(installed, files)
    destination.mkdir(parents=True)
    try:
        for name in files:
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(installed / name, target)
        if snapshot(destination) != files:
            raise ValueError("Restored payload does not match the formal candidate")
    except BaseException:
        shutil.rmtree(destination)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=(
        "snapshot", "restore", "validate", "verify-installed", "authorize-commercial", "verify-clean-installed",
    ))
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--compliance", type=Path)
    args = parser.parse_args()
    if args.operation == "authorize-commercial":
        approved = authorize_commercial(args.input, args.root, args.compliance)
        if args.manifest:
            if args.compliance is None:
                parser.error("Recording a Commercial payload requires the compliance manifest")
            args.manifest.write_bytes(encode_inventory(approved))
    elif args.manifest is None:
        parser.error("This operation requires a payload manifest")
    elif args.operation == "snapshot":
        args.manifest.write_text(json.dumps(snapshot(args.input), indent=2) + "\n", encoding="utf8")
    else:
        expected = json.loads(args.manifest.read_text(encoding="utf8"))
        if args.operation == "restore":
            restore(args.input, args.output, expected)
        elif args.operation == "verify-installed":
            verify_installed(args.input, expected)
        elif args.operation == "verify-clean-installed":
            verify_clean_installed(args.input, expected, args.root)
        elif snapshot(args.input) != expected:
            raise ValueError("Payload bytes drifted before packaging")
