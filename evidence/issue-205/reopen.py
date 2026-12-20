"""On a disposable Windows VM, with the installed.py synthetic libraries retained."""
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

from sentriface.secure_storage import load_or_create_master_key
from sentriface.storage.sqlite_store import SQLiteIdentityStore
from sentriface.recognition_policy import protected

root = Path(sys.argv[1]).resolve()
edition = sys.argv[2]
exe = root / edition / "lifecycle" / "SentriFaceEdge.exe"
assert edition in ("edge", "flex") and exe.exists()
for library in ("edge", "flex"):
    data = root / library / "onboard"
    assert (data / "sentriface.db").is_file()
    store = SQLiteIdentityStore(data / "sentriface.db", database_key=load_or_create_master_key(data))
    policy = store.recognition_policy()
    assert protected(policy) if library == "edge" else policy == "flex"
    env = dict(os.environ, SENTRIFACE_DATA_DIR=str(data))
    process = subprocess.Popen([exe, "--port", "18765"], env=env, cwd=exe.parent)
    print("Testing", edition, "over", library)
    try:
        if edition != library:
            assert process.wait(timeout=35) == 2
            print("Startup refused, exit 2")
        else:
            for _ in range(45):
                assert process.poll() is None
                try:
                    with urllib.request.urlopen("http://127.0.0.1:18765/", timeout=3) as response:
                        assert response.status == 200 and b"sentriface-session-token" in response.read()
                    break
                except OSError:
                    time.sleep(1)
            else:
                raise TimeoutError("startup")
            print("Original app reconnected")
    finally:
        if process.poll() is None:
            subprocess.run([exe, "--request-shutdown"], env=env, timeout=20, check=True)
            assert process.wait(timeout=20) == 0
    assert store.recognition_policy() == policy
    print("Library policy preserved")
