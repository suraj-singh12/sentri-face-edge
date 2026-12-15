"""Inert decoder outputs and score boundaries. No model sessions or data roots."""
import dataclasses, hashlib, json, math, subprocess
from types import SimpleNamespace
import numpy as np
from sentriface import api_server as api
from sentriface.config import RuntimeConfig
from sentriface.engine import FaceEngine
from sentriface.models import EmbeddingRecord
from sentriface.components import onnx_components as o
from sentriface.components.image_ops import crop_face
from sentriface.components.linear_index import LinearFaceIndex

sha = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
assert sha == "461759dbd62420e599a00ce7f2e028488594ec3f"
assert not subprocess.check_output(["git","status","--porcelain"])
def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()
def run():
    image = np.arange(320*320*3,dtype=np.uint8).reshape(320,320,3)
    scores = [np.zeros((n,1),np.float32) for n in [3200,800,200]]
    boxes = [np.full((len(a),4),5,np.float32) for a in scores]
    marks = [np.tile(np.array([-2,-1,2,-1,0,0,-1,2,1,2],np.float32),(len(a),1)) for a in scores]
    scores[0][1640:1642,0] = [0.875,0.75]
    scores[1][0,0] = 0.125
    faces = o._decode_scrfd_feature_maps(scores+boxes+marks,1,(0,0),0.55)
    assert len(faces)==1 and len(faces[0].landmarks)==5
    simple = o._decode_simple_detections([np.array([[124,124,204,204,0.875]])],1,(0,0),0.55)
    assert simple[0].box == faces[0].box
    engine = SimpleNamespace(config=RuntimeConfig())
    rows=[]
    for cutoff in [0.4,0.5,0.6,api.DUPLICATE_MATCH_SCORE]:
        for x in [math.nextafter(cutoff,0),cutoff,math.nextafter(cutoff,2)]:
            match = SimpleNamespace(score=x)
            rows.append(dict(score=x,api=api._match_policy(engine,x),
                             decision=FaceEngine._decide(engine,[match]).value))
    index=LinearFaceIndex()
    for i,x in enumerate([0.5,0.6,0.6,0.4]):
        index.add(EmbeddingRecord(str(i),str(i),(x,math.sqrt(1-x*x))+(0.,)*510,1.))
    rank=index.search((1.,)+(0.,)*511,4)
    assert [m.embedding_id for m in rank]==['1','2','0','3']
    return dict(input=digest(image),decoded=dataclasses.asdict(faces[0]),
                aligned=digest(crop_face(image,faces[0])),fallback=digest(crop_face(image,simple[0])),
                thresholds=rows,linear=[dataclasses.asdict(m) for m in rank])
result=run()
assert all(run()==result for _ in range(99))
print(json.dumps(dict(source=sha,trials=100,synthetic=result),indent=2))
