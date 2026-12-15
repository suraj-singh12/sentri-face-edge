"""Issue #122 B2: measure the real diagnostic package on a large synthetic library.

Builds a disposable library with far more history than the export may carry (about 70 MB of
encrypted application log, tens of thousands of journal and sign-in audit rows), exports the
diagnostic package with the default budgets, and records its real size, coverage, ordering,
truncation and redaction results.

    python scripts/b2_diagnostics_measure.py --out qa-evidence/issue-122-followup/b2
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import struct
import sys
import tempfile
import time
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import conftest  # noqa: E402,F401  in-memory OS keyring for the disposable library
from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: E402

from sentriface.api_server import create_server  # noqa: E402
from sentriface.diagnostics import LOG_MAGIC, MAX_ARCHIVE_BYTES, build_diagnostic_package  # noqa: E402
from sentriface.paths import default_log_dir  # noqa: E402

SECRET_NAMES = ["Zelda Quartermaine", "Orrin Vasquez-Hale", "Mirela Stoyanova"]


def write_log_file(path: Path, key: bytes, start: datetime, count: int, step: timedelta) -> None:
    cipher = AESGCM(key)
    with path.open("wb") as output:
        output.write(LOG_MAGIC)
        for number in range(count):
            when = start - step * number
            if number % 97 == 0:
                message = f"ValueError: Another unknown person is already called “{SECRET_NAMES[number % 3]}”."
            else:
                message = json.dumps({"event": "queue-progress", "timestamp": when.astimezone(timezone.utc).isoformat(),
                                      "job_id": str(uuid.uuid4()), "count": number, "username": "private-owner",
                                      "name": SECRET_NAMES[number % 3]})
            line = f"{when.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]} | INFO     | sentriface.api_server:log_event:765 - {message}"
            nonce = os.urandom(12)
            ciphertext = cipher.encrypt(nonce, line.encode(), LOG_MAGIC)
            output.write(nonce + struct.pack(">I", len(ciphertext)) + ciphertext)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--log-files", type=int, default=7)
    parser.add_argument("--log-records-per-file", type=int, default=45_000)
    parser.add_argument("--journal-rows", type=int, default=30_000)
    parser.add_argument("--audit-rows", type=int, default=25_000)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sf-b2-") as temp:
        root = Path(temp)
        server = create_server(port=0, data_dir=root / "data", runtime="dev")
        try:
            store = server.engine.store
            for name in SECRET_NAMES:
                store.create_identified_person(name, {"rank": "Courier", "country": "India", "importance": "Regular"},
                                               str(uuid.uuid4()), actor={"type": "fixture"})
            now = datetime.now().astimezone()
            with store._connect() as conn:
                conn.executemany(
                    "INSERT INTO operation_journal(operation_id, operation_type, status, actor_user_id, actor, source, context, "
                    "affected_entities, details, created_at, completed_at) VALUES (?, ?, ?, NULL, '{}', '/api/fixture', '{}', ?, '{}', ?, ?)",
                    [(str(uuid.uuid4()), "fixture.operation", "FAILED" if number % 500 == 0 else "COMMITTED",
                      json.dumps([{"entity_type": "person", "entity_id": str(uuid.uuid4())}]),
                      (now - timedelta(minutes=number)).astimezone(timezone.utc).isoformat(),
                      (now - timedelta(minutes=number)).astimezone(timezone.utc).isoformat())
                     for number in range(args.journal_rows)])
                conn.executemany(
                    "INSERT INTO auth_audit(audit_id, actor_user_id, target_user_id, action, details, created_at) VALUES (?, NULL, NULL, ?, ?, ?)",
                    [(str(uuid.uuid4()), "login-failed" if number % 3 == 0 else "login",
                      json.dumps({"username": "private-owner"}), (now - timedelta(minutes=number)).astimezone(timezone.utc).isoformat())
                     for number in range(args.audit_rows)])
            log_dir = default_log_dir(server.config.data_dir)
            log_dir.mkdir(parents=True, exist_ok=True)
            started = time.monotonic()
            per_file = timedelta(days=2)
            for index in range(args.log_files):
                name = "sentriface.sflog" if index == 0 else f"sentriface-{1_700_000_000 + index}-{index:08x}.sflog"
                path = log_dir / name
                write_log_file(path, server.config.storage_key, now - per_file * index, args.log_records_per_file,
                               per_file / args.log_records_per_file)
                stamp = time.time() - index * 3600
                os.utime(path, (stamp, stamp))
            log_bytes = sum(item.stat().st_size for item in log_dir.iterdir())
            fixture_seconds = time.monotonic() - started
            started = time.monotonic()
            data, index = build_diagnostic_package(server)
            export_seconds = time.monotonic() - started
            (args.out / "sentriface-diagnostics-synthetic.zip").write_bytes(data)
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                uncompressed = sum(item.file_size for item in archive.infolist())
                text = "\n".join(archive.read(name).decode("utf-8", "replace") for name in archive.namelist())
                logs = [json.loads(line) for line in archive.read("logs/events-newest-first.jsonl").decode().splitlines()]
                stamps = [item["timestamp"] for item in logs if item.get("timestamp")]
                manifest = json.loads(archive.read("manifest.json"))
                checksums_ok = all(hashlib.sha256(archive.read(name)).hexdigest() == entry["sha256"]
                                   for name, entry in manifest["files"].items())
            result = {
                "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "fixture": {"log_files": args.log_files, "log_records": args.log_files * args.log_records_per_file,
                            "encrypted_log_bytes": log_bytes, "journal_rows": args.journal_rows, "audit_rows": args.audit_rows,
                            "build_seconds": round(fixture_seconds, 1)},
                "archive_bytes": len(data), "archive_limit_bytes": MAX_ARCHIVE_BYTES, "strictly_below_limit": len(data) < MAX_ARCHIVE_BYTES,
                "uncompressed_bytes": uncompressed, "export_seconds": round(export_seconds, 1),
                "log_records_exported": len(logs), "log_range": {"newest": stamps[0] if stamps else None, "oldest": stamps[-1] if stamps else None},
                "log_newest_first": stamps == sorted(stamps, reverse=True), "checksums_verified": checksums_ok,
                "secret_names_present": [name for name in SECRET_NAMES if name in text],
                "account_name_present": "private-owner" in text, "data_dir_present": str(server.config.data_dir) in text,
                "collectors": index["collectors"],
            }
        finally:
            server.server_close()
    (args.out / "b2-measurement.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({key: value for key, value in result.items() if key != "collectors"}, indent=2))
    return 0 if result["strictly_below_limit"] and not result["secret_names_present"] and result["log_newest_first"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
