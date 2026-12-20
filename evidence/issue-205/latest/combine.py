"""Reproduce the #205 Windows integration at the renewed #204 head with an isolated index."""
import os
from pathlib import Path
import subprocess
import tempfile

base = "2c0ab2b44356406fa9ee401918e9182345c141f4"
coordinator = "762447b2807831414526092f1a6e9ada4708bc9b"
ui = "1906c69910ffedab010983d6c19a0df89cd6ab26"
if os.getenv("RECOVERY_DELTA") == "1":
    ui = "f9336a1c4c1236f1b3c08039f606da9e8b6c028b"
proof = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    env = dict(os.environ, GIT_INDEX_FILE=str(Path(folder) / "index"))
    def git(*args, payload=None):
        return subprocess.check_output(["git", *args], env=env, input=payload).strip().decode()

    def patch(path, *filters):
        git("apply", "--cached", *filters, "-", payload=path.read_bytes().replace(b"\r\n", b"\n"))

    git("read-tree", base)
    git("restore", "--staged", "--source=" + ui, "--", "src/sentriface", "frontend", "tests")
    git("restore", "--staged", "--source=" + coordinator, "--", "scripts/release_cut.py", "tests/test_release_cut.py")
    patch(proof / "after-203.patch")
    current = proof.parent / "issue-207"
    patch(current / "edition-backend.patch")
    patch(current / "edition-browser.patch")
    tests = git("diff", "--name-only", "2c75ce7383e539ad48340a53df2e626d7b574d5e", base, "--", "tests").splitlines()
    git("restore", "--staged", "--source=" + base, "--", *(test for test in tests if test != "tests/test_edition_browser.py"))
    tree = git("write-tree")
    print("Integration tree", tree)
    raw = ("tree " + tree + "\nparent " + base + "\n"
           "author Integration <integration@example.invalid> 1797745140 +0000\n"
           "committer Integration <integration@example.invalid> 1797745140 +0000\n\n"
           "Disposable #205 + #203 coordinator + updated #204 recognition screens (#207)\n")
    print("Integration commit", git("hash-object", "-w", "-t", "commit", "--stdin", payload=raw.encode()))
