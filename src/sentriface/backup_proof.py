"""Authenticated, disposable evidence used only to authorize backup rotation."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import stat
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sentriface.secure_files import ProtectedFileError, read_protected_bytes, write_protected_bytes

# Bump whenever the staged validation, compatibility or receipt semantics change.
PROOF_VERSION = 1
BACKUP_ID_PATTERN = re.compile(
    r"^backup_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}"
    r"(?:_[a-z0-9][a-z0-9-]{0,95})?(?:_\d{2})?$"
)
_STAGING_NAME = re.compile(
    r"\.(?:(?:create|import)-[a-f0-9]{32}|(?:proof|prove-export|export)-[a-z0-9_]{8})"
)


def is_backup_staging_name(name: str) -> bool:
    return _STAGING_NAME.fullmatch(name) is not None
MAX_RECEIPTS = 4096
MAX_RECEIPT_BYTES = 2_000_000
MAX_ROTATION_DELETIONS = 4
_EPHEMERAL_KEY = os.urandom(32)
_LOCKS: dict[Path, threading.RLock] = {}
_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS = threading.local()


from sentriface.secure_files import win_long_path


def identity(path: Path, *, directory: bool = False) -> tuple[int, int]:
    info = win_long_path(path).lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise OSError("Unsafe backup path")
    if (not info.st_ino and not (directory and _is_windows_volume_root(path))) or (
            not directory and info.st_nlink != 1):
        raise OSError("Ambiguous backup file identity")
    return info.st_dev, info.st_ino


def _is_windows_volume_root(path: Path) -> bool:
    """FAT, FAT32 and exFAT give a volume's root directory no file ID.

    The root has no directory entry and cannot be renamed or replaced within
    its volume, so it is identified by the volume serial alone. Every other
    file and directory on these filesystems has a file ID and must present it.
    """
    if os.name != "nt":
        return False
    raw = os.path.abspath(os.fspath(path)).removeprefix("\\\\?\\")
    return bool(re.fullmatch(r"[A-Za-z]:\\", raw))


def file_digest(path: Path) -> str:
    fs_path = win_long_path(path)
    before = identity(fs_path)
    with fs_path.open("rb") as source:
        opened = os.fstat(source.fileno())
        if before != (opened.st_dev, opened.st_ino):
            raise OSError("Backup file changed before reading")
        digest = hashlib.file_digest(source, "sha256").hexdigest()
        after = os.fstat(source.fileno())
        if (opened.st_mtime_ns, opened.st_ctime_ns, opened.st_size) != (
            after.st_mtime_ns, after.st_ctime_ns, after.st_size
        ) or identity(fs_path) != before:
            raise OSError("Backup file changed during reading")
    return digest


def sync_directory(path: Path) -> None:
    if os.name != "nt":
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


@contextmanager
def root_lock(root: Path) -> Iterator[None]:
    """Serialize mutators sharing a root, including independent processes.

    Lock files are permanent so waiters never lock different inodes. The caller
    holds the application gate first, then managed root, then external root.
    """
    root = root.absolute()
    root.mkdir(parents=True, exist_ok=True)
    root_id = identity(root, directory=True)
    resolved = root.resolve(strict=True)
    with _LOCKS_GUARD:
        lock = _LOCKS.setdefault(resolved, threading.RLock())
    with lock:
        held = getattr(_THREAD_LOCKS, "roots", None)
        if held is None:
            held = _THREAD_LOCKS.roots = {}
        if resolved in held:
            if root_id != held[resolved]:
                raise OSError("Backup root changed while held")
            yield
            return
        path = root / ".sentriface-backup.lock"
        fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "r+b") as handle:
            info = os.fstat(handle.fileno())
            if identity(path) != (info.st_dev, info.st_ino):
                raise OSError("Backup lock identity changed")
            if os.name == "nt":
                import msvcrt

                deadline = time.monotonic() + 30
                while True:
                    try:
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                        break
                    except OSError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(0.1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            if identity(root, directory=True) != root_id or identity(path) != (info.st_dev, info.st_ino):
                raise OSError("Backup root changed during lock acquisition")
            held[resolved] = root_id
            try:
                yield
            finally:
                del held[resolved]
                # Closing the descriptor releases both operating-system locks.


class ProofBook:
    """Authenticated publication sequence. Loss of the book leaves every copy unknown."""

    def __init__(self, path: Path, key: bytes | None, scope: tuple[object, ...]):
        self.path = path
        self.scope = list(scope)
        self.key = hmac.digest(key or _EPHEMERAL_KEY, b"sentriface/backup-proof/" + path.name.encode(), "sha256")

    def read(self) -> list[dict]:
        try:
            identity(self.path)
            value = json.loads(read_protected_bytes(
                self.path, self.key, require_protected=True, maximum_bytes=MAX_RECEIPT_BYTES,
            ))
            if value["version"] != PROOF_VERSION or value["scope"] != self.scope:
                return []
            entries = value["entries"]
            if not isinstance(entries, list) or len(entries) > MAX_RECEIPTS:
                return []
            for item in entries:
                if (
                    not isinstance(item, dict) or not isinstance(item.get("name"), str)
                    or not isinstance(item.get("digest"), str) or len(item["digest"]) != 64
                    or not isinstance(item.get("identity"), list) or len(item["identity"]) != 2
                    or not isinstance(item.get("published"), (float, int))
                    or ("captured" in item and not isinstance(item["captured"], (float, int)))
                ):
                    return []
            return entries
        except (OSError, ProtectedFileError, ValueError, KeyError, TypeError):
            return []

    def publish(self, name: str, digest: str, file_id: tuple[int, int], *, present, captured=None) -> list[dict]:
        entries = [item for item in self.read() if item["name"] != name and present(item["name"])]
        receipt = {"name": name, "digest": digest, "identity": list(file_id), "published": time.time()}
        if captured is not None:
            receipt["captured"] = captured
        entries.append(receipt)
        self._write(entries)
        return entries

    def forget(self, item: dict) -> None:
        current = self.read()
        remaining = [entry for entry in current if entry != item]
        if remaining != current:
            self._write(remaining)

    def _write(self, entries: list[dict]) -> None:
        if len(entries) > MAX_RECEIPTS:
            raise OSError("Backup proof inventory is full")
        payload = json.dumps({"version": PROOF_VERSION, "scope": self.scope, "entries": entries}).encode()
        if len(payload) > MAX_RECEIPT_BYTES - 4096:
            raise OSError("Backup proof inventory exceeds its size limit")
        write_protected_bytes(self.path, payload, self.key, mode=0o600)
        sync_directory(self.path.parent)
        if self.read() != entries:
            raise OSError("Backup proof could not be read back")


def publish_new_file(temporary: Path, destination: Path) -> None:
    """Publish without clobbering a file already at the destination."""
    import ctypes
    import sys

    if os.name == "nt":
        from ctypes import wintypes

        move = ctypes.WinDLL("kernel32", use_last_error=True).MoveFileExW
        move.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD)
        move.restype = wintypes.BOOL
        if not move(str(temporary), str(destination), 0x8):  # MOVEFILE_WRITE_THROUGH
            raise ctypes.WinError(ctypes.get_last_error())
        return

    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        if libc.renameat2(-100, os.fsencode(temporary), -100, os.fsencode(destination), 1) == 0:
            return
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        if libc.renamex_np(os.fsencode(temporary), os.fsencode(destination), 4) == 0:
            return
    # link is an atomic no-clobber fallback. Filesystems supporting neither
    # primitive fail safely, leaving the previous recovery point untouched.
    os.link(temporary, destination)
    temporary.unlink()


def unlink_owned(path: Path, root_id: tuple[int, int], file_id: tuple[int, int]) -> None:
    """Remove a revalidated file through its held parent on POSIX."""
    if os.name == "nt":
        if identity(path.parent, directory=True) != root_id or identity(path) != file_id:
            raise OSError("Backup target changed")
        path.unlink()
        return
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        own = os.fstat(parent)
        item = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        if ((own.st_dev, own.st_ino) != root_id or (item.st_dev, item.st_ino) != file_id
                or not stat.S_ISREG(item.st_mode) or item.st_nlink != 1):
            raise OSError("Backup target changed")
        os.unlink(path.name, dir_fd=parent)
        os.fsync(parent)
    finally:
        os.close(parent)
