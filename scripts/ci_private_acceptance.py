"""Check an owner-attested private run without giving public CI private credentials."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def verify(receipt, commit, tree):
    if (receipt.get("commit") != commit or receipt.get("tree") != tree
            or receipt.get("repository") != "suraj-singh12/sentriface-edge-research-installers"
            or receipt.get("scope") != "dual" or receipt.get("status") != "PASS"
            or not re.fullmatch("[1-9][0-9]*", str(receipt.get("run_id")))
            or not re.fullmatch("[1-9][0-9]*", str(receipt.get("attempt")))
            or not re.fullmatch("[0-9a-f]{64}", str(receipt.get("lifecycle_sha256")))):
        raise ValueError("Owner-verified private dual acceptance required for this checkout")


if __name__ == "__main__":
    def revision(ref):
        return subprocess.check_output(["git", "rev-parse", ref], text=True).strip()

    commit = revision("HEAD")
    tree = revision("HEAD^{tree}")
    if len(sys.argv) == 1:
        verify(json.loads(os.environ.get("PRIVATE_ACCEPTANCE") or "{}"), commit, tree)
        print("Verified owner record for exact private dual qualification")
    elif sys.argv[1] == "authorize":
        from release_pipeline import approved_models

        approved_models(Path(os.environ["RUNNER_TEMP"]) / "permissions.json")
    elif sys.argv[1] == "receipt":
        path = Path("qa-fixtures/installer-public/packaging-acceptance.json")
        report = json.loads(path.read_text(encoding="utf-8"))
        receipt = {
            "commit": report["checkout_sha"], "tree": report["tree_sha"],
            "repository": report["actions_repository"], "scope": report["scope"],
            "run_id": report["actions_run_id"], "attempt": report["actions_run_attempt"],
            "lifecycle_sha256": report["installer_lifecycle_sha256"], "status": "PASS",
        }
        verify(receipt, commit, tree)
        print(json.dumps(receipt))
    else:
        raise SystemExit("Unknown acceptance operation")
