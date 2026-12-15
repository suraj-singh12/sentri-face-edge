"""Plan engineering and release rehearsal from the complete tested Git diff."""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
from pathlib import Path

if __package__:
    from . import ci_packaging_scope as scope
    from .release_pipeline import RELEASE_REF_RE
else:
    import ci_packaging_scope as scope
    from release_pipeline import RELEASE_REF_RE

INTEGRATION = "refs/heads/v2-hardening-followups"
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
    if target == INTEGRATION and event in {"pull_request", "push"} and files:
        if files <= PROSE:
            return "docs", "none", False
        if files <= PROSE | TOOLS:
            return "tooling", "none", False

    rehearsal = any(p in REHEARSAL or p.startswith(
        ("packaging/compliance/", "packaging/lgpl/", "packaging/release/")
    ) for p in files)
    mode = scope.classify(paths, target, base)
    if not files or any(unknown(p) for p in files):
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


def validate_docs(paths):
    for name in sorted(set(paths) & PROSE):
        path = Path(name)
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular documentation file: {name}")
        content = path.read_text(encoding="utf-8")
        if not content.strip() or re.search(r"^(<<<<<<< |=======|>>>>>>> )", content, re.M):
            raise ValueError(f"Empty or unresolved documentation: {name}")
        for link in re.findall(r"\]\(([^\s)]+)\)", content):
            destination = link.split("#")[0]
            if destination and not re.match(r"[a-z]+:", destination, re.I):
                if not (path.parent / destination).exists():
                    raise ValueError(f"{name}: missing local link {destination}")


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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--target", required=True)
    args = parser.parse_args()
    base = args.base
    event = os.environ["GITHUB_EVENT_NAME"]
    try:
        if not re.fullmatch("[a-f0-9]{40}", base) or not args.target:
            raise ValueError("Missing comparison identity")
        git("merge-base", "--is-ancestor", base, "HEAD")
        paths = scope.changed_paths(base)
        if event == "push" and git("rev-parse", "HEAD^1") != base:
            raise ValueError("Batched or non-linear update")
        lane, mode, rehearsal = plan(paths, args.target, base, event)
        if lane != "full" and any(
            not git("ls-tree", ref, "--", path).startswith("100644 ")
            for path in paths for ref in (base, "HEAD")
        ):
            lane, mode, rehearsal = "full", "dual", True
    except (ValueError, SyntaxError, OSError, subprocess.CalledProcessError):
        print("Ambiguous comparison. Require full qualification.")
        paths = []
        lane, mode, rehearsal = "full", "dual", True

    if lane != "full":
        validate_docs(paths)
    if lane == "tooling" or REGISTER in paths:
        validate_register_change(base, args.target)
    candidate = git("rev-parse", "HEAD")
    if event == "pull_request" and args.target == INTEGRATION:
        pr = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["pull_request"]
        labels = {item["name"] for item in pr["labels"]}
        head = pr["head"]["sha"]
        if labels & {"packaging-acceptance", "release-validation"} and (
            git("rev-parse", head + "^{tree}") == git("rev-parse", "HEAD^{tree}")
        ):
            candidate = head
            if "release-validation" in labels:
                mode = "dual"
                rehearsal = True
            elif mode == "none":
                mode = "commercial"

    formal = event == "push" and RELEASE_REF_RE.fullmatch(args.target) is not None
    result = {"candidate": candidate, "lane": lane, "mode": mode, "rehearsal": str(rehearsal).lower(),
              "formal": str(formal).lower()}
    print(result)
    for key in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY"):
        with Path(os.environ[key]).open("a", encoding="utf-8") as output:
            for name, value in result.items():
                print(f"{name}={value}", file=output)


if __name__ == "__main__":
    main()
