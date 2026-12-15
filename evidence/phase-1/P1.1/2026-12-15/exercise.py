"""Exercise CLI with artificial identities, never installed evidence."""
import hashlib,json,runpy,subprocess,sys,tempfile
from pathlib import Path
tool=Path("qa-evidence/phase1/parity.py")
spec=runpy.run_path(str(tool))
def h(text):
    return hashlib.sha256(text.encode()).hexdigest()
out={"scope":"fabricated comparator checks only","tool_sha256":hashlib.sha256(tool.read_bytes()).hexdigest(),"cases":{}}
with tempfile.TemporaryDirectory() as tmp:
    def write(name,data):
        f=Path(tmp)/name
        f.write_bytes(json.dumps(data,sort_keys=True).encode())
        return str(f)
    def call(label,status,*args):
        process=subprocess.run([sys.executable,str(tool),*args],capture_output=True,text=True)
        report=json.loads(process.stdout)
        assert process.returncode==status and report["status"]==["PASS","FAIL","BLOCKED","NOT RUN"][status]
        out["cases"][label]=report
        return report
    control=dict(build=spec["REFERENCE"],context={k:h("test-"+k) for k in spec["CONTEXT"]},
                 metric="ms",blocks=[[v]*40 for v in (99,100,101)])
    ref=write("ref",control)
    pin=call("freeze",3,ref)["control_sha256"]
    expected={k:h("test-"+k)[:len(v)] for k,v in spec["REFERENCE"].items()}
    new=dict(control,build=expected)
    def compare(label,status,row):
        call(label,status,ref,"--pin",pin,"--expected",write("build",expected),"--candidate",write("row",row))
    compare("stable",0,new)
    compare("p95 breach",1,dict(new,blocks=[[100]*40,[100]*40,[100]*37+[103]*3]))
    compare("wrong model",2,dict(new,context=dict(new["context"],recognizer=h("other"))))
    compare("wrong source",2,dict(new,build=dict(expected,source=h("other")[:40])))
    compare("incomplete",2,dict(new,blocks=[]))
    call("noise",2,write("noise",dict(control,blocks=[[v]*40 for v in (90,100,110)])))
print(json.dumps(out,indent=2))
