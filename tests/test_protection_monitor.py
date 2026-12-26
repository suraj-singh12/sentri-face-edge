"""Runtime offline-protection monitoring of the installed desktop build (#236 W3)."""
from __future__ import annotations

import io
import json
import sys
import threading
from pathlib import Path

import pytest

from sentriface import desktop_service
from sentriface.os_network_policy import OsNetworkPolicyStatus
from sentriface.protection_monitor import ProtectionMonitor

BACKEND = (Path("C:/Program Files/SFE/backend/SentriFaceEdge.exe"), "SentriFaceEdgeDesktop-BlockOutbound-Backend")
HOST = (Path("C:/Program Files/SFE/SentriFaceEdgeDesktop.exe"), "SentriFaceEdgeDesktop-BlockOutbound-Host")


class ScriptedWatcher:
    """Returns the scripted change results, then sets stop."""

    def __init__(self, results, stop):
        self.results, self.stop, self.closed = list(results), stop, False

    def wait(self, timeout):
        if not self.results:
            self.stop.set()
            return False
        return self.results.pop(0)

    def close(self):
        self.closed = True


def inspector(missing=(), failures=None):
    calls = []

    def inspect(executable, rule):
        calls.append(rule)
        if failures is not None and failures:
            failures.pop(0)
            return OsNetworkPolicyStatus(False, "windows-firewall", f"Active firewall rule {rule} was not found")
        if rule in missing:
            return OsNetworkPolicyStatus(False, "windows-firewall", f"Active firewall rule {rule} was not found")
        return OsNetworkPolicyStatus(True, "windows-firewall", "ok")

    return inspect, calls


def monitor(results, inspect, stop, lost, *, service=lambda: True, clock=None, full_every=900.0):
    holder = {}

    def factory():
        holder["watcher"] = ScriptedWatcher(results, stop)
        return holder["watcher"]

    m = ProtectionMonitor([BACKEND, HOST], lambda rule, detail: lost.append((rule, detail)), inspect=inspect,
                          watcher_factory=factory, service_running=service, full_every=full_every,
                          clock=clock or (lambda: 0.0), sleep=lambda seconds: None)
    return m, holder


def test_idle_costs_no_inspection_while_nothing_changes():
    stop, lost = threading.Event(), []
    inspect, calls = inspector()
    m, holder = monitor([False] * 50, inspect, stop, lost)
    m.run(stop)
    assert calls == [] and lost == [] and m.mode == "notify" and holder["watcher"].closed


def test_a_configuration_change_rechecks_both_programs_and_reports_the_lost_host_rule_once():
    stop, lost = threading.Event(), []
    inspect, calls = inspector(missing={HOST[1]})
    m, _ = monitor([False, True, True], inspect, stop, lost)
    m.run(stop)
    assert lost == [(HOST[1], f"Active firewall rule {HOST[1]} was not found")]
    # Both programs inspected, the failure confirmed once more, and the monitor stopped.
    assert calls == [BACKEND[1], HOST[1], BACKEND[1], HOST[1]]


def test_a_transient_failure_during_a_rule_edit_is_not_a_loss():
    stop, lost = threading.Event(), []
    inspect, calls = inspector(failures=[True])
    m, _ = monitor([True], inspect, stop, lost)
    m.run(stop)
    assert lost == [] and calls == [BACKEND[1], BACKEND[1], HOST[1]]


def test_a_stopped_firewall_service_triggers_a_full_check():
    stop, lost = threading.Event(), []
    inspect, calls = inspector(missing={BACKEND[1]})
    m, _ = monitor([False], inspect, stop, lost, service=lambda: False)
    m.run(stop)
    assert lost and lost[0][0] == BACKEND[1]


def test_a_full_check_runs_periodically_without_any_change():
    stop, lost = threading.Event(), []
    inspect, calls = inspector()
    ticks = iter([0.0, 100.0, 1000.0, 1000.0, 1100.0, 1100.0])
    m, _ = monitor([False, False, False], inspect, stop, lost, clock=lambda: next(ticks, 1100.0), full_every=900.0)
    m.run(stop)
    assert calls == [BACKEND[1], HOST[1]] and lost == []


def test_an_inspection_error_is_a_loss_after_the_recheck():
    stop, lost = threading.Event(), []

    def broken(executable, rule):
        raise RuntimeError("powershell missing")

    m, _ = monitor([True], broken, stop, lost)
    m.run(stop)
    assert lost == [(BACKEND[1], "inspection failed: RuntimeError")]


def test_without_change_notifications_it_falls_back_to_full_polling():
    stop, lost = threading.Event(), []
    inspect, calls = inspector(missing={HOST[1]})

    def unavailable():
        raise OSError("no key")

    m = ProtectionMonitor([BACKEND, HOST], lambda rule, detail: lost.append(rule), inspect=inspect,
                          watcher_factory=unavailable, service_every=0.001, sleep=lambda seconds: None)
    m.run(stop)
    assert m.mode == "poll" and lost == [HOST[1]]


def test_a_confirmed_loss_refuses_new_requests_announces_the_reason_and_drains(monkeypatch):
    events, shutdowns = [], []

    class Server:
        network_policy_violation = False

        def log_event(self, name, **fields):
            events.append((name, fields))

        def graceful_shutdown(self):
            shutdowns.append(self.network_policy_violation)

    out = io.StringIO()
    server = Server()
    desktop_service.protection_lost(server, desktop_service.StatusPipe(out), HOST[1], "rule not found")
    assert server.network_policy_violation is True
    assert json.loads(out.getvalue()) == {"protocol": desktop_service.PROTOCOL, "status": "stopping", "reason": "protection"}
    assert events == [("desktop-protection-lost", {"rule": HOST[1], "error": "rule not found"})]
    assert shutdowns == [True]  # Admission was closed before the drain began.


def test_both_programs_are_watched(monkeypatch):
    from sentriface import build_shell

    monkeypatch.setattr(build_shell, "BUILD_SHELL", build_shell.DESKTOP)
    targets = desktop_service.protection_targets()
    assert [rule for _, rule in targets] == [build_shell.DESKTOP_BACKEND_RULE, build_shell.DESKTOP_HOST_RULE]
    assert targets[1][0].name == build_shell.DESKTOP_HOST_EXECUTABLE



@pytest.mark.skipif(sys.platform != "win32", reason="Windows registry change notification")
def test_the_registry_watch_wakes_on_a_change_and_the_firewall_service_is_readable():
    import winreg

    from sentriface.protection_monitor import RegistryWatcher, firewall_service_running

    assert firewall_service_running() in (True, False)
    watcher = RegistryWatcher()
    try:
        assert watcher.wait(0.2) is False
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\SentriFaceWatchTest", 0,
                                     winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY)
        except PermissionError:
            pytest.skip("needs an administrator to write under HKLM")
        try:
            winreg.SetValueEx(key, "probe", 0, winreg.REG_DWORD, 1)
        finally:
            key.Close()
            winreg.DeleteKeyEx(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\SentriFaceWatchTest",
                               winreg.KEY_WOW64_64KEY, 0)
        assert watcher.wait(5) is True
    finally:
        watcher.close()
