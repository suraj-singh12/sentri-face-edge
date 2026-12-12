"""Optional intrusive, request-correlated timings. No changes to product source."""
import collections
import contextlib
import cProfile
import functools
import json
from pathlib import Path
import pstats
import re
import tempfile
import threading
import time
from unittest.mock import patch

from audit import LADDER, api, clock, contended, dbapi2, draft, endpoint, fixtures, running, seed, stub_candidates
from sentriface import secure_storage

LOCAL = threading.local()
PLAN_QUERIES = {}


def current():
    return getattr(LOCAL, "trace", None)


def append_span(name, start):
    trace = current()
    if trace is not None:
        trace["spans"][name] += (clock() - start) * 1000
        trace["calls"][name] += 1


def normalized(sql):
    sql = " ".join(sql.split())
    if re.match(r"PRAGMA key\b", sql, flags=re.I):
        return None
    sql = re.sub(r"'(?:''|[^'])*'", "?", sql)
    sql = re.sub(r"\b\d+\b", "?", sql)
    return sql


def statement(sql):
    trace = current()
    if trace is None:
        return
    fingerprint = normalized(sql)
    if not fingerprint:
        return
    trace["statements"][fingerprint] += 1
    for name, pattern in (
        ("people-sort", r"^SELECT p\.\* FROM persons p WHERE"),
        ("record-embedding-read", r"^SELECT .* FROM embeddings (?:e )?WHERE"),
        ("events-library", r"^SELECT observation_id,observed_at,COALESCE.*FROM effective_observations WHERE .*ORDER BY"),
        ("people-count-aggregate", r"^WITH library AS"),
        ("people-effective-participants", r"^WITH .*GROUP BY e.person_id"),
    ):
        if name not in PLAN_QUERIES and re.search(pattern, fingerprint, re.I):
            PLAN_QUERIES[name] = sql


class AuditCursor(dbapi2.Cursor):
    def execute(self, *args, **kwargs):
        start = clock()
        try:
            return super().execute(*args, **kwargs)
        finally:
            append_span("sql_execute", start)

    def executemany(self, *args, **kwargs):
        start = clock()
        try:
            return super().executemany(*args, **kwargs)
        finally:
            append_span("sql_execute", start)

    def fetchone(self):
        start = clock()
        try:
            return super().fetchone()
        finally:
            append_span("sql_fetch", start)

    def fetchall(self):
        start = clock()
        try:
            return super().fetchall()
        finally:
            append_span("sql_fetch", start)

    def __next__(self):
        start = clock()
        try:
            return super().__next__()
        finally:
            append_span("sql_fetch", start)


class AuditConnection(dbapi2.Connection):
    def cursor(self, factory=AuditCursor):
        return super().cursor(factory=factory)

    def execute(self, *args, **kwargs):
        return self.cursor().execute(*args, **kwargs)

    def executemany(self, *args, **kwargs):
        return self.cursor().executemany(*args, **kwargs)


def timed(original, name):
    @functools.wraps(original)
    def run(*args, **kwargs):
        start = clock()
        try:
            return original(*args, **kwargs)
        finally:
            append_span(name, start)
    return run


def gate_timed(original, name):
    @contextlib.contextmanager
    def run(self):
        start = clock()
        with original(self):
            append_span(name, start)
            yield
    return run


def request_wrapper(original):
    @functools.wraps(original)
    def run(handler):
        sample_id = handler.headers.get("X-Perf-Audit")
        if not sample_id:
            return original(handler)
        trace = dict(spans=collections.Counter(), calls=collections.Counter(), statements=collections.Counter())
        LOCAL.trace = trace
        start, cpu = clock(), time.thread_time()
        profiler = cProfile.Profile() if "/cprofile/" in sample_id else None
        try:
            if profiler:
                profiler.enable()
            return original(handler)
        finally:
            if profiler:
                profiler.disable()
            trace["server_ms"] = round((clock()-start)*1000, 3)
            trace["request_thread_cpu_ms"] = round((time.thread_time()-cpu)*1000, 3)
            trace["sql_trace_statements"] = sum(trace["statements"].values())
            trace["top_statements"] = [
                [sql[:340], count] for sql, count in trace.pop("statements").most_common(8)]
            trace["spans"] = {k: round(v,3) for k,v in trace["spans"].items()}
            if profiler:
                trace["cprofile"] = top_profile(profiler)
            handler.server.audit_traces[sample_id] = trace
            LOCAL.trace = None
    return run


def top_profile(profiler):
    stats = pstats.Stats(profiler).stats
    results = []
    for (file, line, name), (primitive, calls, own, inclusive, _) in sorted(stats.items(), key=lambda item: -item[1][3])[:22]:
        path = Path(file)
        if path.is_absolute():
            try:
                file = str(path.relative_to(Path.cwd()))
            except ValueError:
                file = path.name
        results.append(dict(file=file, line=line, function=name, calls=calls, own_ms=round(own*1000,3),
                            cumulative_ms=round(inclusive*1000,3)))
    return results


@contextlib.contextmanager
def instrumentation(server):
    server.audit_traces = {}
    driver_connect = dbapi2.connect

    def connect(*args, **kwargs):
        if current() is None:
            return driver_connect(*args, **kwargs)
        start = clock()
        connection = driver_connect(*args, **kwargs, factory=AuditConnection)
        append_span("driver_open", start)
        connection.set_trace_callback(statement)
        return connection

    handler = api.SentriFaceApiHandler
    from sentriface import api_payloads
    from sentriface.storage import sqlite_store
    from sentriface import auth, backup_service, integrity
    from sentriface.auth import PASSWORD_HASHER

    class Hasher:
        def __getattr__(self, name):
            fn = getattr(PASSWORD_HASHER, name)
            return timed(fn, "argon2_" + name) if name in ("verify", "hash") else fn

    with contextlib.ExitStack() as stack:
        for name in ("do_GET", "do_POST", "do_DELETE"):
            stack.enter_context(patch.object(handler, name, request_wrapper(getattr(handler, name))))
        for module in (secure_storage, sqlite_store, auth, backup_service, integrity):
            if hasattr(module, "connect_database"):
                stack.enter_context(patch.object(module, "connect_database", timed(module.connect_database, "connection_total")))
        for module, name, label in (
            (secure_storage, "_acquire_database_lock", "database_lock_entry"),
            (secure_storage, "_apply_key", "connection_key_setup"),
            (handler, "_reject_user_authorization", "authorization"),
            (api, "_people_collection_payload", "people_payload"),
            (api_payloads, "_person_summary", "people_summary"),
            (api_payloads, "_people_sort_orders", "people_sort_orders"),
            (api_payloads, "_people_statistics", "people_statistics"),
            (server.engine, "list_person_embeddings", "person_embeddings"),
            (server.engine.store, "list_persons", "person_lists"),
            (api, "_support_package_bytes", "diagnostic_package"),
        ):
            stack.enter_context(patch.object(module, name, timed(getattr(module, name), label)))

        # Scope the wrapper to the HTTP module. Match only its compact final JSON dump.
        class Json:
            def __getattr__(self, name):
                return getattr(json, name)

            def dumps(self, value, *args, **kwargs):
                if kwargs.get("separators") == (",", ":") and kwargs.get("default") is str:
                    return timed(json.dumps, "json_dumps")(value, *args, **kwargs)
                return json.dumps(value, *args, **kwargs)

        stack.enter_context(patch.object(api, "json", Json()))
        stack.enter_context(patch.object(auth, "PASSWORD_HASHER", Hasher()))
        stack.enter_context(patch.object(dbapi2, "connect", connect))
        for name in ("shared", "exclusive"):
            stack.enter_context(patch.object(api.OperationGate, name, gate_timed(getattr(api.OperationGate, name), name+"_gate_entry")))
        yield


def profile(args, rec):
    for scale in ("small", "medium"):
        with tempfile.TemporaryDirectory(prefix="sf125-", dir=args.scratch) as location:
            with running(Path(location), rec, scale) as (server, client, _):
                counts = LADDER[scale]
                seed(server, *counts[:4])
                stub_candidates(server)
                sid, rid, _ = draft(server, counts[-1])
                fixtures(server, client, counts, planned_drafts=counts[-1])
                endpoint_cases = (
                    ("people-list", "GET", "/api/persons", None),
                    ("people-count", "GET", endpoint("persons", view="counts"), None),
                    ("events-first", "GET", endpoint("encounters", events_mode=1, limit=25), None),
                    ("find-hit-or-empty", "GET", endpoint("find", q="Record 00001"), None),
                    ("record-detail", "GET", endpoint("person", person_id="P00001"), None),
                    ("draft-snapshot", "GET", endpoint("queue-encounters", session_id=sid), None),
                    ("draft-groups-mock", "GET", endpoint("queue-groups", session_id=sid), None),
                    ("integrity", "POST", "/api/integrity/check", {}),
                    ("diagnostic", "POST", "/api/support-package", {}),
                )
                client.mode = "paired-control"
                for case, method, route, body in endpoint_cases:
                    client.repeat(case, method, route, 5, body, warm=1)
                client.mode = "profile"
                PLAN_QUERIES.clear()
                with instrumentation(server):
                    for case, method, route, body in endpoint_cases:
                        client.repeat(case, method, route, 5, body, warm=1)
                    for index in range(5):
                        client.invoke("POST", "/api/queue-resume-skipped", {"session_id": sid})
                        client.sample("draft-skip", "POST", "/api/queue-skip",
                                      {"session_id": sid, "group_id": "group-000"}, index=index)
                    client.mode = "cprofile"
                    client.sample("people-list", "GET", "/api/persons")
                    client.sample("events-first", "GET", endpoint("encounters", events_mode=1, limit=25))
                    client.mode = "profile"
                    if scale == "medium":
                        contended(server, client, profiled=True)
                        contended(server, client, with_backup=True, profiled=True)
                    client.sample("sign-in", "POST", "/api/auth/login",
                                  {"username": "audit-owner", "password": "Disposable audit passphrase 125"}, cookie=False)
                with server.engine.store._connect() as conn:
                    for name, sql in PLAN_QUERIES.items():
                        if re.match(r"\s*(SELECT|WITH)\b", sql, re.I):
                            rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
                            rec.add(kind="plan", fixture=scale, case=name, sql=normalized(sql),
                                    plan=[list(row) for row in rows])
                print("profile", scale, flush=True)
