"""Isolated Windows rehearsal. Initialize only new synthetic encrypted directories."""
import os
from pathlib import Path
import subprocess
import sys

from sentriface.recognition_policy import SETUP
from sentriface.secure_storage import load_or_create_master_key
from sentriface.storage.sqlite_store import SQLiteIdentityStore

base = Path(sys.argv[1]).resolve()
edition = sys.argv[2]
exe = base / edition / "lifecycle" / "SentriFaceEdge.exe"
for field in ["recognition_policy_v1", "recognition_check_v1"]:
    data = base / edition / ("fixture-" + field)
    data.mkdir()
    store = SQLiteIdentityStore(data / "sentriface.db", database_key=load_or_create_master_key(data))
    store.initialize()
    store.commit_recognition_policy(None, SETUP)
    store.commit_recognition_policy(SETUP, "edge-v1:960:linear:" + "f" * 64)
    with store._connect() as conn:
        assert conn.execute("DELETE FROM app_settings WHERE key = ?", (field,)).rowcount == 1
    env = dict(os.environ, SENTRIFACE_DATA_DIR=str(data))
    process = subprocess.Popen([exe, "--port", "18768"], env=env, cwd=exe.parent)
    try:
        assert process.wait(timeout=30) == 2
    finally:
        if process.poll() is None:
            subprocess.run([exe, "--request-shutdown"], env=env, check=True, timeout=30)
    with store._connect() as conn:
        assert not conn.execute("SELECT 1 FROM app_settings WHERE key = ?", (field,)).fetchone()
    print(edition, "missing", field, "startup refused, absent record not silently recreated PASS")
