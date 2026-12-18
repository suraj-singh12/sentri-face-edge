"""Synthetic Actions conclusions that cannot qualify a release checkpoint."""
import json
from pathlib import Path

import pytest

from scripts import release_pipeline

FIXTURE = Path(__file__).with_name("fixtures") / "ci-release-checkpoints.json"
TERMINAL_CASES = json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_checkpoint_fixture_retains_distinct_failure_cases():
    assert isinstance(TERMINAL_CASES, list)
    assert all(isinstance(conclusion, str) for conclusion in TERMINAL_CASES)
    assert len(set(TERMINAL_CASES)) == len(TERMINAL_CASES)
    assert {"action_required", "cancelled", "neutral", "skipped", "stale", "timed_out"} <= set(TERMINAL_CASES)


@pytest.mark.parametrize("conclusion", TERMINAL_CASES)
def test_terminal_non_success_cannot_supply_release_artifacts(conclusion):
    def fetch(command, *, timeout):
        assert command[-1] == f"repos/{release_pipeline.SOURCE_REPOSITORY}/actions/runs/99"
        return json.dumps({
            "path": ".github/workflows/ci.yml",
            "head_repository": {"full_name": release_pipeline.SOURCE_REPOSITORY},
            "event": "push",
            "head_branch": "release-3.1.4",
            "head_sha": "a" * 40,
            "status": "completed",
            "conclusion": conclusion,
        })

    with pytest.raises(release_pipeline.ReleaseError, match="successful formal CI"):
        release_pipeline.publication_checkpoint("99", "3.1.4", "a" * 40, fetch=fetch)
