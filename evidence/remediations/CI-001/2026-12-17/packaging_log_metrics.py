#!/usr/bin/env python3
"""Export sanitized phase timings from an authorized Actions job text log."""
from datetime import datetime
import json
import sys
import math
import re

# Stopwatch values from the Windows acceptance wrapper.
ACCEPTANCE_PHASES = {
    "Create isolated release environment": "locked-environment",
    "Install exact release dependency lock": "locked-dependencies",
    "Build unsigned acceptance installer": "installer-recipe",
    "Inspect installed Commercial BYOM artifact": "installed-inspection",
    "Verify Commercial installer publication inputs": "installer-input-verification",
    "Run populated installer lifecycle rehearsal": "populated-lifecycle",
}
# Explicit markers already emitted by the standalone release recipe.
BUILD_BOUNDARIES = {
    "embedded-backend": ("Run backend regression suite", "Install exact frontend dependency lock"),
    "embedded-node-install": ("Install exact frontend dependency lock", "Run frontend regression suite"),
    "embedded-frontend": ("Run frontend regression suite", "Build production frontend"),
    "embedded-frontend-build": ("Build production frontend", "Validate source whitespace"),
    "native-compile": ("Build Windows AMD64 standalone application", "Authorize clean Commercial build inputs before native smoke"),
    "inno-packaging": ("Build Inno Setup Commercial installer", "Inspect AMD64 Commercial installer and release content closure"),
}
STAGE_TIMING = re.compile(r"CI acceptance stage elapsed: (\d{1,7}(?:[.,]\d{1,3})?)s \(([^()]*)\)")
COMPILER_CACHE = re.compile(r"Nuitka-Scons: Compiled (\d{1,6}) C files using clcache with (\d{1,6}) cache hits and (\d{1,6}) cache misses\.")


class PackageTelemetry:
    def __init__(self):
        self.phase_times = {}
        self.markers = {}
        self.cache = None

    def observe(self, line, timestamp):
        text = line.strip()
        if match := STAGE_TIMING.fullmatch(text):
            label = ACCEPTANCE_PHASES.get(match[2])
            if label is not None:
                self.store_unique(self.phase_times, label, float(match[1].replace(",", ".")))
        elif text.startswith("==> "):
            label = text[4:]
            if any(label in points for points in BUILD_BOUNDARIES.values()):
                self.store_unique(self.markers, label, timestamp)
        elif match := COMPILER_CACHE.fullmatch(text):
            files, hits, misses = map(int, match.groups())
            # Duplicate cache summaries cannot identify a unique compilation.
            if self.cache is not None or files != hits + misses:
                self.cache = {}
            else:
                self.cache = {"files": files, "hits": hits, "misses": misses}

    @staticmethod
    def store_unique(records, key, value):
        records[key] = value if key not in records else None

    def summary(self):
        build = {}
        for phase, (start, end) in BUILD_BOUNDARIES.items():
            first, last = self.markers.get(start), self.markers.get(end)
            if first is not None and last is not None and math.isfinite(last - first) and last >= first:
                build[phase] = round(last - first, 3)
        return {
            "wrapper_seconds": {key: time for key, time in self.phase_times.items() if time is not None},
            "recipe_marker_seconds": build,
            "compiler_cache": self.cache or None,
        }


def measure(lines):
    recorder = PackageTelemetry()
    for line in lines:
        timestamp, separator, message = line.rstrip("\r\n").partition(" ")
        if not separator:
            continue
        try:
            when = datetime.fromisoformat(timestamp)
        except ValueError:
            continue
        if when.tzinfo is not None:
            recorder.observe(message, when.timestamp())
    return recorder.summary()


if __name__ == "__main__":
    print(json.dumps(measure(sys.stdin), indent=2))
