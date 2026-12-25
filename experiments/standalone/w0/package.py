"""Create a disposable, UNLICENSED FOR DISTRIBUTION synthetic application. Never upload the ZIP."""
import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from runtime import PLATFORMS

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WIN = sys.platform == 'win32'
MAC = sys.platform == 'darwin'
SKIP = shutil.ignore_patterns('__pycache__', '*.pyc', 'site-packages', 'idlelib', 'ensurepip', 'test',
                              'tests', 'tkinter', 'turtledemo', 'config-*', 'lib2to3', 'venv')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def python_runtime(prefix, ui):
    base = Path(sys.base_prefix)
    assert sys.version_info[:2] == (3, 12) and sys.prefix != sys.base_prefix
    prefix.mkdir()
    if WIN:
        for f in [base/'python.exe', *base.glob('*.dll'), base/'LICENSE.txt']:
            shutil.copy2(f, prefix)
        for folder in ('Lib', 'DLLs'):
            shutil.copytree(base/folder, prefix/folder, ignore=SKIP)
    else:
        (prefix/'bin').mkdir()
        shutil.copy2(base/'bin/python3.12', prefix/'bin')
        shutil.copytree(base/'lib/python3.12', prefix/'lib/python3.12', ignore=SKIP)
        for f in (base/'lib').glob('libpython3.12*.so*'):
            shutil.copy2(f, prefix/'lib')
    site = prefix/'site'
    libs = Path(sysconfig.get_path('purelib'))
    assert libs.resolve().is_relative_to(Path(sys.prefix).resolve())
    skip = {'pip', 'setuptools', 'wheel', 'pytest', 'pluggy', 'iniconfig', 'pygments', 'playwright',
            'pyee', 'greenlet', 'sentriface-edge', 'psutil'}
    inventory = {}
    for dist in metadata.distributions(path=[str(libs)]):
        name = dist.metadata['Name']
        if name.lower() in skip:
            continue
        inventory[name] = dist.version
        for item in dist.files or ():
            path = Path(item.locate()).resolve()
            if not path.is_relative_to(libs.resolve()) or path.suffix in ('.pyc', '.pth', '.onnx') or path.name == 'direct_url.json':
                continue
            target = site / path.relative_to(libs.resolve())
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(path, target)
    # Only tracked Python modules, no application data or local configuration.
    files = subprocess.check_output(['git', 'ls-files', 'src/sentriface/*.py'], cwd=REPO, text=True)
    for item in files.splitlines():
        dest = site / Path(item).relative_to('src')
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO/item, dest)
    shutil.copytree(ui, site/'sentriface/ui_static')
    assert not any(p.suffix.lower() in {'.db', '.onnx', '.key', '.pfx', '.lic'} for p in site.rglob('*'))
    return inventory


def stage(runtime, ui, root):
    shutil.copytree(runtime, root, symlinks=True)
    (root/PLATFORMS[sys.platform][2]).rename(root/('SentriLab.exe' if WIN else 'SentriLab'))
    resources = root/'resources'
    (resources/'default_app.asar').unlink()
    app = resources/'app'
    (app/'w0').mkdir(parents=True)
    for name in ('main.cjs', 'policy.cjs', 'sidecar.py', 'journey.js'):
        shutil.copy2(HERE.parent/name, app)
    for name in ('check.cjs', 'actions.js'):
        shutil.copy2(HERE/name, app/'w0')
    for name in ('bundled.cjs', 'staged.py'):
        shutil.copy2(HERE/name, app)
    (app/'package.json').write_text(json.dumps(dict(name='sfe-w0-lab', version='0.0.0', main='bundled.cjs')))
    shutil.copy2(REPO/'LICENSE', app)
    packages = python_runtime(resources/'python', ui)
    return packages


def build(work, runtime, out):
    assert not MAC, 'Relocatable Mac runtime and bundle identity need separate qualification'
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    root = work/'install'
    inventory = stage(runtime, work/'desktop-ui', root)
    archive = work/'W0-UNSIGNED-LAB.zip'
    files = [f for f in root.rglob('*') if f.is_file()]
    assert not any(f.is_symlink() for f in files)
    names = [f for f in files if f.suffix.lower() in ('.exe', '.dll', '.pyd', '.so') or (not WIN and os.access(f, os.X_OK))]
    info = dict(python=sys.version.split()[0], packages=inventory, files=len(files),
                bytes=sum(f.stat().st_size for f in files),
                binaries={f.relative_to(root).as_posix(): sha(f) for f in names})
    with ZipFile(archive, 'x', ZIP_DEFLATED, compresslevel=2) as z:
        for f in files:
            z.write(f, f.relative_to(root))
    info.update(sha256=sha(archive), zip=archive.stat().st_size)
    (out/'unsigned.json').write_text(json.dumps(info, indent=2))
    print('W0INVENTORY', json.dumps({k: v for k, v in info.items() if k != 'binaries'}), flush=True)
    import base64
    import zlib
    hashes = base64.b64encode(zlib.compress(json.dumps(info['binaries']).encode())).decode('ascii')
    for offset in range(0, len(hashes), 3000):
        print('W0HASH', offset, hashes[offset:offset+3000])
    print('Unsigned ephemeral lab', info['sha256'], info['zip'], info['bytes'], flush=True)
    shutil.rmtree(root)
    # Extract into a fresh directory. Restore executable bits from our own archive.
    target = Path(tempfile.mkdtemp(dir=work, prefix='Fresh É ')) / 'SentriFace W0'
    with ZipFile(archive) as z:
        for member in z.infolist():
            f = Path(z.extract(member, target))
            if not WIN:
                f.chmod(member.external_attr >> 16)
    for name, expected in info['binaries'].items():
        assert sha(target/name) == expected
    return target / ('SentriLab.exe' if WIN else 'SentriLab')


def test(work, runtime, out):
    exe = build(work, runtime, out)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('PYTHON', 'NODE_', 'VIRTUAL_ENV', 'ELECTRON_'))}
    env['PATH'] = os.path.join(os.environ['SystemRoot'], 'System32') if WIN else '/usr/bin:/bin'
    env.pop('LD_LIBRARY_PATH', None)
    # The measurement driver is external to the package. Sanitize the app environment in run.py.
    cmd = [sys.executable, HERE/'run.py', exe, work/'desktop-ui', out, '--bundle',
           '--tests', 'register,review,persist,logout']
    if WIN and os.environ.get('GITHUB_ACTIONS') == 'true':
        cmd = ['pwsh', '-NoProfile', '-File', HERE/'contain.ps1', exe.parent, sys.executable,
               HERE/'run.py', work/'desktop-ui', out]
    subprocess.run(cmd, check=True, cwd=work, env=dict(os.environ, W0_SAFE_PATH=env['PATH']), timeout=300)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('work', type=Path)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    test(args.work.resolve(), args.runtime.resolve(), args.out.resolve())
