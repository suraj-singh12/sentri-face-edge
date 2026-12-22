from __future__ import annotations

import json
import os
import struct
import sys
import uuid
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


MAGIC = b"SENTRIFACE-PROTECTED-FILE\n"
FORMAT_VERSION = 1
HEADER_LIMIT = 2048
TAG_LENGTH = 16
CHUNK_SIZE = 1024 * 1024


class ProtectedFileError(RuntimeError):
    """Raised when a managed encrypted file is invalid or cannot be authenticated."""


def win_long_path(path: Path, *, force: bool = False) -> Path:
    """Return a Windows extended-length path when needed so MAX_PATH does not break valid deep paths."""
    if sys.platform != "win32":
        return path
    raw = os.path.abspath(os.fspath(path))
    if (not force and len(raw.encode("utf-16-le", "surrogatepass")) < 480) or raw.startswith("\\\\?\\"):
        return path
    if raw.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + raw[2:])
    return Path("\\\\?\\" + raw)


def walk_filesystem(root: Path):
    """Walk even short roots in extended form, keeping public paths prefix-free."""
    native = win_long_path(root, force=True)
    for child in native.rglob("*"):
        yield root / child.relative_to(native) if native != root else child


def is_protected_file(path: Path) -> bool:
    try:
        with win_long_path(path).open("rb") as source:
            return source.read(len(MAGIC)) == MAGIC
    except OSError:
        return False


def write_protected_bytes(path: Path, data: bytes, key: bytes | None, *, mode: int | None = None) -> Path:
    win_long_path(path.parent).mkdir(parents=True, exist_ok=True)
    if key is None:
        _atomic_write(path, data, mode=mode)
        return path
    nonce = os.urandom(12)
    header = _header(nonce, len(data))
    prefix = MAGIC + struct.pack(">I", len(header)) + header
    encryptor = Cipher(algorithms.AES(_validate_key(key)), modes.GCM(nonce)).encryptor()
    encryptor.authenticate_additional_data(prefix)
    ciphertext = encryptor.update(data) + encryptor.finalize()
    _atomic_write(path, prefix + ciphertext + encryptor.tag, mode=mode)
    return path


def read_protected_bytes(
    path: Path,
    key: bytes | None,
    *,
    require_protected: bool = False,
    maximum_bytes: int | None = None,
) -> bytes:
    """Read one file descriptor, optionally rejecting cleartext and bounding length."""
    with win_long_path(path).open("rb") as source:
        size = os.fstat(source.fileno()).st_size
        if maximum_bytes is not None and size > maximum_bytes:
            raise ProtectedFileError("Managed file exceeds its size limit")
        protected = source.read(len(MAGIC)) == MAGIC
        source.seek(0)
        if not protected:
            if require_protected:
                raise ProtectedFileError("An authenticated managed file is required")
            data = source.read() if maximum_bytes is None else source.read(maximum_bytes + 1)
            if maximum_bytes is not None and len(data) > maximum_bytes:
                raise ProtectedFileError("Managed file exceeds its size limit")
            return data
        if key is None:
            raise ProtectedFileError("This managed file requires the SentriFace storage key")
        prefix, header = _read_header(source)
        plaintext_size = int(header["plaintext_size"])
        ciphertext_size = size - len(prefix) - TAG_LENGTH
        if plaintext_size < 0 or ciphertext_size != plaintext_size:
            raise ProtectedFileError("Managed encrypted file has an invalid size")
        ciphertext = source.read(ciphertext_size)
        tag = source.read(TAG_LENGTH)
        if len(ciphertext) != ciphertext_size or len(tag) != TAG_LENGTH or source.read(1):
            raise ProtectedFileError("Managed encrypted file changed during reading")
    try:
        decryptor = Cipher(
            algorithms.AES(_validate_key(key)),
            modes.GCM(_decode_hex(header["nonce"], 12), tag),
        ).decryptor()
        decryptor.authenticate_additional_data(prefix)
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()
    except InvalidTag as exc:
        raise ProtectedFileError("Managed encrypted file failed authentication") from exc
    if len(plaintext) != plaintext_size:
        raise ProtectedFileError("Managed encrypted file is truncated")
    return plaintext


def authenticate_protected_file(path: Path, key: bytes | None) -> tuple[bool, int]:
    """Authenticate a managed file without retaining its plaintext in memory."""
    fs_path = win_long_path(path)
    if not is_protected_file(fs_path):
        return False, fs_path.stat().st_size
    if key is None:
        raise ProtectedFileError("This managed file requires the SentriFace storage key")
    with fs_path.open("rb") as source:
        prefix, header = _read_header(source)
        plaintext_size = int(header["plaintext_size"])
        ciphertext_size = fs_path.stat().st_size - len(prefix) - TAG_LENGTH
        if plaintext_size < 0 or ciphertext_size != plaintext_size:
            raise ProtectedFileError("Managed encrypted file has an invalid size")
        source.seek(-TAG_LENGTH, os.SEEK_END)
        tag = source.read(TAG_LENGTH)
        source.seek(len(prefix))
        decryptor = Cipher(
            algorithms.AES(_validate_key(key)),
            modes.GCM(_decode_hex(header["nonce"], 12), tag),
        ).decryptor()
        decryptor.authenticate_additional_data(prefix)
        remaining = ciphertext_size
        try:
            while remaining:
                chunk = source.read(min(CHUNK_SIZE, remaining))
                if not chunk:
                    raise ProtectedFileError("Managed encrypted file is truncated")
                remaining -= len(chunk)
                decryptor.update(chunk)
            decryptor.finalize()
        except InvalidTag as exc:
            raise ProtectedFileError("Managed encrypted file failed authentication") from exc
    return True, plaintext_size


def copy_into_protected_storage(source: Path, destination: Path, key: bytes | None) -> Path:
    """Copy a file, encrypting plaintext when a storage key is configured."""
    fs_source = win_long_path(source)
    fs_destination = win_long_path(destination)
    if key is None or is_protected_file(fs_source):
        _atomic_copy(fs_source, fs_destination)
        return destination
    nonce = os.urandom(12)
    plaintext_size = fs_source.stat().st_size
    header = _header(nonce, plaintext_size)
    prefix = MAGIC + struct.pack(">I", len(header)) + header
    encryptor = Cipher(algorithms.AES(_validate_key(key)), modes.GCM(nonce)).encryptor()
    encryptor.authenticate_additional_data(prefix)
    win_long_path(destination.parent).mkdir(parents=True, exist_ok=True)
    temporary = win_long_path(destination.with_name(f".{destination.name}.{uuid.uuid4().hex[:12]}.tmp"))
    try:
        with fs_source.open("rb") as reader, temporary.open("xb") as writer:
            writer.write(prefix)
            for chunk in iter(lambda: reader.read(CHUNK_SIZE), b""):
                writer.write(encryptor.update(chunk))
            writer.write(encryptor.finalize())
            writer.write(encryptor.tag)
            writer.flush()
            os.fsync(writer.fileno())
        os.replace(temporary, fs_destination)
        return destination
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def _header(nonce: bytes, plaintext_size: int) -> bytes:
    return json.dumps({
        "cipher": "AES-256-GCM",
        "format": "sentriface-protected-file",
        "nonce": nonce.hex(),
        "plaintext_size": plaintext_size,
        "tag_length": TAG_LENGTH,
        "version": FORMAT_VERSION,
    }, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _read_header(source) -> tuple[bytes, dict]:
    magic = source.read(len(MAGIC))
    if magic != MAGIC:
        raise ProtectedFileError("File is not a managed encrypted file")
    length_bytes = source.read(4)
    if len(length_bytes) != 4:
        raise ProtectedFileError("Managed encrypted file header is truncated")
    header_length = struct.unpack(">I", length_bytes)[0]
    if not 0 < header_length <= HEADER_LIMIT:
        raise ProtectedFileError("Managed encrypted file header is invalid")
    header_bytes = source.read(header_length)
    if len(header_bytes) != header_length:
        raise ProtectedFileError("Managed encrypted file header is truncated")
    try:
        header = json.loads(header_bytes.decode("utf-8"))
        valid = (
            header.get("format") == "sentriface-protected-file"
            and header.get("version") == FORMAT_VERSION
            and header.get("cipher") == "AES-256-GCM"
            and header.get("tag_length") == TAG_LENGTH
        )
        if not valid:
            raise ProtectedFileError("Unsupported managed encrypted file format")
        _decode_hex(header["nonce"], 12)
    except (KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtectedFileError("Managed encrypted file header is invalid") from exc
    return magic + length_bytes + header_bytes, header


def _atomic_write(path: Path, data: bytes, *, mode: int | None = None) -> None:
    fs_path = win_long_path(path)
    temporary = win_long_path(path.with_name(f".{path.name}.{uuid.uuid4().hex[:12]}.tmp"))
    try:
        descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, mode if mode is not None else 0o666)
        with os.fdopen(descriptor, "wb") as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, fs_path)
    finally:
        temporary.unlink(missing_ok=True)


def _atomic_copy(source: Path, destination: Path) -> None:
    fs_source = win_long_path(source)
    fs_destination = win_long_path(destination)
    win_long_path(destination.parent).mkdir(parents=True, exist_ok=True)
    temporary = win_long_path(destination.with_name(f".{destination.name}.{uuid.uuid4().hex[:12]}.tmp"))
    try:
        with fs_source.open("rb") as reader, temporary.open("xb") as writer:
            for chunk in iter(lambda: reader.read(CHUNK_SIZE), b""):
                writer.write(chunk)
            writer.flush()
            os.fsync(writer.fileno())
        os.replace(temporary, fs_destination)
    finally:
        temporary.unlink(missing_ok=True)


def _validate_key(key: bytes) -> bytes:
    if not isinstance(key, bytes) or len(key) != 32:
        raise ProtectedFileError("SentriFace file keys must be 256 bits")
    return key


def _decode_hex(value: str, expected_length: int) -> bytes:
    decoded = bytes.fromhex(value)
    if len(decoded) != expected_length:
        raise ValueError("invalid encoded length")
    return decoded
