"""Follow-up qualifications on a disposable Windows runner."""
import os
from pathlib import Path
import subprocess
import sys

from package import build

here = Path(__file__).resolve().parent
work = Path(os.environ['RUNNER_TEMP']) / 'w0'
out = work / 'evidence' / 'packaged'
out.mkdir(parents=True, exist_ok=True)
binary = build(work, work/'SentriFace É Runtime', out)
safe = os.path.join(os.environ['SystemRoot'], 'System32')
entry = [sys.executable, here/'run.py', binary, work/'desktop-ui', out, '--bundle']
chrome = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
env = dict(os.environ, W0_SAFE_PATH=safe)
checks = []
for flags in [
    ['--rounds', '3', '--chrome', chrome],
    ['--tests', 'register,reference,reopen,review,renderer,backend,parent,timeout,interrupt,persist'],
]:
    checks.append(subprocess.run([*entry, *flags], env=env, cwd=work, timeout=300).returncode)
subprocess.run([sys.executable, here/'preview.py', out], check=True)
sys.exit(int(any(checks)))
