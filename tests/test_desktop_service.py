"""#239: the desktop backend admits only its owning host and honours host control."""
from __future__ import annotations

import http.client
import io
import json
import os
import tempfile
import threading
from pathlib import Path

import pytest

from sentriface import desktop_service
from sentriface.api_server import create_server
from sentriface.auth import AUTH_COOKIE_NAME

PASSWORD = "synthetic desktop password"


@pytest.fixture
def desktop():
    with tempfile.TemporaryDirectory() as temp:
        server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
        desktop_service.attach_desktop_boundary(server)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


def call(server, method, path, *, proof=True, host=None, origin=None, extra=None, body=None, cookie=""):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    try:
        connection.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        connection.putheader("Host", host or f"127.0.0.1:{server.server_port}")
        if proof is True:
            connection.putheader(desktop_service.PROOF_HEADER, server.desktop_proof)
        elif proof:
            for value in proof:
                connection.putheader(desktop_service.PROOF_HEADER, value)
        if origin:
            connection.putheader("Origin", origin)
        if "X-SentriFace-Session" not in (extra or {}):
            connection.putheader("X-SentriFace-Session", server.session_token)
        if cookie:
            connection.putheader("Cookie", cookie)
        for name, value in (extra or {}).items():
            connection.putheader(name, value)
        data = json.dumps(body).encode() if body is not None else b""
        if body is not None:
            connection.putheader("Content-Type", "application/json")
        connection.putheader("Content-Length", str(len(data)))
        connection.endheaders(data)
        response = connection.getresponse()
        return response.status, response.read(), dict(response.getheaders())
    finally:
        connection.close()


@pytest.mark.parametrize("path", ["/", "/api/health", "/api/auth/status", "/media?path=x", "/assets/missing.js"])
def test_requests_without_the_launch_proof_are_refused_before_routing(desktop, path):
    assert call(desktop, "GET", path, proof=False)[0] == 403
    assert call(desktop, "GET", path, proof=["0" * 64])[0] == 403
    assert call(desktop, "GET", path, proof=[desktop.desktop_proof, desktop.desktop_proof])[0] == 403
    assert call(desktop, "GET", path, host="localhost:%d" % desktop.server_port)[0] == 403
    assert call(desktop, "GET", path, host="127.0.0.1:1")[0] == 403
    assert call(desktop, "GET", path, origin="http://127.0.0.1:1")[0] == 403
    assert call(desktop, "GET", path, origin="http://evil.example")[0] == 403


def test_the_owning_host_gets_the_ordinary_application_and_its_checks(desktop):
    status, body, headers = call(desktop, "GET", "/")
    assert status == 200 and headers["Cache-Control"] == "no-store"
    page = body.decode()
    assert '<meta name="sentriface-shell" content="desktop">' in page
    assert desktop.desktop_proof not in page
    assert call(desktop, "GET", "/api/health", origin=f"http://127.0.0.1:{desktop.server_port}")[0] == 200
    # The proof grants no user data. Sign-in, page token and roles still apply.
    assert call(desktop, "GET", "/api/profile")[0] in {401, 428}
    status, _, _ = call(desktop, "POST", "/api/auth/signup", body={"username": "owner", "display_name": "Owner", "password": PASSWORD})
    assert status == 201
    status, _, headers = call(desktop, "POST", "/api/auth/login", body={"username": "owner", "password": PASSWORD})
    cookie = headers["Set-Cookie"].split(";", 1)[0]
    assert cookie.startswith(AUTH_COOKIE_NAME)
    assert call(desktop, "GET", "/api/profile", cookie=cookie)[0] == 200
    assert call(desktop, "GET", "/api/profile", cookie=cookie, proof=False)[0] == 403
    # A forged page token is still refused after the proof passes.
    assert call(desktop, "GET", "/api/profile", cookie=cookie, extra={"X-SentriFace-Session": "forged"})[0] in {401, 400}


def test_readiness_carries_only_what_the_host_needs(desktop):
    record = desktop_service.readiness_record(desktop)
    assert set(record) == {"protocol", "status", "port", "proof", "session", "product", "edition", "version"}
    assert record["port"] == desktop.server_port and len(record["proof"]) == 64
    stream = io.StringIO()
    desktop_service.write_record(stream, desktop_service.failure_record("already_running"))
    assert json.loads(stream.getvalue()) == {"protocol": 1, "status": "failed", "reason": "already_running"}


def test_host_lock_ends_every_session_then_end_of_input_stops_the_server():
    with tempfile.TemporaryDirectory() as temp:
        server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
        desktop_service.attach_desktop_boundary(server)
        serving = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        serving.start()
        try:
            server.auth.signup_initial("owner", "Owner", PASSWORD)
            _, token = server.auth.login("owner", PASSWORD)
            assert server.auth.authenticate(token) is not None
            read_end, write_end = os.pipe()
            control = os.fdopen(read_end, "rb")
            stop = threading.Event()
            follower = threading.Thread(target=desktop_service.follow_host, args=(server, control, stop), daemon=True)
            follower.start()
            os.write(write_end, b"unknown\nlock\n")
            for _ in range(100):
                if server.auth.session_end_reason(token) == "workstation_locked":
                    break
                threading.Event().wait(0.02)
            assert server.auth.authenticate(token) is None
            assert server.auth.session_end_reason(token) == "workstation_locked"
            os.close(write_end)  # The host has gone.
            follower.join(5)
            serving.join(5)
            assert stop.is_set() and not serving.is_alive()
            desktop_service.wait_for_durable_idle(server)
        finally:
            server.server_close()


def test_overlong_control_records_stop_rather_than_execute():
    with tempfile.TemporaryDirectory() as temp:
        server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
        try:
            stop = threading.Event()
            desktop_service.follow_host(server, io.BytesIO(b"lock" * 40 + b"\n"), stop)
            assert stop.is_set() and server.shutting_down.wait(5)
        finally:
            server.server_close()


def test_the_backend_refuses_to_run_without_a_supervising_host(monkeypatch, capsys):
    class Terminal(io.StringIO):
        def isatty(self):
            return True

    monkeypatch.setattr("sys.stdin", Terminal())
    assert desktop_service.main(["--data-dir", tempfile.gettempdir(), "--runtime", "dev"]) == 2
    assert json.loads(capsys.readouterr().out) == {"protocol": 1, "status": "failed", "reason": "not_supervised"}


def test_desktop_backend_refuses_an_ineligible_profile_before_opening_data(tmp_path, monkeypatch, capsys):
    """#242 boundary in desktop mode: an enforced runtime never simulates a profile."""
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    monkeypatch.setattr(desktop_service, "packaged_windows_license_enforced", lambda: True)
    opened = []
    monkeypatch.setattr(desktop_service, "load_or_create_master_key", lambda *args: opened.append(args))
    data = tmp_path / "library"
    assert desktop_service.main(["--data-dir", str(data), "--runtime", "dev", "--development-profile", "civilian"]) == 2
    assert json.loads(capsys.readouterr().out) == {"protocol": 1, "status": "failed", "reason": "profile"}
    assert opened == [] and not data.exists()


@pytest.mark.parametrize("profile", ["civilian", "defence", None])
def test_desktop_backend_forwards_an_eligible_profile_to_the_server(tmp_path, monkeypatch, capsys, profile):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    captured = {}

    def capture(**kwargs):
        captured.update(kwargs)
        raise RuntimeError("stop after capture")

    monkeypatch.setattr(desktop_service, "create_server", capture)
    arguments = ["--data-dir", str(tmp_path / "library"), "--runtime", "dev"]
    if profile:
        arguments += ["--development-profile", profile]
    assert desktop_service.main(arguments) == 2
    assert captured["development_profile"] == profile and captured["port"] == 0
    assert json.loads(capsys.readouterr().out)["reason"] == "startup"


def test_desktop_profile_reaches_licence_status_through_the_launch_proof(tmp_path):
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="dev", debug=False, development_profile="defence")
    desktop_service.attach_desktop_boundary(server)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        call(server, "POST", "/api/auth/signup", body={"username": "owner", "display_name": "Owner", "password": PASSWORD})
        _, _, headers = call(server, "POST", "/api/auth/login", body={"username": "owner", "password": PASSWORD})
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        status, body, _ = call(server, "GET", "/api/license/status", cookie=cookie)
        payload = json.loads(body)
        assert status == 200 and payload["development_profile"] == "defence" and payload["rank_country"] is True
        assert payload["status"] == "not_enforced"
        assert call(server, "GET", "/api/license/status", cookie=cookie, proof=False)[0] == 403
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _signed_in_cookie(server):
    call(server, "POST", "/api/auth/signup", body={"username": "owner", "display_name": "Owner", "password": PASSWORD})
    _, _, headers = call(server, "POST", "/api/auth/login", body={"username": "owner", "password": PASSWORD})
    return headers["Set-Cookie"].split(";", 1)[0]


def test_shutdown_waits_for_admitted_work_and_reports_progress(desktop):
    """#236 W2 'Finishing…': new work is refused, admitted work finishes, the host is told how much remains."""
    entered, release = threading.Event(), threading.Event()

    def busy():
        with desktop.operation_gate.shared():  # stands in for a backup, checkpoint or upload in progress
            entered.set()
            release.wait(5)

    worker = threading.Thread(target=busy, daemon=True)
    worker.start()
    assert entered.wait(5)
    records = []
    threading.Timer(1.0, release.set).start()
    waited = desktop_service.wait_for_durable_idle(desktop, records.append, interval=0.2)
    assert waited >= 0.9
    assert records and all(record["status"] == "draining" and record["active"] == 1 for record in records)
    assert desktop.operation_gate.active_count() == 0
    with pytest.raises(Exception):
        with desktop.operation_gate.shared():
            pass  # admission stays closed after the drain


def test_a_stalled_request_cannot_hold_shutdown_open(desktop, monkeypatch):
    """A client that sends headers and then nothing is dropped after the idle limit."""
    import socket

    monkeypatch.setattr(desktop_service.DesktopRequestHandler, "timeout", 0.5)
    cookie = _signed_in_cookie(desktop)
    stalled = socket.create_connection(("127.0.0.1", desktop.server_port), timeout=5)
    try:
        authority = f"127.0.0.1:{desktop.server_port}"
        stalled.sendall((
            f"POST /api/drafts HTTP/1.1\r\nHost: {authority}\r\n{desktop_service.PROOF_HEADER}: {desktop.desktop_proof}\r\n"
            f"X-SentriFace-Session: {desktop.session_token}\r\nCookie: {cookie}\r\nContent-Type: application/json\r\n"
            "Content-Length: 4096\r\n\r\n{"
        ).encode())
        deadline = threading.Event()
        for _ in range(50):
            if desktop.operation_gate.active_count():
                break
            deadline.wait(0.05)
        records = []
        assert desktop_service.wait_for_durable_idle(desktop, records.append, interval=0.2) < 5
        assert desktop.operation_gate.active_count() == 0
    finally:
        stalled.close()


def test_an_external_stop_is_announced_before_the_drain():
    with tempfile.TemporaryDirectory() as temp:
        server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
        try:
            stream = io.StringIO()
            pipe = desktop_service.StatusPipe(stream)
            serving = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
            serving.start()
            desktop_service.request_stop(server, pipe, "requested")
            serving.join(5)
            assert not serving.is_alive()
            assert json.loads(stream.getvalue()) == {"protocol": 1, "status": "stopping", "reason": "requested"}
        finally:
            server.server_close()


@pytest.mark.parametrize("arguments", [
    ["--runtime", "dev"],
    ["--runtime", "onnx", "--allow-unpackaged-source-onnx"],
    ["--runtime", "onnx", "--development-profile", "defence"],
])
def test_an_installed_backend_refuses_every_development_switch(tmp_path, monkeypatch, capsys, arguments):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    monkeypatch.setattr(desktop_service, "packaged", lambda: True)
    monkeypatch.setattr(desktop_service.policy, "edition", lambda: "edge")
    opened = []
    monkeypatch.setattr(desktop_service, "load_or_create_master_key", lambda *a: opened.append(a))
    assert desktop_service.main(["--data-dir", str(tmp_path / "library"), *arguments]) == 2
    assert json.loads(capsys.readouterr().out)["reason"] == "runtime"
    assert opened == [] and not (tmp_path / "library").exists()


def test_an_installed_backend_fails_closed_without_the_desktop_build_or_its_host_rule(tmp_path, monkeypatch, capsys):
    from sentriface import build_shell

    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    monkeypatch.setattr(desktop_service, "packaged", lambda: True)
    opened = []
    monkeypatch.setattr(desktop_service, "load_or_create_master_key", lambda *a: opened.append(a))
    import sys

    captured_stdout = sys.stdout
    # A browser build's backend cannot serve the desktop host.
    assert desktop_service.main(["--data-dir", str(tmp_path / "library"), "--runtime", "onnx"]) == 2
    assert json.loads(capsys.readouterr().out)["reason"] == "protection"
    sys.stdout = captured_stdout  # main() points stdout at stderr for the rest of the process
    # A desktop build without a verified host firewall rule refuses too.
    monkeypatch.setattr(build_shell, "BUILD_SHELL", "desktop")
    checked = []

    def refuse(executable, rule):
        checked.append((executable.name, rule))
        raise RuntimeError("rule missing")

    monkeypatch.setattr(desktop_service.sys, "platform", "win32")
    monkeypatch.setattr(desktop_service, "require_os_network_policy", refuse)
    assert desktop_service.main(["--data-dir", str(tmp_path / "library"), "--runtime", "onnx"]) == 2
    assert json.loads(capsys.readouterr().out)["reason"] == "protection"
    assert checked == [("SentriFaceEdgeDesktop.exe", build_shell.DESKTOP_HOST_RULE)]
    assert opened == []
    sys.stdout = captured_stdout
    # With the host rule in place, a missing backend rule is the same protection failure.
    from sentriface.os_network_policy import OsNetworkPolicyError

    monkeypatch.setattr(desktop_service, "require_os_network_policy", lambda executable, rule: None)

    def backend_rule_missing(*args, **kwargs):
        raise OsNetworkPolicyError("Active firewall rule SentriFaceEdgeDesktop-BlockOutbound-Backend was not found")

    monkeypatch.setattr(desktop_service, "_startup_network_policy", backend_rule_missing)
    assert desktop_service.main(["--data-dir", str(tmp_path / "library"), "--runtime", "onnx"]) == 2
    assert json.loads(capsys.readouterr().out)["reason"] == "protection"
    assert opened == []


def test_rule_names_follow_the_build_shell(monkeypatch):
    from sentriface import build_shell

    assert build_shell.backend_rule_name() == "SentriFaceEdge-BlockOutbound"
    monkeypatch.setattr(build_shell, "BUILD_SHELL", "desktop")
    assert build_shell.backend_rule_name() == "SentriFaceEdgeDesktop-BlockOutbound-Backend"
    for name in (build_shell.BROWSER_RULE, build_shell.DESKTOP_BACKEND_RULE, build_shell.DESKTOP_HOST_RULE):
        assert build_shell.RULE_NAME_PATTERN.fullmatch(name)


def test_the_compiled_entry_dispatches_only_an_explicit_first_argument(monkeypatch):
    from sentriface import desktop_entry

    seen = []
    monkeypatch.setattr("sentriface.desktop_service.main", lambda argv: seen.append(("desktop", argv)) or 0)
    monkeypatch.setattr("sentriface.api_server.main", lambda: seen.append(("browser", None)) or 0)
    monkeypatch.setattr("sys.argv", ["SentriFaceEdge.exe", "--desktop-service", "--data-dir", "x"])
    assert desktop_entry.main() == 0
    monkeypatch.setattr("sys.argv", ["SentriFaceEdge.exe", "--request-shutdown", "--desktop-service"])
    assert desktop_entry.main() == 0
    assert seen == [("desktop", ["--desktop-service", "--data-dir", "x"]), ("browser", None)]


def test_a_desktop_build_never_serves_the_browser_interface(monkeypatch, capsys):
    from sentriface import build_shell, desktop_entry

    seen, shown = [], []
    monkeypatch.setattr(build_shell, "BUILD_SHELL", build_shell.DESKTOP)
    monkeypatch.setattr("sentriface.api_server.main", lambda: seen.append("browser") or 0)
    monkeypatch.setattr("sentriface.api_server._show_packaged_startup_error", shown.append)
    for argv in ([], ["--port", "8765"], ["--runtime", "dev"], ["--desktop-servicex"]):
        assert desktop_entry.main(argv) == 2
    assert seen == [] and shown == [desktop_entry.REFUSED_MESSAGE] * 4
    # The installer's stop helper, the build self-test and --version keep working.
    for argv in (["--request-shutdown"], ["--release-self-test", "--self-test-report", "r"], ["--version"]):
        assert desktop_entry.main(argv) == 0
    assert seen == ["browser"] * 3


def test_after_a_protection_loss_nothing_is_served_even_on_an_open_connection(desktop):
    connection = http.client.HTTPConnection("127.0.0.1", desktop.server_port, timeout=10)
    try:
        def get(path):
            connection.putrequest("GET", path, skip_host=True, skip_accept_encoding=True)
            connection.putheader("Host", f"127.0.0.1:{desktop.server_port}")
            connection.putheader(desktop_service.PROOF_HEADER, desktop.desktop_proof)
            connection.putheader("X-SentriFace-Session", desktop.session_token)
            connection.endheaders()
            response = connection.getresponse()
            response.read()
            return response.status

        assert get("/api/health") == 200
        desktop.network_policy_violation = True  # the keep-alive socket stays open
        assert get("/api/auth/status") == 503
    finally:
        connection.close()
    # A new connection is refused before any routing: a 503, or on Windows often a reset,
    # because the server closes without reading the request.
    try:
        status = call(desktop, "GET", "/api/health")[0]
    except (ConnectionError, http.client.HTTPException):
        status = None
    assert status in (503, None)


def test_compiled_sources_carry_no_private_distribution_reference():
    """Nuitka keeps docstrings, and installed inspection refuses these names in the binary."""
    import importlib.util
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("release_payload", root / "scripts" / "release_payload.py")
    payload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(payload)
    hits = [(str(path.relative_to(root)), token.decode()) for path in (root / "src" / "sentriface").rglob("*.py")
            for token in payload.PRIVATE_REFERENCES
            if token in path.read_bytes().lower().replace(b"\\", b"/")]
    assert hits == []
