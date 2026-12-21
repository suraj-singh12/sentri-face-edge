"""Owner workstation release coordinator. Never run with credentials on PR code."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

if __package__:
    from . import release_pipeline as pipeline
else:
    import release_pipeline as pipeline

SOURCE = pipeline.SOURCE_REPOSITORY
ORIGIN = pipeline.INSTALLER_ORIGIN
SITE = "https://downloads.sentriface.in"
MANIFEST = "release-manifest.json"


def require(condition, message):
    if not condition:
        raise pipeline.ReleaseError(message)


def gh(path, payload=None):
    cmd = ["gh", "api", f"repos/{SOURCE}/{path}"]
    if payload is not None:
        cmd.extend(["--input", "-"])
    result = subprocess.run(cmd, input=json.dumps(payload) if payload is not None else None,
                            text=True, capture_output=True, timeout=90, check=True)
    return json.loads(result.stdout or "null")


def ci(branch, sha):
    runs = gh(f"actions/workflows/ci.yml/runs?event=push&branch={branch}&head_sha={sha}")
    require(runs["total_count"] == 1, "Expected one CI push run for " + branch)
    run = runs["workflow_runs"][0]
    require(run["head_sha"] == sha and run["status"] == "completed"
            and run["conclusion"] == "success", "CI not green: " + run["html_url"])
    return str(run["id"])


def git(*args):
    return subprocess.check_output(["git", *args], text=True, cwd=pipeline.ROOT, timeout=60).strip()


def main_guard(base):
    require(gh("branches/main")["commit"]["sha"] == base, "main moved")
    require(git("rev-parse", "HEAD") == base and not git("status", "--porcelain"),
            "Use a clean checkout of the approved main revision")


def version_edit(source, version):
    old = pipeline.configured_version()
    line = f'APP_VERSION = "{old}"'
    require(source.count(line) == 1 and version != old, "Unexpected version declaration")
    return source.replace(line, f'APP_VERSION = "{version}"')


def create_branch(base, version, archive):
    require(gh("branches/dev")["commit"]["commit"]["tree"]["sha"] == git("rev-parse", "HEAD^{tree}"),
            "Promote the reviewed dev tree, including docs, first")
    for filename in ("README.md", "docs/RELEASES.md", "CHANGELOG.md", "docs/PILOT.md"):
        require(version in (pipeline.ROOT / filename).read_text(encoding="utf8"),
                f"Review and record {version} in {filename} before promotion")
    require(version not in pipeline.HISTORICAL_COMMERCIAL, "Historical release is unavailable")
    branch = "release-" + version
    for ref in ("heads/" + branch, "tags/v" + version):
        require(all(row["ref"] != "refs/" + ref for row in gh("git/matching-refs/" + ref)),
                "Conflicting ref " + ref)
    require(not pipeline.find_release(archive, ORIGIN.repository, "v" + version)
            and archive.tag_commit(ORIGIN.repository, "v" + version) is None, "Existing installer release or tag")
    filename = pipeline.VERSION_FILE
    content = (pipeline.ROOT / filename).read_bytes().decode()
    tree = gh("git/trees", {"base_tree": git("rev-parse", "HEAD^{tree}"), "tree": [
        {"path": filename, "mode": "100644", "type": "blob", "content": version_edit(content, version)}
    ]})
    commit = gh("git/commits", {"message": f"Release {version}", "tree": tree["sha"], "parents": [base]})
    require([p["sha"] for p in commit["parents"]] == [base] and commit["tree"]["sha"] == tree["sha"],
            "Unexpected commit")
    main_guard(base)
    ref = gh("git/refs", {"ref": "refs/heads/" + branch, "sha": commit["sha"]})
    require(ref["object"]["sha"] == commit["sha"], "Release ref mismatch")
    print(branch, commit["sha"], "Await formal CI and independent installed acceptance.", flush=True)
    return commit["sha"]


def release_guard(base, version, sha):
    main_guard(base)
    require(gh("branches/release-" + version)["commit"]["sha"] == sha, "Release moved")
    commit = gh("commits/" + sha)
    require([p["sha"] for p in commit["parents"]] == [base]
            and [f["filename"] for f in commit["files"]] == [pipeline.VERSION_FILE],
            "Release must be one version-only commit above main")
    expected = version_edit((pipeline.ROOT / pipeline.VERSION_FILE).read_bytes().decode(), version)
    require(commit["files"][0]["sha"] == hashlib.sha1(
        f"blob {len(expected.encode())}\0".encode() + expected.encode()).hexdigest(), "Unexpected version bytes")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise pipeline.ReleaseError("Unexpected redirect")


def request(url, **kwargs):
    return urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(url, **kwargs), timeout=90)


def verify_slots(pins):
    for slot in ("latest", "previous"):
        url = f"{SITE}/{slot}/"
        if slot not in pins:
            try:
                with request(url + "SHA256SUMS.txt"):
                    raise pipeline.ReleaseError("Unexpected active slot " + slot)
            except urllib.error.HTTPError as error:
                require(error.code == 404, "Expected disabled slot " + slot)
            continue
        pin = pins[slot]
        with request(url + MANIFEST) as response:
            data = response.read(1048577)
            require(response.status == 200 and len(data) <= 1048576
                    and hashlib.sha256(data).hexdigest() == pin["sha256"], "Wrong manifest " + slot)
        manifest = json.loads(data)
        names = pipeline.commercial_assets(pin["version"])[:-1]
        require(manifest["version"] == pin["version"]
                and (pin["version"] in pipeline.HISTORICAL_COMMERCIAL or manifest.get("product") == "edge")
                and len(manifest["assets"]) == len(names)
                and {item["name"] for item in manifest["assets"]} == set(names), "Wrong asset list")
        for item in manifest["assets"]:
            with request(url + item["name"]) as response:
                digest = hashlib.sha256()
                size = 0
                while chunk := response.read(1024 * 1024):
                    size += len(chunk)
                    require(size <= item["size_bytes"], "Oversized download")
                    digest.update(chunk)
                require(response.status == 200 and size == item["size_bytes"]
                        and digest.hexdigest() == item["sha256"], "Incorrect download " + item["name"])


def cloud(path, payload=None):
    account = os.environ["CLOUDFLARE_ACCOUNT_ID"]
    require(re.fullmatch("[a-f0-9]{32}", account), "Invalid account")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/workers/scripts/sentriface-downloads/"
    headers = {"Authorization": "Bearer " + os.environ["CLOUDFLARE_API_TOKEN"], "Content-Type": "application/json"}
    with request(url + path, headers=headers, data=json.dumps(payload).encode() if payload else None) as response:
        result = json.load(response)
    require(result["success"], "Cloudflare request failed")
    return result["result"]


def active():
    versions = cloud("deployments")["deployments"][0]["versions"]
    require(len(versions) == 1 and versions[0]["percentage"] == 100, "Unexpected split deployment")
    return versions[0]["version_id"]


def bindings(worker):
    detail = cloud("versions/" + worker)
    entries = detail.get("resources", detail)["bindings"]
    require(any(b["name"] == "GITHUB_TOKEN" and b["type"] == "secret_text" for b in entries),
            "Missing Worker origin secret")
    values = {b["name"]: b.get("text") for b in entries}
    if values.get("DOWNLOADS_ENABLED") != "true":
        return {}
    pins = json.loads(values["APPROVED_RELEASES"])
    require("latest" in pins and set(pins) <= {"latest", "previous"}, "Invalid Worker pins")
    return pins


def upload(pins):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "downloads.mjs").write_bytes((pipeline.ROOT / "packaging/release/downloads.mjs").read_bytes())
        config = {"name": "sentriface-downloads", "main": "downloads.mjs", "compatibility_date": "2025-12-01",
                  "vars": {"DOWNLOADS_ENABLED": "true", "APPROVED_RELEASES": json.dumps(pins)}}
        (root / "wrangler.json").write_text(json.dumps(config))
        env = {k: os.environ[k] for k in ("PATH", "HOME", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN")}
        output = subprocess.check_output(["wrangler", "versions", "upload", "--no-bundle"], cwd=root,
                                         env={**env, "CI": "true", "NO_COLOR": "1"}, timeout=120, text=True)
    match = re.search(r"Version ID:\s*([a-f0-9-]{36})", output, re.I)
    require(match and bindings(match[1]) == pins, "Check staged Worker bindings before deployment")
    return match[1]


def deploy(worker):
    cloud("deployments", {"strategy": "percentage", "versions": [{"version_id": worker, "percentage": 100}]})


def activate(old, old_pins, new, pins):
    require(active() == old, "Concurrent deployment")
    print("Worker rollback", old, "target", new, flush=True)
    try:
        deploy(new)
        require(active() == new, "Activation not confirmed")
        verify_slots(pins)
    except BaseException:
        current = active()
        require(current in (old, new), "Concurrent deployment, inspect manually")
        if current == new:
            deploy(old)
            require(active() == old, "URGENT: rollback not confirmed")
        verify_slots(old_pins)
        raise


def publish(branch, sha, run, digest, flex_digest):
    path = f"actions/workflows/release.yml/runs?event=workflow_dispatch&branch={branch}&head_sha={sha}"
    existing = gh(path)
    if not existing["total_count"]:
        gh("actions/workflows/release.yml/dispatches", {"ref": branch, "inputs": {
            "qualification_run": run, "approved_manifest_sha256": digest,
            "approved_flex_manifest_sha256": flex_digest}})
    for _ in range(40):
        result = gh(path)
        require(result["total_count"] <= 1, "Ambiguous publication history")
        if result["workflow_runs"]:
            job = result["workflow_runs"][0]
            if job["status"] == "completed":
                require(job["conclusion"] == "success", "Inspect " + job["html_url"])
                return job["html_url"]
        time.sleep(30)
    raise pipeline.ReleaseError("Publication pending. Inspect existing run before resuming.")


def verify_previous(archive, pin):
    """Only carry forward an approved published Edge pin with both retained editions."""
    version = pin["version"]
    require(version not in pipeline.HISTORICAL_COMMERCIAL, "Historical release is unavailable")
    release = pipeline.find_release(archive, ORIGIN.repository, "v" + version)
    require(release and release.get("draft") is False, "Previous release unavailable")
    marker = pipeline.read_marker(release)
    require(marker and re.fullmatch("[a-f0-9]{40}", marker.get("commit", "")), "Missing prior revision")
    sha = marker["commit"]
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        hashes = pipeline.recover_commercial(archive, [ORIGIN], version, sha, directory)
        pipeline.require_reviewed_manifest(directory, pin["sha256"])
        pipeline.verify_publication_metadata(release, version, sha, "commercial", hashes)
        pipeline.verify_distribution_privacy(directory, pipeline.commercial_assets(version))
        pipeline.preserve_provenance(archive, directory, version, sha)


def finish(base, version, sha, archive, proof):
    release_guard(base, version, sha)
    run = ci("release-" + version, sha)
    pipeline.publication_checkpoint(run, version, sha)
    digest = proof["manifest_sha256"]
    require(proof["installed"] == {"edge": "pass", "flex": "pass"}
            and re.fullmatch("[a-f0-9]{64}", proof["flex_manifest_sha256"])
            and proof["commit"] == sha and str(proof["run"]) == run
            and re.fullmatch("[a-f0-9]{64}", digest) and proof["publication_approved"] is True
            and proof["customer_approved"] is True and proof["evidence"], "Missing exact acceptance")
    old = active()
    prior = bindings(old)
    pin = {"version": version, "sha256": digest}
    approved_prior = proof["prior"]
    require(version not in pipeline.HISTORICAL_COMMERCIAL, "Historical release is unavailable")
    pins = {"latest": pin}
    if "latest" in approved_prior:
        previous = approved_prior["latest"]
        require(tuple(map(int, previous["version"].split("."))) < tuple(map(int, version.split("."))),
                "Refusing downgrade")
        if proof["retain_latest_as_previous"] is True:
            require(previous["version"] not in pipeline.HISTORICAL_COMMERCIAL, "Historical release is unavailable")
            pins["previous"] = previous
    already = prior == pins
    require(already or prior == approved_prior, "Unexpected live slots")
    if "previous" in pins:
        verify_previous(archive, pins["previous"])
    verify_slots(prior)
    for stage in ("draft", "published"):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            hashes = pipeline.recover_commercial(archive, [ORIGIN], version, sha, directory)
            pipeline.require_reviewed_manifest(directory, digest)
            pipeline.preserve_provenance(archive, directory, version, sha)
            owner = pipeline.find_release(archive, ORIGIN.repository, "owner-" + version)
            require(owner and owner.get("draft") is True
                    and pipeline._uploaded(owner)[MANIFEST]["digest"] == "sha256:" + proof["flex_manifest_sha256"],
                    "Unexpected Flex acceptance digest")
            pipeline.verify_distribution_privacy(directory, pipeline.commercial_assets(version))
            release = pipeline.find_release(archive, ORIGIN.repository, "v" + version)
            if stage == "draft" and release["draft"]:
                require(not already, "Live pin refers to draft")
                release_guard(base, version, sha)
                print(publish("release-" + version, sha, run, digest, proof["flex_manifest_sha256"]))
            else:
                require(release["draft"] is False, "Private publication incomplete")
                pipeline.verify_publication_metadata(release, version, sha, "commercial", hashes)
                break
    if already:
        print("Already active. Verified archive and downloads.")
        return
    worker = upload(pins)
    release_guard(base, version, sha)
    activate(old, prior, worker, pins)
    print(json.dumps({"main": base, "release": sha, "run": run, "pins": pins, "assets": hashes}))


def read_receipt(target, created=None):
    """Trust only a private owner file; POSIX ownership and mode carry that trust."""
    require(hasattr(os, "getuid"), "Run the coordinator on a POSIX owner workstation")
    receipt = target.resolve(strict=True)
    require(not receipt.is_relative_to(pipeline.ROOT) and receipt.is_file()
            and receipt.stat().st_uid == os.getuid() and not receipt.stat().st_mode & 0o077,
            "Use a private owner receipt outside the checkout (mode 600)")
    proof = json.loads(receipt.read_text())
    require(re.fullmatch("[a-f0-9]{40}", proof["commit"]), "Invalid release SHA")
    require(not created or proof["commit"] == created, "Receipt for another build")
    return proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("main_sha")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--await-receipt", type=Path, help="Cut once and wait for independent acceptance")
    mode.add_argument("--accepted", type=Path, help="Private owner-controlled acceptance receipt")
    parser.add_argument("--execute", action="store_true", help="Allow live operations")
    args = parser.parse_args()
    require(pipeline.VERSION_RE.fullmatch(args.version) and re.fullmatch("[a-f0-9]{40}", args.main_sha),
            "Expected X.Y.Z and full main SHA")
    main_guard(args.main_sha)
    ci("main", args.main_sha)
    pipeline.require_commercial_approvals(pipeline.ROOT)
    if not args.execute:
        print("Read-only main preflight passed. No release requested.")
        return
    archive = pipeline.GitHub({ORIGIN.repository.lower(): os.environ["INSTALLER_READ_TOKEN"]})
    pipeline.require_private_origin(archive, ORIGIN)
    target = args.accepted or args.await_receipt
    created = None
    if not args.accepted:
        if target:
            require(not target.exists() and not target.resolve().is_relative_to(pipeline.ROOT),
                    "Use a fresh external receipt path")
            bindings(active())
        created = create_branch(args.main_sha, args.version, archive)
    if target:
        if created:
            for _ in range(120):
                if target.exists():
                    break
                time.sleep(60)
            require(target.exists(), "Acceptance pending. Resume with --accepted, never recut.")
        proof = read_receipt(target, created)
        finish(args.main_sha, args.version, proof["commit"], archive, proof)


if __name__ == "__main__":
    main()
