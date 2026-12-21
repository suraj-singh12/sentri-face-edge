"""Exercise the CI scope and immutable checkout contracts without a runner."""

import ast
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


candidate = load_script("ci_candidate")
scope = load_script("ci_packaging_scope")


@pytest.mark.parametrize(("paths", "target", "expected"), [
    (["src/sentriface/engine.py"], "v2-hardening-followups", "none"),
    (["src/sentriface/engine.py"], "refs/heads/release-v2.0.0-hardening", "commercial"),
    ([], "refs/heads/main", "commercial"),
    (["frontend/package-lock.json"], "refs/heads/v2-hardening-followups", "commercial"),
    (["src/sentriface/engine.py"], "refs/heads/dev", "none"),
    (["frontend/package-lock.json"], "refs/heads/dev", "commercial"),
    (["scripts/ci_plan.py"], "refs/heads/dev", "dual"),
    (["frontend/index.html"], "refs/heads/v2-hardening-followups", "commercial"),
    (["frontend/public/new-icon.png"], "refs/heads/v2-hardening-followups", "commercial"),
    (["src/sentriface/offline_guard.py"], "refs/heads/v2-hardening-followups", "commercial"),
    (["installer/SentriFaceEdge.iss", "pyproject.toml"], "refs/heads/main", "dual"),
    (["scripts/rehearse_windows_installer_lifecycle.ps1"], "refs/heads/v2-hardening-followups", "dual"),
])
def test_acceptance_scope(paths, target, expected):
    assert scope.classify(paths, target) == expected


@pytest.mark.parametrize("path", [
    "src/sentriface/paths.py",
    "src/sentriface/runtime_hardening.py",
    "src/sentriface/secure_storage.py",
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
    "src/sentriface/recovery.py",
    "scripts/ci_report.py",
    "scripts/ci_new_execution_helper.py",
    "scripts/node_ci_reporter.mjs",
    ".github/actions/another-helper/action.yml",
    ".github/workflows/another-release-check.yml",
    "tests/conftest.py",
    "tests/test_listener_startup.py",
    "tests/test_startup_domain_validation.py",
])
def test_data_lifecycle_and_ci_execution_require_dual_acceptance(path):
    assert scope.classify([path], "refs/heads/v2-hardening-followups") == "dual"


@pytest.mark.parametrize("path", [
    "LICENSE", "THIRD_PARTY_NOTICES.md", "requirements-runtime.txt",
    "requirements-test.txt", "requirements-index.txt", "setup.cfg", "setup.py",
    "requirements/requirements-runtime.txt", "requirements/requirements-test.txt",
    "requirements/requirements-index.txt",
    ".npmrc", "frontend/.npmrc", "frontend/vite.config.ts",
    "scripts/reset_windows_dev_credentials.py",
    "src/sentriface/__init__.py", "src/sentriface/__main__.py",
    "src/sentriface/config.py", "src/sentriface/hardware.py",
    "src/sentriface/components/onnx_components.py",
])
def test_build_metadata_and_native_inputs_require_commercial_acceptance(path):
    assert scope.classify([path], "refs/heads/v2-hardening-followups") == "commercial"


@pytest.mark.parametrize("path", [
    "src/sentriface/engine.py", "src/sentriface/api_payloads.py",
    "src/sentriface/storage/sqlite_world.py", "src/sentriface/identity_service.py",
    "frontend/src/views/WorldView.jsx", "src/sentriface/ui_static/assets/index.js",
    "tests/test_world.py", "scripts/benchmark_world_v2.py", "docs/FEATURES_BY_TAB.md",
])
def test_ordinary_application_changes_keep_engineering_ci(path):
    assert scope.classify([path], "refs/heads/v2-hardening-followups") == "none"


@pytest.mark.parametrize("path", scope.SHARED_CONTRACTS)
def test_shared_module_without_comparison_fails_closed(path):
    assert scope.classify([path], "refs/heads/v2-hardening-followups") == "dual"


def replace_symbol(source, symbol):
    tree = ast.parse(source)
    node = tree
    for name in symbol.split("."):
        node = next(child for child in node.body if getattr(child, "name", None) == name)
    node.body.append(ast.parse("raise RuntimeError('changed contract')").body[0])
    return ast.unparse(tree).encode()


@pytest.mark.parametrize(("path", "symbol"), [
    ("src/sentriface/api_server.py", "SentriFaceApiHandler._valid_host"),
    ("src/sentriface/api_server.py", "SentriFaceApiHandler._reject_invalid_origin"),
    ("src/sentriface/api_server.py", "SentriFaceApiHandler.do_POST"),
    ("src/sentriface/recovery.py", "recover_master_key"),
    ("src/sentriface/recovery.py", "_store_recovery_code"),
    ("src/sentriface/recovery.py", "_load_recovery_code"),
    ("src/sentriface/secure_storage.py", "connect_database"),
    ("src/sentriface/secure_storage.py", "_SerializedConnection.close"),
])
def test_admission_and_vault_lifecycle_helpers_require_dual(path, symbol, monkeypatch):
    before = (ROOT / path).read_bytes()
    after = replace_symbol(before, symbol)
    monkeypatch.setattr(
        scope.subprocess, "check_output",
        lambda args, **_: before if args[2].startswith("base:") else after,
    )
    assert scope.classify([path], "refs/heads/v2-hardening-followups", "base") == "dual"


@pytest.mark.parametrize(("path", "symbol"), [
    (path, symbol)
    for path, symbols in scope.SHARED_CONTRACTS.items()
    for symbol in sorted(symbols)
])
def test_each_protected_definition_escalates_from_real_source(path, symbol, monkeypatch):
    before = (ROOT / path).read_bytes()
    after = replace_symbol(before, symbol)
    monkeypatch.setattr(
        scope.subprocess, "check_output",
        lambda args, **_: before if args[2].startswith("base:") else after,
    )
    assert scope.classify([path], "refs/heads/v2-hardening-followups", "base") == "dual"


@pytest.mark.parametrize(("path", "symbol", "expected"), [
    ("src/sentriface/api_server.py", "SentriFaceApiHandler._do_POST", "none"),
    ("src/sentriface/api_server.py", "SentriFaceApiServer.queue_progress_snapshot", "none"),
    ("src/sentriface/api_server.py", "_recognition", "none"),
    ("src/sentriface/cli.py", "_print_match_rows", "none"),
])
def test_ordinary_shared_workflows_avoid_lifecycle_escalation(path, symbol, expected, monkeypatch):
    before = (ROOT / path).read_bytes()
    after = replace_symbol(before, symbol)
    monkeypatch.setattr(
        scope.subprocess, "check_output",
        lambda args, **_: before if args[2].startswith("base:") else after,
    )
    assert scope.classify([path], "refs/heads/v2-hardening-followups", "base") == expected


@pytest.mark.parametrize("after", [
    b"def main():\n    return 1\n",  # body
    b"def main(host='0.0.0.0'):\n    return 0\n",  # signature
    b"@wrapper\ndef main():\n    return 0\n",  # decorator
    b"def renamed_main():\n    return 0\n",  # moved/deleted definition
    b"import socket\ndef main():\n    return 0\n",  # module wiring
    b"PORT = 80\ndef main():\n    return 0\n",  # constant
    b"def main():\n    return 0\nstart_server()\n",  # executable wiring
])
def test_shared_snapshot_covers_contract_and_wiring_changes(after):
    before = b"def main():\n    return 0\n"
    assert scope.contract_snapshot(before, {"main"}) != scope.contract_snapshot(after, {"main"})


def test_shared_snapshot_ignores_comments_and_line_offsets():
    before = b"def main():\n    return 0\n"
    after = b"# Comment\n\n\ndef main():\n    return 0  # Comment\n"
    assert scope.contract_snapshot(before, {"main"}) == scope.contract_snapshot(after, {"main"})


@pytest.mark.parametrize("failure", [
    subprocess.CalledProcessError(128, "git"), OSError("git unavailable"),
    SyntaxError("unparseable shared module"), UnicodeError("invalid source encoding"),
    ValueError("missing base or target"),
])
def test_scope_entry_point_fails_closed(failure, tmp_path, monkeypatch):
    def fail(_base):
        raise failure

    output = tmp_path / "output"
    summary = tmp_path / "summary"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setattr("sys.argv", ["ci_packaging_scope", "--base", "base", "--target", "target"])
    monkeypatch.setattr(scope, "changed_paths", fail)
    scope.main()
    assert output.read_text() == "mode=dual\n"
    assert "full BYOM installer and populated lifecycle" in summary.read_text()


def test_scope_uses_committed_trees_and_detects_moves(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    monkeypatch.chdir(tmp_path)

    def commit():
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
             "commit", "-qm", "Fixture"], check=True,
        )
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    path = Path("src/sentriface/api_server.py")
    path.parent.mkdir(parents=True)
    source = "def main():\n    return 0\n\ndef _recognition():\n    return 0\n"
    path.write_text(source)
    base = commit()
    path.write_text(source.replace("def _recognition():\n    return 0", "def _recognition():\n    return 1"))
    ordinary = commit()
    target = "refs/heads/v2-hardening-followups"
    assert scope.classify(scope.changed_paths(base), target, base) == "none"
    assert scope.classify(scope.changed_paths(base), "refs/heads/release-v2.0.0-hardening", base) == "commercial"
    # Uncommitted content cannot substitute for either of the compared trees.
    path.write_text(source.replace("def main():\n    return 0", "def main():\n    return 1"))
    assert scope.classify(scope.changed_paths(base), target, base) == "none"
    commit()
    assert scope.classify(scope.changed_paths(ordinary), target, ordinary) == "dual"
    assert scope.classify(scope.changed_paths(base), target, base) == "dual"

    # Renames are treated as deletion plus addition, including the protected path.
    path.rename(path.with_name("new_server.py"))
    commit()
    paths = scope.changed_paths(base)
    assert set(paths) == {path.as_posix(), "src/sentriface/new_server.py"}
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setattr("sys.argv", ["ci_packaging_scope", "--base", base, "--target", target])
    scope.main()
    assert output.read_text() == "mode=dual\n"


def test_checkout_rejects_stale_revision_and_dirty_generated_assets(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "index.html").write_text("submitted")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "-c", "user.name=Fixture",
         "-c", "user.email=fixture@example.test", "commit", "-qm", "Fixture"],
        check=True,
    )
    commit = candidate.git(tmp_path, "rev-parse", "HEAD")
    tree = candidate.checkout(tmp_path, commit)
    assert len(tree) == 40
    with pytest.raises(ValueError, match="SHA"):
        candidate.checkout(tmp_path, "a" * 40)
    (tmp_path / "index.html").write_text("modified build output")
    with pytest.raises(ValueError, match="committed tree"):
        candidate.checkout(tmp_path, commit)


def test_inspected_installer_must_match_published_bytes(tmp_path):
    name = "SentriFaceEdge-2.0.0-x64.exe"
    dist = tmp_path / "2.0.0"
    dist.mkdir()
    installer = tmp_path / name
    installer.write_bytes(b"installer")
    commit = "a" * 40
    sha = candidate.digest(installer)
    (tmp_path / "manifest-commercial.json").write_text(json.dumps({
        "commit": commit, "variant": "Commercial", "installer": name,
        "sha256": sha, "working_tree_clean": True, "generated_frontend_changed": False,
        "classification": "unsigned engineering candidate",
    }))
    report = tmp_path / "installed-inspection-commercial.json"
    report.write_text(json.dumps({
        "status": "PASS", "variant": "Commercial", "installer": name, "installer_sha256": sha,
        "application_sha256": "b" * 64,
    }), encoding="utf-8-sig")
    (dist / f"{name}.provenance.json").write_text(json.dumps({
        "edition": "edge", "artifacts": [{"kind": "standalone-application", "sha256": "b" * 64}],
    }))
    record, _ = candidate.installer_record(tmp_path, dist, "Commercial", commit)
    assert record["sha256"] == sha
    installer.write_bytes(b"different bytes")
    with pytest.raises(ValueError, match="installed inspection"):
        candidate.installer_record(tmp_path, dist, "Commercial", commit)


def test_public_ci_never_caches_or_uploads_research_weights():
    action_text = (ROOT / ".github/actions/windows-acceptance/action.yml").read_text(encoding="utf-8")
    assert "actions/cache@" not in action_text
    assert "sentriface-research-models" not in action_text
    assert "Refuse unsupported installer scope before setup" in action_text
    assert "retain-research" not in action_text
    assert ".model-cache" not in action_text

    for wf in sorted((ROOT / ".github/workflows").glob("*.yml")):
        text = wf.read_text(encoding="utf-8")
        assert "SentriFaceEdge-*-x64.exe" not in text, f"Wildcard installer upload in {wf.name} could expose Research weights"
        assert "Research-x64.exe" not in text, f"Research installer upload in {wf.name} is forbidden"
        assert ".model-cache" not in text, f"Research model cache reference in {wf.name} is forbidden"
        assert "sentriface-research-models" not in text, f"Research model cache key in {wf.name} is forbidden"



def test_lifecycle_requires_the_actual_byom_installer_and_application_hashes():
    commercial = {"variant": "Commercial", "sha256": "a" * 64, "application_sha256": "b" * 64}
    lifecycle = {"status": "PASS", "commercial_installer_sha256": "a" * 64, "application_sha256": "b" * 64}
    candidate.require_lifecycle_identity(lifecycle, [commercial])
    with pytest.raises(ValueError, match="exactly one Commercial"):
        candidate.require_lifecycle_identity(lifecycle, [commercial, {"variant": "Research"}])
    for field in ("commercial_installer_sha256", "research_installer_sha256", "application_sha256"):
        with pytest.raises(ValueError, match=field):
            candidate.require_lifecycle_identity({**lifecycle, field: "d" * 64}, [commercial])
