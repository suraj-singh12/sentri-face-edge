"""Issue #122 B1: persistent, atomic "Somebody N" allocation (schema v38)."""
from __future__ import annotations

import threading
import uuid

import pytest

from sentriface.storage.sqlite_constants import SCHEMA_VERSION
from sentriface.storage.sqlite_store import SQLiteIdentityStore
from sentriface.storage.sqlite_temporary_names import TemporaryNameChanged, temporary_number

ACTOR = {"type": "test", "id": "b1"}
PROFILE = {"rank": "Courier", "country": "India", "importance": "Regular"}


@pytest.fixture
def store(tmp_path):
    created = SQLiteIdentityStore(tmp_path / "sentriface.db", embedding_dim=2)
    created.initialize()
    return created


def _create(store, name):
    return store.create_identified_person(name, dict(PROFILE), str(uuid.uuid4()), actor=ACTOR)


def _rename(store, person, name):
    store.update_person_profile(person.person_id, name, PROFILE["rank"], PROFILE["country"], PROFILE["importance"],
                                "Tester", operation_id=str(uuid.uuid4()), actor=ACTOR)


def _allocations(store):
    with store._connect() as conn:
        return [tuple(row) for row in conn.execute(
            "SELECT number, name, source, person_id IS NOT NULL FROM temporary_name_allocations ORDER BY number")]


def test_preview_allocates_nothing_and_confirmation_must_match(store):
    assert store.preview_temporary_name() == {"number": 1, "name": "Somebody 1"}
    assert store.preview_temporary_name() == {"number": 1, "name": "Somebody 1"}
    assert _allocations(store) == []
    first = store.reserve_temporary_name("request-a", expected_name="Somebody 1")
    assert (first["name"], first["repeated"]) == ("Somebody 1", False)
    # A retry of the same confirmation returns the same name; it never moves to another number.
    assert store.reserve_temporary_name("request-a", expected_name="Somebody 1")["repeated"] is True
    with pytest.raises(TemporaryNameChanged) as changed:
        store.reserve_temporary_name("request-a", expected_name="Somebody 2")
    assert changed.value.proposed == {"number": 1, "name": "Somebody 1"}
    # Another operator confirmed the previewed name first: nothing is allocated silently.
    with pytest.raises(TemporaryNameChanged) as changed:
        store.reserve_temporary_name("request-b", expected_name="Somebody 1")
    assert changed.value.proposed["name"] == "Somebody 2"
    assert [row[0] for row in _allocations(store)] == [1]


def test_concurrent_confirmations_receive_distinct_numbers(store):
    results, errors = [], []

    def reserve(index):
        try:
            other = SQLiteIdentityStore(store.db_path, embedding_dim=2)
            results.append(other.reserve_temporary_name(f"parallel-{index}")["number"])
        except Exception as exc:  # pragma: no cover - reported below
            errors.append(exc)

    threads = [threading.Thread(target=reserve, args=(index,)) for index in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors
    assert sorted(results) == list(range(1, 9))


def test_collisions_with_existing_names_are_skipped_and_binding_is_recorded(store):
    _create(store, "Somebody 2")  # an ordinary record that already uses a number
    assert store.preview_temporary_name()["name"] == "Somebody 1"
    store.reserve_temporary_name("one", expected_name="Somebody 1")
    assert store.preview_temporary_name()["name"] == "Somebody 3"
    person = _create(store, "somebody 1")
    assert (1, "Somebody 1", "RESERVATION", 1) in _allocations(store)
    assert person.name == "somebody 1"


def test_numbers_are_never_recycled_after_rename_archive_merge_or_purge(store):
    names = []
    for index in range(4):
        reserved = store.reserve_temporary_name(f"keep-{index}")
        names.append(_create(store, reserved["name"]))
    renamed, archived, merged, purged = names
    _rename(store, renamed, "Ada Known")
    store.archive_person(archived.person_id, "archive", ACTOR)
    store.execute_identity_merge(merged.person_id, renamed.person_id, "merge", actor=ACTOR)
    store.soft_delete_person(purged.person_id, "delete", actor=ACTOR)
    store.physically_purge_person(purged.person_id, "purge")
    with store._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM persons WHERE person_id = ?", (purged.person_id,)).fetchone()[0] == 0
    assert store.preview_temporary_name()["name"] == "Somebody 5"
    reopened = SQLiteIdentityStore(store.db_path, embedding_dim=2)
    reopened.initialize()
    assert reopened.preview_temporary_name()["name"] == "Somebody 5"
    with store._connect() as conn, pytest.raises(Exception, match="permanent"):
        conn.execute("DELETE FROM temporary_name_allocations")


def _downgrade_to_v37(store):
    with store._connect() as conn:
        conn.execute("DROP TRIGGER temporary_name_allocations_no_delete")
        conn.execute("DROP TRIGGER temporary_name_allocations_no_renumber")
        conn.execute("DROP TABLE temporary_name_allocations")
        conn.execute("PRAGMA user_version = 37")


def test_v37_upgrade_starts_after_existing_records_and_history_and_is_idempotent(store):
    seven = _create(store, "Somebody 7")
    _rename(store, seven, "Known Now")
    _create(store, "Somebody 12")
    _create(store, "Somebody Else")  # not a temporary name
    _downgrade_to_v37(store)
    for _ in range(2):
        upgraded = SQLiteIdentityStore(store.db_path, embedding_dim=2)
        upgraded.initialize()
        with upgraded._connect() as conn:
            assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 38
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert _allocations(upgraded) == [(12, "Somebody 12", "BASELINE", 0)]
        assert upgraded.preview_temporary_name()["name"] == "Somebody 13"


def test_a_restored_backup_carries_its_own_allocations(store, tmp_path):
    from sentriface.backup_service import BackupService

    store.reserve_temporary_name("before-backup")
    backups = BackupService(store.db_path, tmp_path / "backups", supported_database_version=SCHEMA_VERSION)
    backup = backups.create_backup()
    store.reserve_temporary_name("after-backup")
    assert store.preview_temporary_name()["name"] == "Somebody 3"
    assert backups.restore_backup(backup.backup_id, str(uuid.uuid4()))["outcome"] == "COMMITTED"
    restored = SQLiteIdentityStore(store.db_path, embedding_dim=2)
    restored.initialize()
    # The restored library remembers only what the backup recorded.
    assert restored.preview_temporary_name()["name"] == "Somebody 2"


@pytest.mark.parametrize(("text", "number"), [("Somebody 128", 128), ("  somebody   7 ", 7), ("SOMEBODY 0042", 42), ("Somebody", None), ("Somebody 1a", None), ("Mr Somebody 3", None)])
def test_temporary_name_pattern(text, number):
    assert temporary_number(text) == number


def test_a_request_previews_its_own_reservation_without_allocating(store):
    store.reserve_temporary_name("draft-one", expected_name="Somebody 1")
    before = _allocations(store)
    # After a reload the draft's request shows the name it confirmed, not the next number.
    assert store.preview_temporary_name("draft-one") == {"number": 1, "name": "Somebody 1", "reserved": True}
    assert store.preview_temporary_name("never-reserved") == {"number": 2, "name": "Somebody 2"}
    assert store.preview_temporary_name("x" * 200) == {"number": 2, "name": "Somebody 2"}
    assert _allocations(store) == before


def test_api_reserve_requires_the_confirmed_name(tmp_path):
    import http.client
    import json

    from sentriface.api_server import create_server
    from sentriface.auth import AUTH_COOKIE_NAME

    server = create_server(port=0, data_dir=tmp_path / "data", runtime="dev", debug=False)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _, token = server.auth.signup_initial("owner", "Owner", "correct horse battery staple")
    headers = {"X-SentriFace-Session": server.session_token, "Cookie": f"{AUTH_COOKIE_NAME}={token}", "Content-Type": "application/json"}

    def call(method, path, payload=None):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=30)
        try:
            connection.request(method, path, body=json.dumps(payload).encode() if payload is not None else None, headers=headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read().decode())
        finally:
            connection.close()

    try:
        for payload in ({"request_id": "no-name"}, {"request_id": "blank-name", "expected_name": "  "}):
            status, body = call("POST", "/api/temporary-names/reserve", payload)
            assert 400 <= status < 500 and status != 409, (status, body)
        assert _allocations(server.engine.store) == []
        status, reserved = call("POST", "/api/temporary-names/reserve", {"request_id": "draft", "expected_name": "Somebody 1"})
        assert status == 200 and reserved["name"] == "Somebody 1"
        status, preview = call("GET", "/api/temporary-names/next?request_id=draft")
        assert status == 200 and preview == {"number": 1, "name": "Somebody 1", "reserved": True}
        status, preview = call("GET", "/api/temporary-names/next")
        assert status == 200 and preview == {"number": 2, "name": "Somebody 2"}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
