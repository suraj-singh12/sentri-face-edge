"""Proof-gated retention regressions using real disposable SQLCipher recovery paths."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
from threading import Event
from types import SimpleNamespace
import uuid

import pytest

from sentriface.api_server import SentriFaceApiServer
from sentriface.backup_crypto import encrypt_file
from sentriface.backup_service import BackupAlreadyPresent, BackupError, BackupService
from sentriface.integrity import ReadOnlyIntegrityChecker
from sentriface.recovery import RECOVERY_KIT_NAME, RecoveryError, RecoveryService, recover_master_key
from sentriface.secure_storage import connect_database
from sentriface.storage.sqlite_store import SCHEMA_VERSION, SQLiteIdentityStore

FIXTURE_KEY = bytes(range(32))
ACTOR = {"type": "test", "id": "issue-115"}


class Clock:
    def __init__(self):
        self.value = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def __call__(self):
        self.value += timedelta(seconds=1)
        return self.value


def store_at(root, key=FIXTURE_KEY):
    store = SQLiteIdentityStore(root / "sentriface.db", database_key=key)
    store.initialize()
    return store


def service_for(store, limit, now=None):
    return BackupService(
        store.db_path, store.backup_dir, data_dir=store.db_path.parent,
        database_key=store.database_key, supported_database_version=SCHEMA_VERSION,
        retention_limit=limit, now=now,
    )


def source_at(root, limit):
    store = store_at(root)
    alias = store.create_person("Synthetic alias")
    canonical = store.create_person("Synthetic survivor")
    store.execute_identity_merge(alias.person_id, canonical.person_id, "synthetic-merge", actor=ACTOR)
    store.archive_person(canonical.person_id, "synthetic-archive", ACTOR)
    return store, service_for(store, limit, Clock()), alias.person_id, canonical.person_id


def break_lifecycle(store, target):
    with closing(connect_database(store.db_path, store.database_key)) as conn:
        for (name,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='persons'"
        ):
            conn.execute(f'DROP TRIGGER "{name}"')
        conn.execute("UPDATE persons SET deleted_at=NULL WHERE person_id=?", (target,))
        conn.commit()
    findings = ReadOnlyIntegrityChecker(store.db_path, database_key=store.database_key).run().findings
    assert "P11-IDENTITY-001" in {finding.invariant_id for finding in findings}


def assert_reopened(store, alias, target):
    reopened = store_at(store.db_path.parent, store.database_key)
    assert reopened.resolve_canonical_person_id(alias) == target
    assert reopened.get_person_lifecycle(target)["lifecycle_status"] == "ARCHIVED"
    assert not ReadOnlyIntegrityChecker(reopened.db_path, database_key=reopened.database_key).run().findings


def restore_managed(root, backups, good, alias, target):
    fresh = store_at(root)
    service = service_for(fresh, 8)
    fresh.backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(backups.backup_dir / good.backup_id, fresh.backup_dir / good.backup_id)
    assert service.restore_backup(good.backup_id, str(uuid.uuid4()), actor=ACTOR)["outcome"] == "COMMITTED"
    assert_reopened(fresh, alias, target)


def restore_external(root, destination, archive, code, alias, target):
    key = recover_master_key(destination / RECOVERY_KIT_NAME, code)
    assert key == FIXTURE_KEY
    fresh = store_at(root, key)
    service = service_for(fresh, 8)
    record = service.import_encrypted_backup(archive, code)
    assert service.restore_backup(record.backup_id, str(uuid.uuid4()), actor=ACTOR)["outcome"] == "COMMITTED"
    assert_reopened(fresh, alias, target)


@pytest.fixture
def vault(monkeypatch):
    # Only OS-vault transport is replaced; the kit, storage and exports are authentic.
    codes = {}
    monkeypatch.setattr("sentriface.recovery._store_recovery_code", lambda path, code: codes.update({path: code}))
    monkeypatch.setattr("sentriface.recovery._load_recovery_code", codes.get)
    return codes


@pytest.mark.parametrize("limit", [1, 3, 10])
def test_managed_preserves_last_proved_copy_after_blocked_snapshots(tmp_path, limit):
    store, service, alias, target = source_at(tmp_path / "source", limit)
    good = service.create_backup()
    break_lifecycle(store, target)
    for _ in range(limit + 1):
        blocked = service.create_backup()
        assert blocked.verified and blocked.complete and not blocked.restorable
    assert (service.backup_dir / good.backup_id).is_dir()
    assert service.managed_recovery_status()["retained_anchor_id"] == good.backup_id
    restore_managed(tmp_path / "fresh", service, good, alias, target)


@pytest.mark.parametrize("limit", [1, 3, 10])
def test_simultaneous_rotation_preserves_usable_local_and_safety_copy(tmp_path, monkeypatch, vault, limit):
    store, service, alias, target = source_at(tmp_path / "source", limit)
    destination = tmp_path / "drive"
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    code = recovery.configure(destination)["recovery_code"]
    recovery.confirm_recovery_code(saved=True)
    good = recovery.automatic_backup_if_due()
    archive = next(destination.glob("*.sfbackup.enc"))
    break_lifecycle(store, target)
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: 4_000_000_000)
    for _ in range(limit + 1):
        recovery.retry_after = 0
        with pytest.raises(BackupError, match="failed recovery verification"):
            recovery.automatic_backup_if_due()
    assert sorted(destination.glob("*.sfbackup.enc")) == [archive]
    assert [row.backup_id for row in service.list_backups()] == [good.backup_id]
    assert recovery.status()["recoverability"] == "usable"
    restore_external(tmp_path / "fresh", destination, archive, code, alias, target)


@pytest.mark.parametrize("limit", [0, 1, 3])
def test_healthy_external_rotation_ignores_unknown_archives_and_mtime(tmp_path, monkeypatch, vault, limit):
    store, service, alias, target = source_at(tmp_path / "source", limit)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "drive"
    code = recovery.configure(destination)["recovery_code"]
    recovery.confirm_recovery_code(saved=True)
    clock = [2_000_000_000]
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: clock[0])
    junk = destination / "foreign.sfbackup.enc"
    junk.write_bytes(b"unowned")
    owned = []
    for _ in range(5):
        clock[0] += 86400
        record = recovery.automatic_backup_if_due()
        assert record is not None
        path = Path(recovery.status()["last_external_backup_path"])
        os.utime(path, (1, 1))
        owned.append(path)
    assert junk.read_bytes() == b"unowned"
    assert [path for path in owned if path.exists()] == (owned[-limit:] if limit else owned)
    assert len(service.list_backups()) == (limit or 5)
    restore_external(tmp_path / "fresh", destination, owned[-1], code, alias, target)


@pytest.mark.parametrize("loss", ["same-mtime", "missing-receipts", "corrupt-receipts", "scratch-space", "incomplete"])
def test_uncertain_managed_copies_are_preserved(tmp_path, monkeypatch, loss):
    store, service, alias, target = source_at(tmp_path / "source", 1)
    good = service.create_backup()
    root = service.backup_dir / good.backup_id
    proof = service.backup_dir / ".managed-recovery-proof"
    if loss == "same-mtime":
        db = root / store.db_path.name
        timestamp = db.stat()
        with db.open("r+b") as stream:
            stream.seek(db.stat().st_size // 2)
            offset = stream.tell()
            value = stream.read(1)
            stream.seek(offset)
            stream.write(bytes([value[0] ^ 1]))
        os.utime(db, ns=(timestamp.st_atime_ns, timestamp.st_mtime_ns))
        assert service.list_backups()[0].restorable
    elif loss == "missing-receipts":
        proof.unlink()
    elif loss == "corrupt-receipts":
        proof.write_bytes(b"not a valid receipt")
    elif loss == "scratch-space":
        def fail_proof(*_args):
            raise BackupError("Not enough free space for a safe backup operation")
        monkeypatch.setattr(service, "_prove_directory", fail_proof)
    else:
        person = store.create_person("Missing media")
        store.add_embedding(person.person_id, (1.0,) + (0.0,) * 511, 0.9, str(tmp_path / "missing.jpg"))
    service.create_backup()
    assert root.exists()
    if loss != "same-mtime":
        restore_managed(tmp_path / "fresh", service, good, alias, target)


def test_failed_export_and_collision_leave_existing_artifacts_intact(tmp_path, monkeypatch, vault):
    store, service, alias, target = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "drive"
    code = recovery.configure(destination)["recovery_code"]
    recovery.confirm_recovery_code(saved=True)
    good = recovery.automatic_backup_if_due()
    archive = Path(recovery.status()["last_external_backup_path"])
    original = archive.read_bytes()
    with pytest.raises(BackupError):
        service.export_encrypted_backup(good.backup_id, archive, code, exclusive=True)
    assert archive.read_bytes() == original
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: 4_000_000_000)
    with monkeypatch.context() as patch:
        def fail(*_args, **_kwargs):
            raise OSError("injected write failure before final publication")
        patch.setattr("sentriface.backup_service.encrypt_file", fail)
        with pytest.raises(BackupError):
            recovery.automatic_backup_if_due()
    assert (service.backup_dir / good.backup_id).is_dir()
    assert archive.read_bytes() == original
    restore_external(tmp_path / "fresh", destination, archive, code, alias, target)


def test_restart_configuration_and_wrong_custody_preserve_earlier_copy(tmp_path, vault):
    store, service, alias, target = source_at(tmp_path / "source", 1)
    destination = tmp_path / "drive"
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    code = recovery.configure(destination)["recovery_code"]
    recovery.confirm_recovery_code(saved=True)
    recovery.automatic_backup_if_due()
    archive = Path(recovery.status()["last_external_backup_path"])
    kit = (destination / RECOVERY_KIT_NAME).read_bytes()
    restarted = RecoveryService(store.db_path.parent, FIXTURE_KEY, service_for(store, 1))
    assert restarted.status()["recoverability"] == "usable"
    assert "recovery_code" not in restarted.configure(destination)
    assert (destination / RECOVERY_KIT_NAME).read_bytes() == kit
    alternate = tmp_path / "other-drive"
    assert "recovery_code" not in restarted.configure(alternate)
    assert recover_master_key(alternate / RECOVERY_KIT_NAME, code) == FIXTURE_KEY
    vault[store.db_path.parent] = "wrong recovery code not usable for prior archives"
    with pytest.raises(RecoveryError):
        restarted.configure(destination)
    assert (destination / RECOVERY_KIT_NAME).read_bytes() == kit
    restore_external(tmp_path / "fresh", destination, archive, code, alias, target)


def test_readiness_refuses_archive_counts_and_missing_or_bad_kit(tmp_path, vault):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "drive"
    recovery.configure(destination)
    bad = destination / "foreign.sfbackup.enc"
    bad.write_bytes(b"unknown")
    shell = SimpleNamespace(recovery=recovery, auth=SimpleNamespace(recovery_risk_acknowledgement=lambda: None))
    assert SentriFaceApiServer.recovery_readiness(shell)["recoverability"] == "unconfirmed"
    assert not SentriFaceApiServer.recovery_readiness(shell)["ready"]
    kit = destination / RECOVERY_KIT_NAME
    kit.unlink()
    assert recovery.automatic_backup_if_due() is None
    kit.write_bytes(b"corrupt")
    with pytest.raises(RecoveryError):
        recovery.automatic_backup_if_due()
    assert not SentriFaceApiServer.recovery_readiness(shell)["ready"]
    assert bad.is_file()
    destination.rename(tmp_path / "disconnected")
    assert recovery.status()["recoverability"] == "destination-unavailable"


def test_shared_root_explicit_deletion_waits_for_active_restore(tmp_path, monkeypatch):
    store, service, alias, target = source_at(tmp_path / "source", 1)
    original = service.create_backup()
    other = service_for(store, 1)
    entered, release, deleting = Event(), Event(), Event()
    real = service.verify_backup

    def paused(backup_id):
        if backup_id == original.backup_id:
            entered.set()
            assert release.wait(8)
        return real(backup_id)

    def delete():
        deleting.set()
        other.delete_backup(original.backup_id)

    monkeypatch.setattr(service, "verify_backup", paused)
    with ThreadPoolExecutor(max_workers=2) as tasks:
        restoring = tasks.submit(service.restore_backup, original.backup_id, str(uuid.uuid4()), actor=ACTOR)
        assert entered.wait(8)
        request = tasks.submit(delete)
        try:
            assert deleting.wait(8)
            assert not request.done()
            assert (service.backup_dir / original.backup_id).exists()
        finally:
            release.set()
        assert restoring.result(timeout=8)["outcome"] == "COMMITTED"
        request.result(timeout=8)
    assert_reopened(store, alias, target)


def test_duplicate_consent_is_bound_to_identities(tmp_path):
    _, service, _, _ = source_at(tmp_path / "source", 2)
    first, second = service.create_backup(), service.create_backup()
    portable = service.export_backup(first.backup_id, tmp_path / "archive")
    with pytest.raises(BackupAlreadyPresent) as preview:
        service.import_backup(portable)
    approved = {entry.backup_id for entry in preview.value.retention_removes}
    assert approved == {second.backup_id}
    original = service.backup_dir / second.backup_id
    moved = original.with_name("moved")
    original.rename(moved)
    shutil.copytree(moved, original)
    with pytest.raises(BackupAlreadyPresent) as changed:
        service.import_backup(portable, allow_duplicate=True, approved_removals=approved,
                              approval_token=preview.value.approval_token)
    assert not changed.value.retention_removes
    assert original.exists()


def test_managed_crash_residue_cannot_authorize_cleanup(tmp_path):
    _, service, _, _ = source_at(tmp_path / "source", 1)
    original = service.create_backup()
    incomplete = service.backup_dir / (".create-" + "a" * 32)
    incomplete.mkdir()
    (incomplete / "backup.json").write_text(json.dumps({"backup_id": "interrupted"}))
    assert service.enforce_retention() == []
    assert (service.backup_dir / original.backup_id).exists()
    assert incomplete.exists()


def test_exclusive_ciphertext_publisher_never_replaces_final_name(tmp_path):
    plain, target = tmp_path / "plain", tmp_path / "previous"
    plain.write_bytes(b"synthetic portable data")
    target.write_bytes(b"older authenticated archive placeholder")
    with pytest.raises(FileExistsError):
        encrypt_file(plain, target, "only a synthetic test passphrase", exclusive=True)
    assert target.read_bytes() == b"older authenticated archive placeholder"
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("phase", ["before-publish", "after-publish"])
def test_process_exit_during_encrypted_publication_preserves_anchor(tmp_path, monkeypatch, vault, phase):
    import subprocess
    import sys
    from sentriface import backup_proof

    store, service, alias, target = source_at(tmp_path / "source", 1)
    destination = tmp_path / "drive"
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    code = recovery.configure(destination)["recovery_code"]
    recovery.confirm_recovery_code(saved=True)
    installed = recovery.automatic_backup_if_due()
    old_archive = next(destination.glob("*.sfbackup.enc"))
    worker = """
import os
import sys
from pathlib import Path
from sentriface import backup_proof, recovery
from sentriface.backup_service import BackupService
key = bytes(range(32))
data = Path(sys.argv[1])
phase = sys.argv[2]
code = sys.stdin.read()
recovery.time.time = lambda: 4_000_000_000
recovery._load_recovery_code = lambda path: code
original = backup_proof.publish_new_file
def interrupt(temporary, destination):
    if destination.name.endswith(".sfbackup.enc"):
        if phase == "after-publish":
            original(temporary, destination)
        os._exit(73)
    original(temporary, destination)
backup_proof.publish_new_file = interrupt
backups = BackupService(data / "sentriface.db", data / "backups", database_key=key, retention_limit=1)
recovery.RecoveryService(data, key, backups).automatic_backup_if_due()
"""
    run = subprocess.run([sys.executable, "-c", worker, str(store.db_path.parent), phase],
                         input=code, text=True, capture_output=True, timeout=20,
                         env={**os.environ, "PYTHONPATH": str(Path(backup_proof.__file__).resolve().parents[1])})
    assert run.returncode == 73, run.stderr
    assert old_archive.is_file()
    assert (service.backup_dir / installed.backup_id).exists()
    residue = set(destination.glob(".sentriface-automatic-*.tmp"))
    assert bool(residue) == (phase == "before-publish")
    restarted = RecoveryService(store.db_path.parent, FIXTURE_KEY, service_for(store, 1))
    assert restarted.status()["recoverability"] == "usable"
    restore_external(tmp_path / "fresh", destination, old_archive, code, alias, target)
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: 4_000_000_000)
    restarted.automatic_backup_if_due()
    assert not any(path.exists() for path in residue)
    assert restarted.status()["recoverability"] == "usable"


def test_external_same_size_same_mtime_change_revokes_readiness(tmp_path, vault):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    destination = tmp_path / "drive"
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    recovery.configure(destination)
    recovery.confirm_recovery_code(saved=True)
    recovery.automatic_backup_if_due()
    archive = Path(recovery.status()["last_external_backup_path"])
    timestamp = archive.stat()
    with archive.open("r+b") as stream:
        stream.seek(-17, os.SEEK_END)
        value = stream.read(1)
        stream.seek(-17, os.SEEK_END)
        stream.write(bytes([value[0] ^ 1]))
    os.utime(archive, ns=(timestamp.st_atime_ns, timestamp.st_mtime_ns))
    assert recovery.status()["recoverability"] == "unconfirmed"
    assert archive.is_file()


def test_capture_gate_is_released_during_encrypted_proof(tmp_path, monkeypatch, vault):
    from contextlib import contextmanager

    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    recovery.configure(tmp_path / "drive")
    captured = False

    @contextmanager
    def gate():
        nonlocal captured
        captured = True
        try:
            yield
        finally:
            captured = False

    original = service.prove_encrypted_export

    def verify(*args):
        assert not captured
        return original(*args)

    monkeypatch.setattr(service, "prove_encrypted_export", verify)
    assert recovery.automatic_backup_if_due(capture_gate=gate)


def _remote_backing_store(table, target):
    """Report the store behind `target` as a network mount, as the OS mount table would.

    On macOS, volume_for() reaches /private/var and /Users through system firmlinks and returns a
    synthetic entry that copies the Data volume's flags; marking that synthetic entry remote
    changed nothing (hosted CI run 48446288525). The backing entries share its identity.
    """
    from dataclasses import replace
    from sentriface import recovery_volumes

    covering = recovery_volumes.volume_for(target, table)
    assert covering is not None and covering.local, "control: the target is admitted while local"
    remote = [replace(volume, local=False) if volume.identity == covering.identity else volume for volume in table]
    reported = recovery_volumes.volume_for(target, remote)
    assert reported is None or not reported.local, "the fixture must change what admission sees"
    return remote


def test_network_mounted_destination_is_rejected_before_access(tmp_path, monkeypatch, vault):
    from sentriface import recovery_volumes

    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    target = recovery_volumes.legacy_path(tmp_path / "unavailable-network-mount")
    # M8 admission: the OS reports the covering mount as remote, so nothing is opened.
    remote = _remote_backing_store(recovery_volumes.volumes(), target)
    monkeypatch.setattr("sentriface.recovery.volumes", lambda: remote)
    monkeypatch.setattr("sentriface.recovery.hold_directory", lambda *_a, **_k: pytest.fail("remote mount opened"))
    with pytest.raises(RecoveryError, match="local or removable"):
        recovery.configure(target)
    assert not target.exists()
    assert not recovery.settings_path.exists()


@pytest.mark.skipif(os.name == "nt", reason="Simulates macOS paths, which need POSIX path semantics: on Windows "
                    "'/private/var' has no drive, so configure() refuses it as not absolute before volume_for() runs")
def test_macos_firmlinked_network_store_is_rejected_before_access(tmp_path, monkeypatch, vault):
    """The macOS firmlink route of volume_for(), simulated on Linux and also run on macOS.

    The route needs POSIX paths, so Windows cannot represent it (hosted CI run 48469645828); there
    volume_for() never takes the darwin branch, and the two network-refusal tests above and
    test_recovery_rejects_network_share_before_access run against the native Windows volume table.
    """
    from sentriface import recovery_volumes
    from sentriface.recovery_volumes import Volume

    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    monkeypatch.setattr(recovery_volumes.sys, "platform", "darwin")
    monkeypatch.setattr(recovery_volumes, "_mac_firmlinks", lambda: ((Path("/private/var"), "private/var"),))
    table = [Volume(Path("/"), "darwin:1:1:/dev/disk1s1", True, False, False),
             Volume(Path("/System/Volumes/Data"), "darwin:2:2:/dev/disk1s2", True, True, False)]
    target = Path("/private/var/folders/synthetic/SentriFace Backup")
    opened = []

    def hold(*_args, **_kwargs):
        opened.append(True)
        raise RecoveryError("control reached the destination")

    monkeypatch.setattr("sentriface.recovery.hold_directory", hold)
    monkeypatch.setattr("sentriface.recovery.volumes", lambda: table)
    with pytest.raises(RecoveryError, match="control reached the destination"):
        recovery.configure(target)
    assert opened == [True]

    remote = _remote_backing_store(table, target)
    monkeypatch.setattr("sentriface.recovery.volumes", lambda: remote)
    with pytest.raises(RecoveryError, match="local or removable"):
        recovery.configure(target)
    assert opened == [True]
    assert not recovery.settings_path.exists()


def test_cleartext_receipt_with_correct_scope_is_never_trusted(tmp_path):
    _, service, _, _ = source_at(tmp_path / "source", 1)
    original = service.create_backup()
    book = service._proof_book()
    entries = book.read()
    assert entries
    book.path.write_text(json.dumps({"version": 1, "scope": book.scope, "entries": entries}))
    restarted = service._proof_book()
    assert restarted.read() == []
    assert service.managed_recovery_status()["recoverability"] == "unconfirmed"
    assert service.enforce_retention() == []
    assert (service.backup_dir / original.backup_id).exists()


def test_restart_with_unpublished_and_damaged_detached_backup(tmp_path, monkeypatch):
    from sentriface.api_server import create_server

    store, service, alias, target = source_at(tmp_path / "source", 3)
    healthy = service.create_backup()
    damaged = service.create_backup()
    damaged_db = service.backup_dir / damaged.backup_id / store.db_path.name
    damaged_db.write_bytes(b"interrupted ciphertext")
    scratch = service.backup_dir / (".create-" + "f" * 32)
    scratch.mkdir()
    (scratch / store.db_path.name).write_bytes(b"incomplete SQLCipher database")
    monkeypatch.setattr("sentriface.api_server.load_or_create_master_key", lambda _path: FIXTURE_KEY)
    server = create_server(port=0, data_dir=store.db_path.parent, runtime="dev")
    try:
        assert server.backups.managed_recovery_status()["retained_anchor_id"] == healthy.backup_id
        with pytest.raises(BackupError):
            server.backups.verify_backup(damaged.backup_id)
        assert scratch.is_dir()
        assert damaged_db.read_bytes() == b"interrupted ciphertext"
    finally:
        server.server_close()
    restore_managed(tmp_path / "fresh", service, healthy, alias, target)


def test_destination_pressure_and_failed_retries_do_not_accumulate_local_copies(tmp_path, vault, monkeypatch):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "external"
    recovery.configure(destination)
    recovery.confirm_recovery_code(saved=True)
    old = recovery.automatic_backup_if_due()
    real_usage = shutil.disk_usage
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: 4_000_000_000)
    with monkeypatch.context() as patch:
        patch.setattr("sentriface.recovery.shutil.disk_usage", lambda path: SimpleNamespace(free=0)
                      if Path(path) == destination else real_usage(path))
        with pytest.raises(RecoveryError, match="free space"):
            recovery.automatic_backup_if_due()
    assert len(service.list_backups()) == 1
    real_export = service.export_encrypted_backup

    def fail(*_args, **_kwargs):
        raise OSError("Synthetic external write error")

    monkeypatch.setattr(service, "export_encrypted_backup", fail)
    for _ in range(3):
        current = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
        with pytest.raises(OSError, match="external write error"):
            current.automatic_backup_if_due()
        assert len(service.list_backups()) == 2
        assert (service.backup_dir / old.backup_id).exists()

    monkeypatch.setattr(service, "export_encrypted_backup", real_export)
    current = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    newest = current.automatic_backup_if_due()
    assert newest.backup_id != old.backup_id
    assert len(service.list_backups()) == 1


def test_alternating_drive_preserves_receipts_and_rotates_only_known_archives(tmp_path, vault, monkeypatch):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    first, second = tmp_path / "first", tmp_path / "second"
    recovery.configure(first)
    recovery.confirm_recovery_code(saved=True)
    recovery.automatic_backup_if_due()
    damaged = Path(recovery.status()["last_external_backup_path"])
    recovery.configure(second)
    recovery.automatic_backup_if_due()
    second_anchor = Path(recovery.status()["last_external_backup_path"])
    recovery.configure(first)
    assert recovery.status()["last_external_backup_path"] == str(damaged)
    assert recovery.automatic_backup_if_due() is None
    damaged.write_bytes(b"damaged but preserved")
    clock = [2_000_000_000]
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: clock[0])
    recovery.automatic_backup_if_due()
    initial_replacement = Path(recovery.status()["last_external_backup_path"])
    clock[0] += 86400
    recovery.automatic_backup_if_due()
    assert damaged.read_bytes() == b"damaged but preserved"
    assert not initial_replacement.exists()
    assert second_anchor.exists()
    assert len(list(first.glob("*.sfbackup.enc"))) == 2


def test_proof_preflight_reserves_local_decrypted_size_not_upload(tmp_path, monkeypatch, vault):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "external"
    recovery.configure(destination)
    recovery.confirm_recovery_code(saved=True)
    original_check = service._require_free_space
    space_requests = []

    def record_space(size):
        space_requests.append(size)
        return original_check(size)

    monkeypatch.setattr(service, "_require_free_space", record_space)
    recovery.automatic_backup_if_due()
    archive = Path(recovery.status()["last_external_backup_path"])
    assert archive.stat().st_size + 64 * 1024 * 1024 in space_requests
    assert not any(request > 3_000_000_000 for request in space_requests)


def test_interrupted_setup_uses_existing_code_until_owner_confirms(tmp_path, vault):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "external"
    code = recovery.configure(destination)["recovery_code"]
    first_kit = (destination / RECOVERY_KIT_NAME).read_bytes()
    recovery.automatic_backup_if_due()
    restarted = RecoveryService(store.db_path.parent, FIXTURE_KEY, service_for(store, 1))
    assert restarted.status()["recovery_code_pending"]
    assert restarted.status()["recoverability"] == "unconfirmed"
    assert restarted.confirm_recovery_code(saved=False)["recovery_code"] == code
    restarted.confirm_recovery_code(saved=True)
    assert restarted.confirm_recovery_code(saved=False) == {}
    assert restarted.status()["recoverability"] == "usable"
    assert (destination / RECOVERY_KIT_NAME).read_bytes() == first_kit


def test_damaged_managed_copy_does_not_stall_healthy_rotation(tmp_path):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    damaged = service.create_backup()
    broken = service.backup_dir / damaged.backup_id / store.db_path.name
    broken.write_bytes(b"damaged backup")
    first = service.create_backup()
    second = service.create_backup()
    assert broken.read_bytes() == b"damaged backup"
    assert not (service.backup_dir / first.backup_id).exists()
    assert service.managed_recovery_status()["retained_anchor_id"] == second.backup_id


def test_retry_of_old_capture_does_not_postpone_next_current_copy(tmp_path, vault, monkeypatch):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "drive"
    recovery.configure(destination)
    recovery.confirm_recovery_code(saved=True)
    clock = [2_000_000_000]
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: clock[0])
    old = recovery.automatic_backup_if_due()
    clock[0] += 86_400
    with monkeypatch.context() as patch:
        def fail(*_args, **_kwargs):
            raise OSError("Synthetic interruption")

        patch.setattr(service, "export_encrypted_backup", fail)
        with pytest.raises(OSError):
            recovery.automatic_backup_if_due()
    captured = next(record for record in service.list_backups() if record.backup_id != old.backup_id)
    capture_date = datetime.fromtimestamp(clock[0], timezone.utc).isoformat(timespec="seconds")
    store.create_person("Saved after the interrupted capture")
    clock[0] += 2 * 86_400
    recovery.retry_after = 0
    retried = recovery.automatic_backup_if_due()
    assert retried.backup_id == captured.backup_id
    assert recovery.status()["last_external_backup"] == capture_date
    refreshed = recovery.automatic_backup_if_due()
    assert refreshed.people_count == retried.people_count + 1
    assert recovery.automatic_backup_if_due() is None


def test_oversize_pending_capture_does_not_block_smaller_current_copy(tmp_path, vault, monkeypatch):
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "drive"
    recovery.configure(destination)
    recovery.confirm_recovery_code(saved=True)
    clock = [2_000_000_000]
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: clock[0])
    old = recovery.automatic_backup_if_due()
    clock[0] += 86_400
    with closing(connect_database(store.db_path, store.database_key)) as conn:
        conn.execute("CREATE TABLE synthetic_payload AS SELECT randomblob(2097152) AS body")
        conn.commit()
    with monkeypatch.context() as patch:
        def fail(*_args, **_kwargs):
            raise OSError("Synthetic interruption")

        patch.setattr(service, "export_encrypted_backup", fail)
        with pytest.raises(OSError):
            recovery.automatic_backup_if_due()
    pending = next(record for record in service.list_backups() if record.backup_id != old.backup_id)
    assert pending.size_bytes > old.size_bytes
    real_usage = shutil.disk_usage
    free = old.size_bytes + 64 * 1024 * 1024 + 128 * 1024
    monkeypatch.setattr("sentriface.recovery.shutil.disk_usage", lambda path: SimpleNamespace(free=free)
                        if Path(path) == destination else real_usage(path))
    recovery.retry_after = 0
    with pytest.raises(BackupError, match="Not enough free space"):
        recovery.automatic_backup_if_due()
    assert recovery.last_attempt == "storage-pressure"
    assert {record.backup_id for record in service.list_backups()} == {old.backup_id, pending.backup_id}
    assert len(list(destination.glob("*.sfbackup.enc"))) == 1

    with closing(connect_database(store.db_path, store.database_key)) as conn:
        conn.execute("DROP TABLE synthetic_payload")
        conn.commit()
        conn.execute("VACUUM")
    recovery.retry_after = 0
    refreshed = recovery.automatic_backup_if_due()
    assert refreshed.backup_id != pending.backup_id
    assert recovery.status()["last_external_backup_path"].endswith(".sfbackup.enc")
    assert (service.backup_dir / pending.backup_id).is_dir()


@pytest.mark.skipif(os.name == "nt", reason="Uses a simulated POSIX mount over a real local directory")
def test_selected_drive_proof_survives_device_change_and_drive_switch(tmp_path, monkeypatch, vault):
    """M8 selection tokens and held directories carry #115 proof, custody and restore."""
    from dataclasses import replace
    from sentriface import recovery as recovery_module
    from sentriface import recovery_volumes

    store, service, alias, target = source_at(tmp_path / "source", 1)
    root = recovery_volumes.legacy_path(tmp_path)
    first_drive, second_drive = root / "first-drive", root / "second-drive"
    first_drive.mkdir()
    second_drive.mkdir()
    system = [replace(volume, selectable=False) for volume in recovery_volumes.volumes()]
    covering = recovery_volumes.volume_for(first_drive, system)
    table = [*system, replace(covering, root=first_drive, selectable=True)]
    monkeypatch.setattr(recovery_module, "volumes", lambda: table)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)

    def select(drive):
        return next(item["selection_id"] for item in recovery_module.available_recovery_destinations()
                    if item["path"] == str(drive / recovery_module.BACKUP_FOLDER))

    first = first_drive / recovery_module.BACKUP_FOLDER
    code = recovery.configure_selection(select(first_drive))["recovery_code"]
    recovery.confirm_recovery_code(saved=True)
    assert recovery.automatic_backup_if_due() is not None
    assert recovery.status()["recoverability"] == "usable"
    archive = Path(recovery.status()["last_external_backup_path"])
    kit = (first / RECOVERY_KIT_NAME).read_bytes()
    settings = recovery.settings_path.read_bytes()

    # A replacement device at the same mount point is never written; recovery evidence stays.
    clock = [3_000_000_000]
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: clock[0])
    with monkeypatch.context() as swapped:
        swapped.setattr(recovery_module, "storage_identity", lambda *_: "replacement-volume")
        swapped.setattr(recovery_volumes, "storage_identity", lambda *_: "replacement-volume")
        recovery.retry_after = 0
        assert recovery.automatic_backup_if_due() is None
        assert recovery.last_attempt == "destination-unavailable"
        assert recovery.status()["recoverability"] == "destination-unavailable"
    assert sorted(first.glob("*.sfbackup.enc")) == [archive]
    assert recovery.settings_path.read_bytes() == settings
    restore_external(tmp_path / "fresh-first", first, archive, code, alias, target)

    # Switching drives keeps the acknowledged code and leaves the first drive's kit and copy.
    table.append(replace(covering, root=second_drive, selectable=True))
    switched = recovery.configure_selection(select(second_drive))
    assert "recovery_code" not in switched
    assert set(vault.values()) == {code}
    recovery.retry_after = 0
    clock[0] += 86400
    assert recovery.automatic_backup_if_due() is not None
    second_archive = Path(recovery.status()["last_external_backup_path"])
    assert second_archive.parent == second_drive / recovery_module.BACKUP_FOLDER
    assert (first / RECOVERY_KIT_NAME).read_bytes() == kit and archive.exists()
    restore_external(tmp_path / "fresh-second", second_archive.parent, second_archive, code, alias, target)
