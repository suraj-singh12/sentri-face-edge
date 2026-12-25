"""Disposable synthetic-only source launcher. Use a disposable OS account."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


@contextmanager
def lab(parent=None):
    with tempfile.TemporaryDirectory(prefix="sfe-lab-", dir=parent) as tmp:
        root = Path(tmp).resolve()
        (root / ".synthetic").touch()
        (root / "profile").mkdir()
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("SENTRIFACE_", "ELECTRON_", "NODE_", "SFE_"))}
        env.update(SFE_LAB=str(root), SFE_PYTHON=sys.executable,
                   SENTRIFACE_DATA_DIR=str(root / "library"),
                   SENTRIFACE_MODEL_DIR=str(root / "library" / "models"))
        yield env


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("electron", type=Path)
    parser.add_argument("--twice", action="store_true", help="test second launch after startup")
    args = parser.parse_args()
    with lab() as env:
        command = [args.electron.resolve(), HERE / "main.cjs"]
        with subprocess.Popen(command, env=env) as proc:
            if args.twice:
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    subprocess.run(command, env=env, check=True)
            sys.exit(proc.wait())
