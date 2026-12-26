"""#238: unfinished work survives restarts, stays encrypted and stays with its owner."""
from __future__ import annotations

import http.client
import json
import re
import tempfile
import threading
from datetime import timedelta
from pathlib import Path

import pytest

from sentriface import operator_drafts
from sentriface.api_server import create_server
from sentriface.errors import InputValidationError
from sentriface.operator_drafts import DRAFT_KEYS, OperatorDrafts

ROOT = Path(__file__).resolve().parents[1]
OWNER = "synthetic owner password"
OTHER = "synthetic second password"
CANARY = "SFE-DRAFT-CANARY-5d1b"
EVENT = {"placeSeen": CANARY, "eventNotes": "fictional note", "date": "2026-12-25"}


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


def request(server, method, path, payload=None, *, cookie=""):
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
        return response.status, json.loads(response.read() or b"{}"), dict(response.getheaders())
    finally:
        connection.close()


def login(server, username, password):
    status, payload, headers = request(server, "POST", "/api/auth/login", {"username": username, "password": password})
    assert status == 200, payload
    return headers["Set-Cookie"].split(";", 1)[0]


def accounts(server, *roles):
    admin, _ = server.auth.signup_initial("owner", "Owner", OWNER)
    for role in roles:
        user = server.auth.create_user(admin, f"synthetic-{role}", role.title(), OTHER, [role])
        with server.auth._connect() as connection:
            connection.execute("UPDATE app_users SET must_change_password = 0 WHERE user_id = ?", (user["user_id"],))
    return admin


def test_a_checkpoint_round_trips_and_is_encrypted_at_rest(server):
    accounts(server)
    cookie = login(server, "owner", OWNER)
    status, saved, _ = request(server, "POST", "/api/drafts", {"entries": {"sentriface.recognize.eventDraft": EVENT}}, cookie=cookie)
    assert status == 200 and saved["entries"] == 1
    status, read, _ = request(server, "GET", "/api/drafts", cookie=cookie)
    assert status == 200 and read["entries"] == {"sentriface.recognize.eventDraft": EVENT} and read["saved_at"]
    files = list((server.config.data_dir / "drafts").iterdir())
    assert len(files) == 1
    raw = files[0].read_bytes()
    assert CANARY.encode() not in raw and b"fictional note" not in raw
    assert server.auth.get_user(server.auth.list_users()[0]["user_id"]).user_id.encode() not in files[0].name.encode()
    # Partial updates keep other entries. A null removes one.
    request(server, "POST", "/api/drafts", {"entries": {"sentriface.activeView": "queue"}}, cookie=cookie)
    request(server, "POST", "/api/drafts", {"entries": {"sentriface.recognize.eventDraft": None}}, cookie=cookie)
    assert request(server, "GET", "/api/drafts", cookie=cookie)[1]["entries"] == {"sentriface.activeView": "queue"}
    # Explicit discard removes the file.
    assert request(server, "POST", "/api/drafts/discard", {}, cookie=cookie)[0] == 200
    assert request(server, "GET", "/api/drafts", cookie=cookie)[1]["entries"] == {}
    assert not any((server.config.data_dir / "drafts").iterdir())


def test_accounts_never_see_each_others_drafts(server):
    accounts(server, "operator")
    owner = login(server, "owner", OWNER)
    request(server, "POST", "/api/drafts", {"entries": {"sentriface.recognize.eventDraft": EVENT}}, cookie=owner)
    operator = login(server, "synthetic-operator", OTHER)
    status, read, _ = request(server, "GET", "/api/drafts", cookie=operator)
    assert status == 200 and read["entries"] == {} and read["withheld"] == 0
    request(server, "POST", "/api/drafts", {"entries": {"sentriface.queue.eventDraft": {"placeSeen": "operator place"}}}, cookie=operator)
    request(server, "POST", "/api/drafts/discard", {}, cookie=operator)
    owner = login(server, "owner", OWNER)
    assert request(server, "GET", "/api/drafts", cookie=owner)[1]["entries"] == {"sentriface.recognize.eventDraft": EVENT}
    # Unauthenticated callers get nothing.
    assert request(server, "GET", "/api/drafts")[0] == 401
    assert request(server, "POST", "/api/drafts", {"entries": {"sentriface.activeView": "x"}})[0] == 401


def test_capabilities_limit_what_is_kept_and_what_is_reopened(server):
    admin = accounts(server, "viewer")
    viewer = login(server, "synthetic-viewer", OTHER)
    status, refused, _ = request(server, "POST", "/api/drafts", {"entries": {"sentriface.queue.eventDraft": {"x": 1}}}, cookie=viewer)
    assert status == 422 and refused.get("reason") == "draft_not_permitted"
    assert request(server, "POST", "/api/drafts", {"entries": {"sentriface.recognize.result": {"faces": []}}}, cookie=viewer)[0] == 200
    # An administrator later removes recognition from this account's role.
    user = next(item for item in server.auth.list_users() if item["username"] == "synthetic-viewer")
    store = server.operator_drafts
    store.save(user["user_id"], frozenset({"view", "recognize", "add"}), {"sentriface.queue.eventDraft": {"x": 1}})
    status, read, _ = request(server, "GET", "/api/drafts", cookie=login(server, "synthetic-viewer", OTHER))
    assert set(read["entries"]) == {"sentriface.recognize.result"} and read["withheld"] == 1
    assert admin is not None


@pytest.mark.parametrize("entries", [None, {}, {"sentriface.peopleSort": "seen"}, {"../escape": 1}, ["list"]])
def test_only_named_interface_state_is_accepted(server, entries):
    accounts(server)
    cookie = login(server, "owner", OWNER)
    status, payload, _ = request(server, "POST", "/api/drafts", {"entries": entries}, cookie=cookie)
    assert status == 422 and payload.get("reason") == "invalid_draft"


def test_stale_entries_expire_and_unreadable_files_fail_closed(tmp_path, monkeypatch):
    store = OperatorDrafts(tmp_path, b"k" * 32)
    caps = frozenset({"view", "recognize", "add"})
    store.save("user-a", caps, {"sentriface.recognize.eventDraft": EVENT})
    later = operator_drafts._now() + operator_drafts.STALE_AFTER + timedelta(minutes=1)
    monkeypatch.setattr(operator_drafts, "_now", lambda: later)
    assert store.read("user-a", caps)["entries"] == {}
    assert not any((tmp_path / "drafts").iterdir())
    monkeypatch.undo()
    store.save("user-a", caps, {"sentriface.recognize.eventDraft": EVENT})
    # Another library's key cannot open this checkpoint.
    other = OperatorDrafts(tmp_path, b"z" * 32)
    path = next((tmp_path / "drafts").iterdir())
    other_path = other._path("user-a")
    other_path.write_bytes(path.read_bytes())
    with pytest.raises(InputValidationError):
        other.read("user-a", caps)
    with pytest.raises(InputValidationError):
        other.save("user-a", caps, {"sentriface.activeView": "x"})
    assert other_path.read_bytes() == path.read_bytes()  # kept, never replaced silently
    assert store.discard_all() >= 1


def test_oversized_values_are_refused(tmp_path):
    store = OperatorDrafts(tmp_path, b"k" * 32)
    with pytest.raises(InputValidationError):
        store.save("user-a", frozenset({"view", "recognize"}), {"sentriface.recognize.result": "x" * (operator_drafts.MAX_VALUE_BYTES + 1)})


def test_the_interface_checkpoints_exactly_the_server_draft_keys():
    source = (ROOT / "frontend" / "src" / "draftCheckpoint.js").read_text(encoding="utf-8")
    block = re.search(r"DRAFT_KEYS = \[(.*?)\];", source, re.S).group(1)
    assert set(re.findall(r'"(sentriface\.[A-Za-z.]+)"', block)) == set(DRAFT_KEYS)


def _sealed_box(seed: int) -> str:
    import base64
    return base64.b64encode(bytes([seed]) * 96).decode("ascii")


def test_civilian_checkpoint_and_restore_keep_sealed_defence_fields(tmp_path):
    """Defect found in the #240 review: the Civilian projection dropped boxes.rank and boxes.country."""
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="dev", debug=False, development_profile="defence")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        accounts(server)
        cookie = login(server, "owner", OWNER)
        followup = {"version": 1, "data": {"identityOperationId": "op-1", "name": "Synthetic"},
                    "boxes": {"rank": _sealed_box(1), "country": _sealed_box(2)}}
        assert request(server, "POST", "/api/drafts", {"entries": {"sentriface.queue.followup": followup}}, cookie=cookie)[0] == 200

        server.development_profile = "civilian"  # the next start simulates Civilian
        status, read, _ = request(server, "GET", "/api/drafts", cookie=cookie)
        assert status == 200
        assert read["entries"]["sentriface.queue.followup"]["boxes"] == followup["boxes"]
        # A Civilian checkpoint keeps the sealed fields but never plaintext Rank or Country.
        edited = {**followup, "data": {**followup["data"], "name": "Edited", "rank": "Plain", "country": "India"},
                  "boxes": {**followup["boxes"], "rank": "not sealed"}}
        assert request(server, "POST", "/api/drafts", {"entries": {"sentriface.queue.followup": edited}}, cookie=cookie)[0] == 200
        stored = request(server, "GET", "/api/drafts", cookie=cookie)[1]["entries"]["sentriface.queue.followup"]
        assert stored["data"] == {"identityOperationId": "op-1", "name": "Edited"}
        assert stored["boxes"] == {"country": followup["boxes"]["country"]}
        # Other entries still lose plaintext Rank and Country under Civilian.
        request(server, "POST", "/api/drafts", {"entries": {"sentriface.recognize.result": {"rank": "x", "faces": [{"country": "y"}]}}}, cookie=cookie)
        assert request(server, "GET", "/api/drafts", cookie=cookie)[1]["entries"]["sentriface.recognize.result"] == {"faces": [{}]}

        server.development_profile = "defence"
        restored = request(server, "GET", "/api/drafts", cookie=cookie)[1]["entries"]["sentriface.queue.followup"]
        assert restored["boxes"] == {"country": followup["boxes"]["country"]}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
