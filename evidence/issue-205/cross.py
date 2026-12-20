"""Isolated Windows fixture only. Exercise an existing installation and populated data."""
import hashlib
from pathlib import Path
import subprocess
import sys
import winreg

product, directory, data, same, other = sys.argv[1:]
root = Path(directory).resolve()
exe = root / "SentriFaceEdge.exe"
db = Path(data) / "sentriface.db"
app = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{9B86BE35-3E8F-47F0-A9C2-A4CF4933B985}_is1"
key = r"SOFTWARE\SentriFace\Edge"
options = ["/VERYSILENT", "/NORESTART", "/SUPPRESSMSGBOXES", "/DIR=" + str(root)]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def incompatible():
    before = digest(exe), digest(db)
    log = root.parent / "refusal.log"
    rc = subprocess.run([other, *options, "/LOG=" + str(log)], timeout=90).returncode
    assert rc and "needs its original edition" in log.read_bytes().decode("utf-8", "ignore")
    assert before == (digest(exe), digest(db))
    print(product, "incompatible installer refused before changes", rc, before[0])


access = winreg.KEY_READ | winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, app, 0, access) as registered, \
        winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, access) as marker:
    assert Path(winreg.QueryValueEx(registered, "InstallLocation")[0]).resolve() == root
    assert winreg.QueryValueEx(marker, "Edition")[0] == product
    incompatible()
    version = winreg.QueryValueEx(registered, "DisplayVersion")[0]
    before = digest(db)
    try:
        winreg.SetValueEx(registered, "DisplayVersion", 0, winreg.REG_SZ, "1.9.9")
        if product == "flex":
            winreg.DeleteValue(marker, "Edition")
            incompatible()
        subprocess.run([same, *options], check=True, timeout=180)
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, app) as result:
            assert winreg.QueryValueEx(result, "DisplayVersion")[0] == version
        assert winreg.QueryValueEx(marker, "Edition")[0] == product
        assert digest(db) == before
        print(product, "prior version registry fixture upgrade passed. Legacy marker absent:", product == "flex")
    except Exception:
        winreg.SetValueEx(registered, "DisplayVersion", 0, winreg.REG_SZ, version)
        winreg.SetValueEx(marker, "Edition", 0, winreg.REG_SZ, product)
        raise
