from __future__ import annotations

import errno
import http.client
import json
import socket
import threading
from contextlib import closing, contextmanager

import pytest

from sentriface import offline_guard
from sentriface.api_server import create_server
from tests.api_auth_helpers import bootstrap_admin_cookie


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost"])
def test_ephemeral_loopback_listener_needs_no_hostname_lookup(tmp_path, monkeypatch, host):
    def unexpected_lookup(*args, **kwargs):
        raise AssertionError("Listener creation attempted hostname resolution")

    monkeypatch.setattr(socket, "getfqdn", unexpected_lookup)
    monkeypatch.setattr(offline_guard, "_original_gethostbyaddr", unexpected_lookup)
    with create_server(host=host, port=0, data_dir=tmp_path, runtime="dev") as server:
        bound_host, bound_port = server.socket.getsockname()
        assert bound_host == server.server_name == "127.0.0.1"
        assert bound_port == server.server_port != 0
        assert server.server_address == (bound_host, bound_port)
        with socket.create_connection(server.server_address, timeout=5):
            pass


@pytest.mark.parametrize("host", ["0.0.0.0", "192.0.2.1", "::1", "example.invalid"])
def test_bind_rejects_hosts_outside_ipv4_loopback(tmp_path, host):
    with pytest.raises(ValueError, match="loopback"), create_server(
        host=host, port=0, data_dir=tmp_path, runtime="dev"
    ):
        pytest.fail("Listener accepted an invalid bind host")


def test_occupied_port_fails_and_releases_instance_lock(tmp_path):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as blocker:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        blocker.bind(("127.0.0.1", 0))
        blocker.listen()
        port = blocker.getsockname()[1]
        with pytest.raises(OSError) as failure, create_server(
            port=port, data_dir=tmp_path, runtime="dev"
        ):
            pytest.fail("Listener started on an occupied port")
        assert failure.value.errno == errno.EADDRINUSE or getattr(
            failure.value, "winerror", None
        ) in {10013, 10048}  # Winsock may report access denied for an exclusive bind.

    with create_server(port=port, data_dir=tmp_path, runtime="dev") as server:
        assert server.socket.getsockname()[1] == port


@contextmanager
def _running_server(data_dir):
    with create_server(port=0, data_dir=data_dir, runtime="dev") as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with closing(http.client.HTTPConnection(*server.server_address, timeout=5)) as client:
                yield server, client
        finally:
            server.graceful_shutdown()
            thread.join(timeout=5)
            assert not thread.is_alive()


def _get(client, path, **headers):
    client.request("GET", path, headers=headers)
    response = client.getresponse()
    return response.status, response.read()


def test_ui_and_auth_ready_before_and_after_restart(tmp_path):
    with _running_server(tmp_path) as (server, client):
        status, body = _get(client, "/")
        assert status == 200
        assert b"<!doctype html>" in body.lower()
        assert server.session_token.encode() in body
        assert _get(client, "/", Host="example.invalid")[0] == 403
        assert _get(client, "/api/auth/status")[0] == 401

        headers = {"X-SentriFace-Session": server.session_token}
        status, body = _get(client, "/api/auth/status", **headers)
        assert status == 200
        assert json.loads(body)["setup_required"] is True
        bootstrap_admin_cookie(server)

    with _running_server(tmp_path) as (server, client):
        status, body = _get(client, "/")
        assert status == 200
        assert server.session_token.encode() in body

        headers = {"X-SentriFace-Session": server.session_token}
        status, body = _get(client, "/api/auth/status", **headers)
        assert status == 200
        auth_status = json.loads(body)
        assert auth_status["setup_required"] is False
        assert auth_status["authenticated"] is False
        assert _get(client, "/api/profile", **headers)[0] == 401
