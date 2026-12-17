#!/usr/bin/env python3
"""Sanitized, read-only GitHub settings snapshot for CI.3/CI.4.

This observer never grants reuse authorization. Existing CI determines
qualification, and starts a fresh build for dev packaging changes.
"""
from datetime import datetime, timezone
import json
import subprocess

REPO = "suraj-singh12/sentri-face-edge"


def api(endpoint):
    return json.loads(subprocess.check_output(
        ["gh", "api", "/".join(part for part in ("repos", REPO, endpoint) if part)], text=True, timeout=30,
    ))


def main():
    repo = api("")
    dev = api("branches/dev")
    rules = api("rules/branches/dev?per_page=100")
    release = api("environments/release")
    policies = api("environments/release/deployment-branch-policies?per_page=100")
    if policies["total_count"] != len(policies["branch_policies"]):
        raise ValueError("Incomplete deployment branch policy response")
    print(json.dumps({
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "repository": REPO,
        "visibility": repo["visibility"],
        "dev_sha": dev["commit"]["sha"],
        "dev_protected": dev["protected"],
        "dev_effective_rule_types": sorted(item["type"] for item in rules),
        "release_environment_rule_types": sorted(rule["type"] for rule in release["protection_rules"]),
        "release_branch_policy": release["deployment_branch_policy"],
        "release_branch_patterns": sorted(
            policy["name"] for policy in policies["branch_policies"] if policy["type"] == "branch"
        ),
        "authorization": "observation-only",
        "reuse_on_dev": "fresh-qualification-retained",
    }, indent=2))


if __name__ == "__main__":
    main()
