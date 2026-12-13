import json
from pathlib import Path

import pytest

from scripts import ci_plan as planner
from scripts.ci_private_acceptance import verify


@pytest.mark.parametrize("paths,lane,mode,rehearsal", [
    (["docs/FEATURES_BY_TAB.md"], "docs", "none", False),
    (["docs/RELEASE_PROCESS.md", *planner.TOOLS], "tooling", "none", False),
    (["scripts/release_pipeline.py"], "tooling", "none", False),
    (["scripts/release_pipeline.py", "frontend/src/view.jsx"], "full", "commercial", True),
    ([".github/workflows/release.yml"], "full", "dual", True),
    (["packaging/lgpl/sources.json"], "full", "dual", True),
    (["docs/p14/P14_RELEASE_ACCEPTANCE.md"], "full", "dual", False),
    (["installer/test.iss", planner.REGISTER], "full", "dual", True),
    (["src/sentriface/licensing/new.py"], "full", "dual", False),
    (["src/sentriface/recovery.py"], "full", "dual", False),
    (["src/sentriface/offline_guard.py"], "full", "commercial", False),
    (["frontend/src/app.jsx"], "full", "none", False),
    (["docs/README.md", "unknown"], "full", "dual", False),
    (["Docs/README.md"], "full", "dual", False),
    ([], "full", "dual", False),
])
def test_plan(paths, lane, mode, rehearsal):
    assert planner.plan(paths, planner.INTEGRATION, "base", "pull_request") == (lane, mode, rehearsal)


def test_protected_targets_keep_full_checks():
    for target in ("refs/heads/main", "refs/heads/release-2.0.0"):
        assert planner.plan(["docs/README.md"], target, "base", "push")[:2] == ("full", "commercial")
    assert planner.plan(["docs/README.md"], planner.INTEGRATION, "base", "merge_group")[0] == "full"


def test_register_cannot_lose_blockers():
    register = json.loads(Path(planner.REGISTER).read_text())
    planner.validate_register(register, register)
    with pytest.raises(ValueError):
        planner.validate_register(register, dict(register, items=[]))


def test_private_receipt():
    receipt = dict(commit="a" * 40, tree="b" * 40, scope="dual", status="PASS", run_id="123",
                   attempt="1", lifecycle_sha256="c" * 64,
                   repository="suraj-singh12/sentriface-edge-research-installers")
    verify(receipt, receipt["commit"], receipt["tree"])
    for key in receipt:
        with pytest.raises(ValueError):
            verify(dict(receipt, **{key: "wrong"}), receipt["commit"], receipt["tree"])
