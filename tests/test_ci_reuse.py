"""Replay Actions metadata and inert bytes without dispatching any workflow."""
import hashlib
import io
import json
import zipfile

import pytest

from scripts import ci_reuse as reuse


def sha(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def evidence(monkeypatch):
    base, head, checkout, landed, tree = [letter * 40 for letter in "abcde"]
    repo = {"full_name": reuse.REPO}
    pr = dict(number=140, merged_at="today", merge_commit_sha=landed,
              merged_by={"login": "suraj-singh12"}, base={"ref": reuse.BRANCH},
              head={"sha": head, "repo": repo})
    run = dict(event="pull_request", path=reuse.WORKFLOW, repository=repo,
               head_repository=repo, head_sha=head, status="completed",
               conclusion="success", run_attempt=1, id=22)
    jobs = [dict(name=name, run_id=22, run_attempt=1, status="completed",
                 conclusion="success", id=index) for index, name in enumerate(
                     ["packaging-scope", "commercial-candidate", "windows-package"])]
    environment = {key: "fixture" for key in ("python", "node", "nuitka", "platform",
                   "runner_architecture", "runner_image", "runner_image_version", "compiler", "inno")}
    installer = "SentriFaceEdge-1.2.3-Commercial-x64.exe"
    application = sha(b"app")
    lifecycle = json.dumps(dict(status="PASS", commercial_installer_sha256=sha(b"exe"),
                                application_sha256=application)).encode()
    report = dict(contract="sentriface.windows-ci-acceptance", contract_version=1,
                  scope="commercial", actions_repository=reuse.REPO, actions_job="commercial-candidate",
                  actions_run_id="22", actions_run_attempt="1", qualification_mode="commercial",
                  rehearsal="false", pr_head_sha=head, base_sha=base, tree_sha=tree,
                  checkout_sha=checkout, requested_sha=checkout, lock_blobs=[tree, tree],
                  frontend_tree_sha=tree, environment=environment, installer_lifecycle_sha256=sha(lifecycle),
                  installers=[dict(variant="Commercial", installer=installer, sha256=sha(b"exe"), application_sha256=application,
                                   inspection_sha256=sha(b"inspection"), provenance_sha256=sha(b"source"))])
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("qa/packaging-acceptance.json", json.dumps(report))
        archive.writestr("qa/" + installer, b"exe")
        archive.writestr("qa/installer-lifecycle-rehearsal.json", lifecycle)
        archive.writestr("qa/installed-inspection-commercial.json", b"inspection")
        archive.writestr("dist/" + installer + ".provenance.json", b"source")
    raw = buffer.getvalue()
    artifact = dict(name=reuse.ARTIFACT, id=9, workflow_run={"id": 22}, size_in_bytes=len(raw),
                    expired=False, digest="sha256:" + sha(raw))
    responses = {
        f"commits/{landed}/pulls": [pr], "pulls/140": pr,
        f"git/commits/{head}": {"tree": {"sha": tree}},
        f"git/commits/{checkout}": {"parents": [{"sha": base}, {"sha": head}], "tree": {"sha": tree}},
        f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=100":
            dict(total_count=1, workflow_runs=[run]),
        "actions/runs/22/jobs?per_page=100": {"jobs": jobs},
        "actions/runs/22/artifacts?per_page=100": {"artifacts": [artifact]},
        "actions/artifacts/9/zip": raw, "actions/runs/22": run,
    }
    monkeypatch.setattr(reuse, "api", lambda path, **kwargs: responses[path])
    monkeypatch.setattr(reuse, "git", lambda command, ref, *args:
                        "" if command == "diff" else {"HEAD": landed, "HEAD^1": base}.get(ref, tree))
    return (base, landed, reuse.fingerprint(environment), "commercial", "false"), run, jobs, artifact, pr


def test_verified_landing(evidence):
    args, *_ = evidence
    assert "run 22 attempt 1 job 1, artifact 9" in reuse.verify(*args)


@pytest.mark.parametrize("index,key,value", [
    (1, "run_attempt", 2), (1, "conclusion", "cancelled"), (1, "event", "push"),
    (1, "head_repository", {"full_name": "fork/repo"}), (1, "path", "other.yml"),
    (2, "conclusion", "skipped"), (2, "run_id", 777), (2, "run_attempt", 2),
    (3, "expired", True), (3, "digest", "sha256:tampered"),
    (4, "merged_by", {"login": "unknown"}),
    (4, "base", {"ref": "dev"}),
])
def test_refuse_invalid_evidence(evidence, index, key, value):
    record = evidence[index]
    if index == 2:
        record = record[1]
    record[key] = value
    with pytest.raises(ValueError):
        reuse.verify(*evidence[0])


@pytest.mark.parametrize("index,value", [(2, ""), (2, "f" * 64), (3, "dual"), (4, "true")])
def test_changed_contract(evidence, index, value):
    args = list(evidence[0])
    args[index] = value
    with pytest.raises(ValueError):
        reuse.verify(*args)
