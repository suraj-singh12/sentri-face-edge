import multiprocessing
import os
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest

from sentriface.auth import AuthUser
from sentriface.cli import build_dev_engine
from sentriface.config import RuntimeConfig
from sentriface.media_registry import observation_media_provenance_issues
from sentriface.models import DetectedFace, FaceBox, MatchDecision, PendingAddition, PersonMatch, QualityReport, QualityStatus
from sentriface.storage.sqlite_store import SQLiteIdentityStore

from transfer import cancel, resume, transfer


def operator(role="operator"):
    return AuthUser("fixture", "operator", "Operator", (role,), False, "now", "now", None)


def start(root):
    engine = build_dev_engine(root, RuntimeConfig(data_dir=root, embedding_dim=2))
    engine.initialize()
    return engine


@pytest.fixture
def fixture(tmp_path):
    engine = start(tmp_path)
    store = engine.store
    person = store.create_person("Existing")
    folder = tmp_path / "uploads" / "objects"
    folder.mkdir(parents=True, exist_ok=True)
    photo = folder / "fixture.jpg"
    photo.write_bytes(b"synthetic media")
    faces = []
    for index in range(1, 5):
        crop = folder / f"crop-{index}.jpg"
        crop.write_bytes(bytes([index]))
        pending = PendingAddition(
            f"p{index}", str(photo), DetectedFace(FaceBox(index, 2, 10, 11, .98), .78, crop_path=str(crop)),
            (0.0, 1.0) if index == 2 else (1.0, .1 * index),
            [PersonMatch(person.person_id, .88, ("sample",), 1)],
            MatchDecision.AMBIGUOUS, QualityReport(QualityStatus.BAD, .32, ("blur",)),
        )
        store.save_pending_addition(pending)
        faces.append(dict(face_id=f"face-{index}", staged_face_type="PENDING_ADDITION", staged_face_id=pending.pending_id))
    store.create_photo_review("check", photo.name, faces, media_path=str(photo), event_registration=True)
    store.save_encounter_review_event("check", {
        "date": "2026-11-11", "event_occasion": "Meeting", "place_seen": "Hall",
        "event_notes": "Mentioned @Existing", "event_mentioned_person_ids": [person.person_id],
    })
    store.set_photo_review_face_decision("check", "face-1", "ACCEPT_EXISTING_PERSON", person_id=person.person_id,
                                        recognition_detail={"embedding_state": "PROOF_ONLY"})
    store.set_photo_review_face_decision("check", "face-2", "ACCEPT_NEW_PERSON", new_person_name="Guest",
                                        notes="Arrived with @Existing", mentioned_person_ids=[person.person_id],
                                        recognition_detail={"embedding_state": "POOR_ACCEPTED"})
    store.set_photo_review_face_decision("check", "face-3", "EXCLUDE")
    store.set_photo_review_face_decision("check", "face-4", "SKIP")
    return engine, photo, store.get_encounter_review("check")


def counts(store, *tables):
    with store._connect() as conn:
        return [conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables]


def test_transfer_restart_resume_relationship_finalization_and_replay(fixture, tmp_path):
    engine, photo, before = fixture
    store = engine.store
    pending_before = store.list_pending_additions()
    rows_before = store.get_photo_review("check")
    with pytest.raises(ValueError, match="changed"):
        transfer(store, "check", "obsolete", operator())
    sid = transfer(store, "check", before["revision"], operator())
    # Drop the original engine and reconstruct all state from disk.
    engine = start(tmp_path)
    store = engine.store
    assert transfer(store, "check", before["revision"], operator()) == sid
    assert counts(store, "init_sessions", "photo_reviews", "init_faces", "persons", "observations",
                  "recognition_details", "relationship_evidence") == [1, 1, 0, 1, 0, 0, 0]
    assert store.list_pending_additions() == pending_before
    assert store.get_photo_review("check") == rows_before
    review, unresolved = resume(store, sid, operator())
    assert review["event_details"] == before["event_details"]
    assert review["media"] == before["media"]
    assert unresolved == {"face-4": pending_before[-1]}
    assert store.get_init_session_queue(sid, scanning=False)[0]["reviews"] == [review]
    assert store.list_init_session_media(sid)[0]["media_path"] == str(photo)
    engine.set_photo_review_face_decision("check", "face-4", "EXCLUDE")
    pair, = engine.complete_encounter_identity_review("check")["relation_candidates"]
    assert pair["support"] == "SHARED_FRAME"
    summary = engine.set_encounter_relation_decision("check", pair["first_ref"], pair["second_ref"], "INCLUDE")
    actor = {"username": "operator"}
    result = engine.complete_encounter_review("check", "finish", actor=actor, expected_review_revision=summary["revision"])
    assert result == engine.complete_encounter_review("check", "finish", actor=actor, expected_review_revision=summary["revision"])
    assert len(result["note_ids"]) == 1
    assert counts(store, "init_sessions", "photo_reviews", "persons", "observations", "recognition_details",
                  "pending_additions") == [1, 1, 2, 1, 2, 0]
    with store._connect() as conn:
        assert conn.execute("SELECT count(*) FROM relationship_evidence WHERE evidence_type='CO_OBSERVED'").fetchone()[0] == 1
        assert {r[0] for r in conn.execute("SELECT recognition_state FROM embeddings")} == {"PROOF_ONLY", "POOR_ACCEPTED"}
        assert not list(observation_media_provenance_issues(conn))
    assert photo.is_file()
    assert transfer(store, "check", before["revision"], operator()) == sid
    assert store.get_init_session(sid).status == "closed"


def _die_before_commit(db_path, revision):
    store = SQLiteIdentityStore(db_path, embedding_dim=2)
    original = store._connect

    @contextmanager
    def interrupted():
        with original() as conn:
            yield conn
            os._exit(23)

    store._connect = interrupted
    transfer(store, "check", revision, operator())


def test_process_death_and_sql_failure_leave_staging_owned_by_check(fixture):
    engine, _, before = fixture
    store = engine.store
    child = multiprocessing.get_context("spawn").Process(target=_die_before_commit, args=(store.db_path, before["revision"]))
    child.start()
    child.join(20)
    assert child.exitcode == 23
    assert store.get_encounter_review("check") == before
    assert counts(store, "init_sessions", "init_session_media", "pending_additions") == [0, 0, 4]
    with store._connect() as conn:
        conn.execute("""CREATE TRIGGER fail_owner BEFORE UPDATE OF session_id ON photo_reviews
                     BEGIN SELECT RAISE(ABORT, 'injected ownership failure'); END""")
    with pytest.raises(Exception, match="injected ownership failure"):
        transfer(store, "check", before["revision"], operator())
    assert store.get_encounter_review("check") == before
    assert counts(store, "init_sessions", "init_session_media", "pending_additions") == [0, 0, 4]
    with store._connect() as conn:
        conn.execute("DROP TRIGGER fail_owner")
    assert transfer(store, "check", before["revision"], operator())


@pytest.mark.parametrize("shared", [False, True])
def test_cancel_drops_only_owned_staging_and_unreferenced_files(fixture, shared):
    engine, photo, before = fixture
    store = engine.store
    if shared:
        store.save_pending_addition(replace(store.get_pending_addition("p1"), pending_id="other"))
    sid = transfer(store, "check", before["revision"], operator())
    cancel(store, engine.cleanup, sid, operator())
    assert store.get_photo_review("check").status == "CANCELLED"
    assert photo.exists() == shared
    assert (photo.parent / "crop-1.jpg").exists() == shared
    assert not (photo.parent / "crop-2.jpg").exists()
    assert counts(store, "pending_additions", "observations", "recognition_details", "relationship_evidence") == [int(shared), 0, 0, 0]
    assert transfer(store, "check", before["revision"], operator()) == sid
    with pytest.raises(ValueError, match="ended"):
        resume(store, sid, operator())


def test_permissions_and_stock_queue_integration_boundary(fixture):
    engine, _, before = fixture
    store = engine.store
    for denied in [None, operator("viewer"), operator("technician"), replace(operator(), disabled=True),
                   replace(operator(), must_change_password=True)]:
        with pytest.raises(PermissionError):
            transfer(store, "check", before["revision"], denied)
    assert store.get_encounter_review("check") == before
    sid = transfer(store, "check", before["revision"], operator("custodian"))
    for role in ["viewer", "technician"]:
        with pytest.raises(PermissionError):
            resume(store, sid, operator(role))
        with pytest.raises(PermissionError):
            cancel(store, engine.cleanup, sid, operator(role))
    assert len(resume(store, sid, operator("administrator"))[1]) == 1
    # Negative controls: unchanged queue grouping and badge enumerate only INIT_FACE.
    assert not store.list_init_groups(sid)
    assert sid not in store.unresolved_queue_faces()
    # The unchanged Check cancel authority accepts a review ID without checking owner.
    engine.cancel_photo_review("check")
    assert store.get_photo_review("check").status == "CANCELLED"
