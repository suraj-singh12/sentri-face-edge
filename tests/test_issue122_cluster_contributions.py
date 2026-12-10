"""Issue #122 A14: bounded, read-only cluster Evidence and Event contributions collections."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from sentriface.api_server import _world_graph_v2_payload
from sentriface.graph_service import GlobalIdentityGraphService
from sentriface.models import WorldCollection, WorldDetailLevel, WorldGraphRequest, WorldReadFilter, WorldReadLimits
from sentriface.storage.sqlite_store import SQLiteIdentityStore


def _store(root: Path) -> SQLiteIdentityStore:
    store = SQLiteIdentityStore(root / "sentriface.db", embedding_dim=2)
    store.initialize()
    return store


def _observe(store, prefix, person_ids, *, observed_at, location):
    observation = store.create_observation(f"{prefix}-create", participant_ids=person_ids, observed_at=observed_at, location=location)
    store._finalize_observation_without_graph_evidence(observation.observation_id, f"{prefix}-finalize")
    GlobalIdentityGraphService(store).record_observation_evidence(observation.observation_id, f"{prefix}-evidence")
    return observation.observation_id


@pytest.fixture
def world(tmp_path):
    store = _store(tmp_path)
    alpha, bravo, charlie, delta, source = (store.create_person(name).person_id for name in ("Alpha", "Bravo", "Charlie", "Delta", "Source"))
    events = {
        "e0": _observe(store, "e0", [source, bravo], observed_at="2026-06-30T09:00:00+00:00", location="Gate"),
        "e1": _observe(store, "e1", [alpha, bravo], observed_at="2026-07-01T09:00:00+00:00", location="HQ"),
        "e2": _observe(store, "e2", [alpha, bravo, charlie], observed_at="2026-07-03T09:00:00+00:00", location="Dock"),
        "e3": _observe(store, "e3", [charlie, delta], observed_at="2026-07-02T09:00:00+00:00", location="HQ"),
    }
    GlobalIdentityGraphService(store).create_note(alpha, "Seen with them", "a14-note", mentioned_person_ids=[charlie])
    # Attribution after a merge: e0's evidence keeps its raw endpoint and resolves to Alpha.
    store.execute_identity_merge(source, alpha, "a14-merge")
    return store, {"alpha": alpha, "bravo": bravo, "charlie": charlie, "delta": delta, "source": source}, events


def _cluster(store, filters=WorldReadFilter()):
    scope = store.get_world_graph_v2_read(WorldGraphRequest(filters=filters))
    assert len(scope.clusters) == 1
    return scope, scope.clusters[0]


def _page(store, scope, cluster, collection, *, filters=WorldReadFilter(), cursor=None, limit=2):
    return store.get_world_graph_v2_read(WorldGraphRequest(
        detail_level=WorldDetailLevel.CLUSTER, focus_type="CLUSTER", focus_id=cluster.cluster_id,
        collection=collection, filters=filters, revision=scope.graph_revision, as_of=scope.as_of,
        cursor=cursor, limits=WorldReadLimits(evidence=limit, events=limit),
    ))


def _all(store, scope, cluster, collection, attribute, **kwargs):
    items, cursor, first = [], None, None
    for _ in range(20):
        page = _page(store, scope, cluster, collection, cursor=cursor, **kwargs)
        first = first or page
        items.extend(getattr(page, attribute))
        cursor = page.pagination[collection.value].next_cursor
        if cursor is None:
            return first, items
    raise AssertionError("pagination did not end")


def test_evidence_collection_pages_every_member_relationship_record_newest_first(world):
    store, ids, events = world
    scope, cluster = _cluster(store)
    first, evidence = _all(store, scope, cluster, WorldCollection.EVIDENCE, "evidence")
    page = first.pagination["EVIDENCE"]
    # The tab total is the cluster's own evidence basis; every later page is reachable.
    assert page.total_count == cluster.evidence_basis["evidence_count"] == len(evidence) == 7
    assert len({item.evidence_id for item in evidence}) == len(evidence)
    assert first.pagination["EVENTS"].total_count == 4 and first.events == ()
    keys = [(item.occurred_at, item.evidence_id) for item in evidence]
    assert [occurred for occurred, _ in keys] == sorted((occurred for occurred, _ in keys), reverse=True)
    assert {item.evidence_type for item in evidence} == {"CO_OBSERVED", "NOTE_REFERENCE"}
    merged = [item for item in evidence if ids["source"] in item.raw_endpoints]
    assert merged and all(ids["alpha"] in item.effective_endpoints and ids["source"] not in item.effective_endpoints for item in merged)
    assert all(item.supporting_references[0]["source_entity_id"] == events["e0"] for item in merged)


def test_event_contributions_list_each_co_presence_event_once_newest_first(world):
    store, ids, events = world
    scope, cluster = _cluster(store)
    first, contributing = _all(store, scope, cluster, WorldCollection.EVENTS, "events")
    assert first.pagination["EVENTS"].total_count == 4
    assert [item.event_id for item in contributing] == [events["e2"], events["e3"], events["e1"], events["e0"]]
    by_id = {item.event_id: item for item in contributing}
    assert by_id[events["e2"]].participant_summary["total_count"] == 3
    # The merged source is one effective participant with Bravo, not a second person.
    assert by_id[events["e0"]].participant_summary["total_count"] == 2
    assert first.pagination["EVIDENCE"].total_count == cluster.evidence_basis["evidence_count"]


@pytest.mark.parametrize("filters", [
    WorldReadFilter(evidence_type=("NOTE_REFERENCE",)),
    WorldReadFilter(evidence_type=("CO_OBSERVED",)),
    WorldReadFilter(date_from="2026-07-01T00:00:00+00:00"),
    WorldReadFilter(locations=("HQ",)),
    WorldReadFilter(missing_location="EXCLUDE"),
])
def test_collections_share_the_scope_of_the_cluster_relationships(world, filters):
    store, _, _ = world
    scope = store.get_world_graph_v2_read(WorldGraphRequest(filters=filters))
    for cluster in scope.clusters:
        first, evidence = _all(store, scope, cluster, WorldCollection.EVIDENCE, "evidence", filters=filters)
        assert first.pagination["EVIDENCE"].total_count == cluster.evidence_basis["evidence_count"] == len(evidence)
        relationships = _page(store, scope, cluster, WorldCollection.RELATIONSHIPS, filters=filters)
        assert sum(item.explanation.evidence_count for item in relationships.relationships) == len(evidence)
        _, contributing = _all(store, scope, cluster, WorldCollection.EVENTS, "events", filters=filters)
        co_events = {item.supporting_references[0]["source_entity_id"] for item in evidence if item.evidence_type == "CO_OBSERVED"}
        assert {item.event_id for item in contributing} == co_events


def test_cursor_is_bound_to_collection_revision_and_read_only(world):
    store, ids, _ = world
    scope, cluster = _cluster(store)
    revision = store.get_graph_revision()
    first = _page(store, scope, cluster, WorldCollection.EVIDENCE)
    cursor = first.pagination["EVIDENCE"].next_cursor
    with pytest.raises(ValueError):
        _page(store, scope, cluster, WorldCollection.EVENTS, cursor=cursor)
    assert store.get_graph_revision() == revision
    payload = _world_graph_v2_payload(first)
    assert set(payload["pagination"]) >= {"MEMBERS", "RELATIONSHIPS", "EVIDENCE", "EVENTS"}
    assert len(payload["evidence"]) == 2 and payload["events"] == []
    store.create_person("Revision change")
    with pytest.raises(ValueError, match="stale"):
        _page(store, scope, cluster, WorldCollection.EVIDENCE, cursor=cursor)


def test_archived_member_history_stays_and_an_active_only_scope_drops_it(world):
    store, ids, events = world
    store.archive_person(ids["delta"], "a14-archive")
    # Archive is an identity state, not erasure: the default scope keeps the historical node.
    scope, cluster = _cluster(store)
    _, contributing = _all(store, scope, cluster, WorldCollection.EVENTS, "events")
    assert events["e3"] in {item.event_id for item in contributing}
    members = _page(store, scope, cluster, WorldCollection.MEMBERS)
    assert {person.canonical_person_id: person.lifecycle_state for person in members.people}[ids["delta"]] == "ARCHIVED"
    # An active-only scope leaves Delta, and the Delta-only Event, out of both collections.
    active = WorldReadFilter(lifecycle=("ACTIVE",))
    scope, cluster = _cluster(store, active)
    _, contributing = _all(store, scope, cluster, WorldCollection.EVENTS, "events", filters=active)
    _, evidence = _all(store, scope, cluster, WorldCollection.EVIDENCE, "evidence", filters=active)
    assert events["e3"] not in {item.event_id for item in contributing}
    assert all(ids["delta"] not in item.effective_endpoints for item in evidence)
    assert len(evidence) == cluster.evidence_basis["evidence_count"]


def test_projection_and_other_levels_are_unchanged(world):
    store, _, _ = world
    request = WorldGraphRequest(view="EXPLORE", collection=WorldCollection.CLUSTERS, include_cluster_projection=True,
                                filters=WorldReadFilter(evidence_type=("CO_OBSERVED", "NOTE_REFERENCE"), min_relationship_strength=1))
    projection = store.get_world_graph_v2_read(request).cluster_projection
    assert set(projection.pagination) == {"MEMBERS", "RELATIONSHIPS"}
    with pytest.raises(ValueError, match="Unsupported World collection"):
        store.get_world_graph_v2_read(replace(request, collection=WorldCollection.EVIDENCE, include_cluster_projection=False))


def test_listed_below_threshold_pairs_are_not_cluster_evidence(world):
    """Only cluster-forming relationships contribute, even when a request lists weaker pairs."""
    store, _, _ = world
    strong = WorldReadFilter(min_relationship_strength=2)
    scope = store.get_world_graph_v2_read(WorldGraphRequest(filters=strong))
    for cluster in scope.clusters:
        totals = {}
        for below in (False, True):
            def page(collection, cursor=None, below=below):
                return store.get_world_graph_v2_read(WorldGraphRequest(
                    detail_level=WorldDetailLevel.CLUSTER, focus_type="CLUSTER", focus_id=cluster.cluster_id,
                    collection=collection, filters=strong, revision=scope.graph_revision, as_of=scope.as_of,
                    cursor=cursor, include_below_threshold=below, limits=WorldReadLimits(evidence=50, events=50)))
            evidence, events = page(WorldCollection.EVIDENCE), page(WorldCollection.EVENTS)
            assert evidence.pagination["EVIDENCE"].total_count == cluster.evidence_basis["evidence_count"] == len(evidence.evidence)
            totals[below] = (len(evidence.evidence), [item.event_id for item in events.events])
        assert totals[False] == totals[True]
