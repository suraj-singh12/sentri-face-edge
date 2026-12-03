"""One hosted Windows serial control and a bounded two-worker test trial."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from ci_report import source_tests

SERIAL_MODULES = (
    "tests/test_browser_operator_flows.py",
    "tests/test_listener_startup.py",
    "tests/test_os_network_policy.py",
    "tests/test_p14_licensing.py",
    "tests/test_p14_packaging.py",
    "tests/test_release_self_test.py",
    "tests/test_v1_security.py",
    "tests/test_windows_source_launcher.py",
)
OUTPUT = Path("qa-fixtures/windows-trial")


def run(name, options):
    output = OUTPUT / f"{name}.xml"
    start = time.monotonic()
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                             f"--junitxml={output}", *options], check=False)
    elapsed = time.monotonic() - start
    result.check_returncode()
    return elapsed, list(ET.parse(output).iter("testcase"))


def outcomes(rows):
    return Counter((row.get("classname"), row.get("name"),
                    next((tag for tag in ("failure", "error", "skipped") if row.find(tag) is not None), "passed"))
                   for row in rows)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    seconds, rows = run("serial", ["-p", "no:xdist"])
    baseline = outcomes(rows)
    source = source_tests(Path.cwd())
    totals = Counter()
    for row in rows:
        name = row.get("name", "").split("[", 1)[0]
        module = row.get("classname")
        if (module, name) in source:
            totals[module] += float(row.get("time", "0"))
    report = {
        "serial_seconds": round(seconds, 2),
        "outcomes": dict(Counter({outcome: sum(n for key, n in baseline.items() if key[2] == outcome)
                                  for outcome in ("passed", "skipped", "failure", "error")})),
        "slowest_tracked_modules": {k: round(v, 2) for k, v in totals.most_common(15)},
        "runs": [],
    }
    try:
        for attempt in (1, 2):
            parallel_seconds, parallel = run(
                f"parallel-{attempt}", ["-n", "2", "--dist=loadfile", "--max-worker-restart=0",
                                        *[f"--ignore={module}" for module in SERIAL_MODULES]]
            )
            tail_seconds, tail = run(f"tail-{attempt}", ["-p", "no:xdist", *SERIAL_MODULES])
            match = outcomes(parallel + tail) == baseline
            gain = 1 - (parallel_seconds + tail_seconds) / seconds
            report["runs"].append({"parallel_seconds": round(parallel_seconds, 2),
                                   "serial_tail_seconds": round(tail_seconds, 2),
                                   "same_test_ids_and_outcomes": match, "gain_percent": round(100 * gain, 2)})
            if not match:
                raise RuntimeError("Parallel and serial JUnit test identities or outcomes differ")
            if gain < .20:
                break
    finally:
        result = json.dumps(report, indent=2) + "\n"
        (OUTPUT / "test-benchmark.json").write_text(result, encoding="utf-8")
        print(result)


if __name__ == "__main__":
    main()
