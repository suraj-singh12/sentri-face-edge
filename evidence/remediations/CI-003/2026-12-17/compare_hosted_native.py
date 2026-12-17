#!/usr/bin/env python3
"""Report observed OS collection differences without assuming equivalent coverage."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

HISTORICAL_WINDOWS = {
    "queue": ("test_concurrent_decision_and_regroup_have_one_winner",),
    "archived_restore": ("test_rich_archived_survivor_backup_restores_without_reactivation",
                         "test_original_baseline_blocked_artifact_restores_unchanged"),
    "mount_manager": ("test_windows_system_volume_opens_by_native_volume_identity",),
    "native_network_guard": ("test_network_mounted_destination_is_rejected_before_access",
                             "test_recovery_rejects_network_share_before_access"),
}


FIRMLINK = "test_macos_firmlinked_network_store_is_rejected_before_access"


def read_row(path):
    return json.loads(path.read_bytes())


def test_matrix(reports):
    if {entry["platform"] for entry in reports} != {"linux", "win32", "darwin"} or len(reports) != 3:
        raise ValueError("A hosted observation requires three independent native reports")
    for field in ("tree", "commit", "run_id", "lock_blob"):
        if len({entry[field] for entry in reports}) != 1:
            raise ValueError(f"Native reports have different {field}")
    node_sets = {entry["platform"]: {row["id_sha256"] for row in entry["nodes"]} for entry in reports}
    linux = node_sets["linux"]
    observed, historical, firmlink = {}, {}, {}
    for report in reports:
        os = report["platform"]
        nodes = report["nodes"]
        firmlink[os] = [
            {"outcome": node["outcome"], "id_sha256": node["id_sha256"],
             "retained": node["proposed_native_selection"]}
            for node in nodes if node["name"] and node["name"].split("::")[-1] == FIRMLINK
        ]
        observed[os] = {
            "runner_identity": {field: report[field] for field in
                                ("runner_image", "runner_image_version", "python", "architecture")},
            "collected": report["collected"],
            "from_linux_only": len(linux - node_sets[os]),
            "from_this_native_only": len(node_sets[os] - linux),
            "outcomes": dict(Counter(node["outcome"] for node in nodes)),
            "proposed_exclusions": sum(not node["proposed_native_selection"] for node in nodes),
            "unexplained_skip_files": dict(Counter(
                (node["name"] or "<unrecorded>").split("::", 1)[0] for node in nodes
                if node["outcome"] == "unexplained-skip"
            )),
        }
        if os == "win32":
            for case, names in HISTORICAL_WINDOWS.items():
                matches = [
                    {"name": node["name"], "id_sha256": node["id_sha256"],
                     "outcome": node["outcome"], "retained": node["proposed_native_selection"]}
                    for node in nodes if node["name"] and node["name"].split("::")[-1] in names
                ]
                missing = sorted(set(names) - {node["name"].split("::")[-1] for node in matches})
                historical[case] = {"nodes": matches, "missing": missing,
                                    "all_windows_nodes_passed": bool(matches) and not missing
                                    and all(node["retained"] and node["outcome"] == "passed" for node in matches)}
    return {
        "commit": reports[0]["commit"], "tree": reports[0]["tree"], "run_id": reports[0]["run_id"],
        "lock_blob": reports[0]["lock_blob"],
        "platforms": observed, "historical_windows": historical, "firmlink_by_platform": firmlink,
        "qualification_is_full": all(
            report["route"] == "conservative-full" and not report["pytest_exit"]
            and not report["deselected"] and not report["collection_errors"]
            and all(node["proposed_native_selection"] for node in report["nodes"])
            for report in reports
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs=3)
    args = parser.parse_args()
    print(json.dumps(test_matrix([read_row(path) for path in args.report]), indent=2))
