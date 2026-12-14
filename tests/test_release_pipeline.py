"""Qualification of the formal release mechanism against an in-memory GitHub.

Nothing here contacts GitHub or publishes anything.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import urllib.error
from pathlib import Path

import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("release_pipeline", ROOT / "scripts/release_pipeline.py")
rp = importlib.util.module_from_spec(spec)
sys.modules["release_pipeline"] = rp
spec.loader.exec_module(rp)

VERSION = "3.1.4"
COMMIT = "a" * 40
SOURCE = "owner/source"
DESTINATIONS = [
    rp.Destination("source", SOURCE, False, "commercial"),
    rp.Destination("installers", "owner/installers", False, "commercial"),
    rp.Destination("research", "owner/research", True, "research"),
]


class FakeGitHub:
    def __init__(self):
        self.repos = {
            d.repository: {"full_name": d.repository, "private": d.private, "default_branch": "main"}
            for d in DESTINATIONS
        }
        self.store: dict[str, list[dict]] = {d.repository: [] for d in DESTINATIONS}
        self.blobs: dict[int, bytes] = {}
        self.write_denied = set()
        self.write_probes = []
        self.dispatched: list[tuple] = []
        self.fail_upload: tuple[str, str] | None = None
        self.corrupt: tuple[str, str] | None = None
        self.published_order: list[str] = []
        self.uploads: list[tuple[str, str]] = []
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
        self._release(repository, release)["draft"] = False
        self.published_order.append(repository)

    def dispatch(self, repository, event, payload):
        self.dispatched.append((repository, event, payload))


def write_commercial(tmp_path: Path, commit: str = COMMIT, version: str = VERSION) -> tuple[Path, Path]:
    root = tmp_path / "root"
    dist = tmp_path / "dist"
    (root / "docs").mkdir(parents=True)
    dist.mkdir()
    for name in ("THIRD_PARTY_NOTICES.md", "EULA.txt", "LICENSE"):
        (root / name).write_text(name)
    installer = f"SentriFaceEdge-{version}-Commercial-x64.exe"
    (dist / installer).write_bytes(b"commercial installer")
    digest = hashlib.sha256(b"commercial installer").hexdigest()
    (dist / f"{installer}.sha256").write_text(f"{digest}  {installer}\n")
    (dist / f"{installer}.provenance.json").write_text(json.dumps(
        {"commit": commit, "version": version, "working_tree_clean": True, "authenticode_signed": False}))
    companion = f"SentriFaceEdge-{version}-LGPL-Corresponding-Source-Windows-x64.zip"
    (dist / companion).write_bytes(b"source")
    (dist / "compliance-manifest.json").write_text(json.dumps(
        {"lgpl_native_libraries": [{"relative_path": "cv2/x.dll", "sha256": "d1"}]}))
    (dist / "lgpl-corresponding-source-manifest.json").write_text(json.dumps({
        "version": version, "three_year_written_offer_assumed": False, "bundle_filename": companion,
        "bundle_sha256": hashlib.sha256(b"source").hexdigest(), "producer_recipes_included": True,
        "replacement_instructions_included": True,
        "source_archives": [{"matched_dlls": [{"sha256": "d1"}]}]}))
    (dist / "dependency-inventory.json").write_text("{}")
    (dist / "artifact-inspection-commercial.json").write_text(json.dumps({"status": "PASS"}))
    register = root / rp.REGISTER
    register.parent.mkdir(parents=True)
    register.write_text(json.dumps({"items": [
        {"id": "eula", "release_blocking": True, "status": "approved", "approved_by": "Owner", "approved_on": "2027-01-01"}]}))
    return root, dist


@pytest.fixture
def assets(tmp_path):
    root, dist = write_commercial(tmp_path)
    commercial = tmp_path / "commercial"
    rp.assemble_commercial(VERSION, COMMIT, dist, root, commercial)
    research = tmp_path / "research"
    research.mkdir()
    names = rp.research_assets(VERSION)
    (research / names[0]).write_bytes(b"research installer with models")
    digest = hashlib.sha256(b"research installer with models").hexdigest()
    (research / names[1]).write_text(f"{digest}  {names[0]}\n")
    (research / names[2]).write_text(json.dumps(
        {"status": "PASS", "commit": COMMIT, "version": VERSION, "installer_sha256": digest,
         "installer_size_bytes": len(b"research installer with models"), "model_permissions": "APPROVED"}))
    return {"commercial": commercial, "research": research}


def private_workflow(github, assets):
    """What the private repository does on its own: stage its qualified Research draft."""
    rp.stage(github, DESTINATIONS[2], VERSION, COMMIT, assets["research"], rp.research_assets(VERSION),
             source_repository=SOURCE)


def run(github, assets, commit=COMMIT, research=True):
    if research and not github.store["owner/research"]:
        private_workflow(github, assets)
    return rp.publish_all(github, DESTINATIONS, VERSION, commit, assets["commercial"], source_repository=SOURCE)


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
    text = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert '- "release-[0-9]+.[0-9]+.[0-9]+"' in text
    assert "pull_request_target" not in text and "workflow_run" not in text
    head, publish = text.split("\n  publish:\n")
    # Only the two environment-protected jobs see the cross-repository credential.
    assert head.count("secrets.RELEASE_PUBLISH_TOKEN") == 1 and publish.count("secrets.RELEASE_PUBLISH_TOKEN") == 3
    assert text.count("environment: release") == 2
    assert text.count("github.event_name == 'push' && needs.validate.outputs.publish == 'true'") == 2
    # A rerun reuses the qualified assets: the build is skipped and the originals recovered.
    assert "needs.preflight.outputs.commercial == 'build'" in head
    assert "needs.commercial.result == 'skipped' && needs.preflight.outputs.commercial == 'recover'" in publish
    assert "release_pipeline.py recover " in publish
    # No Research file reaches this repository's runner.
    assert "--research" not in text and "research-assets" not in text
    assert head.count("contents: write") == 1 and "persist-credentials: false" in publish
    assert "group: ${{ github.event_name == 'push' && 'release-publication'" in text
    commercial = head.split("\n  commercial:\n")[1]
    assert "scope: commercial" in commercial and "secrets." not in commercial and "esearch" not in commercial
    assert "contents: write" not in commercial
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "RELEASE_PUBLISH_TOKEN" not in ci and "contents: write" not in ci
    assert "pull_request:" not in text
    assert "release_pipeline.py assemble" in ci and "release_pipeline.py publish" not in ci


def test_private_research_workflow_is_isolated():
    text = (ROOT / "packaging/release/research-installers/.github/workflows/research-release.yml").read_text(encoding="utf-8")
    assert "repository_dispatch" in text and "upload-artifact" not in text and "actions/cache" not in text
    assert "if: github.event.repository.private == true" in text and 'retain-research: "true"' in text
    # Revision, version and model permissions are settled before the build fetches any model.
    assert text.index("research-authorize") < text.index("uses: ./.github/actions/windows-acceptance")
    assert "RELEASE_PUBLISH_TOKEN" not in text and "secrets." not in text
    register = json.loads((ROOT / "packaging/release/research-installers/research-model-permissions.json").read_text())
    assert {item["file"]: item["sha256"] for item in register["models"]} == rp.research_models(ROOT)
    assert all(item["status"] == "pending" for item in register["models"]), "no approval is recorded without evidence"
    action = (ROOT / ".github/actions/windows-acceptance/action.yml").read_text(encoding="utf-8")
    assert "if: always() && (inputs.retain-research != 'true' || github.event.repository.private != true)" in action
    for name in ("ci.yml", "release.yml", "release-candidates.yml", "pr-release-validation.yml"):
        assert "retain-research" not in (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")


def test_destinations_are_two_public_commercial_and_one_private_research():
    destinations = rp.load_destinations(ROOT)
    assert sorted((d.edition, d.private) for d in destinations) == [
        ("commercial", False), ("commercial", False), ("research", True)]
    assert {d.repository for d in destinations} == {
        "suraj-singh12/sentri-face-edge", "suraj-singh12/sentriface-edge-installers",
        "suraj-singh12/sentriface-edge-research-installers"}


# ---- successful dual-edition publication

def test_publishes_identical_commercial_bytes_and_keeps_research_private(assets):
    github = FakeGitHub()
    private_workflow(github, assets)
    github.downloads.clear()
    result = run(github, assets)
    assert result["status"] == "PUBLISHED"
    assert github.published_order == ["owner/research", "owner/installers", SOURCE]
    commercial = {}
    for repository in (SOURCE, "owner/installers"):
        release = github.store[repository][0]
        assert sorted(a["name"] for a in release["assets"]) == sorted(rp.commercial_assets(VERSION))
        assert not any("research" in a["name"].lower() for a in release["assets"])
        commercial[repository] = {a["name"]: hashlib.sha256(github.blobs[a["id"]]).hexdigest() for a in release["assets"]}
    assert commercial[SOURCE] == commercial["owner/installers"]
    assert github.store[SOURCE][0]["target_commitish"] == COMMIT
    assert sorted(a["name"] for a in github.store["owner/research"][0]["assets"]) == sorted(rp.research_assets(VERSION))
    assert all(repository == "owner/research" for repository, name in github.uploads if "Research" in name)
    # The orchestrator read the private manifest and nothing else from the private repository.
    assert {name for repository, name in github.downloads if repository == "owner/research"} \
        == {"research-release-manifest.json"}


# ---- rejection paths

def test_already_published_version_is_rejected_and_untouched(assets):
    github = FakeGitHub()
    run(github, assets)
    before = json.dumps(github.store, sort_keys=True)
    probes = list(github.write_probes)
    with pytest.raises(rp.ReleaseError, match="already published"):
        run(github, assets)
    assert json.dumps(github.store, sort_keys=True) == before
    assert github.write_probes == probes


def test_same_version_from_another_revision_is_rejected(assets):
    github = FakeGitHub()
    run(github, assets)
    with pytest.raises(rp.ReleaseError, match="different revision"):
        run(github, assets, commit="b" * 40)


def test_foreign_release_with_same_tag_is_rejected(assets):
    github = FakeGitHub()
    github.create_draft("owner/installers", f"v{VERSION}", "manual", "hand made", None)
    with pytest.raises(rp.ReleaseError, match="different revision or process"):
        run(github, assets)
    assert github.published_order == []


@pytest.mark.parametrize("change,match", [
    (lambda g: g.repos.pop("owner/installers"), "does not exist"),
    (lambda g: g.repos["owner/installers"].update(full_name="owner/other"), "identity does not match"),
    (lambda g: g.repos["owner/research"].update(private=False), "must be private"),
    (lambda g: g.repos["owner/installers"].update(private=True), "must be public"),
    (lambda g: g.repos["owner/installers"].update(archived=True), "archived"),
    (lambda g: g.write_denied.add("owner/installers"), "denied release write access"),
])
def test_destination_and_permission_validation(assets, change, match):
    github = FakeGitHub()
    change(github)
    with pytest.raises(rp.ReleaseError, match=match):
        run(github, assets, research=False)
    assert all(not releases for releases in github.store.values())


def test_preflight_uses_actual_write_permission_without_push_metadata():
    github = FakeGitHub()
    github.repos[SOURCE]["permissions"] = {"push": False}
    assert rp.preflight(github, DESTINATIONS, VERSION, COMMIT) == {
        "source": "absent", "installers": "absent", "research": "absent",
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
        assert url.startswith(f"https://api.github.com/repos/{SOURCE}/")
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
    client = rp.GitHub({SOURCE: "source-token"})
    if match:
        with pytest.raises(rp.ReleaseError, match=match):
            client.verify_release_write(SOURCE, "default/branch")
        if failure in ("empty-repository", "write-denied", "wrong-draft", "draft-changed"):
            assert "DELETE" not in requests
    else:
        client.verify_release_write(SOURCE, "default/branch")
        assert requests == ["GET", "POST", "GET", "DELETE", "GET", "GET"]


def test_research_file_in_commercial_assets_blocks_everything(assets):
    (assets["commercial"] / f"SentriFaceEdge-{VERSION}-Research-x64.exe").write_bytes(b"x")
    github = FakeGitHub()
    with pytest.raises(rp.ReleaseError, match="allowlist"):
        run(github, assets)
    assert not [name for repository, name in github.uploads if repository != "owner/research"]
    assert github.published_order == []


def test_missing_research_edition_blocks_commercial_publication(assets):
    github = FakeGitHub()
    with pytest.raises(rp.ReleaseError, match="not staged in the private repository"):
        run(github, assets, research=False)
    assert github.published_order == [] and github.uploads == []


@pytest.mark.parametrize("change", [
    {"status": "FAIL"}, {"commit": "c" * 40}, {"version": "9.9.9"}, {"model_permissions": "PENDING"},
    {"installer_sha256": "0" * 64}, {"installer_size_bytes": 1},
])
def test_unqualified_or_mismatched_research_manifest_blocks_everything(assets, change):
    manifest = assets["research"] / "research-release-manifest.json"
    manifest.write_text(json.dumps({**json.loads(manifest.read_text()), **change}))
    github = FakeGitHub()
    with pytest.raises(rp.ReleaseError, match="does not match this release"):
        run(github, assets)
    assert github.published_order == []
    assert not github.store[SOURCE] and not github.store["owner/installers"]


def test_corrupted_upload_is_detected_before_anything_is_public(assets):
    github = FakeGitHub()
    github.corrupt = ("owner/installers", rp.commercial_assets(VERSION)[0])
    with pytest.raises(rp.ReleaseError, match="differs from the qualified artifact"):
        run(github, assets)
    assert github.published_order == []


# ---- recovery

def test_interrupted_upload_resumes_without_republishing(assets):
    github = FakeGitHub()
    github.fail_upload = ("owner/installers", rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        run(github, assets)
    assert github.published_order == []
    first = list(github.uploads)
    assert run(github, assets)["status"] == "PUBLISHED"
    assert len(github.uploads) == len(set(github.uploads))  # nothing uploaded twice
    assert set(first) < set(github.uploads)


def test_partial_publication_completes_on_rerun(assets):
    github = FakeGitHub()
    original = github.publish

    def fail_second(repository, release):
        if repository == "owner/installers":
            raise rp.ReleaseError("simulated outage")
        original(repository, release)

    github.publish = fail_second
    with pytest.raises(rp.ReleaseError, match="outage"):
        run(github, assets)
    assert github.published_order == ["owner/research"]
    github.publish = original
    uploads = len(github.uploads)
    result = run(github, assets)
    assert result["initial_states"] == {"source": "draft", "installers": "draft", "research": "published"}
    assert github.published_order == ["owner/research", "owner/installers", SOURCE]
    assert len(github.uploads) == uploads


def test_published_release_missing_an_asset_is_never_altered(assets):
    github = FakeGitHub()
    run(github, assets)
    github.store[SOURCE][0]["draft"] = True  # make the run resumable for the other destinations
    github.store["owner/installers"][0]["assets"].pop()
    with pytest.raises(rp.ReleaseError, match="cannot be altered"):
        run(github, assets)


# ---- research hand-off

def test_research_request_waits_for_matching_private_draft(assets):
    github = FakeGitHub()
    research = DESTINATIONS[2]
    with pytest.raises(rp.ReleaseError, match="not produced in time"):
        rp.wait_for_research(github, research, VERSION, COMMIT, timeout=0, sleep=lambda _: None)
    private_workflow(github, assets)
    github.downloads.clear()
    manifest = rp.wait_for_research(github, research, VERSION, COMMIT, timeout=0, sleep=lambda _: None)
    assert manifest["status"] == "PASS" and manifest["model_permissions"] == "APPROVED"
    assert github.downloads == [("owner/research", "research-release-manifest.json")]  # never the installer
    with pytest.raises(rp.ReleaseError, match="different revision"):
        rp.wait_for_research(github, research, VERSION, "c" * 40, timeout=0, sleep=lambda _: None)


def approved_register(tmp_path, **change):
    models = [{"file": name, "sha256": digest, "status": "approved", "approved_by": "Owner",
               "approved_on": "2027-01-01", "evidence": "private register entry 1",
               "permitted_uses": [rp.RESEARCH_USE], **change} for name, digest in rp.research_models(ROOT).items()]
    path = tmp_path / "permissions.json"
    path.write_text(json.dumps({"models": models}))
    return path


def authorize(register, commit=COMMIT, requested=None, head=COMMIT, checkout=COMMIT):
    version = rp.configured_version(ROOT)
    return rp.research_authorize(version, commit, requested or version, SOURCE, register, ROOT,
                                 branch_head=lambda repository, branch: head if (repository, branch) == (
                                     SOURCE, f"release-{version}") else "", checkout_head=checkout)


def test_private_build_is_authorized_only_for_the_release_head_with_recorded_model_permissions(tmp_path):
    register = approved_register(tmp_path)
    assert [item["file"] for item in authorize(register)] == sorted(rp.research_models(ROOT))
    with pytest.raises(rp.ReleaseError, match="does not match the checked-out version"):
        authorize(register, requested="9.9.9")
    with pytest.raises(rp.ReleaseError, match="full commit"):
        authorize(register, commit="abc")
    with pytest.raises(rp.ReleaseError, match="not the requested revision"):
        authorize(register, checkout="b" * 40)
    with pytest.raises(rp.ReleaseError, match="not the head of release-"):
        authorize(register, head="b" * 40)
    with pytest.raises(rp.ReleaseError, match="missing or unreadable"):
        authorize(tmp_path / "absent.json")
    for change in ({"status": "pending"}, {"sha256": "0" * 64}, {"evidence": " "}, {"approved_by": ""},
                   {"permitted_uses": ["public-distribution"]}):
        with pytest.raises(rp.ReleaseError, match="No recorded owner permission"):
            authorize(approved_register(tmp_path, **change))
    shipped = ROOT / "packaging/release/research-installers/research-model-permissions.json"
    with pytest.raises(rp.ReleaseError, match="No recorded owner permission"):
        authorize(shipped)


def rebuilt(assets, tmp_path):
    """A later unsigned rebuild of the same revision: same names, different installer bytes."""
    root, dist = write_commercial(tmp_path / "again")
    (dist / rp.commercial_assets(VERSION)[0]).write_bytes(b"commercial installer, rebuilt")
    digest = hashlib.sha256(b"commercial installer, rebuilt").hexdigest()
    (dist / rp.commercial_assets(VERSION)[1]).write_text(f"{digest}  x\n")
    out = tmp_path / "rebuilt"
    rp.assemble_commercial(VERSION, COMMIT, dist, root, out)
    return {**assets, "commercial": out}


def test_rerun_recovers_the_original_qualified_assets_instead_of_a_rebuild(assets, tmp_path):
    github = FakeGitHub()
    github.fail_upload = ("owner/installers", rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        run(github, assets)  # source holds the full set; installers holds part of it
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
    for repository in (SOURCE, "owner/installers"):
        held = {a["name"]: hashlib.sha256(github.blobs[a["id"]]).hexdigest() for a in github.store[repository][0]["assets"]}
        assert held == original
    assert len(github.uploads) == len(set(github.uploads))


def test_partially_published_release_is_completed_from_the_published_copy(assets, tmp_path):
    github = FakeGitHub()
    original_publish = github.publish
    github.publish = lambda repository, release: (_ for _ in ()).throw(rp.ReleaseError("simulated outage")) \
        if repository == SOURCE else original_publish(repository, release)
    with pytest.raises(rp.ReleaseError, match="outage"):
        run(github, assets)
    assert github.published_order == ["owner/research", "owner/installers"]
    github.publish = original_publish
    before = json.dumps(github.store["owner/installers"], sort_keys=True)
    assert rp.plan_commercial(github, DESTINATIONS, VERSION, COMMIT) == "recover"
    recovered = tmp_path / "recovered"
    rp.recover_commercial(github, DESTINATIONS, VERSION, COMMIT, recovered)
    uploads = len(github.uploads)
    assert run(github, {**assets, "commercial": recovered})["status"] == "PUBLISHED"
    assert len(github.uploads) == uploads and github.published_order[-1] == SOURCE
    assert json.dumps(github.store["owner/installers"], sort_keys=True) == before  # published assets untouched


def test_recovery_refuses_assets_that_do_not_match_their_manifest(assets, tmp_path):
    github = FakeGitHub()
    github.corrupt = (SOURCE, rp.commercial_assets(VERSION)[0])
    with pytest.raises(rp.ReleaseError):
        run(github, assets)
    with pytest.raises(rp.ReleaseError, match="do not match their qualified release manifest"):
        rp.recover_commercial(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "recovered")


def test_run_that_stopped_before_a_full_set_was_uploaded_starts_again_from_one_build(assets, tmp_path):
    github = FakeGitHub()
    github.fail_upload = (SOURCE, rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        run(github, assets)
    assert github.store[SOURCE] and github.store[SOURCE][0]["draft"]
    assert rp.plan_commercial(github, DESTINATIONS, VERSION, COMMIT) == "build"
    assert not github.store[SOURCE] and not github.store["owner/installers"]  # only the unpublished drafts went
    assert github.store["owner/research"], "the private Research draft is kept"
    fresh = rebuilt(assets, tmp_path)
    result = run(github, fresh)
    assert result["commercial_sha256"][rp.commercial_assets(VERSION)[0]] == rp.sha256(
        fresh["commercial"] / rp.commercial_assets(VERSION)[0])
    assert rp.plan_commercial(FakeGitHub(), DESTINATIONS, VERSION, COMMIT) == "build"


def test_research_installer_without_a_github_digest_is_not_published(assets):
    github = FakeGitHub()
    private_workflow(github, assets)
    for asset in github.store["owner/research"][0]["assets"]:
        asset.pop("digest")
    with pytest.raises(rp.ReleaseError, match="does not match this release"):
        run(github, assets)
    assert github.published_order == []


def test_private_manifest_is_staged_only_after_the_installer_is_verified(tmp_path):
    dist, evidence = tmp_path / "dist", tmp_path / "evidence"
    dist.mkdir(), evidence.mkdir()
    (dist / rp.research_assets(VERSION)[0]).write_bytes(b"research installer")
    (evidence / "packaging-acceptance.json").write_text(json.dumps(
        {"checkout_sha": COMMIT, "scope": "dual", "installers": [1, 2]}))
    (evidence / "installer-lifecycle-rehearsal.json").write_text(json.dumps({"status": "PASS"}))
    github = FakeGitHub()
    github.corrupt = ("owner/research", rp.research_assets(VERSION)[0])
    with pytest.raises(rp.ReleaseError, match="differs from the qualified artifact"):
        rp.research_draft(github, "owner/research", VERSION, COMMIT, dist, evidence, tmp_path / "o", [])
    assert "research-release-manifest.json" not in {a["name"] for a in github.store["owner/research"][0]["assets"]}
    assert rp.verify_research_release(github, DESTINATIONS[2], VERSION, COMMIT) is None
    clean = FakeGitHub()
    rp.research_draft(clean, "owner/research", VERSION, COMMIT, dist, evidence, tmp_path / "o2", [])
    assert rp.verify_research_release(clean, DESTINATIONS[2], VERSION, COMMIT)["status"] == "PASS"
    # A rerun whose rebuild differs keeps the draft that was already qualified.
    original = rp.verify_research_release(clean, DESTINATIONS[2], VERSION, COMMIT)
    (dist / rp.research_assets(VERSION)[0]).write_bytes(b"rebuilt, different bytes")
    assert rp.research_draft(clean, "owner/research", VERSION, COMMIT, dist, evidence, tmp_path / "o3", []) == original
    assert rp.verify_research_release(clean, DESTINATIONS[2], VERSION, COMMIT) == original
    # A draft from another revision is refused untouched.
    before = [a["name"] for a in clean.store["owner/research"][0]["assets"]]
    acceptance = evidence / "packaging-acceptance.json"
    acceptance.write_text(acceptance.read_text().replace(COMMIT, "b" * 40))
    with pytest.raises(rp.ReleaseError, match="different revision"):
        rp.research_draft(clean, "owner/research", VERSION, "b" * 40, dist, evidence, tmp_path / "o4", [])
    assert [a["name"] for a in clean.store["owner/research"][0]["assets"]] == before
    acceptance.write_text(acceptance.read_text().replace("b" * 40, COMMIT))
    # An interrupted attempt that never produced a manifest is replaced by this run's build.
    clean.store["owner/research"][0]["assets"] = [
        a for a in clean.store["owner/research"][0]["assets"] if a["name"] != "research-release-manifest.json"]
    clean.store["owner/research"][0]["assets"].append({"id": 999, "name": "owner-note.txt", "state": "uploaded"})
    with pytest.raises(rp.ReleaseError, match="outside the allowlist"):
        rp.research_draft(clean, "owner/research", VERSION, COMMIT, dist, evidence, tmp_path / "o5", [])
    assert "owner-note.txt" in {a["name"] for a in clean.store["owner/research"][0]["assets"]}
    clean.store["owner/research"][0]["assets"] = [
        a for a in clean.store["owner/research"][0]["assets"] if a["name"] != "owner-note.txt"]
    rp.research_draft(clean, "owner/research", VERSION, COMMIT, dist, evidence, tmp_path / "o5", [])
    assert rp.verify_research_release(clean, DESTINATIONS[2], VERSION, COMMIT)["installer_sha256"] != original["installer_sha256"]


def test_research_draft_refuses_public_repository(tmp_path):
    github = FakeGitHub()
    github.repos["owner/public"] = {"private": False, "permissions": {"push": True}}
    with pytest.raises(rp.ReleaseError, match="private repository"):
        rp.research_draft(github, "owner/public", VERSION, COMMIT, tmp_path, tmp_path, tmp_path / "o", [])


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
    (dist / f"SentriFaceEdge-{VERSION}-Commercial-x64.exe").write_bytes(b"other")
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


def test_approval_register_names_the_release_blocking_decisions(tmp_path):
    register_text = (ROOT / rp.REGISTER).read_text(encoding="utf-8")
    register = json.loads(register_text)
    blocking = {item["id"]: item for item in register["items"] if item["release_blocking"]}
    assert set(blocking) == {"commercial-eula-legal-approval", "licensor-legal-identity",
                             "microsoft-vc-runtime-redistribution"}
    assert {key for key, item in blocking.items() if item["status"] == "pending"} == {
        "licensor-legal-identity",
    }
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
