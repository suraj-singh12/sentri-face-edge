"""Choose Windows acceptance scope from changes in the tested Git tree."""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path


DUAL_PREFIXES = (
    "installer/",
    "packaging/",
    ".github/actions/windows-acceptance/",
    "docs/p14/",
    "src/sentriface/licensing/",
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
    "src/sentriface/model_activation.py",
    "src/sentriface/model_bundle.py",
    "src/sentriface/model_provisioning.py",
    "src/sentriface/model_setup.py",
    "src/sentriface/release_self_test.py",
}
COMMERCIAL_PREFIXES = ("frontend/public/", "frontend/vite.config.")
COMMERCIAL_FILES = {
    "MANIFEST.in",
    "frontend/index.html",
    "frontend/package-lock.json",
    "frontend/package.json",
    "pyproject.toml",
    "requirements-release.lock",
    "run.ps1",
    "scripts/verify_release_lock.py",
    "scripts/windows_packaged_smoke.py",
    "scripts/write_dependency_inventory.py",
    "src/sentriface/_version.py",
    "src/sentriface/offline_guard.py",
    "scripts/smoke_installed_package.py",
    "src/sentriface/os_network_policy.py",
    "src/sentriface/runtime_hardening.py",
    "src/sentriface/secure_storage.py",
    "src/sentriface/ui.py",
    "src/sentriface/windows_shutdown.py",
}


def classify(paths: list[str], target: str) -> str:
    if any(
        path in DUAL_FILES or path.startswith(DUAL_PREFIXES) for path in paths
    ):
        return "dual"
    if target == "refs/heads/main" or target.startswith("refs/heads/release-"):
        return "commercial"
    if any(path in COMMERCIAL_FILES or path.startswith(COMMERCIAL_PREFIXES) for path in paths):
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
        mode = classify(changed_paths(args.base), args.target)
    except (OSError, ValueError, subprocess.CalledProcessError):
        print("Change scope could not be established. Dual-variant acceptance is required.")
        mode = "dual"

    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as output:
        output.write(f"mode={mode}\n")
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as summary:
        scope = {"none": "Not requested", "commercial": "Required (Commercial)", "dual": "Required (both variants and lifecycle)"}
        summary.write(f"Windows packaging acceptance: **{scope[mode]}**\n")


if __name__ == "__main__":
    main()
