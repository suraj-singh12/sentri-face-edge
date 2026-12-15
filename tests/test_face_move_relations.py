from __future__ import annotations

import http.client
import json
import threading
import uuid
from contextlib import contextmanager

import cv2
import numpy as np
import pytest

from sentriface.api_server import create_server
from sentriface.correction_service import IdentityCorrectionService
from sentriface.errors import FaceMoveReviewRequired
from sentriface.graph_service import GlobalIdentityGraphService
from sentriface.integrity import ReadOnlyIntegrityChecker
from sentriface.models import DetectedFace, FaceBox, InitFace, QualityReport, QualityStatus
from sentriface.storage import sqlite_store
from tests.api_auth_helpers import SignInEachTime, clear_required_password


def finalize_move_event(store, root, dimension, people, frames, dispositions, *, name="Move Event", sighting_mentions=None):
    session = store.create_init_session(str(root))
    paths, staged = [], []
    for frame_number, frame in enumerate(frames):
        path = str(root / f"{session.session_id}-{frame_number}.jpg")
        image = np.full((48, 48, 3), 40 + 25 * frame_number, dtype=np.uint8)
        image[0, :16] = np.frombuffer(uuid.uuid4().bytes, dtype=np.uint8)[:, None]
        assert cv2.imwrite(path, image)
        paths.append(path)
        for label in frame:
            number = len(staged)
            vector = tuple(float(i == number) for i in range(dimension))
            face = InitFace(
                init_face_id=f"{session.session_id}-{number}", session_id=session.session_id,
                group_id=f"face-{number}", source_image=path,
                face=DetectedFace(FaceBox(2 + number, 2, 12, 12, .9), .9),
                vector=vector, quality=QualityReport(QualityStatus.GOOD, .9),
            )
            staged.append((label, face))
    store.save_init_session_media(session.session_id, paths)
    store.save_init_faces([face for _, face in staged])
    media_ids = [row["media_id"] for row in store.list_init_session_media(session.session_id)]
    review = store.plan_init_session_encounters(session.session_id, [media_ids])[0]["review_id"]
    store.save_encounter_review_event(review, {"event_occasion": name, "time_precision": "unknown"})
    for label, face in staged:
        store.set_photo_review_face_decision(
            review, face.init_face_id, "ACCEPT_EXISTING_PERSON", person_id=people[label],
            recognition_detail={"individual_count": 8},
            mentioned_person_ids=(sighting_mentions or {}).get(label),
        )
    candidates = store.complete_encounter_identity_review(review)["relation_candidates"]
    by_refs = {frozenset(f"person:{people[label]}" for label in pair): choice
               for pair, choice in dispositions.items()}
    assert len(candidates) == len(by_refs)
    for pair in candidates:
        first, second = pair["first_ref"], pair["second_ref"]
        store.set_encounter_relation_decision(review, first, second, by_refs[frozenset((first, second))])
    result = store.complete_photo_review(review, str(uuid.uuid4()))
    return result["observation_id"], result["embedding_assignments"][staged[0][1].init_face_id]


@pytest.fixture
def setup(tmp_path):
    store = sqlite_store.SQLiteIdentityStore(tmp_path / "identity.db", embedding_dim=6)
    store.initialize()
    people = {name: store.create_person(name).person_id for name in "ABCD"}
    return store, tmp_path, 6, people


def pair(people, labels, disposition):
    return {"first_person_id": people[labels[0]], "second_person_id": people[labels[1]],
            "disposition": disposition}


def effective_relations(store, people, oid):
    names = {pid: name for name, pid in people.items()}
    return {"".join(sorted((names[row["first_person_id"]], names[row["second_person_id"]]))):
            (row["disposition"], row["support"])
            for row in store.get_encounter_read(oid)["relations"]}


def snapshot(store):
    with store._connect() as db:
        tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
                  if not row[0].startswith(("sqlite_", "app_", "auth_", "operation_journal"))]
        authority = {table: sorted(repr(tuple(row)) for row in db.execute(f'SELECT * FROM "{table}"'))
                     for table in tables}
    return authority, store.get_global_graph_projection(), store.get_graph_revision()


def supplied(preview, disposition):
    return {"revision": preview["revision"], "decisions": [
        {**{key: pair[key] for key in ("first_person_id", "second_person_id")},
         "observation_id": event["observation_id"], "disposition": disposition}
        for event in preview["affected_events"] for pair in event["unresolved_pairs"]
    ]}


@pytest.mark.parametrize(("prior", "expected"), [
    ("INCLUDE", {"AC": ("INCLUDE", "SHARED_FRAME")}),
    ("EXCLUDE", {"AC": ("EXCLUDE", "SHARED_FRAME")}),
])
def test_inherits_both_dispositions_preserving_evidence_and_history(setup, prior, expected):
    store, _, _, people = setup
    oid, embedding = finalize_move_event(*setup, ["BA"], {"AB": prior})
    other, _ = finalize_move_event(*setup, ["AB"], {"AB": "INCLUDE"})
    store.create_note(people["A"], "Synthetic mention", "note-ab", mentioned_person_ids=[people["B"]])
    store.create_manual_association(people["A"], people["B"], "manual-ab")
    store.update_person_preferences(people["B"], "representative", representative_embedding_id=embedding)
    independent = store.get_connection_evidence(people["A"], people["B"])
    with store._connect() as db:
        raw = tuple(db.execute("SELECT * FROM recognition_details ORDER BY detail_id"))
        assert raw and all(row["individual_count"] == 2 for row in raw)  # client 8 is ignored
        predecessor = db.execute("SELECT decision_id FROM encounter_relation_decisions WHERE observation_id=?", (oid,)).fetchone()[0]
    baseline = snapshot(store)
    preview = store.preview_move_face(embedding, people["C"])
    assert snapshot(store) == baseline
    assert [e["observation_id"] for e in preview["affected_events"]] == [oid]
    assert preview["affected_events"][0]["unresolved_pairs"] == []
    resolution = supplied(preview, None)
    moved = store.move_face(embedding, people["C"], "move-ab", relation_resolution=resolution)
    updated = snapshot(store)
    assert moved == store.move_face(embedding, people["C"], "move-ab", relation_resolution=resolution)
    assert snapshot(store) == updated
    with pytest.raises(KeyError, match="Operation ID already exists"):
        store.move_face(embedding, people["D"], "move-ab", relation_resolution=resolution)
    assert effective_relations(store, people, oid) == expected
    assert {s.observation_id for s in store.list_person_sightings(people["B"])} == {other}
    assert {s.observation_id for s in store.list_person_sightings(people["C"])} == {oid}
    assert store.list_person_encounter_media(people["C"])
    assert store.current_embedding_person_ids([embedding]) == {embedding: people["C"]}
    assert not any(item.embedding_id == embedding for item in store.list_embeddings_for_person(people["B"]))
    for evidence in independent:
        if evidence.source_entity_id != oid:
            assert evidence in store.get_connection_evidence(people["A"], people["B"])
    with store._connect() as db:
        assert tuple(db.execute("SELECT * FROM recognition_details ORDER BY detail_id")) == raw
        assert not json.loads(db.execute("SELECT metadata FROM persons WHERE person_id=?", (people["B"],)).fetchone()[0]).get("representative_embedding_id")
        original = db.execute("SELECT active, disposition FROM encounter_relation_decisions WHERE decision_id=?", (predecessor,)).fetchone()
        assert tuple(original) == (0, prior)
        inherited = db.execute("SELECT supersedes_decision_id FROM encounter_relation_decisions WHERE observation_id=? AND active=1", (oid,)).fetchone()
        assert inherited[0] == predecessor
    graph = store.get_global_graph_projection()
    store.rebuild_graph_projection("rebuild-after-move")
    assert store.get_global_graph_projection() == graph
    assert not ReadOnlyIntegrityChecker(store.db_path).run().findings


@pytest.mark.parametrize(("frames", "before", "after"), [
    (["B"], {}, {}),
    (["BC"], {"BC": "INCLUDE"}, {}),
    (["BC"], {"BC": "EXCLUDE"}, {}),
    (["BAC"], {"AB": "INCLUDE", "AC": "INCLUDE", "BC": "EXCLUDE"}, {"AC": ("INCLUDE", "SHARED_FRAME")}),
    (["BAC"], {"AB": "EXCLUDE", "AC": "EXCLUDE", "BC": "INCLUDE"}, {"AC": ("EXCLUDE", "SHARED_FRAME")}),
    (["BAC", "BC"], {"AB": "INCLUDE", "AC": "INCLUDE", "BC": "EXCLUDE"},
     {"AB": ("INCLUDE", "SAME_ENCOUNTER_ONLY"), "AC": ("INCLUDE", "SHARED_FRAME"), "BC": ("EXCLUDE", "SHARED_FRAME")}),
])
def test_fully_determined_moves(setup, frames, before, after):
    store, _, _, people = setup
    oid, embedding = finalize_move_event(*setup, frames, before)
    assert not store.preview_move_face(embedding, people["C"])["affected_events"][0]["unresolved_pairs"]
    store.move_face(embedding, people["C"], "auto-move")
    assert effective_relations(store, people, oid) == after
    with store._connect() as db:
        active = db.execute("SELECT disposition, support FROM encounter_relation_decisions WHERE observation_id=? AND active=1", (oid,))
        assert sorted(tuple(row) for row in active) == sorted(after.values())
    assert all(edge.source_person_id != edge.target_person_id for edge in store.get_global_graph_projection().connections)


@pytest.mark.parametrize(("frames", "old_ab", "old_ac", "chosen"), [
    (["BAC"], "INCLUDE", "EXCLUDE", "INCLUDE"),
    (["BAC", "B"], "EXCLUDE", "INCLUDE", "EXCLUDE"),
])
def test_conflicts_with_existing_target_require_a_choice(setup, frames, old_ab, old_ac, chosen):
    store, _, _, people = setup
    oid, embedding = finalize_move_event(*setup, frames, {"AB": old_ab, "AC": old_ac, "BC": "EXCLUDE"})
    unchanged = snapshot(store)
    preview = store.preview_move_face(embedding, people["C"])
    unresolved, = preview["affected_events"][0]["unresolved_pairs"]
    assert (unresolved["existing_disposition"], unresolved["inherited_disposition"]) == (old_ac, old_ab)
    with pytest.raises(FaceMoveReviewRequired):
        IdentityCorrectionService(GlobalIdentityGraphService(store)).move_face(embedding, people["C"], "needs-choice")
    assert snapshot(store) == unchanged
    assert store.get_operation("needs-choice")["status"] == "FAILED"
    resolution = supplied(preview, chosen)
    result = store.move_face(embedding, people["C"], "confirmed", relation_resolution=resolution)
    assert store.move_face(embedding, people["C"], "confirmed", relation_resolution=resolution) == result
    altered = supplied(preview, old_ac)
    with pytest.raises(KeyError, match="Operation ID already exists"):
        store.move_face(embedding, people["C"], "confirmed", relation_resolution=altered)
    after = effective_relations(store, people, oid)
    assert after["AC"][0] == chosen
    if len(frames) == 2:
        assert after["AB"][0] == old_ab and after["BC"][0] == "EXCLUDE"
    else:
        assert set(after) == {"AC"}


@pytest.mark.parametrize(("presence", "prior"), [("second face", "INCLUDE"), ("explicit attendance", "EXCLUDE")])
def test_retained_source_keeps_its_pair_and_new_bc_needs_choice(setup, presence, prior):
    store, _, _, people = setup
    frames = ["BA", "B"] if presence == "second face" else ["BA"]
    oid, embedding = finalize_move_event(*setup, frames, {"AB": prior})
    if presence == "explicit attendance":
        for action in ("REMOVE", "ADD"):
            store.correct_encounter(
                oid, f"{action}-attendance", expected_revision=store.get_encounter_read(oid)["revision"],
                participant_correction={"action": action, "person_id": people["B"]},
                relations=[pair(people, "AB", prior)] if action == "ADD" else None,
            )
    preview = store.preview_move_face(embedding, people["C"])
    unresolved, = preview["affected_events"][0]["unresolved_pairs"]
    assert {unresolved["first_person_id"], unresolved["second_person_id"]} == {people["B"], people["C"]}
    assert unresolved["existing_disposition"] is None and unresolved["inherited_disposition"] is None
    resolution = supplied(preview, "EXCLUDE")
    with pytest.raises(ValueError, match="duplicate"):
        store.move_face(embedding, people["C"], "duplicate", relation_resolution={
            **resolution, "decisions": resolution["decisions"] * 2,
        })
    with pytest.raises(ValueError, match="Only unresolved"):
        store.move_face(embedding, people["C"], "extraneous", relation_resolution={
            **resolution, "decisions": [*resolution["decisions"], {"observation_id": oid, **pair(people, "AC", "INCLUDE")}],
        })
    store.move_face(embedding, people["C"], "confirm-bc", relation_resolution=resolution)
    assert {name: value[0] for name, value in effective_relations(store, people, oid).items()} == {
        "AB": prior, "AC": prior, "BC": "EXCLUDE",
    }


def test_missing_modern_decision_is_never_implicit_include(setup):
    store, _, _, people = setup
    oid, embedding = finalize_move_event(*setup, ["BA"], {"AB": "EXCLUDE"})
    # Represent a previously inconsistent modern Event with no saved pair.
    with store._connect() as db:
        db.execute("DELETE FROM encounter_relation_decisions WHERE observation_id=?", (oid,))
    preview = store.preview_move_face(embedding, people["C"])
    missing, = preview["affected_events"][0]["unresolved_pairs"]
    assert missing["inherited_disposition"] is None
    assert {missing["first_person_id"], missing["second_person_id"]} == {people["A"], people["C"]}
    with pytest.raises(FaceMoveReviewRequired):
        store.move_face(embedding, people["C"], "no-invented-relation")


def test_multi_event_preview_revision_and_atomic_rollback(setup, monkeypatch):
    store, _, _, people = setup
    first, embedding = finalize_move_event(*setup, ["BA"], {"AB": "INCLUDE"}, name="Event one")
    second, reused = finalize_move_event(*setup, ["BAC"], {
        "AB": "INCLUDE", "AC": "EXCLUDE", "BC": "EXCLUDE",
    }, name="Event two")
    assert embedding == reused
    old_preview = store.preview_move_face(embedding, people["C"])
    assert {e["observation_id"] for e in old_preview["affected_events"]} == {first, second}
    store.correct_encounter(first, "edit-event", expected_revision=store.get_encounter_read(first)["revision"],
                            event_details={"place_seen": "Changed"})
    before = snapshot(store)
    service = IdentityCorrectionService(GlobalIdentityGraphService(store))
    with pytest.raises(FaceMoveReviewRequired, match="changed"):
        service.move_face(embedding, people["C"], "stale", relation_resolution=supplied(old_preview, "INCLUDE"))
    assert snapshot(store) == before
    assert store.get_operation("stale")["status"] == "FAILED"

    preview = store.preview_move_face(embedding, people["C"])
    resolution = supplied(preview, "INCLUDE")
    real = sqlite_store._recalculate_observation_evidence
    called = []

    def fail_second(conn, oid, op, source, **options):
        called.append(oid)
        result = real(conn, oid, op, source, **options)
        if len(called) == 2:
            raise RuntimeError("Synthetic second Event failure")
        return result

    with monkeypatch.context() as patch:
        patch.setattr(sqlite_store, "_recalculate_observation_evidence", fail_second)
        with pytest.raises(RuntimeError, match="second Event"):
            service.move_face(embedding, people["C"], "fail-second", relation_resolution=resolution)
    assert set(called) == {first, second}
    assert snapshot(store) == before
    assert store.get_operation("fail-second")["status"] == "FAILED"
    with pytest.raises(RuntimeError, match="FAILED and cannot be retried"):
        service.move_face(embedding, people["C"], "fail-second", relation_resolution=resolution)
    moved = service.move_face(embedding, people["C"], "retry-new-id", relation_resolution=resolution)
    assert set(moved["affected_observation_ids"]) == {first, second}
    assert all(effective_relations(store, people, event)["AC"][0] == "INCLUDE" for event in [first, second])



def test_successive_moves_reconcile_all_events_before_graph_validation(setup, monkeypatch):
    store, _, _, people = setup
    first, embedding = finalize_move_event(*setup, ["BA"], {"AB": "INCLUDE"})
    second, reused = finalize_move_event(*setup, ["B", "A"], {"AB": "INCLUDE"})
    assert embedding == reused
    events = {first: "SHARED_FRAME", second: "SAME_ENCOUNTER_ONLY"}

    before, _, _ = snapshot(store)
    moves = []
    for source, target in ("BC", "CD"):
        preview = store.preview_move_face(embedding, people[target])
        assert {event["observation_id"] for event in preview["affected_events"]} == set(events)
        assert all(not event["unresolved_pairs"] for event in preview["affected_events"])
        resolution = supplied(preview, None)
        operation = f"successive-{source}-{target}"
        if source == "C":
            before_failure = snapshot(store)
            validate = sqlite_store._validate_graph_projection

            def reject_final_projection(conn):
                assert validate(conn)["valid"]
                active = conn.execute(
                    "SELECT source_entity_id, source_person_id, target_person_id FROM relationship_evidence "
                    "WHERE evidence_type='CO_OBSERVED' AND active=1",
                ).fetchall()
                assert {row["source_entity_id"] for row in active} == set(events)
                assert all({row["source_person_id"], row["target_person_id"]} == {people["A"], people["D"]}
                           for row in active)
                return {"valid": False, "errors": ["Synthetic final validation failure"]}

            with monkeypatch.context() as patch:
                patch.setattr(sqlite_store, "_validate_graph_projection", reject_final_projection)
                service = IdentityCorrectionService(GlobalIdentityGraphService(store))
                with pytest.raises(RuntimeError, match="final validation failure"):
                    service.move_face(embedding, people[target], "successive-failed", relation_resolution=resolution)
            assert snapshot(store) == before_failure
            assert store.get_operation("successive-failed")["status"] == "FAILED"

        result = store.move_face(embedding, people[target], operation, relation_resolution=resolution)
        moves.append((target, operation, resolution, result))
        assert result["source_person_id"] == people[source]
        assert result["target_person_id"] == people[target]
        assert result["raw_owner_person_id"] == people["B"]
        assert result["graph_evidence_count"] == len(events)
        assert store.current_embedding_person_ids([embedding]) == {embedding: people[target]}
        for oid, support in events.items():
            detail = store.get_encounter_read(oid)
            assert set(detail["participant_ids"]) == {people["A"], people[target]}
            assert effective_relations(store, people, oid) == {f"A{target}": ("INCLUDE", support)}
        assert store.validate_graph_projection()["valid"]

    authority, graph, _ = snapshot(store)
    for table in ("observation_participants", "observation_face_assignments", "photo_review_faces", "recognition_details"):
        assert authority[table] == before[table]

    with store._connect() as db:
        for oid in events:
            relations = db.execute(
                "SELECT * FROM encounter_relation_decisions WHERE observation_id=?", (oid,),
            ).fetchall()
            evidence = db.execute(
                "SELECT * FROM relationship_evidence WHERE evidence_type='CO_OBSERVED' AND source_entity_id=?", (oid,),
            ).fetchall()
            assert len(relations) == len(evidence) == 3
            for index, person in enumerate("BCD"):
                pair = {people["A"], people[person]}
                relation, = [row for row in relations if {row["first_person_id"], row["second_person_id"]} == pair]
                proof, = [row for row in evidence if {row["source_person_id"], row["target_person_id"]} == pair]
                assert relation["active"] == proof["active"] == (person == "D")
                assert proof["created_operation_id"] == relation["operation_id"]
                if index:
                    assert relation["operation_id"] == moves[index - 1][1]
                if person != "D":
                    assert proof["deactivated_operation_id"] == moves[index][1]

    before_replay = snapshot(store)
    for target, operation, resolution, result in moves:
        assert store.move_face(embedding, people[target], operation, relation_resolution=resolution) == result
    assert snapshot(store) == before_replay
    assert not ReadOnlyIntegrityChecker(store.db_path).run().findings
    store.rebuild_graph_projection("rebuild-after-successive-moves")
    assert store.get_global_graph_projection() == graph


@contextmanager
def running_server(root):
    server = create_server(port=0, data_dir=root, runtime="dev", debug=False)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_face_move_http_permissions_preview_and_replay(tmp_path):
    with running_server(tmp_path / "runtime") as server:
        store = server.engine.store
        people = {name: store.create_person(name).person_id for name in "ABC"}
        oid, embedding = finalize_move_event(store, tmp_path, server.config.embedding_dim, people, ["BAC"], {
            "AB": "EXCLUDE", "AC": "INCLUDE", "BC": "EXCLUDE",
        })
        administrator, _ = server.auth.signup_initial("review-admin", "Admin", "synthetic admin test password")
        credentials = {}
        for role in ("viewer", "operator", "technician", "custodian"):
            password = f"synthetic test password {role}"
            account = server.auth.create_user(administrator, role, role, password, [role])
            clear_required_password(server, account["user_id"])
            credentials[role] = (role, password)
        cookies = SignInEachTime(server, credentials)

        def post(path, payload, role):
            host, port = server.server_address
            client = http.client.HTTPConnection(host, port, timeout=20)
            try:
                client.request("POST", path, json.dumps(payload), {
                    "Content-Type": "application/json", "X-SentriFace-Session": server.session_token,
                    "Origin": f"http://{host}:{port}", "Cookie": cookies[role],
                })
                response = client.getresponse()
                return response.status, json.loads(response.read())
            finally:
                client.close()

        preview_path, move_path = "/api/person-photo-move-preview", "/api/person-photo-move"
        fields = {"embedding_id": embedding, "target_person_id": people["C"]}
        move = {**fields, "operation_id": str(uuid.uuid4())}
        for role in ("viewer", "operator", "technician"):
            for path, request in [(preview_path, fields), (move_path, move)]:
                status, body = post(path, request, role)
                assert status == 403 and body["required_capability"] == "destroy"
        assert store.get_operation(move["operation_id"]) is None
        authority = snapshot(store)
        status, preview = post(preview_path, fields, "custodian")
        assert status == 200 and snapshot(store) == authority
        assert preview["affected_events"][0]["observation_id"] == oid
        status, body = post(move_path, move, "custodian")
        assert status == 409 and body["code"] == "face_move_review_required"
        assert snapshot(store) == authority
        assert store.get_operation(move["operation_id"])["status"] == "FAILED"
        move.update(operation_id=str(uuid.uuid4()), relation_resolution=supplied(preview, "EXCLUDE"))
        status, result = post(move_path, move, "custodian")
        assert status == 200 and result["moved"]
        assert post(move_path, move, "custodian") == (status, result)
        move["relation_resolution"]["decisions"][0]["disposition"] = "INCLUDE"
        assert post(move_path, move, "custodian")[0] == 400
        assert effective_relations(store, people, oid) == {"AC": ("EXCLUDE", "SHARED_FRAME")}


def test_canonical_target_and_active_attachment_are_revalidated(setup):
    store, root, _, people = setup
    oid, embedding = finalize_move_event(*setup, ["BA"], {"AB": "INCLUDE"})
    preview = store.preview_move_face(embedding, people["D"])
    store.execute_identity_merge(people["D"], people["C"], "merge-target")
    with pytest.raises(FaceMoveReviewRequired, match="changed"):
        store.move_face(embedding, people["D"], "stale-canonical-target", relation_resolution=supplied(preview, None))
    preview = store.preview_move_face(embedding, people["D"])

    revision = store.get_encounter_read(oid)["revision"]
    session = store.create_init_session(str(root), target_observation_id=oid, expected_revision=revision)
    path = str(root / "attach.jpg")
    assert cv2.imwrite(path, np.full((48, 48, 3), 180, dtype=np.uint8))
    store.save_init_session_media(session.session_id, [path])
    media_id = store.list_init_session_media(session.session_id)[0]["media_id"]
    store.plan_init_session_encounters(session.session_id, [[media_id]],
                                       target_observation_id=oid, expected_revision=revision)
    before = snapshot(store)
    with pytest.raises(ValueError, match="active Attach Media"):
        store.move_face(embedding, people["D"], "blocked-attachment", relation_resolution=supplied(preview, None))
    with pytest.raises(ValueError, match="active Attach Media"):
        store.preview_move_face(embedding, people["D"])
    assert snapshot(store) == before
    store.delete_init_session(session.session_id)

    preview = store.preview_move_face(embedding, people["D"])
    resolution = supplied(preview, None)
    moved = store.move_face(embedding, people["D"], "move-via-alias", relation_resolution=resolution)
    assert moved["target_person_id"] == people["C"]
    assert store.move_face(embedding, people["D"], "move-via-alias", relation_resolution=resolution) == moved
    with pytest.raises(KeyError, match="Operation ID already exists"):
        store.move_face(embedding, people["C"], "move-via-alias", relation_resolution=resolution)


@pytest.mark.parametrize("lifecycle", ["archived", "deleted"])
def test_lifecycle_change_after_preview_blocks_commit(setup, lifecycle):
    store, _, _, people = setup
    _, embedding = finalize_move_event(*setup, ["BA"], {"AB": "INCLUDE"})
    preview = store.preview_move_face(embedding, people["C"])
    if lifecycle == "archived":
        store.archive_person(people["C"], "target-archived")
    else:
        store.soft_delete_person(people["C"], "target-deleted")
    before = snapshot(store)
    with pytest.raises(KeyError, match="Unknown active person"):
        store.move_face(embedding, people["C"], "inactive-target", relation_resolution=supplied(preview, None))
    assert snapshot(store) == before
