"""Replay the public-safe receipt and read-only GitHub metadata; never run installers."""
import copy
import io
import json
import zipfile
from pathlib import Path

import pytest

from scripts import ci_dev_reuse as reuse

ROOT = Path(__file__).resolve().parents[1]


def encode(value):
    return json.dumps(value).encode()


def archive(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as out:
        for name, data in files.items():
            out.writestr(name, data)
    return buffer.getvalue()


@pytest.fixture
def pilot(monkeypatch):
    base, head, checkout, landed, tree = [letter * 40 for letter in "abcde"]
    repo = {"full_name": reuse.REPO, "id": 12345}
    owner = reuse.REPO.split("/")[0]
    checksum, app = reuse.sha(b"exe"), reuse.sha(b"app")
    locks = [reuse.sha(Path(x).read_bytes()) for x in
             ("requirements-release.lock", "frontend/package-lock.json")]
    environment = {key: "fixture" for key in ("python", "node", "nuitka", "platform",
                   "runner_architecture", "runner_image", "runner_image_version", "compiler", "inno")}
    # The source version is not hardcoded by production; fixture follows it.
    version = Path("src/sentriface/_version.py").read_text().split('"')[-2]
    name = f"SentriFaceEdge-{version}-Commercial-x64.exe"
    files = {
        "manifest-commercial.json": encode(dict(schema_version=1, commit=checkout,
            variant="Commercial", installer=name, sha256=checksum, working_tree_clean=True,
            generated_frontend_changed=False, classification="unsigned engineering candidate")),
        "installed-inspection-commercial.json": encode(dict(status="PASS", variant="Commercial",
            installer=name, installer_sha256=checksum, application_sha256=app)),
        "installer-lifecycle-rehearsal.json": encode(dict(status="PASS",
            commercial_installer_sha256=checksum, application_sha256=app)),
        name + ".sha256": f"{checksum}  {name}\n".encode(),
        "artifact-inspection-commercial.json": encode(dict(status="PASS", version=version,
            expected_architecture="AMD64",
            installer=dict(path=name, sha256=checksum, architecture="AMD64", size=3))),
        "dependency-inventory.json": encode({"build_tools": []}),
        "packaged-runtime.json": encode({"status": "PASS"}),
    }
    evidence = {key: {"sha256": reuse.sha(files[filename])} for key, filename in
                [("artifact_inspection", "artifact-inspection-commercial.json"),
                 ("packaged_runtime", "packaged-runtime.json"),
                 ("dependency_inventory", "dependency-inventory.json")]}
    evidence["release_lock"] = {"sha256": locks[0]}
    files[name + ".provenance.json"] = encode(dict(contract="sentriface.release-provenance",
        contract_version=2, version=version, commit=checkout, variant="Commercial",
        target_architecture="AMD64", working_tree_clean=True, development_build=True,
        authenticode_signed=False, models_bundled=False, private_license_key_bundled=False,
        artifacts=[dict(kind="installer", name=name, size=3, sha256=checksum),
                   dict(kind="standalone-application", sha256=app)], evidence=evidence))
    report = dict(contract="sentriface.windows-ci-acceptance", contract_version=1,
        scope="commercial", actions_repository=reuse.REPO, actions_workflow=reuse.WORKFLOW_NAME,
        actions_job="commercial-candidate", actions_run_id="22", actions_run_attempt="1",
        qualification_mode="commercial", rehearsal="false", pr_head_sha=head, base_sha=base,
        tree_sha=tree, checkout_sha=checkout, requested_sha=checkout, lock_blobs=[tree, tree],
        frontend_tree_sha=tree, release_lock_sha256=locks[0], frontend_lock_sha256=locks[1],
        native_runtime_sha256=reuse.sha(files["packaged-runtime.json"]),
        dependency_inventory_sha256=reuse.sha(files["dependency-inventory.json"]),
        installer_lifecycle_sha256=reuse.sha(files["installer-lifecycle-rehearsal.json"]),
        requires_successful_actions_job=True, environment=environment,
        installers=[dict(variant="Commercial", installer=name, sha256=checksum,
                         application_sha256=app,
                         inspection_sha256=reuse.sha(files["installed-inspection-commercial.json"]),
                         provenance_sha256=reuse.sha(files[name + ".provenance.json"]))])
    files["packaging-acceptance.json"] = encode(report)
    raw = archive(files)
    artifact = dict(name=reuse.ARTIFACT, id=9, workflow_run={"id": 22, "head_sha": head,
                    "repository_id": repo["id"], "head_repository_id": repo["id"]},
                    size_in_bytes=len(raw), expired=False, digest="sha256:" + reuse.sha(raw))
    pr = dict(number=184, merged=True, merged_at="today", merge_commit_sha=landed,
              merged_by={"login": owner}, base={"ref": "dev", "repo": repo},
              head={"sha": head, "repo": repo})
    run = dict(event="pull_request", path=reuse.common.WORKFLOW, repository=repo,
               head_repository=repo, head_sha=head, status="completed", conclusion="success",
               run_attempt=1, id=22, workflow_id=123, created_at="2026-12-18T00:00:00Z")
    jobs = [dict(name=n, run_id=22, run_attempt=1, status="completed", conclusion="success", id=i)
            for i, n in enumerate(sorted(reuse.REQUIRED_JOBS))]
    for job in jobs:
        if job["name"] == "windows-package":
            job["check_run_url"] = f"https://api.github.com/repos/{reuse.REPO}/check-runs/77"
    rules = [
        dict(type="update", ruleset_id=1),
        dict(type="pull_request", ruleset_id=2, parameters=dict(required_approving_review_count=1,
                                                               dismiss_stale_reviews_on_push=True)),
        dict(type="required_status_checks", ruleset_id=2, parameters=dict(
            strict_required_status_checks_policy=True,
            required_status_checks=[dict(context="windows-package", integration_id=15368)])),
        dict(type="deletion", ruleset_id=2), dict(type="non_fast_forward", ruleset_id=2),
    ]
    for rule in rules:
        rule.update(ruleset_source_type="Repository", ruleset_source=reuse.REPO)
    responses = {
        "branches/dev": {"protected": True, "commit": {"sha": landed}},
        "rules/branches/dev?per_page=100": rules,
        "rules/branches/dev?per_page=100&page=2": [],
        "pulls/184": pr,
        f"git/commits/{head}": {"tree": {"sha": tree}},
        f"git/commits/{checkout}": {"parents": [{"sha": base}, {"sha": head}], "tree": {"sha": tree}},
        f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=100":
            dict(total_count=1, workflow_runs=[run]),
        "actions/workflows/ci.yml": {"id": 123},
        "actions/runs/22/jobs?per_page=100": {"jobs": jobs, "total_count": len(jobs)},
        "actions/runs/22/artifacts?per_page=100": {"artifacts": [artifact], "total_count": 1},
        "actions/artifacts/9/zip": raw, "actions/runs/22": run,
        "check-runs/77": dict(name="windows-package", status="completed", conclusion="success",
                             head_sha=checkout, app={"id": 15368, "slug": "github-actions"}),
    }
    for ident in (1, 2):
        responses[f"rulesets/{ident}"] = dict(id=ident, enforcement="active", source=reuse.REPO,
            source_type="Repository", target="branch", updated_at="2026-12-01T00:00:00Z",
            conditions={}, rules=[r for r in rules if r["ruleset_id"] == ident])
    monkeypatch.setattr(reuse.common, "api", lambda path, **kwargs: responses[path])
    monkeypatch.setattr(reuse.common, "git", lambda command, ref, *args:
                        "src/sentriface/hardware.py" if command == "diff" else
                        {"HEAD": landed, "HEAD^1": base}.get(ref, tree))
    approval = dict(version=1, owner=owner, owner_reviewed_rules_and_receipt_only=True,
                    base=base, head=head, pr=184, run_id=22,
                    artifact_id=9, artifact_digest=artifact["digest"],
                    environment_sha256=reuse.common.fingerprint(environment),
                    rules_sha256=reuse.rule_snapshot()[0])
    return dict(base=base, landed=landed, approval=approval, responses=responses, files=files,
                artifact=artifact, report=report, name=name)


def verify(pilot, mode="commercial", rehearsal="false"):
    return reuse.verify(pilot["base"], pilot["landed"], pilot["approval"], mode, rehearsal)


def replace_archive(pilot):
    raw = archive(pilot["files"])
    digest = "sha256:" + reuse.sha(raw)
    pilot["artifact"].update(size_in_bytes=len(raw), digest=digest)
    pilot["approval"]["artifact_digest"] = digest
    pilot["responses"]["actions/artifacts/9/zip"] = raw


def test_exact_receipt_reuses_qualification_not_binary(pilot):
    result = verify(pilot)
    assert "run 22 attempt 1" in result and "No installer bytes recovered" in result


@pytest.mark.parametrize("path,key,value", [
    ("branches/dev", "protected", False),
    ("rulesets/1", "updated_at", "2026-12-19T00:00:00Z"),
    ("branches/dev", "commit", {"sha": "f" * 40}),
    ("rulesets/2", "enforcement", "evaluate"),
    ("pulls/184", "merged", False),
    ("pulls/184", "merged_by", {"login": "other"}),
    ("actions/runs/22", "run_attempt", 2),
    ("actions/runs/22", "created_at", "2026-11-01T00:00:00Z"),
    ("actions/runs/22", "conclusion", "failure"),
    ("actions/runs/22", "head_repository", {"full_name": "fork"}),
    ("actions/runs/22/jobs?per_page=100", "total_count", 100),
    ("actions/runs/22/artifacts?per_page=100", "total_count", 100),
    ("check-runs/77", "app", {"id": 2, "slug": "other"}),
    ("check-runs/77", "head_sha", "f" * 40),
])
def test_refuse_untrusted_metadata(pilot, path, key, value):
    pilot["responses"][path][key] = value
    with pytest.raises(ValueError):
        verify(pilot)


@pytest.mark.parametrize("kind", ["missing", "wrong", "incomplete", "changed_policy", "rehearsal", "dual"])
def test_refuse_unapproved_or_sensitive_routes(pilot, monkeypatch, kind):
    mode, rehearsal = "commercial", "false"
    if kind == "missing":
        pilot["approval"] = {}
    elif kind == "wrong":
        pilot["approval"]["head"] = "f" * 40
    elif kind == "incomplete":
        pilot["responses"]["rules/branches/dev?per_page=100&page=2"] = [{}]
    elif kind == "changed_policy":
        git = reuse.common.git
        monkeypatch.setattr(reuse.common, "git", lambda *a: ".github/workflows/ci.yml" if a[0] == "diff" else git(*a))
    elif kind == "rehearsal":
        rehearsal = "true"
    elif kind == "dual":
        mode = "dual"
    with pytest.raises(ValueError):
        verify(pilot, mode, rehearsal)


@pytest.mark.parametrize("kind", ["expired", "corrupt", "binary", "missing", "traversal", "duplicate",
                                  "runtime", "lifecycle", "provenance", "checksum", "wrong_tree",
                                  "wrong_environment", "wrong_lock"])
def test_refuse_bad_receipts(pilot, kind):
    files, name = pilot["files"], pilot["name"]
    if kind == "expired":
        pilot["artifact"]["expired"] = True
    elif kind == "corrupt":
        pilot["responses"]["actions/artifacts/9/zip"] = b"not a ZIP"
    else:
        if kind == "binary":
            files[name] = b"installer"
        elif kind == "missing":
            del files["manifest-commercial.json"]
        elif kind == "traversal":
            files["../" + name + ".sha256"] = files[name + ".sha256"]
        elif kind == "duplicate":
            files["other/" + name + ".sha256"] = files[name + ".sha256"]
        elif kind == "runtime":
            files["packaged-runtime.json"] = encode({"status": "FAIL"})
        elif kind == "lifecycle":
            files["installer-lifecycle-rehearsal.json"] = encode({"status": "FAIL"})
        elif kind == "provenance":
            files[name + ".provenance.json"] = encode({"models_bundled": True})
        elif kind == "checksum":
            files[name + ".sha256"] = b"wrong"
        else:
            report = copy.deepcopy(pilot["report"])
            if kind == "wrong_tree":
                report["tree_sha"] = "f" * 40
            elif kind == "wrong_environment":
                report["environment"]["compiler"] = "other"
            elif kind == "wrong_lock":
                report["release_lock_sha256"] = "f" * 64
            files["packaging-acceptance.json"] = encode(report)
        replace_archive(pilot)
    with pytest.raises(ValueError):
        verify(pilot)


@pytest.mark.parametrize("event,ref,approval", [
    ("pull_request", "refs/heads/dev", "{}"),
    ("push", "refs/heads/main", "{}"),
    ("push", "refs/heads/release-3.1.0", "{}"),
    ("push", "refs/heads/dev", ""),
    ("push", "refs/heads/dev", "not-json"),
])
def test_cli_defaults_to_fresh(monkeypatch, tmp_path, event, ref, approval, capsys):
    monkeypatch.setattr(reuse.sys, "argv", ["ci_dev_reuse.py"])
    for key, value in dict(GITHUB_EVENT_NAME=event, GITHUB_REF=ref, DEV_WINDOWS_REUSE_APPROVAL=approval,
                           GITHUB_SHA="a"*40, BASE_SHA="b"*40, MODE="commercial",
                           REHEARSAL="false", GITHUB_OUTPUT=str(tmp_path / "output")).items():
        monkeypatch.setenv(key, value)
    reuse.main()
    assert "Run fresh qualification" in capsys.readouterr().out
    assert not (tmp_path / "output").exists()


def test_workflow_reuse_only_on_dev_engineering_push():
    yaml = pytest.importorskip("yaml")
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    scope = workflow["jobs"]["packaging-scope"]
    step = next(s for s in scope["steps"] if s.get("id") == "reuse-dev")
    assert "github.event_name == 'push'" in step["if"]
    assert "github.ref == 'refs/heads/dev'" in step["if"]
    assert "steps.scope.outputs.mode == 'commercial'" in step["if"]
    assert "steps.scope.outputs.rehearsal == 'false'" in step["if"]
    assert "steps.scope.outputs.formal == 'false'" in step["if"]
    assert "steps.reuse-dev.outputs.verified" in scope["outputs"]["verified"]
    assert "needs.packaging-scope.outputs.verified != 'true'" in workflow["jobs"]["commercial-candidate"]["if"]
    assert "FORMAL" in workflow["jobs"]["windows-package"]["steps"][0]["run"]


def test_deterministic_windows_lock_checkout_bytes():
    path = "requirements-release.lock"
    data = Path(path).read_bytes()
    assert reuse.sha(data) in reuse.checkout_digests(path)
    assert reuse.sha(data.replace(b"\n", b"\r\n")) in reuse.checkout_digests(path)
    assert reuse.sha(data + b" ") not in reuse.checkout_digests(path)


def test_artifact_wrong_repository_is_refused(pilot):
    pilot["artifact"]["workflow_run"]["repository_id"] = 999
    with pytest.raises(ValueError, match="receipt custody"):
        verify(pilot)


def test_approval_must_explicitly_accept_receipt_only(pilot):
    pilot["approval"].pop("owner_reviewed_rules_and_receipt_only")
    with pytest.raises(ValueError, match="owner approval"):
        verify(pilot)
