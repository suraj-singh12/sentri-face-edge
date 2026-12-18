import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_retired_acquisition_refuses_before_creating_output(tmp_path):
    output = tmp_path / "not-created"
    entry = ROOT / "scripts/acquire_research_models.py"
    result = subprocess.run([sys.executable, str(entry), "--output-dir", str(output)],
                            capture_output=True, text=True, check=False)
    assert result.returncode != 0
    assert "acquisition has been retired" in result.stderr
    assert not output.exists()


def test_historical_workflow_locations_supply_no_execution_route():
    private = ROOT / "packaging/release/research-installers"
    for name in ("research-release.yml", "engineering-acceptance.yml"):
        text = (private / ".github/workflows" / name).read_text()
        assert "name: Retired Research" in text
        for command in ("on:", "jobs:", "uses:", "run:"):
            assert not any(line.strip().startswith(command) for line in text.splitlines())
    assert (private / "research-model-permissions.json").is_file()


def test_guard_scope_is_exact_and_integration_only(monkeypatch):
    from scripts import ci_packaging_scope as scope

    paths = list(scope.GUARD_FILES)
    target = "refs/heads/v2-hardening-followups"
    monkeypatch.setattr(scope, "_guard_delta", lambda base: True)
    assert scope.classify(paths, target, "base") == "none"
    for other in ("refs/heads/dev", "refs/heads/main", "refs/heads/release-2.0.0", ""):
        assert scope.classify(paths, other, "base") == "dual"
    for extra in ("installer/app.iss", "LICENSE", "docs/README.md", "unknown"):
        assert scope.classify(paths + [extra], target, "base") == "dual"
    assert scope.classify(paths[1:], target, "base") == "dual"
    assert scope.classify(paths, target) == "dual"
    monkeypatch.setattr(scope, "_guard_delta", lambda base: False)
    assert scope.classify(paths, target, "base") == "dual"
