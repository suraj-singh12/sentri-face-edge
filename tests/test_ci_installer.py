import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('installer', ROOT / 'scripts/prepare_ci_installer.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

@pytest.fixture
def candidate(tmp_path, monkeypatch):
    (tmp_path / 'src/sentriface').mkdir(parents=True)
    (tmp_path / 'src/sentriface/_version.py').write_text('APP_VERSION = "2.0.0"')
    directory = tmp_path / 'dist/windows-x64/2.0.0'
    directory.mkdir(parents=True)
    name = 'SentriFaceEdge-2.0.0-Commercial-x64.exe'
    (directory / name).write_bytes(b'controlled installer fixture')
    digest = hashlib.sha256((directory / name).read_bytes()).hexdigest()
    (directory / (name + '.sha256')).write_text(f'{digest}  {name}\n')
    (directory / 'artifact-inspection-commercial.json').write_text(json.dumps(dict(status='PASS', version='2.0.0', expected_architecture='AMD64', installer=dict(path=name, sha256=digest, architecture='AMD64', size=(directory / name).stat().st_size))))
    (directory / (name + '.provenance.json')).write_text(json.dumps(dict(commit='a'*40, version='2.0.0', working_tree_clean=True, development_build=True, authenticode_signed=False, variant="Commercial", artifacts=[dict(kind='installer', name=name, sha256=digest, size=(directory / name).stat().st_size)])))
    monkeypatch.setattr(mod.subprocess, 'check_output', lambda args, **kwargs: 'a'*40 if args[1] == 'rev-parse' else '')
    return tmp_path, directory, name, digest


def test_validated_artifact_only(candidate):
    root, directory, name, digest = candidate
    (directory / 'private.onnx').write_bytes(b'secret')
    assert mod.prepare(root) == name
    out = root / 'qa-fixtures/installer-public'
    assert {p.name for p in out.iterdir()} == {name, name + '.sha256', 'manifest-commercial.json'}
    assert json.loads((out / 'manifest-commercial.json').read_text())['sha256'] == digest


def test_generated_frontend_change_is_recorded(candidate, monkeypatch):
    root, directory, name, _ = candidate
    path = directory / (name + '.provenance.json')
    obj = json.loads(path.read_text())
    obj['working_tree_clean'] = False
    path.write_text(json.dumps(obj))
    monkeypatch.setattr(mod.subprocess, 'check_output', lambda args, **kwargs:
                        'a'*40 if args[1] == 'rev-parse' else ' M src/sentriface/ui_static/index.html\n')
    mod.prepare(root)
    manifest = json.loads((root / 'qa-fixtures/installer-public/manifest-commercial.json').read_text())
    assert manifest['working_tree_clean'] is False
    assert manifest['generated_frontend_changed'] is True


@pytest.mark.parametrize('status', [' M src/sentriface/core.py\n', '?? secret.txt\n',
                                    'R  src/sentriface/ui_static/a -> secret.txt\n'])
def test_unexpected_dirty_tree_is_refused(candidate, monkeypatch, status):
    root, directory, name, _ = candidate
    path = directory / (name + '.provenance.json')
    obj = json.loads(path.read_text())
    obj['working_tree_clean'] = False
    path.write_text(json.dumps(obj))
    monkeypatch.setattr(mod.subprocess, 'check_output', lambda args, **kwargs:
                        'a'*40 if args[1] == 'rev-parse' else status)
    with pytest.raises(ValueError, match='Unexpected source tree'):
        mod.prepare(root)

@pytest.mark.parametrize('mutation', ['missing', 'checksum', 'ambiguous', 'ambiguous-extra', 'inspection', 'revision', 'dirty'])
def test_invalid_artifact_refused(candidate, mutation):
    root, directory, name, _ = candidate
    if mutation == 'missing': (directory / name).unlink()
    elif mutation == 'checksum': (directory / (name + '.sha256')).write_text('0'*64 + '  ' + name)
    elif mutation == 'ambiguous': (directory / 'SentriFaceEdge-2.0.0-Commercial-x64.exe').write_bytes(b'x')
    elif mutation == 'ambiguous-extra': (directory / 'SentriFaceEdge-9.9.9-Commercial-x64.exe').write_bytes(b'x')
    elif mutation == 'inspection': (directory / 'artifact-inspection-commercial.json').write_text('{"status":"FAIL"}')
    else:
        path = directory / (name + '.provenance.json')
        obj = json.loads(path.read_text())
        if mutation == 'revision': obj['commit'] = 'b'*40
        else: obj['working_tree_clean'] = False
        path.write_text(json.dumps(obj))
    with pytest.raises((ValueError, FileNotFoundError)):
        mod.prepare(root)
    assert not (root / 'qa-fixtures/installer-public').exists()


def test_workflow_gates_installer_but_not_failure_reports():
    workflow = (ROOT / '.github/workflows/ci.yml').read_text()
    assert "if: success() && steps.package.outcome == 'success'" in workflow
    assert 'qa-fixtures/installer-public/*\n' not in workflow
    assert 'qa-fixtures/installer-public/SentriFaceEdge-*-Commercial-x64.exe\n' not in workflow
    assert 'qa-fixtures/installer-public/SentriFaceEdge-*-Commercial-x64.exe.sha256' in workflow
    assert '.github/actions/windows-acceptance' in workflow
    assert 'dist/windows-x64/2.0.0/*' not in workflow
    assert workflow.count('if: always()') == 6
    action = (ROOT / '.github/actions/windows-acceptance/action.yml').read_text()
    assert 'exit $LASTEXITCODE' in action
    package = (ROOT / 'scripts/ci_package_windows.ps1').read_text()
    assert 'inspect_installed_variant.ps1' in package
    assert 'installed-inspection-commercial.json' in package
    assert '"-ExactCleanCommercial"' in package
    release = (ROOT / '.github/workflows/release-candidates.yml').read_text()
    candidate, evidence = release.split('- name: Upload exact candidate acceptance evidence')
    assert 'dist/windows-x64/*/checksums.sha256' in candidate
    assert 'dist/windows-x64/*/SentriFaceEdge-*-Commercial-x64.exe\n' not in candidate
    assert 'dist/windows-x64/*/commercial-payload.json\n' in candidate
    assert 'qa-fixtures/installer-public/' not in candidate
    assert 'packaging-acceptance.json' in evidence
    assert 'installed-inspection-commercial.json' in release
    for path in (ROOT / '.github/workflows').glob('*.yml'):
        for line in path.read_text().splitlines():
            assert not line.strip().endswith('Commercial-x64.exe')
            assert not line.strip().endswith('engineering-provenance.json')
    assert 'build.log' not in release
    assert 'build-transcript.txt' not in release

@pytest.mark.parametrize('stage,description', [
    ('installer-evidence', 'Verify installer publication inputs'),
    ('installer-upload', 'Upload Windows qualification evidence'),
])
def test_publication_failures_are_identified(stage, description, tmp_path):
    spec = importlib.util.spec_from_file_location('ci_report_installer_test', ROOT / 'scripts/ci_report.py')
    reporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reporter)
    report = reporter.make_report('windows-package', 'failure', {stage: {'outcome': 'failure'}}, private=tmp_path)
    assert report['outcome'] == 'FAILED'
    assert report['failures'][0]['description'] == description
    assert report['failures'][0]['category'] == 'unknown'
