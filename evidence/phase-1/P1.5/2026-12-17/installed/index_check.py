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
    outputs = []
    for index in [linear, fallback, native]:
        index.rebuild(records)
        results = [[(m.person_id, m.embedding_id, m.score) for m in index.search(q, 5)] for q in queries]
        assert all(len(row) == 5 for row in results)
        outputs.append(results)
    assert outputs[0] == outputs[1]
    for name, results in zip(["linear", "fallback", "native"], outputs):
        print(size, name, hashlib.sha256(json.dumps(results).encode()).hexdigest())
    print("different top IDs across algorithms", sum(a[0][0] != b[0][0] for a, b in zip(outputs[0], outputs[2])))
