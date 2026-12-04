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
    PORTABLE_BACKUP_FORMAT_VERSION,
    BackupError,
    BackupRecord,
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


def assert_only_restore_journal_added(before: dict, after: dict) -> None:
    changed = {name for name in set(before) | set(after) if before.get(name) != after.get(name)}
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


def test_listing_memoization_is_invalidated_and_bounded(tmp_path):
    store = open_store(tmp_path)
    record, _survivor = _legacy_blocked_backup(store)
    service = backups(store)
    calls = []
    original = BackupService._integrity_metadata

    def counted(self, *args, **kwargs):
        calls.append(kwargs.get("survivor_contract"))
        return original(self, *args, **kwargs)

    with patch.object(BackupService, "_integrity_metadata", counted):
        service.list_backups()
        service.list_backups()
        assert len(calls) == 1
        database = service._database_path(record.backup_id)
        stat = database.stat()
        os.utime(database, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))
        service.list_backups()
        assert len(calls) == 2
        # Restore never trusts the listing cache.
        calls.clear()
        service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)
        assert None in calls
    service.delete_backup(record.backup_id)
    service.list_backups()
    assert record.backup_id not in service._eligibility_cache


def _record(**changes) -> BackupRecord:
    values = dict(
        backup_id="backup_2026-01-01_00-00-00", created_at="2026-01-01T00:00:00", size_bytes=1,
        people_count=1, embedding_count=0, verified=True, database_version=SCHEMA_VERSION - 1,
        app_version="2.0.0", format_version=PORTABLE_BACKUP_FORMAT_VERSION, portable=True,
        complete=True, restorable=False, integrity_status="BLOCKED",
    )
    values.update(changes)
    return BackupRecord(**values)


@pytest.mark.parametrize("blocking,truncated,version_offset,expected", [
    (["P11-IDENTITY-003"], False, -1, (True, "PENDING_MIGRATION")),
    (["P11-IDENTITY-003"], True, -1, (False, "BLOCKED")),
    (["P11-IDENTITY-003", "P11-NOTE-003"], False, -1, (False, "BLOCKED")),
    (["P11-IDENTITY-003"], False, 1, (False, "UNSUPPORTED_NEWER_SCHEMA")),
])
def test_eligibility_rules_for_recorded_older_or_mixed_blocks(tmp_path, blocking, truncated, version_offset, expected):
    service = BackupService(tmp_path / "identity.db", tmp_path / "backups")
    metadata = {"integrity": {"status": "BLOCKED", "restore_eligible": False,
                              "blocking_invariant_ids": blocking, "findings_truncated": truncated}}
    record = _record(database_version=SCHEMA_VERSION + version_offset)
    assert service._current_eligibility(record, metadata, tmp_path / "missing.db", use_cache=False) == expected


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
    assert (imported.restorable, imported.integrity_status) == (True, "PASS")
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
