"""#114: canonical identity is independent of survivor lifecycle through backup/restore.

All state is built through production storage, merge, lifecycle, backup and API
authorities. Raw SQL is used only to inject deliberate corruption.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import shutil
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

from sentriface.api_server import _required_capability, create_server
from sentriface.auth import ROLE_CAPABILITIES
from sentriface.backup_service import (
    BackupError,
    BackupRestoreError,
    BackupService,
    _canonical_sha256,
    _with_manifest_fingerprint,
)
from sentriface.errors import StructuredRepairRefused
from sentriface.integrity import (
    LEGACY_CANONICAL_SURVIVOR_CONTRACT,
    ReadOnlyIntegrityChecker,
)
from sentriface.models import (
    DetectedFace, FaceBox, InitFace, MatchDecision, PendingAddition, QualityReport, QualityStatus,
)
from sentriface.secure_storage import connect_database
from sentriface.storage import sqlite_store
from sentriface.storage.sqlite_store import (
    SCHEMA_VERSION,
    SQLiteIdentityStore,
    _begin_journal_operation,
    _transition_journal_operation,
)
from sentriface.structured_repair_service import StructuredRepairService
from tests.api_auth_helpers import bootstrap_admin_cookie

ACTOR = {"user_id": "issue114-operator", "display_name": "Issue 114 Operator"}
KEY = hashlib.sha256(b"issue-114-disposable-synthetic-key").digest()
PASSPHRASE = "issue-114 synthetic passphrase"
ARTIFACTS = Path(__file__).parent / "fixtures" / "issue114"
_MEDIA_PATH = re.compile(r"[\\/](?:restored-)?media[\\/]")


def _normalized(value):
    """Replace installation-specific media paths (POSIX or Windows) at any JSON depth."""
    if isinstance(value, dict):
        return {key: _normalized(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalized(item) for item in value]
    if isinstance(value, str):
        if value[:1] in "{[":
            try:
                return json.dumps(_normalized(json.loads(value)), sort_keys=True)
            except ValueError:
                pass
        if _MEDIA_PATH.search(value):
            return "<MEDIA>"
    return value


def legacy_contract():
    """Simulate a pre-#114 build, which applied the active-only survivor rule."""
    return patch.dict(
        ReadOnlyIntegrityChecker.__init__.__kwdefaults__,
        {"canonical_survivor_contract": LEGACY_CANONICAL_SURVIVOR_CONTRACT},
    )


def open_store(root: Path, *, key: bytes | None = KEY, dim: int = 2) -> SQLiteIdentityStore:
    store = SQLiteIdentityStore(root / "identity.db", embedding_dim=dim, database_key=key)
    store.initialize()
    return store


def backups(store: SQLiteIdentityStore) -> BackupService:
    return BackupService(
        store.db_path, store.backup_dir, database_key=store.database_key, data_dir=store.db_path.parent,
    )


def invariants(store) -> set[str]:
    report = ReadOnlyIntegrityChecker(store.db_path, database_key=store.database_key).run()
    return {item.invariant_id for item in report.findings}


def add_reference(store, person, key, vector):
    image = store.db_path.parent / "media" / f"{key}.jpg"
    image.parent.mkdir(parents=True, exist_ok=True)
    image.write_bytes(f"synthetic reference {key}".encode())
    pending_id = f"{key}-0"
    store.save_pending_addition(PendingAddition(
        pending_id=pending_id, source_image=str(image), face=DetectedFace(FaceBox(1, 1, 10, 10, .99), .9),
        vector=tuple(vector), matches=[], decision=MatchDecision.UNKNOWN,
        quality=QualityReport(QualityStatus.GOOD, .9)))
    store.create_photo_review(
        key, image.name,
        [dict(face_id="face-0", staged_face_type="PENDING_ADDITION", staged_face_id=pending_id)],
        media_path=str(image), source="reference-only",
    )
    store.set_photo_review_face_decision(
        key, "face-0", "ACCEPT_EXISTING_PERSON", person_id=person.person_id,
        recognition_detail={"embedding_state": "GOOD"},
    )
    return store.add_face_to_person(
        key, person.person_id, f"add-{key}", actor=ACTOR, no_context_acknowledged=True,
    )


def add_event(store, label, people, *, sighting_note=None, mentions=()):
    frames = []
    for index, _person in enumerate(people):
        frame = store.db_path.parent / "media" / f"{label}-{index}.jpg"
        frame.parent.mkdir(parents=True, exist_ok=True)
        frame.write_bytes(f"synthetic frame {label} {index}".encode())
        frames.append(str(frame))
    session = store.create_init_session(str(store.db_path.parent / "media"))
    store.save_init_session_media(session.session_id, sorted(frames))
    faces = [
        InitFace(
            init_face_id=f"{session.session_id}-{index}", session_id=session.session_id,
            group_id=f"g{index}", source_image=frame, face=DetectedFace(FaceBox(1, 1, 10, 10, .99), .9),
            vector=(.1 + index * .13, .9 - index * .13), quality=QualityReport(QualityStatus.GOOD, .9),
        )
        for index, frame in enumerate(frames)
    ]
    store.save_init_faces(faces)
    media = [item["media_id"] for item in store.list_init_session_media(session.session_id)]
    review_id = store.plan_init_session_encounters(session.session_id, [media])[0]["review_id"]
    store.save_encounter_review_event(
        review_id, {"date": "2026-10-01", "time_precision": "unknown", "event_context": "ordinary"},
    )
    for index, (face, person) in enumerate(zip(faces, people)):
        extra = {"notes": sighting_note, "mentioned_person_ids": list(mentions)} if index == 0 and sighting_note else {}
        store.set_photo_review_face_decision(
            review_id, face.init_face_id, "ACCEPT_EXISTING_PERSON", person_id=person.person_id, **extra,
        )
    ready = store.complete_encounter_identity_review(review_id)
    for pair in ready["relation_candidates"]:
        store.set_encounter_relation_decision(review_id, pair["first_ref"], pair["second_ref"], "INCLUDE")
    return store.complete_photo_review(review_id, f"complete-{review_id}")["observation_id"]


def build_rich(store) -> dict:
    names = ("Alias One", "Intermediate", "Alias Two", "Survivor", "Companion", "Witness", "Bystander")
    p = {name: store.create_person(name) for name in names}
    add_reference(store, p["Alias One"], "ref-alias-one", (1.0, 0.0))
    add_reference(store, p["Survivor"], "ref-survivor", (0.0, 1.0))
    add_reference(store, p["Companion"], "ref-companion", (0.7, 0.7))
    events = [
        add_event(store, "e1", [p["Alias One"], p["Companion"]],
                  sighting_note="Seen near the gate", mentions=[p["Witness"].person_id]),
        add_event(store, "e2", [p["Alias Two"], p["Witness"], p["Bystander"]]),
        add_event(store, "e3", [p["Survivor"], p["Companion"]]),
    ]
    store.correct_encounter(
        events[1], "e2-correct", expected_revision=store.get_encounter_read(events[1])["revision"],
        participant_correction={"action": "REASSIGN", "person_id": p["Bystander"].person_id,
                                "to_person_id": p["Intermediate"].person_id},
    )
    store.create_note(p["Companion"].person_id, "Met @Alias Two", "note-companion",
                      mentioned_person_ids=[p["Alias Two"].person_id], actor=ACTOR)
    store.create_note(p["Survivor"].person_id, "Survivor profile note", "note-survivor", actor=ACTOR)
    store.create_manual_association(p["Survivor"].person_id, p["Witness"].person_id, "manual", actor=ACTOR)
    store.execute_identity_merge(p["Alias One"].person_id, p["Intermediate"].person_id, "merge-1", actor=ACTOR)
    store.execute_identity_merge(p["Intermediate"].person_id, p["Survivor"].person_id, "merge-2", actor=ACTOR)
    store.execute_identity_merge(p["Alias Two"].person_id, p["Survivor"].person_id, "merge-3", actor=ACTOR)
    return {"people": {name: person.person_id for name, person in p.items()}, "events": events}


def snapshot(store, ids) -> dict:
    people = ids["people"]
    survivor = people.get("Survivor") or people.get("B")
    world = store.get_world_graph_read()
    nodes = world.get("nodes") if isinstance(world, dict) else getattr(world, "nodes", [])
    node = next(
        ({k: (n if isinstance(n, dict) else n.__dict__).get(k) for k in ("lifecycle_status", "allowed_actions")}
         for n in nodes if (n if isinstance(n, dict) else n.__dict__).get("person_id") == survivor),
        None,
    )
    result = {
        "lifecycle": {name: store.get_person_lifecycle(pid)["lifecycle_status"] for name, pid in people.items()},
        "resolution": {name: store.resolve_canonical_person_id(pid) for name, pid in people.items()},
        "eligible": sorted((r.person_id, tuple(r.vector)) for r in store.list_embeddings()),
        "effective_visible": {name: store.get_effective_person(pid) is not None for name, pid in people.items()},
        "graph_valid": store.validate_graph_projection()["valid"],
        "survivor_node": node,
        "graph_edges": sorted(
            (e.canonical_source_person_id, e.canonical_target_person_id, e.evidence_count, e.evidence_types)
            for e in world.edges
        ),
    }
    if "events" in ids:
        result["events"] = {oid: sorted(store.get_encounter_read(oid)["participant_ids"]) for oid in ids["events"]}
        result["references"] = {
            name: store.list_recognition_references(pid)["active_count"]
            for name, pid in people.items() if result["lifecycle"][name] != "MERGED"
        }
    return result


def tables(store_or_path, key=KEY) -> dict[str, set[str]]:
    path = getattr(store_or_path, "db_path", store_or_path)
    with closing(connect_database(path, key, row_factory=True)) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {
            name: {json.dumps(_normalized(dict(r)), sort_keys=True, default=str)
                   for r in conn.execute(f"SELECT * FROM {name}")}
            for name in names if name != "sqlite_sequence"
        }


# Tables a later schema migration creates when an older artifact is restored (v38: Issue #122 B1).
MIGRATION_ADDED_TABLES = {"temporary_name_allocations"}


def assert_only_restore_journal_added(before: dict, after: dict) -> None:
    added_tables = set(after) - set(before)
    assert added_tables <= MIGRATION_ADDED_TABLES, added_tables
    changed = {name for name in set(before) | set(after)
               if name not in added_tables and before.get(name) != after.get(name)}
    assert changed <= {"operation_journal", "operation_journal_status_history"}, changed
    for name in changed:
        assert before[name] <= after[name], f"{name} lost or rewrote rows"
    added = {json.loads(row)["operation_type"] for row in after["operation_journal"] - before["operation_journal"]}
    assert added == {"backup.restore", "graph.projection.rebuild"}


def survivor_row(store, person_id):
    with closing(connect_database(store.db_path, store.database_key, row_factory=True)) as conn:
        row = conn.execute(
            "SELECT lifecycle_status, deleted_at, restore_until, lifecycle_changed_at, canonical_person_id "
            "FROM persons WHERE person_id=?", (person_id,),
        ).fetchone()
        return dict(row)


def simple_merge(store):
    a, b = store.create_person("Person A"), store.create_person("Person B")
    store.execute_identity_merge(a.person_id, b.person_id, "merge-a-b", actor=ACTOR)
    return a.person_id, b.person_id


def apply_state(store, survivor_id, state):
    if state in {"archived", "archived-deleted"}:
        store.archive_person(survivor_id, "archive-survivor", ACTOR)
    if state in {"deleted", "archived-deleted"}:
        store.soft_delete_person(survivor_id, "delete-survivor", ACTOR)
    if state == "expired":
        past = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()
        with patch.object(sqlite_store, "utc_now", lambda: past):
            store.soft_delete_person(survivor_id, "delete-survivor-long-ago", ACTOR)


def corrupt(store, sql, params=()):
    with closing(sqlite3.connect(store.db_path)) as conn:
        conn.execute("PRAGMA foreign_keys=OFF")
        for (name,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='persons'"
        ).fetchall():
            conn.execute(f"DROP TRIGGER {name}")
        conn.execute(sql, params)
        conn.commit()


# --- Checker contract ---------------------------------------------------------------------------

@pytest.mark.parametrize("state", ["archived", "deleted", "archived-deleted", "expired"])
@pytest.mark.parametrize("transitive", [False, True])
def test_legally_shaped_inactive_survivors_are_valid_canonical_identities(tmp_path, state, transitive):
    store = open_store(tmp_path, key=None)
    a, b = store.create_person("A"), store.create_person("B")
    if transitive:
        middle = store.create_person("Middle")
        store.execute_identity_merge(a.person_id, middle.person_id, "m1", actor=ACTOR)
        store.execute_identity_merge(middle.person_id, b.person_id, "m2", actor=ACTOR)
    else:
        store.execute_identity_merge(a.person_id, b.person_id, "m1", actor=ACTOR)
    apply_state(store, b.person_id, state)
    assert invariants(store) == set()
    assert store.resolve_canonical_person_id(a.person_id) == b.person_id
    with legacy_contract():
        assert invariants(store) == {"P11-IDENTITY-003"}
    # Graph rebuild and the clean preflight are no longer blocked by legal lifecycle.
    assert store.rebuild_graph_projection("rebuild", actor=ACTOR)["changed"] is False


@pytest.mark.parametrize("corruption,expected", [
    ("archived-without-timestamp", {"P11-IDENTITY-001", "P11-IDENTITY-003"}),
    ("deleted-without-timestamp", {"P11-IDENTITY-001", "P11-IDENTITY-003"}),
    ("active-with-timestamp", {"P11-IDENTITY-001", "P11-IDENTITY-003"}),
    ("missing-target", {"P11-IDENTITY-002"}),
    ("cycle", {"P11-IDENTITY-002"}),
])
def test_genuine_canonical_corruption_remains_reported(tmp_path, corruption, expected):
    store = open_store(tmp_path, key=None)
    a, b = simple_merge(store)
    store.archive_person(b, "archive", ACTOR)
    statements = {
        "archived-without-timestamp": ("UPDATE persons SET deleted_at=NULL WHERE person_id=?", (b,)),
        "deleted-without-timestamp": (
            "UPDATE persons SET lifecycle_status='DELETED', deleted_at=NULL WHERE person_id=?", (b,)),
        "active-with-timestamp": ("UPDATE persons SET lifecycle_status='ACTIVE' WHERE person_id=?", (b,)),
        "missing-target": ("UPDATE persons SET canonical_person_id='ghost' WHERE person_id=?", (a,)),
        "cycle": ("UPDATE persons SET lifecycle_status='MERGED', canonical_person_id=? WHERE person_id=?", (a, b)),
    }
    corrupt(store, *statements[corruption])
    assert expected <= invariants(store)


def test_unknown_survivor_contract_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        ReadOnlyIntegrityChecker(tmp_path / "x.db", canonical_survivor_contract="anything")


@pytest.mark.parametrize("state", ["archived", "deleted", "expired"])
def test_new_merge_still_requires_an_active_terminal_survivor(tmp_path, state):
    store = open_store(tmp_path, key=None)
    alias, survivor = simple_merge(store)
    apply_state(store, survivor, state)
    newcomer = store.create_person("Newcomer")
    for target in (alias, survivor):
        with pytest.raises(KeyError, match="terminal active"):
            store.preview_identity_merge(newcomer.person_id, target)
        with pytest.raises(KeyError, match="terminal active"):
            store.execute_identity_merge(newcomer.person_id, target, f"merge-{target}", actor=ACTOR)
    assert store.get_person_lifecycle(newcomer.person_id)["lifecycle_status"] == "ACTIVE"


# --- Full journey through production authorities ---------------------------------------------------

def test_rich_archived_survivor_backup_restores_without_reactivation(tmp_path):
    store = open_store(tmp_path / "source")
    ids = build_rich(store)
    survivor = ids["people"]["Survivor"]
    store.archive_person(survivor, "archive-survivor", ACTOR)
    before_snapshot = snapshot(store, ids)
    assert before_snapshot["lifecycle"]["Survivor"] == "ARCHIVED"
    assert {pid for pid, _ in before_snapshot["eligible"]} == {
        ids["people"]["Companion"], ids["people"]["Witness"]}
    assert not before_snapshot["effective_visible"]["Alias One"]
    assert before_snapshot["survivor_node"]["lifecycle_status"] == "ARCHIVED"
    assert "RESTORE" in before_snapshot["survivor_node"]["allowed_actions"]
    assert any(ids["people"]["Survivor"] in edge[:2] for edge in before_snapshot["graph_edges"])
    assert before_snapshot["references"]["Survivor"] == 2  # survivor's plus the merged alias's source
    assert invariants(store) == set()

    service = backups(store)
    record = service.create_backup(reason="archived-survivor")
    assert (record.restorable, record.integrity_status) == (True, "PASS")
    assert (record.recorded_restorable, record.recorded_integrity_status) == (True, "PASS")
    before_tables = tables(service._database_path(record.backup_id))
    exported = service.export_encrypted_backup(record.backup_id, tmp_path / "rich.sfbackup.enc", PASSPHRASE)

    # Restore in the original installation while the live state contains the archived survivor;
    # this exercises the mandatory safety backup that the old contract made impossible.
    receipt = service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert receipt["outcome"] == "COMMITTED"
    assert receipt["safety_backup_id"]

    # Fresh installation: authenticate, import and restore the encrypted artifact, then restart.
    fresh = open_store(tmp_path / "fresh")
    fresh_service = backups(fresh)
    imported = fresh_service.import_encrypted_backup(exported, PASSPHRASE)
    assert imported.restorable
    fresh_service.restore_backup(imported.backup_id, str(uuid.uuid4()), actor=ACTOR)
    fresh = open_store(tmp_path / "fresh")
    assert snapshot(fresh, ids) == before_snapshot
    assert_only_restore_journal_added(before_tables, tables(fresh))
    assert invariants(fresh) == set()

    # No R01 path, no implicit unarchive; explicit authorized unarchive is separate.
    with pytest.raises(StructuredRepairRefused):
        StructuredRepairService(fresh).prepare_restore_archived_canonical_survivor(survivor)
    assert fresh.get_person_lifecycle(survivor)["lifecycle_status"] == "ARCHIVED"
    fresh.restore_person(survivor, "explicit-unarchive", ACTOR)
    eligible = {r.person_id for r in fresh.list_embeddings()}
    assert survivor in eligible
    assert fresh.get_effective_person(ids["people"]["Alias One"]).person_id == survivor
    assert invariants(fresh) == set()


@pytest.mark.parametrize("state", ["deleted", "archived-deleted", "expired"])
def test_deleted_survivor_restores_as_tombstone_with_its_recovery_deadline(tmp_path, state):
    store = open_store(tmp_path / "source")
    alias, survivor = simple_merge(store)
    add_reference(store, store.get_person(survivor), "survivor-ref", (0.0, 1.0))
    apply_state(store, survivor, state)
    expected_row = survivor_row(store, survivor)
    assert expected_row["lifecycle_status"] == "DELETED" and expected_row["restore_until"]
    service = backups(store)
    record = service.create_backup(reason=state)
    assert record.restorable
    exported = service.export_encrypted_backup(record.backup_id, tmp_path / "d.sfbackup.enc", PASSPHRASE)
    fresh = open_store(tmp_path / "fresh")
    fresh_service = backups(fresh)
    imported = fresh_service.import_encrypted_backup(exported, PASSPHRASE)
    fresh_service.restore_backup(imported.backup_id, str(uuid.uuid4()), actor=ACTOR)
    fresh = open_store(tmp_path / "fresh")
    assert survivor_row(fresh, survivor) == expected_row
    assert fresh.resolve_canonical_person_id(alias) == survivor
    assert fresh.list_embeddings() == []
    assert fresh.get_effective_person(alias) is None
    assert invariants(fresh) == set()
    if state == "expired":
        with pytest.raises(Exception, match="Non-recoverable"):
            fresh.restore_person(survivor, "late-bin-restore", ACTOR)
        assert survivor_row(fresh, survivor) == expected_row
    else:
        fresh.restore_person(survivor, "bin-restore", ACTOR)
        assert fresh.get_person_lifecycle(survivor)["lifecycle_status"] == "ACTIVE"
        assert {r.person_id for r in fresh.list_embeddings()} == {survivor}


# --- Legacy recorded metadata -----------------------------------------------------------------------

def _legacy_blocked_backup(store, survivor_state="archived"):
    _alias, survivor = simple_merge(store)
    apply_state(store, survivor, survivor_state)
    with legacy_contract():
        record = backups(store).create_backup(reason="legacy-blocked")
    assert (record.restorable, record.integrity_status) == (False, "BLOCKED")
    return record, survivor


def test_legacy_recorded_block_authenticates_and_restores_without_manifest_rewrite(tmp_path):
    store = open_store(tmp_path)
    record, survivor = _legacy_blocked_backup(store)
    service = backups(store)
    manifest = service._backup_path(record.backup_id) / "backup.json"
    manifest_bytes = manifest.read_bytes()
    metadata = json.loads(manifest_bytes)
    assert metadata["restorable"] is False
    assert metadata["integrity"]["blocking_invariant_ids"] == ["P11-IDENTITY-003"]

    listed = next(item for item in service.list_backups() if item.backup_id == record.backup_id)
    assert (listed.restorable, listed.integrity_status) == (True, "PASS")
    assert (listed.recorded_restorable, listed.recorded_integrity_status) == (False, "BLOCKED")
    assert service.verify_backup(record.backup_id)
    result = service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert result["outcome"] == "COMMITTED"
    assert manifest.read_bytes() == manifest_bytes
    store = open_store(tmp_path)
    assert store.get_person_lifecycle(survivor)["lifecycle_status"] == "ARCHIVED"


def test_legacy_block_with_other_genuine_findings_stays_refused(tmp_path):
    store = open_store(tmp_path)
    _alias, survivor = simple_merge(store)
    store.archive_person(survivor, "archive", ACTOR)
    owner, referenced = store.create_person("Owner"), store.create_person("Referenced")
    note = store.create_note(owner.person_id, "Ref", "note", mentioned_person_ids=[referenced.person_id], actor=ACTOR)
    with store._connect() as conn:
        mention = conn.execute(
            "SELECT mention_id FROM note_mentions WHERE note_id=? AND active=1", (note.note_id,),
        ).fetchone()[0]
        _begin_journal_operation(conn, "test.issue114.drift", operation_id="drift", actor=ACTOR)
        conn.execute(
            "UPDATE relationship_evidence SET active=0, deactivated_operation_id='drift', deactivated_at=? "
            "WHERE evidence_type='NOTE_REFERENCE' AND source_entity_id=?",
            (datetime.now(timezone.utc).isoformat(), mention),
        )
        _transition_journal_operation(conn, "drift", "COMMITTED", {})
    with legacy_contract():
        record = backups(store).create_backup(reason="legacy-mixed")
    service = backups(store)
    listed = next(item for item in service.list_backups() if item.backup_id == record.backup_id)
    metadata = json.loads((service._backup_path(record.backup_id) / "backup.json").read_text())
    assert "P11-IDENTITY-003" in metadata["integrity"]["blocking_invariant_ids"]
    assert len(metadata["integrity"]["blocking_invariant_ids"]) > 1
    assert listed.restorable is False
    with pytest.raises(BackupRestoreError) as refused:
        service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert refused.value.code == "backup_not_restorable"


def test_forged_integrity_or_tampered_database_is_refused(tmp_path):
    store = open_store(tmp_path)
    record, _survivor = _legacy_blocked_backup(store)
    service = backups(store)
    manifest = service._backup_path(record.backup_id) / "backup.json"
    original = manifest.read_text()
    metadata = json.loads(original)
    forged = dict(metadata["integrity"], status="PASS", blocking_invariant_ids=[], restore_eligible=True)
    forged["fingerprint"] = _canonical_sha256({k: v for k, v in forged.items() if k != "fingerprint"})
    manifest.write_text(json.dumps(_with_manifest_fingerprint({**metadata, "integrity": forged, "restorable": True})))
    with pytest.raises(BackupError, match="integrity fingerprint is invalid"):
        service.verify_backup(record.backup_id)
    with pytest.raises(BackupRestoreError) as refused:
        service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert refused.value.code == "restore_refused"

    manifest.write_text(original)
    database = service._database_path(record.backup_id)
    data = bytearray(database.read_bytes())
    data[len(data) // 2] ^= 0x01
    database.write_bytes(bytes(data))
    with pytest.raises(BackupRestoreError) as refused:
        service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert refused.value.code == "restore_refused"


def _manifest_path(service, backup_id):
    return service._backup_path(backup_id) / "backup.json"


def _load(service, backup_id):
    return json.loads(_manifest_path(service, backup_id).read_text())


def _resign(metadata, **integrity_changes):
    """Return a manifest whose integrity block and fingerprints are self-consistent."""
    metadata = dict(metadata)
    integrity = {**metadata["integrity"], **integrity_changes}
    integrity["fingerprint"] = _canonical_sha256({k: v for k, v in integrity.items() if k != "fingerprint"})
    metadata["integrity"] = integrity
    return _with_manifest_fingerprint(metadata)


def _eligibility(service, backup_id, metadata):
    return service._current_eligibility(
        service._record_from_metadata(metadata), metadata,
        service._database_path(backup_id), use_cache=False,
    )


def _live_state(store, service):
    return tables(store), sorted(p.name for p in service.backup_dir.iterdir())


@pytest.mark.parametrize("schema", ["current", "older", "newer"])
def test_strict_reassessment_only_promotes_sole_untruncated_identity_003(tmp_path, schema):
    store = open_store(tmp_path)
    record, _survivor = _legacy_blocked_backup(store)
    offset = {"current": 0, "older": 1, "newer": -1}[schema]
    service = BackupService(store.db_path, store.backup_dir, database_key=KEY,
                            data_dir=store.db_path.parent, supported_database_version=SCHEMA_VERSION + offset)
    authentic = _load(service, record.backup_id)
    permitted = {"current": (True, "PASS"), "older": (True, "PENDING_MIGRATION"),
                 "newer": (False, "UNSUPPORTED_NEWER_SCHEMA")}[schema]
    assert _eligibility(service, record.backup_id, authentic) == permitted

    refused = {
        "empty blockers": dict(blocking_invariant_ids=[]),
        "missing blockers": "drop:blocking_invariant_ids",
        "string blockers": dict(blocking_invariant_ids="P11-IDENTITY-003"),
        "integer blockers": dict(blocking_invariant_ids=5),
        "nested blockers": dict(blocking_invariant_ids=[["P11-IDENTITY-003"]]),
        "duplicated blocker": dict(blocking_invariant_ids=["P11-IDENTITY-003", "P11-IDENTITY-003"]),
        "additional genuine blocker": dict(blocking_invariant_ids=["P11-IDENTITY-003", "P11-NOTE-003"]),
        "other blocker only": dict(blocking_invariant_ids=["P11-NOTE-003"]),
        "truncated": dict(findings_truncated=True),
        "truncated as string": dict(findings_truncated="false"),
        "missing truncation flag": "drop:findings_truncated",
        "status not BLOCKED": dict(status="ERROR"),
        "eligibility as string": dict(restore_eligible="false"),
        "zero findings": dict(finding_count=0),
        "schema mismatch": dict(schema_version=SCHEMA_VERSION - 3),
    }
    for label, change in refused.items():
        if isinstance(change, str):
            integrity = dict(authentic["integrity"])
            integrity.pop(change.split(":", 1)[1])
            metadata = _resign({**authentic, "integrity": integrity})
        else:
            metadata = _resign(authentic, **change)
        assert _eligibility(service, record.backup_id, metadata)[0] is False, label

    inconsistent = {
        "manifest says restorable": _with_manifest_fingerprint({**authentic, "restorable": True}),
        "manifest incomplete": _with_manifest_fingerprint({**authentic, "complete": False}),
        "integrity not an object": _with_manifest_fingerprint({**authentic, "integrity": ["BLOCKED"]}),
        "self-fingerprint broken": {**authentic, "integrity": {**authentic["integrity"], "finding_count": 9}},
        "manifest fingerprint stale": {**authentic, "reason": "edited without re-signing"},
        "wrong storage key": _with_manifest_fingerprint({**authentic, "storage_key_id": "other-key"}),
    }
    for label, metadata in inconsistent.items():
        assert _eligibility(service, record.backup_id, metadata)[0] is False, label

    # A clean recorded report whose manifest flag disagrees is not listed as restorable.
    clean = _resign(authentic, status="PASS", blocking_invariant_ids=[], restore_eligible=True)
    assert _eligibility(service, record.backup_id, {**clean, "restorable": False})[0] is False


def test_unauthentic_legacy_block_is_not_promoted(tmp_path):
    """A self-consistent BLOCKED block that the legacy contract would not produce."""
    store = open_store(tmp_path)
    simple_merge(store)  # survivor stays active: neither contract reports IDENTITY-003
    record = backups(store).create_backup(reason="clean")
    service = backups(store)
    forged = _with_manifest_fingerprint({**_resign(
        _load(service, record.backup_id), status="BLOCKED", restore_eligible=False,
        blocking_invariant_ids=["P11-IDENTITY-003"], finding_count=1,
    ), "restorable": False})
    _manifest_path(service, record.backup_id).write_text(json.dumps(forged))
    assert _eligibility(service, record.backup_id, forged) == (False, "VERIFICATION_FAILED")
    listed = next(r for r in service.list_backups() if r.backup_id == record.backup_id)
    assert listed.restorable is False
    with pytest.raises(BackupRestoreError) as refused:
        service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert refused.value.code == "restore_refused"


MALFORMED_MANIFESTS = {
    "blockers are an integer": lambda m: _resign(m, blocking_invariant_ids=5),
    "blockers are a mapping": lambda m: _resign(m, blocking_invariant_ids={"P11-IDENTITY-003": 1}),
    "integrity is a string": lambda m: _with_manifest_fingerprint({**m, "integrity": "BLOCKED"}),
    "manifest is a list": lambda m: ["not", "an", "object"],
    "required field missing": lambda m: {k: v for k, v in m.items() if k != "people_count"},
    "field has wrong type": lambda m: _with_manifest_fingerprint({**m, "database_version": "v37"}),
    "identity mismatch": lambda m: _with_manifest_fingerprint({**m, "backup_id": "backup_2000-01-01_00-00-00"}),
    "invalid JSON": lambda m: "{not json",
}


@pytest.mark.parametrize("label", sorted(MALFORMED_MANIFESTS))
def test_malformed_backup_is_isolated_from_healthy_backups(tmp_path, label):
    store = open_store(tmp_path)
    alias, survivor = simple_merge(store)
    store.archive_person(survivor, "archive", ACTOR)
    service = backups(store)
    healthy = service.create_backup(reason="healthy")
    damaged = service.create_backup(reason="damaged")
    with legacy_contract():
        legacy = service.create_backup(reason="legacy")
    service._eligibility_cache.clear()
    produced = MALFORMED_MANIFESTS[label](_load(service, damaged.backup_id))
    _manifest_path(service, damaged.backup_id).write_text(
        produced if isinstance(produced, str) else json.dumps(produced))

    listed = {r.backup_id: r for r in service.list_backups()}
    assert listed[healthy.backup_id].restorable
    assert listed[legacy.backup_id].restorable
    assert damaged.backup_id not in listed or listed[damaged.backup_id].restorable is False

    before = _live_state(store, service)
    operation_id = str(uuid.uuid4())
    with pytest.raises(BackupRestoreError) as refused:
        service.restore_backup(damaged.backup_id, operation_id, actor=ACTOR)
    assert refused.value.outcome == "REFUSED"
    assert _live_state(store, service) == before  # no mutation, no safety backup or staging left
    assert store.get_operation(operation_id) is None

    result = service.restore_backup(healthy.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert result["outcome"] == "COMMITTED" and result["safety_backup_id"]
    assert service.verify_backup(result["safety_backup_id"])
    store = open_store(tmp_path)
    assert store.get_person_lifecycle(survivor)["lifecycle_status"] == "ARCHIVED"
    assert store.resolve_canonical_person_id(alias) == survivor


def _flip_middle_byte_preserving_mtime(path):
    stat = path.stat()
    with path.open("r+b") as handle:
        handle.seek(stat.st_size // 2)
        value = handle.read(1)[0]
        handle.seek(stat.st_size // 2)
        handle.write(bytes([value ^ 1]))
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert path.stat().st_size == stat.st_size and path.stat().st_mtime_ns == stat.st_mtime_ns


def _listed(service, backup_id):
    return next((r for r in service.list_backups() if r.backup_id == backup_id), None)


def test_listing_cache_is_content_addressed_and_recovers(tmp_path):
    store = open_store(tmp_path)
    record, _survivor = _legacy_blocked_backup(store)
    service = backups(store)
    database = service._database_path(record.backup_id)
    manifest = _manifest_path(service, record.backup_id)
    original_db, original_manifest = database.read_bytes(), manifest.read_bytes()
    calls = []
    real = BackupService._integrity_metadata

    def counted(self, *args, **kwargs):
        calls.append(kwargs.get("survivor_contract"))
        return real(self, *args, **kwargs)

    def assert_recovered():
        database.write_bytes(original_db)
        manifest.write_bytes(original_manifest)
        calls.clear()
        assert _listed(service, record.backup_id).restorable is True
        assert len(calls) == 2  # legacy authentication + current contract, not cached
        assert _listed(service, record.backup_id).restorable is True
        assert len(calls) == 2  # unchanged content is served from the cache

    with patch.object(BackupService, "_integrity_metadata", counted):
        assert _listed(service, record.backup_id).restorable is True
        assert _listed(service, record.backup_id).restorable is True
        assert len(calls) == 2

        # Same-size in-place database change with the original mtime restored.
        _flip_middle_byte_preserving_mtime(database)
        listed = _listed(service, record.backup_id)
        assert (listed.restorable, listed.integrity_status) == (False, "VERIFICATION_FAILED")
        assert record.backup_id not in service._eligibility_cache
        with pytest.raises(BackupRestoreError):
            service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
        assert_recovered()

        # Changed manifest content with its recorded fingerprint retained.
        edited = json.loads(original_manifest)
        edited["reason"] = "edited after creation"
        manifest.write_text(json.dumps(edited))
        assert _listed(service, record.backup_id).restorable is False
        with pytest.raises(BackupRestoreError) as refused:
            service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
        assert refused.value.code == "restore_refused"
        assert_recovered()

        # Replaced database: a different authentic backup's database file.
        other = service.create_backup(reason="other")
        shutil.copyfile(service._database_path(other.backup_id), database)
        assert _listed(service, record.backup_id).restorable is False
        assert_recovered()

        # Missing and unreadable database files.
        database.unlink()
        assert _listed(service, record.backup_id).restorable is False
        database.mkdir()
        assert _listed(service, record.backup_id).restorable is False
        database.rmdir()
        assert_recovered()

        # Evaluation failure invalidates the entry; the next listing recovers.
        with patch.object(BackupService, "_evaluate_current_eligibility", side_effect=RuntimeError("boom")):
            listed = _listed(service, record.backup_id)
        assert (listed.restorable, listed.integrity_status) == (False, "REEVALUATION_FAILED")
        assert record.backup_id not in service._eligibility_cache
        assert_recovered()

        # A file changing during evaluation (digest differs afterwards) is never cached.
        service._eligibility_cache.clear()
        from sentriface import backup_service as backup_module
        digests = iter(["0" * 64])
        original_sha = backup_module._sha256_file

        def racing_sha(path):
            if Path(path) == database and calls:
                return next(digests, original_sha(path))
            return original_sha(path)

        calls.clear()
        with patch.object(backup_module, "_sha256_file", racing_sha):
            listed = _listed(service, record.backup_id)
        assert (listed.restorable, listed.integrity_status) == (False, "REEVALUATION_FAILED")
        assert record.backup_id not in service._eligibility_cache

        # Restore and import never use the listing cache.
        assert_recovered()
        calls.clear()
        service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
        assert calls.count(None) >= 1 and LEGACY_CANONICAL_SURVIVOR_CONTRACT in calls
    service.delete_backup(record.backup_id)
    service.list_backups()
    assert record.backup_id not in service._eligibility_cache


# --- Original baseline-generated artifacts ----------------------------------------------------------

BASELINE_ARTIFACTS = {
    "simple-blocked.sfbackup.enc": ("Person B", "ARCHIVED"),
    "rich-blocked.sfbackup.enc": ("Survivor", "ARCHIVED"),
    "deleted-blocked.sfbackup.enc": ("Person B", "DELETED"),
    "archived-deleted-blocked.sfbackup.enc": ("Person B", "DELETED"),
    "expired-deleted-blocked.sfbackup.enc": ("Person B", "DELETED"),
}


@pytest.mark.parametrize("artifact", sorted(BASELINE_ARTIFACTS))
def test_original_baseline_blocked_artifact_restores_unchanged(tmp_path, artifact):
    survivor_name, lifecycle = BASELINE_ARTIFACTS[artifact]
    store = open_store(tmp_path)
    service = backups(store)
    imported = service.import_encrypted_backup(ARTIFACTS / artifact, PASSPHRASE)
    assert (imported.recorded_restorable, imported.recorded_integrity_status) == (False, "BLOCKED")
    # The artifacts were made at schema v37; a later schema checks them as pending migration.
    current = "PASS" if imported.database_version == SCHEMA_VERSION else "PENDING_MIGRATION"
    assert (imported.restorable, imported.integrity_status) == (True, current)
    manifest = service._backup_path(imported.backup_id) / "backup.json"
    manifest_bytes = manifest.read_bytes()
    before = tables(service._database_path(imported.backup_id))
    service.restore_backup(imported.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert manifest.read_bytes() == manifest_bytes
    store = open_store(tmp_path)
    assert_only_restore_journal_added(before, tables(store))
    assert invariants(store) == set()
    with store._connect() as conn:
        people = {r["name"]: (r["person_id"], r["lifecycle_status"], r["canonical_person_id"])
                  for r in conn.execute("SELECT name, person_id, lifecycle_status, canonical_person_id FROM persons")}
    survivor_id, survivor_lifecycle, _ = people[survivor_name]
    assert survivor_lifecycle == lifecycle
    for name, (pid, state, _target) in people.items():
        if state == "MERGED":
            assert store.resolve_canonical_person_id(pid) == survivor_id, name
    assert survivor_id not in {r.person_id for r in store.list_embeddings()}


def test_damaged_or_wrongly_unlocked_artifact_is_refused(tmp_path):
    store = open_store(tmp_path)
    service = backups(store)
    data = (ARTIFACTS / "simple-blocked.sfbackup.enc").read_bytes()
    tampered = tmp_path / "tampered.sfbackup.enc"
    tampered.write_bytes(data[: len(data) // 2] + bytes([data[len(data) // 2] ^ 1]) + data[len(data) // 2 + 1:])
    truncated = tmp_path / "truncated.sfbackup.enc"
    truncated.write_bytes(data[:-4096])
    for path, passphrase in ((tampered, PASSPHRASE), (truncated, PASSPHRASE),
                             (ARTIFACTS / "simple-blocked.sfbackup.enc", "wrong passphrase")):
        with pytest.raises(BackupError):
            service.import_encrypted_backup(path, passphrase)
    assert service.list_backups() == []


# --- API, roles and engine recognition refresh ------------------------------------------------------

def _request(server, method, path, payload=None):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=30)
    try:
        body = json.dumps(payload).encode() if payload is not None else None
        headers = {"X-SentriFace-Session": server.session_token, "Cookie": server._test_admin_cookie}
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        return response.status, json.loads(response.read().decode())
    finally:
        connection.close()


def test_api_restore_of_legacy_blocked_backup_preserves_engine_recognition_exclusion(tmp_path):
    assert _required_capability("POST", "/api/backups/restore") == "database_restore"
    assert {role for role, caps in ROLE_CAPABILITIES.items() if "database_restore" in caps} == {"administrator"}
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="dev", debug=False)
    bootstrap_admin_cookie(server)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        store, engine = server.engine.store, server.engine
        dim = store.embedding_dim
        vector = tuple([1.0] + [0.0] * (dim - 1))
        alias, survivor = store.create_person("Alias"), store.create_person("Survivor")
        add_reference(store, survivor, "api-survivor-ref", vector)
        store.execute_identity_merge(alias.person_id, survivor.person_id, "api-merge", actor=ACTOR)
        engine.reload_after_restore()

        def searchable():
            return {match.person_id for match in engine.index.search(vector, 10)}

        assert survivor.person_id in searchable()
        status, _ = _request(server, "POST", "/api/person-archive",
                             {"person_id": survivor.person_id, "operation_id": str(uuid.uuid4())})
        assert status == 200
        assert survivor.person_id not in searchable()
        with legacy_contract():
            legacy = server.backups.create_backup(reason="legacy-archived")
        # A real upgrade starts a new process; drop the in-process listing memo
        # that the simulated pre-#114 retention pass populated.
        server.backups._eligibility_cache.clear()
        assert legacy.recorded_integrity_status == "BLOCKED"
        status, _ = _request(server, "POST", "/api/person-restore",
                             {"person_id": survivor.person_id, "operation_id": str(uuid.uuid4())})
        assert status == 200 and survivor.person_id in searchable()

        status, listed = _request(server, "GET", "/api/backups")
        entry = next(item for item in listed["backups"] if item["backup_id"] == legacy.backup_id)
        assert (entry["restorable"], entry["integrity_status"]) == (True, "PASS")
        assert (entry["recorded_restorable"], entry["recorded_integrity_status"]) == (False, "BLOCKED")

        status, payload = _request(server, "POST", "/api/backups/restore", {
            "backup_id": legacy.backup_id, "operation_id": str(uuid.uuid4()),
            "reason": "restore archived-survivor backup",
        })
        assert status == 200 and payload["restore"]["outcome"] == "COMMITTED"
        assert engine.store.get_person_lifecycle(survivor.person_id)["lifecycle_status"] == "ARCHIVED"
        assert engine.store.resolve_canonical_person_id(alias.person_id) == survivor.person_id
        assert survivor.person_id not in searchable()
        status, _ = _request(server, "POST", "/api/person-restore",
                             {"person_id": survivor.person_id, "operation_id": str(uuid.uuid4())})
        assert status == 200 and survivor.person_id in searchable()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_backup_listing_performance_with_legacy_blocked_backups(tmp_path):
    store = open_store(tmp_path)
    _legacy_blocked_backup(store)
    service = BackupService(store.db_path, store.backup_dir, retention_limit=0,
                            database_key=KEY, data_dir=store.db_path.parent)
    source = next(service._backup_path(r.backup_id) for r in service.list_backups())
    for index in range(9):
        shutil.copytree(source, store.backup_dir / f"{source.name}_{index:02d}")
        manifest = store.backup_dir / f"{source.name}_{index:02d}" / "backup.json"
        metadata = json.loads(manifest.read_text())
        metadata["backup_id"] = f"{source.name}_{index:02d}"
        manifest.write_text(json.dumps(_with_manifest_fingerprint(metadata)))
    started = time.perf_counter()
    first = service.list_backups()
    cold = time.perf_counter() - started
    started = time.perf_counter()
    second = service.list_backups()
    warm = time.perf_counter() - started
    assert len(first) == len(second) == 10 and all(item.restorable for item in second)
    print(f"issue114 listing 10 legacy-blocked backups: cold={cold * 1000:.1f}ms warm={warm * 1000:.1f}ms")
    assert warm < cold


# --- Managed manifest size contract (MAX_MANIFEST_BYTES) ------------------------------------------

def _archive_manifest(encrypted: Path, tmp_path: Path) -> tuple[int, dict]:
    import zipfile

    from sentriface.backup_crypto import decrypt_file

    plain = tmp_path / f".{uuid.uuid4().hex}.sfbackup"
    try:
        decrypt_file(encrypted, plain, PASSPHRASE)
        with zipfile.ZipFile(plain) as archive:
            info = archive.getinfo("backup.json")
            return info.file_size, json.loads(archive.read(info))
    finally:
        plain.unlink(missing_ok=True)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _directory_state(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): _sha(path)
        for path in sorted(root.rglob("*")) if path.is_file()
    }


def test_near_limit_archive_manifest_stays_importable_after_import_metadata(tmp_path):
    from sentriface import backup_service as backup_module

    artifact = ARTIFACTS / "simple-blocked.sfbackup.enc"
    artifact_digest = _sha(artifact)
    archive_size, archive_manifest = _archive_manifest(artifact, tmp_path)
    store = open_store(tmp_path / "data")
    service = backups(store)
    # The archive manifest sits exactly at the limit. The managed copy adds
    # import fields; the former pretty-printed write would have exceeded it.
    with patch.object(backup_module, "MAX_MANIFEST_BYTES", archive_size):
        imported = service.import_encrypted_backup(artifact, PASSPHRASE)
        manifest = _manifest_path(service, imported.backup_id)
        managed = json.loads(manifest.read_text(encoding="utf-8"))
        former = json.dumps(managed, indent=2, sort_keys=True) + "\n"
        assert len(former.encode("utf-8")) > archive_size
        assert manifest.stat().st_size <= archive_size
        assert managed["imported_from_backup_id"] == archive_manifest["backup_id"]
        assert managed["integrity"] == archive_manifest["integrity"]  # historical block retained
        assert managed["restorable"] is False and managed["manifest_fingerprint"] == _canonical_sha256(
            {k: v for k, v in managed.items() if k != "manifest_fingerprint"})

        listed = _listed(service, imported.backup_id)
        assert listed is not None and listed.restorable is True
        assert (listed.recorded_restorable, listed.recorded_integrity_status) == (False, "BLOCKED")
        assert service.verify_backup(imported.backup_id)
        manifest_bytes = manifest.read_bytes()
    # Restore runs under the real limit: its mandatory safety backup captures the
    # live database, whose manifest is independent of the lowered test limit.
    result = service.restore_backup(imported.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert result["outcome"] == "COMMITTED"
    assert manifest.read_bytes() == manifest_bytes
    assert service.verify_backup(result["safety_backup_id"])
    assert {r.backup_id for r in service.list_backups()} >= {imported.backup_id, result["safety_backup_id"]}
    store = open_store(tmp_path / "data")
    with store._connect() as conn:
        lifecycle = conn.execute("SELECT lifecycle_status FROM persons WHERE name='Person B'").fetchone()[0]
    assert lifecycle == "ARCHIVED"
    assert _sha(artifact) == artifact_digest


def test_oversized_final_manifest_is_refused_before_publication(tmp_path):
    from sentriface import backup_service as backup_module

    store = open_store(tmp_path / "data")
    simple_merge(store)
    seed = BackupService(store.db_path, store.backup_dir, retention_limit=0,
                         database_key=KEY, data_dir=store.db_path.parent)
    existing = [seed.create_backup(reason=f"existing-{index}") for index in range(3)]
    exported = seed.export_encrypted_backup(existing[0].backup_id, tmp_path / "x.sfbackup.enc", PASSPHRASE)
    artifact_digest = _sha(exported)
    archive_size, _ = _archive_manifest(exported, tmp_path)
    before_files = _directory_state(store.backup_dir)
    before_listing = seed.list_backups()
    # retention_limit=1 would delete existing backups if the import published.
    service = BackupService(store.db_path, store.backup_dir, retention_limit=1,
                            database_key=KEY, data_dir=store.db_path.parent)
    with patch.object(backup_module, "MAX_MANIFEST_BYTES", archive_size + 10):
        with pytest.raises(BackupError, match="exceed the safe size limit"):
            service.import_encrypted_backup(exported, PASSPHRASE, allow_duplicate=True)
    assert _directory_state(store.backup_dir) == before_files  # no orphan, staging or deletion
    assert seed.list_backups() == before_listing
    assert all(seed.verify_backup(record.backup_id) for record in existing)
    assert _sha(exported) == artifact_digest
    # Under the normal limit the same artifact imports, proving refusal was size-only.
    accepted = seed.import_encrypted_backup(exported, PASSPHRASE, allow_duplicate=True)
    assert seed.verify_backup(accepted.backup_id) and _listed(seed, accepted.backup_id) is not None


def test_oversized_created_manifest_is_refused_without_residue(tmp_path):
    from sentriface import backup_service as backup_module

    store = open_store(tmp_path / "data")
    simple_merge(store)
    service = backups(store)
    kept = service.create_backup(reason="kept")
    before = _directory_state(store.backup_dir)
    with patch.object(backup_module, "MAX_MANIFEST_BYTES", 512):
        with pytest.raises(BackupError, match="exceed the safe size limit"):
            service.create_backup(reason="too-large")
    assert _directory_state(store.backup_dir) == before
    assert [r.backup_id for r in service.list_backups()] == [kept.backup_id]


def _worst_case_import_size(metadata: dict) -> int:
    from sentriface.backup_service import _MAX_BACKUP_ID_LENGTH, _MAX_IMPORTED_AT_LENGTH, _compact_manifest_bytes

    return _compact_manifest_bytes({
        **metadata, "backup_id": "b" * _MAX_BACKUP_ID_LENGTH,
        "imported_from_backup_id": "b" * _MAX_BACKUP_ID_LENGTH,
        "imported_at": "t" * _MAX_IMPORTED_AT_LENGTH, "verified": True,
    })


def test_boundary_backup_round_trips_create_export_import_list(tmp_path):
    from sentriface import backup_service as backup_module

    store = open_store(tmp_path / "source")
    alias, survivor = simple_merge(store)
    store.archive_person(survivor, "archive", ACTOR)
    service = backups(store)
    record = service.create_backup(reason="boundary")
    manifest = _load(service, record.backup_id)
    boundary = _worst_case_import_size(manifest)
    plain_size = _manifest_path(service, record.backup_id).stat().st_size
    assert plain_size < boundary

    # Exactly at the limit with import headroom: export, recovery import into a
    # fresh installation, listing, verification and restore all succeed.
    with patch.object(backup_module, "MAX_MANIFEST_BYTES", boundary):
        exported = service.export_encrypted_backup(record.backup_id, tmp_path / "b.sfbackup.enc", PASSPHRASE)
        fresh = open_store(tmp_path / "fresh")
        fresh_service = backups(fresh)
        imported = fresh_service.import_encrypted_backup(exported, PASSPHRASE)
        assert _manifest_path(fresh_service, imported.backup_id).stat().st_size <= boundary
        listed = _listed(fresh_service, imported.backup_id)
        assert listed is not None and listed.restorable is True
        assert fresh_service.verify_backup(imported.backup_id)
        # The imported copy is itself re-exportable under the same limit.
        fresh_service.export_encrypted_backup(imported.backup_id, tmp_path / "again.sfbackup.enc", PASSPHRASE)
    restored = fresh_service.restore_backup(imported.backup_id, str(uuid.uuid4()), actor=ACTOR)
    assert restored["outcome"] == "COMMITTED"
    fresh = open_store(tmp_path / "fresh")
    assert fresh.get_person_lifecycle(survivor)["lifecycle_status"] == "ARCHIVED"
    assert fresh.resolve_canonical_person_id(alias) == survivor

    # One byte short of the import headroom: export refuses instead of
    # producing an archive whose recovery import would fail.
    with patch.object(backup_module, "MAX_MANIFEST_BYTES", boundary - 1):
        assert plain_size <= boundary - 1
        target = tmp_path / "refused.sfbackup.enc"
        before = _directory_state(store.backup_dir)
        with pytest.raises(BackupError, match="remain importable"):
            service.export_encrypted_backup(record.backup_id, target, PASSPHRASE)
        assert not target.exists() and not list(tmp_path.glob(".*.sfbackup*"))
        assert _directory_state(store.backup_dir) == before
        # The local snapshot itself still fits and remains listable/verifiable.
        assert _listed(service, record.backup_id) is not None
        assert service.verify_backup(record.backup_id)


def test_local_snapshots_are_not_blocked_by_import_headroom(tmp_path):
    """Restore safety and pre-migration backups need only fit the bounded reader."""
    from sentriface import backup_service as backup_module

    store = open_store(tmp_path / "data")
    alias, survivor = simple_merge(store)
    store.archive_person(survivor, "archive", ACTOR)
    service = backups(store)
    target = service.create_backup(reason="target")
    probe = service.restore_backup(target.backup_id, str(uuid.uuid4()), actor=ACTOR)
    probe_safety = _load(service, probe["safety_backup_id"])
    # Next safety snapshot is the same shape (same reason length); allow a few
    # bytes of count/suffix variation while staying below the import headroom.
    limit = _compact_size(probe_safety) + 8
    assert limit < _worst_case_import_size(probe_safety)

    with patch.object(backup_module, "_require_import_headroom",
                      side_effect=AssertionError("local snapshot checked import headroom")), \
            patch.object(backup_module, "MAX_MANIFEST_BYTES", limit):
        restored = service.restore_backup(target.backup_id, str(uuid.uuid4()), actor=ACTOR)
        assert restored["outcome"] == "COMMITTED"
        safety = _load(service, restored["safety_backup_id"])
        assert _compact_size(safety) <= limit < _worst_case_import_size(safety)
        assert service.verify_backup(restored["safety_backup_id"])
        assert _listed(service, restored["safety_backup_id"]) is not None
    with patch.object(backup_module, "MAX_MANIFEST_BYTES", limit):
        with pytest.raises(BackupError, match="remain importable"):
            service.export_encrypted_backup(restored["safety_backup_id"], tmp_path / "s.sfbackup.enc", PASSPHRASE)
    store = open_store(tmp_path / "data")
    assert store.get_person_lifecycle(survivor)["lifecycle_status"] == "ARCHIVED"
    assert store.resolve_canonical_person_id(alias) == survivor

    # Pre-migration snapshot uses the same local creation path.
    with patch.object(backup_module, "_require_import_headroom",
                      side_effect=AssertionError("pre-migration checked import headroom")):
        store._create_pre_migration_backup(SCHEMA_VERSION - 1)
    migration = next(r for r in service.list_backups()
                     if r.operation_id == f"schema-migration-v{SCHEMA_VERSION - 1}-to-v{SCHEMA_VERSION}")
    assert service.verify_backup(migration.backup_id)


def _compact_size(metadata: dict) -> int:
    from sentriface.backup_service import _compact_manifest_bytes

    return _compact_manifest_bytes(metadata)


def _recovery(store, retention_limit, stored):
    from sentriface.recovery import RecoveryService

    service = BackupService(store.db_path, store.backup_dir, retention_limit=retention_limit,
                            database_key=KEY, data_dir=store.db_path.parent)
    return service, RecoveryService(store.db_path.parent, KEY, service)


def _code_vault(stored):
    return (
        patch("sentriface.recovery._store_recovery_code", lambda _path, code: stored.update(code=code)),
        patch("sentriface.recovery._load_recovery_code", lambda _path: stored.get("code")),
    )


def test_automatic_recovery_refuses_before_rotation_and_recovers_end_to_end(tmp_path):
    from sentriface import backup_service as backup_module
    from sentriface.recovery import RECOVERY_KIT_NAME, recover_master_key

    store = open_store(tmp_path / "data")
    alias, survivor = simple_merge(store)
    store.archive_person(survivor, "archive", ACTOR)
    external = tmp_path / "external"
    stored: dict = {}
    vault_store, vault_load = _code_vault(stored)
    with vault_store, vault_load:
        service, recovery = _recovery(store, 3, stored)
        configured = recovery.configure(external)
        first = recovery.automatic_backup_if_due()
        assert first is not None
        probe = _load(service, first.backup_id)
        # The next automatic snapshot has the same shape; a limit a few bytes
        # above it fits locally but not with the export import headroom.
        limit = _compact_size(probe) + 8
        assert limit < _worst_case_import_size(probe)
        for path in external.glob("*.sfbackup.enc"):
            path.unlink()  # make the job due again
        while len(service.list_backups()) < service.retention_limit:
            service.create_backup(reason="rotation")
        before_local = _directory_state(store.backup_dir)
        before_external = _directory_state(external)

        with patch.object(backup_module, "MAX_MANIFEST_BYTES", limit):
            for _attempt in range(2):  # repeated due maintenance passes change nothing
                recovery.retry_after = 0
                with pytest.raises(BackupError, match="remain importable"):
                    recovery.automatic_backup_if_due()
                assert _directory_state(store.backup_dir) == before_local
                assert _directory_state(external) == before_external
                assert not list(external.glob("*.sfbackup.enc"))
            # Ordinary local snapshots at the same limit are unaffected.
            local = service.create_backup(reason="local")
            assert service.verify_backup(local.backup_id)

        # Under the real limit the next due attempt exports an importable archive.
        recovery.retry_after = 0
        made = recovery.automatic_backup_if_due()
        archives = list(external.glob("*.sfbackup.enc"))
        assert made is not None and len(archives) == 1
        assert recovery.automatic_backup_if_due() is None  # not due again

    # Disaster recovery on a fresh installation: kit + recovery code only.
    key = recover_master_key(external / RECOVERY_KIT_NAME, configured["recovery_code"])
    assert key == KEY
    fresh = open_store(tmp_path / "fresh", key=key)
    fresh_service = backups(fresh)
    imported = fresh_service.import_encrypted_backup(archives[0], configured["recovery_code"])
    assert imported.restorable and _listed(fresh_service, imported.backup_id) is not None
    assert fresh_service.restore_backup(imported.backup_id, str(uuid.uuid4()), actor=ACTOR)["outcome"] == "COMMITTED"
    fresh = open_store(tmp_path / "fresh", key=key)
    assert fresh.get_person_lifecycle(survivor)["lifecycle_status"] == "ARCHIVED"
    assert fresh.resolve_canonical_person_id(alias) == survivor
    assert invariants(fresh) == set()
