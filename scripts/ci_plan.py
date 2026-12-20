"""Plan engineering and release rehearsal from the complete tested Git diff."""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import unicodedata
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import unquote, urlsplit

if __package__:
    from . import ci_packaging_scope as scope
    from .release_pipeline import RELEASE_REF_RE, SOURCE_REPOSITORY, VERSION_FILE
else:
    import ci_packaging_scope as scope
    from release_pipeline import RELEASE_REF_RE, SOURCE_REPOSITORY, VERSION_FILE

INTEGRATION = "refs/heads/v2-hardening-followups"
DEV = "refs/heads/dev"
LAYER_TARGETS = {DEV, "refs/heads/main"}
LAYER_EVENTS = {"pull_request", "push", "merge_group"}
LAYER_LANES = {"frontend", "backend", "both", "release-tooling", "frontend-tooling"}
COORDINATOR = {"scripts/release_cut.py", "tests/test_release_cut.py"}
FRONTEND_FILES = {"frontend/index.html", "frontend/eslint.config.js",
                  "tests/test_browser_smoke.py", "tests/test_browser_operator_flows.py"}
FRONTEND_PREFIXES = ("frontend/src/", "frontend/tests/", "frontend/public/",
                     "src/sentriface/ui_static/")
ACCEPTANCE_LABELS = {"packaging-acceptance", "release-validation"}
CAMPAIGN_DOCS = {
    "AGENTS.md",
    "docs/README.md",
    "docs/model-neutrality/DECISIONS.md",
    "docs/model-neutrality/EVIDENCE.md",
    "docs/model-neutrality/FINDINGS.md",
    "docs/model-neutrality/README.md",
    "docs/model-neutrality/ROADMAP.md",
    "docs/model-neutrality/STATUS.md",
    "docs/model-neutrality/WORKFLOW.md",
    "docs/ci-efficiency/README.md",
    "docs/ci-efficiency/STATUS.md",
}
DEV_SYNTHETIC_FIXTURES = {"tests/fixtures/ci-release-checkpoints.json"}
PROSE = {
    "docs/FEATURES_BY_TAB.md", "docs/UI_UX_DESIGN.md", "docs/AGENT_HANDOFF.md",
    "docs/PROJECT_OVERVIEW.md", "docs/README.md", "docs/RELEASE_PROCESS.md",
    "docs/ARCHITECTURE_EXPLANATION.md", "docs/DOMAIN_MODEL.md",
}
REGISTER = "packaging/compliance/approval-register.json"
# The first main promotion predates the register. Pin the reviewed #151 blob.
LEGACY_MAIN = "7e7b4a6434b5dca23afa587d340f4d15e04fcafa"
INITIAL_REGISTER = "a98e7f4e151e6bd8b5e6e7281d70ae092fb37383"
TOOLS = {REGISTER, "scripts/release_pipeline.py", "tests/test_release_pipeline.py"}
REHEARSAL = TOOLS | {
    "scripts/release_payload.py", ".github/workflows/release.yml", "scripts/build_lgpl_companion_source.py",
    "EULA.txt", "LICENSE", "THIRD_PARTY_NOTICES.md",
}


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


DOCUMENT_MEDIA = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".svg", ".pdf",
    ".drawio", ".mmd", ".mermaid", ".puml", ".excalidraw",
}
# These locations feed the product, workflows, distribution or qualification.
# In particular, release notes are read verbatim by assemble_commercial.
PROTECTED_PREFIXES = (
    ".github/actions/", ".github/workflows/", "docs/releases/", "docs/p14/",
    "frontend/public/", "src/sentriface/ui_static/", "installer/",
    "packaging/compliance/", "packaging/lgpl/", "packaging/release/", "qa-fixtures/",
)


def portable_path(path):
    # Linux accepts names that prevent Git for Windows from checking out the tree.
    return (path.isprintable() and not re.search(r'[<>:"\\|?*]', path)
            and not any(part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved()
                        or len(part.encode("utf-16-le")) > 510 for part in path.split("/")))


def documentation_path(path):
    name = path.casefold()
    if name.startswith(PROTECTED_PREFIXES) or name == "third_party_notices.md" or not portable_path(name):
        return False
    file = PurePosixPath(name)
    if file.suffix in {".md", ".markdown", ".mdown", ".rst"}:
        return True
    if name.startswith(("frontend/", "src/", "packaging/", "tests/", "models/")):
        return False
    return file.suffix in DOCUMENT_MEDIA and bool(
        {"docs", "documentation", "screenshots", "diagrams", "qa-evidence"} & set(file.parts[:-1])
    )


def regular_file_changes(base, paths):
    # Read the entire committed delta in one call, including both sides of moves.
    # Only an absent side or a non-executable regular blob is eligible.
    raw = subprocess.check_output([
        "git", "diff", "--raw", "-z", "--no-renames", "--ignore-submodules=none",
        "--no-ext-diff", base, "HEAD", "--",
    ])
    entries = raw.split(b"\0")
    if len(entries) != 2 * len(paths) + 1 or entries[-1]:
        return False
    for index, path in enumerate(paths):
        header, filename = entries[2 * index:2 * index + 2]
        old, new, _, _, status = header.removeprefix(b":").split()
        if filename != os.fsencode(path) or (old, new, status) not in {
            (b"100644", b"100644", b"M"),
            (b"000000", b"100644", b"A"),
            (b"100644", b"000000", b"D"),
        }:
            return False
        # setuptools reads the root README as UTF-8 for package metadata.
        if path == "README.md":
            if status == b"D":
                return False
            try:
                subprocess.check_output(["git", "show", "HEAD:README.md"]).decode("utf-8")
            except UnicodeDecodeError:
                return False
    return bool(paths)


def layer_plan(files, base):
    """Return a narrower route only when every non-document path is understood.

    Preserve the existing native/installed contracts and protected release
    inputs. The classifier's main-promotion default does not apply to a
    verified layer-only delta; exact formal releases still use the full lane.
    """
    layers = set()
    backend = []
    for path in sorted(files):
        if not portable_path(path):
            return None
        if documentation_path(path):
            continue
        if path in COORDINATOR:
            layers.add("release-tooling")
        elif path in FRONTEND_FILES or path.startswith(FRONTEND_PREFIXES):
            layers.add("frontend")
        elif (path.startswith(("src/sentriface/", "tests/test_"))
              and path.endswith(".py") and path not in REHEARSAL
              and path != "tests/test_ci_release_checkpoints.py"):
            backend.append(path)
            layers.add("backend")
        else:
            return None
    if not layers or scope.classify(backend, DEV, base) != "none":
        return None
    if "backend" in layers:
        # The backend pytest suite also collects the coordinator's unittest cases.
        return ("both" if "frontend" in layers else "backend"), "none", False
    if "frontend" in layers:
        return ("frontend-tooling" if "release-tooling" in layers else "frontend"), "none", False
    return "release-tooling", "none", False


def plan(paths, target, base, event):
    files = set(paths)
    if (event in {"pull_request", "push", "merge_group"} and files
            and all(map(documentation_path, files))):
        return "docs", "none", False
    if target == DEV and event in {"pull_request", "push"} and files:
        # Only non-executable synthetic fixture inputs. Production release
        # code, approvals, payloads and fixture configuration remain full.
        if files <= CAMPAIGN_DOCS | DEV_SYNTHETIC_FIXTURES:
            return "tooling", "none", False
    if target == INTEGRATION and event in {"pull_request", "push"} and files:
        if files <= PROSE | TOOLS:
            return "tooling", "none", False
    if target in LAYER_TARGETS and event in LAYER_EVENTS:
        if not all(map(portable_path, files)):
            return "full", "dual", False
        selected = layer_plan(files, base)
        if selected is not None:
            return selected

    rehearsal = any(p in REHEARSAL or p.startswith(
        ("packaging/compliance/", "packaging/lgpl/", "packaging/release/")
    ) for p in files)
    mode = scope.classify(paths, target, base)
    unknown_candidates = files - CAMPAIGN_DOCS if target == DEV else files
    if not files or any(unknown(p) for p in unknown_candidates):
        mode = "dual"
    if mode == "none" and rehearsal:
        mode = "commercial"
    return "full", mode, rehearsal


def unknown(path):
    if path in PROSE | REHEARSAL | scope.COMMERCIAL_FILES | scope.DUAL_FILES:
        return False
    if path.startswith(scope.COMMERCIAL_PREFIXES + scope.DUAL_PREFIXES):
        return False
    if path in scope.SHARED_CONTRACTS:
        return False
    return not path.startswith(("frontend/src/", "frontend/tests/", "src/sentriface/ui_static/",
                                "tests/test_", "qa-evidence/")) and path not in {
        "src/sentriface/engine.py", "src/sentriface/api_payloads.py",
        "src/sentriface/identity_service.py", "src/sentriface/storage/sqlite_world.py",
        "scripts/benchmark_world_v2.py",
    }


class DocumentationHtml(HTMLParser):
    """Read links and anchors from rendered markup without executing it."""

    HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__()
        self.anchors = set()
        self.links = []
        self.headings = set()
        self.heading = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if attributes.get("id"):
            self.anchors.add(attributes["id"])
        if tag == "a":
            if attributes.get("name"):
                self.anchors.add(attributes["name"])
            # cmark-gfm generates these navigation links, including encoded IDs.
            if attributes.get("href") and {"data-footnote-ref", "data-footnote-backref"}.isdisjoint(attributes):
                self.links.append(attributes["href"])
        elif tag == "img" and attributes.get("src"):
            self.links.append(attributes["src"])
        elif tag in self.HEADING_TAGS:
            self.heading = []

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag not in self.HEADING_TAGS or self.heading is None:
            return
        title = " ".join("".join(self.heading).splitlines()).strip().lower()
        slug = "".join(char for char in title if char in " _-" or unicodedata.category(char)[0] in "LMN")
        slug = slug.replace(" ", "-")
        name = slug
        suffix = 0
        while name in self.headings:
            suffix += 1
            name = f"{slug}-{suffix}"
        self.headings.add(name)
        self.heading = None


def markdown_metadata(content):
    from cmarkgfm import Options, github_flavored_markdown_to_html

    # Preserve explicit HTML anchors as data for HTMLParser.
    options = Options.CMARK_OPT_FOOTNOTES | Options.CMARK_OPT_UNSAFE
    html = DocumentationHtml()
    html.feed(github_flavored_markdown_to_html(content, options=options))
    html.close()
    return html.headings | html.anchors, html.links


def validate_docs(paths, allowed=PROSE, *, sections=False):
    anchors = {}
    root = Path.cwd().resolve()
    for name in sorted(set(paths) & allowed):
        path = Path(name)
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular documentation file: {name}")
        content = path.read_text(encoding="utf-8")
        if not content.strip() or re.search(r"^(<<<<<<< |=======|>>>>>>> )", content, re.M):
            raise ValueError(f"Empty or unresolved documentation: {name}")
        if sections:
            _, links = markdown_metadata(content)
        else:
            links = re.findall(r"\]\(([^\s)]+)\)", content)
        for link in links:
            if sections:
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                destination, fragment = unquote(url.path), unquote(url.fragment)
            else:
                destination, _, fragment = link.partition("#")
                if re.match(r"[a-z]+:", destination, re.I):
                    continue
            if sections and url.path.startswith("/"):
                target = root / destination.lstrip("/")
            else:
                target = path.parent / destination if destination else path
            if sections:
                if fragment and target.is_dir():
                    target = target / "README.md"
                    if fragment == "readme":
                        fragment = ""
                target = target.resolve()
                if not target.is_relative_to(root):
                    raise ValueError(f"{name}: local link leaves the repository: {link}")
            if not target.exists():
                raise ValueError(f"{name}: missing local link {destination}")
            if sections and fragment and target.suffix.lower() == ".md":
                if target not in anchors:
                    anchors[target], _ = markdown_metadata(target.read_text(encoding="utf-8"))
                if fragment not in anchors[target]:
                    raise ValueError(f"{name}: missing local section {link}")


def validate_register(previous, current):
    if current["contract"] != "sentriface.release-approval-register" or current["contract_version"] != 1:
        raise ValueError("Unknown approval register")
    required = {item["id"] for item in previous["items"] if item["release_blocking"]}
    seen = set()
    for item in current["items"]:
        key = item["id"]
        if not key or key in seen or type(item["release_blocking"]) is not bool:
            raise ValueError("Invalid approval identity or blocking flag")
        seen.add(key)
        if item["release_blocking"]:
            required.discard(key)
        if item["status"] == "approved":
            datetime.date.fromisoformat(item["approved_on"])
            if not item["approved_by"].strip():
                raise ValueError("Missing approver")
        elif item["status"] not in {"pending", "not-run"}:
            raise ValueError("Unknown approval state")
    if required:
        raise ValueError("Missing or downgraded blocking approval")


def validate_register_change(base, target):
    previous = f"{base}:{REGISTER}"
    if base == LEGACY_MAIN and target == "refs/heads/main":
        if git("ls-tree", "HEAD", "--", REGISTER) != f"100644 blob {INITIAL_REGISTER}\t{REGISTER}":
            raise ValueError("Expected the reviewed initial approval register")
        previous = INITIAL_REGISTER
    validate_register(json.loads(git("show", previous)),
                      json.loads(Path(REGISTER).read_text(encoding="utf-8")))


def pr_head(base, payload, checkout, target):
    pr = payload["pull_request"]
    head = pr["head"]["sha"]
    if ("refs/heads/" + pr["base"]["ref"] != target or pr["base"]["sha"] != base
            or not re.fullmatch("[a-f0-9]{40}", base)
            or not re.fullmatch("[a-f0-9]{40}", head)
            or checkout != os.environ["GITHUB_SHA"]
            or git("show", "-s", "--format=%P", "HEAD").split() != [base, head]):
        raise ValueError("Unexpected pull request checkout or parents")
    return head


def dev_label_candidate(base, payload, checkout):
    """Select one producer for equivalent live PR trees in the same repository."""
    try:
        if payload["action"] not in {"opened", "synchronize", "reopened"}:
            return None
        pr = payload["pull_request"]
        if (pr["head"]["repo"]["full_name"] != SOURCE_REPOSITORY
                or pr["base"]["repo"]["full_name"] != SOURCE_REPOSITORY
                or not ACCEPTANCE_LABELS.intersection(item["name"] for item in pr["labels"])):
            return None
        head = pr_head(base, payload, checkout, DEV)
        if git("rev-parse", head + "^{tree}") == git("rev-parse", "HEAD^{tree}"):
            return head
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        return None
    return None



def native_shadow_scope(paths, base, event, lane, mode):
    """Report candidate scope only. The backend matrix always runs in full."""
    if (event not in {"pull_request", "push"} or lane != "full" or mode != "none" or not paths
            or not all(path.startswith(("frontend/src/", "frontend/tests/")) for path in paths)):
        return "full"
    try:
        # Both Git modes and the raw change status distinguish ordinary
        # regular-file edits from adds, deletes, renames and permission changes.
        diff = git("diff", "--raw", "--no-renames", base, "HEAD", "--", *paths)
    except (OSError, subprocess.CalledProcessError):
        return "full"
    entries = diff.splitlines()
    if len(entries) == len(paths) and all(
        re.match(r":100644 100644 [a-f0-9]+ [a-f0-9]+ M\t", line) for line in entries
    ):
        return "eligible-frontend"
    return "full"


def verified_paths(base, target, event, payload, checkout):
    if (not re.fullmatch("[a-f0-9]{40}", base) or not target.startswith("refs/heads/")
            or checkout != os.environ["GITHUB_SHA"]):
        raise ValueError("Missing comparison identity")
    if event == "pull_request":
        pr_head(base, payload, checkout, target)
    elif event == "merge_group":
        group = payload["merge_group"]
        if (group["base_sha"], group["head_sha"], group["base_ref"]) != (base, checkout, target):
            raise ValueError("Unexpected merge group")
    elif event == "push":
        if (payload["after"], payload["ref"]) != (checkout, target):
            raise ValueError("Unexpected push")
    else:
        raise ValueError("Unknown comparison event")
    git("merge-base", "--is-ancestor", base, "HEAD")
    return scope.changed_paths(base)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--label-dedup", action="store_true")
    parser.add_argument("--route-only", action="store_true", help="Leave Markdown rendering to local review")
    args = parser.parse_args()
    base = args.base
    event = os.environ["GITHUB_EVENT_NAME"]
    dev = args.target == DEV
    candidate = git("rev-parse", "HEAD")
    payload = {}
    paths = None
    reason = "full-engineering-diff"
    try:
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        if event == "push":
            if payload["before"] != base:
                raise ValueError("Unexpected push base")
            # GitHub sends a null before SHA when the release ref is created.
            # Release cuts have an independent, mandatory main baseline.
            if base == "0" * 40 and payload.get("created") and RELEASE_REF_RE.fullmatch(args.target):
                base = git("rev-parse", "origin/main")
        paths = verified_paths(base, args.target, event, payload, candidate)
        lane, mode, rehearsal = plan(paths, args.target, base, event)
        if lane == "docs":
            if regular_file_changes(base, paths):
                reason = "verified-documentation"
            else:
                lane, mode, rehearsal = "full", "dual", True
                reason = "unsafe-document-change"
        elif lane in LAYER_LANES:
            # Added/deleted regular source is eligible. Symlinks, executable
            # modes and incomplete coordinator/test pairs never narrow CI.
            if (regular_file_changes(base, paths)
                    and (not COORDINATOR.intersection(paths) or all(
                        git("ls-tree", "HEAD", "--", path).startswith("100644 blob ")
                        for path in COORDINATOR))):
                reason = "verified-layer-diff"
            else:
                lane, mode, rehearsal = "full", "dual", True
                reason = "unsafe-layer-change"
        elif lane == "tooling":
            reason = "synthetic-release-fixtures" if dev else "legacy-release-tooling"
        if lane == "tooling" and any(
            not git("ls-tree", ref, "--", path).startswith("100644 ")
            for path in paths for ref in (base, "HEAD")
        ):
            lane, mode, rehearsal = "full", "dual", True
            reason = "added-deleted-or-nonregular-file"
    except (KeyError, TypeError, ValueError, SyntaxError, OSError, subprocess.CalledProcessError):
        print("Ambiguous comparison. Require full qualification.")
        lane, mode, rehearsal = "full", "dual", True
        reason = "unverified-comparison"
        paths = None

    if args.label_dedup:
        shared = False
        if paths is not None and event == "pull_request":
            if lane == "docs":
                shared = True
            elif dev:
                shared = bool(dev_label_candidate(base, payload, candidate))
            elif args.target == INTEGRATION and payload["action"] != "labeled":
                head = payload["pull_request"]["head"]["sha"]
                shared = git("rev-parse", head + "^{tree}") == git("rev-parse", "HEAD^{tree}")
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
            print(f"separate={str(not shared).lower()}", file=output)
        return

    # Keep release checks tied to the verified scope before labels promote
    # engineering coverage or change the Windows acceptance producer.
    release_cli = lane == "tooling"
    if not dev:
        if lane != "full" and not args.route_only:
            validate_docs(paths)
        if release_cli or REGISTER in (paths or []):
            validate_register_change(base, args.target)

    # Explicit acceptance requests require both engineering suites even
    # when the separate exact-head workflow owns Windows acceptance.
    # Keep verified documentation exempt; installer producer dedup is
    # independent of engineering coverage.
    labels = set()
    if event == "pull_request" and paths is not None:
        labels = {item["name"] for item in payload["pull_request"].get("labels", [])}
        if labels & ACCEPTANCE_LABELS and lane != "docs":
            lane = "full"
            reason = "explicit-acceptance-label"

    head = None
    if event == "pull_request" and dev:
        head = dev_label_candidate(base, payload, candidate)
    elif event == "pull_request" and args.target == INTEGRATION and paths is not None:
        pr = payload["pull_request"]
        pr_head = pr["head"]["sha"]
        if labels & ACCEPTANCE_LABELS and git("rev-parse", pr_head + "^{tree}") == git("rev-parse", "HEAD^{tree}"):
            head = pr_head
    if head and lane != "docs" and paths is not None:
        candidate = head
        lane = "full"
        reason = "explicit-acceptance-label"
        if "release-validation" in labels:
            mode = "dual"
            rehearsal = True
        elif mode == "none":
            mode = "commercial"

    # A refresh can bring in main's code without editing the version. Compare
    # separately so stale main ancestry cannot discard the verified push delta
    # used for register validation and documentation routing.
    formal = False
    if (event == "push" and RELEASE_REF_RE.fullmatch(args.target)
            and paths and reason == "full-engineering-diff"):
        try:
            main_head = git("rev-parse", "origin/main")
            git("merge-base", "--is-ancestor", main_head, "HEAD")
            formal = (scope.changed_paths(main_head) == [VERSION_FILE]
                      and git("ls-tree", "HEAD", "--", VERSION_FILE).startswith("100644 blob "))
        except (OSError, subprocess.CalledProcessError):
            mode, rehearsal = "dual", True
            reason = "unverified-release-baseline"

    result = {"candidate": candidate, "lane": lane, "mode": mode, "rehearsal": str(rehearsal).lower(),
              "formal": str(formal).lower(), "release-cli": str(release_cli).lower()}
    if dev:
        result["native-shadow"] = native_shadow_scope(paths, base, event, lane, mode)
    # The log is a routing observation. The scope job conclusion and
    # downstream check conclusions remain the acceptance authority.
    print("CI_ROUTE " + json.dumps({
        **result, "schema_version": 1, "reason": reason, "event": event,
        "tested_tree": git("rev-parse", "HEAD^{tree}"),
        "base": base if re.fullmatch(r"[a-f0-9]{40}", base) else None,
        "changed_path_count": len(paths) if paths is not None else None,
    }, sort_keys=True))
    for key in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY"):
        with Path(os.environ[key]).open("a", encoding="utf-8") as output:
            for name, value in result.items():
                print(f"{name}={value}", file=output)

    if dev:
        if paths is None:
            # Preserve the full job plan, but never attest an unverified register delta.
            raise ValueError("Cannot validate dev approval-register changes without a verified comparison")
        if not args.route_only:
            validate_docs([p for p in paths if Path(p).exists()], CAMPAIGN_DOCS, sections=True)
        if REGISTER in paths:
            if not git("ls-tree", "HEAD", "--", REGISTER).startswith("100644 blob "):
                raise ValueError("Expected a regular approval register")
            validate_register_change(base, args.target)


if __name__ == "__main__":
    main()
