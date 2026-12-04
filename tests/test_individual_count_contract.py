"""Issue #6 M1: individual_count is the number of accepted faces in the same
photograph at finalization (r4 individual-count contract, cases 1-13)."""
from __future__ import annotations

import http.client
import itertools
import json
import sqlite3
import threading
import uuid
from unittest.mock import patch

import pytest

from sentriface.api_server import create_server
from sentriface.backup_service import BackupService
from sentriface.merge_service import IdentityMergeService
from sentriface.models import DetectedFace, FaceBox, InitFace, QualityReport, QualityStatus
from sentriface.storage import sqlite_store
from sentriface.storage.sqlite_store import _schema_migrations
from api_auth_helpers import bootstrap_admin_cookie

DIM = 12
_FACE_BLOCK = itertools.count()


@pytest.fixture
def store(tmp_path):
    result = sqlite_store.SQLiteIdentityStore(tmp_path / "identity.db", embedding_dim=DIM)
    result.initialize()
    return result


def finalize(store, photos, *, target=None, client_count="omit"):
    """photos: one list per photograph of (decision, person_id_or_new_name[, quality, state]).

    decision is "existing", "new" or "exclude". Returns (observation_id, review_id).
    """
    root = store.db_path.parent / "uploads"
    root.mkdir(exist_ok=True)
    session = store.create_init_session(str(root / uuid.uuid4().hex))
    paths = [str(root / f"{session.session_id}-{index}.jpg") for index in range(len(photos))]
    for path in paths:
        with open(path, "wb") as handle:
            handle.write(uuid.uuid4().bytes)
    store.save_init_session_media(session.session_id, paths)
    faces, plan = [], []
    offset = next(_FACE_BLOCK) * 20
    for path, photo in zip(paths, photos):
        for spec in photo:
            number = offset + len(faces)
            vector = tuple(float(i == number % DIM) + (number // DIM) * 0.01 for i in range(DIM))
            quality = spec[2] if len(spec) > 2 else QualityStatus.GOOD
            face = InitFace(
                init_face_id=f"{session.session_id}-{number}", session_id=session.session_id,
                group_id=f"group-{number}", source_image=path,
                face=DetectedFace(FaceBox(2 + number, 2, 12, 12, .9), .9),
                vector=vector, quality=QualityReport(quality, .9),
            )
            faces.append(face)
            plan.append((face, spec))
    store.save_init_faces(faces)
    media_ids = [row["media_id"] for row in store.list_init_session_media(session.session_id)]
    if target:
        review = store.plan_init_session_encounters(
            session.session_id, [media_ids], target_observation_id=target,
            expected_revision=store.get_encounter_read(target)["revision"],
        )[0]["review_id"]
    else:
        review = store.plan_init_session_encounters(session.session_id, [media_ids])[0]["review_id"]
        store.save_encounter_review_event(review, {"event_occasion": "Count", "time_precision": "unknown"})
    for face, spec in plan:
        detail = {"place_seen": "Gate"}
        if client_count != "omit":
            detail["individual_count"] = client_count
        if len(spec) > 3:
            detail["embedding_state"] = spec[3]
        if spec[0] == "exclude":
            store.set_photo_review_face_decision(review, face.init_face_id, "EXCLUDE")
        elif spec[0] == "existing":
            store.set_photo_review_face_decision(
                review, face.init_face_id, "ACCEPT_EXISTING_PERSON", person_id=spec[1],
                recognition_detail=detail)
        else:
            store.set_photo_review_face_decision(
                review, face.init_face_id, "ACCEPT_NEW_PERSON", new_person_name=spec[1],
                new_person_metadata={"rank": "Mr"}, recognition_detail=detail)
    for pair in store.complete_encounter_identity_review(review)["relation_candidates"]:
        store.set_encounter_relation_decision(review, pair["first_ref"], pair["second_ref"], "INCLUDE")
    result = store.complete_photo_review(review, f"op-{review}")
    return result["observation_id"], review


def counts(store, observation_id=None):
    """Stored individual_count values grouped by the face's own photograph."""
    with store._connect() as conn:
        rows = conn.execute(
            "SELECT e.source_image, d.individual_count FROM recognition_details d "
            "JOIN embeddings e ON e.embedding_id = d.embedding_id"
            + (" WHERE d.observation_id = ?" if observation_id else "") + " ORDER BY e.source_image, d.detail_id",
            (observation_id,) if observation_id else (),
        ).fetchall()
    grouped: dict[str, list[int]] = {}
    for row in rows:
        grouped.setdefault(str(row[0]), []).append(int(row[1]))
    return list(grouped.values())


def detail_rows(store):
    with store._connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM recognition_details ORDER BY detail_id")]


def people(store, names="ABC"):
    return [store.create_person(name).person_id for name in names]


def test_case_01_two_accepted_one_discarded_store_two(store):
    a, b = people(store, "AB")
    oid, _ = finalize(store, [[("existing", a), ("existing", b), ("exclude",)]])
    assert counts(store, oid) == [[2, 2]]
    event, = store.query_encounters(person_id=a)["events"]
    assert event["observation_id"] == oid
    assert event["person_media_individual_count"] == 2


def test_case_02_detected_only_faces_do_not_count(store):
    (a,) = people(store, "A")
    # Two further faces were detected in the photograph but are not accepted.
    oid, _ = finalize(store, [[("existing", a), ("exclude",), ("exclude",)]])
    assert counts(store, oid) == [[1]]


def test_case_03_counts_are_per_photograph_not_per_event(store):
    a, b, c = people(store)
    oid, _ = finalize(store, [[("existing", a), ("existing", b), ("existing", c)], [("new", "Fourth")]])
    assert sorted(counts(store, oid)) == [[1], [3, 3, 3]]
    assert len(store.get_encounter_read(oid)["participant_ids"]) == 4


def test_case_04_proof_only_and_poor_accepted_faces_count(store):
    a, b, c = people(store)
    oid, _ = finalize(store, [[
        ("existing", a),
        ("existing", b, QualityStatus.BAD, "POOR_ACCEPTED"),
        ("existing", c, QualityStatus.BAD, "PROOF_ONLY"),
    ]])
    assert counts(store, oid) == [[3, 3, 3]]


def test_case_05_unresolved_faces_still_block_finalization(store):
    a, b = people(store, "AB")
    session = store.create_init_session("/managed/unresolved")
    path = "/managed/unresolved.jpg"
    store.save_init_session_media(session.session_id, [path])
    store.save_init_faces([InitFace(
        init_face_id=f"unresolved-{index}", session_id=session.session_id, group_id=f"g{index}",
        source_image=path, face=DetectedFace(FaceBox(1, 1, 10, 10, .9), .9),
        vector=tuple(float(i == index) for i in range(DIM)), quality=QualityReport(QualityStatus.GOOD, .9),
    ) for index in range(2)])
    media = [row["media_id"] for row in store.list_init_session_media(session.session_id)]
    review = store.plan_init_session_encounters(session.session_id, [media])[0]["review_id"]
    store.save_encounter_review_event(review, {"event_occasion": "Count", "time_precision": "unknown"})
    store.set_photo_review_face_decision(review, "unresolved-0", "ACCEPT_EXISTING_PERSON", person_id=a,
                                         recognition_detail={"place_seen": "Gate"})
    with pytest.raises(ValueError, match="final identity decision"):
        store.complete_encounter_identity_review(review)
    with pytest.raises(ValueError):
        store.complete_photo_review(review, "unresolved-op")
    assert detail_rows(store) == []


@pytest.mark.parametrize("client_value", [99, 0, -4, "many", None, [1], {"n": 2}])
def test_case_06_client_value_is_ignored_even_when_malformed(store, client_value):
    a, b = people(store, "AB")
    oid, _ = finalize(store, [[("existing", a), ("existing", b)]], client_count=client_value)
    assert counts(store, oid) == [[2, 2]]


def test_case_07_omitted_key_finalizes(store):
    (a,) = people(store, "A")
    oid, _ = finalize(store, [[("existing", a)]])
    assert counts(store, oid) == [[1]]


def test_case_08_two_faces_of_one_person_both_count(store):
    (a,) = people(store, "A")
    oid, _ = finalize(store, [[("existing", a), ("existing", a)]])
    assert counts(store, oid) == [[2, 2]]
    assert store.get_encounter_read(oid)["participant_ids"] == [a]


def test_case_09_attach_media_counts_only_new_photographs(store):
    a, b, c = people(store)
    oid, _ = finalize(store, [[("existing", a), ("existing", b)]])
    before = detail_rows(store)
    finalize(store, [[("existing", a), ("existing", b), ("existing", c)], [("existing", c)]], target=oid)
    after = detail_rows(store)
    assert [row for row in after if row in before] == before
    assert sorted(counts(store, oid)) == [[1], [2, 2], [3, 3, 3]]


def test_case_10_later_corrections_leave_rows_byte_identical(store):
    a, b, c = people(store)
    spare = store.create_person("Spare").person_id
    oid, _ = finalize(store, [[("existing", a), ("existing", b), ("existing", c)]])
    before = detail_rows(store)

    def revision():
        return store.get_encounter_read(oid)["revision"]

    def pair(first, second):
        return {"first_person_id": first, "second_person_id": second, "disposition": "EXCLUDE"}

    store.correct_encounter(oid, "add", expected_revision=revision(),
                            participant_correction={"action": "ADD", "person_id": spare},
                            relations=[pair(spare, other) for other in (a, b, c)])
    assert detail_rows(store) == before
    store.correct_encounter(oid, "remove", expected_revision=revision(),
                            participant_correction={"action": "REMOVE", "person_id": spare})
    assert detail_rows(store) == before
    other = store.create_person("Other").person_id
    store.correct_encounter(oid, "reassign", expected_revision=revision(),
                            participant_correction={"action": "REASSIGN", "person_id": c, "to_person_id": other},
                            relations=[pair(other, a), pair(other, b)])
    assert detail_rows(store) == before

    # Removing a photographed participant revises presence and retains the accepted face.
    assert store.list_person_encounter_media(b)
    store.correct_encounter(oid, "remove-photographed", expected_revision=revision(),
                            participant_correction={"action": "REMOVE", "person_id": b})
    assert detail_rows(store) == before
    assert set(store.get_encounter_read(oid)["participant_ids"]) == {a, other}
    (face_id,) = (row["embedding_id"] for row in before if row["person_id"] == b)
    assert store.get_embedding_lifecycle(face_id)["canonical_person_id"] == b

    store.archive_person(b, "archive-b")
    assert detail_rows(store) == before
    store.restore_person(b, "restore-b")
    assert detail_rows(store) == before
    assert counts(store, oid) == [[3, 3, 3]]


def test_case_10_normalized_person_merge_preserves_both_accepted_face_rows(store):
    source, survivor = people(store, "AB")
    oid, _ = finalize(store, [[("existing", source), ("existing", survivor)]])
    assert set(store.get_encounter_read(oid)["participant_ids"]) == {source, survivor}
    assert counts(store, oid) == [[2, 2]]
    before = detail_rows(store)

    IdentityMergeService(store).execute(source, survivor, "merge-participants")
    assert detail_rows(store) == before
    assert store.resolve_canonical_person_id(source) == survivor
    assert store.get_encounter_read(oid)["participant_ids"] == [survivor]


def test_case_10_face_deletion_and_restore_preserve_rows_until_erasure(store):
    a, b = people(store, "AB")
    oid, _ = finalize(store, [[("existing", a), ("existing", b)]])
    assert counts(store, oid) == [[2, 2]]
    before = detail_rows(store)
    (face_id,) = (row["embedding_id"] for row in before if row["person_id"] == a)

    store.delete_embedding(face_id, "delete-face")
    assert detail_rows(store) == before
    assert store.get_embedding_lifecycle(face_id)["deleted_at"] is not None

    store.restore_deleted_embedding(face_id, "restore-face")
    assert detail_rows(store) == before
    assert store.get_embedding_lifecycle(face_id)["deleted_at"] is None

    store.delete_embedding(face_id, "delete-again-before-erasure")
    assert detail_rows(store) == before
    store.permanently_delete_embedding(face_id, "erase-face")
    assert detail_rows(store) == [row for row in before if row["embedding_id"] != face_id]
    assert store.get_embedding_lifecycle(face_id)["erased_at"] is not None
    with pytest.raises(KeyError, match="face was erased"):
        store.restore_deleted_embedding(face_id, "restore-erased-face")


@pytest.mark.parametrize(
    ("delete_method", "historical_count"),
    [("soft_delete_person", 0), ("permanently_delete_person", 99)],
)
def test_case_10_person_tombstone_and_restore_preserve_historical_rows(store, delete_method, historical_count):
    a, b = people(store, "AB")
    oid, _ = finalize(store, [[("existing", a), ("existing", b)]])
    # Model a count written before M1 alongside a computed count on the same photograph.
    with store._connect() as conn:
        conn.execute("UPDATE recognition_details SET individual_count = ? WHERE person_id = ?", (historical_count, a))
    assert sorted(counts(store, oid)[0]) == sorted([historical_count, 2])
    before = detail_rows(store)

    getattr(store, delete_method)(a, "tombstone-person")
    assert detail_rows(store) == before
    assert store.get_person_lifecycle(a)["lifecycle_status"] == "DELETED"

    store.restore_person(a, "restore-tombstone")
    assert detail_rows(store) == before
    assert store.get_person_lifecycle(a)["lifecycle_status"] == "ACTIVE"


LEGACY_DETAIL = (
    "INSERT INTO recognition_details(detail_id, embedding_id, person_id, image_id, name, decision, "
    "seen_date, seen_time, place_seen, individual_count, event_occasion, created_at) "
    "VALUES (?, 'legacy-embedding', 'legacy-person', 'legacy.jpg', 'Legacy', 'existing', "
    "'2026-01-01', '10:00', 'Gate', ?, 'Visit', '2026-01-01T00:00:00+00:00')"
)
DETAIL_VERSIONS = [m.to_version for m in _schema_migrations() if m.to_version < _schema_migrations()[-1].to_version]


def _insert_minimal(conn, table, **values):
    """Insert a row valid at any schema version by filling required columns."""
    for column in conn.execute(f"PRAGMA table_info({table})").fetchall():
        name, kind, required, default = column[1], str(column[2]).upper(), column[3], column[4]
        if name in values or not required or default is not None:
            continue
        values[name] = 0 if kind in {"INTEGER", "REAL"} else "2026-01-01T00:00:00+00:00"
    conn.execute(f"INSERT INTO {table}({','.join(values)}) VALUES ({','.join('?' * len(values))})",
                 tuple(values.values()))


def stored_counts(path):
    with sqlite3.connect(path) as conn:
        return dict(conn.execute("SELECT detail_id, individual_count FROM recognition_details ORDER BY detail_id"))


@pytest.mark.parametrize("version", DETAIL_VERSIONS)
def test_case_11_upgrade_from_each_schema_preserves_stored_values(tmp_path, version):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as conn:
        conn.row_factory = sqlite3.Row
        for migration in _schema_migrations():
            if migration.to_version > version:
                break
            migration.apply(conn)
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'recognition_details'").fetchone() is None:
            pytest.skip("recognition_details does not exist at this schema version")
        _insert_minimal(conn, "persons", person_id="legacy-person", name="Legacy", metadata="{}")
        _insert_minimal(conn, "embeddings", embedding_id="legacy-embedding", person_id="legacy-person",
                        vector=b"\x00" * (4 * DIM))
        for value in (0, 7, 99):
            conn.execute(LEGACY_DETAIL, (f"legacy-{value}", value))
    upgraded = sqlite_store.SQLiteIdentityStore(path, embedding_dim=DIM)
    upgraded.initialize()
    upgraded.initialize()
    assert stored_counts(path) == {"legacy-0": 0, "legacy-7": 7, "legacy-99": 99}


def test_case_11_backup_restore_preserves_stored_values(store, tmp_path):
    (a,) = people(store, "A")
    finalize(store, [[("existing", a)]])
    with store._connect() as conn:
        template = dict(conn.execute("SELECT * FROM recognition_details").fetchone())
        for value in (0, 7):
            row = dict(template, detail_id=f"historic-{value}", individual_count=value)
            conn.execute(f"INSERT INTO recognition_details({','.join(row)}) VALUES ({','.join('?' * len(row))})",
                         tuple(row.values()))
    before = stored_counts(store.db_path)
    service = BackupService(store.db_path, tmp_path / "backups")
    record = service.create_backup()
    finalize(store, [[("existing", a), ("new", "Later")]])
    assert stored_counts(store.db_path) != before
    service.restore_backup(record.backup_id, str(uuid.uuid4()))
    restored = sqlite_store.SQLiteIdentityStore(store.db_path, embedding_dim=DIM)
    restored.initialize()
    assert stored_counts(store.db_path) == before
    assert {0, 1, 7} == set(before.values())


def test_case_12_failure_after_detail_insert_rolls_back_everything(store):
    a, b = people(store, "AB")
    session = store.create_init_session("/managed/atomic")
    path = "/managed/atomic.jpg"
    store.save_init_session_media(session.session_id, [path])
    store.save_init_faces([InitFace(
        init_face_id=f"atomic-{index}", session_id=session.session_id, group_id=f"g{index}",
        source_image=path, face=DetectedFace(FaceBox(1, 1, 10, 10, .9), .9),
        vector=tuple(float(i == index) for i in range(DIM)), quality=QualityReport(QualityStatus.GOOD, .9),
    ) for index in range(2)])
    media = [row["media_id"] for row in store.list_init_session_media(session.session_id)]
    review = store.plan_init_session_encounters(session.session_id, [media])[0]["review_id"]
    store.save_encounter_review_event(review, {"event_occasion": "Count", "time_precision": "unknown"})
    for index, person in enumerate((a, b)):
        store.set_photo_review_face_decision(review, f"atomic-{index}", "ACCEPT_EXISTING_PERSON",
                                             person_id=person, recognition_detail={"place_seen": "Gate"})
    for candidate in store.complete_encounter_identity_review(review)["relation_candidates"]:
        store.set_encounter_relation_decision(review, candidate["first_ref"], candidate["second_ref"], "INCLUDE")

    def snapshot():
        with store._connect() as conn:
            return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in (
                "recognition_details", "observations", "operation_journal", "relationship_evidence",
                "embeddings", "observation_face_assignments")}

    before = snapshot()
    with patch("sentriface.storage.sqlite_store._replace_graph_projection", side_effect=RuntimeError("graph failure")):
        with pytest.raises(RuntimeError, match="graph failure"):
            store.complete_photo_review(review, "atomic-op")
    assert snapshot() == before
    store.complete_photo_review(review, "atomic-op")
    assert counts(store) == [[2, 2]]


def test_case_13_reference_only_creates_no_detail_row(tmp_path):
    import cv2
    import numpy as np
    from sentriface.cli import build_dev_engine

    engine = build_dev_engine(tmp_path / "data")
    engine.initialize()
    person = engine.store.create_person("Reference owner")
    image = tmp_path / "reference.png"
    canvas = np.full((160, 160, 3), 140, dtype=np.uint8)
    cv2.rectangle(canvas, (35, 35), (125, 125), (220, 220, 220), -1)
    cv2.circle(canvas, (62, 70), 7, (20, 20, 20), -1)
    cv2.circle(canvas, (98, 70), 7, (20, 20, 20), -1)
    cv2.ellipse(canvas, (80, 100), (28, 12), 0, 0, 180, (20, 20, 20), 2)
    cv2.imwrite(str(image), canvas)
    actor = {"username": "tester"}

    def rows():
        with engine.store._connect() as conn:
            return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    for table in ("recognition_details", "observations", "relationship_evidence")}

    before = rows()
    review = engine.prepare_reference_review(image, person.person_id)
    result = engine.confirm_reference(review["review_id"], person.person_id, "ref-confirm",
                                      no_context_acknowledged=True, recognition_state="GOOD", actor=actor)
    (reference_id,) = result["created_reference_ids"]
    assert rows() == before
    engine.set_reference_active(reference_id, person.person_id, False, "ref-retire", actor=actor)
    engine.set_reference_active(reference_id, person.person_id, True, "ref-restore", actor=actor)
    assert rows() == before == dict(before, recognition_details=0)


class _Server:
    def __init__(self, tmp_path):
        self.server = create_server(port=0, data_dir=tmp_path / "data", runtime="dev", debug=False)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.cookie = bootstrap_admin_cookie(self.server)

    def request(self, method, path, payload=None):
        headers = {"X-SentriFace-Session": self.server.session_token, "Cookie": self.cookie}
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=20)
        try:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read().decode("utf-8"))
        finally:
            connection.close()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


PERSON = {"name": "Compat", "rank": "Visitor", "country": "India", "importance": "Regular", "added_by": "x",
          "seen_date": "2026-09-23", "seen_time": "10:00", "place_seen": "Office", "event_occasion": "Visit"}


@pytest.mark.parametrize("extra", [{}, {"individual_count": 99}, {"individual_count": "many"},
                                   {"individual_count": -1}, {"individual_count": None}])
def test_cases_06_07_person_create_api_accepts_and_discards_client_value(tmp_path, extra):
    api = _Server(tmp_path)
    try:
        status, created = api.request("POST", "/api/person-create",
                                      {**PERSON, **extra, "operation_id": str(uuid.uuid4())})
        assert status == 200, created
        stored = api.server.engine.store.get_person(created["person"]["person_id"]).metadata
        assert "individual_count" not in stored["initial_observation"]
    finally:
        api.close()


def test_api_drops_client_value_from_review_detail_and_keeps_response_field(store):
    from sentriface.api_payloads import _recognition_detail
    from sentriface.api_server import _review_detail_payload

    assert "individual_count" not in _review_detail_payload({"place_seen": "Gate", "individual_count": "many"})
    a, b = people(store, "AB")
    finalize(store, [[("existing", a), ("existing", b)]])
    detail = store.list_recognition_details_for_person(a)[0]
    assert detail.individual_count == 2
    import inspect
    assert '"individual_count": detail.individual_count' in inspect.getsource(_recognition_detail)
