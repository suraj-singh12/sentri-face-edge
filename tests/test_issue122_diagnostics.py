"""Issue #122 B2: bounded, read-only, redacted diagnostic package measured on real output."""
from __future__ import annotations

import hashlib
import io
import json
import re
import uuid
import zipfile
from datetime import datetime, timedelta

import pytest

from sentriface import diagnostics
from sentriface.api_server import _support_package_bytes, create_server
from sentriface.diagnostics import MAX_ARCHIVE_BYTES, Budget, build_diagnostic_package
from sentriface.graph_service import GlobalIdentityGraphService
from sentriface.logging_config import EncryptedLogSink
from sentriface.paths import default_log_dir

SECRET_NAME = "Zelda Quartermaine"
SECRET_NOTE = "met the courier behind warehouse nine"
USERNAME = "private-owner-account"
PASSWORD = "correct horse battery staple"


def _log_line(when: datetime, payload: dict | str) -> str:
    message = json.dumps(payload) if isinstance(payload, dict) else payload
    return f"{when.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]} | INFO     | sentriface.api_server:log_event:765 - {message}"


@pytest.fixture
def server(tmp_path):
    app = create_server(port=0, data_dir=tmp_path / "data", runtime="dev")
    app.auth.signup_initial(USERNAME, "Private Display", PASSWORD)
    store = app.engine.store
    person = store.create_identified_person(SECRET_NAME, {"rank": "Courier", "country": "India", "importance": "Regular"},
                                            str(uuid.uuid4()), actor={"type": "test"})
    other = store.create_person("Yusuf Brightwater")
    GlobalIdentityGraphService(store).create_note(person.person_id, SECRET_NOTE, "b2-note", mentioned_person_ids=[other.person_id])
    sink = EncryptedLogSink(default_log_dir(app.config.data_dir) / "sentriface.sflog", app.config.storage_key)
    now = datetime.now()
    for when, payload in (
        (now - timedelta(days=9), {"event": "person-created", "timestamp": (now - timedelta(days=9)).astimezone().isoformat(), "person_id": person.person_id, "name": SECRET_NAME}),
        (now - timedelta(days=1), {"event": "model-setup-refused", "timestamp": (now - timedelta(days=1)).astimezone().isoformat(), "code": "model_file_unusable",
                                   "detail": f"InvalidProtobuf: Load model from {app.config.data_dir}/models/x.onnx failed"}),
        (now - timedelta(days=1, minutes=5), f"ValueError: Another unknown person is already called “{SECRET_NAME}”."),
        (now, {"event": "initial-admin-created", "timestamp": now.astimezone().isoformat(), "username": USERNAME}),
        (now, {"event": "<script>alert(1)</script>", "timestamp": now.astimezone().isoformat()}),
    ):
        sink.write(_log_line(when, payload))
    yield app
    app.server_close()


def _open(data: bytes) -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BytesIO(data))


def _all_text(archive: zipfile.ZipFile) -> str:
    return "\n".join(archive.read(name).decode("utf-8", "replace") for name in archive.namelist())


def test_package_is_organized_redacted_ordered_and_checksummed(server):
    revision = server.engine.store.get_graph_revision()
    data, index = build_diagnostic_package(server)
    assert len(data) < MAX_ARCHIVE_BYTES and index["archive_bytes"] == len(data)
    with _open(data) as archive:
        names = archive.namelist()
        assert names[:6] == ["START-HERE.html", "START-HERE.txt", "README.txt", "index.json", "manifest.json", "SHA256SUMS.txt"]
        assert {f"subsystems/{i:02d}-{name}.json" for i, (name, _, _) in enumerate(diagnostics.COLLECTORS, 1)} <= set(names)
        text = _all_text(archive)
        for secret in (SECRET_NAME, SECRET_NOTE, "Yusuf Brightwater", USERNAME, "Private Display", PASSWORD,
                       str(server.config.data_dir), "InvalidProtobuf: Load model", "<script>"):
            assert secret not in text, secret
        manifest = json.loads(archive.read("manifest.json"))
        for name, entry in manifest["files"].items():
            content = archive.read(name)
            assert entry == {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
        sums = dict(reversed(line.split("  ", 1)) for line in archive.read("SHA256SUMS.txt").decode().splitlines())
        assert sums["manifest.json"] == hashlib.sha256(archive.read("manifest.json")).hexdigest()
        logs = [json.loads(line) for line in archive.read("logs/events-newest-first.jsonl").decode().splitlines()]
        stamps = [item["timestamp"] for item in logs if item.get("timestamp")]
        assert stamps == sorted(stamps, reverse=True) and len(logs) == 5
        refused = next(item for item in logs if item.get("event") == "Recognition setup stopped")
        assert "code" not in refused and "detail" not in refused
        assert any(item.get("message") == "Message omitted" for item in logs)
        assert any(item.get("person_ref", "").startswith("person-") for item in logs)
        html = archive.read("START-HERE.html").decode()
        assert html.index(">Today<") < html.index(">Yesterday<") < html.index(">Earlier<")
        assert "http://" not in html and "https://" not in html and "<script" not in html
        assert re.search(r"time zone is .+ \(UTC[+-]\d{4}\)", html)
        journal = json.loads(archive.read("subsystems/04-journal.json"))
        assert [r["timestamp"] for r in journal["records_newest_first"]] == sorted((r["timestamp"] for r in journal["records_newest_first"]), reverse=True)
        database = json.loads(archive.read("subsystems/02-database.json"))
        assert {check["name"]: check["status"] for check in database["checks"]}["Read-only integrity check (P11)"] == "PASSED"
        statuses = {item["collector"]: item["status"] for item in json.loads(archive.read("index.json"))["collectors"]}
        assert set(statuses.values()) <= {"PASSED", "FAILED", "NOT_RUN", "UNAVAILABLE", "PARTIAL"}
        security = json.loads(archive.read("subsystems/08-security.json"))
        policy = next(check for check in security["checks"] if check["name"] == "Operating-system network policy")
        assert policy["kind"] == "reading" or policy["status"] == "NOT_RUN"
    # Read-only: the export changes nothing in the library.
    assert server.engine.store.get_graph_revision() == revision


def test_every_collection_is_bounded_and_truncation_is_stated(server):
    sink = EncryptedLogSink(default_log_dir(server.config.data_dir) / "sentriface.sflog", server.config.storage_key)
    now = datetime.now()
    for number in range(3_000):
        sink.write(_log_line(now - timedelta(seconds=number), {"event": "queue-progress", "timestamp": (now - timedelta(seconds=number)).astimezone().isoformat(), "count": number}))
    budgets = {name: Budget(20_000, 50, 30) for name in diagnostics.DEFAULT_BUDGETS}
    data, index = build_diagnostic_package(server, budgets=budgets)
    with _open(data) as archive:
        logs = json.loads(archive.read("subsystems/10-logs.json"))
        kept = [json.loads(line) for line in archive.read("logs/events-newest-first.jsonl").decode().splitlines()]
        assert logs["record_count"] == len(kept) <= 50 and logs["truncated"]
        assert any("limit" in item for item in logs["omissions"])
        # The newest records are the ones kept.
        assert kept[0]["timestamp"] >= kept[-1]["timestamp"] and kept[0]["count"] < 50
        for name in archive.namelist():
            if name.startswith("subsystems/"):
                payload = json.loads(archive.read(name))
                assert len(json.dumps(payload["records_newest_first"])) <= 20_000 + 50 * 2
    entry = next(item for item in index["collectors"] if item["collector"] == "logs")
    assert entry["truncated"] and entry["budget"] == {"bytes": 20_000, "rows": 50, "seconds": 30}


def test_default_budgets_fit_the_limit_with_room_for_the_report():
    assert sum(budget.bytes for budget in diagnostics.DEFAULT_BUDGETS.values()) + diagnostics.RESERVED_BYTES < MAX_ARCHIVE_BYTES * 0.7


def test_a_failing_collector_still_produces_a_useful_partial_package(server, monkeypatch):
    def broken(*_args):
        raise RuntimeError(f"cannot read {server.config.data_dir}/secret.db for {SECRET_NAME}")

    collectors = tuple((name, title, broken if name == "storage" else collect) for name, title, collect in diagnostics.COLLECTORS)
    data, index = build_diagnostic_package(server, collectors=collectors)
    statuses = {item["collector"]: item["status"] for item in index["collectors"]}
    assert statuses["storage"] == "FAILED"
    assert statuses["environment"] == "PASSED" and statuses["journal"] == "PASSED"
    with _open(data) as archive:
        storage = json.loads(archive.read("subsystems/03-storage.json"))
        assert storage["checks"] == [{"name": "Collector completed", "status": "FAILED", "kind": "check", "detail": "Collection stopped. Try exporting again."}]
        text = _all_text(archive)
        assert SECRET_NAME not in text and str(server.config.data_dir) not in text
        assert "Storage and encrypted media" in archive.read("START-HERE.html").decode()


def test_unfinished_integrity_check_is_not_claimed(server, monkeypatch):
    import threading
    from sentriface import integrity

    release = threading.Event()
    monkeypatch.setattr(integrity.ReadOnlyIntegrityChecker, "run", lambda self: release.wait(5))
    budgets = {"database": Budget(1_000_000, 100, 0.2)}
    _, index = build_diagnostic_package(server, budgets=budgets)
    release.set()
    database = next(item for item in index["collectors"] if item["collector"] == "database")
    assert database["status"] == "PARTIAL"


def test_an_abandoned_integrity_check_is_interrupted_and_not_claimed(server, monkeypatch):
    """The time budget bounds the checker's work, not only the export's wait."""
    import threading
    import time

    from sentriface import integrity

    original = integrity.ReadOnlyIntegrityChecker._check_schema
    finished = threading.Event()
    outcome = {}

    def slow_schema(self, conn):
        try:
            started = time.monotonic()
            # A long read-only scan that only SQLite's interrupt can stop early.
            conn.execute("WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 200000000) "
                         "SELECT COUNT(*) FROM n").fetchone()
            outcome["completed"] = True
        except Exception as exc:
            outcome["interrupted"] = type(exc).__name__
        finally:
            outcome["seconds"] = time.monotonic() - started
            finished.set()
        return original(self, conn)

    monkeypatch.setattr(integrity.ReadOnlyIntegrityChecker, "_check_schema", slow_schema)
    _, index = build_diagnostic_package(server, budgets={"database": Budget(1_000_000, 100, 0.5)})
    database = next(item for item in index["collectors"] if item["collector"] == "database")
    assert database["status"] == "PARTIAL"
    assert finished.wait(10), "the abandoned checker kept running"
    assert "interrupted" in outcome and outcome["seconds"] < 10


def test_a_failed_check_sets_its_subsystem_status_even_when_partial(server):
    def partial_with_failure(_server, result, _budget, _deadline, _redactor):
        result.check("Schema version matches this application", "FAILED", "Database v1, application v38")
        result.check("Read-only integrity check (P11)", "NOT_RUN", "Did not finish")
        result.status = "PARTIAL"

    collectors = tuple((name, title, partial_with_failure if name == "database" else collect)
                       for name, title, collect in diagnostics.COLLECTORS)
    _, index = build_diagnostic_package(server, collectors=collectors)
    assert next(item for item in index["collectors"] if item["collector"] == "database")["status"] == "FAILED"


def test_capped_integrity_findings_are_stated_as_truncated(server, monkeypatch):
    import dataclasses

    from sentriface import integrity

    original = integrity.ReadOnlyIntegrityChecker.run

    def capped(self):
        return dataclasses.replace(original(self), findings_truncated=True)

    monkeypatch.setattr(integrity.ReadOnlyIntegrityChecker, "run", capped)
    data, index = build_diagnostic_package(server)
    database = next(item for item in index["collectors"] if item["collector"] == "database")
    assert database["truncated"]
    with _open(data) as archive:
        payload = json.loads(archive.read("subsystems/02-database.json"))
        assert any("stopped listing findings" in item for item in payload["omissions"])
        assert "stopped listing findings" in archive.read("START-HERE.html").decode()


def test_recognition_details_stay_out_of_every_extracted_file(server):
    secret = "DummyVendor-secret-202.onnx"
    event = {"event": "model-setup-refused", "code": secret, "endpoint": f"/api/models/upload?filename={secret}",
             "detail": f"UnexpectedError: /fixture/{secret}", "kind": "detector", "sha256": "b" * 64}
    server.events.append(event)
    server.model_usage = {"licensor": secret, "usage_basis": "noncommercial-research"}
    with _open(_support_package_bytes(server)) as archive:
        for name in archive.namelist():
            text = archive.read(name).decode()
            for term in ("DummyVendor", "/fixture", "onnx", "detector", "recognizer", "embedding", "b" * 64, "UnexpectedError"):
                assert term.lower() not in text.lower(), (name, term)
        report = json.loads(archive.read("diagnostic-report.json"))
        assert report["recognition"]["research_only"]
        assert "Recognition setup stopped" in report["events"]["counts"]
    assert event["code"] == secret


def test_support_package_endpoint_keeps_the_previous_summary(server):
    with _open(_support_package_bytes(server)) as archive:
        assert "diagnostic-report.json" in archive.namelist() and "START-HERE.html" in archive.namelist()
        report = json.loads(archive.read("diagnostic-report.json"))
        assert report["application"]["database_schema_version"] == 38
        manifest = json.loads(archive.read("manifest.json"))
        assert "diagnostic-report.json" in manifest["files"]
