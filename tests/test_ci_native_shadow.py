import json
from types import SimpleNamespace

import pytest

from scripts import ci_native_shadow, compare_native_shadow


@pytest.mark.parametrize("node", [
    "tests/test_queue_regrouping.py::QueueRegroupingTest::test_concurrent_decision_and_regroup_have_one_winner",
    "tests/test_issue114_archived_survivor_restore.py::test_rich_archived_survivor_backup_restores_without_reactivation",
    "tests/test_issue114_archived_survivor_restore.py::test_original_baseline_blocked_artifact_restores_unchanged[historical]",
    "tests/test_recovery_selector.py::test_windows_system_volume_opens_by_native_volume_identity",
    "tests/test_issue115_backup_retention.py::test_macos_firmlinked_network_store_is_rejected_before_access",
    "tests/test_issue115_backup_retention.py::test_network_mounted_destination_is_rejected_before_access",
    "tests/test_v1_security.py::V1SecurityTest::test_recovery_rejects_network_share_before_access",
])
def test_historical_windows_failures_and_current_native_equivalents_stay_required(node):
    modules = json.loads(ci_native_shadow.INVENTORY.read_text(encoding="utf-8"))
    assert ci_native_shadow.proposed_class(
        ci_native_shadow.identity(node), ci_native_shadow.tracked_blobs(), modules,
    ) != "A"


def test_portable_node_needs_known_parameter_and_unchanged_git_blob():
    path = "tests/test_example.py"
    reviewed = ci_native_shadow.identity(f"{path}::test_contract[synthetic]")
    new = ci_native_shadow.identity(f"{path}::test_contract[new-case]")
    inventory = {path: {"class": "A", "blob": "before", "nodes": [reviewed["id_sha256"]]}}
    assert ci_native_shadow.proposed_class(reviewed, {path: "before"}, inventory) == "A"
    assert ci_native_shadow.proposed_class(new, {path: "before"}, inventory) == "G"
    assert ci_native_shadow.proposed_class(reviewed, {path: "changed"}, inventory) == "G"
    assert reviewed["name"] == new["name"]
    assert "synthetic" not in json.dumps(reviewed)


def test_native_report_distinguishes_runtime_skips_and_setup_failure():
    skipped = SimpleNamespace(failed=False, skipped=True, when="setup", longrepr=("node", 20, "Skipped: platform fixture"))
    setup_failed = SimpleNamespace(failed=True, skipped=False, when="setup")
    assert ci_native_shadow.outcome_for(skipped, declared_reasons=set()) == "unexplained-skip"
    assert ci_native_shadow.outcome_for(skipped, declared_reasons={"platform fixture"}) == "marked-skip"
    assert ci_native_shadow.outcome_for(setup_failed, declared_reasons=set()) == "setup-or-teardown-failed"


def observation(platform="win32", nodes=None):
    nodes = nodes if nodes is not None else [
        {"id_sha256": "sample", "class": "A", "outcome": "passed", "proposed_native_selection": True},
    ]
    return {
        "contract": "sentriface.native-test-shadow", "version": 1, "platform": platform, "architecture": "x64", "clean_source": True,
        "python": "3.12.6", "runtime_packages": {"pytest": "9.0.0"},
        "runner_image": "same", "runner_image_version": "same", "lock_blob": "lock",
        "tree": "tree", "collected": len(nodes), "deselected": 0, "collection_errors": 0, "collection_skips": 0,
        "pytest_exit": 0, "nodes": nodes,
    }


def test_comparison_flags_different_environments_and_missing_or_unexplained_nodes():
    before = observation()
    after = observation(nodes=[
        {"id_sha256": "unknown", "class": "G", "outcome": "unexplained-skip", "proposed_native_selection": False},
    ])
    after["runner_image_version"] = "changed"
    result = compare_native_shadow.compare(before, after)
    assert result["environment_differences"] == ["runner_image_version"]
    assert result["missing_nodes"] == ["sample"]
    assert result["unclassified_nodes_omitted"] == ["unknown"]
    assert result["unexplained_skips_or_missing_execution"] == ["unknown"]
    assert not result["safe_complete_comparison"]


def test_portable_proposal_requires_exact_linux_pass():
    before = observation()
    after = observation(nodes=[dict(before["nodes"][0], proposed_native_selection=False)])
    assert not compare_native_shadow.compare(before, after)["safe_complete_comparison"]
    assert compare_native_shadow.compare(before, after, observation("linux"))["safe_complete_comparison"]
    with pytest.raises(ValueError, match="same tested source"):
        compare_native_shadow.compare(before, after, dict(observation("linux"), tree="other"))


def test_chromium_modules_are_retained_by_backend_shadow_selection():
    inventory = json.loads(ci_native_shadow.INVENTORY.read_text(encoding="utf-8"))
    for path in ("tests/test_browser_smoke.py", "tests/test_browser_operator_flows.py"):
        assert inventory[path]["class"] == "E"


def test_real_unittest_skip_declarations_and_runtime_skips(tmp_path, monkeypatch):
    sample = tmp_path / "tests" / "test_shadow_fixture.py"
    sample.parent.mkdir()
    sample.write_text(
        'import unittest\n'
        'import pytest\n'
        'class MethodSkip(unittest.TestCase):\n'
        '    @unittest.skip("method is intentionally disabled")\n'
        '    def test_method(self):\n'
        '        self.fail("declared method skip was lost")\n'
        '@unittest.skipIf(True, "class is intentionally disabled")\n'
        'class ClassSkip(unittest.TestCase):\n'
        '    def test_class(self):\n'
        '        self.fail("declared class skip was lost")\n'
        'def test_unexpected_runtime_skip():\n'
        '    pytest.skip("runtime condition")\n',
        encoding="utf-8",
    )
    config = tmp_path / "pytest.ini"
    config.write_text("[pytest]\n", encoding="utf-8")
    report = tmp_path / "report.json"
    monkeypatch.setattr(ci_native_shadow, "REPORT", report)
    monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
    assert pytest.main(["-q", "-c", str(config), str(sample)], plugins=[ci_native_shadow]) == 0
    results = {node["name"]: node["outcome"] for node in json.loads(report.read_text())["nodes"]}
    assert results == {
        "tests/test_shadow_fixture.py::MethodSkip::test_method": "marked-skip",
        "tests/test_shadow_fixture.py::ClassSkip::test_class": "marked-skip",
        "tests/test_shadow_fixture.py::test_unexpected_runtime_skip": "unexplained-skip",
    }
