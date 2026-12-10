"""Keep only aggregate calls and bytes from the separately instrumented strace."""
import collections
import json
from pathlib import Path
import re
import sys

source, destination = map(Path, sys.argv[1:])
key = None
counts = collections.defaultdict(collections.Counter)
totals = collections.defaultdict(collections.Counter)
for line in source.read_text().splitlines():
    start = re.search(r"audit-io-start-(people-list|people-count)", line)
    if start:
        key = start[1]
    if "audit-io-end-" in line:
        key = None
    if not key:
        continue
    file = re.search(r"sentriface\.db(?:-shm|-wal)?", line)
    call = re.search(r"\b(openat|unlink|pwrite64)\(", line)
    if file and call:
        label = call[1] + " " + file[0]
        counts[key][label] += 1
        if call[1] == "pwrite64":
            size = re.search(r" = (\d+)\s*$", line)
            if size:
                totals[key][file[0]] += int(size[1])
result = {case: {"syscall_count": count, "pwrite_returned_bytes": totals[case]} for case,count in counts.items()}
destination.write_text(json.dumps(result, indent=2) + "\n")
