r"""Safety Copy on real NTFS, exFAT and FAT32 volumes.

Opt-in: set SENTRIFACE_TEST_VOLUME_ROOTS to drive roots separated by os.pathsep
(for example "R:\;S:\;T:\"). Each must be an attached, disposable volume that
the Safety Copy selector offers. Hosted CI has no such volumes and skips.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from sentriface import backup_proof, recovery as recovery_module
from sentriface.backup_service import BackupError
from sentriface.recovery import BACKUP_FOLDER, RECOVERY_KIT_NAME, RecoveryService, SafetyCopyTooLarge
from test_issue115_backup_retention import (  # noqa: F401 - vault is a pytest fixture
    FIXTURE_KEY, restore_external, service_for, source_at, vault,
)

ROOTS = [Path(item) for item in os.environ.get("SENTRIFACE_TEST_VOLUME_ROOTS", "").split(os.pathsep) if item]
pytestmark = pytest.mark.skipif(not ROOTS, reason="SENTRIFACE_TEST_VOLUME_ROOTS names no disposable volumes")


@pytest.fixture(params=ROOTS, ids=str)
def drive(request):
    root = request.param
    destination = root / BACKUP_FOLDER
    assert not destination.exists(), "the disposable volume already holds a Safety Copy folder"
    yield root
    for item in destination.glob("*"):
        item.unlink()
    destination.rmdir()


def configured(tmp_path, drive, limit):
    store, service, alias, target = source_at(tmp_path / "source", limit)
    recovery = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    selected = next(item for item in recovery_module.available_recovery_destinations()
                    if Path(item["path"]) == drive / BACKUP_FOLDER)
    code = recovery.configure_selection(selected["selection_id"])["recovery_code"]
    recovery.confirm_recovery_code(saved=True)
    return store, service, recovery, code, alias, target


def test_scheduled_copies_retention_tamper_and_fresh_recovery(tmp_path, monkeypatch, vault, drive):
    store, service, recovery, code, alias, target = configured(tmp_path, drive, 2)
    destination = drive / BACKUP_FOLDER
    assert backup_proof.identity(destination, directory=True)[1], "the folder itself has a file ID"
    clock = [2_000_000_000]
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: clock[0])
    foreign = destination / "foreign.sfbackup.enc"
    foreign.write_bytes(b"not ours")
    owned = []
    for _ in range(4):
        clock[0] += 86400
        assert recovery.automatic_backup_if_due() is not None
        assert recovery.status()["recoverability"] == "usable"
        owned.append(Path(recovery.status()["last_external_backup_path"]))
    # Retention removed only this installation's two oldest copies.
    assert [path.exists() for path in owned] == [False, False, True, True]
    assert foreign.read_bytes() == b"not ours"
    assert recovery.automatic_backup_if_due() is None, "not due again within the interval"
    restore_external(tmp_path / "fresh", destination, owned[-1], code, alias, target)
    # One changed byte, same size and timestamps: the copy is no longer trusted or pruned.
    stamp = owned[-1].stat()
    with owned[-1].open("r+b") as stream:
        stream.seek(-17, os.SEEK_END)
        value = stream.read(1)
        stream.seek(-17, os.SEEK_END)
        stream.write(bytes([value[0] ^ 1]))
    os.utime(owned[-1], ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    fresh = service_for(source_at(tmp_path / "refuse", 1)[0], 1)
    with pytest.raises(BackupError):
        fresh.import_encrypted_backup(owned[-1], code)
    assert recovery.status()["last_external_backup_path"] == str(owned[-2])
    clock[0] += 86400
    assert recovery.automatic_backup_if_due() is not None
    assert owned[-1].exists(), "a file that no longer matches its proof is never deleted"
    assert recovery.status()["recoverability"] == "usable"


@pytest.mark.parametrize("phase", ["before-publish", "after-publish"])
def test_interrupted_copy_keeps_the_last_copy_and_is_reconciled(tmp_path, monkeypatch, vault, drive, phase):
    store, service, recovery, code, alias, target = configured(tmp_path, drive, 1)
    destination = drive / BACKUP_FOLDER
    recovery.automatic_backup_if_due()
    old_archive = next(destination.glob("*.sfbackup.enc"))
    worker = """
import os, sys
from pathlib import Path
from sentriface import backup_proof, recovery
from sentriface.backup_service import BackupService
key = bytes(range(32)); data = Path(sys.argv[1]); phase = sys.argv[2]; code = sys.stdin.read()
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
                         input=code, text=True, capture_output=True, timeout=60,
                         env={**os.environ, "PYTHONPATH": str(Path(backup_proof.__file__).resolve().parents[1])})
    assert run.returncode == 73, run.stderr
    assert old_archive.is_file()
    residue = set(destination.glob(".sentriface-automatic-*.tmp"))
    assert bool(residue) == (phase == "before-publish")
    restarted = RecoveryService(store.db_path.parent, FIXTURE_KEY, service_for(store, 1))
    assert restarted.status()["recoverability"] == "usable"
    monkeypatch.setattr("sentriface.recovery.time.time", lambda: 4_000_000_000)
    assert restarted.automatic_backup_if_due() is not None
    assert not any(path.exists() for path in residue)
    assert restarted.status()["recoverability"] == "usable"
    restore_external(tmp_path / "fresh", destination, Path(restarted.status()["last_external_backup_path"]),
                     code, alias, target)


def test_fat32_refuses_a_copy_over_four_gigabytes_with_a_clear_reason(tmp_path, monkeypatch, vault, drive):
    from sentriface.recovery_volumes import volume_for, volumes

    store, service, recovery, code, alias, target = configured(tmp_path, drive, 1)
    filesystem = volume_for(drive / BACKUP_FOLDER, volumes()).filesystem
    assert filesystem in {"NTFS", "EXFAT", "FAT32"}
    monkeypatch.setattr(recovery_module, "_FAT_MAX_FILE_BYTES", 1)
    if filesystem == "FAT32":
        with pytest.raises(SafetyCopyTooLarge, match="FAT32"):
            recovery.automatic_backup_if_due()
        assert recovery.status()["automatic_backup_status"] == "file-too-large"
        assert not list((drive / BACKUP_FOLDER).glob("*.sfbackup.enc"))
    else:
        assert recovery.automatic_backup_if_due() is not None
