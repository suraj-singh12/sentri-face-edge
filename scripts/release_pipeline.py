"""Formal release pipeline: version authority, compliance gate, staged publication.

One configured version (``src/sentriface/_version.py``) drives every release
name. A push to ``release-<version>`` builds the Commercial edition once in this
repository and the Research edition inside the private Research repository, then
publishes in two phases:

1. *stage*: create a draft release in every destination, upload the allowlisted
   assets, download them again and compare SHA-256;
2. *publish*: only when every destination is staged and verified, make the drafts
   public, private Research destination first.

Research installers and models never enter this repository's workflow: the
orchestrator reads the private release's manifest and asset metadata, nothing else.

Every decision fails closed. A rerun resumes a release that carries this
revision's marker from the originally qualified assets already held by the
destinations, never from a rebuild; anything else is rejected, and a version that
is published everywhere is never rebuilt or replaced.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import runpy
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = "src/sentriface/_version.py"
VERSION_RE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
RELEASE_REF_RE = re.compile(r"refs/heads/release-(" + VERSION_RE.pattern + r")")
# A release branch is main plus the version configuration and nothing else.
RELEASE_BRANCH_PATHS = (VERSION_FILE,)
MARKER_RE = re.compile(r"<!-- sentriface-release (\{.*?\}) -->")
FORBIDDEN_PUBLIC = re.compile(r"research|\.onnx$|\.pem$|\.key$|\.pfx$|\.sfe3$|model", re.IGNORECASE)
REGISTER = "packaging/compliance/approval-register.json"
DESTINATIONS = "packaging/release/destinations.json"
RESEARCH_MODELS = "scripts/acquire_research_models.py"
RESEARCH_USE = "owner-internal-research-qualification"


class ReleaseError(RuntimeError):
    """A release gate failed. The pipeline stops; nothing further is published."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------- version authority

def configured_version(root: Path = ROOT) -> str:
    version = runpy.run_path(str(root / VERSION_FILE)).get("APP_VERSION")
    if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
        raise ReleaseError(f"{VERSION_FILE} must define APP_VERSION as MAJOR.MINOR.PATCH")
    return version


def release_version(ref: str) -> str:
    match = RELEASE_REF_RE.fullmatch(ref)
    if not match:
        raise ReleaseError(f"{ref!r} is not a release branch (expected refs/heads/release-MAJOR.MINOR.PATCH)")
    return match.group(1)


def validate_release_ref(ref: str, root: Path = ROOT, changed_from_main: Iterable[str] | None = None) -> str:
    """Return the release version, or raise when branch, version or branch content disagree."""
    branch_version = release_version(ref)
    version = configured_version(root)
    if version != branch_version:
        raise ReleaseError(
            f"Branch release-{branch_version} does not match configured version {version} in {VERSION_FILE}"
        )
    if changed_from_main is not None:
        extra = sorted(set(changed_from_main) - set(RELEASE_BRANCH_PATHS))
        if extra:
            raise ReleaseError(
                "A release branch may differ from main only by the version configuration; also changed: "
                + ", ".join(extra[:10])
            )
    return version


def changed_from_main(root: Path = ROOT, main: str = "origin/main") -> list[str]:
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, check=True).stdout.strip()

    try:
        base = git("merge-base", main, "HEAD")
        if base != git("rev-parse", main):
            raise ReleaseError("The release branch was not created from the current main head")
        return [line for line in git("diff", "--name-only", base, "HEAD").splitlines() if line]
    except subprocess.CalledProcessError as exc:
        raise ReleaseError(f"Could not compare the release branch with {main}: {exc.stderr.strip()}") from exc


# ---------------------------------------------------------------- asset allowlists

def commercial_assets(version: str) -> list[str]:
    installer = f"SentriFaceEdge-{version}-Commercial-x64.exe"
    return [
        installer,
        f"{installer}.sha256",
        f"{installer}.provenance.json",
        f"SentriFaceEdge-{version}-LGPL-Corresponding-Source-Windows-x64.zip",
        "lgpl-corresponding-source-manifest.json",
        "compliance-manifest.json",
        "dependency-inventory.json",
        "THIRD_PARTY_NOTICES.md",
        "EULA.txt",
        "RELEASE-NOTES.md",
        "SHA256SUMS.txt",
        "release-manifest.json",
    ]


def research_assets(version: str) -> list[str]:
    installer = f"SentriFaceEdge-{version}-Research-x64.exe"
    return [installer, f"{installer}.sha256", "research-release-manifest.json"]


def assemble_commercial(version: str, commit: str, dist: Path, root: Path, out: Path) -> dict[str, Any]:
    """Collect exactly the allowlisted Commercial assets and write their manifest."""
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ReleaseError(f"{out} must be empty")
    names = commercial_assets(version)
    sources = {name: dist / name for name in names}
    sources["THIRD_PARTY_NOTICES.md"] = root / "THIRD_PARTY_NOTICES.md"
    sources["EULA.txt"] = root / "EULA.txt"
    generated = {"RELEASE-NOTES.md", "SHA256SUMS.txt", "release-manifest.json"}
    for name in names:
        if name in generated:
            continue
        if FORBIDDEN_PUBLIC.search(name) or not sources[name].is_file():
            raise ReleaseError(f"Commercial asset missing or not permitted: {name}")
        (out / name).write_bytes(sources[name].read_bytes())
    installer = out / names[0]
    recorded = (out / names[1]).read_text(encoding="utf-8-sig").split()[0].lower()
    if recorded != sha256(installer):
        raise ReleaseError("Commercial installer does not match its recorded SHA-256")
    provenance = json.loads((out / names[2]).read_text(encoding="utf-8-sig"))
    if provenance.get("commit") != commit or provenance.get("version") != version:
        raise ReleaseError("Commercial installer provenance does not match the release revision and version")
    if provenance.get("working_tree_clean") is not True:
        raise ReleaseError("Commercial installer was not built from a clean checkout")
    notes = root / "docs" / "releases" / f"{version}.md"
    (out / "RELEASE-NOTES.md").write_text(
        notes.read_text(encoding="utf-8") if notes.is_file() else default_release_notes(version, commit),
        encoding="utf-8",
    )
    hashed = [name for name in names if name not in {"SHA256SUMS.txt", "release-manifest.json"}]
    (out / "SHA256SUMS.txt").write_text(
        "".join(f"{sha256(out / name)}  {name}\n" for name in hashed), encoding="utf-8", newline="\n"
    )
    manifest = {
        "contract": "sentriface.release-manifest",
        "contract_version": 1,
        "edition": "commercial",
        "version": version,
        "tag": f"v{version}",
        "commit": commit,
        "authenticode_signed": bool(provenance.get("authenticode_signed")),
        "assets": [
            {"name": name, "size_bytes": (out / name).stat().st_size, "sha256": sha256(out / name)}
            for name in [*hashed, "SHA256SUMS.txt"]
        ],
    }
    (out / "release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    verify_asset_directory(out, names, public=True)
    return manifest


def default_release_notes(version: str, commit: str) -> str:
    return (
        f"# SentriFace Edge {version}\n\n"
        "Commercial edition for Windows x64. The installer contains no face-recognition model files; "
        "models are supplied by the customer during setup.\n\n"
        "- Verify the installer against `SHA256SUMS.txt` before installing.\n"
        "- The LGPL corresponding-source archive in this release accompanies the installer.\n"
        "- Licence terms: `EULA.txt`. Third-party notices: `THIRD_PARTY_NOTICES.md`.\n\n"
        f"Source revision: `{commit}`\n"
    )


def verify_asset_directory(directory: Path, allowed: list[str], *, public: bool) -> dict[str, str]:
    present = sorted(item.name for item in directory.iterdir())
    if present != sorted(allowed):
        raise ReleaseError(
            f"Asset set differs from the allowlist: unexpected {sorted(set(present) - set(allowed))}, "
            f"missing {sorted(set(allowed) - set(present))}"
        )
    if public:
        blocked = [name for name in present if FORBIDDEN_PUBLIC.search(name)]
        if blocked:
            raise ReleaseError(f"Assets not permitted in a public destination: {blocked}")
    return {name: sha256(directory / name) for name in present}


# ---------------------------------------------------------------- compliance gate

def compliance_gate(version: str, dist: Path, root: Path, *, rehearsal: bool) -> dict[str, Any]:
    """Mandatory distribution-compliance checks for the Commercial edition."""
    failures: list[str] = []
    warnings: list[str] = []

    def load(path: Path) -> dict[str, Any]:
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            failures.append(f"{path.name} is missing or unreadable")
            return {}

    compliance = load(dist / "compliance-manifest.json")
    lgpl = load(dist / "lgpl-corresponding-source-manifest.json")
    inspection = load(dist / "artifact-inspection-commercial.json")
    register = load(root / REGISTER)

    libraries = compliance.get("lgpl_native_libraries") or []
    if not libraries:
        failures.append("compliance manifest lists no LGPL native libraries")
    covered = {
        item["sha256"] for archive in lgpl.get("source_archives", []) for item in archive.get("matched_dlls", [])
    }
    for library in libraries:
        if library.get("sha256") not in covered:
            failures.append(f"no corresponding source recorded for {library.get('relative_path')}")
    if lgpl.get("version") != version:
        failures.append("corresponding-source manifest is for a different version")
    if lgpl.get("three_year_written_offer_assumed") is not False:
        failures.append("corresponding-source manifest must not assume a written offer")
    for flag in ("producer_recipes_included", "replacement_instructions_included"):
        if lgpl.get(flag) is not True:
            failures.append(f"corresponding-source companion: {flag} is not true")
    companion = dist / str(lgpl.get("bundle_filename") or "missing")
    if not companion.is_file() or sha256(companion) != lgpl.get("bundle_sha256"):
        failures.append("corresponding-source archive is missing or does not match its manifest")
    if inspection.get("status") != "PASS":
        failures.append("Commercial artifact inspection did not pass")
    for required in ("EULA.txt", "THIRD_PARTY_NOTICES.md", "LICENSE"):
        if not (root / required).is_file():
            failures.append(f"{required} is missing")

    open_items = [
        item["id"] for item in register.get("items", [])
        if item.get("release_blocking") and item.get("status") != "approved"
    ]
    for item in register.get("items", []):
        if item.get("status") == "approved" and not (item.get("approved_by") and item.get("approved_on")):
            failures.append(f"approval {item.get('id')} lacks approver or date")
    if open_items:
        message = "owner or legal approval outstanding: " + ", ".join(open_items)
        (warnings if rehearsal else failures).append(message)

    result = {
        "contract": "sentriface.release-compliance-gate",
        "version": version,
        "rehearsal": rehearsal,
        "status": "FAIL" if failures else "PASS",
        "publishable": not failures and not open_items,
        "failures": failures,
        "warnings": warnings,
    }
    if failures:
        raise ReleaseError("Compliance gate failed: " + "; ".join(failures))
    return result


# ---------------------------------------------------------------- destinations

@dataclass(frozen=True)
class Destination:
    key: str
    repository: str
    private: bool
    edition: str  # "commercial" or "research"


def load_destinations(root: Path = ROOT) -> list[Destination]:
    data = json.loads((root / DESTINATIONS).read_text(encoding="utf-8"))
    destinations = [Destination(**item) for item in data["destinations"]]
    editions = sorted((item.edition, item.private) for item in destinations)
    if editions != [("commercial", False), ("commercial", False), ("research", True)]:
        raise ReleaseError("Destinations must be two public Commercial repositories and one private Research repository")
    if len({item.repository.lower() for item in destinations}) != 3:
        raise ReleaseError("Release destinations must be three different repositories")
    return destinations


class GitHub:
    """Minimal GitHub REST client. The token is only ever sent to api/uploads.github.com."""

    def __init__(self, tokens: dict[str, str]):
        self._tokens = tokens

    def _call(self, repository: str, method: str, url: str, body: bytes | None = None,
              content_type: str = "application/json", accept: str = "application/vnd.github+json",
              *, expected_status: int | None = None) -> Any:
        if not url.startswith(("https://api.github.com/", "https://uploads.github.com/")):
            raise ReleaseError("Refusing to send a credential to an unexpected host")
        token = self._tokens.get(repository.lower())
        if not token:
            raise ReleaseError(f"No publication credential configured for {repository}")
        request = urllib.request.Request(url, data=body, method=method, headers={
            "Accept": accept, "Content-Type": content_type,
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "sentriface-release-pipeline",
        })
        request.add_unredirected_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(request, timeout=600) as response:
                if expected_status is not None and response.status != expected_status:
                    raise ReleaseError(f"GitHub {method} for {repository} returned unexpected HTTP {response.status}")
                data = response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and expected_status is None:
                return None
            raise ReleaseError(f"GitHub {method} for {repository} failed with HTTP {exc.code}") from None
        except urllib.error.URLError as exc:
            raise ReleaseError(f"GitHub {method} for {repository} failed: {exc.reason}") from None
        except TimeoutError:
            raise ReleaseError(f"GitHub {method} for {repository} timed out") from None
        if accept == "application/octet-stream":
            return data
        try:
            return json.loads(data) if data else {}
        except ValueError:
            raise ReleaseError(f"GitHub {method} for {repository} returned invalid JSON") from None

    def repository(self, repository: str) -> dict | None:
        return self._call(repository, "GET", f"https://api.github.com/repos/{repository}")

    def releases(self, repository: str) -> list[dict]:
        return self._call(repository, "GET", f"https://api.github.com/repos/{repository}/releases?per_page=100") or []

    def create_draft(self, repository: str, tag: str, name: str, body: str, commitish: str | None) -> dict:
        payload = {"tag_name": tag, "name": name, "body": body, "draft": True, "prerelease": False}
        if commitish:
            payload["target_commitish"] = commitish
        return self._call(repository, "POST", f"https://api.github.com/repos/{repository}/releases",
                          json.dumps(payload).encode(), expected_status=201)

    def verify_release_write(self, repository: str, default_branch: str) -> None:
        """Prove effective write access without staging a version or creating a tag."""
        if not default_branch:
            raise ReleaseError(f"Default branch missing for release destination {repository}")
        base = f"https://api.github.com/repos/{repository}"
        branch_commit = self._call(repository, "GET", f"{base}/commits/{urllib.parse.quote(default_branch, safe='')}",
                                   expected_status=200)
        sha = branch_commit.get("sha") if isinstance(branch_commit, dict) else None
        if not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{40}", sha):
            raise ReleaseError(f"Default branch commit could not be verified for {repository}")

        # Using the destination's default commit avoids needing Workflows write.
        tag = f"sentriface-preflight-{uuid.uuid4().hex}"
        body = "Disposable SentriFace release permission check. Do not publish."

        def is_probe(draft: Any) -> bool:
            return (isinstance(draft, dict) and draft.get("draft") is True
                    and draft.get("tag_name") == tag and draft.get("body") == body and draft.get("assets") == [])

        try:
            draft = self.create_draft(repository, tag, tag, body, sha)
            release_id = draft.get("id") if isinstance(draft, dict) else None
            if type(release_id) is not int or release_id <= 0 or not is_probe(draft):
                raise ReleaseError("GitHub did not return the expected empty draft")
            url = f"{base}/releases/{release_id}"
            current = self._call(repository, "GET", url, expected_status=200)
            if not is_probe(current) or current.get("id") != release_id:
                raise ReleaseError("Disposable draft identity changed; refusing to delete")
            self._call(repository, "DELETE", url, expected_status=204)
            if self._call(repository, "GET", url) is not None:
                raise ReleaseError("Disposable draft still exists after deletion")
            if self._call(repository, "GET", f"{base}/git/ref/tags/{tag}") is not None:
                raise ReleaseError("GitHub unexpectedly created a tag for the disposable draft")
        except ReleaseError as exc:
            raise ReleaseError(f"Cannot verify release write access or cleanup for {repository} ({tag}): {exc}") from None

    def upload(self, repository: str, release: dict, name: str, path: Path) -> None:
        url = f"https://uploads.github.com/repos/{repository}/releases/{release['id']}/assets?name={name}"
        self._call(repository, "POST", url, path.read_bytes(), "application/octet-stream")

    def download(self, repository: str, asset: dict) -> bytes:
        return self._call(repository, "GET",
                          f"https://api.github.com/repos/{repository}/releases/assets/{asset['id']}",
                          accept="application/octet-stream")

    def delete_asset(self, repository: str, asset: dict) -> None:
        self._call(repository, "DELETE", f"https://api.github.com/repos/{repository}/releases/assets/{asset['id']}")

    def delete_release(self, repository: str, release: dict) -> None:
        self._call(repository, "DELETE", f"https://api.github.com/repos/{repository}/releases/{release['id']}")

    def publish(self, repository: str, release: dict) -> dict:
        return self._call(repository, "PATCH", f"https://api.github.com/repos/{repository}/releases/{release['id']}",
                          json.dumps({"draft": False, "make_latest": "true"}).encode())

    def dispatch(self, repository: str, event: str, payload: dict) -> None:
        self._call(repository, "POST", f"https://api.github.com/repos/{repository}/dispatches",
                   json.dumps({"event_type": event, "client_payload": payload}).encode())


def marker(version: str, commit: str, edition: str) -> str:
    return "<!-- sentriface-release " + json.dumps(
        {"version": version, "commit": commit, "edition": edition}, sort_keys=True) + " -->"


def read_marker(release: dict) -> dict | None:
    match = MARKER_RE.search(release.get("body") or "")
    try:
        return json.loads(match.group(1)) if match else None
    except ValueError:
        return None


def find_release(github: Any, repository: str, tag: str) -> dict | None:
    matches = [item for item in github.releases(repository) if item.get("tag_name") == tag]
    if len(matches) > 1:
        raise ReleaseError(f"{repository} has more than one release for {tag}")
    return matches[0] if matches else None


def preflight(github: Any, destinations: list[Destination], version: str, commit: str) -> dict[str, str]:
    """Check every destination and classify it: absent, draft or published."""
    states: dict[str, str] = {}
    default_branches: dict[str, str] = {}
    for destination in destinations:
        info = github.repository(destination.repository)
        if info is None:
            raise ReleaseError(f"Destination {destination.repository} does not exist or is not accessible")
        if str(info.get("full_name", "")).lower() != destination.repository.lower():
            raise ReleaseError(f"Destination identity does not match {destination.repository}")
        if info.get("private") is not destination.private:
            wanted = "private" if destination.private else "public"
            raise ReleaseError(f"Destination {destination.repository} must be {wanted}")
        if info.get("archived"):
            raise ReleaseError(f"Release destination {destination.repository} is archived")
        default_branches[destination.repository] = info.get("default_branch") or ""
        release = find_release(github, destination.repository, f"v{version}")
        if release is None:
            states[destination.key] = "absent"
            continue
        if read_marker(release) != {"version": version, "commit": commit, "edition": destination.edition}:
            raise ReleaseError(
                f"{destination.repository} already has a v{version} release from a different revision or process"
            )
        states[destination.key] = "draft" if release.get("draft") else "published"
    if set(states.values()) == {"published"}:
        raise ReleaseError(f"Version {version} is already published in every destination; published binaries are immutable")
    for repository, branch in default_branches.items():
        github.verify_release_write(repository, branch)
    return states


def stage(github: Any, destination: Destination, version: str, commit: str, directory: Path,
          allowed: list[str], *, source_repository: str) -> dict[str, str]:
    """Create or resume the draft for one destination and verify every uploaded byte."""
    local = verify_asset_directory(directory, allowed, public=not destination.private)
    tag = f"v{version}"
    release = find_release(github, destination.repository, tag)
    if release is None:
        body = (directory / "RELEASE-NOTES.md").read_text(encoding="utf-8") if destination.edition == "commercial" \
            else f"SentriFace Edge {version} Research edition. Owner-only qualification build; not for distribution.\n"
        release = github.create_draft(
            destination.repository, tag, f"SentriFace Edge {version}",
            body + "\n" + marker(version, commit, destination.edition) + "\n",
            commit if destination.repository.lower() == source_repository.lower() else None,
        )
    elif read_marker(release) != {"version": version, "commit": commit, "edition": destination.edition}:
        raise ReleaseError(f"{destination.repository} {tag} belongs to a different revision")
    published = not release.get("draft")
    remote = {asset["name"]: asset for asset in release.get("assets", [])}
    unexpected = sorted(set(remote) - set(allowed))
    if unexpected:
        raise ReleaseError(f"{destination.repository} {tag} contains assets outside the allowlist: {unexpected}")
    for name in allowed:
        asset = remote.get(name)
        if asset is not None and asset.get("state", "uploaded") != "uploaded":
            if published:
                raise ReleaseError(f"Published asset {name} in {destination.repository} is incomplete")
            github.delete_asset(destination.repository, asset)  # interrupted upload in a draft
            asset = None
        if asset is None:
            if published:
                raise ReleaseError(f"Published release in {destination.repository} lacks {name}; it cannot be altered")
            github.upload(destination.repository, release, name, directory / name)
    release = find_release(github, destination.repository, tag)
    remote = {asset["name"]: asset for asset in (release or {}).get("assets", [])}
    if sorted(remote) != sorted(allowed):
        raise ReleaseError(f"{destination.repository} {tag} asset list does not match the allowlist after upload")
    for name in allowed:
        if hashlib.sha256(github.download(destination.repository, remote[name])).hexdigest() != local[name]:
            raise ReleaseError(f"{destination.repository} {name} differs from the qualified artifact")
    return local


def _uploaded(release: dict) -> dict[str, dict]:
    return {asset["name"]: asset for asset in release.get("assets", [])
            if asset.get("state", "uploaded") == "uploaded"}


def plan_commercial(github: Any, destinations: list[Destination], version: str, commit: str) -> str:
    """Decide where this run's Commercial assets come from: "build" or "recover".

    An unsigned rebuild is not byte-identical to the build that was qualified, so a
    rerun never rebuilds over existing uploads. When the public destinations
    together hold every qualified asset, the run recovers them. When an earlier run
    stopped before any destination held the full set, its unpublished drafts are
    removed and the release starts again from one new build.
    """
    allowed = set(commercial_assets(version))
    held: set[str] = set()
    releases = []
    for destination in destinations:
        if destination.edition != "commercial":
            continue
        release = find_release(github, destination.repository, f"v{version}")
        if release is None:
            continue
        if read_marker(release) != {"version": version, "commit": commit, "edition": "commercial"}:
            raise ReleaseError(f"{destination.repository} v{version} belongs to a different revision or process")
        releases.append((destination, release))
        held |= set(_uploaded(release))
    if not releases:
        return "build"
    if allowed <= held:
        return "recover"
    if any(not release.get("draft") for _, release in releases):
        raise ReleaseError("A published Commercial release is incomplete; published releases are never altered")
    for destination, release in releases:
        github.delete_release(destination.repository, release)
    return "build"


def recover_commercial(github: Any, destinations: list[Destination], version: str, commit: str,
                       out: Path) -> dict[str, str]:
    """Fetch the originally qualified Commercial assets back from the releases that hold them."""
    allowed = commercial_assets(version)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ReleaseError(f"{out} must be empty")
    commercial = [item for item in destinations if item.edition == "commercial"]
    releases = [(item, find_release(github, item.repository, f"v{version}")) for item in commercial]
    releases = sorted(((item, release) for item, release in releases if release is not None),
                      key=lambda pair: bool(pair[1].get("draft")))  # published copies first
    for destination, release in releases:
        if read_marker(release) != {"version": version, "commit": commit, "edition": "commercial"}:
            raise ReleaseError(f"{destination.repository} v{version} belongs to a different revision or process")
    for name in allowed:
        source = next(((item, _uploaded(release)[name]) for item, release in releases
                       if name in _uploaded(release)), None)
        if source is None:
            raise ReleaseError(f"No destination holds the qualified asset {name}; it cannot be recovered")
        (out / name).write_bytes(github.download(source[0].repository, source[1]))
    hashes = verify_asset_directory(out, allowed, public=True)
    manifest = json.loads((out / "release-manifest.json").read_text(encoding="utf-8"))
    recorded = {item["name"]: item["sha256"] for item in manifest.get("assets", [])}
    if (manifest.get("version"), manifest.get("commit"), manifest.get("edition")) != (version, commit, "commercial") \
            or recorded != {name: digest for name, digest in hashes.items() if name != "release-manifest.json"}:
        raise ReleaseError("Recovered Commercial assets do not match their qualified release manifest")
    return hashes


def verify_research_release(github: Any, destination: Destination, version: str, commit: str) -> dict | None:
    """Read the private Research release's qualification manifest and asset metadata.

    Only the manifest (JSON) is downloaded. The Research installer stays in the
    private repository; it is checked through the size and digest GitHub reports.
    Returns None while the private workflow has not finished staging.
    """
    release = find_release(github, destination.repository, f"v{version}")
    if release is None:
        return None
    if read_marker(release) != {"version": version, "commit": commit, "edition": "research"}:
        raise ReleaseError("The private Research release belongs to a different revision")
    names = research_assets(version)
    assets = _uploaded(release)
    if sorted(assets) != sorted(names) or len(release.get("assets", [])) != len(names):
        if not release.get("draft"):
            raise ReleaseError("The published Research release is incomplete; published releases are never altered")
        return None
    try:
        manifest = json.loads(github.download(destination.repository, assets[names[2]]))
    except ValueError:
        raise ReleaseError("Research qualification manifest is not valid JSON") from None
    installer = assets[names[0]]
    digest = installer.get("digest")
    if (
        manifest.get("status") != "PASS" or manifest.get("commit") != commit or manifest.get("version") != version
        or manifest.get("model_permissions") != "APPROVED"
        or not re.fullmatch(r"[0-9a-f]{64}", str(manifest.get("installer_sha256")))
        or installer.get("size") != manifest.get("installer_size_bytes")
        or digest != f"sha256:{manifest['installer_sha256']}"  # GitHub's own hash of the stored bytes
    ):
        raise ReleaseError("Research qualification manifest does not match this release")
    return manifest


def publish_all(github: Any, destinations: list[Destination], version: str, commit: str,
                commercial_directory: Path, *, source_repository: str) -> dict[str, Any]:
    """Stage everything, then publish. Nothing becomes public unless all destinations verified.

    The Research edition is staged by the private repository itself; here it is only
    verified through its manifest and published in place.
    """
    states = preflight(github, destinations, version, commit)
    research = verify_research_release(
        github, next(item for item in destinations if item.edition == "research"), version, commit)
    if research is None:
        raise ReleaseError("The qualified Research edition is not staged in the private repository; release stopped")
    staged: dict[str, dict[str, str]] = {}
    for destination in destinations:
        if destination.edition == "commercial":
            staged[destination.key] = stage(
                github, destination, version, commit, commercial_directory, commercial_assets(version),
                source_repository=source_repository,
            )
    commercial = [staged[item.key] for item in destinations if item.edition == "commercial"]
    if commercial[0] != commercial[1]:
        raise ReleaseError("Commercial assets are not byte-identical across the two public destinations")
    order = sorted(destinations, key=lambda item: (not item.private, item.repository.lower() == source_repository.lower()))
    for destination in order:
        release = find_release(github, destination.repository, f"v{version}")
        if release.get("draft"):
            github.publish(destination.repository, release)
    final = {item.key: find_release(github, item.repository, f"v{version}") for item in destinations}
    if any(release is None or release.get("draft") for release in final.values()):
        raise ReleaseError("Publication is incomplete; rerun the workflow to resume")
    return {
        "contract": "sentriface.release-publication",
        "version": version,
        "commit": commit,
        "initial_states": states,
        "commercial_sha256": commercial[0],
        "research_installer_sha256": research["installer_sha256"],
        "destinations": {item.key: item.repository for item in destinations},
        "status": "PUBLISHED",
    }


def wait_for_research(github: Any, destination: Destination, version: str, commit: str,
                      *, timeout: float, interval: float = 60, sleep=time.sleep) -> dict:
    """Wait for the private repository to stage and qualify the Research edition for this revision."""
    deadline = time.monotonic() + timeout
    while True:
        manifest = verify_research_release(github, destination, version, commit)
        if manifest is not None:
            return manifest
        if time.monotonic() >= deadline:
            raise ReleaseError("Research edition was not produced in time; release stopped")
        sleep(interval)


def research_models(root: Path = ROOT) -> dict[str, str]:
    """The exact model files the Research build bundles: name -> SHA-256."""
    models = runpy.run_path(str(root / RESEARCH_MODELS)).get("MODELS") or {}
    return {name: str(spec["sha256"]) for name, spec in models.items()}


def remote_branch_head(repository: str, branch: str) -> str:
    result = subprocess.run(
        ["git", "ls-remote", f"https://github.com/{repository}.git", f"refs/heads/{branch}"],
        text=True, capture_output=True, timeout=120)
    return result.stdout.split()[0] if result.returncode == 0 and result.stdout.strip() else ""


def research_authorize(version: str, commit: str, requested_version: str, source_repository: str,
                       permissions: Path, root: Path = ROOT, *, branch_head=remote_branch_head,
                       checkout_head=None) -> list[dict[str, str]]:
    """Inside the private repository, before any model is fetched: is this request allowed?

    The request must name the head of release-<version> in the public source
    repository, the checkout must be that revision at that version, and the owner
    must have recorded permission for every model file the Research build bundles.
    """
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or requested_version != version:
        raise ReleaseError("Requested Research release does not match the checked-out version or a full commit")
    if checkout_head is None:
        checkout_head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, text=True,
                                       capture_output=True).stdout.strip()
    if checkout_head != commit:
        raise ReleaseError("The checked-out source is not the requested revision")
    if branch_head(source_repository, f"release-{version}") != commit:
        raise ReleaseError(f"The requested revision is not the head of release-{version} in {source_repository}")
    return approved_models(permissions, root)


def approved_models(permissions: Path, root: Path = ROOT) -> list[dict[str, str]]:
    """Apply the same private permissions policy to each authorized candidate."""
    try:
        register = json.loads(permissions.read_text(encoding="utf-8-sig"))
        recorded = {item["file"]: item for item in register["models"]}
    except (OSError, ValueError, KeyError, TypeError):
        raise ReleaseError("Research model permission register is missing or unreadable") from None
    approved = []
    for name, digest in sorted(research_models(root).items()):
        item = recorded.get(name) or {}
        if (
            item.get("sha256") != digest or item.get("status") != "approved"
            or RESEARCH_USE not in (item.get("permitted_uses") or [])
            or not all(str(item.get(key) or "").strip() for key in ("approved_by", "approved_on", "evidence"))
        ):
            raise ReleaseError(f"No recorded owner permission to use Research model {name} ({digest[:12]})")
        approved.append({"file": name, "sha256": digest})
    return approved


def research_draft(github: Any, repository: str, version: str, commit: str, dist: Path, evidence: Path,
                   out: Path, models: list[dict[str, str]]) -> dict[str, Any]:
    """Inside the private repository: record qualification and stage the Research draft there."""
    info = github.repository(repository)
    if info is None or info.get("private") is not True:
        raise ReleaseError("Research assets may only be staged in a private repository")
    names = research_assets(version)
    installer = dist / names[0]
    acceptance = json.loads((evidence / "packaging-acceptance.json").read_text(encoding="utf-8-sig"))
    lifecycle = json.loads((evidence / "installer-lifecycle-rehearsal.json").read_text(encoding="utf-8-sig"))
    if (
        acceptance.get("checkout_sha") != commit or acceptance.get("scope") != "dual"
        or len(acceptance.get("installers") or []) != 2 or lifecycle.get("status") != "PASS"
    ):
        raise ReleaseError("Dual-edition acceptance or installer lifecycle rehearsal did not pass for this revision")
    out.mkdir(parents=True, exist_ok=True)
    (out / names[0]).write_bytes(installer.read_bytes())
    digest = sha256(out / names[0])
    (out / names[1]).write_text(f"{digest}  {names[0]}\n", encoding="utf-8", newline="\n")
    manifest = {
        "contract": "sentriface.research-release-manifest", "contract_version": 1, "edition": "research",
        "status": "PASS", "version": version, "commit": commit, "installer": names[0],
        "installer_sha256": digest, "installer_size_bytes": (out / names[0]).stat().st_size,
        "dual_edition_acceptance": "PASS", "installer_lifecycle_rehearsal": "PASS",
        "model_permissions": "APPROVED", "models": models,
        "distribution": "owner-only; not for public or customer distribution",
    }
    destination = Destination("research", repository, True, "research")
    # The PASS manifest is uploaded only after the installer was read back and matched.
    existing = find_release(github, repository, f"v{version}")
    if existing is not None:
        # Raises, before anything is touched, for another revision's release, a published
        # release that is incomplete, or a complete draft whose manifest cannot be verified.
        qualified = verify_research_release(github, destination, version, commit)
        if qualified is not None:
            return qualified  # an earlier run qualified this draft; its original installer stands
        # The draft lacks an asset: an interrupted attempt never declared its uploads
        # qualified, so this run replaces them. Any other file makes stage() refuse.
        for asset in existing.get("assets", []):
            if asset["name"] in names:
                github.delete_asset(repository, asset)
    stage(github, destination, version, commit, out, names[:2], source_repository="")
    (out / names[2]).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    stage(github, destination, version, commit, out, names, source_repository="")
    return manifest


# ---------------------------------------------------------------- command line

def _tokens(destinations: list[Destination], source_repository: str) -> dict[str, str]:
    tokens: dict[str, str] = {}
    for destination in destinations:
        variable = "GITHUB_TOKEN" if destination.repository.lower() == source_repository.lower() \
            else "RELEASE_PUBLISH_TOKEN"
        value = os.environ.get(variable, "")
        if value:
            tokens[destination.repository.lower()] = value
    return tokens


def _output(**values: str) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    for key, value in values.items():
        print(f"{key}={value}")
        if target:
            with open(target, "a", encoding="utf-8") as handle:
                handle.write(f"{key}={value}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate")
    validate.add_argument("--ref", required=True)
    validate.add_argument("--rehearsal", action="store_true")
    for name in ("compliance", "assemble"):
        sub = commands.add_parser(name)
        sub.add_argument("--commit", required=True)
        sub.add_argument("--dist", type=Path, required=True)
        sub.add_argument("--out", type=Path, required=True)
        sub.add_argument("--rehearsal", action="store_true")
    for name in ("preflight", "recover", "request-research", "publish"):
        sub = commands.add_parser(name)
        sub.add_argument("--commit", required=True)
        sub.add_argument("--source-repository", required=True)
        sub.add_argument("--commercial", type=Path)
        sub.add_argument("--timeout-minutes", type=float, default=150)
    for name in ("research-authorize", "research-draft"):
        sub = commands.add_parser(name)
        sub.add_argument("--commit", required=True)
        sub.add_argument("--version", required=True)
        sub.add_argument("--source-repository", required=True)
        sub.add_argument("--permissions", type=Path, required=True)
        sub.add_argument("--repository")
        sub.add_argument("--dist", type=Path)
        sub.add_argument("--evidence", type=Path)
        sub.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        version = configured_version()
        if args.command == "validate":
            if args.rehearsal:
                _output(version=version, tag=f"v{version}", publish="false")
            else:
                validate_release_ref(args.ref, ROOT)
                validate_release_ref(args.ref, ROOT, changed_from_main())
                _output(version=version, tag=f"v{version}", publish="true")
            return 0
        if args.command == "compliance":
            result = compliance_gate(version, args.dist, ROOT, rehearsal=args.rehearsal)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "assemble":
            manifest = assemble_commercial(version, args.commit, args.dist, ROOT, args.out)
            print(json.dumps(manifest, indent=2))
            return 0
        if args.command in ("research-authorize", "research-draft"):
            models = research_authorize(version, args.commit, args.version, args.source_repository, args.permissions)
            if args.command == "research-draft":
                github = GitHub({args.repository.lower(): os.environ.get("GITHUB_TOKEN", "")})
                research_draft(github, args.repository, version, args.commit, args.dist, args.evidence, args.out, models)
            return 0
        destinations = load_destinations()
        github = GitHub(_tokens(destinations, args.source_repository))
        research = next(item for item in destinations if item.edition == "research")
        if args.command == "preflight":
            states = preflight(github, destinations, version, args.commit)
            print(json.dumps(states, indent=2))
            _output(commercial=plan_commercial(github, destinations, version, args.commit))
        elif args.command == "recover":
            preflight(github, destinations, version, args.commit)
            recover_commercial(github, destinations, version, args.commit, args.commercial)
        elif args.command == "request-research":
            states = preflight(github, destinations, version, args.commit)
            if states[research.key] == "absent":
                github.dispatch(research.repository, "sentriface-research-release",
                                {"commit": args.commit, "version": version,
                                 "source_repository": args.source_repository})
            manifest = wait_for_research(github, research, version, args.commit, timeout=args.timeout_minutes * 60)
            print(json.dumps({key: manifest.get(key) for key in (
                "status", "version", "commit", "installer_sha256", "model_permissions")}, indent=2))
        else:
            result = publish_all(github, destinations, version, args.commit, args.commercial,
                                 source_repository=args.source_repository)
            print(json.dumps(result, indent=2))
        return 0
    except ReleaseError as exc:
        print(f"RELEASE STOPPED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
