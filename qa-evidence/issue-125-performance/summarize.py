"""Create compact tables and charts from sanitized measurements."""
import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import statistics as stats

LADDER = ("empty", "small", "medium", "large", "stress")
POINTS = (0, 40, 250, 1000, 2500)
EXPENSIVE = {"backup-create", "backup-export", "backup-import", "backup-restore", "integrity", "diagnostic"}
KEYS = {
    "people-list": "People collection",
    "people-count": "People sidebar counts",
    "find-hit-or-empty": "Find selective query",
    "find-miss": "Find absent query",
    "events-first": "Events first page",
    "events-filter": "Events site filter",
    "events-page-4": "Events page 4",
    "events-page-16": "Events page 16",
    "event-detail": "Event detail",
    "record-detail": "Record detail",
    "draft-sessions": "Draft library",
    "draft-count": "Draft count",
    "draft-snapshot": "Draft metadata snapshot",
    "draft-save-metadata": "Save draft Event metadata",
    "draft-skip": "Skip POST (no matching)",
    "draft-groups-mock": "Reload groups (mock candidates)",
    "integrity": "Read-only integrity",
    "diagnostic": "Diagnostic ZIP",
    "backup-create": "Managed backup creation",
    "backup-export": "Encrypted portable export",
    "backup-import": "Encrypted import",
    "backup-restore": "Restore with safety backup",
}


def read(folder):
    output = []
    for file in sorted(folder.glob("*.jsonl")):
        for line in file.read_text().splitlines():
            row = json.loads(line)
            row["run"] = file.stem
            output.append(row)
    return output


def med(values):
    return round(stats.median(values), 3) if values else None


def p95(values):
    return sorted(values)[math.ceil(.95*len(values))-1] if len(values) >= 20 else None


def stats_row(key, rows):
    run, kind, fixture, case = key
    good = [r for r in rows if r["ok"]]
    latencies = [r["ms"] for r in good if r.get("ms") is not None]
    feedback = [r["feedback_ms"] for r in good if r.get("feedback_ms") is not None]
    if run in {"browser", "browser-initial"} and case == "ui-draft-skip":
        feedback = []  # Early selector could match a pre-existing notification.
    bytes_out = [r["bytes"] for r in good if r.get("bytes") is not None]
    timeouts = [r for r in rows if not r["ok"] and
                ("timeout" in str(r.get("error", "")).lower() or
                 r.get("case") == "proof-poll-observed" and (r.get("ms") or 0) >= 20000)]
    refused = [r for r in good if (r.get("status") or 0) >= 400]
    return dict(run=run, layer=kind, fixture=fixture, case=case, attempted=len(rows), valid=len(latencies),
                unexpected=len(rows)-len(good), expected_refusals=len(refused), timeouts=len(timeouts),
                p50_ms=med(latencies) if case not in EXPENSIVE else None,
                p95_ms=p95(latencies) if case not in EXPENSIVE else None,
                min_ms=min(latencies,default=None), max_ms=max(latencies,default=None),
                sample_stdev_ms=round(stats.stdev(latencies),3) if len(latencies) > 1 else None,
                feedback_p50_ms=med(feedback), feedback_n=len(feedback), response_bytes_p50=med(bytes_out),
                individual_ms=";".join(str(value) for value in latencies) if len(latencies) <= 5 or case in EXPENSIVE else "")


def chart(out, lookup, rows):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8.7, 4.6), layout="constrained")
    for case,color in (
        ("people-list", "#b44129"), ("record-detail", "#6e54a3"), ("events-first", "#1c7485"),
        ("events-filter", "#935e17"), ("people-count","#2f6d45"),
    ):
        points = [(x,lookup[scale,case]["p50_ms"],lookup[scale,case]["p95_ms"])
                  for x,scale in zip(POINTS,LADDER) if (scale,case) in lookup and lookup[scale,case]["p50_ms"] is not None]
        x, p50, p95_values = zip(*points)
        line, = ax.plot(x, p50, marker="o", linewidth=2, color=color, label=KEYS[case])
        for a,b,c in zip(x, p50, p95_values):
            if c is not None:
                ax.vlines(a,b,c,color=line.get_color(),linewidth=1.1)
    ax.axhline(300, color="#7f858a", linestyle="--", linewidth=.8)
    ax.text(1750,325,"300 ms discussion band",color="#555d64",fontsize=8)
    ax.set_yscale("log")
    ax.set(xlabel="Opaque People records (2 Events per record)", ylabel="API RTT (ms, log scale)",
           title="Collection reads scale differently")
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(axis="y", alpha=.23)
    fig.savefig(out/"request-scaling.png", dpi=140)
    plt.close(fig)

    good = [r for r in rows if r.get("kind") == "api" and r.get("phase") == "sample"
            and r.get("run") == "variants" and r.get("ok",False) and r["fixture"].startswith("media-")
            and r["case"] in {"backup-create","backup-export","backup-restore"}]
    if good:
        fig, ax = plt.subplots(figsize=(7.2, 4.1), layout="constrained")
        for case, color in (("backup-create", "#1c7485"), ("backup-export", "#935e17"), ("backup-restore", "#b44129")):
            points = sorted((int(r["fixture"].split("-")[1]),r["ms"]) for r in good if r["case"] == case)
            if points:
                x,y = zip(*points)
                ax.plot(x,y,marker="o",linewidth=2,color=color,label=KEYS[case])
        ax.set(xlabel="Protected 512 × 512 generated PNG files", ylabel="Completion (ms)",
               title="Encrypted backup operations by media volume")
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=.23)
        fig.savefig(out/"archive-media.png", dpi=140)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows = read(args.raw)
    groups = defaultdict(list)
    for r in rows:
        if r.get("phase") == "sample" and "ok" in r and "case" in r:
            groups[r["run"],r["kind"],r["fixture"],r["case"]].append(r)
    summary = [stats_row(k,v) for k,v in sorted(groups.items())]
    lookup = {(g["fixture"],g["case"]):g for g in summary if g["run"] == "api" and g["layer"] == "api"}
    with (args.out/"latency.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=summary[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    with (args.out/"matrix.md").open("w") as stream:
        stream.write("# Response-time and scaling matrix\n\n")
        stream.write("API round trips in milliseconds. Cells show p50 / p95 for short cases and observed durations for archive, check and export completions. A dash means the case did not run at that scale. The detailed CSV includes attempts, refusals, minimum, maximum, sample standard deviation, response bytes and feedback observations.\n\n")
        stream.write("| Operation | Empty | Small | Medium | Large | Stress |\n")
        stream.write("| --- | ---: | ---: | ---: | ---: | ---: |\n")
        for case,label in KEYS.items():
            line = [label]
            for scale in LADDER:
                x = lookup.get((scale,case))
                if case in ("draft-sessions","draft-count") and scale == "empty":
                    x = next((r for r in summary if r["fixture"]=="first-run" and r["case"]==case),None)
                if not x:
                    line.append("—")
                elif x["valid"] == 0:
                    line.append(f"{x['attempted']} attempts, {x['timeouts']} timeouts")
                elif case in EXPENSIVE:
                    line.append(", ".join(f"{float(n):,.1f}" for n in x["individual_ms"].split(";") if n))
                else:
                    value = f"{x['p50_ms']:,.1f}"
                    if x["p95_ms"] is not None:
                        value += f" / {x['p95_ms']:,.1f}"
                    else:
                        value += f" (n={x['valid']})"
                    line.append(value + (f" ({x['unexpected']} failed)" if x["unexpected"] else ""))
            stream.write("| " + " | ".join(line) + " |\n")
        stream.write("\n![API latency by scale](request-scaling.png)\n\nDots show medians. Stems reach p95 where at least 20 trials succeeded.\n")
        if any(r["fixture"] == "media-32" for r in summary):
            stream.write("\n![Archive completion as protected media grows](archive-media.png)\n")
    compare_cases = {
        "browser": {"ui-sign-in", "ui-find-search", "ui-events", "ui-events-next", "ui-events-search",
                    "ui-people", "ui-people-first-open", "ui-people-search", "ui-settings", "ui-settings-backups",
                    "ui-draft-skip", "ui-backup-create", "ui-integrity", "ui-diagnostic"},
        "startup": {"fresh-process-ready"},
        "skip-ui": {"ui-draft-skip"},
        "variants": {"people-list", "events-first", "integrity", "diagnostic", "draft-snapshot",
                     "draft-skip", "draft-groups-mock", "backup-create", "backup-export", "backup-restore"},
        "breadth": {"sign-in", "viewer-read", "viewer-refused", "people-four-clients", "people-during-backup", "background-backup"},
        "safety": {"recovery-code-response", "proof-poll-observed"},
    }
    with (args.out/"matrix.md").open("a") as stream:
        stream.write("\n## Browser, startup and independent workloads\n\n")
        stream.write("All durations are milliseconds. The feedback median uses only trials where the defined marker was observed. A dash indicates that the case measured only completion or the marker did not appear. See the CSV for response sizes and dispersion.\n\n")
        stream.write("| Run | Fixture | Case | Valid / attempts | Feedback median | Completion median or individual durations | Max |\n")
        stream.write("| --- | --- | --- | ---: | ---: | ---: | ---: |\n")
        for g in summary:
            if g["case"] not in compare_cases.get(g["run"], set()):
                continue
            f = lambda val: f"{val:,.1f}" if val is not None else "—"
            samples = (", ".join(f(float(i)) for i in g["individual_ms"].split(";") if i)
                       if g["case"] in EXPENSIVE else f(g["p50_ms"]))
            stream.write(f"| {g['run']} | {g['fixture']} | {g['case']} | {g['valid']}/{g['attempted']} | "
                         f"{f(g['feedback_p50_ms'])} | {samples or '—'} | {f(g['max_ms'])} |\n")
    chart(args.out, lookup, rows)

    fixture_rows = [r for r in rows if r["kind"] == "fixture"]
    (args.out/"fixtures.json").write_text(json.dumps(fixture_rows,indent=2)+"\n")
    resources = [r for r in rows if r["kind"] == "resources"]
    with (args.out/"resources.csv").open("w", newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["run","fixture","parent_cpu_ms_delta","rss_before_kib","rss_after_kib","cumulative_peak_rss_kib",
                         "kernel_read_bytes_delta","kernel_write_bytes_delta","read_syscall_bytes_delta","write_syscall_bytes_delta"])
        for r in resources:
            before, after = r["before"], r["after"]
            writer.writerow([r["run"],r["fixture"],round(after["cpu_ms"]-before["cpu_ms"],3),before.get("VmRSS"),
                after.get("VmRSS"),after.get("VmHWM"),*[after.get(x,0)-before.get(x,0) for x in ("read_bytes","write_bytes","rchar","wchar")]])
    failures = [r for r in rows if r.get("ok") is False]
    (args.out/"failures.json").write_text(json.dumps(failures,indent=2)+"\n")
    print(f"{len(rows)} raw rows; {len(summary)} matrix rows; {len(failures)} unexpected statuses or harness failures")


if __name__ == "__main__":
    main()
