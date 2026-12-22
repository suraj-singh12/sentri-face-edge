"""Edition-specific version, compliance, exact-artifact publication and recovery."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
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
SOURCE_REPOSITORY = "suraj-singh12/sentri-face-edge"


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

HISTORICAL_COMMERCIAL = {"3.0.0", "3.1.0"}


def commercial_assets(version: str, edition: str = "edge") -> list[str]:
    if edition == "flex" and version in HISTORICAL_COMMERCIAL:
        raise ReleaseError("Historical releases had no Flex installer")
    if edition not in ("edge", "flex"):
        raise ReleaseError("Unknown product edition")
    stem = "SentriFaceEdgeFlex" if edition == "flex" else "SentriFaceEdge"
    suffix = "-Commercial" if version in HISTORICAL_COMMERCIAL else ""
    installer = f"{stem}-{version}{suffix}-x64.exe"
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


def assemble_commercial(version: str, commit: str, dist: Path, root: Path, out: Path,
                        *, formal: bool = False, rehearsal: bool = False, edition: str = "edge") -> dict[str, Any]:
    """Collect exactly the allowlisted Commercial assets and write their manifest."""
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ReleaseError(f"{out} must be empty")
    names = commercial_assets(version, edition)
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
    notes_name = f"{version}-flex.md" if edition == "flex" else f"{version}.md"
    notes = root / "docs" / "releases" / notes_name
    (out / "RELEASE-NOTES.md").write_text(
        notes.read_text(encoding="utf-8") if notes.is_file() else default_release_notes(version, edition),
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
        "product": edition,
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
        evidence = root / "qa-fixtures" / ("installer-flex" if edition == "flex" else "installer-public")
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
                or "legacy-sibling-payload-preserved-and-ignored" not in (lifecycle.get("scenarios") or [])
                or "same-machine-safety-copy-and-kit" not in (lifecycle.get("scenarios") or [])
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
    verify_distribution_privacy(out, names)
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
def verify_lifecycle(report: dict, commercial: str, application: str) -> None:
    if (report.get("contract") != "sentriface.installer-lifecycle-rehearsal"
            or report.get("contract_version") != 1 or report.get("status") != "PASS"
            or report.get("commercial_installer_sha256") != commercial
            or report.get("research_installer_sha256") is not None
            or report.get("application_sha256") != application
            or not COMMERCIAL_SCENARIOS <= set(report.get("scenarios") or [])):
        raise ReleaseError("Exact-candidate installer lifecycle verification failed")


def verify_commercial_qualification(manifest: dict, version: str, *, rehearsal: bool = False) -> dict:
    qualification = manifest.get("qualification") or {}
    product = manifest.get("product", "edge")
    installer = commercial_assets(version, product)[0]
    recorded = {asset["name"]: asset["sha256"] for asset in manifest["assets"]}
    if (qualification.get("contract_version") != 1 or qualification.get("publishable") is not (not rehearsal)
            or manifest.get("authenticode_signed") is not False):
        raise ReleaseError("Formal Commercial qualification is missing or unsupported")
    payload = qualification["payload"]
    release_payload.validate_files(payload)
    if "authorized_payload_sha256" in qualification:
        if qualification["authorized_payload_sha256"] != hashlib.sha256(release_payload.encode_inventory(payload)).hexdigest():
            raise ReleaseError("Formal Commercial payload differs from its authorized inventory")
    verify_lifecycle(qualification["lifecycle"], recorded[installer], payload[release_payload.APP])
    runtime = json.loads(qualification["runtime"])
    if version not in HISTORICAL_COMMERCIAL and runtime.get("edition") != product:
        raise ReleaseError("Native runtime and release edition differ")
    if runtime.get("status") != "PASS":
        raise ReleaseError("Formal native runtime did not pass")
    return qualification


def verify_commercial(directory: Path, version: str, commit: str, *, rehearsal: bool = False,
                      edition: str = "edge") -> dict[str, str]:
    hashes = verify_asset_directory(directory, commercial_assets(version, edition), public=True)
    manifest = read_json(directory / "release-manifest.json")
    if version not in HISTORICAL_COMMERCIAL and manifest.get("product") != edition:
        raise ReleaseError("Release manifest edition mismatch")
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
    product = manifest.get("product", "edge")
    installer, checksum, provenance_file = commercial_assets(version, product)[:3]
    provenance = read_json(directory / provenance_file)
    if version not in HISTORICAL_COMMERCIAL and provenance.get("edition") != product:
        raise ReleaseError("Provenance edition mismatch")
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


def default_release_notes(version: str, edition: str = "edge") -> str:
    product = "SentriFace Edge Flex" if edition == "flex" else "SentriFace Edge"
    setup = (
        "An administrator may replace recognition files or return to compatible previous files."
        if edition == "flex" else
        "The first successful activation protects this library. Keep the original files and usage details."
    )
    return (
        f"# {product} {version}\n\n"
        "Unsigned Commercial pilot prerelease for Windows x64. Bring your own licensed "
        f"face-recognition files. {setup}\n\n"
        "- Verify the installer against `SHA256SUMS.txt` before installing.\n"
        "- For an upgrade, verify a Safety Copy and use the compatible edition for this installation. "
        "Keep your current data directory and model files.\n"
        "- After recovery, supply the original recognition files, matching settings and usage details.\n"
        "- The LGPL corresponding-source archive in this release accompanies the installer.\n"
        "- Licence terms: `EULA.txt`. Third-party notices: `THIRD_PARTY_NOTICES.md`.\n\n"
        "Licensed by Suraj Singh. [Product](https://sentriface.in) | "
        "[Downloads](https://downloads.sentriface.in)\n"
    )


def verify_distribution_privacy(directory: Path, names: list[str]) -> None:
    """Check the exact public bundle, including compressed customer documentation."""
    try:
        for name in names:
            path = directory / name
            if path.suffix == ".zip":
                with zipfile.ZipFile(path) as archive:
                    for member in archive.infolist():
                        with archive.open(member) as source:
                            release_payload.check_public_content(member.filename, source)
            else:
                with path.open("rb") as source:
                    release_payload.check_public_content(name, source)
            if not names[0].startswith("SentriFaceEdgeFlex") and path.suffix in {".json", ".md", ".txt", ".sha256"}:
                text = path.read_text(encoding="utf-8-sig")
                if path.suffix == ".json":
                    text = json.dumps(json.loads(text))
                if re.search(r"edge[ -]?flex|\bflex\b|sentriface-edge-installers|owner-[0-9]+\.|engineering-provenance|suraj-singh12|sentri-face-edge", text, re.I):
                    raise ReleaseError("Customer metadata contains private archive information")
            if name.endswith(".provenance.json"):
                if {"branch", "tags_at_commit", "repository", "workflow"} & read_json(path).keys():
                    raise ReleaseError("Public provenance contains private checkout metadata")
    except (ValueError, zipfile.BadZipFile) as exc:
        raise ReleaseError(f"Distribution privacy check failed: {exc}") from exc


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
    edition: str


INSTALLER_ORIGIN = Destination("installers", "suraj-singh12/sentriface-edge-installers", True, "commercial")


def installer_origin(destinations: list[Destination]) -> Destination:
    if destinations != [INSTALLER_ORIGIN] or destinations[0].private is not True:
        raise ReleaseError("Expected only the approved private Commercial installer origin")
    return INSTALLER_ORIGIN


def load_destinations(root: Path = ROOT) -> list[Destination]:
    data = json.loads((root / DESTINATIONS).read_text(encoding="utf-8"))
    return [installer_origin([Destination(**item) for item in data["destinations"]])]


class GitHub:
    """Minimal GitHub REST client. The token is only ever sent to api/uploads.github.com."""

    def __init__(self, tokens: dict[str, str]):
        self._tokens = tokens

    def _call(self, repository: str, method: str, url: str, body: bytes | None = None,
              content_type: str = "application/json", accept: str = "application/vnd.github+json",
              *, expected_status: int | None = None, raw_response: bool = False) -> Any:
        if not url.startswith(("https://api.github.com/", "https://uploads.github.com/")):
            raise ReleaseError("Refusing to send a credential to an unexpected host")
        if method != "GET" and repository != INSTALLER_ORIGIN.repository:
            raise ReleaseError("Writes require the approved private installer origin")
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
        if raw_response or accept == "application/octet-stream":
            return data
        try:
            return json.loads(data) if data else {}
        except ValueError:
            raise ReleaseError(f"GitHub {method} for {repository} returned invalid JSON") from None

    def repository(self, repository: str) -> dict | None:
        return self._call(repository, "GET", f"https://api.github.com/repos/{repository}")

    def releases(self, repository: str) -> list[dict]:
        releases = []
        page = 1
        while True:
            batch = self._call(repository, "GET",
                               f"https://api.github.com/repos/{repository}/releases?per_page=100&page={page}",
                               expected_status=200)
            releases.extend(batch)
            if len(batch) < 100:
                return releases
            page += 1

    def qualification_artifacts(self, run_id: str) -> list[dict]:
        url = f"https://api.github.com/repos/{SOURCE_REPOSITORY}/actions/runs/{run_id}/artifacts?per_page=100"
        data = self._call(SOURCE_REPOSITORY, "GET", url, expected_status=200)
        if len(data["artifacts"]) != data["total_count"]:
            raise ReleaseError("Incomplete qualification inventory")
        return data["artifacts"]

    def qualification_zip(self, artifact_id: int) -> bytes:
        url = f"https://api.github.com/repos/{SOURCE_REPOSITORY}/actions/artifacts/{artifact_id}/zip"
        # Actions negotiates JSON for the redirect, then returns signed ZIP bytes.
        return self._call(SOURCE_REPOSITORY, "GET", url, expected_status=200, raw_response=True)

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


def require_source_tag(github: Any, repository: str, version: str, commit: str) -> None:
    tag = f"v{version}"
    tagged = github.tag_commit(repository, tag)
    if tagged != commit and tagged is not None:
        raise ReleaseError(f"Source tag {tag} does not point to the qualified release commit")


def require_private_origin(github: Any, destination: Destination) -> dict:
    installer_origin([destination])
    info = github.repository(destination.repository)
    if not info:
        raise ReleaseError("Installer repository does not exist or is not accessible")
    if str(info.get("full_name", "")).lower() != destination.repository.lower():
        raise ReleaseError("Installer repository identity does not match")
    if info.get("private") is not True or info.get("visibility", "private") != "private":
        raise ReleaseError("Installer repository must be private")
    if info.get("archived") or info.get("disabled"):
        raise ReleaseError("Installer repository is archived or disabled")
    return info


def preflight(github: Any, destinations: list[Destination], version: str, commit: str) -> dict[str, str]:
    destination = installer_origin(destinations)
    info = require_private_origin(github, destination)
    require_source_tag(github, SOURCE_REPOSITORY, version, commit)
    release = find_release(github, destination.repository, f"v{version}")
    if release is not None:
        if read_marker(release) != {"version": version, "commit": commit, "edition": "commercial"}:
            raise ReleaseError("Installer release belongs to a different revision or process")
        if release.get("draft") is False:
            if release.get("prerelease") is not True:
                raise ReleaseError("Installer origin already has a canonical release")
            return {destination.key: "published"}
    github.verify_release_write(destination.repository, info.get("default_branch") or "")
    return {destination.key: "draft" if release else "absent"}


def check_release_text(release: dict, directory: Path, version: str, commit: str) -> None:
    notes = (directory / "RELEASE-NOTES.md").read_text(encoding="utf-8")
    expected = notes + "\n" + marker(version, commit, "commercial")
    body = (release.get("body") or "").replace("\r\n", "\n").rstrip()
    if release.get("name") != f"SentriFace Edge {version}" or body != expected:
        raise ReleaseError("Release title or body differs from the qualified release notes")


def preserve_provenance(github: Any, directory: Path, version: str, commit: str,
                        private_file: Path | None = None) -> None:
    """Keep checkout evidence in a separate, permanently unpublished origin draft."""
    require_private_origin(github, INSTALLER_ORIGIN)
    repository = INSTALLER_ORIGIN.repository
    product = read_json(directory / "release-manifest.json").get("product", "edge")
    sidecar = directory / commercial_assets(version, product)[2]
    public = read_json(sidecar)
    if public.get("commit") != commit or public.get("version") != version:
        raise ReleaseError("Unexpected provenance revision")
    tag = "engineering-" + sha256(sidecar)
    title = "Private engineering provenance " + version
    body = "Permanent checkout evidence for " + commit + ". Never publish."
    name = "engineering-provenance.json"

    def validate(record: bytes) -> None:
        private = json.loads(record)
        if (not isinstance(private.pop("branch", None), str)
                or not isinstance(private.pop("tags_at_commit", None), list) or private != public):
            raise ReleaseError("Checkout evidence differs from the qualified provenance")

    if private_file:
        validate(private_file.read_bytes())
    draft = find_release(github, repository, tag)
    if not draft and private_file:
        draft = github.create_draft(repository, tag, title, body, None)
    if (not draft or draft.get("draft") is not True or draft.get("name") != title
            or draft.get("body") != body):
        raise ReleaseError("Missing or unexpected private engineering draft")
    if not draft["assets"] and private_file:
        github.upload(repository, draft, name, private_file)
        draft = find_release(github, repository, tag)
    if not draft or draft.get("draft") is not True or list(_uploaded(draft)) != [name] or len(draft["assets"]) != 1:
        raise ReleaseError("Incomplete private engineering evidence")
    held = github.download(repository, draft["assets"][0])
    validate(held)
    if private_file and held != private_file.read_bytes():
        raise ReleaseError("Stored checkout evidence differs from this build")


FORMAL_QA = {
    "qa-backend-Linux": ("backend", "linux"),
    "qa-backend-macOS": ("backend", "darwin"),
    "qa-backend-Windows": ("backend", "win32"),
    "qa-frontend-Linux": ("frontend", "linux"),
}


def check_qa_zip(data: bytes, filename: str, run_id: str, commit: str) -> str:
    match = re.fullmatch(r"(qa-[a-z]+-[a-zA-Z]+)(?:-attempt-([1-9][0-9]*))?\.zip", filename)
    if not match or match[1] not in FORMAL_QA:
        raise ReleaseError("Unexpected qualification report")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if archive.namelist().count("report.json") != 1 or "summary.md" not in archive.namelist():
                raise ReleaseError("Incomplete QA report")
            report = json.loads(archive.read("report.json"))
    except zipfile.BadZipFile as exc:
        raise ReleaseError("Invalid QA archive") from exc
    if ((report["repository"], report["run_id"], report["commit"], report["outcome"])
            != (SOURCE_REPOSITORY, run_id, commit, "PASS")
            or report["run_attempt"] != (match[2] or "1")
            or (report["check"], report["platform"]) != FORMAL_QA[match[1]]):
        raise ReleaseError("QA evidence does not match the formal run")
    return match[1]


def formal_reports(github: Any, run_id: str, commit: str, recover) -> dict[str, bytes]:
    # Failed-jobs-only retries may reuse a passing job from a previous attempt.
    reports = {}
    archived = None
    artifacts = github.qualification_artifacts(run_id)
    for name in FORMAL_QA:
        attempts = {}
        for item in artifacts:
            match = re.fullmatch(name + r"(?:-attempt-([1-9][0-9]*))?", item["name"])
            if match:
                attempts.setdefault(int(match[1] or 1), []).append(item)
        latest = attempts[max(attempts)] if attempts else []
        if len(latest) > 1:
            raise ReleaseError(f"Ambiguous formal evidence for {name}")
        if not latest or latest[0]["expired"]:
            if archived is None:
                archived = recover()
            filename = next(key for key in archived if key.startswith(name + ".") or key.startswith(name + "-"))
            data = archived[filename]
            if latest and (filename != latest[0]["name"] + ".zip"
                           or "sha256:" + hashlib.sha256(data).hexdigest() != latest[0]["digest"]):
                raise ReleaseError("Expired report differs from the retained evidence")
            reports[filename] = data
            continue
        artifact = latest[0]
        data = github.qualification_zip(int(artifact["id"]))
        if not data or "sha256:" + hashlib.sha256(data).hexdigest() != artifact["digest"]:
            raise ReleaseError("Formal QA archive digest mismatch")
        filename = artifact["name"] + ".zip"
        check_qa_zip(data, filename, run_id, commit)
        reports[filename] = data
    return reports


def qualification_body(commit: str, evidence: dict[str, bytes]) -> str:
    records = [f"{hashlib.sha256(data).hexdigest()}  {name}" for name, data in sorted(evidence.items())]
    return f"Source {commit}. Never publish.\n\n```\n" + "\n".join(records) + "\n```"


def preserve_qualification(github: Any, directory: Path, version: str, commit: str, run_id: str,
                           *, attempt: str | None = None) -> None:
    """Only formal staging writes. Publication verifies the private copy after Actions expiry."""
    if not re.fullmatch("[1-9][0-9]*", run_id):
        raise ReleaseError("Invalid qualification run")
    require_private_origin(github, INSTALLER_ORIGIN)
    repository = INSTALLER_ORIGIN.repository
    prefix = f"qualification-{version}-{run_id}-"
    manifest = directory / "release-manifest.json"
    title = f"Private qualification {version} · Windows x64 Commercial · run {run_id}"

    def recover() -> dict[str, bytes]:
        attempts = {}
        for item in github.releases(repository):
            match = re.fullmatch(re.escape(prefix) + "([1-9][0-9]*)", item["tag_name"])
            if match:
                number = int(match[1])
                if number in attempts:
                    raise ReleaseError("Ambiguous qualification attempt")
                attempts[number] = item
        inventory = None
        for number in sorted(attempts, reverse=True):
            item = attempts[number]
            body = item.get("body", "").replace("\r\n", "\n")
            if (item.get("draft") is not True or item.get("name") != title
                    or (inventory is not None and inventory != body)):
                raise ReleaseError("Unexpected qualification draft or inventory")
            # Only staging can recover past an interrupted upload. The complete
            # copy must attest to the same bytes as every interrupted attempt.
            if attempt is not None and len(_uploaded(item)) < len(FORMAL_QA) + 1:
                inventory = body
                continue
            held = read_qualification(github, item["tag_name"], title, manifest, run_id, commit)
            if inventory is not None and qualification_body(commit, held) != inventory:
                raise ReleaseError("Qualification inventory changed during recovery")
            return held
        raise ReleaseError("Missing permanent qualification evidence")

    if attempt is None:
        recover()
        return
    if not re.fullmatch("[1-9][0-9]*", attempt):
        raise ReleaseError("Invalid qualification attempt")
    reports = formal_reports(github, run_id, commit, recover)
    reports[manifest.name] = manifest.read_bytes()
    body = qualification_body(commit, reports)
    tag = prefix + attempt
    draft = find_release(github, repository, tag)
    if draft is None:
        draft = github.create_draft(repository, tag, title, body, None)
    if (draft.get("draft") is not True or draft.get("name") != title
            or draft.get("body", "").replace("\r\n", "\n") != body
            or draft.get("tag_name") != tag):
        raise ReleaseError("Unexpected qualification draft")
    with tempfile.TemporaryDirectory() as tmp:
        existing = {asset["name"] for asset in draft["assets"]}
        for name, data in reports.items():
            if name not in existing:
                path = Path(tmp) / name
                path.write_bytes(data)
                github.upload(repository, draft, name, path)
    if read_qualification(github, tag, title, manifest, run_id, commit) != reports:
        raise ReleaseError("Stored evidence differs from the original")


def read_qualification(github: Any, tag: str, title: str, manifest: Path, run_id: str,
                       commit: str) -> dict[str, bytes]:
    repository = INSTALLER_ORIGIN.repository
    draft = find_release(github, repository, tag)
    if (not draft or draft.get("draft") is not True or draft.get("name") != title
            or len(draft["assets"]) != len(FORMAL_QA) + 1):
        raise ReleaseError("Incomplete private qualification draft")
    assets = _uploaded(draft)
    if len(assets) != len(draft["assets"]) or manifest.name not in assets:
        raise ReleaseError("Incomplete qualification inventory")
    held = {}
    checks = set()
    for name, asset in assets.items():
        data = github.download(repository, asset)
        if not data or "sha256:" + hashlib.sha256(data).hexdigest() != asset["digest"]:
            raise ReleaseError("Private qualification digest mismatch")
        held[name] = data
        if name == manifest.name:
            if data != manifest.read_bytes():
                raise ReleaseError("Qualification manifest mismatch")
            continue
        checks.add(check_qa_zip(data, name, run_id, commit))
    if checks != set(FORMAL_QA):
        raise ReleaseError("Wrong qualification report set")
    if draft.get("body", "").replace("\r\n", "\n") != qualification_body(commit, held):
        raise ReleaseError("Stored evidence differs from the original")
    return held


def stage(github: Any, destination: Destination, version: str, commit: str, directory: Path,
          allowed: list[str]) -> dict[str, str]:
    """Stage exact bytes only in the private repository."""
    require_private_origin(github, destination)
    local = verify_asset_directory(directory, allowed, public=True)
    tag = f"v{version}"
    release = find_release(github, destination.repository, tag)
    if release is None:
        body = (directory / "RELEASE-NOTES.md").read_text(encoding="utf-8")
        release = github.create_draft(
            destination.repository, tag, f"SentriFace Edge {version}",
            body + "\n" + marker(version, commit, destination.edition) + "\n",
            None,
        )
    elif read_marker(release) != {"version": version, "commit": commit, "edition": destination.edition}:
        raise ReleaseError(f"{destination.repository} {tag} belongs to a different revision")
    check_release_text(release, directory, version, commit)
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


def owner_checkpoint(github: Any, edge: Path, version: str, commit: str, flex: Path | None = None,
                     approved_flex: str | None = None) -> None:
    """Pin the private Flex manifest to the exact approved Edge manifest, then read back both."""
    require_private_origin(github, INSTALLER_ORIGIN)
    if version in HISTORICAL_COMMERCIAL:
        raise ReleaseError("Historical configurable releases cannot become paired releases")
    repository = INSTALLER_ORIGIN.repository
    edge_hashes = verify_commercial(edge, version, commit)
    tag = "owner-" + version
    name = "SentriFace Edge Flex " + version
    prefix = f"Permanent owner archive. Never publish. {commit} {edge_hashes['release-manifest.json']} "
    names = commercial_assets(version, "flex")
    release = find_release(github, repository, tag)
    if flex is not None:
        hashes = verify_commercial(flex, version, commit, edition="flex")
        body = prefix + hashes["release-manifest.json"]
        if release is None:
            release = github.create_draft(repository, tag, name, body, None)
        if (release.get("draft") is not True or release.get("body") != body or release.get("name") != name
                or not set(_uploaded(release)) <= set(names)):
            raise ReleaseError("Owner archive belongs to another qualified pair")
        held = _uploaded(release)
        for asset in release["assets"]:
            if asset.get("state") == "starter" and asset["name"] in names:
                github.delete_asset(repository, asset)
        for filename in names:
            if filename not in held:
                github.upload(repository, release, filename, flex / filename)
        release = find_release(github, repository, tag)
    if (not release or release.get("draft") is not True or release.get("name") != name
            or set(_uploaded(release)) != set(names) or len(release["assets"]) != len(names)):
        raise ReleaseError("Missing or incomplete private Flex archive")
    with tempfile.TemporaryDirectory() as scratch:
        recovered = Path(scratch)
        for filename, asset in _uploaded(release).items():
            data = github.download(repository, asset)
            if asset.get("size") != len(data) or asset.get("digest") != "sha256:" + hashlib.sha256(data).hexdigest():
                raise ReleaseError("Private archive asset digest mismatch")
            (recovered / filename).write_bytes(data)
        hashes = verify_commercial(recovered, version, commit, edition="flex")
        if release.get("body") != prefix + hashes["release-manifest.json"]:
            raise ReleaseError("Owner archive differs from the qualified pair")
        if approved_flex is not None and hashes["release-manifest.json"] != approved_flex:
            raise ReleaseError("Owner archive differs from the approved Flex manifest")
        if hashes[names[0]] == edge_hashes[commercial_assets(version)[0]]:
            raise ReleaseError("Edition installers must be distinct")
        app = release_payload.APP
        if (read_json(edge / "release-manifest.json")["qualification"]["payload"][app]
                == read_json(recovered / "release-manifest.json")["qualification"]["payload"][app]):
            raise ReleaseError("Edition applications must be distinct")
        preserve_provenance(github, recovered, version, commit)


def plan_commercial(github: Any, destinations: list[Destination], version: str, commit: str) -> str:
    """Reuse a complete private checkpoint. Never rebuild over partial uploads."""
    destination = installer_origin(destinations)
    require_private_origin(github, destination)
    release = find_release(github, destination.repository, f"v{version}")
    if release is None:
        if version in HISTORICAL_COMMERCIAL:
            raise ReleaseError("A historical version cannot be rebuilt")
        if find_release(github, destination.repository, "owner-" + version):
            raise ReleaseError("Existing owner archive requires reconciliation before rebuilding")
        return "build"
    if read_marker(release) != {"version": version, "commit": commit, "edition": "commercial"}:
        raise ReleaseError("Installer checkpoint belongs to a different revision or process")
    names = commercial_assets(version)
    if set(_uploaded(release)) != set(names) or len(release["assets"]) != len(names):
        raise ReleaseError("Incomplete private checkpoint requires reconciliation before another build")
    return "recover"


def recover_commercial(github: Any, destinations: list[Destination], version: str, commit: str,
                       out: Path) -> dict[str, str]:
    destination = installer_origin(destinations)
    require_private_origin(github, destination)
    release = find_release(github, destination.repository, f"v{version}")
    if not release or read_marker(release) != {"version": version, "commit": commit, "edition": "commercial"}:
        raise ReleaseError("Missing or mismatched private checkpoint")
    assets = _uploaded(release)
    names = commercial_assets(version)
    if set(assets) != set(names) or len(release["assets"]) != len(names):
        raise ReleaseError("Incomplete private checkpoint")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ReleaseError(f"{out} must be empty")
    for name in names:
        (out / name).write_bytes(github.download(destination.repository, assets[name]))
    verified = verify_commercial(out, version, commit)
    if version not in HISTORICAL_COMMERCIAL:
        owner_checkpoint(github, out, version, commit)
    return verified


def verify_publication_metadata(release: dict, version: str, commit: str, edition: str, hashes: dict) -> None:
    marker_is_current = read_marker(release) == {"version": version, "commit": commit, "edition": edition}
    remote = {name: item.get("digest") for name, item in _uploaded(release).items()}
    if (not marker_is_current or release.get("prerelease") is not True
            or len(release["assets"]) != len(hashes)
            or remote != {name: f"sha256:{checksum}" for name, checksum in hashes.items()}):
        raise ReleaseError("Published release metadata differs from the verified draft")


def publish_commercial(github: Any, destinations: list[Destination], version: str, commit: str,
                       directory: Path, *, source_repository: str, approved_flex_manifest_sha256: str,
                       require_current=lambda: None) -> dict:
    destination = installer_origin(destinations)
    if source_repository != SOURCE_REPOSITORY:
        raise ReleaseError("Unexpected source repository")
    if not re.fullmatch(r"[a-f0-9]{64}", approved_flex_manifest_sha256):
        raise ReleaseError("The approved Flex manifest SHA-256 is required")
    verified = verify_commercial(directory, version, commit)
    verify_distribution_privacy(directory, commercial_assets(version))
    states = preflight(github, destinations, version, commit)
    require_current()
    stage(github, destination, version, commit, directory, commercial_assets(version))
    require_current()
    require_source_tag(github, source_repository, version, commit)
    require_private_origin(github, destination)
    release = find_release(github, destination.repository, f"v{version}")
    if not release or read_marker(release) != {"version": version, "commit": commit, "edition": "commercial"}:
        raise ReleaseError("Private checkpoint identity changed after staging")
    check_release_text(release, directory, version, commit)
    digests = {name: item.get("digest") for name, item in _uploaded(release).items()}
    if len(release["assets"]) != len(verified) or digests != {
        name: f"sha256:{value}" for name, value in verified.items()
    }:
        raise ReleaseError("Private checkpoint changed after staging")
    owner_checkpoint(github, directory, version, commit, approved_flex=approved_flex_manifest_sha256)
    require_current()
    if release.get("draft"):
        github.publish(destination.repository, release)
    final = find_release(github, destination.repository, f"v{version}")
    if final is None or final.get("draft"):
        raise ReleaseError("Commercial publication is incomplete. Resume the same revision.")
    check_release_text(final, directory, version, commit)
    verify_publication_metadata(final, version, commit, "commercial", verified)
    return {"version": version, "commit": commit, "edition": "commercial", "initial_states": states,
            "commercial_sha256": verified, "status": "PUBLISHED"}


def published_commercial_reference(github: Any, destinations: list[Destination], version: str,
                                   commit: str, out: Path) -> dict:
    destination = installer_origin(destinations)
    require_private_origin(github, destination)
    release = find_release(github, destination.repository, f"v{version}")
    if (not release or release.get("draft") is not False or release.get("prerelease") is not True
            or read_marker(release) != {"version": version, "commit": commit, "edition": "commercial"}):
        raise ReleaseError("Current Commercial release is not published at the private origin")
    require_source_tag(github, SOURCE_REPOSITORY, version, commit)
    sources = _uploaded(release)
    names = commercial_assets(version)
    if set(sources) != set(names) or len(release["assets"]) != len(names):
        raise ReleaseError("Published Commercial assets are incomplete")
    digests = {name: asset.get("digest") for name, asset in sources.items()}
    if any(not re.fullmatch(r"sha256:[a-f0-9]{64}", str(value)) for value in digests.values()):
        raise ReleaseError("Published Commercial assets lack GitHub digests")
    out.mkdir(parents=True, exist_ok=False)
    for name in (*commercial_assets(version)[:3], "dependency-inventory.json", "release-manifest.json"):
        contents = github.download(destination.repository, sources[name])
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


def remote_branch_head(repository: str, branch: str) -> str:
    result = subprocess.run(
        ["git", "ls-remote", f"https://github.com/{repository}.git", f"refs/heads/{branch}"],
        text=True, capture_output=True, timeout=120)
    return result.stdout.split()[0] if result.returncode == 0 and result.stdout.strip() else ""


# ---------------------------------------------------------------- command line

def _tokens(destinations: list[Destination], source_repository: str) -> dict[str, str]:
    destination = installer_origin(destinations)
    source = os.environ.get("GITHUB_TOKEN")
    publisher = os.environ.get("RELEASE_PUBLISH_TOKEN")
    if source_repository != SOURCE_REPOSITORY or not source or not publisher or source == publisher:
        raise ReleaseError("Separate source read and installer publication credentials are required")
    return {source_repository.lower(): source, destination.repository.lower(): publisher}


def _output(**values: str) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    for key, value in values.items():
        print(f"{key}={value}")
        if target:
            with open(target, "a", encoding="utf-8") as handle:
                handle.write(f"{key}={value}\n")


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
    # A failed-jobs-only rerun can retain the receipt of an earlier successful build job.
    receipts = {}
    for item in data["artifacts"]:
        match = re.fullmatch(r"commercial-release-receipt-([1-9][0-9]*)", item["name"])
        if match and not item["expired"]:
            receipts.setdefault(int(match[1]), []).append(item)
    if not receipts:
        return ""
    exact = receipts[max(receipts)]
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
        sub.add_argument("--edition", choices=("edge", "flex"), default="edge")
    for name in ("preflight", "stage", "recover", "publish"):
        sub = commands.add_parser(name)
        sub.add_argument("--commit", required=True)
        sub.add_argument("--source-repository", required=True)
        sub.add_argument("--commercial", type=Path, required=name != "preflight")
        if name == "stage":
            sub.add_argument("--private-provenance", type=Path)
            sub.add_argument("--owner-assets", type=Path)
        if name == "publish":
            sub.add_argument("--approved-manifest-sha256", required=True)
            sub.add_argument("--approved-flex-manifest-sha256", required=True)
            sub.add_argument("--run-id", required=True)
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
                                           formal=args.formal, rehearsal=args.rehearsal, edition=args.edition)
            if args.formal:
                if not args.rehearsal:
                    require_commercial_approvals(ROOT)
                verify_commercial(args.out, version, args.commit, rehearsal=args.rehearsal, edition=args.edition)
            print(f"Assembled Commercial {manifest['version']} for {manifest['commit']}")
            return 0

        destinations = load_destinations()
        if args.source_repository != SOURCE_REPOSITORY:
            raise ReleaseError("Unexpected source repository")
        require_commercial_approvals(ROOT)

        def require_current():
            require_release_head(args.source_repository, version, args.commit)

        require_current()
        github = GitHub(_tokens(destinations, args.source_repository))
        if args.command == "preflight":
            states = preflight(github, destinations, version, args.commit)
            print(json.dumps(states, indent=2))
            _output(commercial=plan_commercial(github, destinations, version, args.commit))
        elif args.command == "stage":
            verify_commercial(args.commercial, version, args.commit)
            names = commercial_assets(version)
            verify_distribution_privacy(args.commercial, names)
            require_source_tag(github, SOURCE_REPOSITORY, version, args.commit)
            if args.owner_assets:
                flex_private = ROOT / "dist/flex/windows-x64" / version / "private/engineering-provenance.json"
                preserve_provenance(github, args.owner_assets, version, args.commit, flex_private)
            owner_checkpoint(github, args.commercial, version, args.commit, args.owner_assets)
            preserve_provenance(github, args.commercial, version, args.commit, args.private_provenance)
            stage(github, installer_origin(destinations), version, args.commit, args.commercial, names)
            preserve_qualification(github, args.commercial, version, args.commit, os.environ["GITHUB_RUN_ID"],
                                   attempt=os.environ["GITHUB_RUN_ATTEMPT"])
            print("Private checkpoint manifest SHA-256:", sha256(args.commercial / "release-manifest.json"))
        elif args.command == "recover":
            recover_commercial(github, destinations, version, args.commit, args.commercial)
        elif args.command == "publish":
            require_reviewed_manifest(args.commercial, args.approved_manifest_sha256)
            preserve_provenance(github, args.commercial, version, args.commit)
            preserve_qualification(github, args.commercial, version, args.commit, args.run_id)
            result = publish_commercial(github, destinations, version, args.commit, args.commercial,
                                        source_repository=args.source_repository,
                                        approved_flex_manifest_sha256=args.approved_flex_manifest_sha256,
                                        require_current=require_current)
            print(json.dumps(result, indent=2))
        return 0
    except (ReleaseError, ValueError, TypeError, KeyError, IndexError, OSError, subprocess.SubprocessError) as exc:
        print(f"RELEASE STOPPED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
