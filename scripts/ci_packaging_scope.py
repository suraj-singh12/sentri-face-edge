"""Choose Windows acceptance scope from changes in the tested Git tree."""

from __future__ import annotations

import argparse
import ast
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
    "src/sentriface/model_activation.py",
    "src/sentriface/model_bundle.py",
    "src/sentriface/model_provisioning.py",
    "src/sentriface/model_setup.py",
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
COMMERCIAL_PREFIXES = ("frontend/public/", "frontend/vite.config.", "requirements-")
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
    "src/sentriface/secure_storage.py",
    "src/sentriface/ui.py",
    "src/sentriface/windows_shutdown.py",
    "tests/test_os_network_policy.py",
    "tests/test_windows_source_launcher.py",
}

# These modules also contain ordinary operator workflows. Compare only their
# bootstrap/native contracts, plus module-level wiring, in both committed trees.
# Moving or deleting a protected definition changes the snapshot too.
SHARED_CONTRACTS = {
    "src/sentriface/api_server.py": ("dual", {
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
        "SentriFaceApiHandler._reject_license_policy",
    }),
    "src/sentriface/cli.py": ("dual", {
        "build_dev_engine", "build_onnx_engine", "build_onnx_recognition_runtime",
        "build_onnx_recognition_runtime_from_config", "_apply_similarity_calibration",
        "_face_index", "_identity_store",
    }),
    "src/sentriface/recovery.py": ("commercial", {
        "available_recovery_destinations", "_require_local_destination", "_shares_volume",
        "_account", "_store_recovery_code", "_load_recovery_code",
    }),
    "src/sentriface/secure_storage.py": ("dual", {
        "load_or_create_master_key", "store_master_key", "_keyring_account",
        "validate_recovered_master_key", "ensure_encrypted_database",
        "protect_existing_managed_data",
    }),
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


def classify(paths: list[str], target: str, base: str = "") -> str:
    if any(
        path in DUAL_FILES or path.startswith(DUAL_PREFIXES) for path in paths
    ):
        return "dual"
    shared_modes = set()
    for path in paths:
        if path not in SHARED_CONTRACTS:
            continue
        if not base:
            return "dual"
        mode, symbols = SHARED_CONTRACTS[path]
        before = subprocess.check_output(
            ["git", "show", f"{base}:{path}"], stderr=subprocess.DEVNULL,
        )
        after = subprocess.check_output(
            ["git", "show", f"HEAD:{path}"], stderr=subprocess.DEVNULL,
        )
        if contract_snapshot(before, symbols) != contract_snapshot(after, symbols):
            shared_modes.add(mode)
    if "dual" in shared_modes:
        return "dual"
    if target == "refs/heads/main" or target.startswith("refs/heads/release-"):
        return "commercial"
    if shared_modes or any(
        path in COMMERCIAL_FILES or path.startswith(COMMERCIAL_PREFIXES) for path in paths
    ):
        return "commercial"
    return "none"


def changed_paths(base: str) -> list[str]:
    # Disable rename detection so a moved contract is checked at both paths.
    diff = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD", "--"],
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
        print("Change scope could not be established. Dual-variant acceptance is required.")
        mode = "dual"

    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as output:
        output.write(f"mode={mode}\n")
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as summary:
        scope = {"none": "Not requested", "commercial": "Required (Commercial)", "dual": "Required (both variants and lifecycle)"}
        summary.write(f"Windows packaging acceptance: **{scope[mode]}**\n")


if __name__ == "__main__":
    main()
