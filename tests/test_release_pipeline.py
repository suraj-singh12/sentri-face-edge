"""Qualification of the formal release mechanism against an in-memory GitHub.

Nothing here contacts GitHub or publishes anything.
"""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import urllib.error
import zipfile
from pathlib import Path

import re

import pytest

from scripts import release_pipeline as rp
from scripts import release_payload

ROOT = Path(__file__).resolve().parents[1]

VERSION = "3.1.4"
COMMIT = "a" * 40
SOURCE = rp.SOURCE_REPOSITORY
ORIGIN = rp.INSTALLER_ORIGIN.repository
DESTINATIONS = [rp.INSTALLER_ORIGIN]


class FakeGitHub:
    def __init__(self):
        self.repos = {
            d.repository: {"full_name": d.repository, "private": d.private, "default_branch": "main"}
            for d in DESTINATIONS
        }
        self.store: dict[str, list[dict]] = {d.repository: [] for d in DESTINATIONS}
        self.blobs: dict[int, bytes] = {}
        self.tags = {}
        self.write_denied = set()
        self.write_probes = []
        self.dispatched: list[tuple] = []
        self.fail_upload: tuple[str, str] | None = None
        self.corrupt: tuple[str, str] | None = None
        self.published_order: list[str] = []
        self.uploads: list[tuple[str, str]] = []
        self.release_uploads: list[tuple[str, str]] = []
        self._id = 0

    def _next(self):
        self._id += 1
        return self._id

    def repository(self, repository):
        return self.repos.get(repository)

    def verify_release_write(self, repository, default_branch):
        self.write_probes.append((repository, default_branch))
        if repository in self.write_denied:
            raise rp.ReleaseError("GitHub denied release write access")

    def releases(self, repository):
        return [dict(item, assets=[dict(a) for a in item["assets"]]) for item in self.store[repository]]

    def tag_commit(self, repository, tag):
        return self.tags.get((repository, tag))

    def create_draft(self, repository, tag, name, body, commitish):
        release = {"id": self._next(), "tag_name": tag, "name": name, "body": body, "draft": True,
                   "target_commitish": commitish, "assets": []}
        self.store[repository].append(release)
        return release

    def _release(self, repository, release):
        return next(item for item in self.store[repository] if item["id"] == release["id"])

    def upload(self, repository, release, name, path):
        if self.fail_upload == (repository, name):
            self.fail_upload = None
            self._release(repository, release)["assets"].append({"id": self._next(), "name": name, "state": "starter"})
            raise rp.ReleaseError("simulated interrupted upload")
        target = self._release(repository, release)
        assert target["draft"], "published releases must never receive uploads"
        data = Path(path).read_bytes()
        if self.corrupt == (repository, name):
            data += b"!"
        asset = {"id": self._next(), "name": name, "state": "uploaded", "size": len(data),
                 "digest": "sha256:" + hashlib.sha256(data).hexdigest()}
        self.blobs[asset["id"]] = data
        target["assets"].append(asset)
        self.release_uploads.append((release["tag_name"], name))
        self.uploads.append((repository, name))

    def download(self, repository, asset):
        self.__dict__.setdefault("downloads", []).append((repository, asset["name"]))
        return self.blobs[asset["id"]]

    def delete_release(self, repository, release):
        assert self._release(repository, release)["draft"], "published releases must never be deleted"
        self.store[repository] = [item for item in self.store[repository] if item["id"] != release["id"]]

    def delete_asset(self, repository, asset):
        for release in self.store[repository]:
            release["assets"] = [item for item in release["assets"] if item["id"] != asset["id"]]

    def publish(self, repository, release):
        self._release(repository, release).update(draft=False, prerelease=True)
        if release.get("target_commitish"):
            self.tags.setdefault((repository, release["tag_name"]), release["target_commitish"])
        self.published_order.append(repository)

    def dispatch(self, repository, event, payload):
        self.dispatched.append((repository, event, payload))


def write_commercial(tmp_path: Path, commit: str = COMMIT, version: str = VERSION, edition="edge") -> tuple[Path, Path]:
    root = tmp_path / "root"
    dist = tmp_path / "dist"
    (root / "docs").mkdir(parents=True)
    dist.mkdir()
    for name in ("THIRD_PARTY_NOTICES.md", "EULA.txt", "LICENSE"):
        (root / name).write_text(name)
    installer = rp.commercial_assets(version, edition)[0]
    (dist / installer).write_bytes(b"commercial installer" if edition == "edge" else b"flex installer")
    digest = rp.sha256(dist / installer)
    (dist / f"{installer}.sha256").write_text(f"{digest}  {installer}\n")
    (dist / f"{installer}.provenance.json").write_text(json.dumps(
        {"commit": commit, "version": version, "working_tree_clean": True, "authenticode_signed": False}))
    companion = f"SentriFaceEdge-{version}-LGPL-Corresponding-Source-Windows-x64.zip"
    with zipfile.ZipFile(dist / companion, "w") as archive:
        archive.writestr("README.md", "https://github.com/opencv/opencv")
    (dist / "compliance-manifest.json").write_text(json.dumps(
        {"lgpl_native_libraries": [{"relative_path": "cv2/x.dll", "sha256": "d1"}]}))
    (dist / "lgpl-corresponding-source-manifest.json").write_text(json.dumps({
        "version": version, "three_year_written_offer_assumed": False, "bundle_filename": companion,
        "bundle_sha256": rp.sha256(dist / companion), "producer_recipes_included": True,
        "replacement_instructions_included": True,
        "source_archives": [{"matched_dlls": [{"sha256": "d1"}]}]}))
    (dist / "dependency-inventory.json").write_text("{}")
    (dist / "artifact-inspection-commercial.json").write_text(json.dumps({"status": "PASS"}))
    register = root / rp.REGISTER
    register.parent.mkdir(parents=True)
    register.write_text(json.dumps({"items": [
        {"id": "eula", "release_blocking": True, "status": "approved", "approved_by": "Owner", "approved_on": "2027-01-01"}]}))
    return root, dist


def fake_lifecycle(commercial, app):
    return {"contract": "sentriface.installer-lifecycle-rehearsal", "contract_version": 1,
            "commercial_installer_sha256": commercial, "research_installer_sha256": None,
            "application_sha256": app, "status": "PASS",
            "scenarios": sorted(rp.COMMERCIAL_SCENARIOS | {"legacy-sibling-payload-preserved-and-ignored", "same-machine-safety-copy-and-kit"})}


def write_formal_commercial(root, dist, out, *, rehearsal=False, edition="edge"):
    name = rp.commercial_assets(VERSION, edition)[0]
    installer_digest = rp.sha256(dist / name)
    app = hashlib.sha256(b"fixture app" if edition == "edge" else b"flex app").hexdigest()
    payload = dist / release_payload.PAYLOAD
    payload.write_bytes((json.dumps({release_payload.APP: app}, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    runtime = dist / "packaged-runtime.json"
    runtime.write_text(json.dumps({"status": "PASS", "edition": edition}))
    inventory = dist / "dependency-inventory.json"
    provenance = dist / (name + ".provenance.json")
    provenance.write_text(json.dumps({
        "commit": COMMIT, "version": VERSION, "working_tree_clean": True, "target_architecture": "AMD64",
        "edition": edition, "variant": "Commercial", "authenticode_signed": False, "models_bundled": False,
        "artifacts": [{"kind": "standalone-application", "sha256": app}],
        "evidence": {"dependency_inventory": {"sha256": rp.sha256(inventory)},
                     "packaged_runtime": {"sha256": rp.sha256(runtime)}},
    }))
    evidence = root / "qa-fixtures" / ("installer-flex" if edition == "flex" else "installer-public")
    evidence.mkdir(parents=True)
    inspection = evidence / "installed-inspection-commercial.json"
    inspection.write_text(json.dumps({
        "status": "PASS", "variant": "Commercial", "installer_sha256": installer_digest,
        "application_sha256": app, "authorized_payload_sha256": rp.sha256(payload),
    }))
    lifecycle = evidence / "installer-lifecycle-rehearsal.json"
    lifecycle.write_text(json.dumps(fake_lifecycle(installer_digest, app)))
    (evidence / "packaging-acceptance.json").write_text(json.dumps({
        "checkout_sha": COMMIT, "scope": "commercial", "installer_lifecycle_sha256": rp.sha256(lifecycle),
        "native_runtime_sha256": rp.sha256(runtime), "dependency_inventory_sha256": rp.sha256(inventory),
        "installers": [{"installer": name, "sha256": installer_digest, "application_sha256": app,
                        "variant": "Commercial", "provenance_sha256": rp.sha256(provenance),
                        "inspection_sha256": rp.sha256(inspection)}],
    }))
    rp.assemble_commercial(VERSION, COMMIT, dist, root, out, formal=True, rehearsal=rehearsal, edition=edition)


@pytest.fixture
def assets(tmp_path):
    root, dist = write_commercial(tmp_path)
    commercial = tmp_path / "commercial"
    write_formal_commercial(root, dist, commercial)
    return {"commercial": commercial}


def approved_flex(github):
    owner = rp.find_release(github, ORIGIN, "owner-" + VERSION) if github.store.get(ORIGIN) else None
    asset = rp._uploaded(owner).get("release-manifest.json") if owner else None
    return asset["digest"].removeprefix("sha256:") if asset else "0" * 64


def run(github, assets, commit=COMMIT, flex=None):
    return rp.publish_commercial(github, DESTINATIONS, VERSION, commit, assets["commercial"],
                                 source_repository=SOURCE,
                                 approved_flex_manifest_sha256=flex or approved_flex(github))


# ---- version authority and triggering

@pytest.mark.parametrize("ref", [
    "refs/heads/main", "refs/heads/v2-hardening-followups", "refs/heads/release-v2.0.0-hardening",
    "refs/heads/release-2.0", "refs/heads/release-02.0.0", "refs/heads/release-2.0.0-rc1",
    "refs/tags/release-2.0.0", "refs/pull/7/merge", "refs/heads/feature/release-2.0.0",
])
def test_only_exact_release_branches_are_release_refs(ref):
    with pytest.raises(rp.ReleaseError):
        rp.release_version(ref)


def test_release_branch_must_match_configured_version(tmp_path):
    version_file = tmp_path / rp.VERSION_FILE
    version_file.parent.mkdir(parents=True)
    version_file.write_text('APP_VERSION = "3.1.4"\n')
    assert rp.validate_release_ref("refs/heads/release-3.1.4", tmp_path, [rp.VERSION_FILE]) == "3.1.4"
    with pytest.raises(rp.ReleaseError, match="does not match configured version"):
        rp.validate_release_ref("refs/heads/release-3.1.5", tmp_path, [])
    with pytest.raises(rp.ReleaseError, match="only by the version configuration"):
        rp.validate_release_ref("refs/heads/release-3.1.4", tmp_path, [rp.VERSION_FILE, "src/sentriface/engine.py"])
    version_file.write_text('APP_VERSION = "3.1"\n')
    with pytest.raises(rp.ReleaseError, match="MAJOR.MINOR.PATCH"):
        rp.validate_release_ref("refs/heads/release-3.1.4", tmp_path, [])


def test_one_version_file_is_the_only_version_authority():
    version = rp.configured_version(ROOT)
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'dynamic = ["version"]' in pyproject and 'attr = "sentriface.__version__"' in pyproject
    build = (ROOT / "build_release.ps1").read_text(encoding="utf-8")
    assert "_version.py" in build and "/DMyAppVersion=$Version" in build
    installer = (ROOT / "installer/SentriFaceEdge.iss").read_text(encoding="utf-8")
    assert "MyAppVersion must be supplied by build_release.ps1" in installer
    # No release-relevant file repeats the version literal.
    for name in ("EULA.txt", "installer/SentriFaceEdge.iss", "build_release.ps1", "frontend/package.json",
                 ".github/workflows/release.yml", "scripts/release_pipeline.py"):
        assert version not in (ROOT / name).read_text(encoding="utf-8"), name


def test_release_workflow_triggers_and_credential_boundaries():
    release = (ROOT / ".github/workflows/release.yml").read_text()
    ci = (ROOT / ".github/workflows/ci.yml").read_text()
    assert "contents: write" not in release + ci
    assert "path: release-assets/release-manifest.json" in release
    assert "path: release-assets/" + chr(10) not in release
    assert "CLOUDFLARE" not in release
    assert "workflow_call:" in release and "repository_dispatch" not in release
    assert "request-research" not in release and "PRIVATE_ACCEPTANCE" not in ci
    assert release.count("environment: release") == 3
    assert release.count("scope: commercial") == 1
    assert 'formal-commercial: "true"' in release
    assert "artifact-ids:" in release and "release_pipeline.py recover" in release
    publish_job = release.split("\n  publish:\n", 1)[1]
    assert "github.event_name == 'workflow_dispatch'" in publish_job
    assert "publication-checkpoint" in publish_job and "--approved-manifest-sha256" in publish_job
    assert "uses: ./.github/workflows/release.yml" in ci
    assert "needs: [packaging-scope, backend, frontend, lint-and-browser-smoke]" in ci
    assert "needs.packaging-scope.outputs.formal != 'true'" in ci


def test_research_publication_entry_points_are_retired():
    for command in ("research-authorize", "research-prepare", "research-publish"):
        with pytest.raises(SystemExit) as stopped:
            rp.main([command])
        assert stopped.value.code == 2


def test_only_private_installer_repository_can_receive_assets(tmp_path, assets):
    assert rp.load_destinations(ROOT) == [rp.Destination(
        "installers", "suraj-singh12/sentriface-edge-installers", True, "commercial")]
    config = tmp_path / rp.DESTINATIONS
    config.parent.mkdir(parents=True)
    origin = vars(rp.INSTALLER_ORIGIN)
    for items in ([], [origin, origin], [dict(origin, private=False)], [dict(origin, repository=SOURCE)],
                  [dict(origin, key="source")], [dict(origin, edition="research")]):
        config.write_text(json.dumps({"destinations": items}))
        with pytest.raises(rp.ReleaseError, match="approved private"):
            rp.load_destinations(tmp_path)
        with pytest.raises(rp.ReleaseError, match="approved private"):
            rp.publish_commercial(FakeGitHub(), [rp.Destination(**item) for item in items],
                                  VERSION, COMMIT, assets["commercial"], source_repository=SOURCE,
                                  approved_flex_manifest_sha256="0" * 64)


def test_separate_origin_credentials(monkeypatch):
    with pytest.raises(rp.ReleaseError, match="Writes require"):
        rp.GitHub({SOURCE: "fixture"}).publish(SOURCE, {"id": 1})
    monkeypatch.setenv("GITHUB_TOKEN", "source-read")
    monkeypatch.setenv("RELEASE_PUBLISH_TOKEN", "origin-write")
    assert rp._tokens(DESTINATIONS, SOURCE) == {SOURCE: "source-read", ORIGIN: "origin-write"}
    for token in ("source-read", ""):
        monkeypatch.setenv("RELEASE_PUBLISH_TOKEN", token)
        with pytest.raises(rp.ReleaseError, match="Separate"):
            rp._tokens(DESTINATIONS, SOURCE)


def test_private_checkout_evidence_survives_recovery_outside_customer_assets(assets, tmp_path):
    github = FakeGitHub()
    directory = assets["commercial"]
    public = rp.read_json(directory / rp.commercial_assets(VERSION)[2])
    private = tmp_path / "engineering-provenance.json"
    private.write_text(json.dumps(dict(public, branch="internal", tags_at_commit=["private-tag"])))
    with pytest.raises(rp.ReleaseError, match="engineering draft"):
        rp.preserve_provenance(github, directory, VERSION, COMMIT)
    rp.preserve_provenance(github, directory, VERSION, COMMIT, private)
    rp.preserve_provenance(github, directory, VERSION, COMMIT)
    assert github.uploads == [(ORIGIN, private.name)]
    stage_pair(github, assets, tmp_path)
    run(github, assets)
    evidence = github.store[ORIGIN][0]
    release = rp.find_release(github, ORIGIN, "v" + VERSION)
    assert evidence["draft"] and not release["draft"]
    assert private.name not in {item["name"] for item in release["assets"]}
    github.blobs[evidence["assets"][0]["id"]] = b"{}"
    with pytest.raises(rp.ReleaseError, match="Checkout evidence"):
        rp.preserve_provenance(github, directory, VERSION, COMMIT)


@pytest.fixture
def formal_run():
    github = FakeGitHub()
    archives = {}
    artifacts = []
    for name, (check, platform) in rp.FORMAL_QA.items():
        attempt = "2" if check == "frontend" else "1"
        report = dict(repository=SOURCE, run_id="99", run_attempt=attempt, commit=COMMIT,
                      check=check, platform=platform, outcome="PASS")
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("report.json", json.dumps(report))
            archive.writestr("summary.md", "PASS")
        key = len(archives) + 1
        archives[key] = data.getvalue()
        artifacts.append(dict(id=key, name=name if attempt == "1" else name + "-attempt-2",
                              digest="sha256:" + hashlib.sha256(archives[key]).hexdigest(), expired=False))
    github.qualification_artifacts = lambda run_id: artifacts
    github.qualification_zip = archives.__getitem__
    return github


def test_qa_archive_round_trip_after_expiry_and_new_attempt(assets, formal_run):
    github = formal_run
    args = github, assets["commercial"], VERSION, COMMIT, "99"
    rp.preserve_qualification(*args, attempt="2")
    rp.preserve_qualification(*args, attempt="2")
    assert len(github.uploads) == 5
    first = github.releases(ORIGIN)[0]
    assert first["draft"] and first["tag_name"] == f"qualification-{VERSION}-99-2"
    # A release-only retry can inherit jobs whose original ZIPs have expired.
    artifacts = github.qualification_artifacts("99")
    artifacts.pop()
    for item in artifacts:
        item["expired"] = True
    github.qualification_zip = lambda _: pytest.fail("Retry downloaded an expired ZIP")
    rp.preserve_qualification(*args, attempt="3")
    assert github.releases(ORIGIN)[0] == first
    assert len(github.uploads) == 10
    artifacts[0]["digest"] = "sha256:" + "0" * 64
    with pytest.raises(rp.ReleaseError, match="Expired report differs"):
        rp.preserve_qualification(*args, attempt="4")
    github.qualification_artifacts = lambda _: pytest.fail("Publication accessed expired Actions QA")
    rp.preserve_qualification(*args)
    with pytest.raises(rp.ReleaseError, match="Missing permanent"):
        rp.preserve_qualification(*args[:-1], "100")
    latest = github.store[ORIGIN][-1]
    github.blobs[latest["assets"][0]["id"]] = b"changed"
    with pytest.raises(rp.ReleaseError, match="digest mismatch"):
        rp.preserve_qualification(*args)
    assert not github.published_order and len(github.uploads) == 10


def test_retry_after_expiry_and_interrupted_qualification_upload(assets, formal_run):
    github = formal_run
    args = github, assets["commercial"], VERSION, COMMIT, "99"
    rp.preserve_qualification(*args, attempt="2")
    github.qualification_artifacts = lambda _: []
    github.fail_upload = ORIGIN, "release-manifest.json"
    with pytest.raises(rp.ReleaseError, match="interrupted upload"):
        rp.preserve_qualification(*args, attempt="3")
    with pytest.raises(rp.ReleaseError, match="Incomplete"):
        rp.preserve_qualification(*args)
    interrupted = github.store[ORIGIN][-1]
    original = interrupted["body"]
    interrupted["body"] = "different inventory"
    with pytest.raises(rp.ReleaseError):
        rp.preserve_qualification(*args, attempt="4")
    interrupted["body"] = original
    before = github.releases(ORIGIN)
    rp.preserve_qualification(*args, attempt="4")
    assert github.releases(ORIGIN)[:-1] == before
    rp.preserve_qualification(*args)


@pytest.mark.parametrize("problem", ["missing", "duplicate", "expired", "digest", "commit", "public"])
def test_formal_qa_fails_closed_before_archiving(assets, formal_run, problem):
    github = formal_run
    artifacts = github.qualification_artifacts("99")
    if problem == "missing":
        artifacts.pop()
    elif problem == "duplicate":
        artifacts.append(artifacts[0])
    elif problem == "expired":
        artifacts[0]["expired"] = True
    elif problem == "digest":
        artifacts[0]["digest"] = "sha256:" + "0" * 64
    elif problem == "public":
        github.repos[ORIGIN]["private"] = False
    with pytest.raises(rp.ReleaseError):
        rp.preserve_qualification(github, assets["commercial"], VERSION,
                                  "b" * 40 if problem == "commit" else COMMIT, "99", attempt="2")
    assert not github.uploads and not github.store[ORIGIN]


def test_release_lookup_paginates_past_one_hundred_private_records(monkeypatch):
    github = rp.GitHub({})
    pages = [[{"tag_name": f"engineering-{index}"} for index in range(100)], [{"tag_name": "old"}]]

    def fetch(repository, method, url, **kwargs):
        assert method == "GET" and url.endswith(f"&page={3 - len(pages)}")
        return pages.pop(0)

    monkeypatch.setattr(github, "_call", fetch)
    assert rp.find_release(github, ORIGIN, "old") == {"tag_name": "old"}


def test_publishes_commercial_bytes_only_to_private_origin(assets, tmp_path):
    github = FakeGitHub()
    stage_pair(github, assets, tmp_path)
    result = run(github, assets)
    assert result["status"] == "PUBLISHED"
    release = github.store[ORIGIN][0]
    notes = release["body"]
    assert "Suraj Singh" in notes and "https://sentriface.in" in notes and "https://downloads.sentriface.in" in notes
    assert github.published_order == [ORIGIN]
    assert release["target_commitish"] is None and release["prerelease"]
    assert not github.tags
    held = {asset["name"]: asset["digest"] for asset in release["assets"]}
    assert held == {name: "sha256:" + digest for name, digest in result["commercial_sha256"].items()}


def test_resume_refuses_unqualified_release_notes(assets):
    github = FakeGitHub()
    github.fail_upload = (ORIGIN, rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError):
        run(github, assets)
    github.store[ORIGIN][0]["body"] += "suraj-singh12"
    github.fail_upload = None
    with pytest.raises(rp.ReleaseError, match="qualified release notes"):
        run(github, assets)
    assert not github.published_order


def test_already_published_version_is_verified_and_untouched(assets, tmp_path):
    github = FakeGitHub()
    stage_pair(github, assets, tmp_path)
    run(github, assets)
    before = json.dumps(github.store, sort_keys=True)
    probes, uploads, published = list(github.write_probes), list(github.uploads), list(github.published_order)
    assert run(github, assets)["status"] == "PUBLISHED"
    assert json.dumps(github.store, sort_keys=True) == before
    assert (probes, uploads, published) == (github.write_probes, github.uploads, github.published_order)


def test_same_version_from_another_revision_is_rejected(assets, tmp_path):
    github = FakeGitHub()
    stage_pair(github, assets, tmp_path)
    run(github, assets)
    with pytest.raises(rp.ReleaseError, match="manifest"):
        run(github, assets, commit="b" * 40)


def test_foreign_release_with_same_tag_is_rejected(assets):
    github = FakeGitHub()
    github.create_draft(ORIGIN, f"v{VERSION}", "manual", "hand made", None)
    with pytest.raises(rp.ReleaseError, match="different revision or process"):
        run(github, assets)
    assert github.published_order == []


@pytest.mark.parametrize("change,match", [
    (lambda g: g.repos.pop(ORIGIN), "does not exist"),
    (lambda g: g.repos[ORIGIN].update(full_name="owner/other"), "identity does not match"),
    (lambda g: g.repos[ORIGIN].update(private=False), "must be private"),
    (lambda g: g.repos[ORIGIN].update(archived=True), "archived"),
    (lambda g: g.write_denied.add(ORIGIN), "denied release write access"),
])
def test_destination_and_permission_validation(assets, change, match):
    github = FakeGitHub()
    change(github)
    with pytest.raises(rp.ReleaseError, match=match):
        run(github, assets)
    assert all(not releases for releases in github.store.values())


def test_preflight_uses_actual_write_permission_without_push_metadata():
    github = FakeGitHub()
    github.repos[ORIGIN]["permissions"] = {"push": False}
    assert rp.preflight(github, DESTINATIONS, VERSION, COMMIT) == {
        "installers": "absent",
    }
    assert github.write_probes == [(d.repository, "main") for d in DESTINATIONS]


@pytest.mark.parametrize(
    "failure,match",
    [(None, None), ("empty-repository", "HTTP 409"), ("write-denied", "HTTP 403"),
     ("wrong-draft", "expected empty draft"), ("draft-changed", "identity changed"),
     ("delete-denied", "HTTP 404"),
     ("still-exists", "still exists"), ("tag-exists", "created a tag")],
)
def test_release_write_probe_checks_http_capability_and_cleans_up(monkeypatch, failure, match):
    requests = []
    draft = {}

    class Response:
        def __init__(self, status, data=None):
            self.status = status
            self.data = json.dumps(data).encode() if data is not None else b""

        def read(self):
            return self.data

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    def urlopen(request, timeout):
        method, url = request.get_method(), request.full_url
        assert url.startswith(f"https://api.github.com/repos/{ORIGIN}/")
        assert request.get_header("Authorization") == "Bearer source-token"
        assert "Authorization" not in request.headers  # Never forwarded to a redirect.
        requests.append(method)

        def http_error(code):
            raise urllib.error.HTTPError(url, code, "simulated", {}, None)

        if url.endswith("/commits/default%2Fbranch"):
            if failure == "empty-repository":
                http_error(409)
            return Response(200, {"sha": COMMIT})
        if method == "POST":
            if failure == "write-denied":
                http_error(403)
            payload = json.loads(request.data)
            assert url.endswith("/releases") and re.fullmatch("sentriface-preflight-[0-9a-f]{32}", payload["tag_name"])
            assert payload["draft"] is True and payload["target_commitish"] == COMMIT
            draft.update(payload, id=1, assets=[], draft=failure != "wrong-draft")
            return Response(201, draft)
        if url.endswith("/releases/1"):
            if method == "GET" and "DELETE" not in requests:
                return Response(200, {**draft, "draft": failure != "draft-changed"})
            if method == "DELETE" and failure != "delete-denied":
                return Response(204)
            if method == "GET" and failure == "still-exists":
                return Response(200, {"id": 1})
            http_error(404)
        tag = draft["tag_name"]
        assert method == "GET" and url.endswith(f"/git/ref/tags/{tag}")
        if failure == "tag-exists":
            return Response(200, {"ref": f"refs/tags/{tag}"})
        http_error(404)

    monkeypatch.setattr(rp.urllib.request, "urlopen", urlopen)
    client = rp.GitHub({ORIGIN: "source-token"})
    if match:
        with pytest.raises(rp.ReleaseError, match=match):
            client.verify_release_write(ORIGIN, "default/branch")
        if failure in ("empty-repository", "write-denied", "wrong-draft", "draft-changed"):
            assert "DELETE" not in requests
    else:
        client.verify_release_write(ORIGIN, "default/branch")
        assert requests == ["GET", "POST", "GET", "DELETE", "GET", "GET"]


def test_research_file_in_commercial_assets_blocks_everything(assets):
    (assets["commercial"] / f"SentriFaceEdge-{VERSION}-Research-x64.exe").write_bytes(b"x")
    github = FakeGitHub()
    with pytest.raises(rp.ReleaseError, match="allowlist"):
        run(github, assets)
    assert not github.uploads
    assert github.published_order == []


def test_rehearsal_assets_cannot_be_published(tmp_path):
    root, dist = write_commercial(tmp_path)
    out = tmp_path / "rehearsal"
    write_formal_commercial(root, dist, out, rehearsal=True)
    github = FakeGitHub()
    with pytest.raises(rp.ReleaseError, match="qualification is missing or unsupported"):
        run(github, {"commercial": out})
    assert github.uploads == []


def test_corrupted_upload_is_detected_before_anything_is_public(assets):
    github = FakeGitHub()
    github.corrupt = (ORIGIN, rp.commercial_assets(VERSION)[0])
    with pytest.raises(rp.ReleaseError, match="differs from the qualified artifact"):
        run(github, assets)
    assert github.published_order == []


# ---- recovery

def test_interrupted_upload_resumes_without_republishing(assets, tmp_path):
    github = FakeGitHub()
    github.fail_upload = (ORIGIN, rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        run(github, assets)
    assert github.published_order == []
    archive_pair(github, assets, tmp_path)
    first = list(github.release_uploads)
    assert run(github, assets)["status"] == "PUBLISHED"
    assert len(github.release_uploads) == len(set(github.release_uploads))  # nothing uploaded twice
    assert set(first) < set(github.release_uploads)


def test_visibility_change_before_publication_blocks_private_draft(assets):
    github = FakeGitHub()

    def make_public_after_upload():
        if github.uploads:
            github.repos[ORIGIN]["private"] = False

    with pytest.raises(rp.ReleaseError, match="must be private"):
        rp.publish_commercial(github, DESTINATIONS, VERSION, COMMIT, assets["commercial"],
                              source_repository=SOURCE, approved_flex_manifest_sha256="0" * 64,
                              require_current=make_public_after_upload)
    assert not github.published_order


def test_published_release_missing_an_asset_is_never_altered(assets, tmp_path):
    github = FakeGitHub()
    stage_pair(github, assets, tmp_path)
    run(github, assets)
    github.store[ORIGIN][0]["assets"].pop()
    with pytest.raises(rp.ReleaseError, match="cannot be altered"):
        run(github, assets)


def rebuilt(assets, tmp_path):
    """A later unsigned rebuild of the same revision: same names, different installer bytes."""
    root, dist = write_commercial(tmp_path / "again")
    (dist / rp.commercial_assets(VERSION)[0]).write_bytes(b"commercial installer, rebuilt")
    digest = hashlib.sha256(b"commercial installer, rebuilt").hexdigest()
    (dist / rp.commercial_assets(VERSION)[1]).write_text(f"{digest}  x\n")
    out = tmp_path / "rebuilt"
    write_formal_commercial(root, dist, out)
    return {**assets, "commercial": out}


def stage_pair(github, assets, tmp_path):
    rp.stage(github, rp.INSTALLER_ORIGIN, VERSION, COMMIT, assets["commercial"], rp.commercial_assets(VERSION))
    archive_pair(github, assets, tmp_path)


def archive_pair(github, assets, tmp_path):
    root, dist = write_commercial(tmp_path / "owner", edition="flex")
    flex = tmp_path / "flex"
    write_formal_commercial(root, dist, flex, edition="flex")
    provenance = rp.read_json(flex / rp.commercial_assets(VERSION, "flex")[2])
    private = tmp_path / "private.json"
    private.write_text(json.dumps(dict(provenance, branch="fixture", tags_at_commit=[])))
    rp.preserve_provenance(github, flex, VERSION, COMMIT, private)
    rp.owner_checkpoint(github, assets["commercial"], VERSION, COMMIT, flex)
    return flex


@pytest.mark.parametrize("version", ["3.0.0", "3.1.0"])
def test_historical_installer_identity(version):
    assert rp.commercial_assets(version)[0] == f"SentriFaceEdge-{version}-Commercial-x64.exe"
    with pytest.raises(rp.ReleaseError, match="Historical"):
        rp.commercial_assets(version, "flex")


def test_retry_interrupted_owner_upload_reuses_verified_pair(assets, tmp_path):
    github = FakeGitHub()
    github.fail_upload = (ORIGIN, rp.commercial_assets(VERSION, "flex")[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        archive_pair(github, assets, tmp_path)
    flex = tmp_path / "flex"
    assert "SentriFace Edge Flex" in (flex / "RELEASE-NOTES.md").read_text()
    rp.owner_checkpoint(github, assets["commercial"], VERSION, COMMIT, flex)
    assert len(github.release_uploads) == len(set(github.release_uploads))


def test_publication_requires_the_approved_flex_manifest(assets, tmp_path):
    github = FakeGitHub()
    stage_pair(github, assets, tmp_path)
    for digest in ("not-a-digest", "f" * 64):
        with pytest.raises(rp.ReleaseError, match="Flex manifest"):
            run(github, assets, flex=digest)
    assert not github.published_order


def test_owner_readback_required_for_recovery(assets, tmp_path):
    github = FakeGitHub()
    edge = assets["commercial"]
    rp.stage(github, rp.INSTALLER_ORIGIN, VERSION, COMMIT, edge, rp.commercial_assets(VERSION))
    with pytest.raises(rp.ReleaseError, match="Flex archive"):
        run(github, assets)
    assert not github.published_order
    with pytest.raises(rp.ReleaseError, match="Flex archive"):
        rp.recover_commercial(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "missing")
    flex = archive_pair(github, assets, tmp_path)
    uploads = list(github.uploads)
    rp.owner_checkpoint(github, edge, VERSION, COMMIT, flex)
    assert uploads == github.uploads
    owner = rp.find_release(github, ORIGIN, "owner-" + VERSION)
    assert owner["draft"]
    github.blobs[owner["assets"][0]["id"]] += b"!"
    with pytest.raises(rp.ReleaseError):
        rp.recover_commercial(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "damaged")


def test_rerun_recovers_the_original_qualified_assets_instead_of_a_rebuild(assets, tmp_path):
    github = FakeGitHub()
    rp.stage(github, rp.INSTALLER_ORIGIN, VERSION, COMMIT, assets["commercial"], rp.commercial_assets(VERSION))
    assert github.store[ORIGIN][0]["draft"]
    archive_pair(github, assets, tmp_path)
    original = {name: rp.sha256(assets["commercial"] / name) for name in rp.commercial_assets(VERSION)}
    # A rebuild would not match what is already uploaded, and is refused.
    with pytest.raises(rp.ReleaseError, match="differs from the qualified artifact"):
        run(github, rebuilt(assets, tmp_path))
    assert github.published_order == []
    assert rp.plan_commercial(github, DESTINATIONS, VERSION, COMMIT) == "recover"
    recovered = tmp_path / "recovered"
    assert rp.recover_commercial(github, DESTINATIONS, VERSION, COMMIT, recovered) == original
    result = run(github, {**assets, "commercial": recovered})
    assert result["status"] == "PUBLISHED" and result["commercial_sha256"] == original
    held = {a["name"]: hashlib.sha256(github.blobs[a["id"]]).hexdigest() for a in github.store[ORIGIN][0]["assets"]}
    assert held == original
    for record in github.store[ORIGIN]:
        assert len(record["assets"]) == len({item["name"] for item in record["assets"]})


def test_published_copy_can_be_recovered_without_mutation(assets, tmp_path):
    github = FakeGitHub()
    stage_pair(github, assets, tmp_path)
    run(github, assets)
    before = json.dumps(github.store[ORIGIN], sort_keys=True)
    assert rp.plan_commercial(github, DESTINATIONS, VERSION, COMMIT) == "recover"
    recovered = tmp_path / "recovered"
    rp.recover_commercial(github, DESTINATIONS, VERSION, COMMIT, recovered)
    uploads = len(github.uploads)
    assert run(github, {**assets, "commercial": recovered})["status"] == "PUBLISHED"
    assert len(github.uploads) == uploads and github.published_order == [ORIGIN]
    assert json.dumps(github.store[ORIGIN], sort_keys=True) == before  # published assets untouched


def test_recovery_refuses_assets_that_do_not_match_their_manifest(assets, tmp_path):
    github = FakeGitHub()
    github.corrupt = (ORIGIN, rp.commercial_assets(VERSION)[0])
    with pytest.raises(rp.ReleaseError):
        run(github, assets)
    with pytest.raises(rp.ReleaseError, match="do not match their qualified release manifest"):
        rp.recover_commercial(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "recovered")


def test_partial_private_draft_blocks_rebuild(assets):
    github = FakeGitHub()
    github.fail_upload = (ORIGIN, rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        run(github, assets)
    with pytest.raises(rp.ReleaseError, match="Incomplete private"):
        rp.plan_commercial(github, DESTINATIONS, VERSION, COMMIT)
    assert github.store[ORIGIN][0]["draft"]
    assert rp.plan_commercial(FakeGitHub(), DESTINATIONS, VERSION, COMMIT) == "build"


def test_commercial_interruption_uses_same_run_checkpoint(assets, tmp_path):
    github = FakeGitHub()
    github.fail_upload = (ORIGIN, rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        run(github, assets)
    archive_pair(github, assets, tmp_path)
    held = list(github.uploads)
    assert github.uploads == held and github.store[ORIGIN]
    assert run(github, assets)["status"] == "PUBLISHED"
    assert len(github.release_uploads) == len(set(github.release_uploads))


def test_only_published_identical_commercial_bytes_can_supply_the_shared_app(assets, tmp_path):
    github = FakeGitHub()
    with pytest.raises(rp.ReleaseError, match="not published"):
        rp.published_commercial_reference(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "out")
    stage_pair(github, assets, tmp_path)
    run(github, assets)
    github.store[ORIGIN][0]["assets"][0]["digest"] = "sha256:" + "1" * 64
    with pytest.raises(rp.ReleaseError, match="differs from the published bytes"):
        rp.published_commercial_reference(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "out")


def test_stale_branch_after_staging_stops_before_publication(assets):
    github = FakeGitHub()
    def reject_when_staged():
        if all(github.store[d.repository] for d in DESTINATIONS):
            raise rp.ReleaseError("stale source")
    with pytest.raises(rp.ReleaseError, match="stale source"):
        rp.publish_commercial(github, DESTINATIONS, VERSION, COMMIT, assets["commercial"],
                              source_repository=SOURCE, approved_flex_manifest_sha256="0" * 64,
                              require_current=reject_when_staged)
    assert not github.published_order


@pytest.mark.parametrize("name", ["../x", "x/../../y", "x\\y", "AUX.txt", "AUX .txt", "x/det.onnx", "/root", "foo:ads"])
def test_payload_rejects_unsafe_path(name):
    with pytest.raises(ValueError, match="Invalid model-free payload path"):
        release_payload.validate_files({release_payload.APP: "a" * 64, name: "a" * 64})


def test_payload_restore_copies_only_verified_bytes(tmp_path):
    installed = tmp_path / "installed"
    installed.mkdir()
    app = installed / release_payload.APP
    app.write_bytes(b"fixture app")
    payload = release_payload.snapshot(installed)
    (installed / "unins000.exe").write_bytes(b"installer-only file")
    out = tmp_path / "restored"
    release_payload.restore(installed, out, payload)
    assert release_payload.snapshot(out) == payload
    app.write_bytes(b"different application")
    with pytest.raises(ValueError, match="does not match qualified bytes"):
        release_payload.restore(installed, tmp_path / "tampered", payload)


def test_commercial_payload_requires_independently_approved_runtime_ui_and_compliance(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    ui = root / release_payload.UI_ROOT
    ui.mkdir(parents=True)
    (ui / "index.html").write_bytes(b"known UI")
    subprocess.run(["git", "add", release_payload.UI_ROOT], cwd=root, check=True)
    policy = root / release_payload.RUNTIME_POLICY
    policy.parent.mkdir(parents=True)
    native = "dependencies/known.dll"
    policy.write_text(json.dumps({
        "contract_version": 1, "reference_release_manifest_sha256": "a" * 64, "approved_runtime_paths": [native],
        "approved_runtime_hashes": {native: hashlib.sha256(b"known native").hexdigest()},
    }))

    dist = tmp_path / "dist"
    (dist / "sentriface/ui_static").mkdir(parents=True)
    (dist / "dependencies").mkdir()
    (dist / release_payload.APP).write_bytes(b"compiler output")
    (dist / native).write_bytes(b"known native")
    (dist / "sentriface/ui_static/index.html").write_bytes(b"known UI")
    assert set(release_payload.authorize_commercial(dist, root)) == {
        release_payload.APP, native, "sentriface/ui_static/index.html",
    }

    for unknown in ("sentriface/ui_static/stray.json", "dependencies/unnamed.bin", "dependencies/extra.dll"):
        overlay = dist / unknown
        overlay.write_bytes(b"harmless fixture")
        with pytest.raises(ValueError, match="unexpected"):
            release_payload.authorize_commercial(dist, root)
        overlay.unlink()
    (dist / native).write_bytes(b"other native")
    with pytest.raises(ValueError, match="changed"):
        release_payload.authorize_commercial(dist, root)
    (dist / native).write_bytes(b"known native")

    def license_record(name):
        return {"path": name, "sha256": hashlib.sha256(name.encode()).hexdigest()}

    licenses = ["python/CPython-LICENSE.txt", "tooling/InnoSetup-license.txt", "LGPL_SOURCE_AND_REPLACEMENT.md"]
    cpython, inno, lgpl = (license_record(name) for name in licenses)
    for name in licenses:
        path = dist / "third_party_licenses" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
    compliance = tmp_path / "compliance-manifest.json"
    compliance.write_text(json.dumps({
        "contract": "sentriface.distribution-compliance-manifest", "contract_version": 1,
        "cpython_license": cpython, "inno_setup_evidence": {"license_file": inno["path"], "sha256": inno["sha256"]},
        "lgpl_document": lgpl, "supplemental_canonical_licenses": [], "python_packages": [], "frontend_packages": [],
    }))
    (dist / "third_party_licenses/compliance-manifest.json").write_bytes(compliance.read_bytes())
    assert len(release_payload.authorize_commercial(dist, root, compliance)) == 7
    (dist / "third_party_licenses/python/extra.txt").write_bytes(b"unlisted text")
    with pytest.raises(ValueError, match="extra.txt"):
        release_payload.authorize_commercial(dist, root, compliance)


def test_public_provenance_retains_digests_and_archives_checkout_details(tmp_path, monkeypatch):
    from scripts import write_release_metadata as metadata

    installer = tmp_path / "installer.exe"
    installer.write_bytes(b"fixture")
    report = tmp_path / "report.json"
    report.write_text('{"status":"PASS"}')
    monkeypatch.setattr(sys, "argv", [
        "metadata", "--version", VERSION, "--installer", str(installer),
        "--application", str(installer), "--inspection", str(report),
        "--runtime-report", str(report), "--dependencies", str(report), "--lockfile", str(report),
    ])
    monkeypatch.setattr(metadata, "_git", lambda command, *args: {
        "rev-parse": COMMIT, "branch": "internal", "tag": "private-tag", "status": "",
    }[command])
    assert metadata.main() == 0
    private = rp.read_json(tmp_path / "private/engineering-provenance.json")
    public = rp.read_json(tmp_path / "installer.exe.provenance.json")
    assert private.pop("branch") == "internal"
    assert private.pop("tags_at_commit") == ["private-tag"]
    assert public == private
    assert public["commit"] == COMMIT
    assert public["artifacts"][0]["sha256"] == rp.sha256(installer)


@pytest.mark.parametrize("surface", ["notes", "companion", "provenance", "installer", "manifest"])
def test_assembly_refuses_private_distribution_references(tmp_path, surface):
    root, dist = write_commercial(tmp_path)
    installer, _, provenance = rp.commercial_assets(VERSION)[:3]
    if surface == "notes":
        notes = root / "docs/releases" / f"{VERSION}.md"
        notes.parent.mkdir()
        notes.write_text("See .github/workflows/release.yml")
    elif surface == "companion":
        with zipfile.ZipFile(next(dist.glob("*.zip")), "a", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("REPLACEMENT.md", "SURAJ-SINGH12")
    elif surface == "provenance":
        path = dist / provenance
        path.write_text(json.dumps(dict(rp.read_json(path), branch="internal")))
    elif surface == "installer":
        path = dist / installer
        path.write_bytes("Suraj-Singh12".encode("utf-16le"))
        (dist / (installer + ".sha256")).write_text(rp.sha256(path))
    else:
        (dist / "dependency-inventory.json").write_text('{"repository":"sentri-face-edge"}')
    with pytest.raises(rp.ReleaseError, match="privacy|private checkout"):
        rp.assemble_commercial(VERSION, COMMIT, dist, root, tmp_path / "out")


def test_clean_commercial_installation_requires_two_way_exact_inventory(tmp_path):
    root = tmp_path / "source"
    installed = tmp_path / "installed"
    installed.mkdir()
    for output, source in release_payload.INSTALLER_FILES.items():
        origin = root / source
        origin.parent.mkdir(parents=True, exist_ok=True)
        origin.write_bytes(source.encode())
        target = installed / output
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(origin.read_bytes())
    (installed / release_payload.APP).write_bytes(b"application")
    for name in ("unins000.exe", "unins000.dat"):
        (installed / name).write_bytes(b"inno generated")
    files = {release_payload.APP: rp.sha256(installed / release_payload.APP)}
    release_payload.verify_clean_installed(installed, files, root)

    uninstaller = installed / "unins000.exe"
    uninstaller.write_bytes(b"x" * (1024 * 1024 - 5) + "suraj-singh12".encode("utf-16le"))
    with pytest.raises(ValueError, match="Private distribution reference"):
        release_payload.verify_clean_installed(installed, files, root)
    uninstaller.write_bytes(b"inno generated")

    extra = installed / "support" / "extra.txt"
    extra.write_text("inert nested fixture")
    with pytest.raises(ValueError, match="support/extra.txt"):
        release_payload.verify_clean_installed(installed, files, root)
    extra.unlink()
    (installed / "EULA.txt").write_bytes(b"other notice")
    with pytest.raises(ValueError, match=r"changed=\['EULA.txt'\]"):
        release_payload.verify_clean_installed(installed, files, root)


@pytest.mark.skipif(sys.platform == "win32", reason="Creating test symlinks requires Windows privilege")
def test_release_inventory_rejects_nested_symlink(tmp_path):
    (tmp_path / release_payload.APP).write_bytes(b"application")
    directory = tmp_path / "nested"
    directory.mkdir()
    (directory / "link").symlink_to(tmp_path / release_payload.APP)
    with pytest.raises(ValueError, match="regular files and directories"):
        release_payload.snapshot(tmp_path)


def test_formal_checkpoint_rejects_changed_authorized_payload_and_reads_legacy_manifest(tmp_path):
    root, dist = write_commercial(tmp_path)
    out = tmp_path / "commercial"
    write_formal_commercial(root, dist, out)
    manifest = rp.read_json(out / "release-manifest.json")
    assert rp.verify_commercial_qualification(manifest, VERSION)
    manifest["qualification"]["payload"]["renamed.txt"] = "b" * 64
    with pytest.raises(rp.ReleaseError, match="authorized inventory"):
        rp.verify_commercial_qualification(manifest, VERSION)
    manifest["qualification"]["payload"].pop("renamed.txt")
    manifest["qualification"].pop("authorized_payload_sha256")
    assert rp.verify_commercial_qualification(manifest, VERSION)
    evidence = root / "qa-fixtures/installer-public"
    inspection = evidence / "installed-inspection-commercial.json"
    report = rp.read_json(inspection)
    report["authorized_payload_sha256"] = "c" * 64
    inspection.write_text(json.dumps(report), encoding="utf-8")
    receipt = evidence / "packaging-acceptance.json"
    details = rp.read_json(receipt)
    details["installers"][0]["inspection_sha256"] = rp.sha256(inspection)
    receipt.write_text(json.dumps(details), encoding="utf-8")
    with pytest.raises(rp.ReleaseError, match="does not match the installer"):
        rp.assemble_commercial(VERSION, COMMIT, dist, root, tmp_path / "retry", formal=True)


# ---- compliance gate and assembly

def test_compliance_gate_passes_then_fails_closed(tmp_path):
    root, dist = write_commercial(tmp_path)
    assert rp.compliance_gate(VERSION, dist, root, rehearsal=False)["publishable"] is True
    register = root / rp.REGISTER
    register.write_text(json.dumps({"items": [{"id": "eula", "release_blocking": True, "status": "pending"}]}))
    rehearsal = rp.compliance_gate(VERSION, dist, root, rehearsal=True)
    assert rehearsal["status"] == "PASS" and rehearsal["publishable"] is False and rehearsal["warnings"]
    with pytest.raises(rp.ReleaseError, match="approval outstanding: eula"):
        rp.compliance_gate(VERSION, dist, root, rehearsal=False)
    register.write_text(json.dumps({"items": [{"id": "eula", "release_blocking": True, "status": "approved"}]}))
    with pytest.raises(rp.ReleaseError, match="lacks approver"):
        rp.compliance_gate(VERSION, dist, root, rehearsal=True)


@pytest.mark.parametrize("mutate,match", [
    (lambda d: (d / "compliance-manifest.json").write_text(json.dumps(
        {"lgpl_native_libraries": [{"relative_path": "new.dll", "sha256": "zz"}]})), "no corresponding source"),
    (lambda d: next(d.glob("*LGPL*.zip")).write_bytes(b"tampered"), "does not match its manifest"),
    (lambda d: (d / "artifact-inspection-commercial.json").write_text('{"status": "FAIL"}'), "inspection did not pass"),
    (lambda d: (d / "lgpl-corresponding-source-manifest.json").unlink(), "missing or unreadable"),
])
def test_compliance_gate_failures_block_even_in_rehearsal(tmp_path, mutate, match):
    root, dist = write_commercial(tmp_path)
    mutate(dist)
    with pytest.raises(rp.ReleaseError, match=match):
        rp.compliance_gate(VERSION, dist, root, rehearsal=True)


def test_assembly_rejects_wrong_revision_and_tampered_installer(tmp_path):
    root, dist = write_commercial(tmp_path)
    with pytest.raises(rp.ReleaseError, match="provenance"):
        rp.assemble_commercial(VERSION, "b" * 40, dist, root, tmp_path / "o1")
    (dist / rp.commercial_assets(VERSION)[0]).write_bytes(b"other")
    with pytest.raises(rp.ReleaseError, match="recorded SHA-256"):
        rp.assemble_commercial(VERSION, COMMIT, dist, root, tmp_path / "o2")


def test_credential_is_never_sent_to_other_hosts():
    client = rp.GitHub({"owner/x": "token"})
    with pytest.raises(rp.ReleaseError, match="unexpected host"):
        client._call("owner/x", "GET", "https://example.com/repos/owner/x")
    with pytest.raises(rp.ReleaseError, match="No publication credential"):
        client._call("owner/y", "GET", "https://api.github.com/repos/owner/y")


# ---- corresponding-source companion

def _companion(tmp_path, recipes):
    import hashlib as h
    import zipfile

    sys.path.insert(0, str(ROOT))
    from scripts.build_lgpl_companion_source import build_companion_source_package

    compliance = tmp_path / "compliance-manifest.json"
    compliance.write_text(json.dumps({"lgpl_native_libraries": [
        {"relative_path": "cv2/opencv_videoio_ffmpeg4110_64.dll", "size_bytes": 1, "sha256": "a" * 64},
        {"relative_path": "numpy.libs/libopenblas64_x.dll", "size_bytes": 1, "sha256": "b" * 64}]}))

    def download(url, destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(url.encode())

    if recipes is not None:
        pinned = json.loads((recipes / "sources.json").read_text())
        for entry in pinned["files"]:
            entry["sha256"] = h.sha256(entry["url"].encode()).hexdigest()
        (recipes / "sources.json").write_text(json.dumps(pinned))
    manifest = build_companion_source_package(
        compliance_manifest_path=compliance, output_dir=tmp_path / "out", cache_dir=tmp_path / "cache",
        version=VERSION, download_fn=download, recipes_dir=recipes)
    with zipfile.ZipFile(tmp_path / "out" / manifest["bundle_filename"]) as archive:
        return manifest, set(archive.namelist()), archive.read("SHA256SUMS.txt").decode()


def test_companion_contains_recipes_pinned_inputs_and_replacement_instructions(tmp_path):
    import shutil

    recipes = tmp_path / "lgpl"
    shutil.copytree(ROOT / "packaging/lgpl", recipes)
    manifest, names, sums = _companion(tmp_path, recipes)
    assert manifest["producer_recipes_included"] is True and manifest["replacement_instructions_included"] is True
    assert {"REPLACEMENT.md", "build-recipes/ffmpeg-plugin/rebuild.sh", "build-recipes/ffmpeg-plugin/Dockerfile",
            "build-recipes/openblas/rebuild.sh", "sources/opencv-09892c9.tar.gz",
            "sources/openblas-libs-1949e84a.tar.gz", "sources/libvpx-v1.15.0.tar.gz",
            "sources/libaom-3.11.0.tar.gz", "sources/ffmpeg-4.4.5.tar.xz",
            "sources/opencv-ffmpeg-build-d63d7c1/ffmpeg/make_mingw.sh"} <= names
    for entry in manifest["supplementary_sources"]:
        assert f"{entry['sha256']}  sources/{entry['path']}" in sums
    # Every input the recipes read is pinned.
    script = (ROOT / "packaging/lgpl/ffmpeg-plugin/rebuild.sh").read_text(encoding="utf-8")
    assert script.startswith("#!/bin/bash\nset -ex\n") and "git clone" not in script and "curl" not in script


def test_companion_without_recipes_cannot_pass_the_gate(tmp_path):
    manifest, names, _ = _companion(tmp_path, None)
    assert manifest["producer_recipes_included"] is False and manifest["replacement_instructions_included"] is False
    assert not any(name.startswith("build-recipes/") for name in names)


def test_companion_rejects_a_pinned_input_with_the_wrong_hash(tmp_path):
    import shutil

    from scripts.build_lgpl_companion_source import build_companion_source_package

    recipes = tmp_path / "lgpl"
    shutil.copytree(ROOT / "packaging/lgpl", recipes)
    compliance = tmp_path / "c.json"
    compliance.write_text(json.dumps({"lgpl_native_libraries": [
        {"relative_path": "numpy.libs/libopenblas64_x.dll", "size_bytes": 1, "sha256": "b" * 64}]}))

    def download(url, destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"not the pinned bytes")

    with pytest.raises(ValueError, match="does not match its recorded SHA-256"):
        build_companion_source_package(
            compliance_manifest_path=compliance, output_dir=tmp_path / "out", cache_dir=tmp_path / "cache",
            version=VERSION, download_fn=download, recipes_dir=recipes)


def _flaky_download(monkeypatch, tmp_path, failures, **kwargs):
    from scripts import build_lgpl_companion_source as lgpl

    calls, sleeps = [], []

    def urlopen(request, timeout):
        calls.append(request.full_url)
        if failures:
            raise failures.pop(0)
        return io.BytesIO(b"exact upstream bytes")

    monkeypatch.setattr(lgpl.urllib.request, "urlopen", urlopen)
    target = tmp_path / "cache" / "file.sh"
    lgpl._download_file("https://raw.githubusercontent.com/x/file.sh", target, sleep=sleeps.append, **kwargs)
    return target, calls, sleeps


def _http_error(code, retry_after=None):
    from email.message import Message

    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://raw.githubusercontent.com/x/file.sh", code, "error", headers, None)


def test_companion_download_retries_rate_limits_and_server_errors(tmp_path, monkeypatch):
    failures = [_http_error(429, "7"), _http_error(503), urllib.error.URLError("reset"), _http_error(429, "86400")]
    target, calls, sleeps = _flaky_download(monkeypatch, tmp_path, failures)
    assert target.read_bytes() == b"exact upstream bytes" and len(calls) == 5
    assert sleeps == [7.0, 4.0, 8.0, 120.0]  # Retry-After first, bounded; otherwise exponential backoff
    assert not list(target.parent.glob("*.part"))


def test_companion_download_honours_an_http_date_retry_after():
    from email.utils import format_datetime
    from datetime import datetime, timedelta, timezone

    from scripts.build_lgpl_companion_source import _retry_delay

    later = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=30), usegmt=True)
    assert 25 <= _retry_delay(0, later) <= 30
    asctime = (datetime.now(timezone.utc) + timedelta(seconds=30)).strftime("%a %b %d %H:%M:%S %Y")
    assert 25 <= _retry_delay(0, asctime) <= 30
    assert _retry_delay(3, "not a date") == 16.0


def test_companion_download_gives_up_after_bounded_attempts(tmp_path, monkeypatch):
    failures = [_http_error(429) for _ in range(3)]
    with pytest.raises(RuntimeError, match=r"HTTP 429 after 3 attempt\(s\): https://raw"):
        _flaky_download(monkeypatch, tmp_path, failures, attempts=3)
    assert not (tmp_path / "cache" / "file.sh").exists()


def test_companion_download_does_not_retry_permanent_errors(tmp_path, monkeypatch):
    failures = [_http_error(404)]
    with pytest.raises(RuntimeError, match="HTTP 404 after 1 attempt"):
        _flaky_download(monkeypatch, tmp_path, failures)
    assert not failures


def test_approval_register_names_the_release_blocking_decisions(tmp_path):
    register_text = (ROOT / rp.REGISTER).read_text(encoding="utf-8")
    register = json.loads(register_text)
    blocking = {item["id"]: item for item in register["items"] if item["release_blocking"]}
    assert set(blocking) == {"commercial-eula-legal-approval", "licensor-legal-identity",
                             "microsoft-vc-runtime-redistribution"}
    identity = blocking["licensor-legal-identity"]
    assert identity["status"] == "approved"
    assert identity["approved_by"] == "suraj-singh12 (owner)"
    assert re.fullmatch(r"CO-[a-f0-9]{32}", identity["evidence"])
    eula = blocking["commercial-eula-legal-approval"]
    assert eula["status"] == "approved"
    assert eula["approved_by"] == "suraj-singh12 (owner)"
    assert eula["approved_on"]
    runtime = blocking["microsoft-vc-runtime-redistribution"]
    assert runtime["status"] == "approved"
    assert runtime["approved_by"] == "suraj-singh12 (owner)"
    assert runtime["approved_on"] == "2026-12-13"
    physical = next(item for item in register["items"] if item["id"] == "physical-windows-and-usb-acceptance")
    # Waived as a gate by the owner; never recorded as a result.
    assert physical["status"] == "not-run" and physical["evidence"].startswith("NOT RUN") and physical["waiver"]
    text = json.dumps(register)
    assert not re.search(r"SFE-MC-|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-", text), "no licence or machine identifiers"

    root, dist = write_commercial(tmp_path)
    (root / rp.REGISTER).write_text(register_text, encoding="utf-8")
    assert rp.compliance_gate(VERSION, dist, root, rehearsal=False)["publishable"]
    identity["status"] = "pending"
    (root / rp.REGISTER).write_text(json.dumps(register), encoding="utf-8")
    rehearsal = rp.compliance_gate(VERSION, dist, root, rehearsal=True)
    assert rehearsal["status"] == "PASS" and not rehearsal["publishable"]
    with pytest.raises(rp.ReleaseError, match="approval outstanding: licensor-legal-identity"):
        rp.compliance_gate(VERSION, dist, root, rehearsal=False)


@pytest.mark.parametrize("frozen,compiled,expected", [(False, False, False), (True, False, True), (False, True, True)])
def test_diagnostics_recognise_a_nuitka_compiled_build(monkeypatch, frozen, compiled, expected):
    from sentriface import diagnostics

    monkeypatch.setattr(diagnostics.sys, "frozen", frozen, raising=False)
    if compiled:
        monkeypatch.setitem(vars(diagnostics), "__compiled__", object())
    else:
        monkeypatch.delitem(vars(diagnostics), "__compiled__", raising=False)
    assert diagnostics._is_packaged() is expected


@pytest.mark.skipif(sys.platform != "win32", reason="Windows volume handling")
def test_safety_copy_destination_on_fat_family_volume(monkeypatch, tmp_path):
    """exFAT and FAT32 reject FileAttributeTagInfo; such drives must still be admitted."""
    import ctypes
    from contextlib import ExitStack

    from sentriface import recovery_volumes as rv

    real = ctypes.WinDLL("kernel32", use_last_error=True)

    class FatKernel:
        def __getattr__(self, name):
            return getattr(real, name)

        @staticmethod
        def GetFileInformationByHandleEx(*_):
            ctypes.set_last_error(87)
            return 0

    monkeypatch.setattr(rv.C, "WinDLL", lambda *a, **k: FatKernel())
    table = rv.volumes()
    volume = rv.volume_for(tmp_path, table)
    target = tmp_path / "SentriFace Backup"
    with ExitStack() as stack:
        missing = rv._hold_windows_directory(target, volume, stack, False, True)
        assert missing.writable()
    with ExitStack() as stack:
        rv._hold_windows_directory(target, volume, stack, True, False)
        assert target.is_dir()
    with ExitStack() as stack:
        assert rv._hold_windows_directory(target, volume, stack, False, True).writable()


def test_recovery_code_is_read_from_redirected_input(monkeypatch):
    """The windowed Windows build has no console to prompt on."""
    import io

    from sentriface import api_server

    monkeypatch.setattr(sys, "stdin", io.StringIO("ABCD-EFGH\r\nignored\n"))
    assert api_server._read_recovery_code() == "ABCD-EFGH"
    for missing in (io.StringIO(""), None):
        monkeypatch.setattr(sys, "stdin", missing)
        with pytest.raises(api_server.RecoveryError):
            api_server._read_recovery_code()


@pytest.mark.parametrize("command", ["preflight", "stage", "recover", "publish"])
def test_pending_approval_refuses_distribution_before_network(command, tmp_path, monkeypatch, capsys):
    register = rp.read_json(ROOT / rp.REGISTER)
    blocker = next(item for item in register["items"] if item["id"] == "commercial-eula-legal-approval")
    blocker["status"] = "pending"
    path = tmp_path / rp.REGISTER
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(register), encoding="utf-8")
    monkeypatch.setattr(rp, "ROOT", tmp_path)
    monkeypatch.setattr(rp, "configured_version", lambda: VERSION)
    monkeypatch.setattr(rp, "load_destinations", lambda: DESTINATIONS)
    monkeypatch.setattr(rp, "require_release_head", lambda *_: pytest.fail("approval must precede the first network check"))
    args = [command, "--commit", COMMIT, "--source-repository", rp.SOURCE_REPOSITORY]
    if command != "preflight":
        args += ["--commercial", "release-assets"]
    if command == "publish":
        args += ["--approved-manifest-sha256", "a" * 64, "--approved-flex-manifest-sha256", "b" * 64,
                 "--run-id", "99"]
    assert rp.main(args) == 1
    assert "Commercial approval outstanding: commercial-eula-legal-approval" in capsys.readouterr().err


def test_checkpoint_lookup_is_bound_to_the_same_run_and_rejects_ambiguity():
    artifact = {"id": 7, "name": "commercial-release-receipt-1", "digest": "sha256:" + "a" * 64, "expired": False}

    def fetch(command, *, timeout):
        assert command[-1] == f"repos/{rp.SOURCE_REPOSITORY}/actions/runs/99/artifacts"
        return json.dumps({"artifacts": [artifact]})

    assert rp.checkpoint_artifact("99", fetch=fetch) == "7"
    assert "commercial-release-receipt-${{ github.run_attempt }}" in (ROOT / ".github/workflows/release.yml").read_text()
    retry = dict(artifact, name="commercial-release-receipt-10", id=8)
    assert rp.checkpoint_artifact("99", fetch=lambda *args, **kwargs: json.dumps(
        {"artifacts": [retry, artifact, dict(artifact, name="commercial-release-receipt-9")]})) == "8"
    assert rp.checkpoint_artifact("99", fetch=lambda *args, **kwargs: json.dumps(
        {"artifacts": [dict(artifact, expired=True)]})) == ""
    with pytest.raises(rp.ReleaseError, match="Ambiguous"):
        rp.checkpoint_artifact("99", fetch=lambda *args, **kwargs: json.dumps({"artifacts": [artifact, artifact]}))


@pytest.mark.parametrize("overrides", [
    {}, {"path": ".github/workflows/other.yml"}, {"event": "pull_request"},
    {"head_branch": "main"}, {"head_sha": "b" * 40}, {"conclusion": "failure"},
    {"status": "in_progress", "conclusion": None},
    {"head_repository": {"full_name": "another-owner/sentri-face-edge"}},
])
def test_publication_checkpoint_requires_successful_exact_release_push(overrides):
    run = {"path": ".github/workflows/ci.yml", "event": "push", "head_branch": f"release-{VERSION}",
           "head_repository": {"full_name": rp.SOURCE_REPOSITORY}, "head_sha": COMMIT,
           "status": "completed", "conclusion": "success", **overrides}
    artifact = {"id": 7, "name": "commercial-release-receipt-1", "digest": f"sha256:{'a' * 64}", "expired": False}

    def fetch(command, *, timeout):
        endpoint = command[-1]
        if endpoint == f"repos/{rp.SOURCE_REPOSITORY}/actions/runs/99":
            return json.dumps(run)
        assert not overrides and endpoint == f"repos/{rp.SOURCE_REPOSITORY}/actions/runs/99/artifacts"
        return json.dumps({"artifacts": [artifact]})

    if overrides:
        with pytest.raises(rp.ReleaseError, match="successful formal CI on the exact release commit"):
            rp.publication_checkpoint("99", VERSION, COMMIT, fetch=fetch)
    else:
        assert rp.publication_checkpoint("99", VERSION, COMMIT, fetch=fetch) == "7"
        artifact["expired"] = True
        assert rp.publication_checkpoint("99", VERSION, COMMIT, fetch=fetch) == ""


def test_publication_requires_the_reviewed_manifest_digest(tmp_path):
    path = tmp_path / "release-manifest.json"
    path.write_bytes(b"reviewed manifest")
    approved = rp.sha256(path)
    rp.require_reviewed_manifest(tmp_path, approved)
    path.write_bytes(b"a different manifest")
    with pytest.raises(rp.ReleaseError, match="approved SHA-256"):
        rp.require_reviewed_manifest(tmp_path, approved)


def test_checkpoint_command_does_not_require_main_to_stay_at_qualification_head(tmp_path, monkeypatch, capsys):
    version_path = tmp_path / rp.VERSION_FILE
    version_path.parent.mkdir(parents=True)
    version_path.write_text(f"APP_VERSION = {VERSION!r}", encoding="utf-8")
    monkeypatch.setattr(rp, "ROOT", tmp_path)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)

    def advanced_main():
        raise rp.ReleaseError("The release branch was not created from the current main head")

    def require_head(repository, version, commit):
        assert (repository, version, commit) == (rp.SOURCE_REPOSITORY, VERSION, COMMIT)

    def successful_run(run_id, version, commit):
        assert (run_id, version, commit) == ("99", VERSION, COMMIT)
        return "7"

    monkeypatch.setattr(rp, "changed_from_main", advanced_main)
    monkeypatch.setattr(rp, "require_release_head", require_head)
    monkeypatch.setattr(rp, "publication_checkpoint", successful_run)
    args = ["publication-checkpoint", "--run-id", "99", "--commit", COMMIT, "--ref"]
    assert rp.main([*args, f"refs/heads/release-{VERSION}"]) == 0
    assert "artifact=7" in capsys.readouterr().out
    assert rp.main([*args, "refs/heads/main"]) == 1


def test_certifi_public_ca_bundle_can_be_shared_without_admitting_private_pem(tmp_path):
    (tmp_path / release_payload.APP).write_bytes(b"fixture app")
    bundle = tmp_path / release_payload.PUBLIC_CA_BUNDLE
    bundle.parent.mkdir()
    bundle.write_text("""# Inert fixture CA certificate
-----BEGIN CERTIFICATE-----
MIIBlDCCATugAwIBAgIUUurEVwRfWXo4yPMOUbqQWFI0S+8wCgYIKoZIzj0EAwIw
IDEeMBwGA1UEAwwVU2VudHJpRmFjZSBmaXh0dXJlIENBMB4XDTI2MTIxNDAyNTgw
N1oXDTI3MTIxNDAyNTgwN1owIDEeMBwGA1UEAwwVU2VudHJpRmFjZSBmaXh0dXJl
IENBMFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEE2bWXy2vWotWDbm/4dBhJ4wq
7QQilrKqARwfC+lSkNUtcuWg+zVU279fG9QAcq8mgDV/JA7DCOsVV1/Qr51h6KNT
MFEwHQYDVR0OBBYEFMwIyataKo1O91DcApCeU66w51JkMB8GA1UdIwQYMBaAFMwI
yataKo1O91DcApCeU66w51JkMA8GA1UdEwEB/wQFMAMBAf8wCgYIKoZIzj0EAwID
RwAwRAIgDoKaPT44FdLFjYqiWTqObVNawW9oZE1upcauGU/leFYCIHa9cN3O+3Vr
iWJaTPEByjyY9HObh+tZK8GM49ElwBV0
-----END CERTIFICATE-----
""", encoding="ascii")
    assert release_payload.snapshot(tmp_path)[release_payload.PUBLIC_CA_BUNDLE] == rp.sha256(bundle)

    with bundle.open("ab") as output:
        output.write(b"\n-----BEGIN PRIVATE KEY-----\nYQ==\n-----END PRIVATE KEY-----\n")
    with pytest.raises(ValueError, match="only public CA certificates"):
        release_payload.snapshot(tmp_path)

    bundle.unlink()
    (tmp_path / "elsewhere.pem").write_bytes(b"unapproved")
    with pytest.raises(ValueError, match="Invalid model-free payload path"):
        release_payload.snapshot(tmp_path)


def test_unsigned_pilot_cannot_overwrite_canonical_release(assets, tmp_path):
    github = FakeGitHub()
    stage_pair(github, assets, tmp_path)
    run(github, assets)
    github.store[ORIGIN][0]["prerelease"] = False
    snapshots = json.dumps(github.store, sort_keys=True)
    with pytest.raises(rp.ReleaseError, match="canonical release"):
        run(github, assets)
    assert json.dumps(github.store, sort_keys=True) == snapshots


def test_publish_api_always_sets_unsigned_pilot_metadata(monkeypatch):
    calls = []
    client = rp.GitHub({ORIGIN: "inert"})
    monkeypatch.setattr(client, "_call", lambda *args: calls.append(args))
    client.publish(ORIGIN, {"id": 1})
    assert len(calls) == 1
    assert calls[0][1] == "PATCH"
    assert json.loads(calls[0][3]) == {"draft": False, "prerelease": True, "make_latest": "false"}



def test_conflicting_source_tag_stops_before_drafts_or_probes(assets):
    github = FakeGitHub()
    github.tags[(SOURCE, "v" + VERSION)] = "e" * 40
    with pytest.raises(rp.ReleaseError, match="does not point to the qualified release commit"):
        run(github, assets)
    assert not github.write_probes
    assert not github.uploads
    assert not github.published_order


def test_source_tag_changed_after_staging_stops_before_publication(assets):
    github = FakeGitHub()

    def change_tag_when_staged():
        if all(github.store[d.repository] for d in DESTINATIONS):
            github.tags[(SOURCE, "v" + VERSION)] = "e" * 40

    with pytest.raises(rp.ReleaseError, match="does not point to the qualified release commit"):
        rp.publish_commercial(github, DESTINATIONS, VERSION, COMMIT, assets["commercial"],
                              source_repository=SOURCE, approved_flex_manifest_sha256="0" * 64,
                              require_current=change_tag_when_staged)
    assert not github.published_order


def test_source_tag_lookup_peels_annotation_and_rejects_noncommit(monkeypatch):
    github = rp.GitHub({SOURCE: "fixture"})
    tag = "v" + VERSION
    oid = "b" * 40
    target = {"type": "commit", "sha": COMMIT}

    def read(repository, method, url, **kwargs):
        if url.endswith("/ref/tags/" + tag):
            return {"ref": "refs/tags/" + tag, "object": {"type": "tag", "sha": oid}}
        assert url.endswith("/tags/" + oid)
        return {"sha": oid, "object": target}

    monkeypatch.setattr(github, "_call", read)
    assert github.tag_commit(SOURCE, tag) == COMMIT
    target["type"] = "blob"
    with pytest.raises(rp.ReleaseError, match="Could not resolve"):
        github.tag_commit(SOURCE, tag)


@pytest.mark.parametrize("value", ["flex", "owner-3.2.1", "engineering-provenance.json"])
def test_public_metadata_refuses_private_product_and_owner_links(tmp_path, value):
    root, dist = write_commercial(tmp_path)
    (dist / "dependency-inventory.json").write_text(json.dumps({"related": value}))
    with pytest.raises(rp.ReleaseError, match="private archive"):
        rp.assemble_commercial(VERSION, COMMIT, dist, root, tmp_path / "public")


def test_formal_assembly_requires_same_machine_recovery(tmp_path, monkeypatch):
    root, dist = write_commercial(tmp_path)
    original = fake_lifecycle

    def missing_recovery(installer, app):
        result = original(installer, app)
        result["scenarios"].remove("same-machine-safety-copy-and-kit")
        return result

    monkeypatch.setitem(globals(), "fake_lifecycle", missing_recovery)
    with pytest.raises(rp.ReleaseError, match="Formal Commercial qualification"):
        write_formal_commercial(root, dist, tmp_path / "commercial")


def test_actions_zip_and_release_asset_use_distinct_media_types(monkeypatch):
    import io

    seen = []

    def fetch(request, timeout):
        seen.append((request.full_url, request.get_header("Accept")))
        response = io.BytesIO(b"PK\x03\x04\xff")
        response.status = 200
        return response

    monkeypatch.setattr(rp.urllib.request, "urlopen", fetch)
    repo = rp.SOURCE_REPOSITORY
    client = rp.GitHub({repo: "test"})
    assert client.qualification_zip(123) == b"PK\x03\x04\xff"
    assert client.download(repo, {"id": 456}) == b"PK\x03\x04\xff"
    assert seen == [
        (f"https://api.github.com/repos/{repo}/actions/artifacts/123/zip", "application/vnd.github+json"),
        (f"https://api.github.com/repos/{repo}/releases/assets/456", "application/octet-stream"),
    ]
