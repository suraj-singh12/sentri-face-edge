"""Record and compare allowlisted cold and warm packaging evidence."""

import argparse
import json
from pathlib import Path
import re
import runpy


ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "qa-fixtures/installer-public"
VERSION = runpy.run_path(str(ROOT / "src/sentriface/_version.py"))["APP_VERSION"]
DIST = ROOT / "dist/windows-x64" / VERSION


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def capture(output):
    provenance = read(PUBLIC / "packaging-acceptance.json")
    source = (DIST / "build.log").read_text(encoding="utf-8-sig", errors="replace")
    cache = re.search(r"Compiled (\d+) C files using clcache with (\d+) cache hits and (\d+) cache misses", source)
    inspect = read(DIST / "artifact-inspection-commercial.json")
    match = {
        "tree": provenance["tree_sha"],
        "release_lock": provenance["release_lock_sha256"],
        "frontend_lock": provenance["frontend_lock_sha256"],
        "environment": provenance["environment"],
        "inventory": read(DIST / "dependency-inventory.json"),
        "statuses": [inspect["status"], read(DIST / "packaged-runtime.json")["status"],
                     read(PUBLIC / "installed-inspection-commercial.json")["status"]],
        "installer_architecture": inspect["installer"]["architecture"],
        "file_count": inspect["file_count"],
        "native_closure": {item["path"]: item["architecture"] for item in inspect["native_binaries"]},
        "payload": inspect["model_payload"],
    }
    result = {
        "comparable": match,
        "application_sha256": provenance["installers"][0]["application_sha256"],
        "installer_sha256": provenance["installers"][0]["sha256"],
        "package_seconds": read(ROOT / "qa-fixtures/ci/package.json")["seconds"],
        "compiler_files": int(cache[1]) if cache else None,
        "compiler_cache_hits": int(cache[2]) if cache else None,
        "compiler_cache_misses": int(cache[3]) if cache else None,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps({k: v for k, v in result.items() if k != "comparable"}, indent=2))


def compare(cold, warm):
    before, after = read(cold), read(warm)
    same = before["comparable"] == after["comparable"]
    print("Same environment, inventory, native closure and acceptance outcomes:", same)
    print("Package seconds saved before cache transfer:", round(before["package_seconds"] - after["package_seconds"], 2))
    print("Application bytes match:", before["application_sha256"] == after["application_sha256"])
    if not same:
        raise ValueError("Cold and warm acceptance evidence differs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--compare-to", type=Path)
    args = parser.parse_args()
    capture(args.output)
    if args.compare_to:
        compare(args.compare_to, args.output)
