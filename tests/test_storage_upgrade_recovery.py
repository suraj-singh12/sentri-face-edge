"""Recovery and preservation regressions for the D2 corrective boundary."""
from __future__ import annotations

from contextlib import closing
import os
import sqlite3
import time
import uuid

import pytest

from sentriface.backup_service import BackupService
from sentriface.secure_storage import (
    StorageSecurityError,
    connect_database,
    ensure_encrypted_database,
    protect_existing_managed_data,
)
from sentriface.storage.sqlite_constants import SCHEMA_VERSION, SchemaMigrationError
from sentriface.storage.sqlite_store import SQLiteIdentityStore


KEY = b"u" * 32


def _rows(path, sql, key=None):
    with closing(connect_database(path, key)) as conn:
        return [tuple(row) for row in conn.execute(sql)]


@pytest.fixture
def historical_library(tmp_path):
    path = tmp_path / "sentriface.db"
    image = tmp_path / "sample.png"
    image.write_bytes(b"synthetic media")
    store = SQLiteIdentityStore(path, embedding_dim=2)
    store.initialize()
    person = store.create_person("Somebody 12")
    embedding = store.add_embedding(person.person_id, [0.1, 0.2], quality_score=0.9, source_image=str(image))
    deceased = store.create_person("Retained tombstone")
    operation_id = str(uuid.uuid4())
    store.archive_person(deceased.person_id, operation_id)
    with store._connect() as conn:
        conn.execute(
            "UPDATE persons SET lifecycle_status = 'DELETED', restore_until = ? WHERE person_id = ?",
            ("2030-09-01T00:00:00+00:00", deceased.person_id),
        )
        conn.execute("DROP TABLE temporary_name_allocations")
        conn.execute("PRAGMA user_version = 37")
    evidence = {
        "persons": _rows(path, "SELECT * FROM persons ORDER BY person_id"),
        "embeddings": _rows(path, "SELECT * FROM embeddings ORDER BY embedding_id"),
        "operation_journal": _rows(path, "SELECT * FROM operation_journal ORDER BY operation_id"),
        "operation_journal_status_history": _rows(
            path, "SELECT * FROM operation_journal_status_history ORDER BY rowid",
        ),
    }
    return path, image, person.person_id, embedding.embedding_id, evidence


def test_convert_versioned_library_and_upgrade_without_losing_history(historical_library):
    path, _, _, _, evidence = historical_library
    assert ensure_encrypted_database(path, KEY)
    assert _rows(path, "PRAGMA user_version", KEY) == [(37,)]
    store = SQLiteIdentityStore(path, database_key=KEY, embedding_dim=2)
    for _ in range(2):
        store.initialize()
        assert _rows(path, "PRAGMA user_version", KEY) == [(SCHEMA_VERSION,)]
        assert _rows(path, "SELECT * FROM persons ORDER BY person_id", KEY) == evidence["persons"]
        assert _rows(path, "SELECT * FROM embeddings ORDER BY embedding_id", KEY) == evidence["embeddings"]
        assert _rows(path, "SELECT * FROM operation_journal ORDER BY operation_id", KEY) == evidence["operation_journal"]
        assert _rows(path, "SELECT * FROM operation_journal_status_history ORDER BY rowid", KEY) == (
            evidence["operation_journal_status_history"]
        )
        assert store.preview_temporary_name()["name"] == "Somebody 13"
    backups = BackupService(path, store.backup_dir, database_key=KEY)
    checkpoint, = backups.list_backups()
    assert checkpoint.database_version == 37
    assert backups.verify_backup(checkpoint.backup_id)


def test_future_plaintext_schema_is_refused_without_writing_source(historical_library):
    path, image, _, _, _ = historical_library
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    before = path.read_bytes()
    with pytest.raises((StorageSecurityError, SchemaMigrationError), match="newer"):
        ensure_encrypted_database(path, KEY)
    with pytest.raises(StorageSecurityError, match="newer"):
        protect_existing_managed_data(path.parent, KEY)
    assert path.read_bytes() == before
    assert image.read_bytes() == b"synthetic media"
    assert not list(path.parent.glob(".*.plaintext-migration"))


@pytest.mark.parametrize("after_replace", [False, True])
def test_interrupted_encryption_publish_keeps_populated_live_library(historical_library, monkeypatch, after_replace):
    path, _, person_id, _, _ = historical_library
    replace = os.replace

    def interrupt(source, target):
        if target == path and source.name.endswith(".encrypted"):
            if after_replace:
                replace(source, target)
            raise SystemExit("interrupt encrypted publication")
        replace(source, target)

    with monkeypatch.context() as fault:
        fault.setattr(os, "replace", interrupt)
        with pytest.raises(SystemExit):
            ensure_encrypted_database(path, KEY)
    assert path.is_file()
    assert _rows(path, "PRAGMA user_version", KEY if after_replace else None) == [(37,)]
    for _ in range(2):
        store = SQLiteIdentityStore(path, database_key=KEY)
        store.initialize()
        assert store.get_person(person_id).name == "Somebody 12"


@pytest.mark.parametrize("ambiguous", [False, True])
def test_previous_interrupted_conversion_is_reconciled_before_boot(historical_library, ambiguous):
    path, _, person_id, _, _ = historical_library
    source = path.read_bytes()
    original = path.with_name(f".{path.name}.{uuid.uuid4().hex}.plaintext-migration")
    path.replace(original)
    if ambiguous:
        from sentriface.runtime_hardening import cleanup_managed_temporaries

        encrypted = path.with_name(f".{path.name}.{uuid.uuid4().hex}.encrypted")
        encrypted.write_bytes(b"interrupted candidate")
        age = time.time() - 48 * 3600
        os.utime(encrypted, (age, age))
        cleanup_managed_temporaries((path.parent,))
        assert encrypted.read_bytes() == b"interrupted candidate"
        other = path.with_name(f".{path.name}.{uuid.uuid4().hex}.plaintext-migration")
        other.write_bytes(source)
        for _ in range(2):
            with pytest.raises(StorageSecurityError, match="conversion"):
                SQLiteIdentityStore(path, database_key=KEY).initialize()
        assert not path.exists()
        assert original.read_bytes() == other.read_bytes() == source
    else:
        for _ in range(2):
            store = SQLiteIdentityStore(path, database_key=KEY)
            store.initialize()
            assert store.get_person(person_id).name == "Somebody 12"


def test_protection_scan_preserves_published_plaintext_artifact(historical_library):
    path, image, _, _, _ = historical_library
    backup_dir = path.parent / "backups"
    service = BackupService(path, backup_dir)
    artifact = service.create_backup()
    snapshot = backup_dir / artifact.backup_id
    assert service.verify_backup(artifact.backup_id)
    original = {
        item.relative_to(snapshot): item.read_bytes()
        for item in snapshot.rglob("*") if item.is_file() and not item.name.endswith(("-wal", "-shm"))
    }
    for _ in range(2):
        protect_existing_managed_data(path.parent, KEY, backup_dir=backup_dir)
        assert {item: (snapshot / item).read_bytes() for item in original} == original
    assert service.verify_backup(artifact.backup_id)
    assert _rows(path, "PRAGMA user_version", KEY) == [(37,)]
    assert image.read_bytes() != b"synthetic media"


@pytest.mark.parametrize("change", ["row", "media"])
def test_migration_retry_replaces_only_the_stale_checkpoint(historical_library, monkeypatch, change):
    path, image, person_id, _, _ = historical_library
    store = SQLiteIdentityStore(path)
    service = BackupService(path, store.backup_dir)

    def fail(_conn):
        raise RuntimeError("first migration interrupted")

    with monkeypatch.context() as fault:
        fault.setattr("sentriface.storage.sqlite_store._migrate_37_to_38", fail)
        with pytest.raises(SchemaMigrationError, match="first migration interrupted"):
            store.initialize()
    original, = service.list_backups()
    first_manifest = service._backup_path(original.backup_id) / "backup.json"
    manifest_bytes = first_manifest.read_bytes()
    if change == "row":
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute("UPDATE persons SET notes = 'between attempts' WHERE person_id = ?", (person_id,))
    else:
        image.write_bytes(b"new synthetic media")
    for _ in range(2):
        store.initialize()
    records = service.list_backups()
    assert len(records) == 2
    current, = [record for record in records if record.backup_id != original.backup_id]
    assert first_manifest.read_bytes() == manifest_bytes
    assert all(service.verify_backup(record.backup_id) for record in records)
    checkpoint = service._backup_path(current.backup_id)
    if change == "row":
        assert _rows(checkpoint / path.name, "SELECT notes FROM persons WHERE name = 'Somebody 12'") == [
            ("between attempts",),
        ]
    else:
        assert any(item.read_bytes() == b"new synthetic media" for item in (checkpoint / "files").glob("*/*"))


def test_migration_refuses_input_changed_after_checkpoint(historical_library, monkeypatch):
    path, _, person_id, _, _ = historical_library
    store = SQLiteIdentityStore(path)
    original = store._create_pre_migration_backup

    def change_after_backup(*args):
        backup_id = original(*args)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute("UPDATE persons SET notes = 'concurrent change' WHERE person_id = ?", (person_id,))
        return backup_id

    with monkeypatch.context() as fault:
        fault.setattr(store, "_create_pre_migration_backup", change_after_backup)
        with pytest.raises(SchemaMigrationError, match="changed after"):
            store.initialize()
    assert _rows(path, "PRAGMA user_version") == [(37,)]
    store.initialize()
    assert _rows(path, "PRAGMA user_version") == [(SCHEMA_VERSION,)]
    assert store.get_person(person_id).notes == "concurrent change"
