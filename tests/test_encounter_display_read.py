"""M5 finalized display is source-specific and excludes reserved review data."""
import hashlib
import json
import os
import struct
import uuid
from dataclasses import replace

import cv2
import numpy as np
import pytest

from sentriface.api_payloads import _photo_review
from sentriface.backup_service import BackupService
from sentriface.secure_files import write_protected_bytes
from sentriface.models import DetectedFace, FaceBox, MatchDecision, PendingAddition, QualityReport, QualityStatus
from sentriface.storage.sqlite_store import SQLiteIdentityStore


def op():
    return str(uuid.uuid4())


@pytest.fixture
def store(tmp_path):
    result = SQLiteIdentityStore(tmp_path / "test.db", embedding_dim=2)
    result.initialize()
    return result


def photograph(path, orientation=1):
    pixels = np.zeros((48, 80, 3), dtype=np.uint8)
    pixels[:24, :40] = (20, 40, 230)
    pixels[24:, 40:] = (230, 170, 20)
    data = cv2.imencode(".jpg", pixels)[1].tobytes()
    # One standard EXIF orientation IFD, without introducing a Pillow dependency.
    tiff = b"II" + struct.pack("<HIH", 42, 8, 1)
    tiff += struct.pack("<HHIHHI", 274, 3, 1, orientation, 0, 0)
    exif = b"Exif\0\0" + tiff
    data = data[:2] + b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif + data[2:] + path.name.encode()
    path = path.parent / "uploads" / "objects" / (hashlib.sha256(data).hexdigest() + ".jpg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def stage(store, path, person, *, review="review", face="face", vector=(1.0, 0.0), source="check-photo"):
    store.save_pending_addition(PendingAddition(
        pending_id=face, source_image=str(path), face=DetectedFace(FaceBox(3, 4, 12, 15, .9), .9),
        vector=vector, matches=[], decision=MatchDecision.UNKNOWN,
        quality=QualityReport(QualityStatus.GOOD, .9)))
    store.create_photo_review(review, path.name, [{"face_id": face, "staged_face_type": "PENDING_ADDITION",
                                                "staged_face_id": face}], media_path=str(path), source=source)
    store.set_photo_review_face_decision(review, face, "ACCEPT_EXISTING_PERSON", person_id=person.person_id,
        recognition_detail={"face_geometry": {"version": 1, "box": {"x": 100}}, "date": "2026-12-05"})


def complete(store, review="review"):
    result = store.complete_photo_review(review, op())
    return result, store.get_encounter_read(result["observation_id"])


@pytest.mark.parametrize("orientation", range(1, 9))
def test_exif_frames_and_source_byte_identity(store, tmp_path, orientation):
    path = photograph(tmp_path / "original.jpg", orientation)
    person = store.create_person("Alice")
    stage(store, path, person)
    result, detail = complete(store)
    expected_size = (48, 80) if orientation >= 5 else (80, 48)
    geometry = detail["faces"][0]["geometry"]
    assert geometry["frame"] == dict(zip(("width", "height"), expected_size))
    assert geometry["box"] == {"x": 3, "y": 4, "width": 12, "height": 15}
    # Same dimensions and pathname do not establish source identity.
    content = path.read_bytes()
    path.write_bytes(content + b"different retained bytes")
    assert store.get_encounter_read(result["observation_id"])["faces"][0]["geometry"] is None
    path.write_bytes(content)
    assert store.get_encounter_read(result["observation_id"])["faces"][0]["geometry"] == geometry


def test_reserved_metadata_and_removal_restore_erase(store, tmp_path):
    person = store.create_person("Alice")
    path = photograph(tmp_path / "event.jpg")
    stage(store, path, person)
    assert "face_geometry" not in json.dumps(_photo_review(store.get_photo_review("review")))
    result, detail = complete(store)
    embedding_id = result["embedding_assignments"]["face"]
    assert detail["faces"][0]["geometry"]
    assert "face_geometry" not in json.dumps(_photo_review(store.get_photo_review("review")))
    assert "face_geometry" not in json.dumps(store.get_encounter_review("review"))
    operation_id = store.get_photo_review("review").completed_operation_id
    assert operation_id
    assert "face_geometry" not in json.dumps(store.get_operation(operation_id))
    assert store.complete_photo_review("review", operation_id) == result
    store.delete_embedding(embedding_id, op())
    assert store.get_encounter_read(detail["observation_id"])["faces"][0]["geometry"] is None
    store.restore_deleted_embedding(embedding_id, op())
    assert store.get_encounter_read(detail["observation_id"])["faces"][0]["geometry"]
    store.delete_embedding(embedding_id, op())
    store.permanently_delete_embedding(embedding_id, op())
    face = store.get_encounter_read(detail["observation_id"])["faces"][0]
    assert face["geometry"] is None and face["state"] == "erased_sample"
    with store._connect() as conn:
        saved = json.loads(conn.execute("SELECT recognition_detail FROM photo_review_faces").fetchone()[0])
    assert saved["face_geometry"]["box"]["x"] == 3
    # API serialization remains safe even for independently constructed objects.
    review = store.get_photo_review("review")
    forged = replace(review.faces[0], recognition_detail={"nested": {"face_geometry": saved}})
    assert "face_geometry" not in json.dumps(_photo_review(replace(review, faces=(forged,))))


def test_missing_media_does_not_block_finalization(store, tmp_path):
    person = store.create_person("Alice")
    stage(store, tmp_path / "missing.jpg", person)
    _, detail = complete(store)
    assert detail["faces"][0]["geometry"] is None


@pytest.mark.parametrize("x", [-50, 1000])
def test_off_frame_box_does_not_block_finalization(store, tmp_path, x):
    path = photograph(tmp_path / "offscreen.jpg")
    stage(store, path, store.create_person("Alice"))
    with store._connect() as conn:
        conn.execute("UPDATE pending_additions SET box_x=?", (x,))
    assert complete(store)[1]["faces"][0]["geometry"] is None


def test_historical_geometry_without_server_writer_is_suppressed(store, tmp_path, monkeypatch):
    from sentriface.storage import sqlite_store

    # Model a previous writer. Leave its complete, plausible record intact, with
    # the correct source bytes and all production immutability triggers enabled.
    begin = sqlite_store._begin_journal_operation

    def older_journal(*args, **kwargs):
        kwargs.get("details", {}).pop("event_geometry_writer", None)
        return begin(*args, **kwargs)

    stage(store, photograph(tmp_path / "old.jpg"), store.create_person("Anna"))
    monkeypatch.setattr(sqlite_store, "_begin_journal_operation", older_journal)
    _, detail = complete(store)
    assert detail["faces"][0]["media_id"]
    assert detail["faces"][0]["geometry"] is None
    with store._connect() as conn:
        raw = json.loads(conn.execute("SELECT recognition_detail FROM photo_review_faces").fetchone()[0])
    assert raw["face_geometry"]["version"] == 1


def test_reused_sample_keeps_each_event_source(store, tmp_path):
    person = store.create_person("Alice")
    first = photograph(tmp_path / "first.jpg")
    stage(store, first, person, review="first", face="first")
    first_result, _ = complete(store, "first")
    second = photograph(tmp_path / "second.jpg", 6)
    stage(store, second, person, review="second", face="second")
    second_result, detail = complete(store, "second")
    assert first_result["embedding_assignments"]["first"] == second_result["embedding_assignments"]["second"]
    assert detail["faces"][0]["geometry"]["frame"] == {"width": 48, "height": 80}
    assert detail["media"][0]["media_path"] == str(second)


def test_same_size_replacement_before_completion_withholds_geometry(store, tmp_path):
    person = store.create_person("Ada")
    path = photograph(tmp_path / "source.jpg")
    stage(store, path, person)
    path.write_bytes(photograph(tmp_path / "another.jpg", 3).read_bytes())
    assert complete(store)[1]["faces"][0]["geometry"] is None


def test_two_faces_of_same_person_keep_distinct_boxes(store, tmp_path):
    person = store.create_person("Amal")
    path = photograph(tmp_path / "two.jpg")
    faces = []
    for face_id, x in (("left", 4), ("right", 50)):
        store.save_pending_addition(PendingAddition(face_id, str(path),
            DetectedFace(FaceBox(x, 3, 16, 20, .9), .9), (1., 0.), [], MatchDecision.UNKNOWN,
            QualityReport(QualityStatus.GOOD, .9)))
        faces.append({"face_id": face_id, "staged_face_type": "PENDING_ADDITION", "staged_face_id": face_id})
    store.create_photo_review("review", path.name, faces, media_path=str(path))
    for face in faces:
        store.set_photo_review_face_decision("review", face["face_id"], "ACCEPT_EXISTING_PERSON", person_id=person.person_id,
                                             recognition_detail={"date": "2026-12-05"})
    _, detail = complete(store)
    assert detail["participant_ids"] == [person.person_id]
    assert [face["geometry"]["box"]["x"] for face in detail["faces"]] == [4, 50]
    with store._connect() as conn:
        assert [r[0] for r in conn.execute("SELECT individual_count FROM recognition_details")] == [2, 2]


@pytest.mark.parametrize("erased", [False, True])
def test_encrypted_geometry_backup_relocates_and_preserves_disclosure(tmp_path, erased):
    key = os.urandom(32)
    original = SQLiteIdentityStore(tmp_path / "source" / "sentriface.db", embedding_dim=2, database_key=key)
    original.initialize()
    path = photograph(tmp_path / "original.jpg", 7)
    write_protected_bytes(path, path.read_bytes(), key)
    person = original.create_person("Alex")
    stage(original, path, person)
    result, detail = complete(original)
    if erased:
        sample = result["embedding_assignments"]["face"]
        original.delete_embedding(sample, op())
        original.permanently_delete_embedding(sample, op())
    backup = BackupService(original.db_path, tmp_path / "backups", database_key=key)
    record = backup.create_backup()
    assert backup.verify_backup(record.backup_id)
    archive = backup.export_backup(record.backup_id, tmp_path / "exports" / "geometry")
    restored = SQLiteIdentityStore(tmp_path / "target" / "sentriface.db", embedding_dim=2, database_key=key)
    restored.initialize()
    target = BackupService(restored.db_path, tmp_path / "target" / "backups", database_key=key)
    imported = target.import_backup(archive)
    assert target.restore_backup(imported.backup_id, op())["restored"]
    read = restored.get_encounter_read(result["observation_id"])
    assert read["media"][0]["media_path"] != str(path)
    assert read["faces"][0]["geometry"] == (None if erased else detail["faces"][0]["geometry"])
    assert "face_geometry" not in json.dumps(restored.get_encounter_review("review"))
    with restored._connect() as conn:
        stored = json.loads(conn.execute("SELECT recognition_detail FROM photo_review_faces").fetchone()[0])
        assert stored["face_geometry"]["frame"]["width"] == 48


def test_events_mode_totals_ignore_cursor_and_respect_effective_filters(store, tmp_path):
    alice, bob = [store.create_person(name) for name in ("Alice", "Bob")]
    for index, person in enumerate((alice, bob, alice)):
        path = photograph(tmp_path / f"{index}.jpg")
        stage(store, path, person, review=f"r{index}", face=f"f{index}", vector=(1 - index * .2, index * .2))
        complete(store, f"r{index}")
    ordinary = store.query_encounters(person_id=alice.person_id)
    assert store.query_encounters(person_id=alice.person_id, events_mode=True) == ordinary
    page = store.query_encounters(events_mode=True, search="Alice", limit=1)
    assert page["matching_total"] == 2 and page["collection_total"] == 3 and page["page_count"] == 1
    following = store.query_encounters(events_mode=True, search="Alice", limit=1, cursor=page["next_cursor"])
    assert following["matching_total"] == 2 and following["next_cursor"] is None
    assert following["events"][0]["observation_id"] != page["events"][0]["observation_id"]
    assert sum(page["month_counts"].values()) == 2
    assert store.query_encounters(events_mode=True, search="Alice", participant_id=bob.person_id)["matching_total"] == 0
