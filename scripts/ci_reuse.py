"""Verify a merged PR's immutable Windows acceptance. Never execute PR artifacts."""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import zipfile
from pathlib import Path

REPO = "suraj-singh12/sentri-face-edge"
BRANCH = "v2-hardening-followups"
WORKFLOW = ".github/workflows/ci.yml"
ARTIFACT = "SentriFaceEdge-Windows-x64-Commercial-unsigned-engineering-candidate"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def api(path, *, binary=False):
    raw = subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"], timeout=90)
    return raw if binary else json.loads(raw)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def single(items):
    item, = items
    return item


def fingerprint(environment):
    require(all(environment.get(key) for key in (
        "python", "platform", "node", "nuitka", "runner_architecture", "runner_image",
        "runner_image_version", "compiler", "inno"
    )), "missing toolchain identity")
    return hashlib.sha256(json.dumps(environment, sort_keys=True).encode()).hexdigest()


def verify_run(run, head, jobs):
    require(run["event"] == "pull_request" and run["path"] == WORKFLOW
            and run["repository"]["full_name"] == run["head_repository"]["full_name"] == REPO
            and run["head_sha"] == head and run["status"] == "completed"
            and run["conclusion"] == "success" and run["run_attempt"] == 1,
            "untrusted or incomplete PR run")
    required = ["packaging-scope", "commercial-candidate", "windows-package"]
    for name in required:
        job = single(j for j in jobs if j["name"] == name)
        require(job["run_id"] == run["id"] and job["run_attempt"] == 1
                and job["status"] == "completed" and job["conclusion"] == "success",
                "missing terminal qualification")
    return single(j for j in jobs if j["name"] == "commercial-candidate")


def verify_archive(raw, artifact, expected, policy):
    require(not artifact["expired"] and artifact["digest"] == "sha256:" + hashlib.sha256(raw).hexdigest(),
            "expired or corrupted artifact")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        def read(filename):
            entry = single(item for item in archive.infolist() if item.filename.endswith("/" + filename))
            require(entry.file_size < 128 * 1024 * 1024, "oversize artifact member")
            return archive.read(entry)

        report = json.loads(read("packaging-acceptance.json"))
        require(all(report[key] == value for key, value in expected.items()), "candidate mismatch")
        require(fingerprint(report["environment"]) == policy, "unapproved Windows environment")
        installer = single(report["installers"])
        require(installer["variant"] == "Commercial" and re.fullmatch(
            r"SentriFaceEdge-\d+\.\d+\.\d+-Commercial-x64\.exe", installer["installer"]
        ), "invalid Commercial identity")
        for filename, key in [(installer["installer"], "sha256"),
                              (installer["installer"] + ".provenance.json", "provenance_sha256"),
                              ("installed-inspection-commercial.json", "inspection_sha256")]:
            require(hashlib.sha256(read(filename)).hexdigest() == installer[key], "digest mismatch")
        lifecycle = read("installer-lifecycle-rehearsal.json")
        require(hashlib.sha256(lifecycle).hexdigest() == report["installer_lifecycle_sha256"],
                "Commercial lifecycle digest mismatch")
        details = json.loads(lifecycle)
        require(details["status"] == "PASS" and details["commercial_installer_sha256"] == installer["sha256"]
                and details["application_sha256"] == installer["application_sha256"]
                and details.get("research_installer_sha256") is None, "wrong Commercial lifecycle")
        return report


def verify(base, landed, policy, mode, rehearsal):
    require(re.fullmatch("[a-f0-9]{64}", policy), "no trusted Windows environment configured")
    require(git("rev-parse", "HEAD") == landed and git("rev-parse", "HEAD^1") == base,
            "batched or unexpected push")
    pr = single(p for p in api(f"commits/{landed}/pulls") if p["merge_commit_sha"] == landed)
    pr = api(f"pulls/{pr['number']}")
    require(pr["merge_commit_sha"] == landed and pr["merged_at"] and pr["base"]["ref"] == BRANCH
            and pr["head"]["repo"]["full_name"] == REPO
            and pr["merged_by"]["login"] == REPO.split("/")[0], "untrusted merge")
    head = pr["head"]["sha"]
    tree = git("rev-parse", "HEAD^{tree}")
    require(api(f"git/commits/{head}")["tree"]["sha"] == tree, "changed merge tree")
    require(not git("diff", "--name-only", base, landed, "--", ".github", "scripts/ci_*",
                    "scripts/release_*", "scripts/rehearse_windows_installer_lifecycle.ps1",
                    "build_release.ps1"), "qualification policy changed")
    runs = api(f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=100")
    require(runs["total_count"] == 1, "ambiguous producer")
    run = single(runs["workflow_runs"])
    run_id = run["id"]
    jobs = api(f"actions/runs/{run_id}/jobs?per_page=100")
    producer = verify_run(run, head, jobs["jobs"])
    artifacts = api(f"actions/runs/{run_id}/artifacts?per_page=100")
    artifact = single(a for a in artifacts["artifacts"] if a["name"] == ARTIFACT)
    require(artifact["workflow_run"]["id"] == run_id and artifact["size_in_bytes"] < 128 * 1024 * 1024,
            "unexpected artifact")
    expected = {
        "contract": "sentriface.windows-ci-acceptance", "contract_version": 1,
        "scope": "commercial", "actions_repository": REPO, "actions_job": "commercial-candidate",
        "actions_run_id": str(run_id), "actions_run_attempt": "1",
        "qualification_mode": mode, "rehearsal": rehearsal,
        "pr_head_sha": head, "base_sha": base, "tree_sha": tree,
        "frontend_tree_sha": git("rev-parse", "HEAD:src/sentriface/ui_static"),
        "lock_blobs": [git("rev-parse", "HEAD:" + name) for name in
                       ("requirements-release.lock", "frontend/package-lock.json")],
    }
    raw = api(f"actions/artifacts/{artifact['id']}/zip", binary=True)
    report = verify_archive(raw, artifact, expected, policy)
    checkout = report["checkout_sha"]
    require(checkout == report["requested_sha"] and re.fullmatch("[a-f0-9]{40}", checkout),
            "missing checkout identity")
    if checkout != head:
        merge = api(f"git/commits/{checkout}")
        require([p["sha"] for p in merge["parents"]] == [base, head] and merge["tree"]["sha"] == tree,
                "stale synthetic merge")
    latest = api(f"actions/runs/{run_id}")
    verify_run(latest, head, jobs["jobs"])
    return (f"Verified landed {landed} against checkout {checkout}, tree {tree}, "
            f"run {run_id} attempt 1 job {producer['id']}, artifact {artifact['id']} {artifact['digest']}")


if __name__ == "__main__":
    try:
        message = verify(os.environ["BASE_SHA"], os.environ["GITHUB_SHA"], os.getenv("WINDOWS_POLICY", ""),
                         os.environ["MODE"], os.environ["REHEARSAL"])
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"No eligible acceptance ({type(error).__name__}). Run full qualification.")
    else:
        print(message)
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
            print(message, file=summary)
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
            print("verified=true", file=output)
