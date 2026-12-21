"""Bind Windows installer evidence to the exact tree built in an Actions job."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess


ROOT = Path(__file__).resolve().parents[1]
VARIANTS = {
    "commercial": ("Commercial",),
}
SHA = re.compile(r"[0-9a-f]{40}")


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def checkout(root: Path, commit: str) -> str:
    if not SHA.fullmatch(commit) or git(root, "rev-parse", "HEAD") != commit:
        raise ValueError("Expected full candidate SHA does not match the checkout")
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Candidate checkout differs from its committed tree")
    return git(root, "rev-parse", "HEAD^{tree}")


def digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def installer_record(public: Path, dist: Path, variant: str, commit: str, edition: str = "edge") -> tuple[dict, dict]:
    key = variant.lower()
    manifest = read_json(public / f"manifest-{key}.json")
    name = manifest["installer"]
    stem = "SentriFaceEdgeFlex" if edition == "flex" else "SentriFaceEdge"
    expected_name = f"{stem}-{dist.name}-x64.exe"
    if (name != expected_name or manifest.get("commit") != commit
            or manifest.get("variant") != variant or manifest.get("working_tree_clean") is not True
            or manifest.get("generated_frontend_changed") is not False
            or manifest.get("classification") != "unsigned engineering candidate"):
        raise ValueError(f"{variant} publication manifest does not match the clean candidate")

    report = public / f"installed-inspection-{key}.json"
    installed = read_json(report)
    checksum = manifest["sha256"]
    if (
        digest(public / name) != checksum or installed.get("status") != "PASS"
        or installed.get("variant") != variant or installed.get("installer") != name
        or installed.get("installer_sha256") != checksum
    ):
        raise ValueError(f"{variant} installed inspection does not match the published installer")
    provenance_path = dist / f"{name}.provenance.json"
    provenance = read_json(provenance_path)
    app, = [artifact for artifact in provenance["artifacts"]
            if artifact["kind"] == "standalone-application"]
    if provenance.get("edition") != edition or installed.get("application_sha256") != app["sha256"]:
        raise ValueError(f"{variant} installed application does not match build provenance")
    return {
        "variant": variant,
        "installer": name,
        "sha256": checksum,
        "application_sha256": app["sha256"],
        "inspection_sha256": digest(report),
        "provenance_sha256": digest(provenance_path),
    }, provenance


def require_lifecycle_identity(details: dict, installers: list[dict]) -> None:
    by_variant = {item["variant"]: item for item in installers}
    if len(installers) != 1 or set(by_variant) != {"Commercial"}:
        raise ValueError("The BYOM lifecycle requires exactly one Commercial installer")
    expected = {
        "status": "PASS",
        "commercial_installer_sha256": by_variant["Commercial"]["sha256"],
        "application_sha256": by_variant["Commercial"]["application_sha256"],
        "research_installer_sha256": None,
    }
    for field, value in expected.items():
        if details.get(field) != value:
            raise ValueError(f"Exact installer lifecycle evidence has an invalid {field}")


def acceptance(root: Path, commit: str, scope: str, pr_head: str = "", base: str = "", edition: str = "edge") -> dict:
    tree = checkout(root, commit)
    if any(value and not SHA.fullmatch(value) for value in (pr_head, base)):
        raise ValueError("PR head and base must be full Git SHAs")
    version = runpy.run_path(str(root / "src/sentriface/_version.py"))["APP_VERSION"]
    flex = edition == "flex"
    dist = root / ("dist/flex/windows-x64" if flex else "dist/windows-x64") / version
    public = root / ("qa-fixtures/installer-flex" if flex else "qa-fixtures/installer-public")
    pairs = [installer_record(public, dist, variant, commit, edition) for variant in VARIANTS[scope]]
    installers = [record for record, _ in pairs]
    lock = digest(root / "requirements-release.lock")
    runtime = dist / "packaged-runtime.json"
    inventory = dist / "dependency-inventory.json"
    runtime_sha = digest(runtime)
    inventory_sha = digest(inventory)
    build_tools = read_json(inventory)["build_tools"]
    if read_json(runtime).get("status") != "PASS" or read_json(runtime).get("edition") != edition:
        raise ValueError("The packaged native runtime did not pass")
    for _, provenance in pairs:
        required = {
            "release_lock": lock,
            "packaged_runtime": runtime_sha,
            "dependency_inventory": inventory_sha,
        }
        if (
            provenance.get("commit") != commit
            or provenance.get("target_architecture") != "AMD64"
            or any(provenance["evidence"][key]["sha256"] != value for key, value in required.items())
        ):
            raise ValueError("Build provenance does not match the lock, architecture or native runtime evidence")

    report = public / "installer-lifecycle-rehearsal.json"
    require_lifecycle_identity(read_json(report), installers)
    lifecycle = digest(report)

    return {
        "contract": "sentriface.windows-ci-acceptance",
        "contract_version": 1,
        "scope": scope,
        "requested_sha": commit,
        "checkout_sha": commit,
        "tree_sha": tree,
        "qualification_mode": os.getenv("QUALIFICATION_MODE", scope),
        "rehearsal": os.getenv("REHEARSAL", "false"),
        "lock_blobs": [git(root, "rev-parse", "HEAD:" + name) for name in
                       ("requirements-release.lock", "frontend/package-lock.json")],
        "pr_head_sha": pr_head or None,
        "base_sha": base or None,
        "frontend_tree_sha": git(root, "rev-parse", "HEAD:src/sentriface/ui_static"),
        "release_lock_sha256": lock,
        "frontend_lock_sha256": digest(root / "frontend/package-lock.json"),
        "native_runtime_sha256": runtime_sha,
        "dependency_inventory_sha256": inventory_sha,
        "installer_lifecycle_sha256": lifecycle,
        "installers": installers,
        "environment": {
            "python": pairs[0][1]["builder_python"],
            "platform": pairs[0][1]["builder_platform"],
            "node": subprocess.check_output(["node", "--version"], text=True).strip(),
            "nuitka": next(tool["version"] for tool in build_tools if tool["name"].casefold() == "nuitka"),
            "runner_architecture": os.environ.get("RUNNER_ARCH"),
            "runner_image": os.environ.get("ImageOS"),
            "runner_image_version": os.environ.get("ImageVersion"),
        },
        "actions_repository": os.environ["GITHUB_REPOSITORY"],
        "actions_workflow": os.environ["GITHUB_WORKFLOW"],
        "actions_run_id": os.environ["GITHUB_RUN_ID"],
        "actions_run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "actions_job": os.environ["GITHUB_JOB"],
        # Upload precedes the job's terminal conclusion, which must be checked separately.
        "requires_successful_actions_job": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("checkout", "manifest"))
    parser.add_argument("--commit", required=True)
    parser.add_argument("--scope", choices=VARIANTS)
    parser.add_argument("--pr-head", default="")
    parser.add_argument("--base", default="")
    parser.add_argument("--edition", choices=["edge", "flex"], default="edge")
    args = parser.parse_args()
    if args.command == "checkout":
        print(f"Windows acceptance checkout tree {checkout(ROOT, args.commit)}")
        return
    if not args.scope:
        parser.error("--scope is required when writing a manifest")
    report = acceptance(ROOT, args.commit, args.scope, args.pr_head, args.base, args.edition)
    if os.getenv("QUALIFICATION_MODE"):
        from ci_reuse import fingerprint

        vs = Path("C:/Program Files/Microsoft Visual Studio")
        compilers = sorted(vs.glob("*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe"))
        environment = report["environment"]
        environment["compiler"] = [digest(path) for path in compilers]
        environment["inno"] = digest(Path("C:/Program Files/Inno Setup 7/ISCC.exe"))
        if compilers:
            print("Windows qualification environment SHA-256:", fingerprint(environment))
        else:
            print("Compiler inventory unavailable. This build cannot supply reuse evidence.")
    folder = "installer-flex" if args.edition == "flex" else "installer-public"
    destination = ROOT / "qa-fixtures" / folder / "packaging-acceptance.json"
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
