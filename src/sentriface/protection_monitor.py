"""Runtime watch over the installed desktop build's offline protection (#236 W3).

Startup verifies both Windows Defender Firewall rules of the experimental desktop
installation: one for the window (and every Chromium process it starts, which run
from the same executable) and one for the compiled service. This module keeps
watching them for the whole session at negligible idle cost:

* Firewall configuration lives under one registry tree. A change notification on
  that tree (and on the group-policy tree) wakes the monitor, which then repeats
  the full Active Store inspection for both programs.
* Every 30 seconds it asks the service manager whether the firewall service is
  still running. That is one cheap local call, not a PowerShell process.
* Every 15 minutes it repeats the full inspection anyway, in case a change
  arrived by a path that does not touch the watched keys.

The first confirmed loss calls ``on_lost`` once and the monitor stops. It never
changes firewall policy. A failed inspection is repeated once after a short pause
(rule edits are not atomic) and then counts as a loss: protection that cannot be
confirmed is treated as missing.
"""
from __future__ import annotations

import ctypes
import sys
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from sentriface.os_network_policy import OsNetworkPolicyStatus, inspect_os_network_policy

SERVICE_CHECK_SECONDS = 30.0
FULL_CHECK_SECONDS = 900.0
SETTLE_SECONDS = 1.0
RECHECK_SECONDS = 3.0
# Watched with their subtrees: local firewall rules and profiles, and group policy.
WATCHED_KEYS = (
    r"SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy",
    r"SOFTWARE\Policies\Microsoft",
)
FIREWALL_SERVICE = "mpssvc"

Target = tuple[Path, str]
Inspector = Callable[[Path, str], OsNetworkPolicyStatus]


class RegistryWatcher:
    """Waits for a change under any watched HKLM key, or for a timeout."""

    def __init__(self, keys: Sequence[str] = WATCHED_KEYS) -> None:
        from ctypes import wintypes as w

        self._advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        self._kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self._advapi.RegNotifyChangeKeyValue.argtypes = [w.HKEY, w.BOOL, w.DWORD, w.HANDLE, w.BOOL]
        self._advapi.RegNotifyChangeKeyValue.restype = w.LONG
        self._kernel.CreateEventW.argtypes = [w.LPVOID, w.BOOL, w.BOOL, w.LPCWSTR]
        self._kernel.CreateEventW.restype = w.HANDLE
        self._kernel.WaitForMultipleObjects.argtypes = [w.DWORD, ctypes.POINTER(w.HANDLE), w.BOOL, w.DWORD]
        self._kernel.WaitForMultipleObjects.restype = w.DWORD
        self._kernel.CloseHandle.argtypes = [w.HANDLE]
        self._w = w
        self._keys: list = []
        self._events: list = []
        import winreg

        for path in keys:
            try:
                # KEY_NOTIFY | KEY_WOW64_64KEY. Readable by every signed-in user.
                handle = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, 0x0010 | 0x0100)
            except OSError:
                continue
            event = self._kernel.CreateEventW(None, False, False, None)
            if not event:
                handle.Close()
                continue
            self._keys.append(handle)
            self._events.append(event)
            self._arm(len(self._keys) - 1)
        if not self._keys:
            raise OSError("No firewall configuration key can be watched")

    def _arm(self, index: int) -> None:
        # REG_NOTIFY_CHANGE_NAME | REG_NOTIFY_CHANGE_LAST_SET, subtree, asynchronous.
        key = self._w.HKEY(self._keys[index].handle)
        if self._advapi.RegNotifyChangeKeyValue(key, True, 0x1 | 0x4, self._events[index], True) != 0:
            raise OSError("Firewall configuration watch could not be renewed")

    def wait(self, timeout: float) -> bool:
        """True when the configuration changed, False on timeout."""
        handles = (self._w.HANDLE * len(self._events))(*self._events)
        result = self._kernel.WaitForMultipleObjects(len(self._events), handles, False, int(timeout * 1000))
        if result < len(self._events):
            self._arm(result)
            return True
        if result == 0x102:  # WAIT_TIMEOUT
            return False
        raise OSError("Waiting for firewall configuration changes failed")

    def close(self) -> None:
        for handle in self._keys:
            handle.Close()
        for event in self._events:
            self._kernel.CloseHandle(event)
        self._keys, self._events = [], []


def firewall_service_running() -> bool | None:
    """True or False from the service manager; None when the state cannot be read."""
    if sys.platform != "win32":
        return None
    from ctypes import wintypes as w

    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.OpenSCManagerW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.DWORD]
    advapi.OpenSCManagerW.restype = w.HANDLE
    advapi.OpenServiceW.argtypes = [w.HANDLE, w.LPCWSTR, w.DWORD]
    advapi.OpenServiceW.restype = w.HANDLE
    advapi.CloseServiceHandle.argtypes = [w.HANDLE]

    class ServiceStatus(ctypes.Structure):
        _fields_ = [(name, w.DWORD) for name in ("type", "state", "controls", "exit", "service_exit", "checkpoint", "hint")]

    advapi.QueryServiceStatus.argtypes = [w.HANDLE, ctypes.POINTER(ServiceStatus)]
    manager = advapi.OpenSCManagerW(None, None, 0x0001)  # SC_MANAGER_CONNECT
    if not manager:
        return None
    try:
        service = advapi.OpenServiceW(manager, FIREWALL_SERVICE, 0x0004)  # SERVICE_QUERY_STATUS
        if not service:
            return None
        try:
            status = ServiceStatus()
            if not advapi.QueryServiceStatus(service, ctypes.byref(status)):
                return None
            return status.state == 4  # SERVICE_RUNNING
        finally:
            advapi.CloseServiceHandle(service)
    finally:
        advapi.CloseServiceHandle(manager)


class ProtectionMonitor:
    def __init__(
        self,
        targets: Sequence[Target],
        on_lost: Callable[[str, str], None],
        *,
        inspect: Inspector = inspect_os_network_policy,
        watcher_factory: Callable[[], RegistryWatcher] | None = RegistryWatcher,
        service_running: Callable[[], bool | None] = firewall_service_running,
        service_every: float = SERVICE_CHECK_SECONDS,
        full_every: float = FULL_CHECK_SECONDS,
        settle: float = SETTLE_SECONDS,
        recheck: float = RECHECK_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.targets = [(Path(executable), rule) for executable, rule in targets]
        self.on_lost = on_lost
        self.inspect = inspect
        self.watcher_factory = watcher_factory
        self.service_running = service_running
        self.service_every, self.full_every = service_every, full_every
        self.settle, self.recheck = settle, recheck
        self.clock, self.sleep = clock, sleep
        self.inspections = 0
        self.mode = "unstarted"

    def _inspect_all(self) -> tuple[str, str] | None:
        """The first target without confirmed protection, or None when all are confirmed."""
        for executable, rule in self.targets:
            self.inspections += 1
            try:
                status = self.inspect(executable, rule)
            except Exception as exc:  # noqa: BLE001 - unconfirmed protection is missing protection
                return rule, f"inspection failed: {type(exc).__name__}"
            if not status.enforced:
                return rule, status.detail
        return None

    def confirm(self) -> tuple[str, str] | None:
        """Full inspection, repeated once after a pause before a loss is reported."""
        lost = self._inspect_all()
        if lost is None:
            return None
        self.sleep(self.recheck)
        return self._inspect_all()

    def run(self, stop: threading.Event) -> None:
        watcher = None
        if self.watcher_factory is not None:
            try:
                watcher = self.watcher_factory()
            except OSError:
                watcher = None
        # Without change notifications, fall back to a full check at every interval.
        self.mode = "notify" if watcher is not None else "poll"
        last_full = self.clock()
        try:
            while not stop.is_set():
                changed = watcher.wait(self.service_every) if watcher is not None else not stop.wait(self.service_every)
                if stop.is_set():
                    return
                due = self.clock() - last_full >= self.full_every
                if changed or due or self.service_running() is False:
                    if changed and watcher is not None:
                        self.sleep(self.settle)  # Let a multi-value rule edit finish.
                    lost = self.confirm()
                    last_full = self.clock()
                    if lost is not None and not stop.is_set():
                        self.on_lost(*lost)
                        return
        finally:
            if watcher is not None:
                watcher.close()
