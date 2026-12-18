"""One owner-approved engineering receipt pilot; no executable or release reuse.

The read-only Actions token cannot inspect private ruleset bypass actors. The
owner reviews those separately before issuing an exact, single-PR approval.
All visible rules and metadata are pinned and checked again at admission.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

if __package__:
    from . import ci_reuse as common
else:
    import ci_reuse as common

REPO = common.REPO
BRANCH = "dev"
ARTIFACT = "SentriFaceEdge-Windows-x64-Commercial-evidence"
WORKFLOW_NAME = "CI and Windows packaging"
SHA = re.compile(r"[a-f0-9]{40}")
DIGEST = re.compile(r"[a-f0-9]{64}")
REQUIRED_JOBS = {
    "packaging-scope", "commercial-candidate", "windows-package",
    "backend (ubuntu-latest)", "backend (macos-latest)",
    "backend (windows-latest)", "frontend", "lint-and-browser-smoke",
}
MAX_ARCHIVE = 4 * 1024 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def expect(obj, fields, reason):
    common.require(all(obj.get(key) == value for key, value in fields.items()), reason)


def rule_snapshot(landed=None):
    """Pin effective rules and ruleset edit timestamps (including bypass edits)."""
    branch = common.api("branches/dev")
    common.require(branch["protected"] is True, "dev is not protected")
    if landed is not None:
        common.require(branch["commit"]["sha"] == landed, "landing has been superseded")
    rules = common.api("rules/branches/dev?per_page=100")
    common.require(isinstance(rules, list) and 0 < len(rules) < 100
                   and not common.api("rules/branches/dev?per_page=100&page=2"),
                   "missing or incomplete effective rules")
    sources = {}
    for rule in rules:
        expect(rule, {"ruleset_source_type": "Repository", "ruleset_source": REPO},
               "unreviewed inherited rule")
        ident = rule["ruleset_id"]
        common.require(type(ident) is int and ident > 0, "invalid ruleset identity")
        if ident not in sources:
            detail = common.api(f"rulesets/{ident}")
            expect(detail, {"id": ident, "enforcement": "active", "source": REPO,
                            "source_type": "Repository", "target": "branch"},
                   "ruleset is not active")
            common.require(isinstance(detail["updated_at"], str) and detail["updated_at"],
                           "missing ruleset edit timestamp")
            sources[ident] = {k: detail[k] for k in ("id", "updated_at", "conditions", "rules")}
    types = {rule["type"] for rule in rules}
    common.require({"update", "pull_request", "required_status_checks", "deletion",
                    "non_fast_forward"} <= types, "required protections absent")
    # Restrict updates separately from mandatory PR/check enforcement. The
    # owner must verify bypass actors before approving the exact producer.
    update_ids = {r["ruleset_id"] for r in rules if r["type"] == "update"}
    common.require({"deletion", "non_fast_forward"} <= {
        r["type"] for r in rules if r["ruleset_id"] not in update_ids
    }, "history protections must not share update bypass")
    for rule in rules:
        if rule["type"] == "pull_request":
            common.require(rule["ruleset_id"] not in update_ids
                           and rule["parameters"]["required_approving_review_count"] >= 1
                           and rule["parameters"]["dismiss_stale_reviews_on_push"] is True,
                           "unreviewed PR protection")
    checks = [c for rule in rules if rule["type"] == "required_status_checks"
              and rule["ruleset_id"] not in update_ids
              and rule["parameters"]["strict_required_status_checks_policy"] is True
              for c in rule["parameters"]["required_status_checks"]
              if c["context"] == "windows-package"]
    check = common.single(checks)
    common.require(type(check["integration_id"]) is int and check["integration_id"] > 0,
                   "Windows required check is not bound to an app")
    snapshot = {"rules": sorted(rules, key=canonical),
                "rulesets": [sources[k] for k in sorted(sources)]}
    updated = max(datetime.fromisoformat(item["updated_at"]) for item in sources.values())
    return sha(canonical(snapshot).encode()), check["integration_id"], updated


def checkout_digests(path):
    """Git pins source blobs; Windows checkout may materialize CRLF text."""
    committed = subprocess.check_output(["git", "show", f"HEAD:{path}"])
    digests = {sha(committed)}
    # Only the known deterministic checkout conversion, never arbitrary
    # whitespace normalization. The receipt/provenance must agree on bytes.
    if b"\r" not in committed:
        digests.add(sha(committed.replace(b"\n", b"\r\n")))
    return digests


def verify_receipt(raw, artifact, expected, environment, version, lock_digests):
    common.require(isinstance(raw, bytes) and len(raw) == artifact["size_in_bytes"]
                   and len(raw) < MAX_ARCHIVE
                   and artifact["digest"] == "sha256:" + sha(raw),
                   "receipt archive digest or size mismatch")
    name = f"SentriFaceEdge-{version}-Commercial-x64.exe"
    common.require(re.fullmatch(r"SentriFaceEdge-\d+\.\d+\.\d+-Commercial-x64\.exe", name),
                   "invalid installer version")
    mandatory = {
        "packaging-acceptance.json", "manifest-commercial.json",
        "installed-inspection-commercial.json", "installer-lifecycle-rehearsal.json",
        name + ".sha256", name + ".provenance.json", "artifact-inspection-commercial.json",
        "dependency-inventory.json", "packaged-runtime.json",
    }
    allowed = mandatory | {"compliance-manifest.json", "commercial-payload.json"}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        files = {}
        total = 0
        for entry in archive.infolist():
            path = PurePosixPath(entry.filename)
            common.require(not path.is_absolute() and ".." not in path.parts
                           and "\\" not in entry.filename, "invalid archive path")
            if entry.is_dir():
                continue
            common.require(path.name in allowed and path.name not in files,
                           "unexpected or duplicate receipt member")
            total += entry.file_size
            common.require(entry.file_size < MAX_ARCHIVE and total < 4 * MAX_ARCHIVE,
                           "oversize receipt member")
            files[path.name] = archive.read(entry)
        common.require(mandatory <= files.keys(), "incomplete qualification receipt")

    def read(filename):
        return json.loads(files[filename].decode("utf-8-sig"))

    report = read("packaging-acceptance.json")
    expect(report, expected, "receipt candidate mismatch")
    for field, accepted in lock_digests.items():
        common.require(report[field] in accepted, "lock checkout bytes mismatch")
    common.require(common.fingerprint(report["environment"]) == environment,
                   "unapproved Windows environment")
    item = common.single(report["installers"])
    expect(item, {"variant": "Commercial", "installer": name}, "wrong installer")
    checksum, app = item["sha256"], item["application_sha256"]
    common.require(DIGEST.fullmatch(checksum) and DIGEST.fullmatch(app),
                   "invalid artifact digest")
    common.require(files[name + ".sha256"].decode("ascii").strip() == f"{checksum}  {name}",
                   "installer checksum receipt mismatch")
    checkout = report["checkout_sha"]
    expect(read("manifest-commercial.json"), {
        "schema_version": 1, "commit": checkout, "variant": "Commercial",
        "installer": name, "sha256": checksum, "working_tree_clean": True,
        "generated_frontend_changed": False, "classification": "unsigned engineering candidate",
    }, "manifest mismatch")
    expect(read("installed-inspection-commercial.json"), {
        "status": "PASS", "variant": "Commercial", "installer": name,
        "installer_sha256": checksum, "application_sha256": app,
    }, "installed inspection mismatch")
    expect(read("installer-lifecycle-rehearsal.json"), {
        "status": "PASS", "commercial_installer_sha256": checksum,
        "application_sha256": app,
    }, "lifecycle mismatch")
    common.require(read("installer-lifecycle-rehearsal.json").get("research_installer_sha256") is None,
                   "unexpected Research lifecycle")
    for filename, digest in [
        ("installed-inspection-commercial.json", item["inspection_sha256"]),
        ("installer-lifecycle-rehearsal.json", report["installer_lifecycle_sha256"]),
        (name + ".provenance.json", item["provenance_sha256"]),
        ("packaged-runtime.json", report["native_runtime_sha256"]),
        ("dependency-inventory.json", report["dependency_inventory_sha256"]),
    ]:
        common.require(sha(files[filename]) == digest, "qualification member digest mismatch")
    provenance = read(name + ".provenance.json")
    expect(provenance, {"contract": "sentriface.release-provenance", "contract_version": 2,
                        "version": version, "commit": checkout, "variant": "Commercial",
                        "target_architecture": "AMD64", "working_tree_clean": True,
                        "development_build": True, "authenticode_signed": False,
                        "models_bundled": False, "private_license_key_bundled": False},
           "installer provenance mismatch")
    installer = common.single(a for a in provenance["artifacts"] if a["kind"] == "installer")
    application = common.single(a for a in provenance["artifacts"]
                                if a["kind"] == "standalone-application")
    expect(installer, {"name": name, "sha256": checksum}, "provenance installer mismatch")
    expect(application, {"sha256": app}, "provenance application mismatch")
    for key, digest in {
        "release_lock": report["release_lock_sha256"],
        "packaged_runtime": report["native_runtime_sha256"],
        "dependency_inventory": report["dependency_inventory_sha256"],
        "artifact_inspection": sha(files["artifact-inspection-commercial.json"]),
    }.items():
        common.require(provenance["evidence"][key]["sha256"] == digest, "provenance input mismatch")
    expect(read("packaged-runtime.json"), {"status": "PASS"}, "native runtime is not qualified")
    expect(read("artifact-inspection-commercial.json"), {"status": "PASS", "version": version,
                                                       "expected_architecture": "AMD64"},
           "invalid artifact inspection")
    expect(read("artifact-inspection-commercial.json")["installer"],
           {"path": name, "sha256": checksum, "architecture": "AMD64", "size": installer["size"]},
           "artifact inspection installer mismatch")
    return report


def verify(base, landed, approval, mode, rehearsal):
    common.require(mode == "commercial" and rehearsal == "false",
                   "pilot only permits non-rehearsal Commercial scope")
    common.require(isinstance(approval, dict) and approval.get("version") == 1
                   and approval.get("owner") == REPO.split("/")[0]
                   and approval.get("owner_reviewed_rules_and_receipt_only") is True,
                   "missing exact owner approval")
    for key in ("base", "head"):
        common.require(SHA.fullmatch(approval[key]), "invalid approved revision")
    for key in ("rules_sha256", "environment_sha256"):
        common.require(DIGEST.fullmatch(approval[key]), "invalid approved fingerprint")
    common.require(re.fullmatch(r"sha256:[a-f0-9]{64}", approval["artifact_digest"]),
                   "invalid approved archive digest")
    for key in ("pr", "run_id", "artifact_id"):
        common.require(type(approval[key]) is int and approval[key] > 0, "invalid approval identity")
    common.require(base == approval["base"] and common.git("rev-parse", "HEAD") == landed
                   and common.git("rev-parse", "HEAD^1") == base, "unexpected or batched landing")
    rules_digest, app_id, rules_updated = rule_snapshot(landed)
    common.require(rules_digest == approval["rules_sha256"], "unapproved effective rules")
    pr = common.api(f"pulls/{approval['pr']}")
    expect(pr, {"number": approval["pr"], "merged": True, "merge_commit_sha": landed},
           "not the approved merged PR")
    common.require(pr["merged_at"] and pr["merged_by"]["login"] == approval["owner"]
                   and pr["base"]["ref"] == BRANCH and pr["base"]["repo"]["full_name"] == REPO
                   and pr["head"]["repo"]["full_name"] == REPO
                   and pr["head"]["sha"] == approval["head"], "untrusted merge authority")
    head = approval["head"]
    tree = common.git("rev-parse", "HEAD^{tree}")
    common.require(common.api(f"git/commits/{head}")["tree"]["sha"] == tree, "changed merge tree")
    # A policy, dependency, package recipe or unclassified input change always
    # takes a fresh path. Only ordinary product/UI and corresponding tests.
    paths = common.git("diff", "--name-only", "--no-renames", base, landed).splitlines()
    common.require(paths and all(p.startswith(("src/sentriface/", "frontend/src/",
                                              "frontend/tests/", "tests/test_"))
                                and p != "src/sentriface/_version.py" for p in paths),
                   "policy or non-product inputs changed")
    runs = common.api(f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=100")
    common.require(runs["total_count"] == 1, "ambiguous producer")
    run = common.single(runs["workflow_runs"])
    run_id = approval["run_id"]
    common.require(run["id"] == run_id
                   and run["workflow_id"] == common.api("actions/workflows/ci.yml")["id"],
                   "unapproved workflow run")
    common.require(rules_updated <= datetime.fromisoformat(run["created_at"]),
                   "protection changed after producer creation")
    job_list = common.api(f"actions/runs/{run_id}/jobs?per_page=100")
    jobs = job_list["jobs"]
    common.require(job_list["total_count"] == len(jobs) < 100, "incomplete producer jobs")
    producer = common.verify_run(run, head, jobs)
    for name in REQUIRED_JOBS:
        job = common.single(j for j in jobs if j["name"] == name)
        expect(job, {"run_id": run_id, "run_attempt": 1,
                     "status": "completed", "conclusion": "success"}, "missing original check")
    gate = common.single(j for j in jobs if j["name"] == "windows-package")
    gate_url = gate["check_run_url"]
    prefix = f"https://api.github.com/repos/{REPO}/check-runs/"
    common.require(gate_url.startswith(prefix) and gate_url[len(prefix):].isdigit(),
                   "invalid required check URL")
    check = common.api("check-runs/" + gate_url[len(prefix):])
    expect(check, {"name": "windows-package", "status": "completed", "conclusion": "success"},
           "required check did not pass")
    expect(check["app"], {"id": app_id, "slug": "github-actions"}, "wrong required check app")
    artifacts = common.api(f"actions/runs/{run_id}/artifacts?per_page=100")
    common.require(artifacts["total_count"] == len(artifacts["artifacts"]) < 100,
                   "incomplete artifact list")
    artifact = common.single(a for a in artifacts["artifacts"] if a["name"] == ARTIFACT)
    expect(artifact, {"id": approval["artifact_id"], "expired": False,
                      "digest": approval["artifact_digest"]}, "unapproved receipt")
    expect(artifact["workflow_run"], {"id": run_id, "head_sha": head,
                "repository_id": run["repository"]["id"],
                "head_repository_id": run["head_repository"]["id"]}, "receipt custody mismatch")
    common.require(0 < artifact["size_in_bytes"] < MAX_ARCHIVE, "receipt archive size out of bounds")
    expected = {
        "contract": "sentriface.windows-ci-acceptance", "contract_version": 1,
        "scope": "commercial", "actions_repository": REPO, "actions_workflow": WORKFLOW_NAME,
        "actions_job": "commercial-candidate", "actions_run_id": str(run_id),
        "actions_run_attempt": "1", "qualification_mode": mode, "rehearsal": rehearsal,
        "pr_head_sha": head, "base_sha": base, "tree_sha": tree,
        "requires_successful_actions_job": True,
        "frontend_tree_sha": common.git("rev-parse", "HEAD:src/sentriface/ui_static"),
        "lock_blobs": [common.git("rev-parse", "HEAD:" + p) for p in
                       ("requirements-release.lock", "frontend/package-lock.json")],
    }
    version_node = common.single(node.value for node in ast.parse(
        Path("src/sentriface/_version.py").read_text()).body
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
            and target.id == "APP_VERSION" for target in node.targets))
    version = ast.literal_eval(version_node)
    raw = common.api(f"actions/artifacts/{artifact['id']}/zip", binary=True)
    report = verify_receipt(raw, artifact, expected, approval["environment_sha256"], version, {
        "release_lock_sha256": checkout_digests("requirements-release.lock"),
        "frontend_lock_sha256": checkout_digests("frontend/package-lock.json"),
    })
    checkout = report["checkout_sha"]
    common.require(SHA.fullmatch(checkout) and checkout == report["requested_sha"],
                   "invalid producer checkout")
    if checkout != head:
        merge = common.api(f"git/commits/{checkout}")
        common.require([p["sha"] for p in merge["parents"]] == [base, head]
                       and merge["tree"]["sha"] == tree, "stale synthetic checkout")
    common.require(check["head_sha"] in {head, checkout}, "required check revision mismatch")
    latest = common.api(f"actions/runs/{run_id}")
    common.verify_run(latest, head, jobs)
    common.require(rule_snapshot(landed) == (rules_digest, app_id, rules_updated),
                   "rules changed during verification")
    return (f"Verified engineering receipt only: landed {landed}, tree {tree}, checkout {checkout}, "
            f"run {run_id} attempt 1 job {producer['id']}, artifact {artifact['id']} {artifact['digest']}. "
            f"Installer SHA-256 {report['installers'][0]['sha256']}. "
            "No installer bytes recovered; not formal release authority.")


def main():
    if sys.argv[1:] == ["--rules"]:
        digest, app_id, updated = rule_snapshot()
        print(json.dumps({"rules_sha256": digest, "required_check_app_id": app_id,
                          "rules_last_updated": updated.isoformat()}))
        return
    try:
        common.require(os.environ["GITHUB_EVENT_NAME"] == "push"
                       and os.environ["GITHUB_REF"] == "refs/heads/dev", "not a dev landing")
        approval = json.loads(os.getenv("DEV_WINDOWS_REUSE_APPROVAL", ""))
        message = verify(os.environ["BASE_SHA"], os.environ["GITHUB_SHA"],
                         approval, os.environ["MODE"], os.environ["REHEARSAL"])
    except (ValueError, KeyError, TypeError, AttributeError, SyntaxError, OSError, RuntimeError,
            subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"No eligible dev engineering receipt ({type(error).__name__}). Run fresh qualification.")
        return
    print(message)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        print(message, file=summary)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print("verified=true", file=output)


if __name__ == "__main__":
    main()
