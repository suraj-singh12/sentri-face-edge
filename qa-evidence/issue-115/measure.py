"""Synthetic Linux timing for the #115 implementation. No secrets are printed."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import perf_counter
import contextlib
import os

from sentriface import recovery
from sentriface.recovery import RecoveryService
from test_issue115_backup_retention import Clock, store_at, service_for, FIXTURE_KEY


def stats():
    with open("/proc/self/io") as handle:
        result = dict(line.strip().split(": ") for line in handle)
    return int(result["rchar"]), int(result["wchar"])


def size(path):
    total = 0
    for current, _, names in os.walk(path):
        for name in names:
            try:
                total += (Path(current) / name).stat().st_size
            except FileNotFoundError:
                continue
    return total


def measure(label, root, action):
    stop = Event()
    baseline = size(root)
    high = [baseline]

    def observe():
        while not stop.wait(0.01):
            high[0] = max(high[0], size(root))

    watcher = Thread(target=observe)
    before = stats()
    start = perf_counter()
    watcher.start()
    try:
        result = action()
    finally:
        elapsed = (perf_counter() - start)*1000
        stop.set()
        watcher.join()
    read, written = (after - previous for after, previous in zip(stats(), before))
    print(f"{label}: ms={elapsed:.1f} read={read} written={written} sampled_extra_disk={max(high[0], size(root))-baseline}", flush=True)
    return result


with TemporaryDirectory(prefix="issue115-perf-") as base:
    root = Path(base)
    for count in (1, 10, 100):
        case = root / str(count)
        store = store_at(case)
        service = service_for(store, count, Clock())
        person = store.create_person("Synthetic checkpoint")
        for _ in range(count):
            service.create_backup()
        measure(f"{count}: inventory", case, service.list_backups)
        measure(f"{count}: first anchor read", case, service.managed_recovery_status)
        measure(f"{count}: second anchor read", case, service.managed_recovery_status)
        created = measure(f"{count}: managed rotation", case, service.create_backup)
        assert len(service.list_backups()) == count

    case = root / "large"
    store = store_at(case / "data")
    service = service_for(store, 1, Clock())
    person = store.create_person("Synthetic large backup")
    media = store.db_path.parent / "media" / "source.jpg"
    media.parent.mkdir()
    rng = Random(115)
    with media.open("wb") as handle:
        for _ in range(256):
            handle.write(rng.randbytes(1024 * 1024))
    store.add_embedding(person.person_id, (1.0,) + (0.0,) * 511, 0.9, str(media))
    codes = {}
    recovery._store_recovery_code = lambda path, code: codes.update({path: code})
    recovery._load_recovery_code = codes.get
    drive = case / "drive"
    worker = RecoveryService(store.db_path.parent, FIXTURE_KEY, service)
    worker.configure(drive)
    admitted = []

    @contextlib.contextmanager
    def gate():
        start = perf_counter()
        try:
            yield
        finally:
            admitted.append((perf_counter()-start)*1000)

    measure("256 MiB: first automatic snapshot + export + proof", case,
            lambda: worker.automatic_backup_if_due(capture_gate=gate))
    recovery.time.time = lambda: 4_000_000_000
    measure("256 MiB: next automatic snapshot + export + proof + pruning", case,
            lambda: worker.automatic_backup_if_due(capture_gate=gate))
    print(f"256 MiB: capture gate durations ms={[round(value, 1) for value in admitted]}")
    measure("256 MiB: status first invocation", case, worker.status)
    measure("256 MiB: status second invocation", case, worker.status)
