"""One isolated Windows install. Pass edition, install directory, fresh workspace and own installer."""
import base64
import hashlib
import http.cookiejar
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from pathlib import Path

from test_edition_browser import graph
from sentriface.model_bundle import ModelBundleAuthority

edition, directory, workspace, installer = sys.argv[1:5]
exe = Path(directory).resolve() / "SentriFaceEdge.exe"
data = Path(workspace).resolve()
data.mkdir()
edge = edition == "edge"
auth = {"username": "sample-owner", "password": secrets.token_urlsafe(32) + "9aZ!"}
passphrase = secrets.token_urlsafe(32)
base = "http://127.0.0.1:18765"
env = dict(os.environ, SENTRIFACE_DATA_DIR=str(data))


@contextmanager
def app(initial=False, kit=None):
    args = [exe, "--port", "18765"]
    if kit:
        args.extend(["--recover-kit", kit])
    process = subprocess.Popen(args, cwd=exe.parent, env=env, stdin=subprocess.PIPE if kit else None)
    if kit:
        process.stdin.write((passphrase + chr(10)).encode())
        process.stdin.close()
    try:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        for _ in range(90):
            assert process.poll() is None, process.returncode
            try:
                with opener.open(base + "/", timeout=3) as response:
                    page = response.read().decode()
                break
            except OSError:
                time.sleep(1)
        else:
            raise TimeoutError("Startup")
        session = re.search('name="sentriface-session-token" content="([^"]+)"', page)[1]

        def request(path, payload=None, *, reject=None):
            raw = isinstance(payload, bytes)
            body = payload if raw or payload is None else json.dumps(payload).encode()
            req = urllib.request.Request(base + "/api/" + path, data=body, headers={
                "X-SentriFace-Session": session,
                "Content-Type": "application/octet-stream" if raw else "application/json",
            })
            if path.startswith("backups/import"):
                req.add_header("X-SentriFace-Backup-Passphrase", base64.urlsafe_b64encode(passphrase.encode()).decode())
            try:
                with opener.open(req, timeout=45) as response:
                    assert not reject, path
                    if path.endswith("/encrypted-download"):
                        return response.read()
                    return json.load(response)
            except urllib.error.HTTPError as error:
                result = json.load(error)
                code = result.get("code")
                print(path.split("?")[0], error.code, code)
                assert reject and code in reject, (path, code)
                return result

        request("auth/signup" if initial else "auth/login", auth)
        status = request("models/status")
        assert status["edition"] == edition
        license_status = request("license/status")
        assert license_status["enforced"] and not license_status["licensed"]
        request("persons", reject={"license_required"})
        print(edition, "ready", status["ready"], "protected", status["protected"])
        yield request, status
    finally:
        if process.poll() is None:
            subprocess.run([exe, "--request-shutdown"], env=env, check=True, timeout=30)
            assert process.wait(timeout=30) == 0


def prepare(call, generation, reject=None):
    values = {"combination_id": "noncommercial-research", "accept_responsibility": True}
    for role, kind in enumerate(("detector", "recognizer")):
        payload = graph(role, generation) if generation else b"invalid graph"
        upload = call(f"models/upload?kind={kind}&filename={uuid.uuid4().hex}.onnx", payload)
        values[kind + "_upload_id"] = upload["upload_id"]
    return call("models/install", values, reject=reject)


def execute(call, plan, action="activation", reject=None):
    return call(f"models/{action}/execute", {
        "token": plan["preparation"]["token"], "operation_id": str(uuid.uuid4()),
    }, reject=reject)


def ready(status):
    assert status["ready"] and status["protected"] == edge, status.get("error_code")


print("Installed", edition, hashlib.sha256(exe.read_bytes()).hexdigest())
if "--restore" in sys.argv:
    with app(True) as (call, state):
        pending = call("backups", {})["backup"]["backup_id"]
        ready(execute(call, prepare(call, 1)))
        restore = call("backups/restore", {"backup_id": pending, "operation_id": str(uuid.uuid4())})
        assert restore["restore"]["outcome"] == "COMMITTED"
    from sentriface.backup_service import BackupService
    from sentriface.secure_storage import load_or_create_master_key
    from sentriface.recovery import RecoveryService, RECOVERY_KIT_NAME

    destination = data.with_name(data.name + "-external")
    key = load_or_create_master_key(data)
    backup = BackupService(data / "sentriface.db", data / "backups", data_dir=data, database_key=key)
    passphrase = RecoveryService(data, key, backup).configure(destination)["recovery_code"]
    with app() as (call, state):
        ready(state)
        print("Pre-activation restore, restart and policy PASS")
        current = call("backups", {})["backup"]["backup_id"]
        archive = call(f"backups/{current}/encrypted-download", {"passphrase": passphrase})
        assert archive and not archive.startswith(b"PK")
    data = data.with_name(data.name + "-empty")
    data.mkdir()
    env["SENTRIFACE_DATA_DIR"] = str(data)
    with app(True, destination / RECOVERY_KIT_NAME) as (call, state):
        imported = call("backups/import?filename=test.sfbackup.enc", archive)["backup"]["backup_id"]
        restore = call("backups/restore", {"backup_id": imported, "operation_id": str(uuid.uuid4())})
        assert restore["restore"]["outcome"] == "COMMITTED"
    with app() as (call, state):
        assert not state["ready"] and state["protected"] == edge
        assert not list(data.rglob("*.onnx"))
        if edge:
            prepare(call, 2, {"recognition_protected"})
        ready(execute(call, prepare(call, 1)))
    with app() as (call, state):
        ready(state)
        print("Fresh directory import, restore, repair, restart PASS")
    sys.exit()
if "--legacy" in sys.argv:
    assert edition == "flex"
    from sentriface.secure_storage import load_or_create_master_key
    from sentriface.storage.sqlite_store import SQLiteIdentityStore

    store = SQLiteIdentityStore(data / "sentriface.db", database_key=load_or_create_master_key(data))
    store.initialize()
    assert store.recognition_policy() is None
    print("Existing unmarked encrypted library")
with app(True) as (call, state):
    assert not state["ready"] and not state["protected"]
    prepare(call, 0, {"model_file_unusable", "model_pair_unsupported"})
    assert not call("models/status")["protected"]
    plan = prepare(call, 1)
    print("Runtime", plan["preparation"]["runtime_facts"])
    assert not call("models/status")["ready"]
    competing = prepare(call, 2)
    first = execute(call, plan)
    ready(first)
    assert first["result"]["committed"]
    execute(call, competing, reject={"model_preparation_stale", "recognition_protected"})
    if edge:
        call("models/rollback/prepare", {}, reject={"recognition_protected", "model_rollback_unavailable"})
        call("models/upload?kind=detector&filename=other.onnx", graph(0, 2), reject={"recognition_protected"})
    else:
        replacement = call("models/activation/prepare", {"bundle_id": competing["bundle"]["bundle_id"]})
        second = execute(call, replacement)
        assert second["rollback_available"]
        original = execute(call, call("models/rollback/prepare", {}), "rollback")
        ready(original)
        assert original["result"]["bundle_id"] == first["result"]["bundle_id"]
        print("Replacement and rollback PASS")
with app() as (call, state):
    ready(state)
if edge:
    root = ModelBundleAuthority(data / "models").root
    bundle = json.loads((root / "active.json").read_text())["active_bundle_id"]
    file = root / "bundles" / bundle / "detector.onnx"
    file.chmod(0o600)
    file.unlink()
    with app() as (call, state):
        assert state["protected"] and not state["ready"]
        prepare(call, 3, {"recognition_protected"})
        ready(execute(call, prepare(call, 1)))
        print("Mismatched refusal and renamed repair PASS")
if "--legacy" in sys.argv:
    assert store.recognition_policy() == "flex"
    print("Compatible library upgrade PASS")
    sys.exit()
subprocess.run([installer, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=" + str(exe.parent)],
               check=True, timeout=180)
with app() as (call, state):
    ready(state)
print(edition, "installed activation, restart, same-version repair PASS")
