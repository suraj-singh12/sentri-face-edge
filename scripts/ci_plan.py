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
from pathlib import Path
from urllib.parse import unquote, urlsplit

if __package__:
    from . import ci_packaging_scope as scope
    from .release_pipeline import RELEASE_REF_RE, SOURCE_REPOSITORY
else:
    import ci_packaging_scope as scope
    from release_pipeline import RELEASE_REF_RE, SOURCE_REPOSITORY

INTEGRATION = "refs/heads/v2-hardening-followups"
DEV = "refs/heads/dev"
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


def plan(paths, target, base, event):
    files = set(paths)
    if target == DEV and event in {"pull_request", "push"} and files:
        if files <= CAMPAIGN_DOCS:
            return "docs", "none", False
        # Only non-executable synthetic fixture inputs. Production release
        # code, approvals, payloads and fixture configuration remain full.
        if files <= CAMPAIGN_DOCS | DEV_SYNTHETIC_FIXTURES:
            return "tooling", "none", False
    if target == INTEGRATION and event in {"pull_request", "push"} and files:
        if files <= PROSE:
            return "docs", "none", False
        if files <= PROSE | TOOLS:
            return "tooling", "none", False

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


def dev_pr_head(base, payload, checkout):
    pr = payload["pull_request"]
    head = pr["head"]["sha"]
    if (pr["base"]["ref"] != "dev" or pr["base"]["sha"] != base
            or not re.fullmatch("[a-f0-9]{40}", base)
            or not re.fullmatch("[a-f0-9]{40}", head)
            or checkout != os.environ["GITHUB_SHA"]
            or git("show", "-s", "--format=%P", "HEAD").split() != [base, head]):
        raise ValueError("Unexpected dev pull request checkout or parents")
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
        head = dev_pr_head(base, payload, checkout)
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--label-dedup", action="store_true")
    args = parser.parse_args()
    base = args.base
    event = os.environ["GITHUB_EVENT_NAME"]
    dev = args.target == DEV
    candidate = git("rev-parse", "HEAD")
    payload = {}
    if event == "pull_request" and (dev or args.target == INTEGRATION):
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    if args.label_dedup:
        shared = event == "pull_request" and dev and dev_label_candidate(base, payload, candidate)
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
            print(f"separate={str(not shared).lower()}", file=output)
        if shared:
            print(f"Ordinary CI owns matching exact PR head {shared}.")
        return

    paths = None
    reason = "full-engineering-diff"
    try:
        if not re.fullmatch("[a-f0-9]{40}", base) or not args.target:
            raise ValueError("Missing comparison identity")
        if dev and candidate != os.environ["GITHUB_SHA"]:
            raise ValueError("Checkout does not match the event")
        if dev and event == "pull_request":
            dev_pr_head(base, payload, candidate)
        git("merge-base", "--is-ancestor", base, "HEAD")
        if event == "push" and git("rev-parse", "HEAD^1") != base:
            raise ValueError("Batched or non-linear update")
        paths = scope.changed_paths(base)
        lane, mode, rehearsal = plan(paths, args.target, base, event)
        if lane == "docs":
            reason = "reviewed-documentation"
        elif lane == "tooling":
            reason = "synthetic-release-fixtures" if dev else "legacy-release-tooling"
        if lane != "full" and any(
            not git("ls-tree", ref, "--", path).startswith("100644 ")
            for path in paths for ref in (base, "HEAD")
        ):
            lane, mode, rehearsal = "full", "dual", True
            reason = "added-deleted-or-nonregular-file"
    except (KeyError, TypeError, ValueError, SyntaxError, OSError, subprocess.CalledProcessError):
        print("Ambiguous comparison. Require full qualification.")
        lane, mode, rehearsal = "full", "dual", True
        reason = "unverified-comparison"
        if dev:
            paths = None

    if not dev:
        if lane != "full":
            validate_docs(paths)
        if lane == "tooling" or REGISTER in (paths or []):
            validate_register_change(base, args.target)
    head = None
    if event == "pull_request" and dev:
        head = dev_label_candidate(base, payload, candidate)
    elif event == "pull_request" and args.target == INTEGRATION:
        pr = payload["pull_request"]
        labels = {item["name"] for item in pr["labels"]}
        pr_head = pr["head"]["sha"]
        if labels & ACCEPTANCE_LABELS and git("rev-parse", pr_head + "^{tree}") == git("rev-parse", "HEAD^{tree}"):
            head = pr_head
    if head and reason != "unverified-comparison":
        candidate = head
        reason = "explicit-acceptance-label"
        labels = {item["name"] for item in payload["pull_request"]["labels"]}
        if "release-validation" in labels:
            mode = "dual"
            rehearsal = True
        elif mode == "none":
            mode = "commercial"

    formal = event == "push" and RELEASE_REF_RE.fullmatch(args.target) is not None
    result = {"candidate": candidate, "lane": lane, "mode": mode, "rehearsal": str(rehearsal).lower(),
              "formal": str(formal).lower()}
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
        validate_docs(paths, CAMPAIGN_DOCS, sections=True)
        if REGISTER in paths:
            if not git("ls-tree", "HEAD", "--", REGISTER).startswith("100644 blob "):
                raise ValueError("Expected a regular approval register")
            validate_register_change(base, args.target)


if __name__ == "__main__":
    main()
