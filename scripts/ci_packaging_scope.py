"""Choose Windows acceptance scope from changes in the tested Git tree."""

from __future__ import annotations

import argparse
import ast
import hashlib
import os
import subprocess
from pathlib import Path


DUAL_PREFIXES = (
    "installer/",
    "packaging/",
    ".github/actions/",
    ".github/workflows/",
    "docs/p14/",
    "src/sentriface/licensing/",
    "scripts/ci_",
)
DUAL_FILES = {
    ".gitattributes",
    ".github/workflows/ci.yml",
    ".github/workflows/pr-release-validation.yml",
    ".github/workflows/release-candidates.yml",
    "build_release.ps1",
    "scripts/acquire_research_models.py",
    "scripts/capture_installation_state.py",
    "scripts/ci_candidate.py",
    "scripts/ci_package_windows.ps1",
    "scripts/ci_packaging_scope.py",
    "scripts/compare_installation_snapshots.py",
    "scripts/create_synthetic_installation_fixture.py",
    "scripts/inspect_installed_variant.ps1",
    "scripts/inspect_release_artifacts.py",
    "scripts/prepare_ci_installer.py",
    "scripts/rehearse_windows_installer_lifecycle.ps1",
    "scripts/write_release_metadata.py",
    "scripts/node_ci_reporter.mjs",
    "src/sentriface/paths.py",
    "src/sentriface/runtime_hardening.py",
    "src/sentriface/recovery.py",
    "src/sentriface/secure_storage.py",
    # Protected storage and the installed authentication/recovery chain.
    "src/sentriface/secure_files.py",
    "src/sentriface/auth.py",
    "src/sentriface/auth_recovery.py",
    "src/sentriface/form_drafts.py",
    "src/sentriface/embedding_space.py",
    "src/sentriface/backup_crypto.py",
    "src/sentriface/backup_proof.py",
    "src/sentriface/backup_service.py",
    "src/sentriface/recovery_volumes.py",
    "src/sentriface/logging_config.py",
    "src/sentriface/integrity.py",
    "src/sentriface/integrity_recovery_service.py",
    "src/sentriface/structured_repair_service.py",
    "src/sentriface/media_registry.py",
    "src/sentriface/storage/sqlite_store.py",
    "src/sentriface/storage/sqlite_constants.py",
    "src/sentriface/storage/sqlite_helpers.py",
    "src/sentriface/storage/sqlite_migrations.py",
    "src/sentriface/storage/sqlite_repair.py",
    "src/sentriface/storage/sqlite_temporary_names.py",
    "src/sentriface/model_activation.py",
    "src/sentriface/model_bundle.py",
    "src/sentriface/model_provisioning.py",
    "src/sentriface/model_setup.py",
    "src/sentriface/recognition_policy.py",
    "src/sentriface/release_self_test.py",
    "tests/conftest.py",
    "tests/test_ci_packaging_acceptance.py",
    "tests/test_ci_installer.py",
    "tests/test_ci_reporting.py",
    "tests/test_listener_startup.py",
    "tests/test_p14_licensing.py",
    "tests/test_p14_packaging.py",
    "tests/test_paths.py",
    "tests/test_release_self_test.py",
    "tests/test_runtime_hardening.py",
    "tests/test_startup_domain_validation.py",
}
COMMERCIAL_PREFIXES = ("frontend/public/", "frontend/vite.config.", "requirements-", "requirements/")
COMMERCIAL_FILES = {
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    ".npmrc",
    "MANIFEST.in",
    "frontend/index.html",
    "frontend/package-lock.json",
    "frontend/package.json",
    "frontend/.npmrc",
    "pyproject.toml",
    "setup.cfg",
    "setup.py",
    "requirements-release.lock",
    "run.ps1",
    "scripts/reset_windows_dev_credentials.py",
    "scripts/verify_release_lock.py",
    "scripts/windows_packaged_smoke.py",
    "scripts/write_dependency_inventory.py",
    "src/sentriface/_version.py",
    "src/sentriface/__init__.py",
    "src/sentriface/__main__.py",
    "src/sentriface/config.py",
    "src/sentriface/hardware.py",
    "src/sentriface/components/onnx_components.py",
    "src/sentriface/offline_guard.py",
    "scripts/smoke_installed_package.py",
    "src/sentriface/os_network_policy.py",
    # Decides which firewall rule a compiled build verifies (#236 W3).
    "src/sentriface/build_shell.py",
    "src/sentriface/protection_monitor.py",
    "src/sentriface/ui.py",
    "src/sentriface/windows_shutdown.py",
    "tests/test_os_network_policy.py",
    "tests/test_windows_source_launcher.py",
}

# These modules also contain ordinary operator workflows. Compare only their
# bootstrap/native contracts, plus module-level wiring, in both committed trees.
# Moving or deleting a protected definition changes the snapshot too.
SHARED_CONTRACTS = {
    "src/sentriface/api_server.py": {
        "OperationGate", "create_server", "main", "_startup_network_policy",
        "_install_shutdown_signal_handlers", "_show_packaged_startup_error",
        "_license_exempt_endpoint",
        "SentriFaceApiServer.__init__", "SentriFaceApiServer.server_bind",
        "SentriFaceApiServer.process_request", "SentriFaceApiServer.process_request_thread",
        "SentriFaceApiServer._maintenance_loop", "SentriFaceApiServer._network_policy_loop",
        "SentriFaceApiServer.server_close", "SentriFaceApiServer.graceful_shutdown",
        "SentriFaceApiServer._scavenge_stale_files",
        "SentriFaceApiServer._model_files", "SentriFaceApiServer._capture_model_fingerprints",
        "SentriFaceApiServer.models_available", "SentriFaceApiServer.sync_model_runtime_state",
        "SentriFaceApiHandler._valid_host", "SentriFaceApiHandler._reject_invalid_host",
        "SentriFaceApiHandler._valid_origin", "SentriFaceApiHandler._reject_invalid_origin",
        "SentriFaceApiHandler._valid_session", "SentriFaceApiHandler._reject_invalid_session",
        "SentriFaceApiHandler._reject_license_policy",
        "SentriFaceApiHandler._reject_model_readiness",
        "SentriFaceApiHandler.do_GET", "SentriFaceApiHandler.do_POST",
        "SentriFaceApiHandler.do_DELETE",
    },
    "src/sentriface/cli.py": {
        "build_dev_engine", "build_onnx_engine", "build_onnx_recognition_runtime",
        "build_onnx_recognition_runtime_from_config", "_apply_similarity_calibration",
        "_face_index", "_identity_store",
    },
}


def contract_snapshot(source: bytes, symbols: set[str]) -> str:
    tree = ast.parse(source)

    def retain_contracts(body: list[ast.stmt], prefix: str = "") -> list[ast.stmt]:
        retained = []
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = prefix + node.name
                if name in symbols:
                    retained.append(node)
                elif isinstance(node, ast.ClassDef) and any(
                    symbol.startswith(name + ".") for symbol in symbols
                ):
                    node.body = retain_contracts(node.body, name + ".")
                    retained.append(node)
            else:
                # Imports, constants, class headers and executable wiring can
                # alter startup without changing a protected function body.
                retained.append(node)
        return retained

    tree.body = retain_contracts(tree.body)
    return ast.dump(tree, include_attributes=False)


# One-way rollout of the public denial only (#141). Pin both sides of
# every edit, including the tests and this classifier. Never update these
# pins for subsequent changes. All later edits use normal native scope.
GUARD_FILES = {
    ".github/actions/windows-acceptance/action.yml": (
        "f7d5d0be0172f814b51f1cb7b84bf47ecf6451e4",
        "9371d7303fff28dbffc86a059d2d9d76b03b02f8",
    ),
    "scripts/acquire_research_models.py": (
        "65dec77c85234b41e31deaa894fbbb335c1afda8",
        "12a19db123148282ef3e62109a7a1ca0f9e11130",
    ),
    "tests/test_research_model_acquisition.py": (
        "7e01fa7db8fdd13c2c2653f80cb7d34654d3b03c",
        "a07823e2162dc0a3c798637693f24162d9bb4465",
    ),
    "scripts/ci_packaging_scope.py": (
        "88f8957751fe14b115095ca50ff38d28ff410835",
        "f2eedfdb25ba97c507f6e4a7e7bf832f67fdad02d696441e5d2ceec811ee275b",
    ),
}


def _guard_delta(base: str) -> bool:
    for path, (old, new) in GUARD_FILES.items():
        for revision, expected in ((base, old), ("HEAD", new)):
            entry = subprocess.check_output(["git", "ls-tree", revision, "--", path])
            if not entry.startswith(b"100644 blob "):
                return False
            actual = entry.split()[2].decode("ascii")
            if len(expected) == 64:
                # Hash our own committed source with the digest field blank.
                source = subprocess.check_output(["git", "cat-file", "blob", actual])
                actual = hashlib.sha256(source.replace(expected.encode(), b"0" * 64)).hexdigest()
            if actual != expected:
                return False
    return True


def classify(paths: list[str], target: str, base: str = "") -> str:
    if (target == "refs/heads/v2-hardening-followups" and base
            and set(paths) == GUARD_FILES.keys() and _guard_delta(base)):
        print("Verified guard-only transition. Native inputs unchanged.")
        return "none"
    if any(
        path in DUAL_FILES or path.startswith(DUAL_PREFIXES) for path in paths
    ):
        return "dual"
    for path in paths:
        if path not in SHARED_CONTRACTS:
            continue
        if not base:
            return "dual"
        symbols = SHARED_CONTRACTS[path]
        before = subprocess.check_output(
            ["git", "show", f"{base}:{path}"], stderr=subprocess.DEVNULL,
        )
        after = subprocess.check_output(
            ["git", "show", f"HEAD:{path}"], stderr=subprocess.DEVNULL,
        )
        if contract_snapshot(before, symbols) != contract_snapshot(after, symbols):
            return "dual"
    if target == "refs/heads/main" or target.startswith("refs/heads/release-"):
        return "commercial"
    if any(
        path in COMMERCIAL_FILES or path.startswith(COMMERCIAL_PREFIXES) for path in paths
    ):
        return "commercial"
    return "none"


def changed_paths(base: str) -> list[str]:
    # Disable rename detection so a moved contract is checked at both paths.
    diff = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "--ignore-submodules=none",
         "--no-ext-diff", "-z", base, "HEAD", "--"],
        stderr=subprocess.DEVNULL,
    )
    return os.fsdecode(diff.rstrip(b"\0")).split("\0") if diff else []


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="")
    parser.add_argument("--target", default="")
    args = parser.parse_args()

    try:
        if not args.base or not args.target:
            raise ValueError("The event has no comparison base or target")
        mode = classify(changed_paths(args.base), args.target, args.base)
    except (OSError, ValueError, SyntaxError, subprocess.CalledProcessError):
        print("Change scope could not be established. Full BYOM acceptance is required.")
        mode = "dual"

    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as output:
        output.write(f"mode={mode}\n")
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as summary:
        scope = {"none": "Not requested", "commercial": "Required (Commercial BYOM)",
                 "dual": "Required (full BYOM installer and populated lifecycle)"}
        summary.write(f"Windows packaging acceptance: **{scope[mode]}**\n")


if __name__ == "__main__":
    main()
