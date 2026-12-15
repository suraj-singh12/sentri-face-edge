"""Local Safety Copy volume admission from operating-system mount metadata."""

from __future__ import annotations

import ctypes as C
import os
import re
import stat
import sys
import uuid
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Volume:
    root: Path
    identity: str
    local: bool
    writable: bool
    selectable: bool = False
    filesystem: str = ""


def volumes() -> list[Volume]:
    if os.name == "nt":
        return _windows_volumes()
    if sys.platform == "darwin":
        return _mac_volumes()
    if sys.platform.startswith("linux"):
        return _linux_volumes()
    return []


class _MacStatFS(C.Structure):
    # Darwin's 64-bit struct statfs, from <sys/mount.h>.
    _fields_ = [
        ("bsize", C.c_uint32), ("iosize", C.c_int32),
        ("counts", C.c_uint64 * 5), ("fsid", C.c_int32 * 2),
        ("owner", C.c_uint32), ("type", C.c_uint32), ("flags", C.c_uint32),
        ("subtype", C.c_uint32), ("filesystem", C.c_char * 16),
        ("mount_point", C.c_char * 1024), ("source", C.c_char * 1024),
        ("extended_flags", C.c_uint32), ("reserved", C.c_uint32 * 7),
    ]


def _mac_volumes() -> list[Volume]:
    # MNT_NOWAIT takes the kernel's cached mount table without asking mounts
    # (including remote or automounted ones) to refresh their statistics.
    lib = C.CDLL(None)
    getfsstat = getattr(lib, "getfsstat64", None) or lib.getfsstat
    getfsstat.argtypes = (C.POINTER(_MacStatFS), C.c_int, C.c_int)
    count = getfsstat(None, 0, 2)
    if count <= 0:
        return []
    entries = (_MacStatFS * (count + 16))()
    count = getfsstat(entries, C.sizeof(entries), 2)
    if not 0 < count < len(entries):
        return []
    result = []
    for entry in entries[:count]:
        root = Path(os.fsdecode(entry.mount_point))
        if not root.is_absolute():
            return []
        local = (
            bool(entry.flags & 0x1000)  # MNT_LOCAL
            and not entry.flags & 0x400000  # MNT_AUTOMOUNTED
            and entry.filesystem in {b"apfs", b"hfs", b"exfat", b"msdos", b"ufs"}
            and bool(re.fullmatch(rb"/dev/disk\d+(?:s\d+)*", entry.source))
        )
        result.append(Volume(
            root, f"darwin:{entry.fsid[0]}:{entry.fsid[1]}:{os.fsdecode(entry.source)}",
            local, not bool(entry.flags & 1),
            local and root.parent == Path("/Volumes") and not entry.flags & 0x100000,  # MNT_DONTBROWSE
        ))
    return result


_LINUX_LOCAL_FILESYSTEMS = {"ext2", "ext3", "ext4", "xfs", "btrfs", "exfat", "vfat", "ntfs3", "f2fs"}


def _linux_volumes() -> list[Volume]:
    try:
        mountinfo = Path("/proc/self/mountinfo").read_text(errors="surrogateescape")
    except OSError:
        return []
    result = []
    for line in mountinfo.splitlines():
        fields, separator, fs_fields = line.partition(" - ")
        fields, fs_fields = fields.split(), fs_fields.split()
        if not separator or len(fields) < 6 or len(fs_fields) < 3:
            return []
        mount_id, _, device, subroot, mountpoint, options = fields[:6]
        filesystem, source, _ = fs_fields[:3]
        root = Path(re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), mountpoint))
        local_disk = filesystem in _LINUX_LOCAL_FILESYSTEMS and source.startswith("/dev/")
        # Retain the source runtime's local temporary and container data paths.
        local = local_disk or filesystem in {"tmpfs", "overlay"}
        selectable = local_disk and subroot == "/" and (
            root.parent in {Path("/mnt"), Path("/media")}
            or root.parent.parent in {Path("/media"), Path("/run/media")}
        )
        result.append(Volume(root, f"linux:{mount_id}:{device}:{source}", local, "rw" in options.split(","), selectable, filesystem))
    return result


def _windows_volumes() -> list[Volume]:
    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.QueryDosDeviceW.argtypes = (C.c_wchar_p, C.c_wchar_p, C.c_uint32)
    kernel.FindFirstVolumeW.argtypes = (C.c_wchar_p, C.c_uint32)
    kernel.FindFirstVolumeW.restype = C.c_void_p
    kernel.FindNextVolumeW.argtypes = (C.c_void_p, C.c_wchar_p, C.c_uint32)
    kernel.FindVolumeClose.argtypes = (C.c_void_p,)
    kernel.GetDriveTypeW.argtypes = (C.c_wchar_p,)
    kernel.GetVolumeInformationW.argtypes = (
        C.c_wchar_p, C.c_wchar_p, C.c_uint32, C.POINTER(C.c_uint32), C.POINTER(C.c_uint32),
        C.POINTER(C.c_uint32), C.c_wchar_p, C.c_uint32,
    )
    device = C.create_unicode_buffer(32768)
    guid = C.create_unicode_buffer(64)
    handle = kernel.FindFirstVolumeW(guid, len(guid))
    if handle == C.c_void_p(-1).value:
        return []
    paths: dict[str, set[str]] = {}
    try:
        while True:
            # Match mount-manager GUID names to kernel devices. A drive's DOS
            # alias can then be classified without opening its letter path.
            name = guid.value
            if re.fullmatch(r"\\\\\?\\Volume\{[0-9a-f-]{36}\}\\", name, re.IGNORECASE):
                if kernel.QueryDosDeviceW(name[4:-1], device, len(device)):
                    paths.setdefault(device.value.casefold(), set()).add(name)
            if not kernel.FindNextVolumeW(handle, guid, len(guid)):
                if C.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    return []
                break
    finally:
        kernel.FindVolumeClose(handle)

    drives = kernel.GetLogicalDrives()
    result = []
    for index in range(26):
        if not drives & (1 << index):
            continue
        letter = f"{chr(65 + index)}:"
        root = letter + "\\"
        # Query the DOS namespace before opening a root. Redirectors, SUBST,
        # UNC aliases and unrecognized device namespaces cannot pass this test.
        if not kernel.QueryDosDeviceW(letter, device, len(device)):
            continue
        target = device.value
        if not re.fullmatch(r"\\Device\\(?:HarddiskVolume|Floppy)\d+", target, re.IGNORECASE):
            continue
        candidates = paths.get(target.casefold(), set())
        if len(candidates) != 1:
            continue
        volume_path = next(iter(candidates))
        if kernel.GetDriveTypeW(volume_path) not in {2, 3}:  # removable or fixed
            continue
        serial, flags = C.c_uint32(), C.c_uint32()
        filesystem = C.create_unicode_buffer(64)
        if not kernel.GetVolumeInformationW(volume_path, None, 0, C.byref(serial), None,
                                            C.byref(flags), filesystem, len(filesystem)):
            continue
        if filesystem.value.upper() not in {"NTFS", "FAT", "FAT32", "EXFAT", "REFS"}:
            continue
        result.append(Volume(
            Path(root), f"windows:{volume_path.casefold()}:{serial.value}", True,
            not bool(flags.value & 0x00080000),  # FILE_READ_ONLY_VOLUME
            letter.casefold() != os.environ.get("SystemDrive", "C:").casefold(),
            filesystem.value.upper(),
        ))
    return result


def volume_for(path: Path, table: list[Volume]) -> Volume | None:
    if not path.is_absolute() or ".." in path.parts or str(path).startswith(("\\\\", "//")):
        return None
    matches = [volume for volume in table if path == volume.root or volume.root in path.parents]
    if sys.platform == "darwin":
        # The boot volume's writable Data sibling is also exposed through
        # system-owned APFS firmlinks, including /Users and /private.
        data = Path("/System/Volumes/Data")
        for alias, relative in _mac_firmlinks():
            if alias == path or alias in path.parents:
                translated = data / relative / path.relative_to(alias)
                matches.extend(
                    Volume(alias / entry.root.relative_to(data / relative), entry.identity, entry.local, entry.writable, entry.selectable)
                    if entry.root.is_relative_to(data / relative) else Volume(alias, entry.identity, entry.local, entry.writable)
                    for entry in table if (entry.root == data or entry.root.is_relative_to(data))
                    and translated.is_relative_to(entry.root)
                )
    closest = max(matches, key=lambda volume: len(volume.root.parts), default=None)
    if closest and any(volume.root == closest.root and volume != closest for volume in matches):
        return None
    return closest


@lru_cache(maxsize=1)
def _mac_firmlinks() -> tuple[tuple[Path, str], ...]:
    try:
        lines = Path("/usr/share/firmlinks").read_text().splitlines()
    except OSError:
        return ()
    return tuple((Path(prefix), relative) for prefix, _, relative in
                 (line.partition("\t") for line in lines) if prefix.startswith("/") and relative)


def legacy_path(path: Path) -> Path:
    if sys.platform == "darwin" and len(path.parts) > 1 and path.parts[1] in {"etc", "tmp", "var"}:
        # These three names are documented aliases of /private on macOS.
        # Map only the system aliases and never follow a user-controlled link.
        return Path("/private") / path.relative_to("/")
    return path


def safe_stat(path: Path) -> os.stat_result:
    """Read an entry without admitting symlinks or storage redirections."""
    if os.name == "nt":
        kernel = C.WinDLL("kernel32", use_last_error=True)
        kernel.GetFileAttributesW.argtypes = (C.c_wchar_p,)
        kernel.GetFileAttributesW.restype = C.c_uint32
        attributes = kernel.GetFileAttributesW(str(path))
        if attributes == 0xFFFFFFFF:
            code = C.get_last_error()
            if code in {2, 3}:
                raise FileNotFoundError(path)
            raise C.WinError(code)
        redirect_flags = 0x400 | 0x1000 | 0x40000 | 0x400000
        if attributes & redirect_flags:  # reparse, offline or recall-on-access
            raise OSError("Recovery destination contains redirected storage")
    return _check_entry(path.lstat())


def _check_entry(info: os.stat_result) -> os.stat_result:
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_flags", 0) & 0x40000000:  # SF_DATALESS
        raise OSError("Recovery destination contains redirected storage")
    return info


def storage_identity(volume: Volume, fd: int | None) -> str:
    """Identify the filesystem independently of its current mount or drive letter."""
    if os.name == "nt":
        return volume.identity
    if sys.platform != "darwin":
        if volume.filesystem == "vfat":
            import fcntl
            import struct

            # VFAT's f_fsid derives from st_dev, which changes on replug.
            # FAT_IOCTL_GET_VOLUME_ID reads the filesystem's persistent serial.
            serial, = struct.unpack("=I", fcntl.ioctl(fd, 0x80047213, bytes(4)))
            if not serial:
                raise OSError("The backup drive does not expose a volume identity")
            return f"linux:vfat:{serial:08x}"
        return f"linux:{os.fstatvfs(fd).f_fsid}"
    # Darwin fgetattrlist(2): ATTR_VOL_INFO | ATTR_VOL_UUID.
    class AttrList(C.Structure):
        _fields_ = [("count", C.c_uint16), ("reserved", C.c_uint16), ("attrs", C.c_uint32 * 5)]

    attrs = AttrList(5, 0, (C.c_uint32 * 5)(0, 0x80040000, 0, 0, 0))
    info = C.create_string_buffer(20)
    lib = C.CDLL(None, use_errno=True)
    fgetattrlist = lib.fgetattrlist
    fgetattrlist.argtypes = (C.c_int, C.POINTER(AttrList), C.c_void_p, C.c_size_t, C.c_ulong)
    if fgetattrlist(fd, C.byref(attrs), info, len(info), 0):
        raise OSError("Could not establish the backup drive's volume identity")
    volume_uuid = uuid.UUID(bytes=info.raw[4:20])
    if not volume_uuid.int:
        raise OSError("The backup drive does not expose a volume identity")
    return f"darwin:{volume_uuid}"


class LocalDirectory:
    """Operate relative to an open directory, keeping the admitted directory in use."""

    def __init__(self, path: Path, fd: int | None, *, writable: bool = False):
        self.path = path
        self.fd = fd
        self._writable = writable

    def stat(self, name: str) -> os.stat_result:
        if self.fd is None:
            return safe_stat(self.path / name)
        return _check_entry(os.stat(name, dir_fd=self.fd, follow_symlinks=False))

    def names(self) -> list[str]:
        return os.listdir(self.fd if self.fd is not None else self.path)

    def writable(self) -> bool:
        if self.fd is None:
            return self._writable
        return os.access(".", os.W_OK | os.X_OK, dir_fd=self.fd)

    def open(self, name: str, mode: str):
        if self.fd is None:
            if mode == "rb":
                return _open_windows_local_file(self.path / name)
            return (self.path / name).open(mode)
        def opener(path, flags):
            return os.open(path, flags | os.O_NOFOLLOW, 0o600, dir_fd=self.fd)
        return open(name, mode, opener=opener)

    def replace(self, source: str, destination: str) -> None:
        if self.fd is None:
            os.replace(self.path / source, self.path / destination)
        else:
            os.replace(source, destination, src_dir_fd=self.fd, dst_dir_fd=self.fd)

    def unlink(self, name: str) -> None:
        try:
            if self.fd is None:
                (self.path / name).unlink()
            else:
                os.unlink(name, dir_fd=self.fd)
        except FileNotFoundError:
            pass


def _windows_handle_attributes(kernel, handle) -> int:
    kernel.GetFileInformationByHandleEx.argtypes = (C.c_void_p, C.c_int, C.c_void_p, C.c_uint32)
    kernel.GetFileInformationByHandle.argtypes = (C.c_void_p, C.c_void_p)
    tagged = (C.c_uint32 * 2)()
    if kernel.GetFileInformationByHandleEx(handle, 9, tagged, C.sizeof(tagged)):  # FileAttributeTagInfo
        return tagged[0]
    error = C.get_last_error()
    # FAT, FAT32 and exFAT reject FileAttributeTagInfo (and have no reparse points).
    # BY_HANDLE_FILE_INFORMATION starts with the same attributes.
    basic = (C.c_uint32 * 13)()
    if error != 87 or not kernel.GetFileInformationByHandle(handle, basic):
        raise C.WinError(error)
    return basic[0]


def _open_windows_local_file(path: Path):
    import msvcrt

    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = (C.c_wchar_p, C.c_uint32, C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint32, C.c_void_p)
    kernel.CreateFileW.restype = C.c_void_p
    kernel.GetFileInformationByHandleEx.argtypes = (C.c_void_p, C.c_int, C.c_void_p, C.c_uint32)
    kernel.CloseHandle.argtypes = (C.c_void_p,)
    handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
    if handle == C.c_void_p(-1).value:
        raise C.WinError(C.get_last_error())
    try:
        attributes = _windows_handle_attributes(kernel, handle)
        if attributes & (0x10 | 0x400 | 0x1000 | 0x40000 | 0x400000):
            raise OSError("Recovery kit contains redirected storage")
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    try:
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


@contextmanager
def hold_directory(
    path: Path, volume: Volume, table: list[Volume], *,
    create: bool = False, allow_missing: bool = False, expected_identity: str | None = None,
):
    """Walk an admitted directory without following a replacement link."""
    with ExitStack() as stack:
        if os.name == "nt":
            if expected_identity and volume.identity != expected_identity:
                raise OSError("Recovery directory changed volumes")
            directory = _hold_windows_directory(path, volume, stack, create, allow_missing)
        else:
            fd = None
            for entry in (*reversed(path.parents), path):
                flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                name = entry.name if fd is not None else str(entry)
                try:
                    next_fd = os.open(name, flags, dir_fd=fd)
                except FileNotFoundError:
                    if allow_missing and entry == path and fd is not None:
                        break
                    if not create:
                        raise
                    os.mkdir(name, dir_fd=fd)
                    next_fd = os.open(name, flags, dir_fd=fd)
                stack.callback(os.close, next_fd)
                fd = next_fd
                info = _check_entry(os.fstat(fd))
                covering = volume_for(entry, table)
                if covering is None or not covering.local:
                    raise OSError("Recovery directory is unavailable")
                if sys.platform == "darwin":
                    if covering.root != Path("/") and info.st_dev != int(covering.identity.split(":")[1]):
                        raise OSError("Recovery directory changed volumes")
                elif sys.platform.startswith("linux"):
                    major, minor = covering.identity.split(":")[2:4]
                    if (os.major(info.st_dev), os.minor(info.st_dev)) != (int(major), int(minor)):
                        raise OSError("Recovery directory changed volumes")
                if expected_identity and entry == volume.root and storage_identity(volume, fd) != expected_identity:
                    raise OSError("Recovery directory changed volumes")
            directory = LocalDirectory(path, fd)
        yield directory


def _hold_windows_directory(path: Path, volume: Volume, stack: ExitStack, create: bool, allow_missing: bool) -> LocalDirectory:
    # Anchor access by volume GUID and keep each ancestor open without sharing
    # delete access. A relettered drive or renamed directory cannot redirect it.
    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = (C.c_wchar_p, C.c_uint32, C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint32, C.c_void_p)
    kernel.CreateFileW.restype = C.c_void_p
    kernel.CloseHandle.argtypes = (C.c_void_p,)
    kernel.GetFileInformationByHandleEx.argtypes = (C.c_void_p, C.c_int, C.c_void_p, C.c_uint32)
    kernel.GetVolumeInformationByHandleW.argtypes = (
        C.c_void_p, C.c_wchar_p, C.c_uint32, C.POINTER(C.c_uint32), C.POINTER(C.c_uint32),
        C.POINTER(C.c_uint32), C.c_wchar_p, C.c_uint32,
    )
    _, volume_path, volume_serial = volume.identity.split(":")
    root = Path(volume_path)
    directory = root / path.relative_to(volume.root)
    flags = 0x02000000 | 0x00200000  # BACKUP_SEMANTICS | OPEN_REPARSE_POINT

    def can_write(entry: Path, access: int) -> bool:
        handle = kernel.CreateFileW(str(entry), access, 0x3, None, 3, flags, None)
        if handle == C.c_void_p(-1).value:
            return False
        kernel.CloseHandle(handle)
        return True

    for entry in (*reversed(directory.parents), directory):
        may_create = create
        while True:
            handle = kernel.CreateFileW(str(entry), 0x80, 0x3, None, 3, flags, None)
            if handle != C.c_void_p(-1).value:
                break
            error = C.get_last_error()
            if error not in {2, 3} or entry == root:
                raise C.WinError(error)
            if allow_missing and entry == directory:
                return LocalDirectory(entry.parent, None, writable=can_write(entry.parent, 0x4))  # FILE_ADD_SUBDIRECTORY
            if not may_create:
                raise C.WinError(error)
            entry.mkdir()
            may_create = False
        stack.callback(kernel.CloseHandle, handle)
        attributes = _windows_handle_attributes(kernel, handle)
        if not attributes & 0x10 or attributes & (0x400 | 0x1000 | 0x40000 | 0x400000):
            raise OSError("Recovery destination contains redirected storage")
        if entry == root:
            serial = C.c_uint32()
            if not kernel.GetVolumeInformationByHandleW(handle, None, 0, C.byref(serial), None, None, None, 0):
                raise C.WinError(C.get_last_error())
            if serial.value != int(volume_serial):
                raise OSError("Recovery directory changed volumes")
    return LocalDirectory(directory, None, writable=allow_missing and can_write(directory, 0x2))  # FILE_ADD_FILE
