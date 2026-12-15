"""D3–D4 qualification, run from the pinned source checkout."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor
import time
from types import SimpleNamespace

BASE = "82a044b1484bfdbde4b663ccf30fe83f218ba3e7"
TREE = "b256684d9111113cd2f847e29c67ab3117d877f0"
AUDIT = Path(__file__).resolve().parent / "qa-evidence" / "issue-125-performance"
sys.path.insert(0, str(AUDIT))
import audit
from audit import Recorder, clock, endpoint, op, png, resource, running, seed, write_protected_bytes
from profiling import instrumentation
from sentriface.graph_service import GlobalIdentityGraphService
from sentriface.storage.sqlite_store import SQLiteIdentityStore


def phase_row(rec, fixture, case, func, *, phase="sample", i=0):
    before = resource()
    start = clock()
    try:
        value = func()
        rec.add(kind="storage", fixture=fixture, case=case, phase=phase, i=i, ok=True,
                ms=round((clock()-start)*1000, 3), before=before, after=resource())
        return value
    except Exception as exc:
        rec.add(kind="storage", fixture=fixture, case=case, phase=phase, i=i, ok=False,
                ms=round((clock()-start)*1000, 3), error=type(exc).__name__, detail=str(exc)[:200])
        print(f"{fixture} {case}: {type(exc).__name__}: {exc}", flush=True)
        return None


def fixture(server, client, n, *, portrait_count=None, control=False, staged=True):
    db = server.engine.store
    journal = 100 if control else max(100, n//2)
    event_media = 0 if control else n//50
    seed(server, n, 2*n, journal, 80 if control else n//2, media=event_media)
    if portrait_count is None:
        portrait_count = n//10
    paths = server.config.data_dir / "faces" / "generated-portraits"
    if portrait_count:
        paths.mkdir(parents=True)
    if control:
        indexes = list(range(0, n, 10))[:portrait_count]
    else:
        indexes = list(range(0, n, 10))[:portrait_count]
    for i in indexes:
        path = paths / f"tile-{i:05}.png"
        write_protected_bytes(path, png(i, 16 if control else 48), server.config.storage_key)
        db.add_embedding(f"P{i:05}", (1.,)+(0.,)*(server.config.embedding_dim-1), .9, source_image=str(path))
    anchor = None
    if not control:
        with db._connect() as conn:
            conn.executemany(
                """UPDATE persons SET lifecycle_status=?,deleted_at=?,lifecycle_changed_at=?,restore_until=?
                    WHERE person_id=?""",
                [("ARCHIVED" if i%50==15 else "DELETED", audit.STAMP, audit.STAMP,
                  None if i%50==15 else "2027-01-01T00:00:00+00:00", f"P{i:05}")
                 for i in range(15,n,10) if i%50 in (15,25,35)],
            )
        graph = GlobalIdentityGraphService(db)
        # Saved synthetic co-occurrence records drive existing read-only visualization.
        for i in range(min(12,max(1,n//80))):
            for trial in range(2):
                title = "Benchmark Source" if (i,trial)==(0,0) else f"Link Event {i:02}-{trial}"
                pair = [f"P{2*i:05}", f"P{2*i+1:05}"]
                item = db.create_observation(op(), observed_at=f"2026-11-{20+trial:02}T09:00:00+00:00",
                     location="Synthetic field", context={"occasion":title}, source="audit-fixture",
                     participant_ids=pair)
                db._finalize_observation_without_graph_evidence(item.observation_id,op())
                graph.record_observation_evidence(item.observation_id,op())
                if (i,trial)==(0,0): anchor=item.observation_id
    draft_id = None
    if staged and not control:
        audit.stub_candidates(server)
        draft_id, _, _ = audit.draft(server, min(48,max(4,n//62)))
    with db._connect() as conn:
        tables = ("persons","observations","observation_participants","observation_media","embeddings",
                  "operation_journal","operation_journal_status_history","auth_audit","relationship_evidence",
                  "graph_connections","init_sessions","init_faces","init_session_media","photo_reviews")
        counts = {table:conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}
        life = dict(tuple(row) for row in conn.execute("SELECT lifecycle_status,COUNT(*) FROM persons GROUP BY 1"))
        cipher = conn.execute("PRAGMA cipher_version").fetchone()[0]
    size = audit.check_limits(server.config.data_dir)
    assert size < 512*2**20 and sum(counts.values()) < 115000
    client.rec.add(kind="fixture",fixture=client.fixture,people=n,portrait_count=len(indexes),counts=counts,
                   lifecycle=life,total_bytes=size,db_bytes=server.config.db_path.stat().st_size,
                   cipher=cipher,source_bytes=sum(p.stat().st_size for p in paths.glob("*")),
                   data_encrypted=audit.database_is_encrypted(server.config.db_path))
    return draft_id,anchor


def campaign_context(rec, args, name, n, **kwargs):
    return Trial(rec, args, name, n, kwargs)


class Trial:
    def __init__(self, rec, args, name, n, setup):
        from contextlib import ExitStack
        self.stack=ExitStack()
        self.rec,self.args,self.name,self.n,self.setup=rec,args,name,n,setup

    def __enter__(self):
        self.stack.__enter__()
        try:
            # Large requests may outlive a disconnected client. The campaign
            # owns cleanup for these roots after the benchmark process exits.
            data = Path(self.stack.enter_context(TemporaryDirectory(
                prefix="sf127-", dir=self.args.scratch, delete=self.n < 5000,
            )))
            server,client,admin = self.stack.enter_context(running(data, self.rec, self.name))
            sid,anchor=fixture(server,client,self.n,**self.setup)
            return server,client,sid,anchor
        except BaseException:
            self.stack.close()
            raise

    def __exit__(self,*exc):
        return self.stack.__exit__(*exc)


def api_pair(server,client,sid,anchor,n,rec):
    world = lambda name: (endpoint("world-graph",version=2,view=name,collection="PEOPLE") if name=="CURRENT"
                         else endpoint("world-graph",version=2,view=name,collection="CLUSTERS",
                                       evidence_type="CO_OBSERVED",min_relationship_strength=2))
    routes = (
       ("people-count",endpoint("persons",view="counts")),
       ("person-detail",endpoint("person",person_id="P00001")),
       ("events-first",endpoint("encounters",events_mode=1,limit=25)),
       ("events-filter",endpoint("encounters",events_mode=1,search="Site-03",limit=25)),
       ("event-detail",endpoint("encounter",observation_id=anchor)),
       ("global-find",endpoint("find",q="Record 00001")),
       ("world-explore",world("EXPLORE")),
       ("world-connections",world("CURRENT")),
       ("review-sessions","/api/queue-sessions"),
       ("review-queue",endpoint("queue-encounters",session_id=sid)),
    )
    for case,route in routes:
        start,before=clock(),resource()
        client.repeat(case,"GET",route,21 if n<=1000 else 9,warm=2)
        rec.add(kind="resource-block",fixture=client.fixture,case=case,ms=(clock()-start)*1000,
                before=before,after=resource())
        if n<=1000 or case in {"events-first","global-find","world-connections","review-sessions"}:
            client.mode="profile"
            with instrumentation(server):
                client.repeat(case,"GET",route,1,warm=0)
            client.mode="api"


def archives(server,client,rec,n):
    old_size = audit.check_limits(server.config.data_dir)
    for i in range(2 if n==250 else 1):
        payload,_=client.sample("backup-create","POST","/api/backups",{},index=i)
        if not payload or "backup" not in payload:
            break
        bid=payload["backup"]["backup_id"]
        service=server.backups
        verified=phase_row(rec,client.fixture,"backup-verify",lambda:service.verify_backup(bid),i=i)
        assert verified
        # Genuine old-schema initialization and checkpoint in an isolated library.
        snapshot=service._backup_path(bid)/server.config.db_path.name
        upgraded=server.config.data_dir/"migration-fixture"/server.config.db_path.name
        upgraded.parent.mkdir(exist_ok=True)
        shutil.copy2(snapshot,upgraded)
        store=SQLiteIdentityStore(upgraded,embedding_dim=server.config.embedding_dim,
                                  database_key=server.config.storage_key,
                                  backup_dir=upgraded.parent/"migration-backups")
        with store._connect() as conn:
            conn.execute("DROP TABLE IF EXISTS temporary_name_allocations")
            conn.execute("PRAGMA user_version=37")
            expected=tuple(conn.execute("SELECT (SELECT count(*) FROM persons),(SELECT count(*) FROM observations),(SELECT count(*) FROM relationship_evidence)").fetchone())
        phase_row(rec,client.fixture,"migration-37-to-38",store.initialize,i=i)
        with store._connect() as conn:
            assert conn.execute("PRAGMA user_version").fetchone()[0]==38
            assert tuple(conn.execute("SELECT (SELECT count(*) FROM persons),(SELECT count(*) FROM observations),(SELECT count(*) FROM relationship_evidence)").fetchone())==expected
        shutil.rmtree(upgraded.parent)
        result,_=client.sample("backup-restore","POST","/api/backups/restore",dict(backup_id=bid,operation_id=op()),index=i)
        if result and "restore" in result:
            assert result["restore"]["outcome"]=="COMMITTED"
            client.sample("integrity","POST","/api/integrity/check",{},index=i)
    new_size=audit.check_limits(server.config.data_dir)
    rec.add(kind="storage-growth",fixture=client.fixture,case="retained-backups-and-restore-media",
            old_bytes=old_size,new_bytes=new_size)


def diagnose(args,rec):
    """SQL plans and one cProfile trace on the selected profile read."""
    for n in (250,1000):
        label=f"diagnostic-{n}"
        with campaign_context(rec,args,label,n) as (server,client,_,_):
            store=server.engine.store
            sql = {
               "all-live-embedding-read": """SELECT e.embedding_id, e.person_id, e.vector, e.quality_score,
                  e.source_image,e.crop_path,e.created_at,e.recognition_state FROM embeddings e
                  WHERE e.deleted_at IS NULL ORDER BY e.created_at ASC""",
               "reference-history": """SELECT h.*, COALESCE((SELECT active FROM recognition_reference_revisions v
                  WHERE v.enrollment_id=h.enrollment_id ORDER BY v.created_at DESC,v.rowid DESC LIMIT 1),1)
                  FROM biometric_enrollment_history h ORDER BY h.created_at,h.enrollment_id""",
            }
            with store._connect() as conn:
                for case,query in sql.items():
                    rec.add(kind="query-plan",fixture=label,case=case,
                            plan=[tuple(r) for r in conn.execute("EXPLAIN QUERY PLAN "+query)])
            with instrumentation(server):
                client.mode="cprofile"
                for case,route in (
                    ("person-detail",endpoint("person",person_id="P00001")),
                    ("review-sessions","/api/queue-sessions"),
                ):
                    client.sample(case,"GET",route)
                    address=f"{label}/cprofile/{case}/sample/0"
                    until=clock()+.12
                    while address not in server.audit_traces and clock()<until:
                        time.sleep(.001)
                    if address in server.audit_traces:
                        rec.add(kind="profile-detail",fixture=label,case=case,
                                trace=server.audit_traces[address])
                client.mode="api"
            for case,q in (("find-broad","Record"),("find-place","Site-03"),("find-miss","Absent-Synthetic-27")):
                client.repeat(case,"GET",endpoint("find",q=q),5,warm=1)


def control(args,rec):
    for n_portraits in (0,1,5,25):
        name=f"control-250-portrait-{n_portraits}"
        with campaign_context(rec,args,name,250,portrait_count=n_portraits,control=True) as (server,client,_,_):
            client.mode="paired-control"
            client.repeat("people-full","GET","/api/persons",5 if n_portraits in (0,25) else 3,warm=1)
            client.mode="profile"
            with instrumentation(server):
                result=client.repeat("people-full","GET","/api/persons",2 if n_portraits in (0,25) else 1,warm=0)
                if result:
                    images=[row["representative_image"] for row in result["persons"] if row["representative_image"]]
                    assert len(result["persons"])==250 and len(images)==n_portraits
                    if images:
                        import urllib.parse
                        route="/media?"+urllib.parse.urlencode({"path":images[0]})
                        selected,body,_=client.invoke("GET",route)
                        denied,_,_=client.invoke("GET",route,cookie=False)
                        assert selected["status"]==200 and body.startswith(b"\x89PNG") and denied["status"]==401
                        rec.add(kind="contract",fixture=name,case="portrait-authorization",ok=True,
                                media_status=selected["status"],anonymous_status=denied["status"])
        print(name,flush=True)


def ladder(args,rec,n):
    name=f"mixed-{n}"
    with campaign_context(rec,args,name,n) as (server,client,sid,anchor):
        print(f"ready {name}",flush=True)
        api_pair(server,client,sid,anchor,n,rec)
        if n <= 1000 and not args.skip_archives:
            audit.LIMIT=65
            archives(server,client,rec,n)
        elif n==5000 and not args.skip_archives:
            audit.LIMIT=90
            backup,_=client.sample("backup-create","POST","/api/backups",{})
            if backup and backup.get("backup"):
                bid=backup["backup"]["backup_id"]
                assert phase_row(rec,client.fixture,"backup-verify",lambda:server.backups.verify_backup(bid))
        audit.LIMIT=60 if n>=5000 else 48
        client.mode="paired-control"
        if n<5000:
            client.repeat("people-full","GET","/api/persons",9 if n==250 else 5,warm=1)
            client.mode="profile"
            with instrumentation(server):
                client.repeat("people-full","GET","/api/persons",2,warm=0)
        else:
            client.repeat("people-full","GET","/api/persons",1,warm=0)
    print(f"completed {name}",flush=True)


def contend(args, rec):
    audit.LIMIT=45
    for block in (1,2):
        for loaded in ((False,True) if block==1 else (True,False)):
            label=f"mixed-250-block-{block}-"+("loaded" if loaded else "idle")
            with campaign_context(rec,args,label,250,staged=False) as (_,client,_,_):
                client.repeat("people-warm","GET","/api/persons",0,warm=1)
                barrier=Barrier(4 if loaded else 3,timeout=5)
                before=resource()
                def reader(worker):
                    barrier.wait()
                    for repeat in range(2):
                        client.sample("concurrent-people","GET","/api/persons",index=worker*2+repeat)
                def writer():
                    barrier.wait()
                    client.sample("concurrent-backup","POST","/api/backups",{})
                with ThreadPoolExecutor(max_workers=4 if loaded else 3) as pool:
                    work=[pool.submit(reader,k) for k in range(3)]
                    if loaded: work.append(pool.submit(writer))
                    for task in work: task.result()
                rec.add(kind="resource-block",fixture=label,case="concurrent-wave",before=before,after=resource())
            print(label,flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("control","ladder","contend","world-route","diagnose","metadata-cancel"))
    parser.add_argument("--scale",type=int,default=250,choices=(250,1000,5000,10000))
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--scratch",type=Path,required=True)
    parser.add_argument("--skip-archives",action="store_true")
    args=parser.parse_args()
    if audit.git("rev-parse","HEAD")!=BASE or audit.git("rev-parse","HEAD^{tree}")!=TREE or audit.git("status","--porcelain"):
        raise SystemExit("Use the clean pinned checkout")
    args.out.mkdir(parents=True,exist_ok=True)
    args.scratch.mkdir(parents=True,exist_ok=True)
    audit.CANDIDATE,audit.TREE=BASE,TREE
    audit.environment(args.out)
    path=args.out/(f"{args.phase}-{args.scale}.jsonl" if args.phase=="ladder" else f"{args.phase}.jsonl")
    path.touch(exist_ok=False)
    rec=Recorder(path)
    if args.phase=="ladder": ladder(args,rec,args.scale)
    elif args.phase=="control": control(args,rec)
    elif args.phase=="contend": contend(args,rec)
    elif args.phase=="diagnose": diagnose(args,rec)
    elif args.phase=="metadata-cancel":
        sys.path.insert(0,str(AUDIT/"recheck"))
        from run import metadata_cancel
        metadata_cancel(args.scratch,rec)
    else:
        with campaign_context(rec,args,"mixed-250",250) as (_,client,_,_):
            client.repeat("world-explore","GET",endpoint("world-graph",version=2,view="EXPLORE",
                          collection="CLUSTERS",evidence_type="CO_OBSERVED",min_relationship_strength=2),21,warm=2)


if __name__=="__main__": main()
