"""Disposable Windows only. From combined Edge checkout with final-accept libraries retained."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request
import winreg

from sentriface.backup_service import BackupService
from sentriface.recognition_policy import protected
from sentriface.secure_storage import load_or_create_master_key
from sentriface.storage.sqlite_store import SQLiteIdentityStore, _schema_migrations
from sentriface.storage.sqlite_temporary_names import TEMPORARY_NAME_SCHEMA

edition = sys.argv[1]
assert __debug__ and edition in ("edge", "flex")
expected = {
    "edge": ("989b60dc8534944cae3f9f16c323c34300361813ee99f11c8fcbb42eea5973b9",
             "9b85fe5be9bfdd9c74760099fc5c3bb755158c5febe43aa57cadd5ed74ea10b0"),
    "flex": ("f8b0813dc8f3dd5b10d068795e77c799e2aeb22367263c88c7aaf31301dbb91b",
             "3a70cd6f51703a3ebfcc416719c893739e8cbdd7fb70c6412ced28e3f2f5691e"),
}
dist = Path("dist" if edition == "edge" else "../sf205-finalflex/dist/flex")
installer, = (dist / "windows-x64/2.0.0").resolve().glob("*.exe")
root = Path.home() / "check205" / edition
work = Path(tempfile.mkdtemp(prefix="interruption-", dir=root))
data = work / "data"
data.mkdir()
target = work / "install"
exe = target / "SentriFaceEdge.exe"
registration = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{9B86BE35-3E8F-47F0-A9C2-A4CF4933B985}_is1"
flags = ["/VERYSILENT", "/NORESTART", "/SUPPRESSMSGBOXES"]


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def unregistered():
    try:
        winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registration).Close()
    except FileNotFoundError:
        return True
    return False


assert unregistered() and digest(installer) == expected[edition][0]
print(edition, "verified installer", digest(installer))
original = root / "onboard"
assert (original / "sentriface.db").exists()
binding = SQLiteIdentityStore(original / "sentriface.db", database_key=load_or_create_master_key(original)).recognition_policy()
assert protected(binding) if edition == "edge" else binding == "flex"
key = load_or_create_master_key(data)
store = SQLiteIdentityStore(data / "sentriface.db", database_key=key)
with store._connect() as conn:
    for migration in _schema_migrations():
        if migration.to_version > 36:
            break
        migration.apply(conn)
    conn.execute("""INSERT INTO persons(person_id,name,metadata,created_at,lifecycle_status,
        identity_status,biometric_status,lifecycle_changed_at)
        VALUES ('fixture','Somebody 9','{}','2026-01-01','ACTIVE','IDENTIFIED','NO_FACE','2026-01-01')""")
    conn.executescript(TEMPORARY_NAME_SCHEMA)
    conn.execute("""CREATE TRIGGER fixture_failure BEFORE INSERT ON temporary_name_allocations
        BEGIN SELECT RAISE(ABORT, 'synthetic migration failure'); END""")
store.commit_recognition_policy(None, binding)
assert store._schema_version() == 36
before = digest(store.db_path)
env = dict(os.environ, SENTRIFACE_DATA_DIR=str(data))
env.pop("SENTRIFACE_MODEL_DIR", None)
command = [installer, *flags, "/DIR=" + str(target)]
setup = subprocess.Popen(command, env=env)
deadline = time.monotonic() + 100
while time.monotonic() < deadline and setup.poll() is None:
    if target.is_dir() and len(list(target.glob("*"))) >= 10:
        break
    time.sleep(0.05)
assert setup.poll() is None and time.monotonic() < deadline
subprocess.run(["taskkill", "/PID", str(setup.pid), "/T", "/F"], check=True, stdout=subprocess.DEVNULL)
assert setup.wait(timeout=20) != 0
assert unregistered() and digest(store.db_path) == before
print("Interrupted during extraction with", len(list(target.glob("*"))), "entries. No registration, database identical.")
subprocess.run(command, check=True, timeout=150, env=env)
assert digest(exe) == expected[edition][1] and digest(store.db_path) == before
assert not unregistered()
print("Retry installed expected executable", digest(exe), "database identical")
launch = [exe, "--port", "18769"]
try:
    failure = subprocess.run(launch, cwd=target, env=env, capture_output=True, timeout=40)
    print("Initial startup exit", failure.returncode, "reported injected failure",
          b"synthetic migration failure" in failure.stdout + failure.stderr)
    assert failure.returncode != 0
    backups = BackupService(store.db_path, store.backup_dir, database_key=key)
    checkpoint, = backups.list_backups()
    assert checkpoint.database_version == 36 and backups.verify_backup(checkpoint.backup_id)
    assert store._schema_version() == 36 and store.recognition_policy() == binding
    with store._connect() as conn:
        assert "restore_until" not in {row[1] for row in conn.execute("PRAGMA table_info(persons)")}
        assert conn.execute("SELECT name FROM persons WHERE person_id='fixture'").fetchone()[0] == "Somebody 9"
        assert not conn.execute("SELECT 1 FROM temporary_name_allocations").fetchone()
        conn.execute("DROP TRIGGER fixture_failure")
    print("Verified pre-migration backup, v36 rollback, absent v37 column, preserved person and edition policy")
    process = subprocess.Popen(launch, env=env, cwd=target)
    try:
        for attempt in range(50):
            assert process.poll() is None, process.returncode
            try:
                with urllib.request.urlopen("http://127.0.0.1:18769/", timeout=3) as response:
                    assert response.status == 200 and b"sentriface-session-token" in response.read()
                break
            except OSError:
                time.sleep(1)
        else:
            raise TimeoutError("startup")
    finally:
        if process.poll() is None:
            subprocess.run([exe, "--request-shutdown"], cwd=target, env=env, timeout=25, check=True)
            assert process.wait(timeout=25) == 0
    assert store._schema_version() == 38 and store.recognition_policy() == binding
    with store._connect() as conn:
        assert conn.execute("SELECT name FROM persons WHERE person_id='fixture'").fetchone()[0] == "Somebody 9"
        assert conn.execute("SELECT number FROM temporary_name_allocations").fetchone()[0] == 9
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()
    assert backups.verify_backup(checkpoint.backup_id)
    print("Retry v38 startup, history, allocation, foreign keys, policy and original backup PASS")
finally:
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registration) as key_entry:
        uninstall = Path(winreg.QueryValueEx(key_entry, "UninstallString")[0].strip('"'))
    assert uninstall.parent == target and uninstall.match("unins???.exe")
    print("Registered uninstaller", uninstall.name)
    subprocess.run([uninstall, *flags], env=env, check=True, timeout=120)
    assert unregistered() and store.recognition_policy() == binding and not exe.exists()
    for _ in range(100):
        if not uninstall.exists():
            break
        time.sleep(0.1)
    assert not uninstall.exists()
    leftovers = [item for item in target.rglob("*") if item.is_file()]
    unexpected = [item for item in leftovers
                  if item.name not in ("unins000.dat", "unins000.exe") and not item.match("is-*.tmp")]
    print("Uninstalled with preserved policy. Residual interrupted setup files", len(leftovers),
          "including unexpected files", len(unexpected))
    for item in leftovers:
        print(item.relative_to(target), item.stat().st_size, digest(item))
    assert not unexpected
