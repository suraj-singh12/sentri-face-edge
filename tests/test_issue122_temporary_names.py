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
