#!/usr/bin/env python3
"""Verify an Actions QA archive and save the sanitized native report unchanged."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

SHA256 = re.compile(r"[a-f0-9]{64}\Z")
TEST_ID = re.compile(r"tests/[A-Za-z0-9_/.-]+\.py(?:::[A-Za-z0-9_.]+)+\Z")
TOKEN = re.compile(r"[A-Za-z0-9_.+!-]{1,64}\Z")
HEADER = {
    "contract", "version", "commit", "tree", "platform", "architecture", "python",
    "runtime_packages", "clean_source", "runner_image", "runner_image_version", "run_id", "run_attempt",
    "lock_blob", "route", "pytest_exit", "collected", "deselected", "collection_errors", "collection_skips", "nodes",
}
PACKAGES = {
    "pytest", "sqlcipher3", "onnxruntime", "opencv-python-headless", "cryptography", "sentriface-edge",
}
COUNTS = {"pytest_exit", "collected", "deselected", "collection_errors", "collection_skips"}
OUTCOMES = {
    "not-run", "passed", "expected-failure", "marked-skip", "unexplained-skip", "failed", "setup-or-teardown-failed",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def command():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--digest", required=True)
    parser.add_argument("--bytes", type=int, required=True)
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--platform", choices=("linux", "win32", "darwin"), required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--tree", required=True)
    args = parser.parse_args()
    require(args.archive.stat().st_size == args.bytes and args.bytes <= 4 * 1024 * 1024,
            "QA archive size differs from GitHub provenance")
    require("sha256:" + sha256(args.archive.read_bytes()).hexdigest() == args.digest,
            "QA archive digest differs from GitHub provenance")
    with ZipFile(args.archive) as archive:
        member = archive.getinfo("native-shadow.json")
        require(archive.namelist().count("native-shadow.json") == 1 and member.file_size <= 4 * 1024 * 1024,
                "Unexpected or oversized native report")
        raw = archive.read(member)
    report = json.loads(raw)
    require(set(report) == HEADER and report["contract"] == "sentriface.native-test-shadow" and report["version"] == 1,
            "Unknown native report format")
    require((report["run_id"], report["run_attempt"], report["platform"], report["commit"], report["tree"])
            == (args.run, args.attempt, args.platform, args.commit, args.tree),
            "Report differs from expected qualified run, attempt or checkout")
    require(re.fullmatch(r"[a-f0-9]{40}", report["lock_blob"]) and type(report["clean_source"]) is bool
            and report["route"] in {"conservative-full", "eligible-frontend-observation"},
            "Invalid report lock or selection identity")
    for key in ("architecture", "python", "runner_image", "runner_image_version"):
        value = report[key]
        require(value is None or TOKEN.fullmatch(value), "Unexpected runtime identity")
    require(set(report["runtime_packages"]) == PACKAGES
            and all(value is None or TOKEN.fullmatch(value) for value in report["runtime_packages"].values()),
            "Extra or unsanitized package data")
    require(all(type(report[key]) is int and report[key] >= 0 for key in COUNTS)
            and report["collected"] == len(report["nodes"]), "Missing or invalid observation counts")
    require(len({node["id_sha256"] for node in report["nodes"]}) == report["collected"],
            "Duplicate collected node IDs")
    for node in report["nodes"]:
        require(set(node) == {"name", "id_sha256", "class", "proposed_native_selection", "outcome"}
                and SHA256.fullmatch(node["id_sha256"])
                and (node["name"] is None or TEST_ID.fullmatch(node["name"]))
                and node["class"] in {"A", "B", "C", "D", "E", "F", "G"}
                and type(node["proposed_native_selection"]) is bool
                and (node["proposed_native_selection"] or node["class"] == "A")
                and node["outcome"] in OUTCOMES, "Extra or unsafe native observation")
    with args.output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({"platform": args.platform, "collected": report["collected"],
                      "raw_sha256": sha256(raw).hexdigest()}, sort_keys=True))


if __name__ == "__main__":
    command()
