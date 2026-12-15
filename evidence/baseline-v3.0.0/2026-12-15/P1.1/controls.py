"""Synthetic source only. Execute in a clean release worktree."""
import hashlib, json, platform, sqlite3, subprocess, tempfile, statistics
from pathlib import Path
from importlib.metadata import version
from scripts import benchmark_world_v2 as b
from sentriface.components import onnx_components as o
from sentriface.components.linear_index import _cosine
import numpy as np
def digest(data):
    return hashlib.sha256(data).hexdigest()
def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()
assert git('rev-parse','HEAD')=='461759dbd62420e599a00ce7f2e028488594ec3f' and not git('status','--porcelain')
assert Path(o.__file__).resolve().is_relative_to(Path.cwd()/'src')
record=dict(source=git('rev-parse','HEAD'),tree=git('rev-parse','HEAD^{tree}'),
    generator=digest(Path(__file__).read_bytes()),benchmark=digest(Path(b.__file__).read_bytes()),
    platform=platform.platform(),cpu=next(x.split(':')[1].strip() for x in open('/proc/cpuinfo') if x.startswith('model name')),
    limits={k:Path('/sys/fs/cgroup',k+'.max').read_text().strip() for k in ['cpu','memory']},
    python=platform.python_version(),sqlite=sqlite3.sqlite_version,
    packages={p:version(p) for p in ['pytest','numpy','opencv-python-headless','onnxruntime','sqlcipher3']})
image=np.arange(73*101*3,dtype=np.uint8).reshape((73,101,3))
def trial():
    boxed,scale,pad=o._scrfd_letterbox(image,(640,640))
    v=o._normalize(list(range(-256,256)))
    return dict(input=digest(image.tobytes()),detector=digest(o._detector_tensor(boxed).tobytes()),
        encoder=digest(o._arcface_tensor(boxed[:112, :112]).tobytes()),scale=scale,pad=pad,
        dimension=len(v),norm_squared=_cosine(v,v),score=_cosine(v,tuple(reversed(v))))
record['synthetic']=trial()
assert all(trial()==record['synthetic'] for i in range(99))
record['trials']=100
blocks=[]
for n in range(3):
    with tempfile.TemporaryDirectory() as tmp:
        store=b.SQLiteIdentityStore(Path(tmp)/'test.db',embedding_dim=2)
        store.initialize()
        b._seed(store,100,10000)
        request=b.WorldGraphRequest(limits=b.WorldReadLimits(people=25,clusters=10))
        with store._connect() as conn:
            def read():
                model,elapsed,sql=b._read_once(store,request,conn=conn)
                return elapsed,sql,model.returned_counts
            for i in range(5):
                read()
            times=[]
            for i in range(40):
                ms,sql,counts=read()
                times.append(ms)
            blocks.append(dict(warm_ms=times,p50=statistics.median(times),p95=sorted(times)[37],last_sql=sql,last_counts=counts))
record['world_a']=blocks
print(json.dumps(record,indent=2))
