"""Aggregate raw measurements without dropping failed trials or inventing percentiles."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
from statistics import median


def get_rows(raw, original_pilots=False):
    rows=[]
    for file in sorted(raw.glob("*.jsonl")):
        for line in file.read_text().splitlines():
            if line.strip():
                record = dict(file=file.stem, **json.loads(line))
                if (original_pilots and file.stem == "ladder-250" and record.get("case") == "world-explore"
                    and record.get("status") == 400):
                    record["phase"] = "pilot"
                if original_pilots and file.stem == "breadth-250" and record.get("case") in {"person-detail","review-resume"}:
                    record["phase"] = "pilot"
                rows.append(record)
    return rows


def groups(rows):
    cases=defaultdict(list)
    for r in rows:
        if r.get("phase")!="sample" or r.get("kind") not in {
                "api","browser","paired-control","profile","interaction","storage","startup"}:
            continue
        kind=r["kind"]
        key=(r["fixture"],kind,r["case"])
        cases[key].append(r)
    return cases


def result(cases):
    for (fixture,kind,case),rs in sorted(cases.items()):
        ok=[r for r in rs if r.get("ok") and isinstance(r.get("ms"),(int,float))]
        values=sorted(r["ms"] for r in ok)
        if not values:
            yield dict(fixture=fixture,kind=kind,case=case,n=0,failures=len(rs),
                       median_ms=None,p95_ms=None,max_ms=None)
            continue
        codes=Counter(str(r.get("error") or r.get("status")) for r in rs if not r.get("ok"))
        tagged={"fixture":fixture,"kind":kind,"case":case,"n":len(ok),"failures":len(rs)-len(ok),
                "median_ms":round(median(values),3),
                "p95_ms":round(values[math.ceil(.95*len(values))-1],3) if len(values)>=20 else None,
                "max_ms":round(max(values),3),"error_codes":",".join(f"{a}:{b}" for a,b in sorted(codes.items()))}
        for k in ("feedback_ms","bytes","listen_ms"):
            stated=[r[k] for r in ok if isinstance(r.get(k),(int,float))]
            if stated:
                tagged[k+"_median"]=round(median(stated),3)
        traces=[r["trace"] for r in ok if r.get("trace")]
        if traces:
            tagged["median_connections"]=median(r["calls"].get("driver_open",0) for r in traces)
            tagged["median_sql_statements"]=median(r["sql_trace_statements"] for r in traces)
            tagged["median_server_ms"]=round(median(r["server_ms"] for r in traces),3)
        yield tagged


def csv_file(path, rows):
    rows=list(rows)
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def plot(entries, dest):
    import matplotlib.pyplot as plt
    sizes=[250,1000,5000,10000]
    by_key={(r["fixture"],r["kind"],r["case"]):r for r in entries}
    colors=("#00677b","#804929","#6f51a1","#288153","#95601e")
    fig, axes=plt.subplots(1,2,figsize=(12.5,4.8),layout="constrained")
    fig.suptitle("SentriFace Edge · Mixed synthetic library scaling",fontsize=15,fontweight="bold")
    cases = [
       (axes[0],"API round trip",
        [("People collection","paired-control","people-full"),("Events, first page","api","events-first"),
         ("Global Find","api","global-find"),("World Connections","api","world-connections"),
         ("Review sessions","api","review-sessions")]),
       (axes[1],"Time to usable UI",
        [("People, cold context","browser","people-first"),("Events, first row","browser","events-first"),
         ("Global Find results","browser","find-search"),("World Explore edge","browser","world-explore"),
         ("Review library","browser","review-library")]),
    ]
    for ax,title,fields in cases:
        for c,(label,kind,case) in enumerate(fields):
            suffix="-cold" if label=="People, cold context" else ""
            y=[by_key.get((f"mixed-{n}{suffix}",kind,case),{}).get("median_ms") for n in sizes]
            ax.plot(sizes,[a if a is not None else math.nan for a in y],
                    marker="o",color=colors[c],label=label,linewidth=2,markersize=5)
            if c==0:
                for n,a in zip(sizes,y):
                    r=by_key.get((f"mixed-{n}{suffix}",kind,case),{})
                    if a is None and r.get("failures") and n>=5000:
                        bound=60_000 if ax is axes[0] else 35_000
                        ax.scatter([n],[bound],marker="^",facecolors="none",edgecolors=colors[0],s=66)
                        ax.annotate(f">{bound/1000:.0f} s",(n,bound),xytext=(0,10),
                                    textcoords="offset points",ha="center",color=colors[0],fontsize=8)
        ax.set(title=title,xlabel="People records",ylabel="Milliseconds",xscale="log",yscale="log")
        ax.set_xticks(sizes,[f"{n:,}" for n in sizes])
        ax.set_ylim(4,160000)
        ax.grid(True,axis="y",which="major",alpha=.25)
        ax.legend(loc="upper left",fontsize=8)
    fig.savefig(dest,dpi=180)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("raw",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--plot",action="store_true")
    parser.add_argument("--original-pilots",action="store_true",help="Label early collector trials in the supplied qualification data")
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows=get_rows(args.raw,original_pilots=args.original_pilots)
    aggregate=list(result(groups(rows)))
    csv_file(args.out/"latency.csv", aggregate)
    csv_file(args.out/"fixtures.csv", (r for r in rows if r["kind"]=="fixture"))
    csv_file(args.out/"resources.csv", (r for r in rows if r["kind"] in {"storage-growth","resource-block","stability"}))
    csv_file(args.out/"failures.csv", ({k:r.get(k) for k in ("file","kind","fixture","case","phase","i","mode",
                                                           "width","status","ms","error","detail")}
                                      for r in rows if r.get("ok") is False))
    if args.plot: plot(aggregate,args.out/"scaling.png")


if __name__=="__main__":
    main()
