"""Qualification of the formal release mechanism against an in-memory GitHub.

Nothing here contacts GitHub or publishes anything.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import urllib.error
from pathlib import Path

import re

import pytest

from scripts import release_pipeline as rp
from scripts import release_payload

ROOT = Path(__file__).resolve().parents[1]

VERSION = "3.1.4"
COMMIT = "a" * 40
SOURCE = "owner/source"
DESTINATIONS = [
    rp.Destination("source", SOURCE, False, "commercial"),
    rp.Destination("installers", "owner/installers", False, "commercial"),
    rp.Destination("research", rp.RESEARCH_REPOSITORY, True, "research"),
]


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


def fake_lifecycle(commercial, app, research=None):
    return {"contract": "sentriface.installer-lifecycle-rehearsal", "contract_version": 1,
            "commercial_installer_sha256": commercial, "research_installer_sha256": research,
            "application_sha256": app, "status": "PASS",
            "scenarios": sorted(rp.RESEARCH_SCENARIOS if research else rp.COMMERCIAL_SCENARIOS)}


def write_formal_commercial(root, dist, out, *, rehearsal=False):
    name = rp.commercial_assets(VERSION)[0]
    installer_digest = rp.sha256(dist / name)
    app = hashlib.sha256(b"fixture app").hexdigest()
    payload = dist / release_payload.PAYLOAD
    payload.write_bytes((json.dumps({release_payload.APP: app}, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    runtime = dist / "packaged-runtime.json"
    runtime.write_text('{"status": "PASS"}')
    inventory = dist / "dependency-inventory.json"
    provenance = dist / (name + ".provenance.json")
    provenance.write_text(json.dumps({
        "commit": COMMIT, "version": VERSION, "working_tree_clean": True, "target_architecture": "AMD64",
        "variant": "Commercial", "authenticode_signed": False, "models_bundled": False,
        "artifacts": [{"kind": "standalone-application", "sha256": app}],
        "evidence": {"dependency_inventory": {"sha256": rp.sha256(inventory)},
                     "packaged_runtime": {"sha256": rp.sha256(runtime)}},
    }))
    evidence = root / "qa-fixtures/installer-public"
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
    rp.assemble_commercial(VERSION, COMMIT, dist, root, out, formal=True, rehearsal=rehearsal)


@pytest.fixture
def assets(tmp_path):
    root, dist = write_commercial(tmp_path)
    commercial = tmp_path / "commercial"
    write_formal_commercial(root, dist, commercial)
    return {"commercial": commercial}


def run(github, assets, commit=COMMIT):
    return rp.publish_commercial(github, DESTINATIONS, VERSION, commit, assets["commercial"],
                                 source_repository=SOURCE)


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
    assert "workflow_call:" in release and "repository_dispatch" not in release
    assert "request-research" not in release and "PRIVATE_ACCEPTANCE" not in ci
    assert release.count("environment: release") == 2
    assert release.count("scope: commercial") == 1
    assert 'formal-commercial: "true"' in release
    assert "artifact-ids:" in release and "release_pipeline.py recover" in release
    publish_job = release.split("\n  publish:\n", 1)[1]
    assert "github.event_name == 'workflow_dispatch'" in publish_job
    assert "publication-checkpoint" in publish_job and "--approved-manifest-sha256" in publish_job
    assert "uses: ./.github/workflows/release.yml" in ci
    assert "needs: [packaging-scope, backend, frontend, lint-and-browser-smoke]" in ci
    assert "needs.packaging-scope.outputs.formal != 'true'" in ci


def test_private_research_workflow_is_isolated():
    text = (ROOT / "packaging/release/research-installers/.github/workflows/research-release.yml").read_text()
    assert "workflow_dispatch" in text and "repository_dispatch" not in text
    assert "upload-artifact" not in text and "actions/cache" not in text and "secrets." not in text
    assert "github.event.repository.private == true" in text and "github.triggering_actor" in text
    assert text.index("research-prepare") < text.index("uses: ./.github/actions/windows-acceptance")
    assert text.index("research-publish") > text.index("uses: ./.github/actions/windows-acceptance")
    assert "commercial-reference:" in text and "steps.plan.outputs.research == 'build'" in text
    register = rp.read_json(ROOT / "packaging/release/research-installers/research-model-permissions.json")
    assert {item["file"]: item["sha256"] for item in register["models"]} == rp.research_models(ROOT)
    assert all(item["status"] == "pending" for item in register["models"])


def test_destinations_are_two_public_commercial_and_one_private_research():
    destinations = rp.load_destinations(ROOT)
    assert sorted((d.edition, d.private) for d in destinations) == [
        ("commercial", False), ("commercial", False), ("research", True)]
    assert {d.repository for d in destinations} == {
        "suraj-singh12/sentri-face-edge", "suraj-singh12/sentriface-edge-installers",
        "suraj-singh12/sentriface-edge-research-installers"}


# ---- Commercial publication is independent of private rights and access

def test_publishes_identical_commercial_bytes_without_private_access(assets):
    github = FakeGitHub()
    github.repos.pop(rp.RESEARCH_REPOSITORY)
    github.store.pop(rp.RESEARCH_REPOSITORY)
    result = run(github, assets)
    assert result["status"] == "PUBLISHED"
    assert github.published_order == ["owner/installers", SOURCE]
    assert github.store[SOURCE][0]["target_commitish"] == COMMIT
    assert all(github.store[repo][0]["prerelease"] for repo in (SOURCE, "owner/installers"))
    for repository in (SOURCE, "owner/installers"):
        held = {asset["name"]: asset["digest"] for asset in github.store[repository][0]["assets"]}
        assert held == {name: "sha256:" + digest for name, digest in result["commercial_sha256"].items()}


def test_already_published_version_is_verified_and_untouched(assets):
    github = FakeGitHub()
    run(github, assets)
    before = json.dumps(github.store, sort_keys=True)
    probes, uploads, published = list(github.write_probes), list(github.uploads), list(github.published_order)
    assert run(github, assets)["status"] == "PUBLISHED"
    assert json.dumps(github.store, sort_keys=True) == before
    assert (probes, uploads, published) == (github.write_probes, github.uploads, github.published_order)


def test_same_version_from_another_revision_is_rejected(assets):
    github = FakeGitHub()
    run(github, assets)
    with pytest.raises(rp.ReleaseError, match="does not point to the qualified release commit"):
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
    (lambda g: g.repos["owner/installers"].update(private=True), "must be public"),
    (lambda g: g.repos["owner/installers"].update(archived=True), "archived"),
    (lambda g: g.write_denied.add("owner/installers"), "denied release write access"),
])
def test_destination_and_permission_validation(assets, change, match):
    github = FakeGitHub()
    change(github)
    with pytest.raises(rp.ReleaseError, match=match):
        run(github, assets)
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
    assert not [name for repository, name in github.uploads if repository != rp.RESEARCH_REPOSITORY]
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
        if repository == SOURCE:
            raise rp.ReleaseError("simulated outage")
        original(repository, release)

    github.publish = fail_second
    with pytest.raises(rp.ReleaseError, match="outage"):
        run(github, assets)
    assert github.published_order == ["owner/installers"]
    github.publish = original
    uploads = len(github.uploads)
    result = run(github, assets)
    assert result["initial_states"] == {"source": "draft", "installers": "published"}
    assert github.published_order == ["owner/installers", SOURCE]
    assert len(github.uploads) == uploads


def test_published_release_missing_an_asset_is_never_altered(assets):
    github = FakeGitHub()
    run(github, assets)
    github.store[SOURCE][0]["draft"] = True  # make the run resumable for the other destinations
    github.store["owner/installers"][0]["assets"].pop()
    with pytest.raises(rp.ReleaseError, match="cannot be altered"):
        run(github, assets)


# ---- research hand-off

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
    write_formal_commercial(root, dist, out)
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
    assert github.published_order == ["owner/installers"]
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
    assert not github.store[rp.RESEARCH_REPOSITORY]
    fresh = rebuilt(assets, tmp_path)
    result = run(github, fresh)
    assert result["commercial_sha256"][rp.commercial_assets(VERSION)[0]] == rp.sha256(
        fresh["commercial"] / rp.commercial_assets(VERSION)[0])
    assert rp.plan_commercial(FakeGitHub(), DESTINATIONS, VERSION, COMMIT) == "build"


def test_commercial_interruption_uses_same_run_checkpoint(assets):
    github = FakeGitHub()
    github.fail_upload = (SOURCE, rp.commercial_assets(VERSION)[3])
    with pytest.raises(rp.ReleaseError, match="interrupted"):
        run(github, assets)
    held = list(github.uploads)
    assert rp.plan_commercial(github, DESTINATIONS, VERSION, COMMIT, checkpoint=True) == "checkpoint"
    assert github.uploads == held and github.store[SOURCE]
    assert run(github, assets)["status"] == "PUBLISHED"
    assert len(github.uploads) == len(set(github.uploads))


@pytest.fixture
def private_candidate(assets, tmp_path):
    """Inert data for the state machine. No actual model, installer, or API call."""
    github = FakeGitHub()
    run(github, assets)
    reference = tmp_path / "reference"
    qualification = rp.published_commercial_reference(github, DESTINATIONS, VERSION, COMMIT, reference)
    dist, evidence, out = (tmp_path / name for name in ("fake-dist", "evidence", "research-out"))
    dist.mkdir()
    evidence.mkdir()
    installer = dist / rp.research_assets(VERSION)[0]
    installer.write_bytes(b"inert fixture")
    research = rp.sha256(installer)
    commercial = rp.sha256(reference / rp.commercial_assets(VERSION)[0])
    app = qualification["payload"][release_payload.APP]
    models = authorize(approved_register(tmp_path))
    lifecycle = evidence / "installer-lifecycle-rehearsal.json"
    lifecycle.write_text(json.dumps(fake_lifecycle(commercial, app, research)))
    (evidence / "installed-inspection-research.json").write_text(json.dumps({
        "status": "PASS", "installer_sha256": research, "application_sha256": app,
        "model_payload": [{"path": item["file"], "sha256": item["sha256"]} for item in models],
    }))
    (evidence / "packaging-acceptance.json").write_text(json.dumps({
        "checkout_sha": COMMIT, "scope": "dual", "actions_repository": rp.RESEARCH_REPOSITORY,
        "actions_run_id": "42", "actions_run_attempt": "1", "installer_lifecycle_sha256": rp.sha256(lifecycle),
        "installers": [{"variant": variant, "sha256": sha, "application_sha256": app,
                        "inspection_sha256": rp.sha256(evidence / "installed-inspection-research.json")}
                       for variant, sha in [("Commercial", commercial), ("Research", research)]],
    }))
    return github, reference, dist, evidence, out, models


def test_only_published_identical_commercial_bytes_can_supply_the_shared_app(assets, tmp_path):
    github = FakeGitHub()
    with pytest.raises(rp.ReleaseError, match="not published"):
        rp.published_commercial_reference(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "out")
    run(github, assets)
    github.store[SOURCE][0]["assets"][0]["digest"] = "sha256:" + "1" * 64
    with pytest.raises(rp.ReleaseError, match="copies disagree"):
        rp.published_commercial_reference(github, DESTINATIONS, VERSION, COMMIT, tmp_path / "out")


def test_private_resume_reuses_qualified_binary_when_checksum_upload_was_interrupted(private_candidate, tmp_path):
    github, reference, dist, evidence, out, models = private_candidate
    destination = DESTINATIONS[2]
    rp.research_draft(github, destination, VERSION, COMMIT, dist, evidence, out, models, reference)
    github.fail_upload = (destination.repository, rp.research_assets(VERSION)[1])
    with pytest.raises(rp.ReleaseError, match="simulated interrupted upload"):
        rp.publish_research(github, destination, VERSION, COMMIT, out, reference, models)
    assert destination.repository not in github.published_order
    checkpoint = tmp_path / "resume"
    assert rp.recover_research(github, destination, VERSION, COMMIT, reference, models, checkpoint)
    rp.publish_research(github, destination, VERSION, COMMIT, checkpoint, reference, models)
    assert github.published_order[-1] == destination.repository
    assert len(github.uploads) == len(set(github.uploads))
    assert rp.recover_research(github, destination, VERSION, COMMIT, reference, models, tmp_path / "complete")
    rp.publish_research(github, destination, VERSION, COMMIT, checkpoint, reference, models)
    assert github.published_order.count(destination.repository) == 1


@pytest.mark.parametrize("alter", [
    lambda report: report.update(model_payload=[]),
    lambda report: report["model_payload"][0].update(sha256="a" * 64),
    lambda report: report.update(installer_sha256="a" * 64),
])
def test_mock_model_or_different_installer_cannot_qualify(private_candidate, alter):
    github, reference, dist, evidence, out, models = private_candidate
    installed = evidence / "installed-inspection-research.json"
    report = rp.read_json(installed)
    alter(report)
    installed.write_text(json.dumps(report))
    with pytest.raises(rp.ReleaseError, match="Genuine private model-dependent acceptance"):
        rp.research_draft(github, DESTINATIONS[2], VERSION, COMMIT, dist, evidence, out, models, reference)
    assert not github.store[rp.RESEARCH_REPOSITORY]


def test_stale_branch_after_staging_stops_before_publication(assets):
    github = FakeGitHub()
    def reject_when_staged():
        if all(github.store[d.repository] for d in DESTINATIONS[:2]):
            raise rp.ReleaseError("stale source")
    with pytest.raises(rp.ReleaseError, match="stale source"):
        rp.publish_commercial(github, DESTINATIONS, VERSION, COMMIT, assets["commercial"],
                              source_repository=SOURCE, require_current=reject_when_staged)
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


@pytest.mark.parametrize("change", [
    {"GITHUB_ACTOR": "collaborator"},
    {"GITHUB_TRIGGERING_ACTOR": "collaborator"},
    {"GITHUB_REF": "refs/heads/other"},
    {"GITHUB_EVENT_NAME": "repository_dispatch"},
    {"GITHUB_REPOSITORY": SOURCE},
])
def test_private_workflow_requires_owner_dispatch_even_for_recovery(tmp_path, monkeypatch, change):
    event = tmp_path / "event.json"
    owner = rp.RESEARCH_REPOSITORY.split("/")[0]
    event.write_text(json.dumps({"repository": {"private": True, "full_name": rp.RESEARCH_REPOSITORY,
                                                "owner": {"login": owner}, "default_branch": "main"}}))
    values = dict(GITHUB_ACTOR=owner, GITHUB_TRIGGERING_ACTOR=owner, GITHUB_REF="refs/heads/main",
                  GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REPOSITORY=rp.RESEARCH_REPOSITORY,
                  GITHUB_EVENT_PATH=str(event))
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    rp.private_runtime(rp.RESEARCH_REPOSITORY)
    for key, value in change.items():
        monkeypatch.setenv(key, value)
    with pytest.raises(rp.ReleaseError, match="owner dispatch"):
        rp.private_runtime(rp.RESEARCH_REPOSITORY)


def test_checkpoint_lookup_is_bound_to_the_same_run_and_rejects_ambiguity():
    artifact = {"id": 7, "name": "commercial-release-assets", "digest": "sha256:" + "a" * 64, "expired": False}

    def fetch(command, *, timeout):
        assert command[-1] == f"repos/{rp.SOURCE_REPOSITORY}/actions/runs/99/artifacts"
        return json.dumps({"artifacts": [artifact]})

    assert rp.checkpoint_artifact("99", fetch=fetch) == "7"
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
    artifact = {"id": 7, "name": "commercial-release-assets", "digest": f"sha256:{'a' * 64}", "expired": False}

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


def test_unsigned_pilot_cannot_overwrite_canonical_release(assets):
    github = FakeGitHub()
    run(github, assets)
    github.store[SOURCE][0]["prerelease"] = False
    snapshots = json.dumps(github.store, sort_keys=True)
    with pytest.raises(rp.ReleaseError, match="canonical release"):
        run(github, assets)
    assert json.dumps(github.store, sort_keys=True) == snapshots


def test_publish_api_always_sets_unsigned_pilot_metadata(monkeypatch):
    calls = []
    client = rp.GitHub({SOURCE: "inert"})
    monkeypatch.setattr(client, "_call", lambda *args: calls.append(args))
    client.publish(SOURCE, {"id": 1})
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
        if all(github.store[d.repository] for d in DESTINATIONS[:2]):
            github.tags[(SOURCE, "v" + VERSION)] = "e" * 40

    with pytest.raises(rp.ReleaseError, match="does not point to the qualified release commit"):
        rp.publish_commercial(github, DESTINATIONS, VERSION, COMMIT, assets["commercial"],
                              source_repository=SOURCE, require_current=change_tag_when_staged)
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
