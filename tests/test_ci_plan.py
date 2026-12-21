import json
import sys
from pathlib import Path

import pytest

from scripts import ci_packaging_scope as scope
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
    (["Docs/README.md"], "docs", "none", False),
    ([], "full", "dual", False),
])
def test_plan(paths, lane, mode, rehearsal):
    assert planner.plan(paths, planner.INTEGRATION, "base", "pull_request") == (lane, mode, rehearsal)


@pytest.mark.parametrize("target", [planner.DEV, planner.INTEGRATION, "refs/heads/main",
                                   "refs/heads/feature/topic", "refs/heads/release-3.1.4"])
@pytest.mark.parametrize("event", ["push", "pull_request", "merge_group"])
def test_documentation_routing_across_targets(target, event):
    paths = ["README.md", "CHANGELOG.md", "nested/Guide.MD", "docs/images/demo.webp",
             "docs/images/workflow.svg", "documentation/diagrams/a.mmd", "docs/screenshots/x.png"]
    assert planner.plan(paths, target, "base", event) == ("docs", "none", False)
    for path in ["frontend/src/app.jsx", "frontend/public/logo.svg", "src/sentriface/ui_static/assets/a.md",
                 ".github/workflows/ci.yml", "packaging/lgpl/REPLACEMENT.md", "THIRD_PARTY_NOTICES.md",
                 "docs/releases/3.1.4.md", "installer/icon.png", "docs/example.py", "unknown.png"]:
        assert planner.plan([*paths, path], target, "base", event)[0] != "docs", path


@pytest.mark.parametrize("path", [
    "docs/Setup: Windows.md", "docs/guide?.md", "docs/a*b.svg", "AUX.md",
    "docs/con.txt/guide.md", "docs/Com1/guide.md", "docs/trailing./test.md",
    "docs/trailing /test.md", "docs/quotes\".md", "docs/a|b.md", "docs/a<b>.md",
])
def test_windows_incompatible_document_paths_require_engineering(path):
    assert planner.plan([path], planner.DEV, "base", "pull_request") == ("full", "dual", False)


@pytest.mark.parametrize("event,paths,expected", [
    ("pull_request", sorted(planner.CAMPAIGN_DOCS), ("docs", "none", False)),
    ("push", ["AGENTS.md"], ("docs", "none", False)),
    ("merge_group", ["docs/model-neutrality/STATUS.md"], ("docs", "none", False)),
    ("pull_request", ["docs/RELEASE_PROCESS.md"], ("docs", "none", False)),
    ("pull_request", ["docs/model-neutrality/another.md"], ("docs", "none", False)),
    ("push", ["AGENTS.md", "frontend/src/view.jsx"], ("frontend", "none", False)),
    ("push", ["AGENTS.md", "src/sentriface/offline_guard.py"], ("full", "commercial", False)),
    ("pull_request", ["AGENTS.md", planner.REGISTER], ("full", "dual", True)),
    ("pull_request", ["AGENTS.md", ".github/workflows/ci.yml"], ("full", "dual", False)),
])
def test_dev_plan(event, paths, expected):
    assert planner.plan(paths, planner.DEV, "base", event) == expected


@pytest.fixture
def dev_repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    git = planner.git
    git("init", "-q", "-b", "dev")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.test")
    Path("AGENTS.md").write_text("Original guidance\n")
    Path("contract.md").write_text("## Existing section\n")
    Path("docs").mkdir()
    Path("docs/README.md").write_text("## Documentation map\n")
    register = Path(planner.REGISTER)
    register.parent.mkdir(parents=True)
    register.write_text(json.dumps({
        "contract": "sentriface.release-approval-register",
        "contract_version": 1,
        "items": [{"id": "blocker", "release_blocking": True, "status": "pending"}],
    }))
    git("add", ".")
    git("commit", "-qm", "Base")
    return git("rev-parse", "HEAD")


def commit_tree(message):
    planner.git("add", ".")
    planner.git("commit", "-qm", message)
    return planner.git("rev-parse", "HEAD")


def planner_environment(monkeypatch, tmp_path, base, checkout, event, *flags, target=planner.DEV):
    output = tmp_path / ".actions-output"
    output.unlink(missing_ok=True)
    monkeypatch.setenv("GITHUB_EVENT_NAME", event)
    monkeypatch.setenv("GITHUB_SHA", checkout)
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / ".actions-summary"))
    if event != "pull_request":
        payload = {"before": base, "after": checkout, "ref": target, "created": base == "0" * 40}
        if event == "merge_group":
            payload = {"merge_group": {"base_sha": base, "head_sha": checkout, "base_ref": target}}
        event_path = tmp_path / ".actions-event"
        event_path.write_text(json.dumps(payload))
        monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    monkeypatch.setattr("sys.argv", ["plan", "--base", base, "--target", target, *flags])
    return output


@pytest.mark.parametrize("operation,expected,failure", [
    ("edit", "docs", None),
    ("broken-link", "docs", "missing local link"),
    ("broken-section", "docs", "missing local section"),
    ("broken-list-link", "docs", "missing local link"),
    ("broken-reference", "docs", "missing local section"),
    ("broken-footnote", "docs", "missing local section"),
    ("broken-case-folded-footnote", "docs", "missing local link"),
    ("broken-accented-footnote", "docs", "missing local link"),
    ("broken-directory-section", "docs", "missing local section"),
    ("add", "docs", None),
    ("delete", "docs", None),
    pytest.param("symlink", "full", "regular documentation file",
                 marks=pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlink fixture")),
    ("unknown", "docs", None),
    ("register", "full", "Missing or downgraded blocking approval"),
    ("register-delete", "full", "regular approval register"),
])
def test_dev_push_compares_committed_changes(dev_repo, tmp_path, monkeypatch, operation, expected, failure):
    if operation in {"edit", "add", "broken-link", "broken-section", "broken-list-link",
                     "broken-reference", "broken-footnote", "broken-case-folded-footnote", "broken-accented-footnote",
                     "broken-directory-section"}:
        pytest.importorskip("cmarkgfm")
    agents = Path("AGENTS.md")
    if operation in {"add", "unknown"}:
        filename = "ROADMAP.md" if operation == "add" else "new-record.md"
        record = Path("docs/model-neutrality") / filename
        record.parent.mkdir(parents=True)
        record.write_text("[Guidance](../../AGENTS.md)\n")
    elif operation == "delete":
        agents.unlink()
    elif operation == "symlink":
        agents.unlink()
        agents.symlink_to(planner.REGISTER)
    elif operation == "register":
        register = Path(planner.REGISTER)
        register.write_text(json.dumps(dict(json.loads(register.read_text()), items=[])))
    elif operation == "register-delete":
        Path(planner.REGISTER).unlink()
    elif operation == "broken-section":
        agents.write_text("[Missing](contract.md#missing-heading)\n")
    elif operation == "broken-list-link":
        agents.write_text("10. Read the release notes.\n\n    See [Qualification](missing.md#qualification).\n")
    elif operation == "broken-reference":
        agents.write_text("[Qualification][guide]\n\n[guide]: contract.md#missing-heading\n")
    elif operation == "broken-footnote":
        agents.write_text("See the contract.[^guide]\n\n[^guide]: [Guide](contract.md#missing-heading)\n")
    elif operation == "broken-case-folded-footnote":
        agents.write_text("See the contract.[^GUIDE]\n\n[^guide]: See [Guide](missing.md)\n")
    elif operation == "broken-accented-footnote":
        agents.write_text("See the note.[^café]\n\n[^café]: [Missing](missing.md)\n", encoding="utf-8")
    elif operation == "broken-directory-section":
        agents.write_text("[Missing](/docs#missing-section)\n")
    else:
        agents.write_text("[Register](packaging/compliance/approval-register.json)\n"
                          if operation == "edit" else "[Missing](missing.md)\n")

    head = commit_tree(operation)
    output = planner_environment(monkeypatch, tmp_path, dev_repo, head, "push")
    if failure:
        with pytest.raises(ValueError, match=failure):
            planner.main()
    else:
        planner.main()
    values = dict(line.split("=", 1) for line in output.read_text().splitlines())
    assert values["lane"] == expected
    assert values["mode"] == ("none" if expected == "docs" else "dual")
    assert values["formal"] == "false"


def test_docs_links_check_rendered_headings_and_custom_anchors(tmp_path, monkeypatch):
    pytest.importorskip("cmarkgfm")
    monkeypatch.chdir(tmp_path)
    Path("AGENTS.md").write_text(
        "# Guidance\n[Same file](#guidance)\n[Repeated](contract.md#qualification-141-1)\n"
        "[Explicit](contract.md#custom-anchor)\n[Setext](contract.md#landed-evidence)\n"
        "[Encoded][example]\n\n[example]: contract.md#caf%C3%A9\n\n"
        "[Root](/) [Root section](/contract.md#landed-evidence)\n\n"
        "[Directory section](/docs#documentation-map) [Directory readme](/docs#readme)\n\n"
        "See the contract.[^GUIDE]\n\n[^guide]: [Guide](contract.md#landed-evidence)\n\n"
        "See the note.[^café]\n\n[^café]: A plain-text note.\n\n"
        "To link, write `[Example](#missing-section)`.\n\n"
        "    [Indented code example](#missing-section)\n",
        encoding="utf-8",
    )
    Path("contract.md").write_text(
        "## _Qualification_ (#141)\n## Qualification (#141)\n"
        "<a name='custom-anchor'></a>\n\nLanded Evidence\n---\n\n"
        "### Café\n\n```markdown\n## Example Only\n```\n",
        encoding="utf-8",
    )
    Path("docs").mkdir()
    Path("docs/README.md").write_text("## Documentation map\n")
    planner.validate_docs(["AGENTS.md"], planner.CAMPAIGN_DOCS, sections=True)
    with Path("AGENTS.md").open("a") as doc:
        doc.write("[Example](contract.md#example-only)\n")
    with pytest.raises(ValueError, match="missing local section"):
        planner.validate_docs(["AGENTS.md"], planner.CAMPAIGN_DOCS, sections=True)


@pytest.mark.parametrize("event", ["push", "merge_group"])
def test_whole_document_delta_and_late_code(dev_repo, tmp_path, monkeypatch, event):
    Path("AGENTS.md").rename("Guide with spaces.md")
    Path("contract.md").unlink()
    Path("docs/diagram.svg").write_text("<svg/>")
    commit_tree("Move, delete and add documentation")
    for index in range(305):
        Path(f"docs/guide-{index}.md").write_text("Guide")
    head = commit_tree("Documentation past the workflow path limit")
    target = "refs/heads/release-3.1.4"
    output = planner_environment(monkeypatch, tmp_path, dev_repo, head, event, "--route-only", target=target)
    planner.main()
    assert "lane=docs\nmode=none\nrehearsal=false\nformal=false" in output.read_text()

    Path("zzz.py").write_text("pass")
    head = commit_tree("Include code after documentation")
    output = planner_environment(monkeypatch, tmp_path, dev_repo, head, event, "--route-only", target=target)
    planner.main()
    assert "lane=full\nmode=dual" in output.read_text()
    assert "formal=false" in output.read_text()


@pytest.mark.parametrize("content,lane", [(b"Guide", "docs"), (b"\xff", "full"), (None, "full")])
def test_package_readme_must_remain_utf8(dev_repo, tmp_path, monkeypatch, content, lane):
    readme = Path("README.md")
    readme.write_text("Source")
    base = commit_tree("Add package description")
    if content is None:
        readme.unlink()
    else:
        readme.write_bytes(content)
    head = commit_tree("Change package description")
    output = planner_environment(monkeypatch, tmp_path, base, head, "push", "--route-only")
    planner.main()
    assert f"lane={lane}\n" in output.read_text()


@pytest.mark.parametrize("operation", ["from-code", "to-code", "executable", "symlink", "gitlink"])
def test_unsafe_document_transitions_use_full_checks(dev_repo, tmp_path, monkeypatch, operation):
    path = Path("contract.md")
    if operation == "from-code":
        path.rename("source.py")
        dev_repo = commit_tree("Add source")
        Path("source.py").rename("guide.md")
    elif operation == "to-code":
        path.rename("source.py")
    elif operation == "gitlink":
        planner.git("update-index", "--add", "--cacheinfo", f"160000,{dev_repo},nested.md")
    elif operation == "symlink":
        blob = planner.git("hash-object", "-w", "AGENTS.md")
        planner.git("update-index", "--add", "--cacheinfo", f"120000,{blob},link.md")
    else:
        planner.git("update-index", "--chmod=+x", str(path))
    if operation in {"from-code", "to-code"}:
        planner.git("add", "-A")
    planner.git("commit", "-qm", operation)
    head = planner.git("rev-parse", "HEAD")
    output = planner_environment(monkeypatch, tmp_path, dev_repo, head, "push", "--route-only")
    planner.main()
    assert "lane=full\nmode=dual" in output.read_text()


@pytest.mark.parametrize("target", [planner.DEV, "refs/heads/main", "refs/heads/feature/docs"])
def test_labeled_docs_do_not_start_windows(dev_repo, tmp_path, monkeypatch, target):
    planner.git("switch", "-qc", "topic")
    Path("README.md").write_text("Welcome")
    head = commit_tree("Add README")
    planner.git("switch", "-q", "dev")
    planner.git("merge", "--no-ff", "--no-edit", "topic")
    merge = planner.git("rev-parse", "HEAD")
    repo = {"full_name": planner.SOURCE_REPOSITORY}
    event = {"action": "labeled", "pull_request": {
        "head": {"sha": head, "repo": repo},
        "base": {"ref": target.removeprefix("refs/heads/"), "sha": dev_repo, "repo": repo},
        "labels": [{"name": "release-validation"}],
    }}
    event_file = tmp_path / ".actions-event"
    event_file.write_text(json.dumps(event))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_file))
    output = planner_environment(monkeypatch, tmp_path, dev_repo, merge, "pull_request", "--label-dedup", target=target)
    planner.main()
    assert output.read_text() == "separate=false\n"
    event["action"] = "synchronize"
    event_file.write_text(json.dumps(event))
    output = planner_environment(monkeypatch, tmp_path, dev_repo, merge, "pull_request", "--route-only", target=target)
    planner.main()
    assert "lane=docs\nmode=none\nrehearsal=false\nformal=false" in output.read_text()


@pytest.mark.parametrize("comparison", ["not-a-sha", "zeros", "unexpected-checkout"])
def test_invalid_dev_push_keeps_full_jobs_and_fails_scope(dev_repo, tmp_path, monkeypatch, comparison):
    Path("AGENTS.md").write_text("First edit\n")
    parent = commit_tree("First")
    Path("AGENTS.md").write_text("Second edit\n")
    head = commit_tree("Second")
    base = {"not-a-sha": comparison, "zeros": "0" * 40}.get(comparison, parent)
    event_head = "1" * 40 if comparison == "unexpected-checkout" else head
    output = planner_environment(monkeypatch, tmp_path, base, event_head, "push")
    with pytest.raises(ValueError, match="verified comparison"):
        planner.main()
    assert "lane=full\nmode=dual\nrehearsal=true\nformal=false" in output.read_text()


@pytest.mark.parametrize("action,kind,label,shared", [
    ("opened", "same", "packaging-acceptance", True),
    ("synchronize", "same", "release-validation", True),
    ("reopened", "same", "release-validation", True),
    ("synchronize", "different-tree", "release-validation", False),
    ("synchronize", "fork", "release-validation", False),
    ("synchronize", "wrong-parent", "release-validation", False),
    ("synchronize", "same", "unrelated", False),
    ("labeled", "same", "packaging-acceptance", False),
])
def test_dev_label_workflow_and_ordinary_planner_share_only_an_exact_candidate(
    dev_repo, tmp_path, monkeypatch, action, kind, label, shared
):
    git = planner.git
    git("switch", "-qc", "topic")
    frontend = Path("frontend/src/view.jsx")
    frontend.parent.mkdir(parents=True)
    frontend.write_text("export const feature = true;\n")
    head = commit_tree("Topic")
    git("switch", "-q", "dev")
    base = dev_repo
    if kind == "different-tree":
        Path("independent.md").write_text("Already on dev\n")
        base = commit_tree("Independent")
    git("merge", "--no-ff", "--no-edit", "topic")
    merge = git("rev-parse", "HEAD")
    base = head if kind == "wrong-parent" else base
    repo = {"full_name": planner.SOURCE_REPOSITORY}
    event = {
        "action": action,
        "pull_request": {
            "base": {"ref": "dev", "sha": base, "repo": repo},
            "head": {"sha": head, "repo": {"full_name": "fork/edge"} if kind == "fork" else repo},
            "labels": [{"name": label}],
        },
    }
    event_path = tmp_path / ".actions-event"
    event_path.write_text(json.dumps(event))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    output = planner_environment(monkeypatch, tmp_path, base, merge, "pull_request", "--label-dedup")
    planner.main()
    assert output.read_text() == f"separate={str(not shared).lower()}\n"
    output = planner_environment(monkeypatch, tmp_path, base, merge, "pull_request")
    if kind == "wrong-parent":
        with pytest.raises(ValueError, match="verified comparison"):
            planner.main()
    else:
        planner.main()
    plan = dict(line.split("=", 1) for line in output.read_text().splitlines())
    assert plan["candidate"] == (head if shared else merge)
    assert plan["lane"] == ("frontend" if label == "unrelated" and kind != "wrong-parent" else "full")
    if kind == "wrong-parent" or (shared and label == "release-validation"):
        expected = "dual", "true"
    elif shared:
        expected = "commercial", "false"
    else:
        expected = "none", "false"
    assert (plan["mode"], plan["rehearsal"]) == expected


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
        planner.validate_register_change(planner.LEGACY_MAIN, planner.DEV)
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


def test_merge_tree_and_label_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(tmp_path / "event"))
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "result"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setattr("sys.argv", ["plan", "--base", "a" * 40, "--target", planner.INTEGRATION])
    monkeypatch.setattr(planner, "verified_paths", lambda *args: ["frontend/src/view.jsx"])
    monkeypatch.setattr(planner, "git", lambda *args: "m" * 40)
    pr = {"head": {"sha": "b" * 40}, "labels": [{"name": "release-validation"}]}
    (tmp_path / "event").write_text(json.dumps({"pull_request": pr}))
    planner.main()
    result = (tmp_path / "result").read_text()
    assert "candidate=" + "b" * 40 in result and "mode=dual" in result


@pytest.mark.parametrize("change,expected_lane,formal", [
    ("app.py", "full", "true"),
    ("contract.md", "docs", "false"),
    ("extra-release-input", "full", "false"),
    ("stale-release", "full", "false"),
])
def test_release_refresh_compares_candidate_to_current_main(
        change, expected_lane, formal, tmp_path, monkeypatch, dev_repo):
    git = planner.git
    path = Path(planner.VERSION_FILE)
    path.parent.mkdir(parents=True)
    path.write_text('APP_VERSION = "3.1.4"\n')
    base = commit_tree("Initial release cut")
    git("switch", "-qc", "main", dev_repo)
    Path("contract.md" if change == "contract.md" else "app.py").write_text("updated")
    git("update-ref", "refs/remotes/origin/main", commit_tree("Advance main"))
    git("switch", "-q", "dev")
    if change == "stale-release":
        path.write_text('APP_VERSION = "3.1.4"\n# revision\n')
        commit_tree("Version change on stale base")
    else:
        git("merge", "--no-edit", "main")
        if change == "extra-release-input":
            Path("extra.py").write_text("pass")
            commit_tree("Additional release change")
    output = planner_environment(monkeypatch, tmp_path, base, git("rev-parse", "HEAD"),
                                 "push", "--route-only", target="refs/heads/release-3.1.4")
    planner.main()
    result = output.read_text().splitlines()
    assert f"lane={expected_lane}" in result
    assert f"formal={formal}" in result


@pytest.mark.parametrize("main", ["stale", "missing"])
def test_release_push_still_validates_register_without_main_ancestry(
        main, dev_repo, tmp_path, monkeypatch):
    if main == "stale":
        planner.git("switch", "-qc", "main", dev_repo)
        Path("app.py").write_text("pass")
        planner.git("update-ref", "refs/remotes/origin/main", commit_tree("Advance main"))
        planner.git("switch", "-q", "dev")
    register = Path(planner.REGISTER)
    register.write_text(json.dumps(dict(json.loads(register.read_text()), items=[])))
    head = commit_tree("Remove a blocking approval")
    planner_environment(monkeypatch, tmp_path, dev_repo, head, "push", "--route-only",
                        target="refs/heads/release-3.1.4")
    with pytest.raises(ValueError, match="Missing or downgraded blocking approval"):
        planner.main()


@pytest.mark.parametrize("event,target,formal", [
    ("push", "refs/heads/release-3.1.4", "true"),
    ("push", "refs/heads/release-v2.0.0-hardening", "false"),
    ("push", planner.INTEGRATION, "false"),
    ("pull_request", "refs/heads/release-3.1.4", "false"),
])
def test_formal_release_route_requires_exact_numeric_push(event, target, formal, tmp_path, monkeypatch, dev_repo):
    path = Path(planner.VERSION_FILE)
    path.parent.mkdir(parents=True)
    path.write_text('APP_VERSION = "3.1.4"\n')
    head = commit_tree("Version")
    base = dev_repo
    if event == "pull_request":
        planner.git("switch", "-qc", "integration", dev_repo)
        planner.git("merge", "--no-ff", "--no-edit", head)
        payload = {"pull_request": {"head": {"sha": head}, "base": {"ref": target[11:], "sha": base}}}
        event_file = tmp_path / ".actions-event"
        event_file.write_text(json.dumps(payload))
        monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_file))
        head = planner.git("rev-parse", "HEAD")
    elif formal == "true":
        planner.git("update-ref", "refs/remotes/origin/main", base)
        base = "0" * 40
    output = planner_environment(monkeypatch, tmp_path, base, head, event, target=target)
    planner.main()
    result = output.read_text()
    assert "formal=" + formal in result and "lane=full" in result


@pytest.mark.parametrize("paths,event,lane", [
    (["docs/ci-efficiency/STATUS.md"], "push", "docs"),
    (["tests/fixtures/ci-release-checkpoints.json"], "pull_request", "tooling"),
    (["tests/fixtures/ci-release-checkpoints.json", "docs/ci-efficiency/README.md"], "push", "tooling"),
    (["scripts/release_pipeline.py"], "push", "full"),
    (["tests/test_release_pipeline.py"], "push", "full"),
    (["tests/test_ci_release_checkpoints.py"], "push", "full"),
    (["tests/fixtures/ci-release-checkpoints.json", "requirements-release.lock"], "push", "full"),
    (["tests/fixtures/ci-release-checkpoints.json", "packaging/release/destinations.json"], "push", "full"),
    (["tests/fixtures/ci-release-checkpoints.json", "docs/ci-efficiency/README.md"], "merge_group", "full"),
])
def test_dev_only_routes_non_executable_release_fixtures(paths, event, lane):
    assert planner.plan(paths, planner.DEV, "base", event)[0] == lane


@pytest.mark.parametrize("operation,lane", [
    ("modified", "tooling"),
    ("removed", "full"),
    ("renamed", "full"),
])
def test_verified_fixture_edit_records_the_tested_tree(dev_repo, tmp_path, monkeypatch, capsys, operation, lane):
    path = Path("tests/fixtures/ci-release-checkpoints.json")
    path.parent.mkdir(parents=True)
    path.write_text("[]\n", encoding="utf-8")
    base = commit_tree("Add initial fixture")
    if operation == "removed":
        path.unlink()
    elif operation == "renamed":
        path.rename(path.with_name("another.json"))
    else:
        path.write_text('["cancelled"]\n', encoding="utf-8")
    head = commit_tree(operation)
    output = planner_environment(monkeypatch, tmp_path, base, head, "push")
    planner.main()
    assert f"lane={lane}" in output.read_text()
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("CI_ROUTE "))
    record = json.loads(line.removeprefix("CI_ROUTE "))
    assert record["tested_tree"] == planner.git("rev-parse", "HEAD^{tree}")
    assert record["base"] == base
    assert record["candidate"] == head
    assert record["lane"] == lane
    assert record["release-cli"] == str(lane == "tooling").lower()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX Git executable bit fixture")
def test_dev_changed_fixture_executable_mode_uses_full_qualification(dev_repo, tmp_path, monkeypatch):
    path = Path("tests/fixtures/ci-release-checkpoints.json")
    path.parent.mkdir(parents=True)
    path.write_text("[]\n", encoding="utf-8")
    base = commit_tree("Add initial fixture")
    path.chmod(0o755)
    head = commit_tree("Make fixture executable")
    output = planner_environment(monkeypatch, tmp_path, base, head, "push")
    planner.main()
    assert "lane=full\nmode=dual\nrehearsal=true" in output.read_text()


def test_failed_planner_after_diff_does_not_attest_dev_comparison(dev_repo, tmp_path, monkeypatch):
    Path("AGENTS.md").write_text("Changed guidance\n", encoding="utf-8")
    head = commit_tree("Edit guidance")
    output = planner_environment(monkeypatch, tmp_path, dev_repo, head, "push")

    def fail(*_args):
        raise OSError("Git could not read the qualification input")

    monkeypatch.setattr(planner, "plan", fail)
    with pytest.raises(ValueError, match="verified comparison"):
        planner.main()
    assert "lane=full\nmode=dual\nrehearsal=true" in output.read_text()


@pytest.mark.parametrize("entry,expected", [
    (":100644 100644 abcd abcd M\tfrontend/src/a.js", "eligible-frontend"),
    (":100644 100755 abcd abcd M\tfrontend/src/a.js", "full"),
    (":000000 100644 0000 abcd A\tfrontend/src/a.js", "full"),
    (":100644 000000 abcd 0000 D\tfrontend/src/a.js", "full"),
])
def test_native_shadow_frontend_only_compares_regular_git_modifications(monkeypatch, entry, expected):
    monkeypatch.setattr(planner, "git", lambda *args: entry)
    assert planner.native_shadow_scope(["frontend/src/a.js"], "base", "pull_request", "full", "none") == expected
    assert planner.native_shadow_scope(["frontend/src/a.js"], "base", "merge_group", "full", "none") == "full"
    assert planner.native_shadow_scope(["frontend/src/a.js", "src/unknown.py"], "base", "push", "full", "none") == "full"
    assert planner.native_shadow_scope(["frontend/src/a.js"], "base", "push", "full", "commercial") == "full"


@pytest.mark.parametrize("target", sorted(planner.LAYER_TARGETS))
@pytest.mark.parametrize("event", sorted(planner.LAYER_EVENTS))
@pytest.mark.parametrize("paths,expected", [
    (["frontend/src/view.jsx", "frontend/tests/view.test.mjs", "src/sentriface/ui_static/index.html",
      "frontend/public/icon.png", "frontend/index.html", "tests/test_browser_smoke.py", "README.md"],
     ("frontend", "none", False)),
    (["src/sentriface/engine.py", "src/sentriface/storage/new_service.py",
      "tests/test_engine.py", "docs/FEATURES_BY_TAB.md"], ("backend", "none", False)),
    (["frontend/src/view.jsx", "src/sentriface/engine.py"], ("both", "none", False)),
    (["AGENTS.md", "docs/RELEASE_PROCESS.md", *planner.COORDINATOR], ("release-tooling", "none", False)),
    (["frontend/src/view.jsx", *planner.COORDINATOR], ("frontend-tooling", "none", False)),
    (["src/sentriface/engine.py", *planner.COORDINATOR], ("backend", "none", False)),
    (["frontend/src/view.jsx", "src/sentriface/engine.py", *planner.COORDINATOR], ("both", "none", False)),
    (["frontend/src/view.jsx", "installer/test.iss"], ("full", "dual", False)),
    (["frontend/src/view.jsx", "frontend/package-lock.json"], ("full", "commercial", False)),
    (["src/sentriface/offline_guard.py"], ("full", "commercial", False)),
    (["src/sentriface/secure_storage.py"], ("full", "dual", False)),
    (["src/sentriface/secure_files.py"], ("full", "dual", False)),
    (["src/sentriface/auth.py"], ("full", "dual", False)),
    (["src/sentriface/auth_recovery.py"], ("full", "dual", False)),
    (["src/sentriface/recovery_volumes.py"], ("full", "dual", False)),
    (["src/sentriface/backup_crypto.py"], ("full", "dual", False)),
    (["src/sentriface/storage/sqlite_migrations.py"], ("full", "dual", False)),
    (["frontend/src/aux.js"], ("full", "dual", False)),
    (["src/sentriface/engine.py", "scripts/unrecognized.py"], ("full", "dual", False)),
    (["scripts/release_cut.py", planner.REGISTER], ("full", "dual", True)),
    ([".github/workflows/ci.yml"], ("full", "dual", False)),
])
def test_owner_layer_policy(paths, target, event, expected):
    assert planner.plan(paths, target, "base", event) == expected


@pytest.mark.parametrize("target", sorted(planner.LAYER_TARGETS))
@pytest.mark.parametrize("event", sorted(planner.LAYER_EVENTS))
def test_coordinator_addition_uses_focused_lane(dev_repo, tmp_path, monkeypatch, target, event):
    git = planner.git
    if event == "pull_request":
        git("switch", "-qc", "coordinator")
    for path in planner.COORDINATOR:
        file = Path(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("# offline fixture\n", encoding="utf-8")
    head = commit_tree("Add owner-side coordinator and test")
    if event == "pull_request":
        git("switch", "-q", "dev")
        git("merge", "--no-ff", "--no-edit", "coordinator")
        payload = {"pull_request": {"head": {"sha": head}, "base": {
            "ref": target.removeprefix("refs/heads/"), "sha": dev_repo}}}
        event_path = tmp_path / ".actions-event"
        event_path.write_text(json.dumps(payload))
        monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
        head = git("rev-parse", "HEAD")
    output = planner_environment(monkeypatch, tmp_path, dev_repo, head, event, "--route-only", target=target)
    planner.main()
    values = dict(line.split("=", 1) for line in output.read_text().splitlines())
    assert (values["lane"], values["mode"], values["formal"]) == ("release-tooling", "none", "false")


@pytest.mark.parametrize("operation", ["missing-test", "deleted-test", "executable-ui", "symlink-backend"])
def test_unsafe_layer_delta_keeps_full_route(dev_repo, tmp_path, monkeypatch, operation):
    if operation == "symlink-backend" and sys.platform == "win32":
        pytest.skip("POSIX symbolic link fixture")
    if operation in {"missing-test", "deleted-test"}:
        source = Path("scripts/release_cut.py")
        source.parent.mkdir()
        source.write_text("# coordinator\n")
        if operation == "deleted-test":
            test = Path("tests/test_release_cut.py")
            test.parent.mkdir()
            test.write_text("# tests\n")
            dev_repo = commit_tree("Initial coordinator")
            test.unlink()
    elif operation == "executable-ui":
        path = Path("frontend/src/a.js")
        path.parent.mkdir(parents=True)
        path.write_text("export const x = 1;\n")
        planner.git("add", str(path))
        planner.git("update-index", "--chmod=+x", str(path))
    else:
        path = Path("src/sentriface/engine.py")
        path.parent.mkdir(parents=True)
        path.symlink_to("../../AGENTS.md")
    if operation == "executable-ui":
        planner.git("commit", "-qm", "Executable frontend file")
        head = planner.git("rev-parse", "HEAD")
    else:
        head = commit_tree(operation)
    output = planner_environment(monkeypatch, tmp_path, dev_repo, head, "push", "--route-only")
    planner.main()
    assert "lane=full\nmode=dual\nrehearsal=true" in output.read_text()


def test_workflow_selects_only_the_planned_layers():
    # Check the deployed job conditions, including the full/unknown fallback;
    # keep this independent of hosted Actions or a new YAML dependency.
    import re
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml").read_text()
    def condition(job):
        section = workflow.split(f"  {job}:\n", 1)[1]
        return section.split("    if:", 1)[1].splitlines()[0]
    def lane_list(job):
        return set(json.loads(re.search(r"fromJSON\('([^']+)'\)", condition(job)).group(1)))
    rehearsal_step = workflow.split("Validate release orchestration with synthetic destinations", 1)[1]
    assert rehearsal_step.splitlines()[1].strip() == "if: steps.scope.outputs.release-cli == 'true'"
    assert 'release_pipeline.py validate --ref "$GITHUB_REF" --rehearsal' in rehearsal_step.split("      - name:", 1)[0]
    backend_skip = lane_list("backend")
    frontend_skip = lane_list("frontend")
    assert frontend_skip == lane_list("lint-and-browser-smoke")
    tooling_run = lane_list("release-tooling")
    for lane, expected in {
        "docs": (False, False, False),
        "tooling": (False, False, False),
        "frontend": (False, True, False),
        "backend": (True, False, False),
        "both": (True, True, False),
        "release-tooling": (False, False, True),
        "frontend-tooling": (False, True, True),
        "full": (True, True, False),
        "unknown": (True, True, False),
    }.items():
        assert (lane not in backend_skip, lane not in frontend_skip, lane in tooling_run) == expected
    assert all("needs.packaging-scope.result != 'success'" in condition(job)
               for job in ("backend", "frontend", "lint-and-browser-smoke"))
    assert "needs.packaging-scope.result == 'success'" in condition("release-tooling")
    # Tooling test failure must not become a scope failure and start a Windows build.
    assert "needs: packaging-scope" in workflow.split("  commercial-candidate:\n", 1)[1].split("    if:", 1)[0]
    assert "needs: [packaging-scope, backend, frontend, lint-and-browser-smoke]" in workflow


def test_backend_layer_still_checks_protected_shared_contracts(dev_repo):
    path = Path("src/sentriface/api_server.py")
    path.parent.mkdir(parents=True)
    path.write_text("def main():\n    return 1\ndef business():\n    return 1\n")
    base = commit_tree("Shared contract baseline")
    path.write_text("def main():\n    return 1\ndef business():\n    return 2\n")
    commit_tree("Ordinary backend change")
    assert planner.plan([path.as_posix()], planner.DEV, base, "push") == ("backend", "none", False)
    path.write_text("def main():\n    return 2\ndef business():\n    return 2\n")
    commit_tree("Protected native startup change")
    assert planner.plan([path.as_posix()], planner.DEV, base, "push") == ("full", "dual", False)

@pytest.mark.parametrize("label", sorted(planner.ACCEPTANCE_LABELS))
@pytest.mark.parametrize("file", ["frontend/src/view.jsx", "src/sentriface/engine.py"])
def test_main_explicit_acceptance_runs_both_suites_without_duplicate_installer(
    dev_repo, tmp_path, monkeypatch, label, file
):
    git = planner.git
    git("switch", "-qc", "topic")
    path = Path(file)
    path.parent.mkdir(parents=True)
    path.write_text("# changed source\n")
    head = commit_tree("Topic")
    git("switch", "-q", "dev")
    git("merge", "--no-ff", "--no-edit", "topic")
    merge = git("rev-parse", "HEAD")
    target = "refs/heads/main"
    repo = {"full_name": planner.SOURCE_REPOSITORY}
    event = {"action": "synchronize", "pull_request": {
        "base": {"ref": "main", "sha": dev_repo, "repo": repo},
        "head": {"sha": head, "repo": repo},
        "labels": [{"name": label}],
    }}
    event_path = tmp_path / ".actions-event"
    event_path.write_text(json.dumps(event))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    output = planner_environment(monkeypatch, tmp_path, dev_repo, merge, "pull_request", "--label-dedup", target=target)
    planner.main()
    assert output.read_text() == "separate=true\n"
    output = planner_environment(monkeypatch, tmp_path, dev_repo, merge, "pull_request", "--route-only", target=target)
    planner.main()
    values = dict(line.split("=", 1) for line in output.read_text().splitlines())
    assert values["candidate"] == merge
    assert values["release-cli"] == "false"
    assert (values["lane"], values["mode"], values["rehearsal"]) == ("full", "none", "false")


@pytest.mark.parametrize("target,file", [
    (planner.DEV, "tests/fixtures/ci-release-checkpoints.json"),
    (planner.INTEGRATION, "scripts/release_pipeline.py"),
])
@pytest.mark.parametrize("same_tree", [True, False])
@pytest.mark.parametrize("label", sorted(planner.ACCEPTANCE_LABELS))
def test_acceptance_keeps_release_cli_rehearsal(dev_repo, tmp_path, monkeypatch, target, file, same_tree, label):
    git = planner.git
    path = Path(file)
    path.parent.mkdir(parents=True)
    path.write_text("[]\n")
    base = commit_tree("Existing release input")
    git("switch", "-qc", "topic")
    path.write_text("[1]\n")
    head = commit_tree("Edit release input")
    git("switch", "-q", "dev")
    if not same_tree:
        Path("independent.md").write_text("Base advanced\n")
        base = commit_tree("Independent")
    git("merge", "--no-ff", "--no-edit", "topic")
    merge = git("rev-parse", "HEAD")
    repo = {"full_name": planner.SOURCE_REPOSITORY}
    event = {"action": "synchronize", "pull_request": {
        "base": {"ref": target.removeprefix("refs/heads/"), "sha": base, "repo": repo},
        "head": {"sha": head, "repo": repo},
        "labels": [{"name": label}],
    }}
    event_path = tmp_path / ".actions-event"
    event_path.write_text(json.dumps(event))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    output = planner_environment(monkeypatch, tmp_path, base, merge, "pull_request", "--route-only", target=target)
    planner.main()
    values = dict(line.split("=", 1) for line in output.read_text().splitlines())
    assert values["lane"] == "full"
    assert values["candidate"] == (head if same_tree else merge)
    assert values["release-cli"] == "true"
    if not same_tree:
        assert (values["mode"], values["rehearsal"]) == ("none", "false")


def test_edition_policy_requires_installer_qualification():
    assert scope.classify(["src/sentriface/recognition_policy.py"], "refs/heads/dev") == "dual"
