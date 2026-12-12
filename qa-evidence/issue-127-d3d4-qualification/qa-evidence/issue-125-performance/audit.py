"""Bounded local audit of the pinned candidate. Run from the repository root."""
import argparse
import base64
import concurrent.futures
import contextlib
import hashlib
import http.client
import importlib.metadata
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
import zipfile

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / name) for name in ("src", "tests")]
import conftest  # repository's disposable in-memory keyring
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sentriface import api_server as api
from sentriface.auth import AUTH_COOKIE_NAME, RECOVERY_RISK_ACKNOWLEDGEMENT_VERSION
from sentriface.diagnostics import LOG_MAGIC
from sentriface.models import DetectedFace, FaceBox, InitFace, QualityReport, QualityStatus
from sentriface.secure_files import write_protected_bytes
from sentriface.secure_storage import database_is_encrypted, store_master_key
from sentriface.storage.sqlite_helpers import media_content_identity
from sqlcipher3 import dbapi2

CANDIDATE = "cc29518a2e09038d454a91af8946266ee944e98c"
TREE = "66b8973959ad471a7aa47c2cb68ba7c1085c05b0"
STAMP = "2026-08-01T00:00:00+00:00"
PASSWORD = "Disposable audit passphrase 125"
WRAP = "Disposable archive passphrase 125"
LADDER = {
    "empty": (0, 0, 0, 0, 0),
    "small": (40, 80, 100, 80, 4),
    "medium": (250, 500, 100, 80, 16),
    "large": (1000, 2000, 100, 80, 48),
    "stress": (2500, 5000, 100, 80, 96),
}
LIMIT = 20
clock = time.perf_counter


def git(*args):
    return subprocess.check_output(("git", *args), text=True).strip()


def op():
    return str(uuid.uuid4())


def endpoint(path, **query):
    return "/api/" + path + ("?" + urllib.parse.urlencode(query) if query else "")


def png(slot, side):
    import random
    import zlib
    rgb = random.Random(125_038 + slot).randbytes(side * side * 3)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    scanlines = b"".join(b"\x00" + rgb[i:i + side * 3] for i in range(0, len(rgb), side * 3))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(scanlines)) + chunk(b"IEND", b""))


def seed(server, people, events, journal, audit, media=0, log_rows=0):
    store = server.engine.store
    stamp = STAMP
    with store._connect() as conn:
        conn.executemany(
            """INSERT INTO operation_journal(operation_id,operation_type,status,actor,source,context,
               affected_entities,details,created_at,completed_at) VALUES(?, 'audit.fixture','COMMITTED',
               '{}','audit-fixture','{}','[]','{}',?,?)""",
            [(f"J{i:05}", stamp, stamp) for i in range(journal)],
        )
        conn.executemany(
            """INSERT INTO operation_journal_status_history(transition_id,operation_id,from_status,to_status,created_at)
               VALUES(?,?,?,?,?)""",
            [(f"H{i:05}-{phase}", f"J{i:05}", previous, status, stamp)
             for i in range(journal) for phase, previous, status in
             ((0, None, "STARTED"), (1, "STARTED", "COMMITTED"))],
        )
        conn.executemany(
            """INSERT INTO persons(person_id,name,metadata,created_at,enrollment_status,notes,
               lifecycle_status,identity_status,biometric_status) VALUES(?,?,?,?,'enrolled','','ACTIVE','IDENTIFIED','NO_FACE')""",
            [(f"P{i:05}", f"Record {i:05}", json.dumps({"country": ["GB", "US", "IN"][i % 3],
              "importance": "Regular", "rank": f"Class-{i % 8}", "favorite": i % 9 == 0, "tags": [f"T{i % 7}"]}),
              stamp) for i in range(people)],
        )
        conn.executemany(
            """INSERT INTO observations(observation_id,status,observed_at,location,context,source,
               created_operation_id,created_at,updated_at) VALUES(?,'DRAFT',?,?,?,'audit-fixture','J00000',?,?)""",
            [(f"E{i:05}", f"2026-08-{1+i%28:02}T12:00:00+00:00", f"Site-{i % 20:02}",
              json.dumps({"occasion": f"Record {i:05}", "category": ("ordinary", "public")[i % 2]}),
              stamp, stamp) for i in range(events)],
        )
        conn.executemany(
            """INSERT INTO observation_participants(observation_id,person_id,source,operation_id,created_at)
               VALUES(?,?,'audit-fixture','J00000',?)""",
            [(f"E{i:05}", f"P{i % people:05}", stamp) for i in range(events)],
        )
        conn.execute("UPDATE observations SET status='FINALIZED', finalized_at=? WHERE status='DRAFT'", (stamp,))
        conn.executemany(
            """INSERT INTO auth_audit(audit_id,action,details,created_at) VALUES(?,'login','{}',?)""",
            [(f"A{i:05}", stamp) for i in range(audit)],
        )
    if media:
        folder = server.config.data_dir / "faces" / "audit"
        folder.mkdir(parents=True)
        paths = [folder / f"M{i:03}.png" for i in range(media)]
        for i, path in enumerate(paths):
            write_protected_bytes(path, png(i, 512), server.config.storage_key)
        session = store.create_init_session(str(folder))
        store.save_init_session_media(session.session_id, [str(path) for path in paths])
    for i in range(media):
        path = server.config.data_dir / "faces" / "audit" / f"M{i:03}.png"
        media_id = media_content_identity(str(path), server.config.storage_key)
        event = store.create_observation(op(), observed_at=stamp, location="Media site",
            context={"occasion": f"Media {i:03}"}, source="audit-fixture",
            participant_ids=[f"P{i % people:05}"], media=[{"media_id": media_id, "media_path": str(path)}])
        store._finalize_observation_without_graph_evidence(event.observation_id, op())
    if log_rows:
        path = server.config.data_dir / "logs" / "sentriface.sflog"
        path.parent.mkdir(exist_ok=True)
        cipher = AESGCM(server.config.storage_key)
        with path.open("wb") as output:
            output.write(LOG_MAGIC)
            for i in range(log_rows):
                nonce = os.urandom(12)
                line = f"2026-08-01 10:00:00.000 | INFO     | sentriface.api_server:log_event:765 - {{\"event\":\"fixture\",\"count\":{i}}}"
                encrypted = cipher.encrypt(nonce, line.encode(), LOG_MAGIC)
                output.write(nonce + struct.pack(">I", len(encrypted)) + encrypted)


def draft(server, count, *, activate=True):
    store = server.engine.store
    folder = server.config.data_dir / "uploads" / "audit"
    folder.mkdir(exist_ok=True, parents=True)
    paths = []
    for i in range(count):
        path = folder / f"M{i:03}.png"
        if not path.exists():
            write_protected_bytes(path, png(1000 + i, 16), server.config.storage_key)
        paths.append(str(path))
    session = store.create_init_session(str(folder))
    sid = session.session_id
    store.save_init_session_media(sid, paths)
    store.save_init_faces([
        InitFace(f"{sid}-{i:03}", sid, f"group-{i:03}", path,
                 DetectedFace(FaceBox(0, 0, 16, 16, .9), .9), (0.0,) * server.config.embedding_dim,
                 QualityReport(QualityStatus.GOOD, .9)) for i, path in enumerate(paths)
    ])
    ids = [row["media_id"] for row in store.list_init_session_media(sid)]
    if not activate:
        return sid, ids
    review = store.plan_init_session_encounters(sid, [ids])[0]
    store.save_encounter_review_event(review["review_id"], {
        "date": "2026-08-01", "time_precision": "unknown", "event_occasion": "Audit draft",
    })
    return sid, review["review_id"], ids


def stub_candidates(server):
    # Exclude vector matching and regrouping when exercising UI state and its transport.
    # Skip itself uses its real reviewed storage methods and does not call these stubs.
    engine = server.engine
    engine.matches_for_vector = lambda *args, **kwargs: []
    engine.encounter_matches_for_init_group = lambda *args, **kwargs: []
    engine._regroup_pending_init_session = lambda *args, **kwargs: None


def resource():
    values = {}
    for name, filename, keys in (
        ("", "/proc/self/status", {"VmRSS", "VmHWM"}),
        ("", "/proc/self/io", {"read_bytes", "write_bytes", "rchar", "wchar"}),
    ):
        for line in Path(filename).read_text().splitlines():
            key, _, value = line.partition(":")
            if key in keys:
                values[name + key] = int(value.split()[0])
    values["cpu_ms"] = round(time.process_time() * 1000, 3)
    return values


class Recorder:
    def __init__(self, output):
        self.output = output
        self.origin = clock()
        self.lock = threading.Lock()

    def add(self, **values):
        with self.lock, self.output.open("a") as stream:
            stream.write(json.dumps(values, separators=(",", ":")) + "\n")


class Client:
    def __init__(self, server, recorder, fixture, cookie=None):
        self.server, self.rec, self.fixture = server, recorder, fixture
        self.cookie = cookie
        self.mode = "api"

    def invoke(self, method, path, payload=None, *, headers=None, cookie=True, sample_id=None):
        request = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=LIMIT)
        body = json.dumps(payload, separators=(",", ":")).encode() if isinstance(payload, dict) else payload
        hdrs = {"X-SentriFace-Session": self.server.session_token, "Content-Type": "application/json"}
        if cookie and self.cookie:
            hdrs["Cookie"] = self.cookie
        if sample_id:
            hdrs["X-Perf-Audit"] = sample_id
        hdrs.update(headers or {})
        start = clock()
        try:
            request.request(method, path, body=body, headers=hdrs)
            response = request.getresponse()
            first = clock()
            data = response.read()
            end = clock()
            row = dict(ms=round((end-start)*1000, 3), headers_ms=round((first-start)*1000, 3),
                       status=response.status, bytes=len(data), error=None,
                       start_ms=round((start-self.rec.origin)*1000,3), end_ms=round((end-self.rec.origin)*1000,3))
            if response.getheader("Content-Type", "").startswith("application/json"):
                value = json.loads(data)
                if response.status >= 400:
                    row["error"] = value.get("code") or value.get("reason") or f"HTTP {response.status}"
            else:
                value = data
            return row, value, response.getheader("Set-Cookie")
        except (OSError, http.client.HTTPException) as exc:
            return dict(ms=round((clock()-start)*1000, 3), status=None,
                        bytes=None, error=type(exc).__name__, start_ms=round((start-self.rec.origin)*1000,3),
                        end_ms=round((clock()-self.rec.origin)*1000,3)), None, None
        finally:
            request.close()

    def sample(self, case, method, path, payload=None, *, expected=(200,), phase="sample", index=0,
               headers=None, cookie=True):
        sample_id = f"{self.fixture}/{self.mode}/{case}/{phase}/{index}"
        inspect_process = self.mode in {"paired-control", "profile"} and case not in {
            "people-four-clients", "people-during-backup", "background-backup"}
        before = resource() if inspect_process else None
        row, data, response_cookie = self.invoke(method, path, payload, headers=headers, cookie=cookie, sample_id=sample_id)
        if before is not None:
            after = resource()
            row["process_deltas"] = {key: round(after[key]-before[key],3)
                for key in ("cpu_ms","read_bytes","write_bytes","rchar","wchar") if key in before and key in after}
        trace = getattr(self.server, "audit_traces", {}).get(sample_id)
        if trace is None and self.mode == "profile":
            deadline = clock() + .1
            while trace is None and clock() < deadline:
                time.sleep(.0005)
                trace = getattr(self.server, "audit_traces", {}).get(sample_id)
        if trace:
            row["trace"] = trace
        if isinstance(data, dict):
            if case == "integrity":
                response_report = data.get("report", data)
                row["integrity_status"] = response_report.get("status")
                findings = response_report.get("findings", [])
                row["findings"] = len(findings)
                row["finding_codes"] = sorted({item.get("invariant_id", "") for item in findings})
            for key in ("events", "persons", "users", "sessions", "media", "reviews", "backups", "destinations"):
                if isinstance(data.get(key), list):
                    row["items"] = len(data[key])
            if case in {"backup-create", "backup-import"} and isinstance(data.get("backup"), dict):
                row["archive_size_bytes"] = data["backup"].get("size_bytes")
                row["archive_complete"] = data["backup"].get("complete")
            if case == "backup-restore" and isinstance(data.get("restore"), dict):
                row["restore_outcome"] = data["restore"].get("outcome")
            if case == "backup-delete":
                row["deleted"] = data.get("deleted", False)
            if "next_cursor" in data:
                row["has_next_cursor"] = bool(data["next_cursor"])
        if case == "diagnostic" and row["status"] == 200:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                manifest = json.loads(archive.read("manifest.json"))
                row["archive_within_limit"] = len(data) < 100_000_000
                row["archive_members"] = len(archive.namelist())
                row["diagnostic_collectors"] = {}
                for member in sorted(manifest["files"]):
                    if member.startswith("subsystems/"):
                        subsys = json.loads(archive.read(member))
                        row["diagnostic_collectors"][subsys["collector"]] = {
                            "ms": subsys["elapsed_seconds"] * 1000, "status": subsys["status"],
                            "truncated": subsys["truncated"],
                            "returned": subsys.get("coverage", {}).get("returned")}
                marker_bytes = (b"audit-owner", b"Record 00001", str(self.server.config.data_dir).encode())
                summary_files = (archive.read(name) for name in archive.namelist())
                row["fixture_marker_present"] = any(any(marker in body for marker in marker_bytes)
                                                    for body in summary_files)
                row["checksum_failures"] = sum(hashlib.sha256(archive.read(name)).hexdigest() != item["sha256"]
                                               for name, item in manifest["files"].items())
        self.rec.add(kind=self.mode, fixture=self.fixture, case=case, method=method,
                     route=("/api/backups/{id}/encrypted-download" if path.endswith("/encrypted-download") else
                            "/api/backups/{id}" if method == "DELETE" and path.startswith("/api/backups/") else path.split("?")[0]),
                     phase=phase, i=index, expected=list(expected), ok=row["status"] in expected, **row)
        return data, response_cookie

    def repeat(self, case, method, path, n, payload=None, warm=2, **kwargs):
        failures = 0
        result = None
        for index in range(n+warm):
            result, _ = self.sample(case, method, path, payload(index) if callable(payload) else payload,
                                    phase="warmup" if index < warm else "sample", index=index, **kwargs)
            failures += result is None
            if failures >= 2:
                break
        return result


def check_limits(data):
    files = list(p for p in data.rglob("*") if p.is_file())
    total = sum(path.stat().st_size for path in files)
    scratch_bytes = 0
    for path in data.parent.rglob("*"):
        if path.is_file():
            scratch_bytes += path.stat().st_size
    if scratch_bytes > 4 * 2**30:
        raise RuntimeError("Preset campaign scratch limit reached")
    memory_left = int(Path("/sys/fs/cgroup/memory.max").read_text()) - int(Path("/sys/fs/cgroup/memory.current").read_text())
    if total > 512 * 2**20 or shutil.disk_usage(data).free < 5 * 2**30 or memory_left < 2 * 2**30:
        raise RuntimeError("Preset fixture/headroom limit reached")
    return total


@contextlib.contextmanager
def running(data, recorder, name, *, bootstrap=True):
    # The keyring backend is a supported test seam. The actual encryption key and auth stay active.
    data.mkdir(parents=True, exist_ok=True)
    check_limits(data)
    before = clock()
    server = api.create_server(port=0, data_dir=data, runtime="dev")
    bound = clock()
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    client = Client(server, recorder, name)
    status, _, _ = client.invoke("GET", "/api/health", cookie=False)
    recorder.add(kind="startup", fixture=name, case="in-process-server", phase="seed-init",
                 constructor_ms=round((bound-before)*1000, 3), ms=round((clock()-before)*1000, 3),
                 health_status=status["status"])
    admin = None
    if bootstrap:
        admin, token = server.auth.signup_initial("audit-owner", "Audit account", PASSWORD)
        server.auth.acknowledge_recovery_risk(admin, RECOVERY_RISK_ACKNOWLEDGEMENT_VERSION)
        client.cookie = f"{AUTH_COOKIE_NAME}={token}"
    try:
        yield server, client, admin
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def fixtures(server, client, counts, *, planned_drafts=0):
    with server.engine.store._connect() as conn:
        names = ("persons", "observations", "observation_participants", "observation_media",
                 "operation_journal", "operation_journal_status_history", "app_users", "auth_audit",
                 "init_sessions", "init_session_media", "init_faces",
                 "photo_reviews", "embeddings", "relationship_evidence")
        actual = {name: conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0] for name in names}
        named_count = sum(actual.values())
        if named_count > 40000:
            raise RuntimeError("Preset generated-row limit reached")
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        cipher = conn.execute("PRAGMA cipher_version").fetchone()[0]
    files = {}
    for folder in ("faces", "logs", "uploads", "backups"):
        paths = [p for p in (server.config.data_dir / folder).rglob("*") if p.is_file()]
        files[folder] = dict(count=len(paths), bytes=sum(p.stat().st_size for p in paths))
    db = server.config.db_path
    client.rec.add(kind="fixture", fixture=client.fixture, planned=list(counts), planned_drafts=planned_drafts,
                   counts=actual, files=files, schema=version, cipher=cipher,
                   db_encrypted=database_is_encrypted(db), db_bytes=db.stat().st_size,
                   total_bytes=check_limits(server.config.data_dir), runtime=server.runtime,
                   config={k: getattr(server.config,k) for k in ("max_workers","embedding_dim","backup_retention_limit")})


def timing(client, counts, n):
    people, events = counts[:2]
    client.repeat("people-list", "GET", "/api/persons", n)
    client.repeat("people-count", "GET", endpoint("persons", view="counts"), n)
    client.repeat("find-hit-or-empty", "GET", endpoint("find", q="Record 00001"), n)
    client.repeat("find-miss", "GET", endpoint("find", q="Absent-125"), n)
    path = endpoint("encounters", events_mode=1, limit=25)
    client.repeat("events-first", "GET", path, n)
    client.repeat("events-filter", "GET", endpoint("encounters", events_mode=1, search="Site-03", limit=25), n)
    if events:
        cursor = ""
        depth = min(15, (events - 1)//25)
        for _ in range(depth):
            _, page, _ = client.invoke("GET", endpoint("encounters", events_mode=1, limit=25, cursor=cursor))
            cursor = page.get("next_cursor") if page else None
            if not cursor:
                break
        if cursor:
            client.repeat(f"events-page-{depth+1}", "GET", endpoint("encounters", events_mode=1, limit=25, cursor=cursor), n)
        client.repeat("event-detail", "GET", endpoint("encounter", observation_id="E00001"), n)
    if people:
        client.repeat("record-detail", "GET", endpoint("person", person_id="P00001"), n)


def archive(client, heavy):
    backup = client.repeat("backup-create", "POST", "/api/backups", heavy, {}, warm=0)
    if not isinstance(backup, dict) or "backup" not in backup:
        return
    backup_id = backup["backup"]["backup_id"]
    client.repeat("backup-list", "GET", "/api/backups", 5, warm=0)
    encrypted = client.repeat("backup-export", "POST", f"/api/backups/{backup_id}/encrypted-download",
                              heavy, {"passphrase": WRAP}, warm=0)
    if isinstance(encrypted, bytes):
        for index, (case, password, expected) in enumerate((
            ("backup-import-wrong-passphrase", "incorrect-audit-passphrase", (400,)),
            ("backup-import-duplicate", WRAP, (409,)),
            ("backup-import", WRAP, (200,)),
        )):
            path = endpoint("backups/import", filename="fixture.sfbackup.enc",
                            **({"allow_duplicate": 1} if case == "backup-import" else {}))
            client.sample(case, "POST", path, encrypted, expected=expected, index=index, headers={
                "Content-Type": "application/octet-stream",
                "X-SentriFace-Backup-Passphrase": base64.urlsafe_b64encode(password.encode()).decode().rstrip("="),
            })
    client.repeat("backup-restore", "POST", "/api/backups/restore", heavy,
                  lambda _: {"backup_id": backup_id, "operation_id": op()}, warm=0)
    client.sample("backup-delete-confirmation", "DELETE", "/api/backups/" + backup_id, expected=(400, 422))
    client.sample("backup-delete", "DELETE", endpoint("backups/" + backup_id, confirm=backup_id), expected=(200, 409, 422))


def queue(server, client, count, n):
    stub_candidates(server)
    sid, review_id, ids = draft(server, count)
    get = lambda name, **query: endpoint(name, session_id=sid, **query)
    client.repeat("draft-sessions", "GET", "/api/queue-sessions", n)
    client.repeat("draft-count", "GET", endpoint("queue-sessions", view="count"), n)
    client.repeat("draft-snapshot", "GET", get("queue-encounters"), n)
    client.repeat("draft-review-read", "GET", endpoint("photo-review", view="event", review_id=review_id), min(n, 5))
    for i in range(n+2):
        revision = server.engine.store.get_encounter_review(review_id)["revision"]
        client.sample("draft-save-metadata", "POST", "/api/queue-encounter-event", {
            "review_id": review_id, "session_id": sid, "expected_review_revision": revision,
            "event_details": {"date": "2026-08-02", "time_precision": "unknown",
            "event_occasion": f"Audit draft-{i:03}"}}, phase="warmup" if i < 2 else "sample", index=i)
    # Read only group IDs with the store. No matching, detector, embedding, or regroup task is invoked by Skip.
    for i in range(n+2):
        group = f"group-{i % (count-1):03}"
        if i >= count-1:
            client.invoke("POST", "/api/queue-resume-skipped", {"session_id": sid})
        client.sample("draft-skip", "POST", "/api/queue-skip", {"session_id": sid, "group_id": group},
                      phase="warmup" if i < 2 else "sample", index=i)
    client.sample("draft-resume", "POST", "/api/queue-resume-skipped", {"session_id": sid})
    client.repeat("draft-groups-mock", "GET", get("queue-groups"), min(n, 5))
    client.sample("draft-quality-policy-placeholder", "POST", "/api/queue-quality-policy",
                  {"session_id": sid, "quality_only": False})
    unplanned, ids = draft(server, min(count, 4), activate=False)
    client.sample("draft-exclude", "POST", "/api/queue-media-selection",
                  {"session_id": unplanned, "media_id": ids[0], "excluded": True})
    client.sample("draft-discard-session", "DELETE", endpoint("queue-session", session_id=unplanned))
    return sid


def basic(client, server, admin, n):
    for case, route in {
        "health": "health", "auth-status": "auth/status", "settings-license": "license/status",
        "settings-model-status": "models/status", "settings-users": "users",
        "settings-profile": "profile", "settings-readiness": "recovery/readiness",
        "settings-recovery": "recovery", "settings-destinations": "recovery/destinations",
        "settings-activity": "events", "settings-reverts": "integrity/revert-operations",
        "temp-name-preview": "temporary-names/next",
        "draft-progress-empty": "queue-progress?job_id=fixture-missing", "pending-empty": "pending",
    }.items():
        client.repeat(case, "GET", endpoint(route), n)
    client.sample("missing-session", "GET", "/api/persons", cookie=False, expected=(401,))
    client.sample("event-bad-filter", "GET", "/api/encounters?typo=1", expected=(400, 422))
    client.sample("event-not-found", "GET", endpoint("encounter", observation_id="missing"), expected=(400, 404))
    client.sample("person-not-found", "GET", endpoint("person", person_id="missing"), expected=(400, 404))
    created_viewer, _ = client.sample("account-create", "POST", "/api/users", {
        "username": "audit-view", "display_name": "Audit viewer", "password": PASSWORD, "roles": ["viewer"]}, expected=(201,))
    viewer = created_viewer["user"]
    client.sample("account-update", "POST", "/api/users/update",
                  {"user_id": viewer["user_id"], "display_name": "Audit viewer B", "roles": ["viewer"]})
    for i in range(n+2):
        _, cookie = client.sample("sign-in", "POST", "/api/auth/login", {"username": "audit-view", "password": PASSWORD + (" revised" if i > 2 else "")},
                                   cookie=False, phase="warmup" if i<2 else "sample", index=i)
        if cookie:
            viewer_client = Client(server, client.rec, client.fixture, cookie.split(";",1)[0])
            if i == 2:
                viewer_client.sample("viewer-forced-password", "GET", "/api/persons?view=counts", expected=(403,))
                viewer_client.sample("viewer-set-password", "POST", "/api/auth/set-password",
                                     {"new_password": PASSWORD + " revised"})
                viewer_client.sample("viewer-read", "GET", "/api/persons?view=counts")
                viewer_client.sample("viewer-refused", "GET", "/api/users", expected=(403,))
            viewer_client.sample("sign-out", "POST", "/api/auth/logout", {}, index=i,
                                 phase="warmup" if i<2 else "sample")
    _, admin_cookie = client.sample("admin-relogin", "POST", "/api/auth/login",
        {"username": "audit-owner", "password": PASSWORD}, cookie=False)
    client.cookie = admin_cookie.split(";", 1)[0]
    client.sample("account-reset", "POST", "/api/users/reset-password", {"user_id": viewer["user_id"], "password": PASSWORD})
    client.sample("temp-name-reserve", "POST", "/api/temporary-names/reserve", {"request_id": op(), "expected_name": "Somebody 1"})
    client.sample("temp-name-conflict", "POST", "/api/temporary-names/reserve", {"request_id": op(), "expected_name": "Somebody 1"},
                  expected=(409,))
    created, _ = client.sample("record-create", "POST", "/api/person-create", {
        "operation_id": op(), "name": "Record new", "rank": "Class-0", "country": "GB", "importance": "Regular",
        "seen_date": "2026-08-01", "seen_time": "10:00", "place_seen": "Site-00", "event_occasion": "Record create"})
    if created and "person" in created:
        pid = created["person"]["person_id"]
        common = lambda: {"person_id": pid, "operation_id": op()}
        for case, route, extra in [
            ("record-update", "person-update", {"name": "Record updated", "rank": "Class-1", "country": "GB", "importance": "Regular"}),
            ("record-preferences", "person-preferences", {"favorite": True}),
            ("record-notes", "person-notes", {"notes": "Opaque fixture note", "expected_previous_notes": ""}),
            ("record-archive", "person-archive", {}),
            ("record-restore", "person-restore", {}),
            ("record-move-to-bin", "person-purge", {}),
        ]:
            client.sample(case, "POST", endpoint(route), {**common(), **extra})
            if case == "record-archive":
                client.sample("record-archive-history", "GET", endpoint("person", person_id=pid, include_archived="true"))
            if case == "record-move-to-bin":
                client.sample("record-bin-count", "GET", "/api/persons?view=counts")
                client.sample("record-restore-from-bin", "POST", "/api/person-restore", common())
    sample = png(88, 64)
    upload = lambda index: dict(filename=f"M{index:03}.png", data="data:image/png;base64," +
                               base64.b64encode(png(index, 64)).decode())
    result, _ = client.sample("generic-upload", "POST", "/api/upload", upload(88))
    if result and "path" in result:
        client.sample("media-read", "GET", "/media?" + urllib.parse.urlencode({"path": result["path"]}))
        client.sample("upload-discard", "POST", "/api/upload-file-discard", {"path": result["path"]})
    client.sample("bad-upload", "POST", "/api/upload",
                  {"filename": "M.bad", "data": "data:application/octet-stream;base64,AAAA"}, expected=(400, 422))
    client.sample("batch-upload", "POST", "/api/upload-batch", {"files": [upload(90), upload(91)]})
    upload_id = op()
    chunk_path = endpoint("upload-chunk", upload_id=upload_id, filename="M088.png", relative_path="fixture/M088.png")
    client.sample("chunk-upload", "POST", chunk_path, sample,
                  headers={"Content-Type": "application/octet-stream"})
    client.sample("chunk-upload-empty", "POST", chunk_path, b"", expected=(400, 422),
                  headers={"Content-Type": "application/octet-stream"})
    client.sample("batch-upload-discard", "POST", "/api/upload-batch-discard", {"upload_id": upload_id})
    client.sample("input-rejection-log", "POST", "/api/input-rejections",
                  {"source": "audit", "rejected_count": 1, "reasons": {"invalid_image": 1}})
    client.sample("window-heartbeat", "POST", "/api/auth/window", {"action": "heartbeat"})
    client.sample("record-history-view", "GET", endpoint("person", person_id="P00001", view="raw"))
    client.sample("graph-revision-token", "GET", "/api/graph-revision")
    client.sample("recovery-acknowledged", "POST", "/api/recovery/acknowledge",
                  {"acknowledge_risk": True, "acknowledgement_version": RECOVERY_RISK_ACKNOWLEDGEMENT_VERSION})



def contended(server, client, with_backup=False, profiled=False):
    from threading import Barrier
    barrier = Barrier(4)

    def read(worker):
        if with_backup and worker == 0:
            barrier.wait()
            client.sample("background-backup", "POST", "/api/backups", {})
            return
        barrier.wait()
        for i in range(5):
            client.sample("people-during-backup" if with_backup else "people-four-clients",
                          "GET", "/api/persons", index=worker*10+i)
    if profiled:
        client.mode = "profile"
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(read, range(4)))


def environment(output):
    def read(path):
        return Path(path).read_text().strip() if Path(path).exists() else None

    def command(*args):
        return subprocess.check_output(args, text=True).strip()

    versions = {}
    for package in ("sqlcipher3", "numpy", "argon2-cffi", "cryptography", "loguru", "onnxruntime",
                    "opencv-python-headless", "playwright"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    fs = command("df", "-T", "-B1", str(output)).splitlines()[-1].split()
    manifest = dict(candidate=CANDIDATE, tree=TREE, runner_head=git("rev-parse", "HEAD"),
        runner_tree=git("rev-parse", "HEAD^{tree}"), wall_clock_utc=command("date", "-u", "+%FT%TZ"),
        os=read("/etc/os-release"), kernel=command("uname", "-srmo"),
        cpu=next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
        cpus=os.cpu_count(), cpu_limit=read("/sys/fs/cgroup/cpu.max"), memory_limit=read("/sys/fs/cgroup/memory.max"),
        filesystem=dict(type=fs[1], available_bytes=int(fs[4])),
        host_memory_total_kib=int(Path("/proc/meminfo").read_text().splitlines()[0].split()[1]),
        python=sys.version, versions=versions,
        node=command("node", "--version"),
        frontend_lock={name: json.loads((ROOT/"frontend/package-lock.json").read_text())["packages"]["node_modules/"+name]["version"]
                       for name in ("react", "react-dom", "@mantine/core", "vite")},
        chromium=command(os.environ.get("AUDIT_CHROMIUM","chromium"), "--version"),
        sqlite=dbapi2.sqlite_version, asset_index_sha256=hashlib.sha256((ROOT/"src/sentriface/ui_static/index.html").read_bytes()).hexdigest(),
        dev_runtime=True, model_assets_loaded=False, page_session_and_rbac_enforced=True, os_keyring="tests/conftest.py in-memory",
        asset_files={str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in sorted((ROOT/"src/sentriface/ui_static").rglob("*")) if path.is_file()},
        os_disk_cache_flushed=False, seed=125038)
    (output / "environment.json").write_text(json.dumps(manifest, indent=2)+"\n")


def campaign(args):
    out = args.out.absolute()
    out.mkdir(exist_ok=True, parents=True)
    target = out / ("smoke.jsonl" if args.phase == "smoke" else f"{args.phase}.jsonl")
    target.touch(exist_ok=False)
    candidate = git("rev-parse", CANDIDATE + "^{tree}")
    if candidate != TREE or git("status", "--porcelain", "--", "src", "frontend"):
        raise RuntimeError("The product source does not match the pinned audit candidate")
    if git("diff", "--name-only", CANDIDATE, "--", "src", "frontend").strip():
        raise RuntimeError("Unexpected measured source diff")
    environment(out)
    rec = Recorder(target)
    scales = {"empty": LADDER["empty"], "small": LADDER["small"]} if args.phase == "smoke" else LADDER
    if args.phase not in {"api", "smoke"}:
        from extra import run_extra
        return run_extra(args, rec)
    for name, counts in scales.items():
        started = clock()
        with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
            with running(Path(location), rec, name) as (server, client, admin):
                seed(server, *counts[:4])
                fixtures(server, client, counts, planned_drafts=counts[-1])
                initial = resource()
                if args.phase == "smoke":
                    timing(client, counts, 2)
                    client.repeat("integrity", "POST", "/api/integrity/check", 1, {}, warm=0)
                    if counts[-1]:
                        queue(server, client, counts[-1], 2)
                        fixtures(server, client, counts, planned_drafts=counts[-1])
                else:
                    timing(client, counts, 21)
                    client.repeat("integrity", "POST", "/api/integrity/check", 3, {}, warm=0)
                    client.repeat("diagnostic", "POST", "/api/support-package", 3, {}, warm=0)
                    if name != "stress":
                        archive(client, 3 if name == "medium" else 1)
                    if counts[-1]:
                        queue(server, client, counts[-1], 21)
                        fixtures(server, client, counts, planned_drafts=counts[-1])
                    if name == "medium":
                        basic(client, server, admin, 11)
                        contended(server, client)
                        contended(server, client, with_backup=True)
                rec.add(kind="resources", fixture=name, before=initial, after=resource(),
                        duration_ms=round((clock()-started)*1000, 3))
        print(args.phase, name, round(clock()-started, 2), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("smoke", "api", "variants", "profile", "browser", "startup", "breadth", "safety", "workflow", "io", "skip-ui"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    campaign(args)


if __name__ == "__main__":
    main()
