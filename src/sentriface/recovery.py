from __future__ import annotations

import base64
import hashlib
import json
import hmac
import shutil
import time
import os
import re
import secrets
import stat
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from contextlib import ExitStack, nullcontext

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from sentriface.backup_proof import (
    MAX_ROTATION_DELETIONS, ProofBook, file_digest, identity, publish_new_file,
    root_lock, sync_directory, unlink_owned,
)
from sentriface.backup_service import BackupRecord, BackupService


RECOVERY_SERVICE = "SentriFace Edge disaster recovery"
RECOVERY_KIT_NAME = "sentriface-recovery-kit.json"
SETTINGS_NAME = "recovery-settings.json"
LINUX_SOURCE_RECOVERY_NAME = ".sentriface-linux-source-recovery"
SCRYPT_N = 2**15
SCRYPT_R = 8
SCRYPT_P = 1


class RecoveryError(RuntimeError):
    """Raised when disaster recovery cannot proceed safely."""


def available_recovery_destinations() -> list[dict[str, str]]:
    """Return simple local-drive choices without exposing the live data drive."""
    candidates: list[Path] = []
    if os.name == "nt":
        import ctypes

        system_drive = Path(os.environ.get("SystemDrive", "C:")).drive.casefold()
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
        for index in range(26):
            if not bitmask & (1 << index):
                continue
            root = Path(f"{chr(65 + index)}:\\")
            drive_type = ctypes.windll.kernel32.GetDriveTypeW(str(root))
            if drive_type in {2, 3} and root.drive.casefold() != system_drive:
                candidates.append(root)
    elif sys.platform == "darwin":
        volume_root = Path("/Volumes")
        candidates.extend(volume_root.iterdir() if volume_root.is_dir() else [])
    else:
        user = os.environ.get("USER", "")
        for root in (Path("/media") / user, Path("/run/media") / user, Path("/mnt")):
            candidates.extend(root.iterdir() if root.is_dir() else [])

    choices: list[dict[str, str]] = []
    seen: set[str] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            identity = str(resolved).casefold()
            if resolved == Path("/").resolve() or identity in seen or not candidate.is_dir():
                continue
            if not os.access(candidate, os.W_OK):
                continue
        except OSError:
            continue
        seen.add(identity)
        choices.append({
            "label": candidate.name or str(candidate),
            "path": str(candidate / "SentriFace Backup"),
        })
    return sorted(choices, key=lambda item: item["label"].casefold())


def _shares_volume(first: Path, second: Path) -> bool:
    try:
        return first.stat().st_dev == second.stat().st_dev
    except OSError:
        return False


def _linux_mount_type(destination: Path) -> str:
    mount_type = ""
    depth = -1
    try:
        with Path("/proc/self/mountinfo").open(encoding="utf-8") as mounts:
            for line in mounts:
                before, _, after = line.partition(" - ")
                if not after:
                    continue
                mount_name = re.sub(
                    r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), before.split()[4],
                )
                mount = Path(mount_name)
                if len(mount.parts) >= depth and destination.is_relative_to(mount):
                    mount_type, depth = after.split()[0], len(mount.parts)
    except (OSError, IndexError, UnicodeError) as exc:
        raise RecoveryError("The Safety Copy filesystem could not be identified") from exc
    return mount_type


def _require_local_destination(destination: Path) -> None:
    """Check the local volume before opening, creating or reading recovery files."""
    if ".." in destination.parts or str(destination).startswith(("\\\\", "//")):
        raise RecoveryError("Disaster recovery destination must be a local or removable drive")
    if os.name == "nt" and destination.drive:
        import ctypes

        drive_type = ctypes.windll.kernel32.GetDriveTypeW(f"{destination.drive}\\")
        if drive_type not in {2, 3}:
            raise RecoveryError("Disaster recovery destination must be an available local or removable drive")
    elif os.name == "posix" and os.uname().sysname == "Linux":
        mount_type = _linux_mount_type(destination.absolute())
        if not mount_type or mount_type in {"nfs", "nfs4", "cifs", "smb3", "9p", "ceph", "afs", "davfs", "glusterfs"} or mount_type.startswith("fuse."):
            raise RecoveryError("Disaster recovery destination must be a local or removable filesystem")
    elif os.name == "posix" and os.uname().sysname == "Darwin":
        import subprocess

        try:
            lines = subprocess.run(
                ["/sbin/mount"], check=True, capture_output=True, text=True, timeout=5,
            ).stdout.splitlines()
        except (OSError, subprocess.SubprocessError) as exc:
            raise RecoveryError("The Safety Copy filesystem could not be identified") from exc
        matches = []
        for line in lines:
            _, mark, location = line.partition(" on ")
            path, _, options = location.rpartition(" (")
            if mark and path and destination.absolute().is_relative_to(Path(path)):
                matches.append((len(Path(path).parts), "local" in options.removesuffix(")").split(", ")))
        if not matches or not max(matches)[1]:
            raise RecoveryError("Disaster recovery destination must be a local or removable filesystem")


class RecoveryService:
    def __init__(self, data_dir: Path, master_key: bytes, backups: BackupService, *, linux_source_onnx: bool = False) -> None:
        self.data_dir = data_dir
        self.master_key = master_key
        self.backups = backups
        self.settings_path = data_dir / SETTINGS_NAME
        self.linux_source_onnx = linux_source_onnx
        self.last_attempt = ""
        self.retry_after = 0.0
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

    def configure(self, destination: Path) -> dict[str, object]:
        _require_local_destination(destination)
        destination = destination.expanduser().absolute()
        if os.name == "posix" and os.uname().sysname == "Darwin":
            # macOS passes temporary folders via its two built-in aliases.
            # Normalize only those aliases, then check every remaining part.
            for name in ("var", "tmp"):
                alias = Path("/") / name
                canonical = Path("/private") / name
                if destination.is_relative_to(alias) and alias.is_symlink() and alias.resolve() == canonical:
                    destination = canonical / destination.relative_to(alias)
                    _require_local_destination(destination)
                    break
        data_root = self.data_dir.resolve()
        self._check_destination_path(destination, allow_missing=True)
        if destination.resolve() == data_root or data_root in destination.resolve().parents:
            raise RecoveryError("Disaster recovery destination must be outside the SentriFace data directory")
        with self.backups.backup_lock(), root_lock(destination), root_lock(self.data_dir / ".recovery-custody"):
            self._check_destination_path(destination)
            original = self._read_settings()
            code = self._load_code()
            first_setup = not original.get("destination")
            code_pending = first_setup or original.get("recovery_code_pending") is True
            if not code and not first_setup:
                raise RecoveryError("The existing recovery code is unavailable. Previous copies were preserved.")
            kit = destination / RECOVERY_KIT_NAME
            if kit.exists() or kit.is_symlink():
                if not code:
                    raise RecoveryError("This destination already contains another recovery kit")
                self._kit_digest(destination, code)
            else:
                if not code:
                    code = _new_recovery_code()
                    self._store_code(code)
                _write_recovery_kit(kit, self.master_key, code)
                self._kit_digest(destination, code)
            self._write_settings({
                "destination": str(destination),
                "configured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "proof_policy": 1,
                "recovery_code_pending": code_pending,
            })
            self.last_attempt = ""
            self.retry_after = 0.0
            result = self.status()
            if code_pending:
                result["recovery_code"] = code
            return result

    def confirm_recovery_code(self, *, saved: bool) -> dict:
        with root_lock(self.data_dir / ".recovery-custody"):
            settings = self._read_settings()
            if settings.get("recovery_code_pending") is not True:
                return {}
            code = self._load_code()
            if not code:
                raise RecoveryError("The recovery code is unavailable from its vault")
            if saved:
                settings["recovery_code_pending"] = False
                self._write_settings(settings)
                return {}
            return {"recovery_code": code}


    @staticmethod
    def _check_destination_path(destination: Path, *, allow_missing: bool = False) -> None:
        for part in (*reversed(destination.parents), destination):
            try:
                identity(part, directory=True)
            except FileNotFoundError:
                if not allow_missing:
                    raise

    def _kit_digest(self, destination: Path, code: str) -> str:
        kit = destination / RECOVERY_KIT_NAME
        digest = file_digest(kit)
        if not secrets.compare_digest(recover_master_key(kit, code), self.master_key) or file_digest(kit) != digest:
            raise RecoveryError("The recovery kit does not match this installation")
        return digest

    def _proof_book(self, destination: Path, code: str, kit_digest: str, *, staging=False) -> ProofBook:
        custody = hmac.digest(self.master_key, b"sentriface/recovery-code/" + code.encode(), "sha256").hex()
        scope = (
            str(self.data_dir.resolve()), str(destination.resolve()), *identity(destination, directory=True),
            kit_digest, custody, self.backups._supported_version(0), self.backups.app_version,
        )
        inventory = self.data_dir / ".recovery-proofs"
        suffix = hashlib.sha256(json.dumps(scope).encode()).hexdigest()
        path = inventory / f"{'staging' if staging else 'archives'}-{suffix}"
        if inventory.exists():
            identity(inventory, directory=True)
        return ProofBook(path, self.master_key, scope)

    def _require_proof_slot(self, book: ProofBook) -> None:
        root = book.path.parent
        if root.is_dir() and not book.path.exists():
            names = (item.name for item in root.iterdir() if item.name.startswith(book.path.name.split("-")[0] + "-"))
            if sum(1 for _, _name in zip(range(32), names)) >= 32:
                raise RecoveryError("The Safety Copy proof inventory is full")

    @staticmethod
    def _archive_matches(destination: Path, receipt: dict) -> bool:
        name = receipt["name"]
        if Path(name).name != name or not name.endswith(".sfbackup.enc"):
            return False
        file = destination / name
        try:
            expected = tuple(receipt["identity"])
            return identity(file) == expected and file_digest(file) == receipt["digest"] and identity(file) == expected
        except OSError:
            return False

    def _external_status(self, destination: Path, code: str | None):
        self._check_destination_path(destination)
        count = 0
        for path in destination.glob("*.sfbackup.enc"):
            try:
                identity(path)
            except OSError:
                continue
            count += 1
        kit_present = (destination / RECOVERY_KIT_NAME).is_file()
        if not code or not kit_present:
            return count, kit_present, None
        # The receipt records a kit previously authenticated with this custody.
        # Validate its bytes here and verify the full kit for every new proof.
        kit = destination / RECOVERY_KIT_NAME
        if kit.stat().st_size > 16_384:
            return count, kit_present, None
        book = self._proof_book(destination, code, file_digest(kit))
        matching = next((item for item in list(reversed(book.read()))[:MAX_ROTATION_DELETIONS + 1] if self._archive_matches(destination, item)), None)
        return count, kit_present, matching

    def status(self) -> dict[str, object]:
        failure = False
        try:
            settings = self._read_settings()
        except RecoveryError:
            settings = {}
            failure = True
        destination_value = str(settings.get("destination") or "")
        destination = Path(destination_value) if destination_value else None
        code = None
        try:
            code = self._load_code()
        except RecoveryError:
            failure = True
        latest = None
        count = 0
        kit_present = False
        available = False
        if destination:
            try:
                _require_local_destination(destination)
                available = destination.is_dir()
            except RecoveryError:
                failure = True
        if available:
            try:
                count, kit_present, latest = self._external_status(destination, code)
            except (OSError, RecoveryError, ValueError):
                failure = True
        if latest and settings.get("recovery_code_pending") is not True:
            state = "usable"
        elif latest:
            state = "unconfirmed"
        elif destination and not available:
            state = "destination-unavailable"
        elif failure or self.last_attempt == "verification-failed":
            state = "verification-failed"
        elif count:
            state = "unconfirmed"
        else:
            state = "no-proven-copy"
        return {
            "configured": bool(destination_value and code),
            "legacy_configuration": bool(destination_value and code and not settings.get("proof_policy")),
            "recovery_code_pending": settings.get("recovery_code_pending") is True,
            "destination": destination_value,
            "destination_available": available,
            "destination_shares_data_drive": bool(destination and _shares_volume(destination, self.data_dir)),
            "recovery_kit_present": kit_present,
            "last_external_backup": datetime.fromtimestamp(latest.get("captured", latest["published"]), timezone.utc).isoformat(timespec="seconds") if state == "usable" else "",
            "last_external_backup_path": str(destination / latest["name"]) if state == "usable" else "",
            "external_backup_count": count,
            "external_retention_limit": self.backups.retention_limit,
            "recoverability": state,
            "automatic_backup_status": self.last_attempt,
        }

    def automatic_backup_if_due(self, interval_hours: int = 24, *, capture_gate=None) -> BackupRecord | None:
        if time.monotonic() < self.retry_after:
            return None
        with ExitStack() as gate:
            gate.enter_context(capture_gate() if capture_gate else nullcontext())
            with self.backups.backup_lock():
                destination_name = str(self._read_settings().get("destination") or "")
                if not destination_name:
                    return None
                destination = Path(destination_name)
                try:
                    _require_local_destination(destination)
                    if not destination.is_dir():
                        self.last_attempt = "destination-unavailable"
                        return None
                    self._check_destination_path(destination)
                    with root_lock(destination):
                        return self._automatic_backup(destination, interval_hours, gate.close)
                except Exception as exc:
                    self.last_attempt = ("storage-pressure" if isinstance(exc, OSError) and exc.errno == 28
                                         or "free space" in str(exc).lower() else "verification-failed")
                    self.retry_after = time.monotonic() + 300
                    raise

    def _automatic_backup(self, destination: Path, interval_hours: int, release_capture) -> BackupRecord | None:
        destination_id = identity(destination, directory=True)
        if not (destination / RECOVERY_KIT_NAME).is_file():
            self.last_attempt = "verification-failed"
            return None
        code = self._load_code()
        if not code:
            self.last_attempt = "verification-failed"
            return None
        kit_digest = self._kit_digest(destination, code)
        book = self._proof_book(destination, code, kit_digest)
        newest = next((item for item in list(reversed(book.read()))[:MAX_ROTATION_DELETIONS + 1] if self._archive_matches(destination, item)), None)
        if newest and 0 <= time.time() - newest.get("captured", newest["published"]) < max(1, interval_hours) * 3600:
            return None
        staging_book = self._proof_book(destination, code, kit_digest, staging=True)
        self._require_proof_slot(book)
        self._require_proof_slot(staging_book)
        self._reconcile_staging(destination, destination_id, staging_book)
        pending = ProofBook(self.backups.backup_dir / ".automatic-recovery-capture", self.master_key, (
            str(self.backups.backup_dir.resolve()), *identity(self.backups.backup_dir, directory=True),
            self.backups._supported_version(0), self.backups.app_version,
        ))
        snapshot = next(iter(reversed(pending.read())), None)
        backup = next(
            (record for record in self.backups.list_backups() if record.backup_id == snapshot["name"]), None,
        ) if snapshot else None
        space_margin = 64 * 1024 * 1024
        destination_free = shutil.disk_usage(destination).free
        if (backup is None or not self.backups._proof_matches(snapshot)
                or destination_free < backup.size_bytes + space_margin):
            if destination_free <= space_margin:
                raise RecoveryError("Not enough free space on the Safety Copy destination")

            def register_capture(record, staging):
                if shutil.disk_usage(destination).free < record.size_bytes + space_margin:
                    raise RecoveryError("Not enough free space on the Safety Copy destination")
                pending.publish(
                    record.backup_id, self.backups._artifact_digest(staging), identity(staging, directory=True),
                    present=lambda _name: False,
                )

            backup = self.backups.create_backup(
                reason="automatic-recovery", require_export_headroom=True, rotate=False, require_recovery_eligible=True,
                register_publication=register_capture,
            )
            snapshot = pending.read()[-1]
        release_capture()
        if shutil.disk_usage(destination).free < backup.size_bytes + space_margin:
            raise RecoveryError("Not enough free space on the Safety Copy destination")
        if identity(destination, directory=True) != destination_id:
            raise RecoveryError("The Safety Copy destination changed")
        target = destination / f"{backup.backup_id}-{uuid.uuid4().hex}.sfbackup.enc"
        def register_staging(path: Path) -> None:
            staging_book.publish(
                path.name, "0" * 64, identity(path),
                present=lambda name: Path(name).name == name and (destination / name).is_file(),
            )

        self.backups.export_encrypted_backup(
            backup.backup_id, target, code, exclusive=True, register_staging=register_staging,
        )
        if target.stat().st_size > 20_000_000_000:
            raise RecoveryError("The Safety Copy exceeds the supported encrypted import size")
        exported_id = identity(target)
        digest = self.backups.prove_encrypted_export(target, code)
        if (identity(destination, directory=True) != destination_id or identity(target) != exported_id
                or file_digest(destination / RECOVERY_KIT_NAME) != kit_digest):
            raise RecoveryError("The Safety Copy or its destination changed during verification")
        entries = book.publish(
            target.name, digest, exported_id,
            captured=snapshot["published"],
            present=lambda name: Path(name).name == name and (destination / name).is_file(),
        )
        self.last_attempt = "usable"
        self._prune_external_backups(destination, destination_id, kit_digest, book, entries[-1])
        self.backups.finish_publication(backup, {backup.backup_id})
        for captured in pending.read():
            pending.forget(captured)
        return backup

    def _prune_external_backups(self, destination, destination_id, kit_digest, book, anchor) -> None:
        limit = self.backups.retention_limit
        if limit <= 0:
            return
        for _ in range(MAX_ROTATION_DELETIONS):
            entries = book.read()
            ordinary = [item for item in entries if (destination / item["name"]).is_file()]
            if len(ordinary) <= limit:
                break
            victim = ordinary[0]
            try:
                if (victim == anchor or anchor not in entries or not self._archive_matches(destination, anchor)
                        or file_digest(destination / RECOVERY_KIT_NAME) != kit_digest
                        or identity(destination, directory=True) != destination_id):
                    self.last_attempt = "cleanup-paused"
                    break
                if not self._archive_matches(destination, victim):
                    book.forget(victim)
                    self.last_attempt = "cleanup-paused"
                    continue
                unlink_owned(destination / victim["name"], destination_id, tuple(victim["identity"]))
            except OSError:
                self.last_attempt = "cleanup-paused"
                break

    @staticmethod
    def _reconcile_staging(destination: Path, destination_id, book: ProofBook) -> None:
        for item in book.read()[:MAX_ROTATION_DELETIONS]:
            name = item["name"]
            if not re.fullmatch(r"\.sentriface-automatic-[0-9a-f]{32}\.tmp", name):
                continue
            try:
                path = destination / name
                if identity(path) == tuple(item["identity"]) and identity(destination, directory=True) == destination_id:
                    unlink_owned(path, destination_id, tuple(item["identity"]))
            except OSError:
                continue

    def _read_settings(self) -> dict[str, object]:
        try:
            payload = json.loads(self.settings_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("destination"), str) or not payload["destination"]:
                raise RecoveryError("Source recovery settings are invalid")
            return payload
        except FileNotFoundError:
            return {}
        except (OSError, json.JSONDecodeError):
            raise RecoveryError("Recovery settings could not be read safely") from None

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
            sync_directory(self.data_dir)
        finally:
            temporary.unlink(missing_ok=True)


def recover_master_key(kit_path: Path, recovery_code: str) -> bytes:
    try:
        with kit_path.open("rb") as source:
            encoded = source.read(16_385)
        if len(encoded) > 16_384:
            raise ValueError("Recovery kit is too large")
        payload = json.loads(encoded)
        salt = _unb64(payload["salt"])
        nonce = _unb64(payload["nonce"])
        wrapped = _unb64(payload["wrapped_master_key"])
        key = AESGCM(_derive_recovery_key(recovery_code, salt)).decrypt(nonce, wrapped, b"sentriface-recovery-kit-v1")
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError, InvalidTag) as exc:
        raise RecoveryError("Recovery code is incorrect or the recovery kit is damaged") from exc
    if len(key) != 32:
        raise RecoveryError("Recovery kit contains an invalid storage key")
    return key


def _write_recovery_kit(path: Path, master_key: bytes, recovery_code: str) -> None:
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
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8") as output:
            json.dump(payload, output, indent=2, sort_keys=True)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        publish_new_file(temporary, path)
        sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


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
