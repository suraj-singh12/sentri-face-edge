#!/usr/bin/env python3
"""Reproduce the modeled recurring private compute scenarios."""
import json

RATES = (0.006, 0.010, 0.062)
FREE = 12
ACCEPTED = 69
# Name, qualifying revisions, extended source matrices (subset), engineering packages,
# formal releases, engineering package minutes, retry and timing margin.
CASES = [
    ("low", 83, 14, 18, 1, 38, 0.08),
    ("central", 110, 26, 30, 1, 42, 0.12),
    ("high", 138, 43, 48, 2, 47, 0.20),
]


def cost(minutes):
    return round(sum(amount * rate for amount, rate in zip(minutes, RATES)), 2)


results = {}
for name, runs, full, packages, releases, package_time, reserve in CASES:
    native = runs - full
    raw = (
        runs * 26 + ACCEPTED * 0.5 + releases * 25,
        native * 4 + full * 18 + packages * package_time + releases * (18 + 45),
        native * 2 + full * 6.5 + releases * 6.5,
    )
    # Packaged and native jobs are separate; rounding counted per job in the cost model.
    job_counts = (4 * runs + ACCEPTED + 5 * releases, runs + packages + 2 * releases, runs + releases)
    minutes = tuple(round(total * (1 + reserve), 2) for total in raw)
    billed = tuple(round((total + 0.5 * jobs) * (1 + reserve), 2) for total, jobs in zip(raw, job_counts))
    # Optional capacity: at most three attended hours of validated macOS work each month.
    shift = min(180, minutes[2])
    on_github = (billed[0], billed[1], billed[2] - shift)
    results[name] = {
        "hosted_runner_minutes_linux_windows_macos": minutes,
        "estimated_rounded_github_usd": cost(billed),
        "estimated_free_overage_usd": round(max(0, cost(billed) - FREE), 2),
        "optional_m3_macos_minutes": shift,
        "estimated_github_usd_with_m3": cost(on_github),
        "estimated_free_overage_usd_with_m3": round(max(0, cost(on_github) - FREE), 2),
        "remaining_runner_minutes_on_github_with_m3": round(sum(minutes) - shift, 2),
    }

print(json.dumps(results, indent=2))
