"""Run inside a disposable hosted job. Keep binary and unredacted material out of artifacts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from runtime import PLATFORMS, prepare

here = Path(__file__).resolve().parent
work = Path(os.environ['RUNNER_TEMP']) / 'w0'
out = work / 'evidence'
out.mkdir(parents=True, exist_ok=True)
python = sys.executable
windows = sys.platform == 'win32'
mac = sys.platform == 'darwin'


def run(*cmd, **kwargs):
    subprocess.run(cmd, check=True, **kwargs)


def provision():
    # Keep build and test dependencies in this job-specific environment.
    env = work / 'venv'
    run(python, '-m', 'venv', env)
    py = env / ('Scripts/python.exe' if windows else 'bin/python')
    run(py, '-m', 'pip', 'install', '--disable-pip-version-check', '-c', 'requirements-release.lock',
        '-e', '.[test]', 'playwright==1.66.1', 'psutil==7.2.2')
    run(py, '-m', 'pip', 'check')
    run('npm.cmd' if windows else 'npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund', cwd='frontend')
    run('node', here / 'ui.mjs', work)
    prepare(work)
    if sys.platform == 'linux':
        tools = work / 'tools'
        tools.mkdir()
        run('apt-get', 'download', 'gnome-keyring', 'libgcr-base-3-1', 'libgck-1-0', cwd=tools)
        for deb in tools.glob('*.deb'):
            run('dpkg-deb', '-x', deb, tools)


def execute():
    env = os.environ.copy()
    env['PYTHONUTF8'] = '1'
    py = work / 'venv' / ('Scripts/python.exe' if windows else 'bin/python')
    cmd = [py, here / 'ci.py', 'suite']
    if sys.platform == 'linux':
        tools = work / 'tools/usr'
        env['PATH'] = str(tools/'bin') + ':' + env['PATH']
        env['LD_LIBRARY_PATH'] = str(tools/'lib/x86_64-linux-gnu') + ':' + env.get('LD_LIBRARY_PATH', '')
        env['XDG_RUNTIME_DIR'] = tempfile.mkdtemp()
        cmd = ['dbus-run-session', '--', 'xvfb-run', '-a', '-s', '-screen 0 1440x1000x24 -nolisten tcp',
               'bash', '-ec', 'head -c32 /dev/urandom | base64 | gnome-keyring-daemon --unlock --components=secrets; exec "$@"',
               'w0', *cmd]
    run(*cmd, env=env)


def suite():
    binary = work / 'SentriFace É Runtime' / PLATFORMS[sys.platform][2]
    chrome = (r'C:\Program Files\Google\Chrome\Application\chrome.exe' if windows else
              '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' if mac else '/usr/bin/google-chrome')
    entry = [python, here / 'run.py', binary, work / 'desktop-ui', out]
    results = {}
    ordinary = [
        ('policy', ['node', '--test', here.parent/'policy.test.cjs'], 20),
        ('boundary', [python, here.parent/'verify_lab.py'], 70),
        ('workflow', [*entry, '--tests', 'register,screen,persist,logout,review,renderer,backend,parent,timeout,interrupt,persist,reference,reopen',
                      '--cycles', '3'], 300),
        ('paired', [*entry, '--rounds', '5', '--chrome', chrome], 300),
        ('previews', [python, here/'preview.py', out], 30),
    ]
    followup = [
        ('deep-path', [python, '-m', 'pytest', '-q', '--tb=no', 'tests/test_init_workflow.py',
                       '-k', 'deep_upload_check_review_and_cleanup'], 70),
        ('source-long', [*entry, '--tests', 'review,picker'], 120),
        ('source-short', [*entry, '--short', '--tests', 'review'], 70),
        ('extracted', [python, here/'target.py'], 700),
    ]
    targeted = [
        ('guarded', [*entry, '--tests', 'register,reference,reopen,review,draft,state,logout'], 175),
        ('paths', [python, '-m', 'pytest', '-q', '--tb=no', 'tests/test_init_workflow.py',
                   '-k', 'deep_upload_check_review_and_cleanup'], 70),
    ]
    for name, command, limit in (followup if windows else ordinary if mac else targeted):
        if not command:
            continue
        try:
            print('Running', name, flush=True)
            results[name] = subprocess.run(command, timeout=limit).returncode
        except subprocess.TimeoutExpired:
            results[name] = 'timeout'
        (out / 'checks.json').write_text(json.dumps(results))
        print(results, flush=True)
    records = [json.loads(s) for path in out.rglob('records.jsonl') for s in path.read_text().splitlines()]
    if any(results.values()) or not records or any(
            r.get('failed') or r.get('error') or r.get('live') or r.get('orphan')
            or r.get('logCheck', {}).get('matches')
            or any(phase['urlToken'] or phase['external'] for phase in r.get('net', {}).values())
            for r in records):
        raise SystemExit(1)


if __name__ == '__main__':
    {'provision': provision, 'execute': execute, 'suite': suite}[sys.argv[1]]()
