"""Point PYTHONPATH at the checkpoint scripts and src directories."""
import tempfile
from pathlib import Path
import benchmark_world_v2 as world

for count in (250, 1000, 5000, 10000):
    for participants in (1, 4):
        with tempfile.TemporaryDirectory() as temp:
            store = world.SQLiteIdentityStore(Path(temp) / 'benchmark.db', embedding_dim=512)
            store.initialize()
            world._seed(store, count, count, participants_per_event=participants,
                        relationship_events=count//2 if participants == 4 else 0)
            limits = world.WorldReadLimits(people=25, clusters=10, events=25)
            report = world._measure(store, 'WORLD_SCOPE', lambda: world.WorldGraphRequest(limits=limits),
                                    cold_repeats=1, warm_repeats=1)
            print(count, participants, report, flush=True)
