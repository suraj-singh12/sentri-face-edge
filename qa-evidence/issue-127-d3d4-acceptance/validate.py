"""Release-evidence checks for the recorded local acceptance campaign."""
import csv
import json
from pathlib import Path
import sys

from analyze import read_rows

bundle = Path(sys.argv[1])
after = bundle / "raw" / "after"
preliminary = bundle / "raw" / "preliminary"
summary = json.loads((bundle / "summary.json").read_text())
ledger = list(csv.DictReader((after / "phase-exits.csv").open()))
assert ledger and all(row["exit"] == "0" for row in ledger), ledger
for size, api_limit, ui_limit in (("250", 500, 750), ("1000", 1200, 1500)):
    for case, limit in (("people-full", api_limit), ("people-first", ui_limit)):
        data = summary[size][case]["candidate"]
        assert data["successful"] == data["sample_count"] == 21 and data["p95"] <= limit, data
for size in ("5000", "10000"):
    for case, expected in (("people-full", 7), ("people-first", 5)):
        data = summary[size][case]["candidate"]
        assert data["successful"] == data["sample_count"] == expected, data
assert len(summary["payload"]["baseline"]) == 2
assert summary["payload"]["baseline"] == summary["payload"]["candidate"]
assert set(summary["focus"]) == {"1440", "620", "390"}
assert all(data["successful"] == data["sample_count"] == 50 for modes in summary["focus"].values() for data in modes.values())
concurrent = read_rows(after / "contend-250.jsonl")
assert len([r for r in concurrent if r.get("case") == "concurrent-people" and r.get("ok")]) == 24
assert len([r for r in concurrent if r.get("case") == "concurrent-backup" and r.get("ok")]) == 2
for scale in (250, 1000):
    archive = read_rows(preliminary / f"archives-{scale}.jsonl")
    assert all(r.get("ok") for r in archive if r.get("case") in {"backup-create", "backup-verify", "migration-37-to-38"})
    checks = [r for r in archive if r.get("case") == "integrity"]
    assert checks and all(r["integrity_status"] == "PASS" for r in checks)
    restores = [r for r in archive if r.get("case") == "backup-restore"]
    assert restores and all(r["restore_outcome"] == "COMMITTED" for r in restores)
sustained = read_rows(after / "sustained-250.jsonl")
actions = [r for r in sustained if r["kind"] == "browser" and r["phase"] == "sample"]
checkpoints = [r for r in sustained if r["kind"] == "stability"]
assert len(actions) == 144 and all(r["ok"] for r in actions)
assert checkpoints[-1]["elapsed_s"] >= 360 and checkpoints[0]["data_bytes"] == checkpoints[-1]["data_bytes"]
print(f"Validated {len(ledger)} campaign phases, primary targets, payload equivalence, 450 focus trials and storage checks.")
