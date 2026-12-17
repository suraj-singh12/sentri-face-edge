#!/usr/bin/env python3
"""Forecast current routing with no active native reductions or artifact reuse."""
from decimal import Decimal as D
import json

# Source matrix and installer timing units are rounded scheduling budgets.
# Review evidence derives typical full runs from the original P1.0b-P1.5
# cohorts, not from the older pre-optimization monthly blended workload.
CASES = [
    ("low", 83, 69, 12, 55, 1, (25, 17, 6, 40), D("0.08")),
    ("central", 110, 69, 10, 91, 1, (27, 22, 7, 46), D("0.12")),
    ("high", 138, 69, 8, 136, 2, (33, 29, 9, 55), D("0.20")),
]
RATES = (D("0.006"), D("0.010"), D("0.062"))
INCLUDED = D("12")
OPTIONAL_ATTENDED_MAC_MINUTES = 180
INCLUDED_ARTIFACT_GB = D("0.500")
ARTIFACT_OVERAGE_USD_PER_GB_MONTH = D("0.25")


def model():
    rows = []
    for label, pr, landed, lightweight, packages, releases, minutes, buffer in CASES:
        full = pr + landed - lightweight
        linux, win, mac = [full * time for time in minutes[:3]]
        linux += D(lightweight) + releases * D("28")
        win += packages * minutes[3] + releases * D("63")
        mac += releases * D("7")
        adjusted = [round(amount * (1 + buffer), 2) for amount in (linux, win, mac)]
        cost = round(sum(amount * rate for amount, rate in zip(adjusted, RATES)), 2)
        max_mac_displacement = OPTIONAL_ATTENDED_MAC_MINUTES * RATES[2]
        archive_month = round((D(packages) * D("0.06315") + releases * D("0.27918")) * 7 / 30, 3)
        rows.append({
            "case": label, "pr_revisions": pr, "landed_revisions": landed,
            "lightweight_revisions": lightweight, "full_ordinary": full,
            "engineering_installer_producers": packages, "formal_releases": releases,
            "planned_full_ordinary_minutes_linux_windows_mac_and_package": minutes,
            "retry_and_private_runtime_buffer": str(buffer),
            "projected_priced_minutes": dict(zip(("linux", "windows", "macos"), map(str, adjusted))),
            "projected_priced_minutes_total": str(sum(adjusted)),
            "compute_usd": str(cost), "remaining_above_free_usd": str(max(D("0"), cost - INCLUDED)),
            "credited_supplementary_compute_usd": "0",
            "optional_mac_180_min_max_compute_displacement_usd": str(max_mac_displacement),
            "optional_mac_case_remaining_above_free_usd": str(round(max(D("0"), cost - INCLUDED - max_mac_displacement), 2)),
            "approx_gb_month_checkpoint_archives": str(archive_month),
            "illustrative_checkpoint_storage_overage_usd": str(
                round(max(D("0"), archive_month - INCLUDED_ARTIFACT_GB) * ARTIFACT_OVERAGE_USD_PER_GB_MONTH, 2)
            ),
        })
    return rows


if __name__ == "__main__":
    print(json.dumps(model(), indent=2))
