"""Simulated Civilian and Defence profiles for unpackaged source development (#242).

These tests use the synthetic runtime, disposable data roots and the in-memory
test key vault. ONNX coverage is startup wiring only, never real inference.
"""
from __future__ import annotations

import http.client
import json
import sys
import threading
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import sentriface.api_server as api_server
import sentriface.development_profile as development_profile
from sentriface import recognition_policy
from sentriface.api_server import create_server
from sentriface.auth import AUTH_COOKIE_NAME
from sentriface.development_profile import DevelopmentProfileRefused, require_eligible
from sentriface.licensing.authority import MemoryLicenseStore

from api_auth_helpers import clear_required_password
from test_p14_licensing import _authority, _claims, _token

OWNER = ("profile-owner", "synthetic owner password")
COMMON = {
    "importance": "Regular", "seen_date": "2026-08-16", "seen_time": "10:00",
    "place_seen": "Fictional Hall", "event_occasion": "Fictional profile check",
}


def _request(server, method, path, payload=None, *, cookie=""):
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"X-SentriFace-Session": server.session_token}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if cookie:
        headers["Cookie"] = cookie
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=20)
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


@contextmanager
def _running(data_dir: Path, profile: str | None, *, runtime: str = "dev"):
    server = create_server(port=0, data_dir=data_dir, runtime=runtime, development_profile=profile)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=10)


def _owner_cookie(server) -> str:
    if server.auth.setup_required():
        status, _ = _request(server, "POST", "/api/auth/signup", {"username": OWNER[0], "password": OWNER[1]})
        assert status == 201
    return f"{AUTH_COOKIE_NAME}={server.auth.login(*OWNER)[1]}"


def _caller(server):
    cookie = _owner_cookie(server)
    return lambda method, path, payload=None: _request(server, method, path, payload, cookie=cookie)


def _create(call, name, **fields):
    return call("POST", "/api/person-create", {**COMMON, "name": name, "operation_id": str(uuid4()), **fields})


# 1, 5 · Omitting the option keeps the established unenforced source behaviour.
def test_omitted_profile_keeps_existing_unenforced_behaviour(tmp_path):
    with _running(tmp_path / "data", None) as server:
        assert server.development_profile is None
        call = _caller(server)
        status, license_status = call("GET", "/api/license/status")
        assert status == 200
        assert license_status["status"] == "not_enforced"
        assert license_status["rank_country"] is True
        assert "development_profile" not in license_status
        # Existing source behaviour: fields stay available, and a missing field is a generic 400.
        assert _create(call, "Fictional Default")[0] == 400
        status, created = _create(call, "Fictional Default Ranked", rank="Courier", country="India")
        assert status == 200
        person = call("GET", f"/api/person?person_id={created['person']['person_id']}")[1]["person"]
        assert person["metadata"]["rank"] == "Courier"
        assert call("GET", "/api/find?q=Courier")[1]["people"][0]["person_id"] == created["person"]["person_id"]
        startup = [event for event in server.events if event["event"] == "startup"]
        assert startup and "development_profile" not in startup[0]


# 2, 16 · Defence applies the verified Defence rules, including required fields.
def test_defence_profile_applies_verified_defence_rules(tmp_path):
    with _running(tmp_path / "data", "defence") as server:
        call = _caller(server)
        license_status = call("GET", "/api/license/status")[1]
        assert license_status["development_profile"] == "defence"
        assert license_status["rank_country"] is True
        assert license_status["status"] == "not_enforced"
        assert license_status["licensed"] is False and license_status["license"] is None
        status, refused = _create(call, "Fictional Missing Fields")
        assert status == 422 and refused["reason"] == "rank_country_required"
        status, created = _create(call, "Fictional Defence", rank="Courier", country="India")
        assert status == 200
        identifier = created["person"]["person_id"]
        assert call("GET", f"/api/person?person_id={identifier}")[1]["person"]["metadata"]["country"] == "India"
        assert call("GET", "/api/find?q=Courier")[1]["people"][0]["person_id"] == identifier
        assert "country" in call("GET", "/api/persons")[1]["sort_orders"]["active"]
        assert call("GET", "/api/world-graph?version=2&rank=Courier")[0] == 200
        assert [event for event in server.events if event["event"] == "startup"][0]["development_profile"] == "defence"


# 3, 15 · Civilian reuses the existing backend policy, not frontend hiding.
def test_civilian_profile_applies_verified_civilian_rules(tmp_path):
    data = tmp_path / "data"
    with _running(data, "defence") as server:
        call = _caller(server)
        status, created = _create(call, "Fictional Retained", rank="UniqueRank", country="UniqueCountry")
        assert status == 200
        retained = created["person"]["person_id"]
        status, source = _create(call, "Fictional Merge Source", rank="MergeRank", country="India")
        assert status == 200
        source_id = source["person"]["person_id"]
    with _running(data, "civilian") as server:
        call = _caller(server)
        license_status = call("GET", "/api/license/status")[1]
        assert license_status["development_profile"] == "civilian"
        assert license_status["rank_country"] is False
        assert license_status["status"] == "not_enforced" and license_status["license"] is None

        people = call("GET", "/api/persons")
        assert people[0] == 200
        assert "UniqueRank" not in json.dumps(people[1]) and "UniqueCountry" not in json.dumps(people[1])
        assert "country" not in people[1]["sort_orders"]["active"]
        detail = call("GET", f"/api/person?person_id={retained}")[1]
        assert "UniqueRank" not in json.dumps(detail) and "UniqueCountry" not in json.dumps(detail)
        assert call("GET", "/api/find?q=UniqueRank")[1]["people"] == []
        assert call("GET", "/api/find?q=Retained")[1]["people"][0]["person_id"] == retained
        assert call("GET", "/api/world-graph?version=2&country=UniqueCountry")[0] == 422
        assert call("GET", "/api/world-graph?version=2")[0] == 200

        for fields in ({"rank": "Courier"}, {"country": ""}, {"rank": None}):
            status, refused = _create(call, "Fictional Direct Submission", **fields)
            assert status == 422 and refused["reason"] == "rank_country_unavailable"
        status, refused = call("POST", "/api/person-update", {
            "person_id": retained, "name": "Fictional Retained", "country": "Elsewhere", "operation_id": str(uuid4()),
        })
        assert status == 422 and refused["reason"] == "rank_country_unavailable"
        assert call("POST", "/api/form-draft/open", {"form": "queue", "operation": "decision", "boxes": {}})[0] == 403

        status, civilian = _create(call, "Fictional Civilian")
        assert status == 200
        civilian_id = civilian["person"]["person_id"]
        assert "rank" not in server.engine.get_person(civilian_id).metadata
        status, renamed = call("POST", "/api/person-update", {
            "person_id": retained, "name": "Fictional Renamed", "importance": "Regular", "operation_id": str(uuid4()),
        })
        assert status == 200 and "previous_rank" not in renamed["change"]
        merge = {"source_person_id": source_id, "target_person_id": civilian_id}
        status, preview = call("POST", "/api/person-merge-preview", merge)
        assert status == 200 and "MergeRank" not in json.dumps(preview)
        assert call("POST", "/api/person-merge", {**merge, "operation_id": str(uuid4())})[0] == 200
        # Stored values survive Civilian edits in the authoritative record.
        assert server.engine.get_person(retained).metadata["rank"] == "UniqueRank"
        assert server.engine.store.get_person(source_id, include_archived=True).metadata["rank"] == "MergeRank"
        assert "rank" not in server.engine.get_person(civilian_id).metadata
        startup = [event for event in server.events if event["event"] == "startup"][0]
        assert startup["development_profile"] == "civilian"
        assert "UniqueRank" not in json.dumps(call("GET", "/api/events")[1])


# 17, 19 · Defence → Civilian → Defence on one disposable library, across restarts.
def test_switching_profiles_across_restarts_preserves_rank_and_country(tmp_path):
    data = tmp_path / "data"
    with _running(data, "defence") as server:
        call = _caller(server)
        identifier = _create(call, "Fictional Traveller", rank="Navigator", country="India")[1]["person"]["person_id"]
    with _running(data, "civilian") as server:
        call = _caller(server)
        assert "Navigator" not in json.dumps(call("GET", f"/api/person?person_id={identifier}")[1])
        assert call("POST", "/api/person-update", {
            "person_id": identifier, "name": "Fictional Traveller Renamed", "importance": "Regular",
            "operation_id": str(uuid4()),
        })[0] == 200
    with _running(data, "defence") as server:
        call = _caller(server)
        person = call("GET", f"/api/person?person_id={identifier}")[1]["person"]
        assert person["name"] == "Fictional Traveller Renamed"
        assert person["metadata"]["rank"] == "Navigator" and person["metadata"]["country"] == "India"
        assert call("GET", "/api/find?q=Navigator")[1]["people"][0]["person_id"] == identifier
    # The selection is not persisted: a plain restart returns to the default behaviour.
    with _running(data, None) as server:
        call = _caller(server)
        status = call("GET", "/api/license/status")[1]
        assert "development_profile" not in status and status["rank_country"] is True
        assert call("GET", f"/api/person?person_id={identifier}")[1]["person"]["metadata"]["rank"] == "Navigator"


# 18 · Authentication and role permissions are independent of the profile.
@pytest.mark.parametrize("profile", ["civilian", "defence"])
def test_roles_and_authentication_are_unchanged(tmp_path, profile):
    with _running(tmp_path / "data", profile) as server:
        cookie = _owner_cookie(server)
        assert _request(server, "GET", "/api/persons")[0] == 401
        assert _request(server, "GET", "/api/license/status")[0] == 401
        admin = server.auth.authenticate(cookie.split("=", 1)[1])
        viewer = server.auth.create_user(admin, "profile-viewer", "Viewer", "synthetic viewer password", ["viewer"])
        clear_required_password(server, viewer["user_id"])
        viewer_cookie = f"{AUTH_COOKIE_NAME}={server.auth.login('profile-viewer', 'synthetic viewer password')[1]}"
        fields = {"rank": "Courier", "country": "India"} if profile == "defence" else {}
        status, _ = _request(server, "POST", "/api/person-create", {
            **COMMON, "name": "Fictional Refused", "operation_id": str(uuid4()), **fields,
        }, cookie=viewer_cookie)
        assert status == 403
        assert _request(server, "GET", "/api/license/status", cookie=viewer_cookie)[1]["development_profile"] == profile
        assert _request(server, "GET", "/api/users", cookie=viewer_cookie)[0] == 403


# 4 · Invalid values are refused before any data is created.
@pytest.mark.parametrize("value", ["defense", "Civilian", "", "commercial", "edge"])
def test_invalid_profile_is_refused_without_creating_data(tmp_path, value):
    with pytest.raises(DevelopmentProfileRefused, match="civilian or defence"):
        require_eligible(value, license_enforced=False)
    with pytest.raises(ValueError):
        create_server(port=0, data_dir=tmp_path / "data", runtime="dev", development_profile=value)
    assert not (tmp_path / "data").exists()


def test_main_rejects_invalid_profile_values(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["sentriface-ui", "--runtime", "dev", "--data-dir", str(tmp_path / "d"),
                                      "--development-profile", "defense"])
    with pytest.raises(SystemExit) as stopped:
        api_server.main()
    assert stopped.value.code == 2
    assert "invalid choice" in capsys.readouterr().err
    assert not (tmp_path / "d").exists()


# 11 · Packaged or compiled builds refuse the option.
@pytest.mark.parametrize("packaged", ["edge-build", "flex-build", "frozen", "compiled", "no-checkout"])
def test_packaged_runtime_refuses_profile(tmp_path, monkeypatch, packaged):
    root = Path(__file__).resolve().parents[1]
    if packaged == "edge-build":
        monkeypatch.setattr(recognition_policy, "BUILD_EDITION", "edge")
    elif packaged == "flex-build":
        monkeypatch.setattr(recognition_policy, "BUILD_EDITION", recognition_policy.FLEX)
    elif packaged == "frozen":
        monkeypatch.setattr(sys, "frozen", True, raising=False)
    elif packaged == "compiled":
        monkeypatch.setitem(development_profile.__dict__, "__compiled__", object())
    else:
        root = tmp_path / "installed-package"
        root.mkdir()
    with pytest.raises(DevelopmentProfileRefused, match="unpackaged Git checkout"):
        require_eligible("civilian", license_enforced=False, source_root=root)
    if packaged != "no-checkout":
        with pytest.raises(DevelopmentProfileRefused, match="unpackaged Git checkout"):
            create_server(port=0, data_dir=tmp_path / "data", runtime="dev", development_profile="defence")
        assert not (tmp_path / "data").exists()


def test_main_refuses_packaged_or_enforced_runtime_before_opening_data(tmp_path, monkeypatch, capsys):
    opened = []
    monkeypatch.setattr(api_server, "load_or_create_master_key", lambda *args, **kwargs: opened.append(args))
    monkeypatch.setattr(api_server, "packaged_windows_license_enforced", lambda: True)
    monkeypatch.setattr(sys, "argv", ["sentriface-ui", "--data-dir", str(tmp_path / "d"), "--development-profile", "civilian"])
    with pytest.raises(SystemExit) as stopped:
        api_server.main()
    assert stopped.value.code == 2
    assert "licensing is enforced" in capsys.readouterr().err
    assert opened == [] and not (tmp_path / "d").exists()

    monkeypatch.setattr(api_server, "packaged_windows_license_enforced", lambda: False)
    monkeypatch.setattr(recognition_policy, "BUILD_EDITION", "edge")
    with pytest.raises(SystemExit) as stopped:
        api_server.main()
    assert stopped.value.code == 2
    assert opened == [] and not (tmp_path / "d").exists()


# 12 · An enforced licence authority refuses the option at construction.
def test_licensing_enforced_runtime_refuses_profile(tmp_path, monkeypatch):
    with pytest.raises(DevelopmentProfileRefused, match="licensing is enforced"):
        require_eligible("defence", license_enforced=True)
    monkeypatch.setattr(api_server, "packaged_windows_license_enforced", lambda: True)
    with pytest.raises(DevelopmentProfileRefused, match="licensing is enforced"):
        create_server(port=0, data_dir=tmp_path / "data", runtime="dev", development_profile="civilian")
    assert not (tmp_path / "data").exists()


def test_server_constructor_refuses_profile_with_enforced_authority(tmp_path):
    with _running(tmp_path / "data", None) as running:
        engine, config, hardware = running.engine, running.config, running.hardware_profile
    enforced = _authority(Ed25519PrivateKey.generate())
    assert enforced.enforced
    with pytest.raises(DevelopmentProfileRefused, match="licensing is enforced"):
        api_server.SentriFaceApiServer(
            ("127.0.0.1", 0), engine=engine, config=config, hardware_profile=hardware, runtime="dev",
            license_authority=enforced, development_profile="defence",
        )


# 13, 14 · A verified licence always decides, and stored licence state is untouched.
@pytest.mark.parametrize(("simulated", "signed"), [("civilian", "defence"), ("defence", "civilian")])
def test_signed_commercial_profile_takes_precedence(tmp_path, simulated, signed):
    signer = Ed25519PrivateKey.generate()
    with _running(tmp_path / "data", simulated) as server:
        call = _caller(server)
        if simulated == "defence":
            _create(call, "Fictional Precedence", rank="Courier", country="India")
        token = _token(signer, _claims(profile=signed))
        server.license = _authority(signer, store=MemoryLicenseStore(token))
        status = call("GET", "/api/license/status")[1]
        assert status["licensed"] is True and status["license"]["profile"] == signed
        assert status["rank_country"] is (signed == "defence")
        assert "development_profile" not in status
        people = json.dumps(call("GET", "/api/persons")[1])
        if signed == "civilian":
            assert "Courier" not in people
            assert _create(call, "Fictional Signed", rank="Courier")[1]["reason"] == "rank_country_unavailable"
        else:
            assert _create(call, "Fictional Signed")[1]["reason"] == "rank_country_required"
        assert server.license.store.token == token


def test_activation_is_refused_while_a_profile_is_simulated(tmp_path):
    signer = Ed25519PrivateKey.generate()
    existing = _token(signer, _claims(profile="defence"))
    with _running(tmp_path / "data", "civilian") as server:
        store = MemoryLicenseStore(existing)
        saved = []
        store.save = lambda token: saved.append(token)
        server.license = _authority(signer, store=store)
        server.license.enforced = False
        call = _caller(server)
        status, refused = call("POST", "/api/license/activate", {"token": _token(signer, _claims(profile="civilian"))})
        assert status == 409
        assert refused["code"] == "development_profile_active"
        assert refused["development_profile"] == "civilian" and refused["licensed"] is False
        assert saved == [] and store.token == existing
        # The licence authority itself is unchanged and still reports not_enforced.
        assert server.license.status().status.value == "not_enforced"


# 6, 7, 8 · ONNX startup and launcher arguments reach the server unchanged.
@pytest.mark.parametrize("runtime", ["dev", "onnx"])
def test_main_forwards_profile_port_and_data_root(tmp_path, monkeypatch, capsys, runtime):
    captured = {}

    def capture(**kwargs):
        captured.update(kwargs)
        raise ValueError("captured for test")

    monkeypatch.setattr(api_server, "create_server", capture)
    monkeypatch.setattr(api_server, "_startup_network_policy", lambda *args, **kwargs: None)
    monkeypatch.setattr(api_server, "load_or_create_master_key", lambda *args, **kwargs: b"k" * 32)
    monkeypatch.setattr(api_server, "load_linux_source_master_key", lambda *args, **kwargs: b"k" * 32)
    import sentriface.logging_config as logging_config
    monkeypatch.setattr(logging_config, "setup_logging", lambda **kwargs: None)
    custom = tmp_path / "custom development root"
    arguments = ["sentriface-ui", "--runtime", runtime, "--data-dir", str(custom), "--port", "8790",
                 "--development-profile", "civilian"]
    if runtime == "onnx":
        arguments.insert(3, "--allow-unpackaged-source-onnx")
    monkeypatch.setattr(sys, "argv", arguments)
    assert api_server.main() == 2
    assert captured["development_profile"] == "civilian"
    assert captured["runtime"] == runtime and captured["port"] == 8790
    assert Path(captured["data_dir"]) == custom
    assert captured["source_runtime_admitted"] is (runtime == "onnx")


def test_onnx_runtime_without_models_reports_the_simulated_profile(tmp_path):
    # Wiring only: no models are installed, so the server starts in model setup.
    with _running(tmp_path / "data", "civilian", runtime="onnx") as server:
        assert server.runtime == "onnx" and not server.model_ready
        call = _caller(server)
        status = call("GET", "/api/license/status")[1]
        assert status["development_profile"] == "civilian" and status["rank_country"] is False
        assert call("GET", "/api/persons")[0] == 428
