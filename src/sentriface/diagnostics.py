"""Issue #122 B2: bounded, read-only diagnostic export.

The export organizes facts from the existing read-only authorities (integrity checker, World read
model, backup and recovery status, model status, operation journal, authentication audit and the
encrypted application log) into an offline ZIP:

    START-HERE.html / START-HERE.txt   readable report, newest activity first
    index.json                          collectors, statuses, files and coverage
    subsystems/NN-name.json             one file per collector
    logs/events-newest-first.jsonl      sanitized log records, newest first
    manifest.json, SHA256SUMS.txt       sizes and checksums of every file

Every collector is bounded by rows, bytes and time before anything is compressed, and the total
of all budgets is far below the archive limit, so the final file is always smaller than
100,000,000 bytes. A failing collector is reported as FAILED and the rest of the package is kept.
Nothing is repaired, rebuilt, restored or written to the library. Photos, face crops, embeddings,
database copies, personal names, free-text notes, secrets, keys, recovery codes, entitlement
secrets, full paths and raw exception text are excluded; identifiers become per-export references.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import io
import json
import os
import platform
import re
import secrets
import shutil
import sqlite3
import struct
import sys
import threading
import time
import zipfile
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

MAX_ARCHIVE_BYTES = 100_000_000
RESERVED_BYTES = 4_000_000  # START-HERE, index, manifest and checksums
LOG_MAGIC = b"SENTRIFACE-ENCRYPTED-LOG\n"

PASSED, FAILED, NOT_RUN, UNAVAILABLE, PARTIAL = "PASSED", "FAILED", "NOT_RUN", "UNAVAILABLE", "PARTIAL"
STATUS_ORDER = {FAILED: 0, PARTIAL: 1, UNAVAILABLE: 2, NOT_RUN: 3, PASSED: 4}


def _is_packaged() -> bool:
    """True in a frozen or Nuitka-compiled build (Nuitka sets ``__compiled__``, not ``sys.frozen``)."""
    return bool(getattr(sys, "frozen", False)) or "__compiled__" in globals()


@dataclass(frozen=True)
class Budget:
    bytes: int
    rows: int
    seconds: float


# Uncompressed limits. Their sum (about 62 MB) plus the reserve stays well below the archive limit
# even if nothing compresses.
DEFAULT_BUDGETS: dict[str, Budget] = {
    "environment": Budget(200_000, 1_000, 5),
    "database": Budget(4_000_000, 2_000, 120),
    "storage": Budget(2_000_000, 2_000, 30),
    "journal": Budget(8_000_000, 20_000, 30),
    "history-world": Budget(1_000_000, 1_000, 30),
    "models": Budget(1_000_000, 1_000, 10),
    "backups-recovery": Budget(2_000_000, 2_000, 60),
    "security": Budget(3_000_000, 20_000, 20),
    "performance": Budget(200_000, 1_000, 30),
    "logs": Budget(40_000_000, 200_000, 60),
}

_ID_KEY = re.compile(r"(?:^|_)(?:id|ids)$")
_SAFE_TEXT = re.compile(r"^[A-Za-z0-9_.:+\-]{0,80}$")
_SAFE_PHRASE = re.compile(r"^[A-Za-z0-9 _.:+,()\-]{0,120}$")
_PATHLIKE = re.compile(r"[\\/]|^[A-Za-z]:")
_SAFE_KEYS = {
    "event", "timestamp", "level", "code", "status", "outcome", "action", "kind", "mode",
    "collection", "decision", "phase", "usage_basis", "recoverability", "automatic_backup_status",
    "reason", "retry", "source", "endpoint", "client_side", "committed", "repeated", "idempotent",
    "integrity_status", "complete", "verified", "restorable", "portable", "format_version",
    "database_version", "app_version", "count", "size", "size_bytes", "number", "file_count",
    "missing_file_count", "rejected_count", "accepted_count", "port",
    "attempt", "elapsed_seconds", "duration_ms", "severity", "invariant_id", "operation_type",
}


_RECOGNITION_EVENTS = {
    "model-setup-required": "Recognition setup needed",
    "model-setup-refused": "Recognition setup stopped",
    "model-file-selected": "Recognition file chosen",
    "model-bundle-prepared": "Recognition files prepared",
    "models-activated": "Recognition files activated",
    "model-runtime-operation": "Recognition file change",
    "library-model-lineage-bound": "Original files verified",
    "bundled-research-model-provisioning-failed": "Research setup failed",
}
_RECOGNITION_DETAIL = re.compile(
    r"model|bundle|detector|recognizer|embedding|calibrat|threshold|onnx|inference|"
    r"scrfd|arcface|insightface|protobuf|runtime|executionprovider|[a-f0-9]{64}", re.I,
)


def support_event_name(value: object) -> str:
    name = str(value or "")
    if name in _RECOGNITION_EVENTS:
        return _RECOGNITION_EVENTS[name]
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,79}", name) or _RECOGNITION_DETAIL.search(name):
        return "Other activity"
    return name


def _recognition_record(data: dict[str, Any]) -> dict[str, Any]:
    # Keep support context without copying arbitrary error text, endpoints or file identities.
    return {"timestamp": data.get("timestamp"), "event": support_event_name(data.get("event"))}


class Redactor:
    """Per-export references and conservative value filtering."""

    def __init__(self) -> None:
        self._salt = secrets.token_bytes(32)
        self.omitted_fields = 0

    def ref(self, kind: str, value: object) -> str | None:
        if value in (None, ""):
            return None
        digest = hmac.new(self._salt, f"{kind}:{value}".encode("utf-8", "replace"), hashlib.sha256).hexdigest()
        return f"{kind}-{digest[:12]}"

    def safe_text(self, value: object, *, phrase: bool = False) -> str | None:
        text = str(value)
        if _RECOGNITION_DETAIL.search(text):
            return None
        if _PATHLIKE.search(text) and not text.startswith("/api/"):
            return None
        pattern = _SAFE_PHRASE if phrase else _SAFE_TEXT
        if text.startswith("/api/") and len(text) <= 120 and ".." not in text:
            return text
        return text if pattern.match(text) else None

    def value(self, key: str, value: object) -> object:
        if isinstance(value, bool) or value is None:
            return value
        if isinstance(value, (int, float)):
            return value
        if isinstance(value, str):
            return self.safe_text(value, phrase=key in {"reason", "outcome"})
        return None

    def record(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep allow-listed enum/number fields; map identifiers to references; drop the rest."""
        name = str(data.get("event") or "")
        if name in _RECOGNITION_EVENTS or _RECOGNITION_DETAIL.search(name) or str(data.get("endpoint")).startswith("/api/models/"):
            return _recognition_record(data)
        result: dict[str, Any] = {}
        for key, value in data.items():
            key = str(key)
            if _RECOGNITION_DETAIL.search(key):
                self.omitted_fields += 1
            elif key == "event":
                result[key] = support_event_name(value)
            elif _ID_KEY.search(key) and not isinstance(value, (dict, list, tuple)):
                result[key.removesuffix("_id") + "_ref" if key.endswith("_id") else key] = self.ref(key.removesuffix("_id"), value)
            elif key in _SAFE_KEYS or key.endswith(("_count", "_bytes", "_seconds", "_ms")):
                cleaned = self.value(key, value)
                if cleaned is not None or value is None:
                    result[key] = cleaned
                else:
                    self.omitted_fields += 1
            else:
                self.omitted_fields += 1
        return result


@dataclass
class CollectorResult:
    name: str
    title: str
    status: str = PASSED
    summary: str = ""
    checks: list[dict[str, Any]] = field(default_factory=list)
    facts: dict[str, Any] = field(default_factory=dict)
    records: list[dict[str, Any]] = field(default_factory=list)
    coverage: dict[str, Any] = field(default_factory=dict)
    omissions: list[str] = field(default_factory=list)
    truncated: bool = False
    elapsed_seconds: float = 0.0

    def check(self, name: str, status: str, detail: str = "", *, kind: str = "check") -> None:
        """kind "check" means the test actually ran; "reading" means a stored setting was read."""
        self.checks.append({"name": name, "status": status, "kind": kind, "detail": detail})

    def payload(self) -> dict[str, Any]:
        return {
            "collector": self.name, "title": self.title, "status": self.status, "summary": self.summary,
            "elapsed_seconds": round(self.elapsed_seconds, 3), "checks": self.checks, "facts": self.facts,
            "coverage": self.coverage, "omissions": self.omissions, "truncated": self.truncated,
            "records_newest_first": self.records,
        }


class _Deadline:
    def __init__(self, seconds: float) -> None:
        self.end = time.monotonic() + seconds

    @property
    def expired(self) -> bool:
        return time.monotonic() >= self.end

    @property
    def remaining(self) -> float:
        return max(0.0, self.end - time.monotonic())


def _count(number: int, noun: str) -> str:
    """A readable count: "1 account", "2 accounts"."""
    return f"{int(number):,} {noun}{'' if int(number) == 1 else 's'}"


def _bounded_records(result: CollectorResult, records: Iterable[dict[str, Any]], budget: Budget, deadline: _Deadline) -> None:
    """Add records until the row, byte or time budget is spent; note any truncation."""
    used = 0
    count = 0
    for record in records:
        if count >= budget.rows:
            result.truncated = True
            result.omissions.append(f"Row limit of {budget.rows:,} reached; older records were not collected.")
            break
        if deadline.expired:
            result.truncated = True
            result.omissions.append(f"Time limit of {budget.seconds:g} seconds reached; older records were not collected.")
            break
        size = len(json.dumps(record, separators=(",", ":"), default=str)) + 1
        if used + size > budget.bytes:
            result.truncated = True
            result.omissions.append(f"Size limit of {budget.bytes:,} bytes reached; older records were not collected.")
            break
        result.records.append(record)
        used += size
        count += 1


def _coverage(records: list[dict[str, Any]], key: str = "timestamp") -> dict[str, Any]:
    stamps = [str(item.get(key)) for item in records if item.get(key)]
    return {"returned": len(records), "newest": stamps[0] if stamps else None, "oldest": stamps[-1] if stamps else None}


def _read_only(db_path: Path, key: bytes | None) -> sqlite3.Connection:
    from sentriface.secure_storage import connect_database

    conn = connect_database(db_path, key, row_factory=True)
    conn.execute("PRAGMA query_only = ON")
    return conn


def _tables(conn: sqlite3.Connection) -> set[str]:
    return {str(row[0]) for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


# --- Collectors ------------------------------------------------------------------------------------


def collect_environment(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    from sentriface import __version__
    from sentriface.storage.sqlite_constants import SCHEMA_VERSION

    config = server.config
    local = datetime.now().astimezone()
    result.facts = {
        "application": {"name": "SentriFace Edge", "version": __version__, "database_schema_version": SCHEMA_VERSION,
                        "packaged": _is_packaged()},
        "system": {"operating_system": platform.system(), "release": redactor.safe_text(platform.release()) or "omitted",
                   "cpu_count": os.cpu_count()},
        "hardware_profile": {"tier": config.hardware_tier,
                             "cpu_count": getattr(server.hardware_profile, "cpu_count", None),
                             "memory_gb": getattr(server.hardware_profile, "memory_gb", None)},
        "timezone": {"name": str(local.tzname()), "utc_offset": local.strftime("%z")},
    }
    try:
        usage = shutil.disk_usage(config.data_dir)
        result.facts["data_volume"] = {"total_bytes": usage.total, "free_bytes": usage.free}
        result.check("Free space on the data volume", PASSED if usage.free > 1_000_000_000 else FAILED,
                     f"{usage.free:,} bytes free")
    except OSError:
        result.check("Free space on the data volume", UNAVAILABLE, "The data volume could not be measured")
    result.summary = f"SentriFace {__version__}, schema v{SCHEMA_VERSION}, {platform.system()}"


def collect_database(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    from sentriface.integrity import ReadOnlyIntegrityChecker
    from sentriface.secure_storage import database_is_encrypted
    from sentriface.storage.sqlite_constants import SCHEMA_VERSION

    config = server.config
    db_path = Path(config.db_path)
    result.facts["database_file_bytes"] = db_path.stat().st_size if db_path.exists() else None
    result.check("Database file is encrypted at rest", PASSED if database_is_encrypted(db_path) else FAILED,
                 "The file header was read; it is not a plain SQLite header" if database_is_encrypted(db_path) else "The file has a plain SQLite header")
    with closing(_read_only(db_path, config.storage_key)) as conn:
        version = int(conn.execute("PRAGMA user_version").fetchone()[0])
        result.facts["schema_version"] = version
        result.check("Schema version matches this application", PASSED if version == SCHEMA_VERSION else FAILED,
                     f"Database v{version}, application v{SCHEMA_VERSION}")
        result.facts["sqlite"] = {key: conn.execute(f"PRAGMA {key}").fetchone()[0] for key in
                                  ("page_size", "page_count", "freelist_count", "journal_mode")}
        tables = _tables(conn)
        counts = {}
        for table in sorted(tables):
            if deadline.expired:
                result.truncated = True
                result.omissions.append("Time limit reached while counting table rows.")
                break
            if _RECOGNITION_DETAIL.search(table):
                continue
            counts[table] = int(conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
        result.facts["table_row_counts"] = counts
        grouped = {}
        for table, column in (("persons", "lifecycle_status"), ("observations", "status"), ("photo_reviews", "status"),
                              ("embeddings", "recognition_state")):
            if table in tables:
                label = "saved_faces" if table == "embeddings" else table
                grouped[f"{label}.{column}"] = {str(row[0]): int(row[1]) for row in conn.execute(
                    f'SELECT {column}, COUNT(*) FROM "{table}" GROUP BY {column} ORDER BY {column}')}
        result.facts["state_counts"] = grouped
    report_holder: dict[str, Any] = {}
    abandoned = threading.Event()

    class BoundedChecker(ReadOnlyIntegrityChecker):
        # The time budget bounds the work as well as the wait: once the export stops waiting, SQLite
        # interrupts the checker's remaining statements, so it releases its connection promptly.
        def _connect_read_only(self):
            conn = super()._connect_read_only()
            conn.set_progress_handler(lambda: 1 if abandoned.is_set() else 0, 10_000)
            return conn

    def run_checker() -> None:
        try:
            report_holder["report"] = BoundedChecker(
                db_path, database_key=config.storage_key, max_findings=max(1, min(budget.rows, 2_000)),
            ).run()
        except Exception:
            report_holder["error"] = True

    worker = threading.Thread(target=run_checker, name="diagnostic-integrity", daemon=True)
    worker.start()
    worker.join(deadline.remaining)
    if worker.is_alive():
        abandoned.set()  # any report after this point is discarded, never shown as a result
    report = report_holder.get("report")
    if abandoned.is_set():
        result.check("Read-only integrity check (P11)", NOT_RUN,
                     f"Did not finish within {budget.seconds:g} seconds; no result is claimed")
        result.status = PARTIAL
    elif report is None:
        result.check("Read-only integrity check (P11)", FAILED, "The check stopped. Try exporting again.")
        result.status = PARTIAL
    else:
        result.facts["integrity"] = {
            "status": report.status, "checks_run": list(report.checks_run), "counts_by_severity": report.counts_by_severity,
            "findings_truncated": report.findings_truncated, "started_at": report.started_at, "completed_at": report.completed_at,
        }
        result.check("Read-only integrity check (P11)", PASSED if not report.findings else FAILED,
                     f"{len(report.checks_run)} checks ran; {len(report.findings)} findings"
                     + (" (more exist; only the first are listed)" if report.findings_truncated else ""))
        if report.findings_truncated:
            result.truncated = True
            result.omissions.append(f"The integrity check stopped listing findings at {len(report.findings):,}; "
                                    "the severity counts cover only the listed findings.")
        findings = [{
            "invariant_id": item.invariant_id, "domain": item.domain, "severity": str(getattr(item.severity, "value", item.severity)),
            "message": redactor.safe_text(item.message, phrase=True) or "Message omitted",
            "entities": [{"type": kind, "ref": redactor.ref(kind, value)}
                         for kind, value in item.entity_ids if not _RECOGNITION_DETAIL.search(kind)][:20],
            "evidence_keys": sorted({str(key) for key, _ in item.evidence if not _RECOGNITION_DETAIL.search(str(key))})[:20],
        } for item in report.findings]
        _bounded_records(result, findings, budget, deadline)
    result.summary = f"Schema v{result.facts.get('schema_version')}; integrity {result.facts.get('integrity', {}).get('status', 'not completed')}"


def collect_storage(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    from sentriface.secure_files import MAGIC as ENCRYPTED_FILE_MAGIC

    config = server.config
    result.facts["managed_files_encrypted"] = bool(config.storage_key)
    result.check("Managed files use the library key", PASSED if config.storage_key else FAILED,
                 "Read from the running configuration", kind="reading")
    with closing(_read_only(Path(config.db_path), config.storage_key)) as conn:
        total = int(conn.execute("SELECT COUNT(*) FROM observation_media").fetchone()[0]) if "observation_media" in _tables(conn) else 0
        rows = conn.execute(
            "SELECT media_id, media_path, created_at FROM observation_media ORDER BY created_at DESC, media_id LIMIT ?",
            (budget.rows,),
        ).fetchall() if total else []
    checked = missing = unencrypted = 0
    for row in rows:
        if deadline.expired:
            result.truncated = True
            result.omissions.append("Time limit reached while sampling Event media files.")
            break
        checked += 1
        path = Path(str(row["media_path"]))
        try:
            with path.open("rb") as source:
                header = source.read(len(ENCRYPTED_FILE_MAGIC))
            if header != ENCRYPTED_FILE_MAGIC:
                unencrypted += 1
        except OSError:
            missing += 1
            result.records.append({"timestamp": row["created_at"], "media_ref": redactor.ref("media", row["media_id"]), "problem": "missing or unreadable"})
    result.facts["event_media"] = {"total": total, "sampled_newest": checked, "missing_or_unreadable": missing, "not_encrypted": unencrypted}
    if total == 0:
        result.check("Event media files are present and encrypted", NOT_RUN, "No Event media is recorded")
    else:
        status = PASSED if not missing and not unencrypted else FAILED
        if checked < total:
            status = PARTIAL if status == PASSED else status
        result.check("Event media files are present and encrypted", status,
                     f"Newest {checked:,} of {total:,} checked; {missing:,} missing, {unencrypted:,} not in the encrypted format")
        if checked < total:
            result.omissions.append(f"{total - checked:,} older media files were not checked.")
    for label, path in (("backups", getattr(config, "backup_dir", None)), ("models", Path(config.detector_model).parent)):
        if path and Path(path).exists():
            size = files = 0
            for entry in Path(path).rglob("*"):
                if deadline.expired or files >= 100_000:
                    result.omissions.append(f"The {label} folder size is a lower bound.")
                    break
                if entry.is_file():
                    files += 1
                    size += entry.stat().st_size
            result.facts[f"{label}_folder"] = {"files": files, "bytes": size}
    result.summary = f"{_count(total, 'Event media file')}; {checked:,} checked"


def collect_journal(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    config = server.config
    with closing(_read_only(Path(config.db_path), config.storage_key)) as conn:
        status_counts = {str(row[0]): int(row[1]) for row in conn.execute(
            "SELECT status, COUNT(*) FROM operation_journal GROUP BY status ORDER BY status")}
        result.facts["status_counts"] = status_counts
        unfinished = {k: v for k, v in status_counts.items() if k not in {"COMMITTED"}}
        result.check("Operations ended in a committed state", PASSED if not unfinished else FAILED,
                     ", ".join(f"{v:,} {k}" for k, v in unfinished.items()) or "All recorded operations committed")
        cursor = conn.execute(
            """SELECT operation_id, operation_type, status, source, created_at, completed_at, affected_entities
               FROM operation_journal ORDER BY created_at DESC, operation_id DESC""")

        def rows():
            for row in cursor:
                try:
                    affected = json.loads(row["affected_entities"] or "[]")
                except ValueError:
                    affected = []
                types: dict[str, int] = {}
                for item in affected if isinstance(affected, list) else []:
                    kind = str(item.get("entity_type", "unknown")) if isinstance(item, dict) else "unknown"
                    if _RECOGNITION_DETAIL.search(kind):
                        kind = "recognition"
                    types[kind] = types.get(kind, 0) + 1
                yield {
                    "timestamp": row["created_at"], "completed_at": row["completed_at"],
                    "operation_ref": redactor.ref("operation", row["operation_id"]),
                    "operation_type": redactor.safe_text(row["operation_type"]) or "omitted",
                    "status": row["status"], "source": redactor.safe_text(row["source"] or "") or None,
                    "affected_entity_types": types,
                }

        _bounded_records(result, rows(), budget, deadline)
    result.coverage = _coverage(result.records)
    result.summary = f"{_count(sum(status_counts.values()), 'operation')}; {sum(unfinished.values()):,} not committed"


def collect_history_world(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    from sentriface.models import WorldGraphRequest, WorldReadLimits

    config = server.config
    with closing(_read_only(Path(config.db_path), config.storage_key)) as conn:
        tables = _tables(conn)
        graph = conn.execute("SELECT revision, updated_at FROM graph_state WHERE singleton_id = 1").fetchone() if "graph_state" in tables else None
        result.facts["graph_state"] = {"revision": graph["revision"] if graph else None, "updated_at": graph["updated_at"] if graph else None}
        if "relationship_evidence" in tables:
            result.facts["relationship_evidence"] = {f"{row[0]}:{'active' if row[1] else 'retired'}": int(row[2]) for row in conn.execute(
                "SELECT evidence_type, active, COUNT(*) FROM relationship_evidence GROUP BY evidence_type, active ORDER BY 1, 2")}
        for table, column in (("identity_corrections", "correction_type"), ("merge_operations", "status")):
            if table in tables:
                columns = {row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')}
                if column in columns:
                    result.facts[table] = {str(row[0]): int(row[1]) for row in conn.execute(
                        f'SELECT {column}, COUNT(*) FROM "{table}" GROUP BY {column} ORDER BY 1')}
    started = time.monotonic()
    try:
        read = server.engine.store.get_world_graph_v2_read(
            WorldGraphRequest(limits=WorldReadLimits(people=1, clusters=1, relationships=1, patterns=1, facets=1)),
            cancelled=lambda: deadline.expired,
        )
        elapsed = time.monotonic() - started
        result.facts["world_scope"] = {"graph_revision": read.graph_revision, "scope_totals": dict(read.scope_totals),
                                       "read_seconds": round(elapsed, 3)}
        result.check("World read model answers from the current graph", PASSED, f"World scope read in {elapsed:.2f} seconds")
    except InterruptedError:
        result.check("World read model answers from the current graph", NOT_RUN, f"Stopped at the {budget.seconds:g}-second limit")
        result.status = PARTIAL
    except Exception:
        result.check("World read model answers from the current graph", FAILED, "The read could not finish.")
    result.omissions.append("Graph projection consistency is part of the read-only integrity check in 02-database.")
    result.summary = f"Graph revision {result.facts['graph_state']['revision']}"


def collect_models(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    status = server.model_status(None)
    ready = bool(status.get("ready"))
    demo = status.get("runtime") == "dev"
    result.facts = {
        "ready": ready,
        "demo": demo,
        "rollback_available": status.get("rollback_available"),
        "research_only": (server.model_usage or {}).get("usage_basis") == "noncommercial-research",
    }
    result.check("Face recognition is ready", NOT_RUN if demo else PASSED if ready else FAILED,
                 "Demo mode simulates results" if demo else "Read the current recognition status", kind="reading")
    receipts_dir = Path(server.model_activation.receipts_dir)
    receipts = []
    if receipts_dir.exists():
        files = sorted(receipts_dir.glob("*.json"), key=lambda item: item.stat().st_mtime_ns, reverse=True)[:budget.rows]
        for path in files:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            receipts.append({
                "timestamp": data.get("completed_at") or data.get("created_at"),
                "action": "Return to previous files" if data.get("action") == "ROLLBACK" else "Recognition file change",
                "status": data.get("status") if data.get("status") in ("COMMITTED", "FAILED") else "Unknown",
            })
    refusals = [_recognition_record(item) for item in reversed(list(getattr(server, "events", [])))
                if item.get("event") == "model-setup-refused"]
    records = sorted(receipts + refusals, key=lambda item: str(item.get("timestamp") or ""), reverse=True)
    _bounded_records(result, records, budget, deadline)
    failures = len(refusals) + sum(item["status"] == "FAILED" for item in receipts)
    complete = receipts and all(item["status"] == "COMMITTED" for item in receipts)
    result.check("Recent recognition changes completed", FAILED if failures else PASSED if complete else NOT_RUN,
                 f"{len(receipts):,} activation receipts, {failures:,} failures or refusals", kind="reading")
    result.omissions.append("File names and internal error details are omitted.")
    result.coverage = _coverage(result.records)
    result.summary = "Demo mode" if demo else "Recognition ready" if ready else "Recognition paused"


def collect_backups_recovery(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    backups = server.backups.list_backups()
    records = [{
        "timestamp": item.created_at, "backup_ref": redactor.ref("backup", item.backup_id),
        "reason": redactor.safe_text(item.reason or "") or None, "verified": item.verified, "complete": item.complete,
        "restorable": item.restorable, "integrity_status": item.integrity_status, "database_version": item.database_version,
        "size_bytes": item.size_bytes, "file_count": item.file_count, "missing_file_count": item.missing_file_count,
        "imported": bool(item.imported_from_backup_id),
    } for item in sorted(backups, key=lambda record: record.created_at, reverse=True)]
    _bounded_records(result, records, budget, deadline)
    managed = server.backups.managed_recovery_status()
    result.facts["managed_backups"] = {"total": len(backups), "restorable": sum(1 for item in backups if item.restorable),
                                       "recoverability": managed.get("recoverability"),
                                       "automatic_cleanup_status": managed.get("automatic_cleanup_status")}
    if not backups:
        result.check("A managed backup is proven recoverable", NOT_RUN, "No managed backup exists yet")
    else:
        result.check("A managed backup is proven recoverable", PASSED if managed.get("recoverability") == "usable" else FAILED,
                     f"Recorded proof state: {managed.get('recoverability')}", kind="reading")
    recovery = server.recovery.status()
    result.facts["safety_copy"] = {key: recovery.get(key) for key in (
        "configured", "legacy_configuration", "recovery_code_pending", "destination_available", "destination_shares_data_drive",
        "recovery_kit_present", "external_backup_count", "external_retention_limit", "recoverability",
        "automatic_backup_status", "last_external_backup")}
    if not recovery.get("configured"):
        result.check("Safety Copy is proven recoverable", NOT_RUN, "No Safety Copy drive is set up")
    else:
        result.check("Safety Copy drive is reachable", PASSED if recovery.get("destination_available") else FAILED,
                     "The configured drive was opened and checked")
        result.check("Safety Copy is proven recoverable", PASSED if recovery.get("recoverability") == "usable" else FAILED,
                     f"Proof state: {recovery.get('recoverability')}", kind="reading")
    result.omissions.append("Drive names, folder paths, recovery codes and kits are never included.")
    result.coverage = _coverage(result.records)
    result.summary = f"{_count(len(backups), 'backup')}; managed {managed.get('recoverability')}; Safety Copy {recovery.get('recoverability')}"


def collect_security(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    from sentriface.offline_guard import offline_guard_installed

    config = server.config
    policy = getattr(server, "os_network_policy", None)
    result.facts["offline"] = {"loopback_only": True, "outbound_socket_guard": offline_guard_installed(),
                               "os_network_enforced": bool(policy and policy.enforced),
                               "os_network_mechanism": getattr(policy, "mechanism", "not-verified") if policy else "not-verified"}
    result.check("Outbound network guard is installed in this process", PASSED if offline_guard_installed() else FAILED,
                 "The running process was inspected")
    result.check("Operating-system network policy", PASSED if policy and policy.enforced else NOT_RUN,
                 "Reported by the policy at startup; not re-tested here", kind="reading")
    result.facts["key_protection"] = getattr(server, "key_protection", "operating-system-vault" if config.storage_key else "none")
    with closing(_read_only(Path(config.db_path), config.storage_key)) as conn:
        tables = _tables(conn)
        if "app_users" in tables:
            users = conn.execute("SELECT roles, disabled, failed_attempts, locked_until, must_change_password FROM app_users").fetchall()
            roles: dict[str, int] = {}
            for row in users:
                try:
                    for role in json.loads(row["roles"] or "[]"):
                        roles[str(role)] = roles.get(str(role), 0) + 1
                except ValueError:
                    pass
            now = datetime.now(timezone.utc).isoformat()
            result.facts["accounts"] = {"total": len(users), "by_role": roles,
                                        "disabled": sum(1 for row in users if row["disabled"]),
                                        "with_failed_attempts": sum(1 for row in users if row["failed_attempts"]),
                                        "locked_now": sum(1 for row in users if row["locked_until"] and str(row["locked_until"]) > now),
                                        "must_choose_password": sum(1 for row in users if row["must_change_password"])}
        if "auth_audit" in tables:
            cursor = conn.execute("SELECT actor_user_id, target_user_id, action, created_at FROM auth_audit ORDER BY created_at DESC, audit_id DESC")
            _bounded_records(result, ({"timestamp": row["created_at"], "action": redactor.safe_text(row["action"]) or "omitted",
                                       "actor_ref": redactor.ref("user", row["actor_user_id"]),
                                       "target_ref": redactor.ref("user", row["target_user_id"])} for row in cursor), budget, deadline)
    failures = [item for item in result.records if "fail" in str(item.get("action", "")).lower() or "lock" in str(item.get("action", "")).lower()]
    result.facts["recent_authentication_failures"] = len(failures)
    result.omissions.append("Account names, display names, password hashes, sessions and entitlement secrets are never included.")
    result.coverage = _coverage(result.records)
    result.summary = f"{_count(result.facts.get('accounts', {}).get('total', 0), 'account')}; {_count(len(failures), 'failure or lockout record')}"


def collect_performance(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    facts: dict[str, Any] = {"threads": threading.active_count(), "cpu_count": os.cpu_count()}
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF)
        peak = usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
        facts["peak_resident_bytes"] = peak
        facts["cpu_seconds"] = round(usage.ru_utime + usage.ru_stime, 2)
    except (ImportError, OSError):
        result.check("Process memory and CPU time", UNAVAILABLE, "Not available on this operating system")
    index = getattr(server.engine, "index_status", {}) or {}
    facts["search_slowed"] = bool(index.get("degraded_reason"))
    started = time.monotonic()
    with closing(_read_only(Path(server.config.db_path), server.config.storage_key)) as conn:
        conn.execute("SELECT COUNT(*) FROM persons").fetchone()
    facts["database_query_ms"] = round((time.monotonic() - started) * 1000, 1)
    result.facts = facts
    result.check("Face search is running normally", FAILED if facts["search_slowed"] else PASSED, "Reported by the running engine", kind="reading")
    result.omissions.append("These are single observations at export time, not a benchmark.")
    result.summary = f"{_count(facts['threads'], 'thread')}; database query {facts['database_query_ms']} ms"


_LOG_LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)?) \| (\w+)\s*\| ([\w.<>]+):([\w<>]+):(\d+) - (.*)$", re.DOTALL)


def _decrypt_frames(path: Path, key: bytes, byte_budget: int) -> list[str]:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    cipher = AESGCM(key)
    lines: list[str] = []
    used = 0
    with path.open("rb") as source:
        if source.read(len(LOG_MAGIC)) != LOG_MAGIC:
            raise ValueError("Unexpected log format")
        while used < byte_budget:
            header = source.read(16)
            if len(header) < 16:
                break
            nonce, length = header[:12], struct.unpack(">I", header[12:])[0]
            if length > 2_000_000:
                break
            ciphertext = source.read(length)
            if len(ciphertext) < length:
                break
            text = cipher.decrypt(nonce, ciphertext, LOG_MAGIC).decode("utf-8", "replace")
            lines.append(text)
            used += len(text)
    return lines


def _log_record(text: str, redactor: Redactor, local_tz) -> dict[str, Any]:
    match = _LOG_LINE.match(text.strip())
    if not match:
        return {"timestamp": None, "level": "UNKNOWN", "message": f"Unstructured text omitted ({len(text)} characters)"}
    stamp, level, _, _, _, message = match.groups()
    try:
        when = datetime.fromisoformat(stamp).replace(tzinfo=local_tz).astimezone(timezone.utc).isoformat()
    except ValueError:
        when = None
    record: dict[str, Any] = {"timestamp": when, "level": level}
    message = message.strip()
    if message.startswith("{"):
        try:
            data = json.loads(message)
        except ValueError:
            data = None
        if isinstance(data, dict):
            record.update(redactor.record(data))
            record["timestamp"] = record.get("timestamp") or when
            return record
    record["message"] = "Message omitted"
    return record


def collect_logs(server, result: CollectorResult, budget: Budget, deadline: _Deadline, redactor: Redactor) -> None:
    from sentriface.paths import default_log_dir

    config = server.config
    log_dir = default_log_dir(config.data_dir)
    local_tz = datetime.now().astimezone().tzinfo
    files: list[Path] = []
    if log_dir.exists():
        files = sorted([*log_dir.glob("sentriface*.sflog"), *log_dir.glob("sentriface*.log")],
                       key=lambda item: item.stat().st_mtime_ns, reverse=True)
    records: list[dict[str, Any]] = []
    read_budget = budget.bytes * 2
    skipped = 0
    for path in files:
        if deadline.expired or read_budget <= 0:
            skipped += 1
            continue
        try:
            if path.suffix == ".sflog":
                if not config.storage_key:
                    skipped += 1
                    continue
                lines = _decrypt_frames(path, config.storage_key, read_budget)
            else:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-budget.rows:]
        except Exception:
            result.omissions.append("A log file could not be read and was skipped.")
            result.status = PARTIAL
            continue
        read_budget -= sum(len(line) for line in lines)
        records.extend(_log_record(line, redactor, local_tz) for line in lines)
    if skipped:
        result.truncated = True
        result.omissions.append(f"{skipped} older log files were not read within the limits.")
    source = "persistent encrypted log"
    if not records:
        # Without persistent logs, the running process's recent events are the only log authority.
        source = "recent in-memory events"
        with getattr(server, "events_lock", threading.Lock()):
            events = list(getattr(server, "events", []))
        records = [redactor.record(item) for item in events]
        if not files:
            result.check("Persistent application log is available", UNAVAILABLE, "No log files were found for this library")
    else:
        result.check("Persistent application log is readable", PASSED if result.status != PARTIAL else PARTIAL,
                     f"{len(files)} files found")
    records.sort(key=lambda item: str(item.get("timestamp") or ""), reverse=True)
    _bounded_records(result, records, budget, deadline)
    result.facts = {"source": source, "files_found": len(files), "fields_omitted": redactor.omitted_fields}
    result.coverage = _coverage(result.records)
    result.summary = f"{_count(len(result.records), 'log record')} from the {source}"


COLLECTORS: tuple[tuple[str, str, Callable], ...] = (
    ("environment", "Build and environment", collect_environment),
    ("database", "Database, schema and integrity", collect_database),
    ("storage", "Storage and encrypted media", collect_storage),
    ("journal", "Operation journal", collect_journal),
    ("history-world", "History and World read model", collect_history_world),
    ("models", "Face recognition", collect_models),
    ("backups-recovery", "Backups and Safety Copy", collect_backups_recovery),
    ("security", "Sign-in and security", collect_security),
    ("performance", "Performance and resources", collect_performance),
    ("logs", "Application log", collect_logs),
)


# --- Package ---------------------------------------------------------------------------------------


def _day_group(stamp: str | None, today) -> str:
    if not stamp:
        return "Earlier"
    try:
        day = datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).astimezone().date()
    except ValueError:
        return "Earlier"
    return "Today" if day == today else "Yesterday" if day == today - timedelta(days=1) else "Earlier"


def _timeline(results: list[CollectorResult], limit: int = 400) -> list[dict[str, Any]]:
    items = []
    for result in results:
        if result.name in {"database", "storage", "backups-recovery"}:
            continue
        for record in result.records[:limit]:
            if record.get("timestamp"):
                label = record.get("event") or record.get("operation_type") or record.get("action") or record.get("message") or "record"
                items.append({"timestamp": record["timestamp"], "source": result.title, "what": str(label),
                              "status": record.get("status") or record.get("level") or ""})
    items.sort(key=lambda item: str(item["timestamp"]), reverse=True)
    return items[:limit]


def _start_here_html(meta: dict[str, Any], results: list[CollectorResult], timeline: list[dict[str, Any]]) -> str:
    e = html.escape
    today = datetime.now().astimezone().date()
    rows = "".join(
        f"<tr><td>{e(r.title)}</td><td><span class='s {e(r.status.lower())}'>{e(r.status.replace('_', ' ').title())}</span></td>"
        f"<td>{e(r.summary)}</td><td>{e(f'subsystems/{i:02d}-{r.name}.json')}</td></tr>"
        for i, r in enumerate(results, 1))
    attention = "".join(
        f"<li><b>{e(r.title)}</b>: {e(c['name'])} — {e(c['status'].replace('_', ' ').lower())}. {e(c['detail'])}"
        f"{' (stored setting read, not re-tested)' if c['kind'] == 'reading' else ''}</li>"
        for r in results for c in r.checks if c["status"] in {FAILED, PARTIAL}) or "<li>No failed or partial checks.</li>"
    groups: dict[str, list[str]] = {"Today": [], "Yesterday": [], "Earlier": []}
    for item in timeline:
        groups[_day_group(item["timestamp"], today)].append(
            f"<tr><td>{e(str(item['timestamp']))}</td><td>{e(item['source'])}</td><td>{e(item['what'])}</td><td>{e(str(item['status']))}</td></tr>")
    activity = "".join(
        f"<h3>{e(name)}</h3>" + (f"<table><tr><th>When (UTC)</th><th>Source</th><th>What</th><th>Status</th></tr>{''.join(lines)}</table>" if lines else "<p>No records.</p>")
        for name, lines in groups.items())
    omissions = "".join(f"<li><b>{e(r.title)}</b>: {e(o)}</li>" for r in results for o in r.omissions) or "<li>None.</li>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>SentriFace diagnostic report</title>
<style>body{{font:14px/1.5 system-ui,sans-serif;margin:24px;color:#1c1c1a;max-width:1100px}}table{{border-collapse:collapse;width:100%;margin:8px 0 16px}}
td,th{{border-bottom:1px solid #ddd;padding:4px 8px;text-align:left;vertical-align:top}}.s{{padding:1px 6px;border-radius:8px;font-size:12px;background:#eee}}
.s.passed{{background:#dff3e6}}.s.failed{{background:#fbe1df}}.s.partial,.s.not_run,.s.unavailable{{background:#fdf0d5}}code{{font-size:12px}}</style></head><body>
<h1>SentriFace diagnostic report</h1>
<p>Collected {e(meta['collected_at'])} (UTC); this computer's time zone is {e(meta['timezone']['name'])} (UTC{e(meta['timezone']['utc_offset'])}).
Version {e(meta['version'])}. This file works offline and loads nothing from the internet.</p>
<p>Newest records come first. Statuses mean: <b>Passed</b> a check ran and succeeded; <b>Failed</b> a check ran and found a problem;
<b>Partial</b> only part could be checked; <b>Not run</b> the check was not performed; <b>Unavailable</b> the information does not exist here.
A stored setting that was only read is marked as such and is never reported as a completed check.</p>
<h2>Subsystems</h2><table><tr><th>Area</th><th>Status</th><th>Summary</th><th>File</th></tr>{rows}</table>
<h2>Needs attention</h2><ul>{attention}</ul>
<h2>Recent activity, newest first</h2>{activity}
<h2>Limits, omissions and truncation</h2><ul>{omissions}</ul>
<p>Excluded by design: photos, face crops, saved face data, database copies, personal names, free-text notes, passwords, keys, recovery codes,
entitlement secrets, full paths and raw exception text. Identifiers appear as references (for example <code>person-1a2b…</code>) that are
consistent within this file only.</p></body></html>"""


def _start_here_text(meta: dict[str, Any], results: list[CollectorResult]) -> str:
    lines = [f"SentriFace diagnostic report — collected {meta['collected_at']} UTC (time zone {meta['timezone']['name']}, UTC{meta['timezone']['utc_offset']})",
             f"Version {meta['version']}. Open START-HERE.html for the full report. Newest records come first.", ""]
    for index, result in enumerate(results, 1):
        lines.append(f"{index:02d} {result.title}: {result.status} — {result.summary}")
        for check in result.checks:
            lines.append(f"     - {check['name']}: {check['status']}{' (stored setting read)' if check['kind'] == 'reading' else ''}. {check['detail']}")
    return "\n".join(lines) + "\n"


def build_diagnostic_package(server, *, budgets: dict[str, Budget] | None = None, limit: int = MAX_ARCHIVE_BYTES,
                             collectors=COLLECTORS, extra_files: dict[str, bytes] | None = None) -> tuple[bytes, dict[str, Any]]:
    """Return the ZIP bytes and its index. Read-only; every collector is bounded."""
    budgets = {**DEFAULT_BUDGETS, **(budgets or {})}
    redactor = Redactor()
    collected_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    local = datetime.now().astimezone()
    from sentriface import __version__

    results: list[CollectorResult] = []
    for name, title, collect in collectors:
        result = CollectorResult(name=name, title=title)
        budget = budgets[name]
        deadline = _Deadline(budget.seconds)
        started = time.monotonic()
        try:
            collect(server, result, budget, deadline, redactor)
            statuses = {check["status"] for check in result.checks}
            if FAILED in statuses:
                # A failed check always shows on its subsystem, even when the collector itself
                # also reported a partial or not-run result.
                result.status = FAILED
            elif result.status == PASSED:
                if result.truncated or PARTIAL in statuses or NOT_RUN in statuses and len(statuses) > 1:
                    result.status = PARTIAL
                elif statuses and statuses <= {UNAVAILABLE}:
                    result.status = UNAVAILABLE
                elif statuses and statuses <= {NOT_RUN}:
                    result.status = NOT_RUN
        except Exception:
            result.status = FAILED
            result.summary = "This section could not be completed. Check the other sections for results."
            result.check("Collector completed", FAILED, "Collection stopped. Try exporting again.")
        result.elapsed_seconds = time.monotonic() - started
        if not result.coverage and result.records:
            result.coverage = _coverage(result.records)
        results.append(result)

    meta = {"collected_at": collected_at, "version": __version__,
            "timezone": {"name": str(local.tzname()), "utc_offset": local.strftime("%z")}}
    files: dict[str, bytes] = {}
    compact = {"separators": (",", ":"), "default": str}
    for index, result in enumerate(results, 1):
        payload = result.payload()
        if result.name == "logs":
            # Log records are stored once, one per line, in logs/events-newest-first.jsonl.
            payload["records_newest_first"] = []
            payload["records_file"] = "logs/events-newest-first.jsonl"
            payload["record_count"] = len(result.records)
        files[f"subsystems/{index:02d}-{result.name}.json"] = json.dumps(payload, **compact).encode()
    log_result = next(item for item in results if item.name == "logs")
    files["logs/events-newest-first.jsonl"] = "".join(json.dumps(item, **compact) + "\n" for item in log_result.records).encode()
    timeline = _timeline(results)
    files["START-HERE.html"] = _start_here_html(meta, results, timeline).encode()
    files["START-HERE.txt"] = _start_here_text(meta, results).encode()
    index = {
        "format": "sentriface-diagnostics", "format_version": 1, **meta,
        "archive_limit_bytes": limit, "ordering": "newest first within every chronological file",
        "collectors": [{"collector": r.name, "title": r.title, "status": r.status, "summary": r.summary, "truncated": r.truncated,
                        "coverage": r.coverage, "file": f"subsystems/{i:02d}-{r.name}.json",
                        "budget": {"bytes": budgets[r.name].bytes, "rows": budgets[r.name].rows, "seconds": budgets[r.name].seconds}}
                       for i, r in enumerate(results, 1)],
        "excluded": ["photos", "face crops", "saved face data", "database copies", "personal names", "free-text notes", "passwords",
                     "keys", "recovery codes", "entitlement secrets", "full paths", "raw exception text"],
    }
    files["index.json"] = json.dumps(index, indent=1, default=str).encode()
    files["README.txt"] = (b"SentriFace Edge diagnostic package. Open START-HERE.html (or START-HERE.txt) first.\n"
                           b"It contains organized troubleshooting facts and no photos, faces, saved face data, names, notes,\n"
                           b"database contents, secrets, recovery codes or local paths. manifest.json and SHA256SUMS.txt\n"
                           b"list every file with its size and checksum.\n")
    for name, data in (extra_files or {}).items():
        if len(data) > 1_000_000:
            raise ValueError("Extra diagnostic files are limited to 1 MB")
        files[name] = data
    manifest = {"collected_at": collected_at, "archive_limit_bytes": limit,
                "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()} for name, data in sorted(files.items())}}
    files["manifest.json"] = json.dumps(manifest, indent=1).encode()
    files["SHA256SUMS.txt"] = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())).encode()
    # Bounded before compression: even stored uncompressed, the files and ZIP headers fit.
    total = sum(len(data) for data in files.values())
    if total + 128 * len(files) + 4096 >= limit:
        raise RuntimeError("Diagnostic budgets exceed the archive limit")  # budgets guarantee this cannot happen
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in ("START-HERE.html", "START-HERE.txt", "README.txt", "index.json", "manifest.json", "SHA256SUMS.txt",
                     *sorted(name for name in files if name not in {"START-HERE.html", "START-HERE.txt", "README.txt",
                                                                    "index.json", "manifest.json", "SHA256SUMS.txt"})):
            archive.writestr(name, files[name])
    data = output.getvalue()
    if len(data) >= limit:
        raise RuntimeError("Diagnostic archive reached its size limit")
    index["archive_bytes"] = len(data)
    return data, index
