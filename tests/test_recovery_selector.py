import os
import sys
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from sentriface import recovery, recovery_volumes
from sentriface.recovery_volumes import legacy_path, volume_for, volumes


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Uses the Linux VFAT ioctl")
def test_vfat_storage_identity_survives_linux_device_renumbering(monkeypatch):
    import fcntl
    import struct

    root = Path("/media/safety")
    original = recovery_volumes.Volume(root, "linux:11:8:1:/dev/sda1", True, True, True, "vfat")
    reconnected = replace(original, identity="linux:18:8:17:/dev/sdb1")
    ioctl = Mock(return_value=struct.pack("=I", 0xAB012345))
    monkeypatch.setattr(fcntl, "ioctl", ioctl)
    assert recovery_volumes.storage_identity(original, 4) == recovery_volumes.storage_identity(reconnected, 5)
    ioctl.assert_called_with(5, 0x80047213, bytes(4))
    ioctl.return_value = struct.pack("=I", 0xCD543210)
    assert recovery_volumes.storage_identity(reconnected, 5) == "linux:vfat:cd543210"


@pytest.mark.skipif(os.name != "nt", reason="Uses the actual Windows mount manager")
def test_windows_system_volume_opens_by_native_volume_identity():
    table = volumes()
    root = Path(f"{os.environ['SystemDrive']}\\")
    volume = volume_for(root, table)
    assert volume is not None and volume.local
    with recovery_volumes.hold_directory(root, volume, table, expected_identity=volume.identity) as directory:
        assert directory.path.drive.casefold().startswith("\\\\?\\volume{")


@pytest.mark.skipif(os.name == "nt", reason="This fixture uses POSIX directory and mount metadata")
def test_drive_selection_rechecks_mounts_and_preserves_existing_configuration(tmp_path, monkeypatch):
    root = legacy_path(tmp_path)
    data = root / "data"
    drive = root / "connected-drive"
    drive.mkdir()
    system_mounts = [replace(mount, selectable=False) for mount in volumes()]
    local_volume = volume_for(drive, system_mounts)
    drive_mount = replace(local_volume, root=drive, selectable=True)
    mount_table = [*system_mounts, drive_mount]
    monkeypatch.setattr(recovery, "volumes", lambda: mount_table)

    # #115 takes the managed backup lock before the destination and scopes proofs to it.
    from sentriface.backup_service import BackupService
    backups = BackupService(data / "sentriface.db", data / "backups", database_key=b"K" * 32, retention_limit=5)
    service = recovery.RecoveryService(data, b"K" * 32, backups)
    custody = {}
    monkeypatch.setattr(service, "_load_code", lambda: custody.get("code"))
    monkeypatch.setattr(service, "_store_code", lambda code: custody.update(code=code))
    monkeypatch.setattr(service, "_clear_code", custody.clear)
    destination = drive / recovery.BACKUP_FOLDER
    choices = recovery.available_recovery_destinations()
    selected = next(item for item in choices if item["path"] == str(destination))
    assert not destination.exists()
    assert not custody

    with monkeypatch.context() as failure:
        failure.setattr(service, "_write_settings", Mock(side_effect=OSError("write refused")))
        with pytest.raises(OSError, match="write refused"):
            service.configure_selection(selected["selection_id"])
    assert not custody
    assert not service.settings_path.exists()
    # Only the destination's lock file may remain; no kit was published.
    assert {path.name for path in destination.iterdir()} <= {".sentriface-backup.lock"}

    service.configure_selection(selected["selection_id"])
    kit = destination / recovery.RECOVERY_KIT_NAME
    old_kit = kit.read_bytes()
    old_code = custody["code"]
    settings = service.settings_path.read_bytes()
    assert service.status()["destination_available"]
    assert recovery.recover_master_key(kit, old_code) == b"K" * 32

    other = recovery.RecoveryService(root / "other-data", b"F" * 32, backups)
    monkeypatch.setattr(other, "_load_code", lambda: None)
    with pytest.raises(recovery.RecoveryError, match="already has a recovery kit"):
        other.configure_selection(selected["selection_id"])
    assert kit.read_bytes() == old_kit
    assert not other.settings_path.exists()

    with monkeypatch.context() as failure:
        failure.setattr(service, "_write_settings", Mock(side_effect=OSError("write refused")))
        with pytest.raises(OSError, match="write refused"):
            service.configure_selection(selected["selection_id"])
    assert kit.read_bytes() == old_kit
    assert custody["code"] == old_code
    assert service.settings_path.read_bytes() == settings

    # An OS-reported network mount must be refused without opening that mount.
    mount_table[-1] = replace(drive_mount, local=False)
    with monkeypatch.context() as network:
        opened = Mock(side_effect=AssertionError("network mount was opened"))
        network.setattr(recovery, "hold_directory", opened)
        assert selected not in recovery.available_recovery_destinations()
        assert not service.status()["destination_available"]
        opened.assert_not_called()

    mount_table[-1] = drive_mount
    with monkeypatch.context() as replacement:
        replacement.setattr(recovery, "storage_identity", lambda *_: "replacement-volume")
        replacement.setattr(recovery_volumes, "storage_identity", lambda *_: "replacement-volume")
        with pytest.raises(recovery.RecoveryError, match="changed or is unavailable"):
            service.configure_selection(selected["selection_id"])
        assert not service.status()["destination_available"]

    original = drive / "previous-destination"
    destination.rename(original)
    destination.symlink_to(original, target_is_directory=True)
    assert selected not in recovery.available_recovery_destinations()
    assert not service.status()["destination_available"]
    with pytest.raises(recovery.RecoveryError):
        service.configure_selection(selected["selection_id"])
    assert (original / kit.name).read_bytes() == old_kit
    assert custody["code"] == old_code
    assert service.settings_path.read_bytes() == settings

    destination.unlink()
    original.rename(destination)
    # #115: choosing the same drive again keeps its kit and the retained code.
    # The code is shown again only while the owner has not confirmed saving it.
    committed = service.configure_selection(selected["selection_id"])
    assert committed["recovery_code"] == old_code
    assert custody["code"] == old_code
    assert kit.read_bytes() == old_kit
    service.confirm_recovery_code(saved=True)
    assert "recovery_code" not in service.configure_selection(selected["selection_id"])
    assert recovery.recover_master_key(kit, old_code) == b"K" * 32


def test_zero_file_id_is_admitted_only_for_a_windows_volume_root(monkeypatch, tmp_path):
    """FAT-family roots have no file ID; nothing else may present a zero one."""
    import stat as stat_module
    from types import SimpleNamespace

    from sentriface import backup_proof

    def without_id(directory):
        mode = stat_module.S_IFDIR if directory else stat_module.S_IFREG
        return SimpleNamespace(lstat=lambda: SimpleNamespace(st_mode=mode, st_ino=0, st_nlink=1, st_dev=7))

    for directory in (True, False):
        monkeypatch.setattr(backup_proof, "win_long_path", lambda _path, directory=directory: without_id(directory))
        with pytest.raises(OSError, match="Ambiguous"):
            backup_proof.identity(tmp_path / "SentriFace Backup", directory=directory)
    monkeypatch.setattr(backup_proof, "win_long_path", lambda _path: without_id(True))
    root = Path(tmp_path.anchor)
    if os.name == "nt":
        assert backup_proof.identity(root, directory=True) == (7, 0)
    else:
        with pytest.raises(OSError, match="Ambiguous"):
            backup_proof.identity(root, directory=True)


@pytest.mark.skipif(sys.platform == "darwin", reason="macOS volumes carry no filesystem name here")
def test_fat32_destination_refuses_a_copy_too_large_for_one_file(monkeypatch, tmp_path):
    from dataclasses import replace

    from sentriface import recovery as recovery_module
    from test_issue115_backup_retention import FIXTURE_KEY, source_at

    codes = {}
    monkeypatch.setattr("sentriface.recovery._store_recovery_code", lambda path, code: codes.update({path: code}))
    monkeypatch.setattr("sentriface.recovery._load_recovery_code", codes.get)
    store, service, _, _ = source_at(tmp_path / "source", 1)
    recovery = recovery_module.RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    destination = tmp_path / "drive"
    recovery.configure(destination)
    recovery.confirm_recovery_code(saved=True)
    real = recovery_module.volumes
    monkeypatch.setattr(recovery_module, "volumes", lambda: [replace(item, filesystem="msdos") for item in real()])
    monkeypatch.setattr(recovery_module, "_FAT_MAX_FILE_BYTES", 1)
    with pytest.raises(recovery_module.SafetyCopyTooLarge, match="larger than 4 GB.*exFAT or NTFS"):
        recovery.automatic_backup_if_due()
    assert recovery.status()["automatic_backup_status"] == "file-too-large"
    assert not list(destination.glob("*.sfbackup.enc")) and not list(destination.glob("*.tmp"))
    monkeypatch.setattr(recovery_module, "_FAT_MAX_FILE_BYTES", 2**32 - 1)
    recovery.retry_after = 0
    assert recovery.automatic_backup_if_due() is not None
