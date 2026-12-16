import json
import uuid
from dataclasses import replace

import pytest

from sentriface.backup_service import BackupService
from sentriface.cli import build_dev_engine
from sentriface.config import RuntimeConfig
from sentriface.embedding_space import LIBRARY_SPACE_KEY, EmbeddingSpace
from sentriface.errors import ModelSetupError
from sentriface.storage.sqlite_store import SQLiteIdentityStore


REAL = EmbeddingSpace(
    "scrfd-arcface-cpu-v1", 512, "a" * 64, "b" * 64, 640, 640, 112, 0.55,
)
VECTOR = (1.0,) + (0.0,) * 511


def add_face(store):
    person = store.create_person("Synthetic fixture")
    return store.add_embedding(person.person_id, VECTOR, 1.0)


def test_unknown_library_preserves_rows_and_requires_explicit_binding(tmp_path):
    store = SQLiteIdentityStore(tmp_path / "sentriface.db")
    store.initialize()
    saved = add_face(store)
    engine = build_dev_engine(tmp_path)
    engine.initialize()
    assert engine.recognition_error
    assert store.library_embedding_space() is None
    assert engine.index.search(VECTOR, 3) == []
    with pytest.raises(ModelSetupError, match="saved or staged"):
        engine.matches_for_vector(VECTOR)

    with pytest.raises(ModelSetupError, match="inventory differs"):
        store.require_library_space(REAL, bind=True, evidence="fixture:verified-original", verified_inventory="0" * 64)
    inventory = store.embedding_inventory_fingerprint()
    store.require_library_space(REAL, bind=True, evidence="fixture:verified-original", verified_inventory=inventory)
    assert store.library_embedding_space() == REAL
    with pytest.raises(ModelSetupError, match="saved or staged"):
        store.require_library_space(replace(REAL, recognizer_sha256="c" * 64),
                                    bind=True, evidence="different-model", verified_inventory=inventory)
    with pytest.raises(ModelSetupError, match="saved or staged"):
        store.require_library_space(replace(REAL, detector_input_width=320))
    engine.reload_after_restore()
    assert engine.recognition_error
    assert store.list_embeddings_for_person(saved.person_id)[0].vector == saved.vector


@pytest.mark.parametrize("database_key", [None, b"K" * 32], ids=["plain-fixture", "encrypted"])
def test_portable_backup_carries_space_and_mismatched_restore_has_empty_index(tmp_path, database_key):
    source = tmp_path / "source"
    source_store = SQLiteIdentityStore(source / "sentriface.db", database_key=database_key)
    source_store.initialize()
    source_store.require_library_space(REAL, bind=True)
    saved = add_face(source_store)
    producer = BackupService(source_store.db_path, source / "backups", database_key=database_key)
    record = producer.create_backup(reason="space-roundtrip")
    archive = producer.export_backup(record.backup_id, tmp_path / "identity.sfbackup")
    target_config = RuntimeConfig(data_dir=tmp_path / "target", storage_key=database_key)
    target = build_dev_engine(target_config.data_dir, target_config)
    target.initialize()
    try:
        add_face(target.store)
        target.reload_after_restore()
        assert target.index.search(VECTOR, 1)
        consumer = BackupService(target.config.db_path, target.config.backup_dir, database_key=database_key)
        imported = consumer.import_backup(archive)
        result = consumer.restore_backup(imported.backup_id, str(uuid.uuid4()), reload_callback=target.reload_after_restore)
        assert result["committed"]
        assert target.store.library_embedding_space() == REAL
        assert target.store.list_embeddings_for_person(saved.person_id)[0].vector == VECTOR
        assert target.index.search(VECTOR, 1) == []
        with pytest.raises(ModelSetupError, match="saved or staged"):
            target.matches_for_vector(VECTOR)

        # The exact producing pipeline can regain access without changing vectors.
        target.embedding_space = REAL
        target.reload_after_restore()
        assert target.recognition_error is None
        assert target.index.search(VECTOR, 1)[0].embedding_id == saved.embedding_id
    finally:
        target.close()


def test_binding_does_not_accept_corrupt_metadata(tmp_path):
    store = SQLiteIdentityStore(tmp_path / "sentriface.db")
    store.initialize()
    store.require_library_space(REAL, bind=True)
    with store._connect() as conn:
        conn.execute("UPDATE app_settings SET value = ? WHERE key = ?", (
            json.dumps({"space": json.loads(REAL.serialize()), "fingerprint": "00", "evidence": "", "verified_inventory": None}),
            LIBRARY_SPACE_KEY,
        ))
    with pytest.raises(ModelSetupError, match="metadata is invalid"):
        store.require_library_space(REAL, bind=True)


def test_pending_rows_are_included_even_with_no_searchable_gallery(tmp_path):
    from sentriface.models import DetectedFace, FaceBox, MatchDecision, PendingAddition, QualityReport, QualityStatus

    store = SQLiteIdentityStore(tmp_path / "sentriface.db")
    store.initialize()
    empty_inventory = store.embedding_inventory_fingerprint()
    store.save_pending_addition(PendingAddition(
        "pending-fixture", "in-memory-source", DetectedFace(FaceBox(0, 0, 112, 112, 1.0), 1.0),
        VECTOR, [], MatchDecision.UNKNOWN, QualityReport(QualityStatus.GOOD, 1.0),
    ))
    assert not store.list_embeddings()
    assert store.embedding_inventory_fingerprint() != empty_inventory
    with pytest.raises(ModelSetupError, match="saved or staged"):
        store.require_library_space(REAL, bind=True)


def test_erased_face_stub_does_not_prevent_empty_library_rebinding(tmp_path):
    store = SQLiteIdentityStore(tmp_path / "sentriface.db")
    store.initialize()
    store.require_library_space(REAL, bind=True)
    empty_inventory = store.embedding_inventory_fingerprint()
    saved = add_face(store)
    replacement = replace(REAL, recognizer_sha256="c" * 64)
    with store._connect() as conn:
        conn.execute("UPDATE embeddings SET deleted_at = ? WHERE embedding_id = ?", (saved.created_at, saved.embedding_id))
    assert store.embedding_inventory_fingerprint() != empty_inventory
    with pytest.raises(ModelSetupError, match="saved or staged"):
        store.require_library_space(replacement, bind=True)
    with store._connect() as conn:
        conn.execute(
            "UPDATE embeddings SET vector = X'', quality_score = 0, erased_at = ? WHERE embedding_id = ?",
            (saved.created_at, saved.embedding_id),
        )
    assert store.embedding_inventory_fingerprint() == empty_inventory
    store.require_library_space(replacement, bind=True)
    assert store.library_embedding_space() == replacement
    with store._connect() as conn:
        assert conn.execute("SELECT erased_at FROM embeddings WHERE embedding_id = ?", (saved.embedding_id,)).fetchone()[0]
