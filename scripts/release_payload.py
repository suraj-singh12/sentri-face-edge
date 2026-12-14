"""Bind the formal model-free Windows payload to its installed and released bytes."""

import argparse
import hashlib
import json
import re
import shutil
import ssl
from pathlib import Path, PurePosixPath

PAYLOAD = "commercial-payload.json"
APP = "SentriFaceEdge.exe"
PUBLIC_CA_BUNDLE = "certifi/cacert.pem"
CERTIFICATE = re.compile(
    rb"-----BEGIN CERTIFICATE-----\r?\n[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----"
)
HEX = re.compile(r"[a-f0-9]{64}")
BLOCKED = {".onnx", ".pem", ".key", ".pfx", ".sfe3", ".pt", ".pth", ".safetensors"}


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
                   or part.split(".")[0].lower() in reserved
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


def verify_public_certificates(path: Path) -> None:
    content = path.read_bytes()
    # Certifi annotates its public certificates with comment lines.
    without_comments = re.sub(rb"(?m)^#[^\r\n]*", b"", content)
    if (len(content) > 1_000_000 or not CERTIFICATE.search(without_comments)
            or CERTIFICATE.sub(b"", without_comments).strip()):
        raise ValueError("Bundled certifi file must contain only public CA certificates")
    ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cafile=str(path))


def snapshot(distribution: Path) -> dict[str, str]:
    files = {}
    for path in sorted(distribution.rglob("*")):
        if path.is_symlink() or path.is_junction():
            raise ValueError("Linked files are forbidden in a release payload")
        if path.is_file():
            name = path.relative_to(distribution).as_posix()
            relative_file(name)
            if name == PUBLIC_CA_BUNDLE:
                verify_public_certificates(path)
            files[name] = digest(path)
    validate_files(files)
    return files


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
    parser.add_argument("operation", choices=("snapshot", "restore", "validate", "verify-installed"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.operation == "snapshot":
        args.manifest.write_text(json.dumps(snapshot(args.input), indent=2) + "\n", encoding="utf8")
    else:
        expected = json.loads(args.manifest.read_text(encoding="utf8"))
        if args.operation == "restore":
            restore(args.input, args.output, expected)
        elif args.operation == "verify-installed":
            verify_installed(args.input, expected)
        elif snapshot(args.input) != expected:
            raise ValueError("Payload bytes drifted before packaging")
