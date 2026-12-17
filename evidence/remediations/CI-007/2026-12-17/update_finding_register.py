#!/usr/bin/env python3
"""Join current dispositions to the permanent original finding IDs and priorities."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("dispositions", type=Path)
    parser.add_argument("milestone_refs", type=Path)
    args = parser.parse_args()
    baseline = {row["id"]: row for row in json.loads(args.original.read_bytes())}
    current = json.loads(args.dispositions.read_bytes())
    refs = json.loads(args.milestone_refs.read_bytes())
    if baseline.keys() != current.keys():
        raise ValueError("Current dispositions do not cover every original finding")
    records = []
    for finding, state in current.items():
        original = baseline[finding]
        if original["priority"] != state["priority"]:
            raise ValueError(f"Priority changed without evidence on {finding}")
        stages = state["milestone"] if isinstance(state["milestone"], list) else [state["milestone"]]
        records.append({
            "id": finding, "title": original["title"], **state,
            "original_register": (
                "https://github.com/suraj-singh12/sentri-face-edge/blob/"
                "86f52124adf7adc13f1094cd71ce3951d8b38ac5/docs/ci-efficiency/findings.json"
            ),
            "milestone_records": {stage: refs[stage] for stage in stages},
        })
    print(json.dumps(records, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
