"""Run with release qa-evidence/issue-127-d3d4-acceptance on PYTHONPATH."""
import hashlib,json
from pathlib import Path
import analyze
from collections import defaultdict
rows=[]
stats={}
for scale in [250,1000]:
    for phase in ['api','people-ui']:
        path=Path('people')/f'{phase}-{scale}.jsonl'
        groups=defaultdict(list)
        for r in analyze.read_rows(path):
            keys=('kind','fixture','case','phase','i','ms','ok','status','health_status','people','counts','lifecycle',
                  'cipher','data_encrypted','db_bytes','total_bytes','portrait_count','source_bytes','process')
            rows.append({k:r[k] for k in keys if k in r})
            if r.get('phase')=='sample' and r['kind'] in ('paired-control','browser'):
                groups[r['case']].append(r)
        assert len(groups)==(3 if phase=='api' else 4)
        stats[path.name]=dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            results={k:analyze.stats(g) for k,g in groups.items()})
        assert all(len(g)==21 for g in groups.values())
Path('samples.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
print(json.dumps(stats,indent=2))
