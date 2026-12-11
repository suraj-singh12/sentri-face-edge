from __future__ import annotations

import os
import secrets
import socket
import sqlite3
import tempfile
import threading
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from sentriface.backup_service import BackupService
from sentriface.offline_guard import OfflineViolationError, install_offline_guard, require_local_path
from sentriface.recovery import RECOVERY_KIT_NAME, RecoveryError, RecoveryService, recover_master_key
from sentriface.secure_files import ProtectedFileError, read_protected_bytes, write_protected_bytes
from sentriface import secure_storage
from sentriface.secure_storage import connect_database, ensure_encrypted_database
from sentriface.storage.sqlite_store import SCHEMA_VERSION, SQLiteIdentityStore


class V1SecurityTest(unittest.TestCase):
    def test_managed_file_is_authenticated_and_not_plaintext(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "face.jpg"
            key = secrets.token_bytes(32)
            plaintext = b"private-face-bytes" * 100
            write_protected_bytes(path, plaintext, key)
            self.assertNotIn(b"private-face-bytes", path.read_bytes())
            self.assertEqual(read_protected_bytes(path, key), plaintext)
            damaged = bytearray(path.read_bytes())
            damaged[-1] ^= 1
            path.write_bytes(damaged)
            with self.assertRaises(ProtectedFileError):
                read_protected_bytes(path, key)

    def test_sqlcipher_database_blocks_standard_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sentriface.db"
            key = secrets.token_bytes(32)
            store = SQLiteIdentityStore(path, database_key=key)
            store.initialize()
            self.assertEqual(store._schema_version(), SCHEMA_VERSION)
            with closing(sqlite3.connect(path)) as connection:
                with self.assertRaises(sqlite3.DatabaseError):
                    connection.execute("SELECT * FROM persons").fetchone()

    def test_plaintext_database_migrates_without_data_loss(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "legacy.db"
            with closing(sqlite3.connect(path)) as connection, connection:
                connection.execute("CREATE TABLE values_table(value INTEGER)")
                connection.execute("INSERT INTO values_table VALUES (7)")
            key = secrets.token_bytes(32)
            self.assertTrue(ensure_encrypted_database(path, key))
            with closing(connect_database(path, key)) as connection:
                self.assertEqual(connection.execute("SELECT value FROM values_table").fetchone()[0], 7)

    def test_sqlcipher_connections_are_serialized_per_database(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sentriface.db"
            key = secrets.token_bytes(32)
            first = connect_database(path, key)
            first.execute("CREATE TABLE test_value(value INTEGER)")
            first.commit()
            opened = threading.Event()

            def open_second_connection() -> None:
                with closing(connect_database(path, key)):
                    opened.set()

            worker = threading.Thread(target=open_second_connection)
            worker.start()
            time.sleep(0.05)
            self.assertFalse(opened.is_set())
            first.close()
            worker.join(timeout=2)
            self.assertTrue(opened.is_set())
            self.assertEqual(secure_storage._DATABASE_LOCKS, {})

    def test_recovery_code_unlocks_external_kit_and_automatic_backup(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data_dir = root / "data"
            destination = root / "external"
            master_key = secrets.token_bytes(32)
            SQLiteIdentityStore(data_dir / "sentriface.db", database_key=master_key).initialize()
            backups = BackupService(
                data_dir / "sentriface.db",
                data_dir / "backups",
                data_dir=data_dir,
                database_key=master_key,
            )
            stored = {}
            with patch("sentriface.recovery._store_recovery_code", lambda _path, code: stored.update(code=code)), patch(
                "sentriface.recovery._load_recovery_code", lambda _path: stored.get("code")
            ):
                recovery = RecoveryService(data_dir, master_key, backups)
                configured = recovery.configure(destination)
                self.assertTrue(configured["destination_shares_data_drive"])
                backup = recovery.automatic_backup_if_due()
                self.assertIsNotNone(backup)
                self.assertEqual(
                    recover_master_key(destination / RECOVERY_KIT_NAME, configured["recovery_code"]),
                    master_key,
                )
                first = next(destination.glob("*.sfbackup.enc"))
                foreign = {destination / f"old-{index}.sfbackup.enc" for index in range(12)}
                for path in foreign:
                    path.write_bytes(b"old")
                backups.retention_limit = 1
                with patch("sentriface.recovery.time.time", return_value=4_000_000_000):
                    self.assertIsNotNone(recovery.automatic_backup_if_due())
                remaining = set(destination.glob("*.sfbackup.enc"))
                self.assertNotIn(first, remaining)
                self.assertEqual(len(remaining - foreign), 1)
                self.assertTrue(all(path.read_bytes() == b"old" for path in foreign))

    def test_recovery_rejects_network_share_before_access(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            backups = Mock()
            service = RecoveryService(root / "data", secrets.token_bytes(32), backups)
            # Run from an ordinary directory: on POSIX a UNC string is otherwise a cwd-relative
            # name, and the refusal must not depend on where the process happens to run.
            previous = Path.cwd()
            os.chdir(root)
            try:
                for share in (r"\\server\share", "//server/share", "relative-share", "drive/../share"):
                    with self.assertRaises(RecoveryError, msg=share):
                        service.configure(Path(share))
            finally:
                os.chdir(previous)
            # Refused before any lock, kit, settings or destination access.
            self.assertEqual(backups.method_calls, [])
            self.assertEqual(sorted(path.name for path in root.iterdir()), [])
            self.assertFalse(service.settings_path.exists())

    def test_offline_guard_rejects_non_loopback_destinations(self) -> None:
        install_offline_guard()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
            with self.assertRaises(OfflineViolationError):
                connection.connect(("8.8.8.8", 443))
        with self.assertRaises(OfflineViolationError):
            socket.getaddrinfo("example.com", 443)
        with self.assertRaises(OfflineViolationError):
            socket.gethostbyname("example.com")
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            with self.assertRaises(OfflineViolationError):
                listener.bind(("0.0.0.0", 0))
        with self.assertRaises(OfflineViolationError):
            require_local_path(Path(r"\\server\share"))
        self.assertTrue(socket.getaddrinfo("127.0.0.1", 80))


if __name__ == "__main__":
    unittest.main()
