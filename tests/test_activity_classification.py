"""#237: automatic requests must not keep an unattended session open."""
from __future__ import annotations

import http.client
import json
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from sentriface import auth as auth_module
from sentriface.api_server import create_server, operator_activity
from sentriface.auth import ROLE_CAPABILITIES

PASSWORD = "synthetic owner password"
ROLE_PASSWORD = "synthetic role password"
WINDOW = "activity-window-1234"
BACKGROUND = {"X-SentriFace-Activity": "background"}


@pytest.fixture
def server():
    with tempfile.TemporaryDirectory() as temp:
        instance = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
        thread = threading.Thread(target=instance.serve_forever, daemon=True)
        thread.start()
        try:
            yield instance
        finally:
            instance.shutdown()
            instance.server_close()
            thread.join(timeout=5)


def request(server, method, path, payload=None, *, cookie="", headers=None):
    body = json.dumps(payload).encode() if payload is not None else None
    sent = {"X-SentriFace-Session": server.session_token, "X-SentriFace-Window": WINDOW, **(headers or {})}
    if body is not None:
        sent["Content-Type"] = "application/json"
    if cookie:
        sent["Cookie"] = cookie
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=20)
    try:
        connection.request(method, path, body=body, headers=sent)
        response = connection.getresponse()
        return response.status, json.loads(response.read() or b"{}"), dict(response.getheaders())
    finally:
        connection.close()


def login(server, username, password):
    status, payload, headers = request(server, "POST", "/api/auth/login", {"username": username, "password": password})
    assert status == 200, payload
    return headers["Set-Cookie"].split(";", 1)[0]


def only_session(server):
    sessions = list(server.auth._sessions.values())
    assert len(sessions) == 1
    return sessions[0]


# Every request a signed-in window repeats without operator input.
AUTOMATIC = [
    ("GET", "/api/auth/status", None, None),
    ("POST", "/api/auth/window", {"action": "heartbeat"}, None),
    ("GET", "/api/backups", None, None),
    ("GET", "/api/queue-progress?job_id=synthetic-job", None, None),
    ("GET", "/api/license/status", None, None),
    # A declared timer read on an otherwise ordinary endpoint.
    ("GET", "/api/profile", None, BACKGROUND),
]


def test_classifier_withholds_activity_only_for_automatic_requests():
    assert operator_activity("GET", "/api/profile") is True
    assert operator_activity("POST", "/api/backups") is True  # creating a copy is a decision
    assert operator_activity("GET", "/api/backups") is False
    assert operator_activity("GET", "/api/queue-progress") is False
    assert operator_activity("GET", "/api/license/status") is False
    assert operator_activity("POST", "/api/auth/window") is False
    assert operator_activity("GET", "/api/people", "background") is False
    assert operator_activity("GET", "/api/people", " Background ") is False
    assert operator_activity("GET", "/api/people", "operator") is True


def test_automatic_requests_leave_the_idle_clock_unchanged_for_every_role(server):
    admin, _ = server.auth.signup_initial("owner", "Owner", PASSWORD)
    for role in sorted(ROLE_CAPABILITIES):
        username = f"synthetic-{role}"
        user = server.auth.create_user(admin, username, role.title(), ROLE_PASSWORD, [role])
        with server.auth._connect() as connection:
            connection.execute("UPDATE app_users SET must_change_password = 0 WHERE user_id = ?", (user["user_id"],))
        cookie = login(server, username, ROLE_PASSWORD)
        session = only_session(server)
        earlier = datetime.now(timezone.utc) - timedelta(minutes=29)
        session.last_seen_at = earlier
        for method, path, payload, headers in AUTOMATIC:
            status, body, _ = request(server, method, path, payload, cookie=cookie, headers=headers)
            # Roles without backup or queue capability are refused, and still not refreshed.
            assert status in {200, 403, 404, 428}, (role, path, status, body)
            assert session.last_seen_at == earlier, (role, method, path)
        # Ordinary operator work still counts.
        assert request(server, "GET", "/api/profile", cookie=cookie)[0] == 200
        assert session.last_seen_at > earlier, role


def test_polling_cannot_prevent_expiry_and_a_new_sign_in_relocks_cleanly(server):
    server.auth.signup_initial("owner", "Owner", PASSWORD)
    cookie = login(server, "owner", PASSWORD)
    session = only_session(server)
    session.last_seen_at = datetime.now(timezone.utc) - timedelta(minutes=29)
    for method, path, payload, headers in AUTOMATIC:
        request(server, method, path, payload, cookie=cookie, headers=headers)
    # Two further minutes pass with only automatic traffic.
    session.last_seen_at -= timedelta(minutes=2)
    status, payload, _ = request(server, "GET", "/api/profile", cookie=cookie, headers=BACKGROUND)
    assert status == 401
    assert payload["session_ended"]["reason"] == "idle_timeout"
    # A declared request cannot revive the ended session.
    assert request(server, "GET", "/api/profile", cookie=cookie)[0] == 401
    status, auth_status, _ = request(server, "GET", "/api/auth/status", cookie=cookie)
    assert status == 200 and auth_status["authenticated"] is False
    assert auth_status["session_ended"]["reason"] == "idle_timeout"
    # Unlocking issues a fresh session. The old cookie stays rejected.
    fresh = login(server, "owner", PASSWORD)
    assert request(server, "GET", "/api/profile", cookie=fresh)[0] == 200
    assert request(server, "GET", "/api/profile", cookie=cookie)[0] == 401


def test_genuine_elapsed_time_expiry_with_background_polling(server, monkeypatch):
    """Real clock, shortened idle limit. Polls continue past the limit, then expire."""
    monkeypatch.setattr(auth_module, "SESSION_IDLE_MINUTES", 0.04)  # 2.4 seconds
    server.auth.signup_initial("owner", "Owner", PASSWORD)
    active = login(server, "owner", PASSWORD)
    deadline = time.monotonic() + 3.2
    while time.monotonic() < deadline:
        # Genuine work every 0.4 s keeps the session open past the limit.
        assert request(server, "GET", "/api/profile", cookie=active)[0] == 200
        time.sleep(0.4)
    deadline = time.monotonic() + 3.2
    while time.monotonic() < deadline:
        for method, path, payload, headers in AUTOMATIC[:4]:
            request(server, method, path, payload, cookie=active, headers=headers)
        time.sleep(0.4)
    status, payload, _ = request(server, "GET", "/api/profile", cookie=active)
    assert status == 401
    assert payload["session_ended"]["reason"] == "idle_timeout"
