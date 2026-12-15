import json
from pathlib import Path

import pytest

from scripts import ci_plan as planner
from scripts.ci_private_acceptance import verify


@pytest.mark.parametrize("paths,lane,mode,rehearsal", [
    (["docs/FEATURES_BY_TAB.md"], "docs", "none", False),
    (["docs/RELEASE_PROCESS.md", *planner.TOOLS], "tooling", "none", False),
    (["scripts/release_pipeline.py"], "tooling", "none", False),
    (["scripts/release_pipeline.py", "frontend/src/view.jsx"], "full", "commercial", True),
    ([".github/workflows/release.yml"], "full", "dual", True),
    (["packaging/lgpl/sources.json"], "full", "dual", True),
    (["docs/p14/P14_RELEASE_ACCEPTANCE.md"], "full", "dual", False),
    (["installer/test.iss", planner.REGISTER], "full", "dual", True),
    (["src/sentriface/licensing/new.py"], "full", "dual", False),
    (["src/sentriface/recovery.py"], "full", "dual", False),
    (["src/sentriface/offline_guard.py"], "full", "commercial", False),
    (["frontend/src/app.jsx"], "full", "none", False),
    (["docs/README.md", "unknown"], "full", "dual", False),
    (["Docs/README.md"], "full", "dual", False),
    ([], "full", "dual", False),
])
def test_plan(paths, lane, mode, rehearsal):
    assert planner.plan(paths, planner.INTEGRATION, "base", "pull_request") == (lane, mode, rehearsal)


def test_protected_targets_keep_full_checks():
    for target in ("refs/heads/main", "refs/heads/release-2.0.0"):
        assert planner.plan(["docs/README.md"], target, "base", "push")[:2] == ("full", "commercial")
    assert planner.plan(["docs/README.md"], planner.INTEGRATION, "base", "merge_group")[0] == "full"


def test_register_cannot_lose_blockers():
    register = json.loads(Path(planner.REGISTER).read_text())
    planner.validate_register(register, register)
    with pytest.raises(ValueError):
        planner.validate_register(register, dict(register, items=[]))


def test_initial_register_is_limited_to_reviewed_main_promotion(monkeypatch):
    def git(*args):
        if args == ("ls-tree", "HEAD", "--", planner.REGISTER):
            return f"100644 blob {planner.INITIAL_REGISTER}\t{planner.REGISTER}"
        if args == ("show", planner.INITIAL_REGISTER):
            return Path(planner.REGISTER).read_text(encoding="utf-8")
        raise OSError("Missing base register")

    monkeypatch.setattr(planner, "git", git)
    planner.validate_register_change(planner.LEGACY_MAIN, "refs/heads/main")
    with pytest.raises(OSError):
        planner.validate_register_change(planner.LEGACY_MAIN, planner.INTEGRATION)
    with pytest.raises(OSError):
        planner.validate_register_change("a" * 40, "refs/heads/main")
    monkeypatch.setattr(planner, "git", lambda *args: "100644 blob other")
    with pytest.raises(ValueError, match="reviewed initial"):
        planner.validate_register_change(planner.LEGACY_MAIN, "refs/heads/main")


def test_private_receipt():
    receipt = dict(commit="a" * 40, tree="b" * 40, scope="dual", status="PASS", run_id="123",
                   attempt="1", lifecycle_sha256="c" * 64,
                   repository="suraj-singh12/sentriface-edge-research-installers")
    verify(receipt, receipt["commit"], receipt["tree"])
    for key in receipt:
        with pytest.raises(ValueError):
            verify(dict(receipt, **{key: "wrong"}), receipt["commit"], receipt["tree"])


def test_public_download_blocked_before_network(monkeypatch, tmp_path):
    from scripts import acquire_research_models as models

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REPOSITORY", "suraj-singh12/sentri-face-edge")
    monkeypatch.setattr(models.urllib.request, "urlopen", lambda *a, **kw: pytest.fail("network"))
    with pytest.raises(RuntimeError, match="denied"):
        models._download("https://example.invalid", tmp_path / "archive", "fixture")


def test_merge_tree_and_label_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(tmp_path / "event"))
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "result"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setattr("sys.argv", ["plan", "--base", "a" * 40, "--target", planner.INTEGRATION])
    monkeypatch.setattr(planner.scope, "changed_paths", lambda base: ["frontend/src/view.jsx"])
    monkeypatch.setattr(planner, "git", lambda *args: "m" * 40)
    pr = {"head": {"sha": "b" * 40}, "labels": [{"name": "release-validation"}]}
    (tmp_path / "event").write_text(json.dumps({"pull_request": pr}))
    planner.main()
    result = (tmp_path / "result").read_text()
    assert "candidate=" + "b" * 40 in result and "mode=dual" in result


@pytest.mark.parametrize("event,target,formal", [
    ("push", "refs/heads/release-3.1.4", "true"),
    ("push", "refs/heads/release-v2.0.0-hardening", "false"),
    ("push", planner.INTEGRATION, "false"),
    ("pull_request", "refs/heads/release-3.1.4", "false"),
])
def test_formal_release_route_requires_exact_numeric_push(event, target, formal, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", event)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "result"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setattr("sys.argv", ["plan", "--base", "a" * 40, "--target", target])
    monkeypatch.setattr(planner.scope, "changed_paths", lambda base: ["src/sentriface/_version.py"])
    monkeypatch.setattr(planner, "git", lambda *args: "a" * 40)
    planner.main()
    result = (tmp_path / "result").read_text()
    assert "formal=" + formal in result and "lane=full" in result
