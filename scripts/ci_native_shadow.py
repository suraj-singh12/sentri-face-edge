"""Record full pytest execution and compare a proposed native selection.

The plugin does not deselect tests. Unsupported scope and unclassified,
changed, or unfamiliar test identities count as required.
"""
from __future__ import annotations

from collections import Counter
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "tests/fixtures/ci-native-inventory.json"
REPORT = ROOT / "qa-fixtures/ci-public/native-shadow.json"
TEST_ID = re.compile(r"tests/[A-Za-z0-9_/.-]+\.py(?:::[A-Za-z0-9_.]+)+\Z")
OUTCOME_PRIORITY = {
    "not-run": 0, "passed": 1, "expected-failure": 2, "marked-skip": 3,
    "unexplained-skip": 4, "failed": 5, "setup-or-teardown-failed": 6,
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def identity(node):
    name = node.split("[", 1)[0]
    return {
        "name": name if TEST_ID.fullmatch(name) else None,
        "id_sha256": hashlib.sha256(node.encode("utf-8")).hexdigest(),
    }


def tracked_blobs():
    entries = git("ls-tree", "-rz", "HEAD", "tests").split("\0")
    result = {}
    for entry in entries:
        if entry:
            metadata, path = entry.split("\t", 1)
            mode, kind, oid = metadata.split()
            if mode == "100644" and kind == "blob":
                result[path] = oid
    return result


def proposed_class(node, blobs, modules):
    name = node["name"]
    if name is None:
        return "G"
    path = name.split("::", 1)[0]
    entry = modules.get(path)
    if not entry or entry.get("blob") != blobs.get(path):
        return "G"
    group = entry["class"]
    if group == "A" and node["id_sha256"] not in entry["nodes"]:
        return "G"
    return group


def runner_label(name):
    value = os.getenv(name, "")
    return value if re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", value) else None



def runtime_packages():
    result = {}
    for package in ("pytest", "sqlcipher3", "onnxruntime", "opencv-python-headless", "cryptography", "sentriface-edge"):
        try:
            value = version(package)
        except PackageNotFoundError:
            value = ""
        result[package] = value if re.fullmatch(r"[0-9A-Za-z+.!-]{1,64}", value) else None
    return result


def outcome_for(report, declared_reasons):
    if report.failed:
        return "failed" if report.when == "call" else "setup-or-teardown-failed"
    if report.skipped:
        if hasattr(report, "wasxfail"):
            return "expected-failure"
        detail = report.longrepr
        reason = detail[2].removeprefix("Skipped: ") if isinstance(detail, tuple) and len(detail) == 3 else None
        return "marked-skip" if reason in declared_reasons else "unexplained-skip"
    if report.when == "call":
        return "passed"
    return "not-run"


def declared_skip_reasons(item):
    reasons = {
        marker.kwargs["reason"] for marker in item.iter_markers()
        if marker.name in {"skip", "skipif"} and isinstance(marker.kwargs.get("reason"), str)
    }
    # unittest TestCase methods/classes declare skips via attributes rather
    # than through the pytest marker collection.
    for declaration in (getattr(item, "obj", None), getattr(item, "cls", None)):
        if getattr(declaration, "__unittest_skip__", False):
            why = getattr(declaration, "__unittest_skip_why__", None)
            if isinstance(why, str):
                reasons.add(why)
    return reasons


class Recorder:
    def __init__(self):
        self.nodes = {}
        self.skip_reasons = {}
        self.deselected = 0
        self.collection_errors = 0
        self.collection_skips = 0
        self.eligible = os.environ.get("CI_NATIVE_SHADOW") == "eligible-frontend"
        self.clean_source = not git("status", "--porcelain", "--untracked-files=no")
        self.modules = json.loads(INVENTORY.read_text(encoding="utf-8"))
        self.blobs = tracked_blobs()

    def pytest_collection_finish(self, session):
        for item in session.items:
            node = identity(item.nodeid)
            group = proposed_class(node, self.blobs, self.modules)
            # macOS and Windows results are observed in full regardless of this proposal.
            would_include = (not self.eligible or sys.platform not in {"darwin", "win32"} or group != "A")
            self.skip_reasons[item.nodeid] = declared_skip_reasons(item)
            self.nodes[item.nodeid] = {
                **node, "class": group, "proposed_native_selection": would_include,
                "outcome": "not-run",
            }

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors += 1
        if report.skipped:
            self.collection_skips += 1

    def pytest_deselected(self, items):
        self.deselected += len(items)

    def pytest_runtest_logreport(self, report):
        if report.nodeid in self.nodes:
            node = self.nodes[report.nodeid]
            current = outcome_for(report, self.skip_reasons[report.nodeid])
            if OUTCOME_PRIORITY[current] > OUTCOME_PRIORITY[node["outcome"]]:
                node["outcome"] = current

    def pytest_sessionfinish(self, session, exitstatus):
        result = {
            "contract": "sentriface.native-test-shadow",
            "version": 1,
            "commit": git("rev-parse", "HEAD"),
            "tree": git("rev-parse", "HEAD^{tree}"),
            "platform": sys.platform,
            "architecture": platform.machine(),
            "python": platform.python_version(),
            "runtime_packages": runtime_packages(),
            "clean_source": self.clean_source,
            "runner_image": runner_label("ImageOS"),
            "runner_image_version": runner_label("ImageVersion"),
            "run_id": int(os.environ["GITHUB_RUN_ID"]) if os.getenv("GITHUB_RUN_ID", "").isdecimal() else None,
            "run_attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]) if os.getenv("GITHUB_RUN_ATTEMPT", "").isdecimal() else None,
            "lock_blob": git("rev-parse", "HEAD:requirements-release.lock"),
            "route": "eligible-frontend-observation" if self.eligible else "conservative-full",
            "pytest_exit": int(exitstatus),
            "collected": len(self.nodes),
            "deselected": self.deselected,
            "collection_errors": self.collection_errors,
            "collection_skips": self.collection_skips,
            "nodes": sorted(self.nodes.values(), key=lambda record: record["id_sha256"]),
        }
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
        # Keep only outcome/class counts in logs. Node identities and their
        # platform-specific disposition are in the existing short-lived QA artifact.
        summary = {key: value for key, value in result.items() if key != "nodes"}
        summary["outcomes"] = dict(Counter(node["outcome"] for node in self.nodes.values()))
        summary["classes"] = dict(Counter(node["class"] for node in self.nodes.values()))
        summary["proposed_native_nodes"] = sum(node["proposed_native_selection"] for node in self.nodes.values())
        print("CI_NATIVE_SHADOW " + json.dumps(summary, sort_keys=True), flush=True)


def pytest_configure(config):
    config.pluginmanager.register(Recorder(), "sentriface-native-shadow")
