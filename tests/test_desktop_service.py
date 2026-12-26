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
