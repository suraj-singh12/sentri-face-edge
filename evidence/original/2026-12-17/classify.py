#!/usr/bin/env python3
"""Regenerate the audit's static test inventory and replay pinned packaging diffs."""
import argparse
import ast
import csv
import pathlib
import re
import subprocess
import types

DEV = "d6123faa56532c9d4fd705302fc4bdc5e03f9907"
A = set("""
batch35_coherence encounter_display_read face_move_relations graph_evidence
graph_projection_rebuild graph_read_contracts individual_count_contract
intelligence_read_models issue122_cluster_contributions issue122_diagnostics
issue122_recent_sighting_notes issue122_temporary_names issue51_clear_messages
issue56_event_times macos_source_runtime note_evidence_graph_semantics
note_occurrence_integrity note_revisions operator_language recognition_references
world_graph_v2 world_graph_v2_freeze world_intelligence world_sighting_event
""".split())
B = {"windows_source_launcher", "inno_compiler_detection"}
D = {"linux_source_key_custody", "linux_source_recovery"}
E = set("""
api_security auth_api auth_forced_password_migration backup_api backup_crypto
backup_service ci_plan cli cli_auth config domain_gates embedding_space
engine guarded_operation_revert identity_lifecycle init_workflow integrity_checker
issue114_archived_survivor_restore issue115_backup_retention issue122_model_errors
listener_startup logging_hardening machine_sanitizer model_activation
model_bundle_authority model_onboarding_api model_provisioning model_setup
multi_media_integrity offline_packaging one_window_auth onnx_compatibility
operation_journal os_network_policy p11e_recovery_api p14_licensing paths
production_mutation_surface qa_journey queue_cancellation_api queue_regrouping
recognition_lifecycle_filter recovery_selector reliability_regressions
removable_media_volumes runtime_hardening source_launcher startup_domain_validation
storage storage_upgrade_recovery test_isolation v1_security
""".split())
F = set("""
ci_installer ci_packaging_acceptance ci_reuse installation_fixture installation_state
p14_packaging phase1_lifecycle_checks phase1_parity release_pipeline
release_self_test research_model_acquisition
""".split())
NATIVE_OVERRIDES = [
    ("B", "tests/test_recovery_selector.py::test_windows_system_volume_opens_by_native_volume_identity", "Native Windows mount manager"),
    ("D", "tests/test_recovery_selector.py::test_linux_*", "Native VFAT ioctl cases; resolve nodes on exact revision"),
    ("C", "@native/macos-keychain-onnx-storage-launch", "Required real macOS probe proposal; no true macOS-only pytest module established"),
    ("E", "tests/test_issue115_backup_retention.py::test_macos_firmlinked_network_store_is_rejected_before_access", "Retain on Windows pending historical disposition; validate exact current node and mocked POSIX behavior"),
    ("F", "@installed/windows-byo-lifecycle", "Exact installer, empty and populated install, upgrade, uninstall, payload and compliance"),
    ("F", "@installed/formal-p1-parity", "Exact approved Windows VM, restored inputs, matched native runtime, recognition, performance and owner acceptance"),
    ("F", "@release/source-companion-and-publication", "Exact candidate with corresponding source and accepted manifest; download and verify original bytes"),
    ("G", "@fixture/tests/conftest.py", "All pytest modules depend on autouse fixtures and platform/runtime collection logic"),
]
CASES = {
    "P1.0a #157": ("41198707d80dd9c66609b264a49402e012b10446", "8dcdc817c12b8453e0a162fb95c99a6e61fa797f", "dev", "push"),
    "P1.0b #158": ("8dcdc817c12b8453e0a162fb95c99a6e61fa797f", "0f9483db5dec6a110aacc54a2522e1348bb0a7aa", "dev", "push"),
    "P1.1 #161": ("0f9483db5dec6a110aacc54a2522e1348bb0a7aa", "b0d33b2f7d443f5f8152eca40bcd768d35d72dfa", "dev", "push"),
    "P1.2 #163": ("b0d33b2f7d443f5f8152eca40bcd768d35d72dfa", "8693894654d2e2a77d7d44a349a2c21b54d63b2a", "dev", "push"),
    "P1.3 #166": ("8693894654d2e2a77d7d44a349a2c21b54d63b2a", "cdbb346a8e78cc9005a46b41fac06aec7a04ad48", "dev", "push"),
    "P1.4 #167": ("cdbb346a8e78cc9005a46b41fac06aec7a04ad48", DEV, "dev", "push"),
    "P1.5 first docs #168": (DEV, "490830950f6ca3819d57db3c000e172ab7baee4e", "dev", "pull_request"),
    "P1.5 active #168": (DEV, "bb3cf2e4046159ea4ab0cf0b10c6d47cad166ca8", "dev", "pull_request"),
    "Published pilot #150": ("41198707d80dd9c66609b264a49402e012b10446", "461759dbd62420e599a00ce7f2e028488594ec3f", "release-3.0.0", "push"),
    "#141 reviewed tooling example via dev policy": (None, None, "dev", "pull_request"),
    "#141 reviewed tooling example via historical target": (None, None, "v2-hardening-followups", "pull_request"),
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.DEVNULL).decode().strip()


def inventory(repo, writer):
    writer.writerow(["class", "path_or_group", "scope", "confidence", "static_test_defs", "selection", "source_indicators"])
    for path in git(repo, "ls-tree", "-r", "--name-only", DEV, "tests", "frontend/tests").splitlines():
        if path.startswith("frontend/tests/") and re.search(r"\.(test|spec)\.", path):
            writer.writerow(["A", path, "file", "high", "", "Linux node suite; native GUI remains separate", "tracked Node test"])
            continue
        if not re.fullmatch(r"tests/test_.*\.py", path):
            continue
        source = git(repo, "show", f"{DEV}:{path}")
        name = pathlib.Path(path).stem.removeprefix("test_")
        if name in B:
            group, route = "B", "Windows native lane"
        elif name in D:
            group, route = "D", "Linux backend lane"
        elif name in F:
            group, route = "F", "Linux source fixtures plus applicable native and installed release gates"
        elif name in E:
            group, route = "E", "Linux plus Windows/macOS risk review; retain full on uncertainty"
        elif name in A or name.startswith("browser_"):
            group, route = "A", "Linux portable lane (browser requires explicit opt-in)"
        else:
            group, route = "G", "Full qualification until owners classify and verify"
        flags = []
        for label, token in (("skip-or-xfail", r"\b(skip|skipif|skipIf|skipUnless|xfail)\b"),
                             ("optional-import", r"\bimportorskip\b"), ("platform", r"sys\.platform|os\.name|platform\."),
                             ("native-dep", r"sqlcipher3|onnxruntime|cv2|keyring"), ("subprocess", r"\bsubprocess\b"),
                             ("filesystem", r"symlink|chmod|mount|rename|PermissionError|sqlite3|tmp_path")):
            if re.search(token, source):
                flags.append(label)
        defs = sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
                   for node in ast.walk(ast.parse(source)))
        confidence = "low" if group == "G" else "high" if group in "BD" or name.startswith("browser_") else "medium"
        writer.writerow([group, path, "file", confidence, defs, route, ",".join(flags)])
    for group, name, route in NATIVE_OVERRIDES:
        writer.writerow([group, name, "group", "medium", "", route, "explicit audit override"])


def replay(repo, writer):
    writer.writerow(["case", "base", "head", "target", "event", "paths", "lane", "package_mode", "rehearsal", "trigger_paths"])
    scope = types.ModuleType("ci_packaging_scope")
    exec(git(repo, "show", f"{DEV}:scripts/ci_packaging_scope.py"), scope.__dict__)
    plan_source = git(repo, "show", f"{DEV}:scripts/ci_plan.py")
    # The frozen planner imports unrelated CLI dependencies. Evaluate only the
    # pure policy functions and constants used by plan() and unknown().
    tree = ast.parse(plan_source)
    tree.body = [node for node in tree.body if isinstance(node, ast.Assign) or
                 isinstance(node, ast.FunctionDef) and node.name in {"plan", "unknown"}]
    ns = {"scope": scope}
    exec(compile(tree, "ci_plan.py", "exec"), ns)
    check = subprocess.check_output
    for name, (base, head, target, event) in CASES.items():
        try:
            if base:
                start, end = git(repo, "rev-parse", base), git(repo, "rev-parse", head)
                paths = git(repo, "diff", "--name-only", "--no-renames", start, end).splitlines()
            else:
                start = end = "historic-issue-141-explicit-paths"
                paths = ["docs/RELEASE_PROCESS.md", "packaging/compliance/approval-register.json",
                         "scripts/release_pipeline.py", "tests/test_release_pipeline.py"]

            def redirect_git(args, **kwargs):
                rewritten = [value.replace("HEAD", end, 1) if value == "HEAD" or value.startswith("HEAD:") else value
                             for value in args[1:]]
                return check(["git", "-C", str(repo), *rewritten], **kwargs)

            subprocess.check_output = redirect_git
            try:
                lane, mode, rehearsal = ns["plan"](paths, f"refs/heads/{target}", start, event)
            finally:
                subprocess.check_output = check
            if base and lane != "full" and any(
                not git(repo, "ls-tree", ref, "--", path).startswith("100644 ")
                for path in paths for ref in (start, end)
            ):
                lane, mode, rehearsal = "full", "dual", True
            trigger = [p for p in paths if p in scope.DUAL_FILES or p.startswith(scope.DUAL_PREFIXES)
                       or p in scope.COMMERCIAL_FILES or p.startswith(scope.COMMERCIAL_PREFIXES)
                       or p in scope.SHARED_CONTRACTS or ns["unknown"](p) and p not in ns["CAMPAIGN_DOCS"]]
            writer.writerow([name, start, end, target, event, len(paths), lane, mode, rehearsal, "\n".join(trigger)])
        except (subprocess.CalledProcessError, SyntaxError):
            writer.writerow([name, base, head, target, event, "", "full", "dual", True, "comparison unavailable"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=pathlib.Path)
    parser.add_argument("report", choices=["inventory", "replay"])
    args = parser.parse_args()
    import sys
    action = inventory if args.report == "inventory" else replay
    action(args.repo, csv.writer(sys.stdout, lineterminator="\n"))
