"""Verify the platform archive against the pinned upstream Electron release."""
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

VERSION = '45.8.2'
PLATFORMS = {
    'win32': ('win32-x64', '995589212d0daceb6e37e828dcc565765c343aba9bf2b7acbc4f912c8b1be3b3', 'electron.exe'),
    'linux': ('linux-x64', 'fac4e412c83c71d4fe78c098aba46486db84e76e7511bce28dfe914ee2c737a3', 'electron'),
    'darwin': ('darwin-arm64', '4b70082b29acbb746d1a0d4f20290ca7f988f2c07a29a2082b2b3b88bac79b1e',
               'Electron.app/Contents/MacOS/Electron'),
}


def prepare(work):
    target, sha, exe = PLATFORMS[sys.platform]
    assert platform.machine().lower() in (['arm64'] if sys.platform == 'darwin' else ['x86_64', 'amd64'])
    name = f'electron-v{VERSION}-{target}.zip'
    package = work / name
    if not package.exists():
        subprocess.run(['curl', '-fsSL', '--max-time', '150', '--retry', '1', '-o', package,
                        f'https://github.com/electron/electron/releases/download/v{VERSION}/{name}'], check=True)
    with package.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == sha
    runtime = work / 'SentriFace É Runtime'
    if sys.platform == 'win32':
        shutil.unpack_archive(package, runtime)
    elif sys.platform == 'darwin':
        subprocess.run(['ditto', '-x', '-k', package, runtime], check=True)
    else:
        subprocess.run(['unzip', '-q', package, '-d', runtime], check=True)
    info = dict(target=target, version=VERSION, sha256=sha, zip=package.stat().st_size,
                bytes=sum(f.stat().st_size for f in runtime.rglob('*') if f.is_file() and not f.is_symlink()))
    print(info)
    (work / 'evidence' / 'runtime.json').write_text(json.dumps(info))
    assert (runtime / exe).is_file()
    return runtime / exe


if __name__ == '__main__':
    prepare(Path(sys.argv[1]))
