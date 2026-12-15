from sentriface.models import WorldCollection, WorldDetailLevel, WorldGraphRequest
from sentriface.storage.sqlite_store import SQLiteIdentityStore
from tests.test_face_move_relations import finalize_move_event


def test_only_finalized_sighting_mentions_link_to_event_and_never_grant_media(tmp_path):
    store = SQLiteIdentityStore(tmp_path / "world.db", embedding_dim=6)
    store.initialize()
    people = {name: store.create_person(name).person_id for name in "ABC"}
    oid, _ = finalize_move_event(store, tmp_path, 6, people, ["AB"], {"AB": "INCLUDE"},
                                 sighting_mentions={"A": [people["C"]]})
    store.create_note(people["A"], "Same people and place", "person-note",
                      mentioned_person_ids=[people["C"]])
    store.create_manual_association(people["A"], people["C"], "manual")
    revision = store.get_graph_revision()
    a, c = sorted([people["A"], people["C"]])
    request = WorldGraphRequest(detail_level=WorldDetailLevel.EVIDENCE,
                                focus_type="RELATIONSHIP", focus_id=f"relationship:{a}:{c}")
    evidence = store.get_world_graph_v2_read(request).evidence
    notes = [item for item in evidence if item.evidence_type == "NOTE_REFERENCE"]
    assert len(notes) == 2
    assert {item.supporting_references[0]["event_id"] for item in notes} == {oid, None}
    assert all(item.supporting_references[0]["source_entity_type"] == "NOTE" for item in notes)
    assert "event_id" not in next(item.supporting_references[0] for item in evidence
                                  if item.evidence_type == "MANUAL_ASSOCIATION")
    for item in notes:
        detail = store.get_world_graph_v2_read(WorldGraphRequest(
            detail_level=WorldDetailLevel.EVIDENCE, focus_type="EVIDENCE",
            focus_id=item.evidence_id, collection=WorldCollection.MEDIA))
        assert not detail.media
        assert detail.pagination["MEDIA"].total_count == 0
    assert store.get_graph_revision() == revision
    assert people["C"] not in {person["person_id"] for person in store.get_encounter_read(oid)["participants"]}
