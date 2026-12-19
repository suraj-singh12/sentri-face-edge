from __future__ import annotations

import argparse
import ctypes
import importlib.metadata
import platform
import re
import struct
import sys
import sysconfig
from pathlib import Path

if __package__:
    from .inspect_release_artifacts import PE_MACHINES, pe_machine
else:
    from inspect_release_artifacts import PE_MACHINES, pe_machine


PIN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;]+)$")
AMD64 = 0x8664
ARM64 = 0xAA64


def _windows_machines() -> tuple[int, int]:
    if sys.platform != "win32":
        raise ValueError("Windows is required for the x64 installer")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    query = kernel.IsWow64Process2
    machine_pointer = ctypes.POINTER(ctypes.c_ushort)
    query.argtypes = [ctypes.c_void_p, machine_pointer, machine_pointer]
    query.restype = ctypes.c_int
    guest, host = ctypes.c_ushort(), ctypes.c_ushort()
    current_process = ctypes.c_void_p(-1)
    if not query(current_process, ctypes.byref(guest), ctypes.byref(host)):
        raise ctypes.WinError(ctypes.get_last_error())
    return guest.value, host.value


def verify_architecture(*, translated_x64: bool) -> str:
    """Check this interpreter, independently of the shell and platform.machine()."""
    guest, host = _windows_machines()
    _, image = pe_machine(Path(sys.executable))
    abi = sysconfig.get_platform()
    bits = struct.calcsize("P") * 8
    if bits != 64 or image != "AMD64" or abi != "win-amd64":
        raise ValueError(f"Expected x64 Python, found {bits}-bit {image} ({abi})")

    # IsWow64Process2 reports UNKNOWN (0) outside WOW64. Windows 11 x64
    # emulation can run without WOW64, so require the PE and Python ABI above.
    if (guest, host) == (0, AMD64):
        if translated_x64:
            raise ValueError("Translated x64 builds require a Windows 11 ARM64 host")
    elif host == ARM64 and guest in (0, AMD64) and sys.getwindowsversion().build >= 22000:
        if not translated_x64:
            raise ValueError("x64 on ARM64 requires -DevelopmentBuild -AllowTranslatedX64")
    else:
        raise ValueError(f"Unsupported Windows architecture (guest={guest:#06x}, host={host:#06x})")
    return PE_MACHINES[host]


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).casefold()


def read_lock(path: Path) -> dict[str, tuple[str, str]]:
    pins: dict[str, tuple[str, str]] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = PIN.fullmatch(line)
        if not match:
            raise ValueError(f"{path}:{number}: release lock entries must be exact pins")
        name, version = match.groups()
        key = normalize(name)
        if key in pins:
            raise ValueError(f"{path}:{number}: duplicate release package {name}")
        pins[key] = (name, version)
    if not pins:
        raise ValueError("release dependency lock is empty")
    return pins


def verify(path: Path | None, *, translated_x64: bool = False) -> list[str]:
    errors: list[str] = []
    if sys.version_info[:2] != (3, 12):
        errors.append(f"release Python must be 3.12, found {platform.python_version()}")
    try:
        host = verify_architecture(translated_x64=translated_x64)
    except (AttributeError, OSError, ValueError) as exc:
        errors.append(f"Cannot verify Windows x64 build architecture: {exc}")
    else:
        mode = "translated" if translated_x64 else "native"
        print(f"Windows host={host}, Python=AMD64 ({mode}), target=AMD64")
    if path is None:
        return errors
    try:
        pins = read_lock(path)
    except ValueError as exc:
        return [str(exc)]
    installed = {
        normalize(dist.metadata["Name"]): dist.version
        for dist in importlib.metadata.distributions()
        if dist.metadata.get("Name")
    }
    for key, (name, expected) in sorted(pins.items()):
        actual = installed.get(key)
        if actual is None:
            errors.append(f"locked package is missing: {name}=={expected}")
        elif actual != expected:
            errors.append(
                f"locked package version mismatch: {name} expected {expected}, found {actual}"
            )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    check = parser.add_mutually_exclusive_group(required=True)
    check.add_argument("--lock", type=Path)
    check.add_argument("--architecture-only", action="store_true")
    parser.add_argument("--translated-x64", action="store_true")
    args = parser.parse_args()
    errors = verify(args.lock, translated_x64=args.translated_x64)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    if args.lock:
        print(f"Verified exact release environment from {args.lock}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
