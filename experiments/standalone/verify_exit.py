"""Verify that the test server observes owner EOF even without a window-close request."""
from pathlib import Path
import subprocess
import sys
import time

import psutil

from lab import HERE, lab


with lab() as env:
    with subprocess.Popen([Path(sys.argv[1]).resolve(), HERE / "exit_check.cjs"],
                          env=dict(env, SFE_CHECK="exit"), text=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as shell:
        if not any(line.strip() == "AT_GATE" for line in shell.stdout):
            raise RuntimeError("No test window")
        try:
            sidecars = [p for p in psutil.Process(shell.pid).children()
                        if any(Path(a).name == "sidecar.py" for a in p.cmdline())]
        finally:
            shell.stdin.write("exit\n")
            shell.stdin.flush()
        assert len(sidecars) == 1 and shell.wait(timeout=10) == 17
        child = sidecars[0]
        deadline = time.monotonic() + 10
        while child.is_running() and child.status() != psutil.STATUS_ZOMBIE:
            if time.monotonic() >= deadline:
                raise RuntimeError("Sidecar survived owner exit")
            time.sleep(0.05)
        print("PASS: synthetic sidecar stopped after owner exit")
