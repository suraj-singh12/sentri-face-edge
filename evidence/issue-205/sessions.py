"""Run the installed native self-test against the exact same synthetic ONNX pair."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

from test_edition_browser import graph

base = Path(sys.argv[1]).resolve()
product = sys.argv[2]
assert product in {"edge", "flex"}
exe = base / product / "lifecycle" / "SentriFaceEdge.exe"
report = base / product / "external-sessions.json"
with tempfile.TemporaryDirectory(prefix="sentriface-release-self-test-") as directory:
    root = Path(directory)
    command = [exe, "--data-dir", root / "data", "--release-self-test", "--self-test-report", report]
    for i, role in enumerate(["detector", "recognizer"]):
        model = root / f"{role}.onnx"
        model.write_bytes(graph(i, 1))
        print(role, hashlib.sha256(model.read_bytes()).hexdigest())
        command.extend(["--self-test-" + role, model])
    subprocess.run(command, check=True, cwd=exe.parent, timeout=90)
    result = json.loads(report.read_bytes())
    assert result["status"] == result["external_model_session_acceptance"] == "PASS"
    assert result["edition"] == product
    print(product, hashlib.sha256(exe.read_bytes()).hexdigest(), "external sessions PASS")
