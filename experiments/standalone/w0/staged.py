"""Executed by the staged CPython with isolated mode and site disabled."""
from pathlib import Path
import os
import sys

prefix = Path(os.environ['SFE_BUNDLE']).resolve()
app = Path(__file__).resolve().parent
assert sys.flags.isolated and sys.flags.no_site
assert app.parent == prefix.parent
assert Path(sys.executable).resolve().is_relative_to(prefix)
assert Path(sys.base_prefix).resolve() == prefix
sys.path[:] = [str(prefix / 'site'), str(app)] + [
    path for path in sys.path if Path(path).resolve().is_relative_to(prefix)
]
import sidecar  # noqa: E402
import cv2  # noqa: E402
import sqlcipher3  # noqa: E402
import onnxruntime  # noqa: E402
import keyring  # noqa: E402

for module in (sidecar, cv2, sqlcipher3, onnxruntime, keyring, sidecar.api_server):
    assert Path(module.__file__).resolve().is_relative_to(prefix.parent)
sidecar.start()
