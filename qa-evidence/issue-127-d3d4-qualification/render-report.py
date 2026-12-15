"""Write the audit report from the captured samples."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

PIN="82a044b1484bfdbde4b663ccf30fe83f218ba3e7"
TREE="b256684d9111113cd2f847e29c67ab3117d877f0"
GH="https://github.com/suraj-singh12/sentri-face-edge"
SRC=f"{GH}/blob/{PIN}/"
SCALES=(250,1000,5000,10000)


def med(vals):
    return median(vals) if vals else None


def num(n):
    if n is None or n=="": return "—"
    return f"{float(n):,.1f}"


def mb(n):
    return num(None if n is None else float(n)/1048576)


def load(path):
    file=path
    if file.exists(): return [json.loads(x) for x in file.read_text().splitlines() if x.strip()]
    return []


def text_table(header, rows):
    lines=["| "+" | ".join(header)+" |","| "+" | ".join("---" for _ in header)+" |"]
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    return "\n".join(lines)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("raw",type=Path); p.add_argument("summary",type=Path); p.add_argument("report",type=Path)
    p.add_argument("--ci",default="pending",choices=("success","pending","failure"))
    a=p.parse_args()
    db={}
    with (a.summary/"latency.csv").open() as input_file:
        for row in csv.DictReader(input_file):
            db[(row["fixture"],row["kind"],row["case"])]=row
    findings=[]
    for path in sorted(a.raw.glob("ladder-*.jsonl")):
        findings.extend(load(path))
    full={n:load(a.raw/f"ladder-{n}.jsonl") for n in SCALES}
    def require(n, kind):
        return next((r for r in full[n] if r["kind"]==kind),{})
    def latency(n, kind, case, suffix="", budget=None):
        r=db.get((f"mixed-{n}{suffix}",kind,case),{})
        n_ok=int(r.get("n") or 0)
        if not n_ok:
            return f"Timed out at {budget:,} ms (1)" if budget and int(r.get("failures") or 0) else "—"
        tail=f" / {num(r['p95_ms'])}" if r.get("p95_ms") else ""
        return f"{num(r['median_ms'])}{tail} ({n_ok})"
    def family(fixture,kind,case):
        r=db.get((fixture,kind,case),{})
        if not r or not int(r.get("n") or 0):return "—"
        return f"{num(r['median_ms'])} ({r['n']}, max {num(r['max_ms'])})"
    def family_line(fixture,kind,cases):
        return "\n".join(f"- {title} {family(fixture,kind,key)} ms." for title,key in cases
                         if (fixture,kind,key) in db and int(db[(fixture,kind,key)].get("n") or 0))
    def api_row(name, key):
        return [name]+[latency(n,"api",key) for n in SCALES]
    def ui_row(name,key):
        return [name]+[latency(n,"browser",key) for n in SCALES]

    d=[]
    d.append(f"""# D3–D4 performance and scalability qualification

## Owner decision

Prioritize the complete People read and the World return-focus handoff. Authorize a separate measurement-backed proposal for Review session listing and Person detail if the primary work leaves their larger-library delays materially unchanged. Keep #127 open for review.

The product baseline is commit `{PIN}`, tree `{TREE}` on `v2-hardening-followups`. The benchmark used the tracked frontend assets in a clean detached worktree. Read-only local measurement began after checking the merged tree while the independent Windows package job was still running. The historical comparison with #125 and #128 uses the fixture structure and query counts. Timing comparisons below are within this campaign. [#127]({GH}/issues/127) · [#125 audit]({GH}/blob/8f3e97bf46df5a7d728a1c6af0e2faf6da750875/qa-evidence/issue-125-performance/README.md) · [#128 reconciliation]({SRC}qa-evidence/issue-127-performance/reconciliation/README.md)

## Workloads and environment

Debian 13 Cloud Linux, AMD EPYC 7763, five visible CPUs with a four-CPU cgroup quota, 16 GiB memory cap, overlay storage, Python 3.12.14, headless Chromium 156, SQLCipher 4.12.0 community. The test uses the development entitlement boundary, real local authorization, an in-memory test keyring and disposable encrypted databases. It uses generated color tiles and opaque fixture-only portrait values. The model and biometric inference paths were outside the measurement.

The ladder varies People, Events, journal history, staged review depth and protected media together. It includes ordinary active records plus archived and deleted records. Most Events are single-participant and a small subset supports World visualization. A separate denser World point qualifies a different graph shape. Fixture seed is 125038. Identity names and pixel values are synthetic. Prepared bytes include the database and media. Sample counts below exclude warm-ups and collector-pilot failures. See [reproduction](REPRODUCE.md), [raw rows](raw/), [fixtures](fixtures.csv) and [phase ledger](phase-exits.csv).""")
    fixture_rows=[]
    for n in SCALES:
        r=require(n,"fixture"); c=r.get("counts",{}); st=r.get("lifecycle",{})
        fixture_rows.append([n,st.get("ACTIVE","—"),st.get("ARCHIVED","—"),st.get("DELETED","—"),
          c.get("observations","—"),r.get("portrait_count","—"), c.get("observation_media","—"),
          c.get("init_faces","—"),c.get("graph_connections","—"),mb(r.get("total_bytes"))])
    d.append(text_table(["People","Active","Archived","Deleted","Events","Live portraits","Event media","Draft faces","Projected graph edges","Prepared MiB"],fixture_rows))
    d.append("""## API and usable-screen timings

Milliseconds are shown as p50 / p95 when there are at least 20 successful samples, otherwise p50, followed by the sample count in parentheses. Maximums, failed trials, payload bytes and all samples are in [latency.csv](latency.csv) and [raw data](raw/). A timeout is a censored observation. Upper-volume runs do not establish the maximum supported library size.""")
    d.append(text_table(["API","250","1,000","5,000","10,000"],[
        ["Full People collection"]+[latency(n,"paired-control","people-full",budget=60_000 if n>=5000 else None) for n in SCALES],
        api_row("People count","people-count"), api_row("Person detail","person-detail"),
        api_row("Events first page","events-first"),api_row("Events filter","events-filter"),
        api_row("Event detail","event-detail"),api_row("Global Find","global-find"),
        api_row("World Explore","world-explore"),api_row("World Connections","world-connections"),
        api_row("Review sessions","review-sessions"),api_row("Review queue","review-queue"),
    ]))
    d.append(text_table(["Visible browser result","250","1,000","5,000","10,000"],[
        ["Cold People cards"]+[latency(n,"browser","people-first","-cold",35_000 if n>=5000 else None) for n in SCALES],
        ["People filter after load"]+[latency(n,"browser","people-filter","-cold") for n in SCALES],
        ["Opened Person profile"]+[latency(n,"browser","person-detail","-cold") for n in SCALES],
        ui_row("First usable Events row","events-first"),ui_row("Filtered Events row","events-filter"),
        ui_row("Opened Event detail","event-detail"),ui_row("Find search result","find-search"),
        ui_row("World Explore edge","world-explore"),ui_row("World Connections row","world-connections"),
        ui_row("World zoom applied","world-zoom"),ui_row("Review library row","review-library"),
    ]))
    d.append("""![Scale curves with timeouts annotated](scaling.png)

Cold People trials verify that the full request starts on opening People. The separate warm navigation trials begin after other views may have loaded the collection. Browser values use actual visible content and animation-frame sampling, with auth shell timing kept separate. Headless frame visibility is a display proxy. Part of the UI-to-API gap is expected, including Find's 180 ms debounce. At the high volumes, breadth measurements can include application-realistic background People enrichment. The separate direct API trials time one endpoint at a time. [Find controller]("""+SRC+"""frontend/src/components/FindPalette.jsx#L42-L55) · [Events and People loading]("""+SRC+"""frontend/src/hooks/useAppData.js#L135-L160)""")
    enrichment = []
    for n in SCALES[:2]:
        key = f"events-enrichment-{n}"
        if (key,"interaction","event-participant-picker-enabled") in db:
            enrichment.append([n, family(key,"browser","events-first"),
                               family(key,"interaction","event-participant-picker-enabled")])
    if enrichment:
        d.append("In separate cold Events trials, the named Participant picker waited for the complete People request. Each trial saw an initially disabled picker while the first Event row became visible.")
        d.append(text_table(["People","First Event row in ms","Participant picker enabled in ms"],enrichment))
    d.append(f"""## Startup, storage and interaction controls

- Fresh process to usable auth form, new authority {family("startup-0","startup","fresh-process-auth-usable")} ms.
- Fresh process to usable auth form, existing mixed 1,000-People authority {family("startup-1000","startup","fresh-process-auth-usable")} ms.
- Post-start sign-in to a usable control on the default view {family("startup-1000","browser","post-launch-sign-in")} ms.
- Review draft resume measured {family("mixed-review-250","browser","review-resume")} ms at 250, {family("mixed-5000","browser","review-resume")} ms at 5,000 and {family("mixed-10000","browser","review-resume")} ms at 10,000.
- Settings backup button to a new visible backup entry {family("archive-ui-mixed-250","browser","backup-ui-create")} ms. Archive verification and migration timings below run in the server or store, outside UI.
""")
    d.append(text_table(["Operation in ms","250 People","1,000 People","5,000 People"],[
        [caption]+[latency(n,kind,case) for n in SCALES[:3]]
        for caption,kind,case in (
            ("Create backup","api","backup-create"),("Verify backup","storage","backup-verify"),
            ("Restore with safety copy","api","backup-restore"),
            ("Reconstructed v37→v38 SQLCipher migration","storage","migration-37-to-38"),
            ("P11 after restore","api","integrity"),
        )
    ]))
    d.append("""The migration fixture was made from a verified synthetic snapshot with the v38 allocation table removed and the version set to 37. Normal initialization created and verified its pre-migration checkpoint. The probe checked schema 38 and unchanged Person, Event and evidence counts. Lower-scale restores committed with complete media and independently ran P11 afterward. At 5,000 People, storage qualification includes creation and verification. The largest fixture was kept to mixed-media reads and browser navigation.""")
    growth = [[n,mb(r.get("old_bytes")),mb(r.get("new_bytes"))] for n in SCALES
              for r in full[n] if r.get("kind")=="storage-growth"]
    if growth:
        d.append("Managed storage includes the live library, retained backup sets and restore media. The increase below comes from exercising those operations. The read-only session later in this report repeated navigation without managed storage growth.")
        d.append(text_table(["People","Before archive probes in MiB","After archive probes in MiB"],growth))
    for label,kind,cases in (
       ("interactions-mixed-250","interaction",(("Rapid Event search, newest response wins","events-rapid-supersession"),("Find close while a search was held","find-cancel-and-reopen"))),
       ("small-cancel","api",(("Cancel staged review","cancel-staged-review"),("Discard one of four groups","discard-one-of-four"))),
    ):
        lines=family_line(label,kind,cases)
        if lines:d.append(lines)
    d.append("""All five deliberately late Event failures left the newer results visible. All five Find closes aborted the held browser request, then Find reopened successfully. Cancellation of an already-admitted full People read at the server remains unqualified. The 5,000-record pilot's post-timeout scratch-cleanup race is recorded separately from its timed samples.""")
    d.append("""## Full People collection bottleneck""")
    control=load(a.raw/"control.jsonl")
    ctl=[]
    for n in (0,1,5,25):
        label=f"control-250-portrait-{n}"
        traces=[r["trace"] for r in control if r.get("fixture")==label and r.get("kind")=="profile" and "trace" in r]
        ctl.append([n,family(label,"paired-control","people-full"),
                    int(med([t["calls"]["driver_open"] for t in traces])) if traces else "—",
                    f"{int(med([t['sql_trace_statements'] for t in traces])):,}" if traces else "—"])
    d.append(text_table(["Live sources, fixed 250 People / 500 Events","HTTP median ms (n, max)","SQLCipher opens","Traced SQL statements"],ctl))
    d.append(f"""The first live source disables the library-wide no-portrait proof for ordinary active summaries. Each Person then reaches the embedding lookup, which resolves canonical identity, opens a Person lookup and opens a separate embedding read. The embedding read enumerates live rows and derives library-wide source authority before selecting the requested owner's rows. The one- and 25-source controls open the same 754 connections. Moving from one to 25 live sources adds 12,144 statements, or 506 per added source on this fixed-250 fixture. In the 25-source traces, per-Person embedding work accounts for about 2.55 s inclusive, SQL execution about 2.05 s inclusive, and JSON encoding roughly 2 ms. The spans overlap. The earlier #128 sample took 3,215 ms and had the same 754 opens and 18,174 statements as this 25-source control. The repeated counts establish the mechanism across the two campaigns. [People payload]({SRC}src/sentriface/api_payloads.py#L211-L227) · [Engine lookup]({SRC}src/sentriface/engine.py#L493-L509) · [Storage lookup]({SRC}src/sentriface/storage/sqlite_store.py#L828-L888) · [Source authority]({SRC}src/sentriface/storage/sqlite_helpers.py#L372-L413)""")
    resource_rows=[]
    for n in SCALES:
        x=[r["process_deltas"] for r in full[n] if r.get("case")=="people-full" and
             r.get("kind")=="paired-control" and r.get("phase")=="sample" and r.get("process_deltas")]
        profile=[r["trace"] for r in full[n] if r.get("case")=="people-full" and r.get("kind")=="profile" and r.get("trace")]
        resource_rows.append([n,len(x),num(med([v['cpu_ms'] for v in x])),
                              mb(med([v["rchar"] for v in x])),mb(med([v["read_bytes"] for v in x])),
                              mb(med([v["write_bytes"] for v in x])),
                              f"{int(med([v['calls']['driver_open'] for v in profile])):,}" if profile else "—",
                              f"{int(med([v['sql_trace_statements'] for v in profile])):,}" if profile else "—"])
    d.append(text_table(["People","Samples","Process CPU ms","Logical read MiB","Kernel read MiB","Kernel write MiB","Traced opens","Traced SQL"],resource_rows))
    d.append("""The largest rows cover the timed-out intervals, not a completed full read. Logical reads include kernel-cached file reads. Linux process accounting includes the serving Python process and lightweight client harness. The counters do not establish physical disk throughput or prove which individual writes came from WAL activity. Existing SQLite durability settings stayed active. The trace count includes setup statements.""")
    d.append(f"""The selected 1,000-People profile repeatedly evaluates effective and corrected Event participants while assembling Person sightings and encounter media. The profiling counters sum overlapping calls and can exceed the request wall time. This identifies a place to isolate per-request work before choosing a correction. [Profile and query plan](raw/diagnose.jsonl) · [Sightings queries]({SRC}src/sentriface/storage/sqlite_helpers.py#L2236-L2308) · [Encounter media]({SRC}src/sentriface/storage/sqlite_store.py#L4420-L4450)""")
    d.append(f"""Review photos has a separate scaling cost. Session listing reads every included session's media. The media reader issues a finalized-Event lookup and a face-count query per media entry. Here the retained Event-media session grows from five to 200 photos and Review listing rises from 42 ms to 2.93 s median. Other volumes change together, so this comparison does not apportion every millisecond to that loop. [Review session route]({SRC}src/sentriface/api_server.py#L1687-L1713) · [Media lookups]({SRC}src/sentriface/storage/sqlite_store.py#L8084-L8112)""")
    d.append("## World focus diagnosis")
    initial_focus=load(a.raw/"focus.jsonl")
    matched_focus=load(a.raw/"focus-hold.jsonl")
    frows=[]
    for mode in ("natural","changed-revision","held-detail-no-input","focus-moved-during-detail"):
        counts=[]
        for width in (1440,620,390):
            rows=initial_focus if mode in {"natural","changed-revision"} else matched_focus
            group=[r for r in rows if r.get("mode")==mode and r.get("width")==width]
            counts.append(f"{sum(bool(r.get('ok')) for r in group)}/{len(group)}")
        frows.append([mode,*counts])
    d.append(text_table(["Exact Open Event focus after return","1,440 px","620 px","390 px"],frows))
    d.append(f"""Two reproducible conditions explain focus loss on this baseline. With the Event detail response held, keyboard focus can move while the source control is still on screen. The shell first awaits the detail response and then captures `document.activeElement`. The returned proof is correct, but the saved origin can be another control. The held-response control without input separates response latency from moving focus. In the matched hold, all 15 trials without input restored exact focus. All 15 with a Tab during the hold returned focus elsewhere. With a changed graph revision, the verified reopen replaces the source DOM node. The shell's saved element is disconnected and it focuses the proof container even when an equivalent new Open Event control is present. That is a safe focus fallback for a removed target. It also explains why exact focus is lost on a reopened equivalent target. Natural returns in this campaign do not identify the original intermittent #128 trial's unique trigger. [Event handoff]({SRC}frontend/src/SentriFaceApp.jsx#L243-L251) · [Origin capture and restoration]({SRC}frontend/src/SentriFaceApp.jsx#L112-L160) · [Revision check]({SRC}frontend/src/hooks/useWorldController.js#L345-L372)""")
    dense=load(a.raw/"dense-world.jsonl")
    dense_fixture=next((r.get("counts") for r in dense if r["kind"]=="graph-fixture"),None)
    if dense_fixture:
        rendered=[r["rendered_edges"] for r in dense if r["kind"]=="graph-render" and r["i"]>0]
        if rendered:
            d.append(f"The denser 1,000-People World fixture had {dense_fixture.get('relationship_evidence')} evidence rows and {dense_fixture.get('graph_connections')} persisted edges. The selected canvas displayed {rendered[0]} edges in each of {len(rendered)} measured opens. Explore API was {family('world-1000-200-pair-edges','api','world-explore')} ms and the visible Explore edge appeared in {family('world-1000-200-pair-edges','browser','world-explore')} ms. The result characterizes this bounded view of the denser graph. [Raw data](raw/dense-world.jsonl)")
    d.append("## Concurrency and session stability")
    con=load(a.raw/"contend.jsonl")
    conrows=[]
    for block in (1,2):
        for mode in ("idle","loaded"):
            name=f"mixed-250-block-{block}-{mode}"
            rs=[r for r in con if r.get("fixture")==name and r.get("case")=="concurrent-people"]
            start=[r["ms"] for r in rs if r.get("ok") and r["i"] in (0,2,4)]
            all_ms=[r["ms"] for r in rs if r.get("ok")]
            archive=[r["ms"] for r in con if r.get("fixture")==name and r.get("case")=="concurrent-backup" and r.get("ok")]
            if rs: conrows.append([block,mode,len(all_ms),num(med(start)),num(max(start,default=None)),num(med(all_ms)),num(med(archive))])
    if conrows:d.append(text_table(["Block","Arm","Read successes","First wave median ms","First wave max ms","All-read median ms","Backup ms"],conrows))
    d.append("The matched arms alternate order. Three readers each issue two full collection requests. In the loaded arm one managed backup starts on their barrier. A small number of shared-scheduler trials does not separate lock wait from I/O and CPU scheduling. No backup gate or lock-order change is justified by these trials alone.")
    st=[r for r in load(a.raw/"sustained.jsonl") if r["kind"]=="stability"]
    if st:
        first,last=st[0],st[-1]
        prev=st[-2] if len(st)>1 else st[-1]
        actions=[r for r in load(a.raw/"sustained.jsonl") if r.get("kind")=="browser" and r.get("phase")=="sample"]
        errors=[r for r in actions if r.get("ok") is False]
        peak=max(r["app"]["VmRSS"] for r in st)
        d.append(f"""The repeated-navigation session ran {last["elapsed_s"]:.0f} s with {len(actions)} visible-action samples and {len(errors)} failures. App RSS was {first["app"]["VmRSS"]:,} → {last["app"]["VmRSS"]:,} KiB, with a {peak:,} KiB peak. Browser-process summed RSS was {mb(first["browser_rss_sum_kib"]*1024)} → {mb(prev["browser_rss_sum_kib"]*1024)} MiB after idle, and {mb(last["browser_rss_sum_kib"]*1024)} MiB after explicit end-of-run Chromium garbage collection. That browser sum can count shared pages more than once. JS heap used was {mb(first["js_used_bytes"])} → {mb(prev["js_used_bytes"])} → {mb(last["js_used_bytes"])} MiB at the same checkpoints. DOM nodes went from {first["dom"]["nodes"]} to {last["dom"]["nodes"]} by the last checkpoint. Managed data stayed at {last["data_bytes"]:,} bytes. Multi-hour retention remains unqualified.""")
    d.append("""## Practical range and corrective acceptance

One full collection read at 250 People with live portraits consumed about 2.3 seconds of CPU on this host. At 1,000, cards appeared around 15 seconds into a cold visit. The first visible feedback arrived at roughly 75 ms. At 5,000 and 10,000 the full collection exceeded the API and browser budgets. The 10,000-People workload still served ordinary Events and Find API reads with medians under 200 ms, while People, Person details and Review limited whole-product use. These are workflow-specific operating observations for the tested library, media and cache shape.

| Order | Minimal proposed correction | Acceptance on the same fixture ladder |
| --- | --- | --- |
| 1 | Reuse the existing display-source computation within a single consistent People read and batch representative presentation metadata. Preserve complete counts, ordering and payload, active/history/source rules and access controls. | Prove equivalent payload and authenticated media access for empty, mixed, proof-only, conflicting, merged, archived and deleted fixtures. Require traces to eliminate per-Person library-wide derivation and report connection and SQL counts. Proposed targets are ≤500 ms p95 at 250 and ≤1.2 s p95 at 1,000 for the API, and ≤750 ms / ≤1.5 s p95 for first usable People cards. Collect at least 20 valid samples per tier once smoke supports it. Assess 5,000 and 10,000 against a documented response budget before claiming support. |
| 2 | Capture the triggering semantic focus target at handoff. Reuse the existing revision checks, then return to that valid control or its matching replacement. Retain the existing safe fallback if the target no longer exists. | Zero wrong targets across 50 trials per relevant condition and viewport, including unchanged, held-with-input and changed-revision. Exact target for retained/reopened valid actions, documented fallback for absent actions. Measure proof-ready-to-focused p95 within 150 ms. |
| 3 | Profile Person-detail authority reads and batch Review's existing per-media metadata assembly if narrower traces confirm the benefit. Preserve finalized Event selection, media source bindings and review state. | At 5,000, propose p95 below 750 ms for Person detail and 500 ms for Review sessions after a focused design review. Keep Event and Find response tails, stale-response behavior, mutation/reload validity, backup proof, lock ordering, session authorization and all D1–D2 recovery cases intact. |

Verify the chosen correction in a native Windows installed build with the same synthetic sizes and pinned assets. Measure warm and fresh-process times, mixed-media and concurrent backup reads, sustained RSS/heap across a longer session, and keyboard return focus at desktop and narrow widths. Recovery qualification on #5 includes the earlier-release upgrade and interruption scenarios. Native installed performance, sudden-power-loss behavior and biometric functionality remain outside this measurement. The production source stayed unchanged.""")
    ci=f"{GH}/actions/runs/48922175426"
    if a.ci=="success":
        d.append(f"All seven post-merge CI jobs passed on the pinned baseline, including Windows packaging. #131 closed after the final acceptance record, which preserves Option A custody for historical plaintext archives. #127 remains open for the decisions above. [CI]({ci}) · [Job receipt](post-merge-ci.json) · [#131 acceptance]({GH}/issues/131#issuecomment-7643616677) · [#5]({GH}/issues/5)")
    else:
        d.append(f"Post-merge CI status at report generation is {a.ci}. D1–D2 acceptance publication remains tied to that independent gate. [CI]({ci})")
    a.report.write_text("\n\n".join(d)+"\n")


if __name__=="__main__":
    main()
