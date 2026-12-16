"""Edition-specific version, compliance, exact-artifact publication and recovery."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

if __package__:
    from . import release_payload
else:
    import release_payload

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
SOURCE_REPOSITORY = "suraj-singh12/sentri-face-edge"
RESEARCH_REPOSITORY = "suraj-singh12/sentriface-edge-research-installers"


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


def assemble_commercial(version: str, commit: str, dist: Path, root: Path, out: Path,
                        *, formal: bool = False, rehearsal: bool = False) -> dict[str, Any]:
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
    if formal:
        gate = compliance_gate(version, dist, root, rehearsal=rehearsal)
        evidence = root / "qa-fixtures/installer-public"
        acceptance = read_json(evidence / "packaging-acceptance.json")
        installed_path = evidence / "installed-inspection-commercial.json"
        installed = read_json(installed_path)
        application = release_payload.APP
        payload_path = dist / release_payload.PAYLOAD
        files = read_json(payload_path)
        release_payload.validate_files(files)
        payload_digest = sha256(payload_path)
        runtime = (dist / "packaged-runtime.json").read_bytes().decode("utf-8")
        lifecycle = read_json(evidence / "installer-lifecycle-rehearsal.json")
        expected = {
            "installer": names[0], "sha256": recorded, "variant": "Commercial",
            "application_sha256": files[application],
        }
        installers = acceptance.get("installers") or []
        if (acceptance.get("checkout_sha") != commit or acceptance.get("scope") != "commercial"
                or len(installers) != 1 or any(installers[0].get(k) != v for k, v in expected.items())
                or installers[0].get("inspection_sha256") != sha256(installed_path)
                or installed.get("status") != "PASS" or installed.get("variant") != "Commercial"
                or installed.get("installer_sha256") != recorded or installed.get("application_sha256") != files[application]
                or installed.get("authorized_payload_sha256") != payload_digest
                or acceptance.get("installer_lifecycle_sha256") != sha256(evidence / "installer-lifecycle-rehearsal.json")
                or acceptance.get("native_runtime_sha256") != sha256(dist / "packaged-runtime.json")
                or acceptance.get("dependency_inventory_sha256") != sha256(dist / "dependency-inventory.json")
                or installers[0].get("provenance_sha256") != sha256(out / names[2])
                or (not rehearsal and not gate.get("publishable")) or manifest["authenticode_signed"]):
            raise ReleaseError("Formal Commercial qualification does not match the installer")
        manifest["qualification"] = {"contract_version": 1, "publishable": not rehearsal, "payload": files,
                                     "authorized_payload_sha256": payload_digest,
                                     "runtime": runtime, "lifecycle": lifecycle}
        verify_commercial_qualification(manifest, version, rehearsal=rehearsal)
    (out / "release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    verify_asset_directory(out, names, public=True)
    return manifest


def read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ReleaseError(f"{path.name} must be a JSON object")
    return data


COMMERCIAL_SCENARIOS = {
    "fresh-commercial-install", "same-version-commercial-repair-before-model-activation",
    "uninstall-preserving-user-data", "reinstall-reconnection", "licensing-enforcement",
    "offline-firewall-policy", "incompatible-downgrade-refusal",
}
RESEARCH_SCENARIOS = COMMERCIAL_SCENARIOS | {
    "commercial-to-research-transition", "automatic-research-model-provisioning",
    "model-activation-and-application-start", "same-version-research-repair-preserving-active-model",
    "restart-after-research-repair", "research-to-commercial-transition-preserving-active-model",
}


def verify_lifecycle(report: dict, commercial: str, research: str | None, application: str) -> None:
    required = RESEARCH_SCENARIOS if research else COMMERCIAL_SCENARIOS
    if (report.get("contract") != "sentriface.installer-lifecycle-rehearsal"
            or report.get("contract_version") != 1 or report.get("status") != "PASS"
            or report.get("commercial_installer_sha256") != commercial
            or report.get("research_installer_sha256") != research
            or report.get("application_sha256") != application
            or not required <= set(report.get("scenarios") or [])):
        raise ReleaseError("Exact-candidate installer lifecycle verification failed")


def verify_commercial_qualification(manifest: dict, version: str, *, rehearsal: bool = False) -> dict:
    qualification = manifest.get("qualification") or {}
    installer = commercial_assets(version)[0]
    recorded = {asset["name"]: asset["sha256"] for asset in manifest["assets"]}
    if (qualification.get("contract_version") != 1 or qualification.get("publishable") is not (not rehearsal)
            or manifest.get("authenticode_signed") is not False):
        raise ReleaseError("Formal Commercial qualification is missing or unsupported")
    payload = qualification["payload"]
    release_payload.validate_files(payload)
    if "authorized_payload_sha256" in qualification:
        if qualification["authorized_payload_sha256"] != hashlib.sha256(release_payload.encode_inventory(payload)).hexdigest():
            raise ReleaseError("Formal Commercial payload differs from its authorized inventory")
    verify_lifecycle(qualification["lifecycle"], recorded[installer], None, payload[release_payload.APP])
    if json.loads(qualification["runtime"]).get("status") != "PASS":
        raise ReleaseError("Formal native runtime did not pass")
    return qualification


def verify_commercial(directory: Path, version: str, commit: str, *, rehearsal: bool = False) -> dict[str, str]:
    hashes = verify_asset_directory(directory, commercial_assets(version), public=True)
    manifest = read_json(directory / "release-manifest.json")
    recorded = manifest.get("assets") or []
    if ((manifest.get("contract"), manifest.get("contract_version"), manifest.get("tag"),
         manifest.get("version"), manifest.get("commit"), manifest.get("edition"))
            != ("sentriface.release-manifest", 1, f"v{version}", version, commit, "commercial")
            or len(recorded) != len(hashes) - 1
            or {item["name"]: item["sha256"] for item in recorded}
                != {name: digest for name, digest in hashes.items() if name != "release-manifest.json"}
            or any((directory / item["name"]).stat().st_size != item["size_bytes"] for item in recorded)):
        raise ReleaseError("Commercial assets do not match their qualified release manifest")
    verify_commercial_provenance(directory, manifest, hashes, version, commit, rehearsal=rehearsal)
    return hashes


def verify_commercial_provenance(directory: Path, manifest: dict, hashes: dict, version: str, commit: str,
                                 *, rehearsal: bool = False) -> None:
    qualification = verify_commercial_qualification(manifest, version, rehearsal=rehearsal)
    installer, checksum, provenance_file = commercial_assets(version)[:3]
    provenance = read_json(directory / provenance_file)
    expected = {"packaged_runtime": hashlib.sha256(qualification["runtime"].encode()).hexdigest(),
                "dependency_inventory": hashes["dependency-inventory.json"]}
    app = [item.get("sha256") for item in provenance.get("artifacts", [])
           if item.get("kind") == "standalone-application"]
    if ((directory / checksum).read_text(encoding="utf-8-sig").split()[0] != hashes[installer]
            or provenance.get("commit") != commit or provenance.get("version") != version
            or provenance.get("variant") != "Commercial" or provenance.get("working_tree_clean") is not True
            or provenance.get("target_architecture") != "AMD64" or provenance.get("models_bundled") is not False
            or app != [qualification["payload"][release_payload.APP]]
            or any(provenance["evidence"][k]["sha256"] != v for k, v in expected.items())):
        raise ReleaseError("Commercial provenance no longer matches the release payload")


def default_release_notes(version: str, commit: str) -> str:
    return (
        f"# SentriFace Edge {version}\n\n"
        "Unsigned Commercial pilot prerelease for Windows x64. Bring your own licensed "
        "face-recognition models.\n\n"
        "- Verify the installer against `SHA256SUMS.txt` before installing.\n"
        "- For an upgrade, verify a Safety Copy and run the installer over the existing installation. "
        "Keep your current data directory and model files.\n"
        "- After a fresh recovery, select both separately retained model files in Model Setup.\n"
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
    if any(not (directory / name).is_file() or (directory / name).is_symlink() for name in present):
        raise ReleaseError("Only regular release assets are accepted")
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
        if not token and (method != "GET" or repository.lower() not in self._tokens):
            raise ReleaseError(f"No publication credential configured for {repository}")
        request = urllib.request.Request(url, data=body, method=method, headers={
            "Accept": accept, "Content-Type": content_type,
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "sentriface-release-pipeline",
        })
        if token:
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

    def tag_commit(self, repository: str, tag: str) -> str | None:
        """Resolve an existing lightweight or annotated release tag."""
        base = f"https://api.github.com/repos/{repository}/git"
        ref = self._call(repository, "GET", f"{base}/ref/tags/{urllib.parse.quote(tag, safe='')}")
        if ref is None:
            return None
        if not isinstance(ref, dict) or ref.get("ref") != f"refs/tags/{tag}":
            raise ReleaseError(f"Unexpected source ref for {tag}")
        target = ref.get("object")
        for _ in range(8):
            if not isinstance(target, dict) or not re.fullmatch(r"[0-9a-f]{40}", str(target.get("sha"))):
                break
            if target.get("type") == "commit":
                return target["sha"]
            if target.get("type") != "tag":
                break
            tag_object = self._call(repository, "GET", f"{base}/tags/{target['sha']}", expected_status=200)
            if not isinstance(tag_object, dict) or tag_object.get("sha") != target["sha"]:
                break
            target = tag_object.get("object")
        raise ReleaseError(f"Could not resolve source tag {tag} to a commit")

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
        """Publish an unsigned pilot with prerelease visibility only."""
        return self._call(repository, "PATCH", f"https://api.github.com/repos/{repository}/releases/{release['id']}",
                          json.dumps({"draft": False, "prerelease": True, "make_latest": "false"}).encode())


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


def require_source_tag(github: Any, repository: str, version: str, commit: str,
                       *, published: bool = False) -> None:
    tag = f"v{version}"
    tagged = github.tag_commit(repository, tag)
    if tagged != commit and (tagged is not None or published):
        raise ReleaseError(f"Source tag {tag} does not point to the qualified release commit")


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
        if destination.key == "source":
            require_source_tag(github, destination.repository, version, commit,
                               published=release is not None and release.get("draft") is False)
        if release is None:
            states[destination.key] = "absent"
            continue
        if read_marker(release) != {"version": version, "commit": commit, "edition": destination.edition}:
            raise ReleaseError(
                f"{destination.repository} already has a v{version} release from a different revision or process"
            )
        if release.get("draft") is False and release.get("prerelease") is not True:
            raise ReleaseError(f"{destination.repository} already has a canonical release for v{version}")
        states[destination.key] = "draft" if release.get("draft") else "published"
    for destination in destinations:
        if states[destination.key] != "published":
            github.verify_release_write(destination.repository, default_branches[destination.repository])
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
    if len(remote) != len(release.get("assets", [])):
        raise ReleaseError("Release contains duplicate assets")
    verified = {}
    for name, asset in remote.items():
        if asset.get("state", "uploaded") == "uploaded":
            if hashlib.sha256(github.download(destination.repository, asset)).hexdigest() != local[name]:
                raise ReleaseError(f"{destination.repository} {name} differs from the qualified artifact")
            verified[name] = asset["id"]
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
        if remote[name].get("state", "uploaded") != "uploaded" or (
                verified.get(name) != remote[name]["id"] and
                hashlib.sha256(github.download(destination.repository, remote[name])).hexdigest() != local[name]):
            raise ReleaseError(f"{destination.repository} {name} differs from the qualified artifact")
    return local


def _uploaded(release: dict) -> dict[str, dict]:
    return {asset["name"]: asset for asset in release.get("assets", [])
            if asset.get("state", "uploaded") == "uploaded"}


def plan_commercial(github: Any, destinations: list[Destination], version: str, commit: str,
                    *, checkpoint: bool = False) -> str:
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
        return "checkpoint" if checkpoint else "build"
    if allowed <= held:
        return "recover"
    if any(not release.get("draft") for _, release in releases):
        raise ReleaseError("A published Commercial release is incomplete; published releases are never altered")
    for destination, release in releases:
        if not set(asset["name"] for asset in release["assets"]) <= allowed:
            raise ReleaseError("Interrupted draft contains unexpected assets")
    if checkpoint:
        return "checkpoint"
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
    return verify_commercial(out, version, commit)


def verify_publication_metadata(release: dict, version: str, commit: str, edition: str, hashes: dict) -> None:
    marker_is_current = read_marker(release) == {"version": version, "commit": commit, "edition": edition}
    remote = {name: item.get("digest") for name, item in _uploaded(release).items()}
    if (not marker_is_current or release.get("prerelease") is not True
            or len(release["assets"]) != len(hashes)
            or remote != {name: f"sha256:{checksum}" for name, checksum in hashes.items()}):
        raise ReleaseError("Published release metadata differs from the verified draft")


def publish_commercial(github: Any, destinations: list[Destination], version: str, commit: str,
                       directory: Path, *, source_repository: str, require_current=lambda: None) -> dict:
    public = [item for item in destinations if item.edition == "commercial"]
    if len(public) != 2 or any(item.private for item in public):
        raise ReleaseError("Commercial publication requires its two public destinations")
    states = preflight(github, public, version, commit)
    verified = verify_commercial(directory, version, commit)
    for destination in public:
        require_current()
        stage(github, destination, version, commit, directory, commercial_assets(version),
              source_repository=source_repository)
    for destination in sorted(public, key=lambda item: item.repository == source_repository):
        require_current()
        require_source_tag(github, source_repository, version, commit)
        release = find_release(github, destination.repository, f"v{version}")
        if release.get("draft"):
            github.publish(destination.repository, release)
        final = find_release(github, destination.repository, f"v{version}")
        if final is None or final.get("draft"):
            raise ReleaseError("Commercial publication is incomplete. Resume the same revision.")
        verify_publication_metadata(final, version, commit, "commercial", verified)
        if destination.repository == source_repository:
            require_source_tag(github, source_repository, version, commit, published=True)
    return {"version": version, "commit": commit, "edition": "commercial", "initial_states": states,
            "commercial_sha256": verified, "status": "PUBLISHED"}


def published_commercial_reference(github: Any, destinations: list[Destination], version: str,
                                   commit: str, out: Path) -> dict:
    public = [item for item in destinations if item.edition == "commercial"]
    if len(public) != 2:
        raise ReleaseError("Expected two published Commercial destinations")
    expected = {"version": version, "commit": commit, "edition": "commercial"}
    digests = {}
    sources = {}
    names = set(commercial_assets(version))
    for item in public:
        info = github.repository(item.repository)
        release = find_release(github, item.repository, f"v{version}")
        if (not info or info.get("private") is not False or info.get("full_name", "").lower() != item.repository.lower()
                or release is None or release.get("draft") is not False or release.get("prerelease") is not True
                or read_marker(release) != expected):
            raise ReleaseError("Current Commercial release is not published in both public destinations")
        if item.key == "source":
            require_source_tag(github, item.repository, version, commit, published=True)
        assets = _uploaded(release)
        if set(assets) != names or len(release["assets"]) != len(names):
            raise ReleaseError("Published Commercial assets are incomplete")
        current = {name: asset.get("digest") for name, asset in assets.items()}
        if any(not re.fullmatch(r"sha256:[a-f0-9]{64}", str(value)) for value in current.values()):
            raise ReleaseError("Published Commercial assets lack GitHub digests")
        if digests and current != digests:
            raise ReleaseError("Published Commercial copies disagree")
        digests = current
        sources = assets
    out.mkdir(parents=True, exist_ok=False)
    # The LGPL source and customer-facing documents stay on the public release.
    # Only the model-free installer and the records needed to verify it travel.
    for name in (*commercial_assets(version)[:3], "dependency-inventory.json", "release-manifest.json"):
        contents = github.download(public[-1].repository, sources[name])
        if digests[name] != f"sha256:{hashlib.sha256(contents).hexdigest()}":
            raise ReleaseError("Commercial reference differs from the published bytes")
        (out / name).write_bytes(contents)
    manifest = read_json(out / "release-manifest.json")
    assets = manifest.get("assets") or []
    if ((manifest.get("contract"), manifest.get("contract_version"), manifest.get("version"),
         manifest.get("commit"), manifest.get("edition")) != ("sentriface.release-manifest", 1, version, commit, "commercial")
            or len(assets) != len(digests) - 1
            or {item["name"]: f"sha256:{item['sha256']}" for item in assets}
                != {name: checksum for name, checksum in digests.items() if name != "release-manifest.json"}):
        raise ReleaseError("Published Commercial metadata does not match its qualified manifest")
    verify_commercial_provenance(out, manifest, {name: value.removeprefix("sha256:") for name, value in digests.items()},
                                 version, commit)
    qualification = verify_commercial_qualification(manifest, version)
    (out / release_payload.PAYLOAD).write_text(json.dumps(qualification["payload"]), encoding="utf8")
    (out / "packaged-runtime.json").write_bytes(qualification["runtime"].encode())
    return qualification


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
        if len(recorded) != len(register["models"]):
            raise ValueError("Duplicate permissions entries")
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


def verify_research_manifest(manifest: dict, version: str, commit: str, reference: Path,
                             models: list[dict]) -> None:
    reference_manifest = read_json(reference / "release-manifest.json")
    qualification = verify_commercial_qualification(reference_manifest, version)
    commercial = sha256(reference / commercial_assets(version)[0])
    application = qualification["payload"][release_payload.APP]
    expected = {"contract": "sentriface.research-release-manifest", "contract_version": 2,
                "status": "PASS", "commit": commit, "version": version, "edition": "research",
                "model_permissions": "APPROVED", "models": models, "commercial_installer_sha256": commercial,
                "application_sha256": application, "installer": research_assets(version)[0],
                "application_payload_sha256": sha256(reference / release_payload.PAYLOAD),
                "real_model_acceptance": "PASS"}
    if (any(manifest.get(k) != value for k, value in expected.items())
            or any(not re.fullmatch(r"[1-9][0-9]*", str(manifest.get(field)))
                   for field in ("private_run_id", "private_run_attempt"))
            or not release_payload.HEX.fullmatch(str(manifest.get("installer_sha256")))
            or not release_payload.HEX.fullmatch(str(manifest.get("lifecycle_sha256")))
            or not release_payload.HEX.fullmatch(str(manifest.get("acceptance_sha256")))
            or type(manifest.get("installer_size_bytes")) is not int or manifest["installer_size_bytes"] < 1):
        raise ReleaseError("Private qualification is missing or belongs to another candidate")
    verify_lifecycle(manifest["lifecycle"], commercial, manifest["installer_sha256"], application)


def require_private_destination(github: Any, destination: Destination) -> None:
    info = github.repository(destination.repository)
    if (not destination.private or destination.repository != RESEARCH_REPOSITORY or not info
            or info.get("full_name") != destination.repository or info.get("private") is not True
            or info.get("archived")):
        raise ReleaseError("Research publication requires the designated private repository")


def recover_research(github: Any, destination: Destination, version: str, commit: str, reference: Path,
                     models: list[dict], out: Path) -> bool:
    """Recover the verified Research checkpoint entirely within the private repository."""
    require_private_destination(github, destination)
    release = find_release(github, destination.repository, f"v{version}")
    if release is None:
        return False
    if read_marker(release) != {"version": version, "commit": commit, "edition": "research"}:
        raise ReleaseError("Private release belongs to a different revision or process")
    installer, checksum, manifest_name = research_assets(version)
    assets = _uploaded(release)
    if (any(item["name"] not in {installer, checksum, manifest_name} for item in release["assets"])
            or len({item["name"] for item in release["assets"]}) != len(release["assets"])):
        raise ReleaseError("Private release contains unexpected or duplicate assets")
    if release.get("draft") is False and release.get("prerelease") is not True:
        raise ReleaseError("Private recovery cannot modify a canonical release")
    if not {manifest_name, installer} <= set(assets):
        if not release.get("draft"):
            raise ReleaseError("Published Research assets are incomplete")
        return False
    details = json.loads(github.download(destination.repository, assets[manifest_name]))
    verify_research_manifest(details, version, commit, reference, models)
    binary = github.download(destination.repository, assets[installer])
    digest = hashlib.sha256(binary).hexdigest()
    if (digest != details["installer_sha256"] or len(binary) != details["installer_size_bytes"]
            or assets[installer].get("digest") != f"sha256:{digest}"):
        raise ReleaseError("Private Research checkpoint installer digest mismatch")
    checksum_bytes = f"{digest}  {installer}\n".encode()
    if checksum in assets:
        if github.download(destination.repository, assets[checksum]) != checksum_bytes:
            raise ReleaseError("Private Research checksum has changed")
    elif not release.get("draft"):
        raise ReleaseError("Published Research checksum is missing")
    out.mkdir(parents=True, exist_ok=False)
    (out / installer).write_bytes(binary)
    (out / checksum).write_bytes(checksum_bytes)
    (out / manifest_name).write_bytes(github.download(destination.repository, assets[manifest_name]))
    return True


def research_draft(github: Any, destination: Destination, version: str, commit: str, dist: Path, evidence: Path,
                   out: Path, models: list[dict], reference: Path) -> None:
    require_private_destination(github, destination)
    installer, checksum, manifest = research_assets(version)
    acceptance = read_json(evidence / "packaging-acceptance.json")
    lifecycle = read_json(evidence / "installer-lifecycle-rehearsal.json")
    inspection = evidence / "installed-inspection-research.json"
    installed = read_json(inspection)
    payload = installed.get("model_payload") or []
    actual_models = sorted(({"file": item["path"], "sha256": item["sha256"]} for item in payload),
                           key=lambda item: item["file"])
    research = sha256(dist / installer)
    commercial = sha256(reference / commercial_assets(version)[0])
    application = read_json(reference / release_payload.PAYLOAD)[release_payload.APP]
    records = acceptance.get("installers") or []
    if (acceptance.get("checkout_sha") != commit or acceptance.get("scope") != "dual"
            or acceptance.get("actions_repository") != destination.repository
            or acceptance.get("installer_lifecycle_sha256") != sha256(evidence / "installer-lifecycle-rehearsal.json")
            or len(records) != 2 or {item["variant"]: item["sha256"] for item in records}
                != {"Research": research, "Commercial": commercial}
            or any(item["application_sha256"] != application for item in records)
            or next(item for item in records if item["variant"] == "Research")["inspection_sha256"] != sha256(inspection)
            or installed.get("status") != "PASS" or installed.get("installer_sha256") != research
            or installed.get("application_sha256") != application
            or actual_models != models or len(models) != 2):
        raise ReleaseError("Genuine private model-dependent acceptance did not pass for these installers")
    verify_lifecycle(lifecycle, commercial, research, application)
    out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(dist / installer, out / installer)
    (out / checksum).write_bytes(f"{research}  {installer}\n".encode())
    details = {
        "contract": "sentriface.research-release-manifest", "contract_version": 2, "edition": "research",
        "status": "PASS", "version": version, "commit": commit, "installer": installer,
        "installer_sha256": research, "installer_size_bytes": (out / installer).stat().st_size,
        "commercial_installer_sha256": commercial, "application_sha256": application,
        "application_payload_sha256": sha256(reference / release_payload.PAYLOAD),
        "real_model_acceptance": "PASS", "model_permissions": "APPROVED", "models": models,
        "private_run_id": acceptance.get("actions_run_id"), "private_run_attempt": acceptance.get("actions_run_attempt"),
        "acceptance_sha256": sha256(evidence / "packaging-acceptance.json"),
        "lifecycle_sha256": sha256(evidence / "installer-lifecycle-rehearsal.json"),
        "lifecycle": lifecycle, "distribution": "owner-only",
    }
    verify_research_manifest(details, version, commit, reference, models)
    (out / manifest).write_text(json.dumps(details, indent=2) + "\n", encoding="utf8")

    # A partial draft without a recoverable matched binary and manifest is the
    # only state in which replacement is allowed. CLI runs recovery before build.
    existing = find_release(github, destination.repository, f"v{version}")
    if existing is not None:
        if (existing.get("draft") is not True
                or read_marker(existing) != {"version": version, "commit": commit, "edition": "research"}
                or {manifest, installer} <= set(_uploaded(existing))
                or any(item["name"] not in {installer, checksum, manifest} for item in existing["assets"])):
            raise ReleaseError("Refusing to replace a qualified or foreign private release")
        for asset in existing["assets"]:
            github.delete_asset(destination.repository, asset)


def publish_research(github: Any, destination: Destination, version: str, commit: str, directory: Path,
                     reference: Path, models: list[dict], *, require_current=lambda: None) -> None:
    require_private_destination(github, destination)
    preflight(github, [destination], version, commit)
    installer, checksum, manifest = research_assets(version)
    details = read_json(directory / manifest)
    verify_research_manifest(details, version, commit, reference, models)
    if (sha256(directory / installer) != details["installer_sha256"]
            or (directory / checksum).read_bytes() != f"{details['installer_sha256']}  {installer}\n".encode()):
        raise ReleaseError("Research publication bytes differ from qualification")
    require_current()
    # Upload the manifest first so an interruption after the installer upload
    # can recover the exact installer and reconstruct the checksum.
    verified = stage(github, destination, version, commit, directory, [manifest, installer, checksum], source_repository="")
    require_current()
    release = find_release(github, destination.repository, f"v{version}")
    if release.get("draft"):
        github.publish(destination.repository, release)
    final = find_release(github, destination.repository, f"v{version}")
    if final is None or final.get("draft"):
        raise ReleaseError("Private Research publication is incomplete. Resume the same revision.")
    verify_publication_metadata(final, version, commit, "research", verified)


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


def private_runtime(repository: str) -> None:
    event = read_json(Path(os.environ["GITHUB_EVENT_PATH"]))
    owner = event["repository"]["owner"]["login"]
    if (repository != RESEARCH_REPOSITORY or os.getenv("GITHUB_REPOSITORY") != repository
            or event["repository"]["full_name"] != repository or event["repository"]["private"] is not True
            or os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or owner != repository.split("/")[0] or os.getenv("GITHUB_ACTOR") != owner
            or os.getenv("GITHUB_TRIGGERING_ACTOR") != owner
            or os.getenv("GITHUB_REF") != f"refs/heads/{event['repository']['default_branch']}"):
        raise ReleaseError("Formal Research requires an owner dispatch on the private default branch")


def require_release_head(source: str, version: str, commit: str) -> None:
    if (source != SOURCE_REPOSITORY or not re.fullmatch(r"[a-f0-9]{40}", commit)
            or remote_branch_head(source, f"release-{version}") != commit):
        raise ReleaseError("Requested commit is not the current authorized release branch head")


def require_commercial_approvals(root: Path) -> None:
    register = read_json(root / REGISTER)
    if (register.get("contract") != "sentriface.release-approval-register"
            or register.get("contract_version") != 1):
        raise ReleaseError("Missing Commercial release approval register")
    blockers = {item["id"]: item for item in register["items"] if item["release_blocking"]}
    if not {"commercial-eula-legal-approval", "licensor-legal-identity",
            "microsoft-vc-runtime-redistribution"} <= blockers.keys():
        raise ReleaseError("A mandatory Commercial release approval is missing")
    for name, item in blockers.items():
        if item.get("status") != "approved" or not item.get("approved_on") or not item.get("approved_by"):
            raise ReleaseError(f"Commercial approval outstanding: {name}")


def checkpoint_artifact(run_id: str, *, fetch=subprocess.check_output) -> str:
    if not re.fullmatch(r"[1-9][0-9]*", run_id):
        raise ReleaseError("Invalid release run identity")
    endpoint = f"repos/{SOURCE_REPOSITORY}/actions/runs/{run_id}/artifacts"
    data = json.loads(fetch(["gh", "api", endpoint], timeout=60))
    exact = [item for item in data["artifacts"]
             if item["name"] == "commercial-release-assets" and not item["expired"]]
    if not exact:
        return ""
    if (len(exact) != 1 or not re.fullmatch(r"sha256:[a-f0-9]{64}", str(exact[0].get("digest")))
            or not re.fullmatch(r"[1-9][0-9]*", str(exact[0]["id"]))):
        raise ReleaseError("Ambiguous or unverifiable Commercial checkpoint")
    return str(exact[0]["id"])


def publication_checkpoint(run_id: str, version: str, commit: str, *, fetch=subprocess.check_output) -> str:
    """Only a successful formal CI push for this exact release can supply assets."""
    if not re.fullmatch(r"[1-9][0-9]*", run_id):
        raise ReleaseError("Invalid release run identity")
    endpoint = f"repos/{SOURCE_REPOSITORY}/actions/runs/{run_id}"
    run = json.loads(fetch(["gh", "api", endpoint], timeout=60))
    if (run["path"].split("@", 1)[0] != ".github/workflows/ci.yml"
            or run["head_repository"]["full_name"] != SOURCE_REPOSITORY
            or (run["event"], run["head_branch"], run["head_sha"], run["status"], run["conclusion"])
            != ("push", f"release-{version}", commit, "completed", "success")):
        raise ReleaseError("Publication requires successful formal CI on the exact release commit")
    return checkpoint_artifact(run_id, fetch=fetch)


def require_reviewed_manifest(directory: Path, digest: str) -> None:
    if not re.fullmatch(r"[a-f0-9]{64}", digest) or sha256(directory / "release-manifest.json") != digest:
        raise ReleaseError("The publication manifest does not match the approved SHA-256")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate")
    validate.add_argument("--ref", required=True)
    validate.add_argument("--rehearsal", action="store_true")
    checkpoint = commands.add_parser("publication-checkpoint")
    checkpoint.add_argument("--ref", required=True)
    checkpoint.add_argument("--run-id", required=True)
    checkpoint.add_argument("--commit", required=True)
    for name in ("compliance", "assemble"):
        sub = commands.add_parser(name)
        sub.add_argument("--commit", required=True)
        sub.add_argument("--dist", type=Path, required=True)
        sub.add_argument("--out", type=Path, required=True)
        sub.add_argument("--rehearsal", action="store_true")
        sub.add_argument("--formal", action="store_true")
    for name in ("preflight", "recover", "publish"):
        sub = commands.add_parser(name)
        sub.add_argument("--commit", required=True)
        sub.add_argument("--source-repository", required=True)
        sub.add_argument("--commercial", type=Path)
        if name == "publish":
            sub.add_argument("--approved-manifest-sha256", required=True)
    for name in ("research-prepare", "research-publish"):
        sub = commands.add_parser(name)
        sub.add_argument("--commit", required=True)
        sub.add_argument("--version", required=True)
        sub.add_argument("--source-repository", required=True)
        sub.add_argument("--permissions", type=Path, required=True)
        sub.add_argument("--repository")
        sub.add_argument("--dist", type=Path)
        sub.add_argument("--evidence", type=Path)
        sub.add_argument("--out", type=Path, required=True)
        sub.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "publication-checkpoint":
            # The successful qualification run already checked ancestry against main.
            version = validate_release_ref(args.ref, ROOT)
            require_release_head(SOURCE_REPOSITORY, version, args.commit)
            _output(artifact=publication_checkpoint(args.run_id, version, args.commit))
            return 0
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
            manifest = assemble_commercial(version, args.commit, args.dist, ROOT, args.out,
                                           formal=args.formal, rehearsal=args.rehearsal)
            if args.formal:
                if not args.rehearsal:
                    require_commercial_approvals(ROOT)
                verify_commercial(args.out, version, args.commit, rehearsal=args.rehearsal)
            print(f"Assembled Commercial {manifest['version']} for {manifest['commit']}")
            return 0

        destinations = load_destinations()
        if args.source_repository != SOURCE_REPOSITORY:
            raise ReleaseError("Unexpected source repository")

        def require_current():
            require_release_head(args.source_repository, version, args.commit)

        require_current()
        if args.command in ("research-prepare", "research-publish"):
            private_runtime(args.repository)
            destination = next(d for d in destinations if d.edition == "research")
            if destination.repository != args.repository:
                raise ReleaseError("Unexpected private destination")
            models = research_authorize(version, args.commit, args.version, args.source_repository, args.permissions)
            token = os.environ["GITHUB_TOKEN"]
            # Anonymous read access for fixed public destinations. The private token
            # is never used against either public repository.
            github = GitHub({d.repository: token if d.private else "" for d in destinations})
            if args.command == "research-prepare":
                preflight(github, [destination], version, args.commit)
                published_commercial_reference(github, destinations, version, args.commit, args.reference)
                recovered = recover_research(github, destination, version, args.commit, args.reference, models, args.out)
                _output(research="recover" if recovered else "build")
            else:
                if not args.out.exists():
                    research_draft(github, destination, version, args.commit, args.dist, args.evidence,
                                   args.out, models, args.reference)
                publish_research(github, destination, version, args.commit, args.out, args.reference,
                                 models, require_current=require_current)
            return 0

        require_commercial_approvals(ROOT)
        public = [d for d in destinations if d.edition == "commercial"]
        github = GitHub(_tokens(public, args.source_repository))
        if args.command == "preflight":
            states = preflight(github, public, version, args.commit)
            print(json.dumps(states, indent=2))
            artifact = checkpoint_artifact(os.environ["GITHUB_RUN_ID"])
            _output(commercial=plan_commercial(github, public, version, args.commit, checkpoint=bool(artifact)),
                    artifact=artifact)
        elif args.command == "recover":
            recover_commercial(github, public, version, args.commit, args.commercial)
        elif args.command == "publish":
            require_reviewed_manifest(args.commercial, args.approved_manifest_sha256)
            result = publish_commercial(github, public, version, args.commit, args.commercial,
                                        source_repository=args.source_repository, require_current=require_current)
            print(json.dumps(result, indent=2))
        return 0
    except (ReleaseError, ValueError, TypeError, KeyError, IndexError, OSError, subprocess.SubprocessError) as exc:
        print(f"RELEASE STOPPED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
