#!/usr/bin/env python3
"""Compare full pytest records on the same platform, with a fail-closed verdict."""
import argparse
import json
from pathlib import Path

INCOMPARABLE = ("platform", "architecture", "python", "runner_image", "runner_image_version", "lock_blob", "runtime_packages")


def node_index(record):
    if record["contract"] != "sentriface.native-test-shadow" or record["version"] != 1:
        raise ValueError("Unsupported shadow evidence contract")
    nodes = {row["id_sha256"]: row for row in record["nodes"]}
    if (len(nodes) != len(record["nodes"]) or record["collected"] != len(nodes) or not nodes
            or record["collection_errors"] or record["deselected"] or record["pytest_exit"]
            or not record["clean_source"]):
        raise ValueError("Incomplete or unsuccessful full collection")
    return nodes


def compare(before, after, portable=None):
    first, second = node_index(before), node_index(after)
    different = [key for key in INCOMPARABLE if not before[key] or not after[key] or before[key] != after[key]]
    collection_skips_changed = before["collection_skips"] != after["collection_skips"]
    missing = sorted(first.keys() - second.keys())
    added = sorted(second.keys() - first.keys())
    unexplained_skips = sorted(key for key, node in second.items()
                                if node["outcome"] in {"not-run", "unexplained-skip"})
    changed_outcomes = sorted(key for key in first.keys() & second.keys()
                              if first[key]["outcome"] != second[key]["outcome"])
    unclassified = sorted(key for key, node in second.items()
                          if node["class"] == "G" and not node["proposed_native_selection"])
    omitted = {key for key, node in second.items() if not node["proposed_native_selection"]}
    linux_gaps = sorted(omitted)
    if portable is not None:
        if portable["platform"] != "linux" or portable["tree"] != after["tree"] or portable["lock_blob"] != after["lock_blob"]:
            raise ValueError("Linux evidence is not from the same tested source and lock")
        linux = node_index(portable)
        linux_gaps = sorted(key for key in omitted if linux.get(key, {}).get("outcome") != "passed")
    return {
        "comparable_runner_and_lock": not different, "environment_differences": different,
        "missing_nodes": missing, "new_nodes": added, "changed_outcomes": changed_outcomes,
        "collection_skips_changed": collection_skips_changed,
        "unexplained_skips_or_missing_execution": unexplained_skips,
        "unclassified_nodes_omitted": unclassified,
        "omitted_without_exact_linux_pass": linux_gaps,
        "safe_complete_comparison": not (
            different or missing or added or changed_outcomes or collection_skips_changed
            or unexplained_skips or unclassified or linux_gaps
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--portable-linux", type=Path)
    args = parser.parse_args()
    try:
        portable = json.loads(args.portable_linux.read_text()) if args.portable_linux else None
        result = compare(json.loads(args.before.read_text()), json.loads(args.after.read_text()), portable)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["safe_complete_comparison"] else 1)
