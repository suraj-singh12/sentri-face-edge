"""Select a validated unsigned installer and publish only minimal provenance."""
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prepare(root=ROOT, edition="edge"):
    version = runpy.run_path(str(root / 'src/sentriface/_version.py'))['APP_VERSION']
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('Invalid release version')
    if edition not in ("edge", "flex"):
        raise ValueError("Unsupported installer edition")
    flex = edition == "flex"
    directory = root / ("dist/flex/windows-x64" if flex else "dist/windows-x64") / version
    variant = os.environ.get('SENTRIFACE_CI_VARIANT', 'Commercial')
    if variant != 'Commercial':
        raise ValueError('Unsupported installer variant')
    stem = "SentriFaceEdgeFlex" if flex else "SentriFaceEdge"
    name = f"{stem}-{version}-x64.exe"
    candidates = list(directory.glob('*.exe'))
    if len(candidates) != 1 or candidates[0].name != name:
        raise ValueError(f'Expected exactly one {variant} candidate installer')
    installer = directory / name
    checksum = directory / (name + '.sha256')
    inspection = json.loads((directory / f'artifact-inspection-{variant.lower()}.json').read_text(encoding='utf8'))
    provenance = json.loads((directory / (name + '.provenance.json')).read_text(encoding='utf8'))
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    digest = hashlib.sha256(installer.read_bytes()).hexdigest()
    expected = checksum.read_text(encoding='ascii').strip()
    if expected != f'{digest}  {name}':
        raise ValueError('Installer checksum mismatch')
    item = inspection.get('installer') or {}
    artifacts = [a for a in provenance.get('artifacts', []) if a.get('kind') == 'installer']
    if (inspection.get('status') != 'PASS' or inspection.get('version') != version
        or inspection.get('expected_architecture') != 'AMD64' or item.get('path') != name
        or item.get('sha256') != digest or item.get('architecture') != 'AMD64'
        or item.get('size') != installer.stat().st_size):
        raise ValueError('Release inspection does not match the exact AMD64 installer')
    if provenance.get("edition") != edition:
        raise ValueError("Release provenance edition mismatch")
    if provenance.get('commit') != sha or provenance.get('version') != version:
        raise ValueError('Release provenance commit or version does not match checkout')
    clean = provenance.get('working_tree_clean')
    if clean not in (True, False) or not isinstance(clean, bool):
        raise ValueError('Release provenance has no source tree status')
    status = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=root, text=True).splitlines()
    if clean != (not status):
        raise ValueError('Release provenance source tree status changed')
    if any(line[:2] not in (' M', 'M ', 'MM') or
           not line[3:].replace('\\', '/').startswith('src/sentriface/ui_static/') for line in status):
        raise ValueError('Unexpected source tree changes outside generated frontend assets')
    if provenance.get('development_build') is not True or provenance.get('authenticode_signed') is not False or provenance.get('variant') != variant:
        raise ValueError('Release provenance is not an unsigned engineering candidate')
    if (len(artifacts) != 1 or artifacts[0].get('name') != name
        or artifacts[0].get('sha256') != digest or artifacts[0].get('size') != installer.stat().st_size):
        raise ValueError('Release provenance installer identity, size or hash mismatch')
    output = root / ("qa-fixtures/installer-flex" if flex else "qa-fixtures/installer-public")
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(installer, output / name)
    shutil.copyfile(checksum, output / (name + '.sha256'))
    (output / f'manifest-{variant.lower()}.json').write_text(json.dumps({'schema_version': 1, 'commit': sha,
        'variant': variant, 'installer': name, 'sha256': digest, 'classification': 'unsigned engineering candidate',
        'working_tree_clean': clean, 'generated_frontend_changed': bool(status)}, indent=2) + '\n', encoding='utf8')
    return name


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--edition", choices=["edge", "flex"], default="edge")
    edition = parser.parse_args().edition
    name = prepare(edition=edition)
    folder = "installer-flex" if edition == "flex" else "installer-public"
    variant = os.environ.get('SENTRIFACE_CI_VARIANT', 'Commercial')
    manifest = json.loads((ROOT / f'qa-fixtures/{folder}/manifest-{variant.lower()}.json').read_text(encoding='utf8'))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf8') as output:
            output.write(f'installer={name}\nchecksum={name}.sha256\n')
    print('Validated installer:', name)
    print('Installer SHA-256:', manifest['sha256'])
