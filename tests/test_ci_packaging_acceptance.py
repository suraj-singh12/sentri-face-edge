"""Exercise the CI scope and immutable checkout contracts without a runner."""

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
    (["frontend/index.html"], "refs/heads/v2-hardening-followups", "commercial"),
    (["frontend/public/new-icon.png"], "refs/heads/v2-hardening-followups", "commercial"),
    (["src/sentriface/offline_guard.py"], "refs/heads/v2-hardening-followups", "commercial"),
    (["installer/SentriFaceEdge.iss", "pyproject.toml"], "refs/heads/main", "dual"),
    (["scripts/rehearse_windows_installer_lifecycle.ps1"], "refs/heads/v2-hardening-followups", "dual"),
])
def test_acceptance_scope(paths, target, expected):
    assert scope.classify(paths, target) == expected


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
    name = "SentriFaceEdge-2.0.0-Commercial-x64.exe"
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
    }), encoding="utf-8-sig")
    (dist / f"{name}.provenance.json").write_text(json.dumps({
        "artifacts": [{"kind": "standalone-application", "sha256": "b" * 64}],
    }))
    record, _ = candidate.installer_record(tmp_path, dist, "Commercial", commit)
    assert record["sha256"] == sha
    installer.write_bytes(b"different bytes")
    with pytest.raises(ValueError, match="installed inspection"):
        candidate.installer_record(tmp_path, dist, "Commercial", commit)
