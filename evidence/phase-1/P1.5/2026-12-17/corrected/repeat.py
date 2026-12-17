"""Run once per source tree in a clean process. The optional wheel lives outside the venv."""
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from sentriface.cli import _face_index
from sentriface.models import EmbeddingRecord

config = SimpleNamespace(index_backend="hnswlib", embedding_dim=512)
fallback = _face_index(config)
assert fallback.backend_name == "linear"
sys.path.insert(0, str(Path(sys.argv[2]).resolve()))
if "--ordered" in sys.argv:
    import single
native = _face_index(config)
assert native.backend_name == "hnswlib"
config.index_backend = "linear"
linear = _face_index(config)
rng = random.Random(160)


def sample():
    vector = [rng.uniform(-1, 1) for _ in range(512)]
    norm = math.hypot(*vector)
    return tuple(x / norm for x in vector)


for size in [6, 250, 1000, 5000, 10000]:
    records = [EmbeddingRecord(str(i), str(i), sample(), 1.0) for i in range(size)]
    records[1] = EmbeddingRecord("1", "1", records[0].vector, 1.0)
    queries = [records[i].vector for i in [0, 2, size - 1]] + [sample() for _ in range(3)]
    def results(index):
        return [[(m.person_id, m.score) for m in index.search(q, 5)] for q in queries]

    def build(index):
        index.rebuild(records)
        return results(index)

    exact = build(linear)
    assert build(fallback) == exact
    print(size, 'linear=fallback', hashlib.sha256(json.dumps(exact).encode()).hexdigest())
    if size != 10000:
        continue
    import qhnswlib
    print('wheel module', hashlib.sha256(Path(qhnswlib.__file__).read_bytes()).hexdigest())
    factory = qhnswlib.Index
    for threads in (None, 1):
        def create(*args, **kwargs):
            index = factory(*args, **kwargs)
            if threads:
                index.set_num_threads(threads)
            return index

        qhnswlib.Index = create
        for trial in range(3):
            row = build(native)
            assert all(results(native) == row for _ in range(5))
            print(threads, trial, hashlib.sha256(json.dumps(row).encode()).hexdigest())
            print('top pairs', [(a[0], b[0]) for a,b in zip(exact,row)])
            print('recall hits', [len({i for i,_ in a} & {j for j,_ in b}) for a,b in zip(exact,row)])
            native._index.set_ef(size)
            exhaustive = results(native)
            print('full ef matches', [a[0][0] == b[0][0] for a,b in zip(exact,exhaustive)])
