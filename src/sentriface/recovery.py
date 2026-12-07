from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import stat
import sys
import uuid
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from sentriface.backup_crypto import encrypt_to_stream
from sentriface.backup_service import BackupRecord, BackupService
from sentriface.recovery_volumes import (
    LocalDirectory,
    Volume,
    hold_directory,
    legacy_path,
    storage_identity,
    volume_for,
    volumes,
)


RECOVERY_SERVICE = "SentriFace Edge disaster recovery"
RECOVERY_KIT_NAME = "sentriface-recovery-kit.json"
SETTINGS_NAME = "recovery-settings.json"
LINUX_SOURCE_RECOVERY_NAME = ".sentriface-linux-source-recovery"
SCRYPT_N = 2**15
SCRYPT_R = 8
SCRYPT_P = 1
BACKUP_FOLDER = "SentriFace Backup"
_SELECTION_KEY = secrets.token_bytes(32)


class RecoveryError(RuntimeError):
    """Raised when disaster recovery cannot proceed safely."""


def available_recovery_destinations() -> list[dict[str, str]]:
    """Return selectable, writable local volumes with server-issued selection IDs."""
    return sorted(
        ({
            "label": volume.root.name or str(volume.root),
            "path": str(volume.root / BACKUP_FOLDER),
            "selection_id": selection_id,
        } for volume, _, selection_id in _destination_choices()),
        key=lambda item: item["label"].casefold(),
    )


def _destination_choices():
    table = volumes()
    for volume in table:
        if not volume.selectable or not volume.writable or not volume.local:
            continue
        destination = volume.root / BACKUP_FOLDER
        try:
            admitted = _require_local_volume(destination, table)
            if volume != admitted:
                continue
            with hold_directory(destination, volume, table, allow_missing=True) as directory:
                if not directory.writable():
                    continue
                identity = storage_identity(volume, directory.fd)
        except (OSError, RecoveryError):
            continue
        message = json.dumps([str(volume.root), volume.identity, identity]).encode()
        yield volume, identity, hmac.digest(_SELECTION_KEY, message, "sha256").hex()


def _require_local_volume(destination: Path, table: list[Volume]) -> Volume:
    rejected = "Safety copy must be on an available local or removable drive"
    volume = volume_for(destination, table)
    if not volume or not volume.local or not volume.writable:
        raise RecoveryError(rejected)
    if sys.platform == "darwin" and destination.is_relative_to("/Volumes") and not volume.selectable:
        raise RecoveryError(rejected)
    if any(name.casefold() in {"cloudstorage", "mobile documents", "onedrive", "dropbox"}
           or name.casefold().startswith(("onedrive - ", "google drive"))
           for name in destination.parts[1:]):
        raise RecoveryError("Safety copy cannot use a cloud storage location")
    for entry in (*destination.parents, destination):
        if os.name == "nt" and (any(character in entry.name for character in ':<>|?*"') or
                                (entry.name and entry.name.endswith((" ", "."))) or entry.is_reserved()):
            raise RecoveryError(rejected)
        covering = volume_for(entry, table)
        if not covering or not covering.local:
            raise RecoveryError(rejected)
    return volume


def _external_backups(directory: LocalDirectory):
    exports = []
    for name in directory.names():
        if not name.endswith(".sfbackup.enc"):
            continue
        try:
            info = directory.stat(name)
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            exports.append((name, info.st_mtime))
    return sorted(exports, key=lambda item: item[1], reverse=True)


class RecoveryService:
    def __init__(self, data_dir: Path, master_key: bytes, backups: BackupService, *, linux_source_onnx: bool = False) -> None:
        self.data_dir = data_dir
        self.master_key = master_key
        self.backups = backups
        self.settings_path = data_dir / SETTINGS_NAME
        self._destination_lock = RLock()
        self.linux_source_onnx = linux_source_onnx
        if linux_source_onnx:
            self._source_root()

    def _source_root(self) -> Path:
        from sentriface.secure_storage import _linux_source_authority, load_linux_source_master_key, StorageSecurityError
        root = _linux_source_authority(self.data_dir, explicit_source_onnx=self.linux_source_onnx)
        try:
            key = load_linux_source_master_key(root, explicit_source_onnx=True)
        except StorageSecurityError:
            raise RecoveryError("Source recovery authority could not be authenticated") from None
        if not secrets.compare_digest(key, self.master_key):
            raise RecoveryError("Source recovery custody does not match authority")
        return root

    def _load_code(self) -> str | None:
        if not self.linux_source_onnx:
            return _load_recovery_code(self.data_dir)
        from sentriface.secure_files import is_protected_file, read_protected_bytes
        root = self._source_root()
        path = root / LINUX_SOURCE_RECOVERY_NAME
        if not path.exists() and not path.is_symlink():
            if self._read_settings().get("destination"):
                raise RecoveryError("Source recovery secret is missing for configured authority")
            return None
        try:
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 1:
                raise ValueError("unsafe custody")
            if not is_protected_file(path):
                raise ValueError("unprotected custody")
            record = json.loads(read_protected_bytes(path, self.master_key))
            code = record["code"]
            if record.get("authority") != _account(root) or not isinstance(code, str) or (not code.startswith("SF1-") or len(code) != 47):
                raise ValueError("invalid custody")
            return code
        except Exception:
            raise RecoveryError("Source recovery custody is invalid or belongs to another authority") from None

    def _store_code(self, code: str) -> None:
        if not self.linux_source_onnx:
            _store_recovery_code(self.data_dir, code)
            return
        from sentriface.secure_files import write_protected_bytes
        root = self._source_root()
        path = root / LINUX_SOURCE_RECOVERY_NAME
        # Secure staging keeps even temporary encrypted custody owner-only.
        temporary = root / f".{LINUX_SOURCE_RECOVERY_NAME}.{uuid.uuid4().hex}"
        try:
            fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            os.close(fd)
            write_protected_bytes(temporary, json.dumps({"authority": _account(root), "code": code}).encode(), self.master_key, mode=0o600)
            temporary.chmod(0o600)
            os.replace(temporary, path)
            directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            temporary.unlink(missing_ok=True)

    def _clear_code(self) -> None:
        if self.linux_source_onnx:
            (self._source_root() / LINUX_SOURCE_RECOVERY_NAME).unlink(missing_ok=True)
            return
        try:
            import keyring
            keyring.delete_password(RECOVERY_SERVICE, _account(self.data_dir))
        except Exception as exc:
            raise RecoveryError("The staged recovery code could not be removed from the OS vault") from exc

    def configure_selection(self, selection_id: str) -> dict[str, object]:
        if len(selection_id) != 64 or not selection_id.isascii():
            raise RecoveryError("Refresh the drive list and choose a connected drive")
        with self._destination_lock:
            for volume, identity, candidate_id in _destination_choices():
                if hmac.compare_digest(selection_id, candidate_id):
                    return self._configure(volume.root / BACKUP_FOLDER, (volume, identity))
        raise RecoveryError("The selected drive changed or is unavailable. Refresh the drive list and choose again.")

    def configure(self, destination: Path) -> dict[str, object]:
        """Configure a local destination for trusted source-runtime callers."""
        with self._destination_lock:
            return self._configure(legacy_path(destination))

    def _configure(self, destination: Path, selected: tuple[Volume, str] | None = None) -> dict[str, object]:
        table = volumes()
        volume = _require_local_volume(destination, table)
        if selected and volume != selected[0]:
            raise RecoveryError("The selected drive changed. Refresh the drive list and choose again.")
        data_root = self.data_dir.resolve()
        if destination == data_root or data_root in destination.parents:
            raise RecoveryError("Disaster recovery destination must be outside the SentriFace data directory")
        # A configured but missing/corrupt secret is a recovery failure, not
        # permission to silently rotate it and orphan the existing recovery kit.
        previous_settings = self._read_settings()
        previous_code = self._load_code()
        if previous_settings.get("destination") and not previous_code:
            raise RecoveryError("The configured recovery code is unavailable")
        code = _new_recovery_code()
        with hold_directory(destination, volume, table, create=True,
                            expected_identity=selected[1] if selected else None) as directory:
            # Another installation may already use this drive. Preserve its
            # only recovery kit unless our current code authenticates the key.
            try:
                info = directory.stat(RECOVERY_KIT_NAME)
            except FileNotFoundError:
                info = None
            if info is not None:
                try:
                    if not previous_code or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                        raise RecoveryError("Unrecognized kit")
                    with directory.open(RECOVERY_KIT_NAME, "rb") as source:
                        key = _recover_master_key(source.read(4096), previous_code)
                    if not hmac.compare_digest(key, self.master_key):
                        raise RecoveryError("Unrecognized kit")
                except (OSError, RecoveryError):
                    raise RecoveryError("This drive already has a recovery kit for another configuration. Choose a different drive.") from None
            staged = f".{RECOVERY_KIT_NAME}.{uuid.uuid4().hex}.tmp"
            previous = f".{RECOVERY_KIT_NAME}.{uuid.uuid4().hex}.previous"
            moved = published = stored = False
            try:
                _write_recovery_kit(directory, staged, self.master_key, code)
                if info is not None:
                    directory.replace(RECOVERY_KIT_NAME, previous)
                    moved = True
                self._store_code(code)
                stored = True
                directory.replace(staged, RECOVERY_KIT_NAME)
                published = True
                self._write_settings({
                    "destination": str(destination),
                    "configured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    **({"volume_identity": selected[1]} if selected else {}),
                })
            except Exception:
                try:
                    if moved:
                        directory.replace(previous, RECOVERY_KIT_NAME)
                    elif published:
                        directory.unlink(RECOVERY_KIT_NAME)
                finally:
                    if stored:
                        if previous_code:
                            self._store_code(previous_code)
                        else:
                            self._clear_code()
                raise
            else:
                with suppress(OSError):
                    directory.unlink(previous)
            finally:
                with suppress(OSError):
                    directory.unlink(staged)
        return {**self._status(configured_code=True), "recovery_code": code}

    def status(self) -> dict[str, object]:
        with self._destination_lock:
            return self._status()

    def _status(self, *, configured_code: bool = False) -> dict[str, object]:
        settings = self._read_settings()
        destination_value = str(settings.get("destination") or "")
        exports = []
        available = shares_drive = kit_present = False
        if destination_value:
            destination = legacy_path(Path(destination_value))
            try:
                volume, table = self._check_configured_directory(destination, settings)
                with hold_directory(destination, volume, table, expected_identity=settings.get("volume_identity")) as directory:
                    available = True
                    if os.name == "nt":
                        data_volume = volume_for(self.data_dir.resolve(), table)
                        shares_drive = bool(data_volume and data_volume.identity == volume.identity)
                    else:
                        shares_drive = directory.stat(".").st_dev == self.data_dir.stat().st_dev
                    exports = _external_backups(directory)
                    info = directory.stat(RECOVERY_KIT_NAME)
                    kit_present = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            except (OSError, RecoveryError):
                pass
        return {
            "configured": bool(destination_value and (configured_code or self._load_code())),
            "destination": destination_value,
            "destination_available": available,
            "destination_shares_data_drive": shares_drive,
            "recovery_kit_present": kit_present,
            "last_external_backup": datetime.fromtimestamp(exports[0][1], timezone.utc).isoformat(timespec="seconds") if exports else "",
            "last_external_backup_path": str(destination / exports[0][0]) if exports else "",
            "external_backup_count": len(exports),
            "external_retention_limit": self.backups.retention_limit,
        }

    def automatic_backup_if_due(self, interval_hours: int = 24) -> BackupRecord | None:
        with self._destination_lock:
            return self._automatic_backup_if_due(interval_hours)

    def _check_configured_directory(self, destination: Path, settings: dict[str, object]) -> tuple[Volume, list[Volume]]:
        table = volumes()
        volume = _require_local_volume(destination, table)
        identity = settings.get("volume_identity")
        if identity and volume.root / BACKUP_FOLDER != destination:
            raise RecoveryError("The configured safety-copy drive is unavailable")
        return volume, table

    def _automatic_backup_if_due(self, interval_hours: int) -> BackupRecord | None:
        status = self.status()
        if not status["configured"] or not status["destination_available"] or not status["recovery_kit_present"]:
            return None
        last = str(status["last_external_backup"] or "")
        if last:
            created = datetime.fromisoformat(last)
            if datetime.now(timezone.utc) - created < timedelta(hours=max(1, interval_hours)):
                return None
        destination = legacy_path(Path(str(status["destination"])))
        code = self._load_code()
        if not code:
            raise RecoveryError("Automatic recovery backup key is unavailable from the OS vault")
        # Refuse before publishing/retention if the export below would refuse.
        backup = self.backups.create_backup(reason="automatic-recovery", require_export_headroom=True)
        target = f"{backup.backup_id}.sfbackup.enc"
        with TemporaryDirectory(prefix=".recovery-export-", dir=self.data_dir) as staging:
            portable = self.backups.export_backup(backup.backup_id, Path(staging) / "recovery.sfbackup")
            settings = self._read_settings()
            volume, table = self._check_configured_directory(destination, settings)
            with hold_directory(destination, volume, table, expected_identity=settings.get("volume_identity")) as directory:
                temporary = f".{uuid.uuid4().hex}.tmp"
                try:
                    with directory.open(temporary, "xb") as output:
                        encrypt_to_stream(portable, output, code)
                        output.flush()
                        os.fsync(output.fileno())
                    directory.replace(temporary, target)
                finally:
                    with suppress(OSError):
                        directory.unlink(temporary)
        self._prune_external_backups(destination)
        return backup

    def _prune_external_backups(self, destination: Path) -> None:
        destination = legacy_path(destination)
        settings = self._read_settings()
        volume, table = self._check_configured_directory(destination, settings)
        with hold_directory(destination, volume, table, expected_identity=settings.get("volume_identity")) as directory:
            for obsolete, _ in _external_backups(directory)[max(1, self.backups.retention_limit):]:
                directory.unlink(obsolete)

    def _read_settings(self) -> dict[str, object]:
        try:
            payload = json.loads(self.settings_path.read_text(encoding="utf-8"))
            if self.linux_source_onnx and (not isinstance(payload, dict) or not isinstance(payload.get("destination"), str) or not payload["destination"]):
                raise RecoveryError("Source recovery settings are invalid")
            return payload if isinstance(payload, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, json.JSONDecodeError):
            if self.linux_source_onnx:
                raise RecoveryError("Source recovery settings could not be read safely") from None
            return {}

    def _write_settings(self, payload: dict[str, object]) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        temporary = self.settings_path.with_name(f".{SETTINGS_NAME}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("x", encoding="utf-8") as output:
                json.dump(payload, output, indent=2, sort_keys=True)
                output.write("\n")
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.settings_path)
        finally:
            temporary.unlink(missing_ok=True)


def recover_master_key(kit_path: Path, recovery_code: str) -> bytes:
    try:
        with kit_path.open("rb") as source:
            return _recover_master_key(source.read(4096), recovery_code)
    except OSError as exc:
        raise RecoveryError("Recovery code is incorrect or the recovery kit is damaged") from exc


def _recover_master_key(contents: bytes, recovery_code: str) -> bytes:
    try:
        payload = json.loads(contents)
        salt = _unb64(payload["salt"])
        nonce = _unb64(payload["nonce"])
        wrapped = _unb64(payload["wrapped_master_key"])
        key = AESGCM(_derive_recovery_key(recovery_code, salt)).decrypt(nonce, wrapped, b"sentriface-recovery-kit-v1")
    except (KeyError, TypeError, ValueError, InvalidTag) as exc:
        raise RecoveryError("Recovery code is incorrect or the recovery kit is damaged") from exc
    if len(key) != 32:
        raise RecoveryError("Recovery kit contains an invalid storage key")
    return key


def _write_recovery_kit(directory: LocalDirectory, name: str, master_key: bytes, recovery_code: str) -> None:
    salt = os.urandom(16)
    nonce = os.urandom(12)
    wrapped = AESGCM(_derive_recovery_key(recovery_code, salt)).encrypt(nonce, master_key, b"sentriface-recovery-kit-v1")
    payload = {
        "format": "sentriface-recovery-kit",
        "version": 1,
        "kdf": "scrypt",
        "n": SCRYPT_N,
        "r": SCRYPT_R,
        "p": SCRYPT_P,
        "salt": _b64(salt),
        "nonce": _b64(nonce),
        "wrapped_master_key": _b64(wrapped),
    }
    with directory.open(name, "xb") as output:
        output.write((json.dumps(payload, indent=2, sort_keys=True) + "\n").encode())
        output.flush()
        os.fsync(output.fileno())


def _derive_recovery_key(code: str, salt: bytes) -> bytes:
    if not isinstance(code, str) or len(code) < 32:
        raise RecoveryError("Recovery code is invalid")
    return Scrypt(salt=salt, length=32, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P).derive(code.encode("utf-8"))


def _new_recovery_code() -> str:
    return "SF1-" + secrets.token_urlsafe(32)


def _account(data_dir: Path) -> str:
    return hashlib.sha256(str(data_dir.resolve()).casefold().encode("utf-8")).hexdigest()


def _store_recovery_code(data_dir: Path, code: str) -> None:
    try:
        import keyring
        keyring.set_password(RECOVERY_SERVICE, _account(data_dir), code)
    except Exception as exc:
        raise RecoveryError(f"Recovery code could not be stored in the OS vault: {exc}") from exc


def _load_recovery_code(data_dir: Path) -> str | None:
    try:
        import keyring
        return keyring.get_password(RECOVERY_SERVICE, _account(data_dir))
    except Exception as exc:
        raise RecoveryError(f"Recovery code could not be read from the OS vault: {exc}") from exc


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + ("=" * (-len(value) % 4)))
