"""Bounded CI driver for public, synthetic Phase 2 checks. No product build."""
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from importlib.metadata import version
from pathlib import Path

import cv2
import onnxruntime as ort
import psutil
from sqlcipher3 import dbapi2 as sql

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "hosted-output"
OUT.mkdir(exist_ok=True)
os.environ["P2_REPORT"] = str(OUT)
failures = []
lanes = {}


def save(name, value):
    text = json.dumps(value, sort_keys=True)
    (OUT / (name + ".json")).write_text(text + "\n", encoding="utf-8")
    print("P2", name, text, flush=True)


def host():
    db = sql.connect(":memory:")
    try:
        cipher = db.execute("pragma cipher_version").fetchone()[0]
    finally:
        db.close()
    memory = psutil.virtual_memory()
    arch = platform.machine().lower()
    packages = ["opencv-python-headless", "onnxruntime", "numpy", "sqlcipher3",
                "pytest", "playwright", "psutil"]
    save("host", dict(revision=os.environ["GITHUB_SHA"], os=platform.platform(),
                      arch=arch, runner_arch=os.environ.get("RUNNER_ARCH"),
                      python=platform.python_version(), cpu=os.cpu_count(),
                      total_mib=memory.total // 1048576, available_mib=memory.available // 1048576,
                      cipher=cipher, providers=ort.get_available_providers(), cv=cv2.__version__,
                      versions={p: version(p) for p in packages}))
    assert sys.version_info[:2] == (3, 12)
    assert arch in ({"arm64"} if sys.platform == "darwin" else {"amd64", "x86_64"})
    assert "CPUExecutionProvider" in ort.get_available_providers() and cipher


def suite(name, targets, cwd=ROOT, extra=None):
    with tempfile.TemporaryDirectory() as temp:
        report = Path(temp) / "result.xml"
        env = dict(os.environ, PYTHONPATH=str(cwd / "src"), P2_SUITE=name)
        if extra:
            env.update(extra)
        cmd = [sys.executable, "-m", "pytest", "-q", "--tb=short", "--disable-warnings",
               "--junitxml", str(report), "--basetemp", str(Path(temp) / "t"), *targets]
        print("P2 suite", name, *targets, flush=True)
        result = subprocess.run(cmd, cwd=cwd, env=env, text=True, encoding="utf-8",
                                errors="replace", capture_output=True)
        counts = dict(passed=0, skipped=0, failed=0, errors=0)
        nonpass = []
        modules = {}
        if report.exists():
            for case in ET.parse(report).iter("testcase"):
                state = next((s for s in ("failure", "error", "skipped") if case.find(s) is not None), None)
                counts[{None: "passed", "failure": "failed", "error": "errors", "skipped": "skipped"}[state]] += 1
                module = case.get("classname", "").removeprefix("tests.").split(".")[0]
                if state is None:
                    modules[module] = modules.get(module, 0) + 1
                if state:
                    label = case.get("name", "").split("[")[0]
                    nonpass.append([label, state])
                    if state != "skipped":
                        # No raw trace, parameters, media, SQL, request bodies or paths.
                        frames = re.findall(r"([\w-]+\.py):(\d+)", case.find(state).text or "")
                        kind = re.findall(r"\b[A-Za-z]+(?:Error|Exception)\b", case.find(state).get("message", ""))
                        print("P2 failure", name, label, frames[-5:], kind[:3])
        save(name, dict(**counts, nonpass=nonpass, exit=result.returncode, passed_by_module=modules))
        lanes[name] = dict(**counts, exit=result.returncode)
        if result.returncode or not counts["passed"]:
            failures.append(name)


def edge_batches(dev):
    """Real Edge uploads through the native legacy link on both trees (#199, #220)."""
    helper = {"P2_LINK": str(Path(os.environ["RUNNER_TEMP"]) / "phase2-link.exe")}
    for lane, checkout in (("edge_original", ROOT), ("edge_dev", dev)):
        suite(lane, [test + "::test_edge_legacy_batch"], checkout, extra=helper)
        result = OUT / (lane + "-batch.json")
        if result.is_file():
            print("P2", result.stem, result.read_text(encoding="utf-8").strip())


def expected_lanes(scope):
    if scope == "edge":
        return ["edge_original", "edge_dev"]
    names = ["research", "behavior"] if scope == "focused" else ["complete", "browser", "behavior", "lifecycle"]
    if sys.platform == "win32":
        names += ["legacy_original", "legacy_dev"]
        if scope == "full":
            names += ["original", "corrected", "dev_regression", "edge_original", "edge_dev"]
    return names


def consolidate(scope):
    """One record per host: every expected lane ran on this exact revision."""
    expected = expected_lanes(scope)
    missing = [name for name in expected if name not in lanes]
    totals = {key: sum(lane[key] for lane in lanes.values())
              for key in ("passed", "skipped", "failed", "errors")}
    save("consolidated", dict(revision=os.environ["GITHUB_SHA"], scope=scope, platform=sys.platform,
                              expected=expected, missing=missing, lanes=lanes, totals=totals,
                              failures=list(failures), green=not missing and not failures))
    if missing:
        failures.append("missing lanes " + ",".join(missing))


host()
scope = os.environ.get("P2_SCOPE", "full")
test = "tests/hosted_phase2.py"
if scope == "edge":
    assert sys.platform == "win32"
    dev = ROOT / ".comparison"
    assert (dev / "requirements-release.lock").read_bytes() == (ROOT / "requirements-release.lock").read_bytes()
    shutil.copyfile(ROOT / test, dev / test)
    edge_batches(dev)
    consolidate(scope)
    raise SystemExit(1 if failures else 0)
summary = ROOT / ".aggregate/evidence/phase-2/p2.2-p2.3/2026-12-21-windows-consolidated/summary.json"
if summary.is_file() and hashlib.sha256(summary.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == (
        "7db74da51aa60b1d3f99fc806b4317d25e4569587bdad8a98d2e006c2a2c99fb"):
    os.environ["SENTRIFACE_PHASE2_SUMMARY"] = str(summary)
else:
    failures.append("missing or changed public summary")
full = scope != "focused"
if full:
    # The default collection is every tests/test_*.py module, a superset of the
    # earlier research and storage selections. Opt-in browser cases run below.
    suite("complete", ["tests"], extra={"SENTRIFACE_BROWSER_SMOKE": ""})
    # The real-pair Phase 2 browser test needs private weights and stays skipped in complete.
    browser = ["tests/test_phase2_parity.py::test_check_photo_primary_suggestion_and_browse"]
    if sys.platform.startswith("linux"):
        # Same browser files as the dev CI smoke job.
        browser += ["tests/test_browser_smoke.py", "tests/test_browser_operator_flows.py"]
    else:
        browser += [
            "tests/test_browser_smoke.py::test_operator_workflows_smoke",
            "tests/test_browser_smoke.py::test_discard_session_asks_first_and_stays_until_confirmed",
            "tests/test_browser_smoke.py::test_nested_folder_upload_suggests_one_encounter_per_subfolder",
            "tests/test_browser_operator_flows.py::test_check_low_quality_photo_retains_operator_choice",
            "tests/test_browser_operator_flows.py::test_cancel_check_drops_late_result_and_releases_its_staging",
            "tests/test_browser_operator_flows.py::test_clicking_a_face_in_a_shared_queue_group_stages_only_that_face",
        ]
    suite("browser", browser)
else:
    suite("research", ["tests/test_phase2_" + s + ".py" for s in (
        "checkout", "historical", "validation", "comparison", "funnel", "independent", "archive_audit",
        "followup_report", "models", "parity", "reset"
    )] + ["tests/test_verify_baseline_bundle.py", "tests/test_independent_intake.py",
          "tests/test_windows_path_depth_probe.py"])
suite("behavior", [test, "-k", "not windows_matrix and not lifecycle and not legacy_link and not edge_legacy_batch"])
if full:
    suite("lifecycle", [test + "::test_lifecycle"])
if sys.platform == "win32":
    dev = ROOT / ".comparison"
    if dev.is_dir():
        assert (dev / "requirements-release.lock").read_bytes() == (ROOT / "requirements-release.lock").read_bytes()
        shutil.copyfile(ROOT / test, dev / test)
        helper = {"P2_LINK": str(Path(os.environ["RUNNER_TEMP"]) / "phase2-link.exe")}
        suite("legacy_original", [test + "::test_legacy_link"], extra=helper)
        suite("legacy_dev", [test + "::test_legacy_link"], dev, extra=helper)
    else:
        failures.append("missing dev checkout")
if sys.platform == "win32" and full:
    sys.path.insert(0, str(ROOT / "scripts"))
    import windows_path_depth_probe as probe
    with tempfile.TemporaryDirectory() as sandbox:
        save("probe", dict(enabled=probe.long_paths_enabled(), boundary=probe.failing_depth(),
                           rows=[probe.exercise(sandbox, n) for n in (0, 108, 109, 130)]))
    suite("original", [test + "::test_windows_matrix"])
    if dev.is_dir():
        suite("corrected", [test + "::test_windows_matrix"], dev)
        suite("dev_regression", ["tests/test_init_workflow.py", "-k", "deep_upload_check_review_and_cleanup"], dev)
        edge_batches(dev)
    else:
        failures.append("missing dev checkout")
consolidate(scope)
for path in sorted(OUT.glob("*.json")):
    if path.stem.endswith("-boundary") or path.stem in ("metrics", "enrollment", "restart", "original-paths", "corrected-paths") or path.stem.startswith("policy-"):
        print("P2", path.stem, path.read_text(encoding="utf-8").strip())
if failures:
    raise SystemExit("Failed: " + ", ".join(failures))
