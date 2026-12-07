from __future__ import annotations

import http.client
import json
import threading
from unittest.mock import patch

import pytest

from api_auth_helpers import clear_required_password
from sentriface.api_server import create_server
from sentriface.auth import AUTH_COOKIE_NAME
from sentriface.folder_picker import FolderPickerUnavailable

PASSWORD = "safety copy test password"
ENDPOINT = "/api/recovery/select-folder"


@pytest.fixture
def picker_server(tmp_path):
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="dev")
    server.picker_test_owner, _ = server.auth.signup_initial("owner", "Owner", PASSWORD)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def request(server, token, *, window="picker-window", headers=None, payload=None, method="POST", path=ENDPOINT):
    sent_headers = {"X-SentriFace-Session": server.session_token, "Cookie": f"{AUTH_COOKIE_NAME}={token}", "Content-Type": "application/json"}
    if window:
        sent_headers["X-SentriFace-Window"] = window
    sent_headers.update(headers or {})
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=15)
    try:
        connection.request(method, path, json.dumps(payload or {}) if method == "POST" else None, sent_headers)
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


@pytest.mark.parametrize("roles", [("viewer",), ("operator",), ("custodian",), ("technician",), ("operator", "technician"), ("administrator",)])
def test_only_recovery_capability_can_browse_or_save(picker_server, roles):
    server = picker_server
    user = server.auth.create_user(server.picker_test_owner, "role-user", "Role User", PASSWORD, list(roles))
    clear_required_password(server, user["user_id"])
    _, token = server.auth.login("role-user", PASSWORD)
    with patch("sentriface.api_server.select_safety_copy_folder", return_value="/chosen folder") as picker:
        status, result = request(server, token)
        if "administrator" in roles:
            assert status == 200
            assert result == {"destination": "/chosen folder", "cancelled": False}
            picker.assert_called_once()
            assert not server.recovery.status()["configured"]
        else:
            assert status == 403
            assert result["required_capability"] == "recovery"
            picker.assert_not_called()
            assert request(server, token, path="/api/recovery/configure", payload={"destination": "/chosen folder"})[0] == 403


def test_origin_session_and_active_window_are_required(picker_server):
    server = picker_server
    _, token = server.auth.login("owner", PASSWORD)
    assert request(server, token, method="GET", path="/api/auth/status")[0] == 200
    with patch("sentriface.api_server.select_safety_copy_folder") as picker:
        assert request(server, "")[0] == 401
        assert request(server, token, headers={"Origin": "https://example.com"})[0] == 403
        assert request(server, token, headers={"X-SentriFace-Session": "stale"})[0] == 401
        assert request(server, token, window=None)[1]["code"] == "window_required"
        assert request(server, token, window="other-window")[0] == 409
        picker.assert_not_called()


def test_cancel_failure_and_busy_leave_configuration_unchanged(picker_server):
    server = picker_server
    _, token = server.auth.login("owner", PASSWORD)
    before = server.recovery.status()
    with patch("sentriface.api_server.select_safety_copy_folder", return_value=None):
        assert request(server, token) == (200, {"destination": None, "cancelled": True})
    with patch("sentriface.api_server.select_safety_copy_folder", side_effect=FolderPickerUnavailable("Type a folder location")):
        assert request(server, token)[1]["code"] == "folder_picker_unavailable"
    assert server.folder_picker_lock.acquire(blocking=False)
    try:
        with patch("sentriface.api_server.select_safety_copy_folder") as picker:
            assert request(server, token)[1]["code"] == "folder_picker_busy"
            picker.assert_not_called()
    finally:
        server.folder_picker_lock.release()
    assert server.recovery.status() == before


@pytest.mark.parametrize("invalidate", ["window", "release", "logout", "roles", "disable"])
def test_selection_cannot_outlive_window_or_authority(picker_server, invalidate):
    server = picker_server
    second_admin = server.auth.create_user(server.picker_test_owner, "second-owner", "Second", PASSWORD, ["administrator"])
    clear_required_password(server, second_admin["user_id"])
    user, token = server.auth.login("owner", PASSWORD)

    def select():
        # The dialog must not occupy the database operation gate.
        with server.operation_gate.exclusive():
            if invalidate == "window":
                server.auth.use_window(token, "replacement-window", claim=True)
            elif invalidate == "release":
                server.auth.release_window(token, "picker-window")
            elif invalidate == "logout":
                server.auth.logout(token)
            elif invalidate == "roles":
                server.auth.update_user(server.picker_test_owner, user.user_id, "Owner", ["viewer"], False)
            else:
                server.auth.update_user(server.picker_test_owner, user.user_id, "Owner", ["administrator"], True)
        return "/private selection"

    with patch("sentriface.api_server.select_safety_copy_folder", side_effect=select):
        status, result = request(server, token)
    assert status in {401, 403, 409}
    assert "destination" not in result
    assert server.folder_picker_lock.acquire(blocking=False)
    server.folder_picker_lock.release()
