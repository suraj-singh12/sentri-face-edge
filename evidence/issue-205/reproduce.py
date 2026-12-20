"""Run inside a clean clone after fetching the #205 branch. Recreates the disposable commit only."""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
base = '8ed5254ad58097326126db1b3335c02e4e3c0a80'
repo = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
with tempfile.TemporaryDirectory() as scratch:
    env = dict(os.environ, GIT_INDEX_FILE=str(Path(scratch) / 'index'))

    def git(*args, data=None):
        return subprocess.check_output(['git', *args], cwd=repo, env=env, input=data).strip()

    git('read-tree', base)
    git('apply', '--cached', '--whitespace=nowarn', '-',
        data=(root / 'integration-final.patch').read_bytes().replace(b'\r\n', b'\n'))
    tree = git('write-tree')
    assert tree == b'46293089f3c0acf690b15c5f8451d88b272cf7d8'
    raw = (root / 'refreshed/integration-commit.txt').read_bytes().replace(b'\r\n', b'\n')
    raw = raw.replace(b'PARENT_AUTHOR', git('show', '-s', '--format=%an <%ae>', base))
    commit = git('hash-object', '-w', '-t', 'commit', '--stdin', data=raw)
    assert commit == b'6af119019b1d330358c9d2c93b9f46113d3b6742'
    print('Verified disposable commit', commit.decode(), 'tree', tree.decode())
