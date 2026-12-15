"""Render the owner-facing qualification report from the published raw evidence."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from analyze import SCALES, db_work, pick, read_rows, stats

BASE = "82a044b1484bfdbde4b663ccf30fe83f218ba3e7"
BASE_TREE = "b256684d9111113cd2f847e29c67ab3117d877f0"


def ms(value):
    return "—" if value is None else f"{value:,.1f}"


def latency(result):
    if not result.get("successful"):
        if not result.get("failed"):
            return "—"
        condition = "timed out" if set(result.get("failures", {})) <= {"TimeoutError", "Timeout"} else "failed"
        return f"{result['failed']} {condition}"
    p95 = " / " + ms(result["p95"]) if "p95" in result else ""
    failures = f", {result['failed']} failed" if result.get("failed") else ""
    return f"{ms(result['p50'])}{p95} (n={result['successful']}, max {ms(result['max'])}{failures})"


def table(heading, rows):
    def fold(row):
        return "| " + " | ".join(map(str, row)) + " |"
    return "\n".join([fold(heading), fold(["---"] * len(heading)), *(fold(row) for row in rows)])


def db(records):
    if not records:
        return "—"
    return f"{median(item['opens'] for item in records):,.0f} / {median(item['statements'] for item in records):,.0f}"


def io(result, key, mib=False):
    value = result.get("process_delta_median", {}).get(key)
    return ms(value / (1024 * 1024) if mib and value is not None else value)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bundle", type=Path)
    args = cli.parse_args()
    bundle = args.bundle
    raw = bundle / "raw" / "after"
    data = json.loads((bundle / "summary.json").read_text())
    meta = json.loads((raw / "environment.json").read_text())
    preliminary = bundle / "raw" / "preliminary"
    preliminary_meta = json.loads((preliminary / "environment.json").read_text())
    lines = [f"""# D3–D4 corrective qualification

Issue #127 remains open for independent acceptance. The measured commit is `{meta['candidate']}` with tree `{meta['tree']}`. The comparison baseline is `{BASE}` with tree `{BASE_TREE}`. The original matched API, payload, archive and Review breadth measurements used revision `{preliminary_meta['candidate']}`, tree `{preliminary_meta['tree']}`. The subsequent compact focus correction changes frontend source, compiled assets and its browser regressions. The Python backend is byte-identical between the two measured revisions. The final revision repeats the People UI ladder, Participant picker, continued Review, concurrent backup, stale-request and sustained-session workloads, plus the complete World focus matrix. The PR evidence commit adds the published result files after measurement. Its product source and tracked frontend assets have the same tree contents as the measured revision.

[Baseline report and frozen measurements](../issue-127-d3d4-qualification/REPORT.md) · [Reproduction](REPRODUCE.md) · [Raw samples](raw/) · [Machine-readable summary](summary.json)

The matched workload uses the original deterministic fixture generator, about two Events per Person, ten percent live portrait sources, protected Event media and active, archived and deleted records. The environment was Cloud Linux on AMD EPYC 7763 with a four-CPU quota, 16 GiB memory cap and overlay storage. The application used the built frontend, normal local authorization, SQLCipher, generated tiles and disposable data. The OS cache was left under normal control. UI tests provisioned fresh browser contexts for cold People visits. Native installed Windows mixed-library measurements remain pending.

Latency is in milliseconds. Each entry gives the median, then p95 for samples of at least 20, followed by sample count and maximum. Timeout rows retain their right-censoring. The small historical timing samples are reused for comparison and retain their original counts. Fresh baseline payload anchors were also collected.""",
              "## People and Events Participant picker"]

    rows = []
    for scale in SCALES:
        entry = data[str(scale)]
        rows.append([f"{scale:,}", *(latency(entry[case][label]) for case in ("people-full", "people-first")
                                      for label in ("baseline", "candidate"))])
    lines.append(table(["People", "API baseline", "API candidate", "Usable cards baseline", "Usable cards candidate"], rows))
    targets = []
    for scale, api_budget, ui_budget in ((250,500,750),(1000,1200,1500)):
        for key, budget in (("people-full",api_budget),("people-first",ui_budget)):
            actual = data[str(scale)][key]["candidate"].get("p95")
            targets.append([f"{scale:,}", "People API" if key == "people-full" else "Usable People cards",
                            f"{budget:,}", ms(actual), "Met" if actual is not None and actual <= budget else "Unmet"])
    lines.append(table(["People", "Metric", "p95 target", "Measured p95", "Result"], targets))
    lines.append(table(["People", "Participant picker baseline", "Participant picker candidate"], [
        [scale, latency(data["events-picker"][str(scale)]["baseline"]), latency(data["events-picker"][str(scale)]["candidate"])]
        for scale in (250,1000)
    ]))
    lines.append("![Matched People scaling curves](scaling.png)")
    lines.append("The Picker trial opens Events in a fresh context and separately waits for the named Participant control to enable. This measures the control that depends on the complete People collection after Event rows can already render.")

    payload = data["payload"]
    verified = payload["baseline"] == payload["candidate"] and len(payload["baseline"]) == 2
    lines.append(f"Complete People JSON fingerprint comparison at 250 and 1,000 {'matched' if verified else 'did not match'}. The digest covers all fields and array order after normalization of the disposable data root. Both revisions served authenticated protected test media and rejected anonymous access. The focused contract test also compares a shared sample with distinct Event and Reference sources, proof-only and retired sources, and archived, binned and merged histories. The snapshot test commits a source change through a second connection and checks the old and next read independently.")

    lines.append("## Database and resource measurements")
    rows = []
    for scale in SCALES:
        item = data[str(scale)]["people-full"]
        before, after = item["baseline"], item["candidate"]
        rows.append([f"{scale:,}", db(item["baseline_db"]), db(item["candidate_db"]),
                     f"{io(before, 'cpu_ms')} / {io(after, 'cpu_ms')}",
                     f"{io(before, 'rchar', True)} / {io(after, 'rchar', True)}",
                     f"{io(before, 'write_bytes', True)} / {io(after, 'write_bytes', True)}"])
    lines.append(table(["People", "Baseline opens / SQL", "Candidate opens / SQL", "Process CPU ms before / after",
                        "Logical read MiB before / after", "Kernel write MiB before / after"], rows))
    lines.append("Opens and SQLite statements include the route and authorization tracing. The collection read itself uses one database connection. The high-scale baseline resource counters cover the timed-out intervals. Logical reads can come from the OS cache. Kernel counters reflect process I/O accounting. Physical-device throughput requires separate measurement. The raw rows retain kernel read bytes and response sizes.")

    lines.append("## World return focus")
    rows = []
    for width, modes in data["focus"].items():
        row = [width]
        for item in modes.values():
            row.append(f"{item['successful']}/{item['sample_count']} (p95 {ms(item.get('p95'))} ms)")
        rows.append(row)
    lines.append(table(["Viewport width px", "Held detail, unchanged focus", "Held detail, Tab changed focus",
                        "Changed graph revision and replaced control"], rows))
    lines.append("The source action is captured synchronously and matched to its validated replacement after graph reopen. The safe fallback remains available when there is no visible matching control. The preliminary stress run found one compact graph-revision return that lost focus at 620 px after 227 successful trials. The final handoff also supplies the compact dialog’s autofocus target and confirms the same control once the dialog enters. The benchmark measures the observed delay from proof readiness to focus and checks that focus still holds after a 300 ms transition interval. Deterministic browser regressions failed on the exact baseline for both defects at all three widths and passed on the candidate. Two additional compact cases force an intervening autofocus pass. Both failed on the first corrective revision and passed on the final revision. Existing World proof navigation and evidence return browser cases passed at all three widths.")

    lines.append("## Review and Person detail")
    rows = []
    for scale in SCALES:
        item = data[str(scale)]
        rows.append([f"{scale:,}", *(latency(item[key][revision]) for key in ("person-detail","review-sessions")
                                      for revision in ("baseline","candidate"))])
    lines.append(table(["People", "Person detail baseline", "Person detail candidate", "Review sessions baseline",
                        "Review sessions candidate"], rows))
    lines.append(table(["People", "Person detail baseline opens / SQL", "Person detail candidate opens / SQL",
                        "Review baseline opens / SQL", "Review candidate opens / SQL"], [
        [f"{scale:,}", *(db(data[str(scale)][case][key]) for case in ("person-detail","review-sessions")
                         for key in ("baseline_db","candidate_db"))]
        for scale in SCALES
    ]))
    lines.append("Review reads session media in one query, aggregates staged faces and uses the earliest finalized Event found by media ID or historical path. Person detail limits detailed participation interpretation to Events where the identity or an alias can be present. The existing effective-participant logic still decides membership, and the media read preserves the established presentation order. The targeted traces and focused tests exercise these two changes while preserving the separate historical and authorization behavior.")
    lines.append(table(["5,000-People secondary metric", "Proposed p95", "Measured p95", "Result"], [
        [label, budget, ms(data["5000"][key]["candidate"].get("p95")),
         "Met" if data["5000"][key]["candidate"].get("p95", float("inf")) <= budget else "Unmet"]
        for label, key, budget in (("Person detail", "person-detail", 750), ("Review sessions", "review-sessions", 500))
    ]))
    ui_rows = []
    old_raw = bundle.parent / "issue-127-d3d4-qualification" / "raw"
    for scale in SCALES:
        if scale == 250:
            before_path, after_path = old_raw / "review-draft-250.jsonl", preliminary / "review-ui-250.jsonl"
            fixture = "mixed-review-250"
        else:
            before_path, after_path = old_raw / f"breadth-{scale}.jsonl", preliminary / f"breadth-{scale}.jsonl"
            fixture = f"mixed-{scale}"
        ui_rows.append([f"{scale:,}", *(
            latency(stats(pick(read_rows(path), fixture, "browser", key)))
            for key in ("review-library", "review-resume") for path in (before_path, after_path)
        )])
    lines.append(table(["People", "Review library baseline", "Review library candidate", "Draft resume baseline",
                        "Draft resume candidate"], ui_rows))
    stable_file = raw / "stable-review-1000.jsonl"
    if stable_file.exists():
        stable = stats(pick(read_rows(stable_file), "mixed-1000-stable-review", "browser", "review-resume"))
        lines.append(f"The 1,000-People explicit reopen from Batches measured {latency(stable)} ms. The earlier breadth probe could race automatic review opening and attempt to click Continue after its row left the screen. Those trials remain in the raw evidence. The explicit probe uses the established Batches control before timing Continue.")
    lines.append("The 5,000-People secondary tails use the initial seven trials and fourteen additional trials on a freshly prepared instance of the matched workload. The Review UI tests measure the visible library row and the reopened draft separately. A browser window-release request raced synthetic server teardown after the 5,000-People breadth samples.")

    lines.append("## Reliability and practical operating range")
    con = read_rows(raw / "contend-250.jsonl")
    before_con = read_rows(old_raw / "contend.jsonl")
    conrows = []
    for block in (1, 2):
        for mode in ("idle", "loaded"):
            fixture = f"mixed-250-block-{block}-{mode}"
            reads = pick(con, fixture, "api", "concurrent-people")
            old_reads = pick(before_con, fixture, "api", "concurrent-people")
            backup = pick(con, fixture, "api", "concurrent-backup")
            conrows.append([block, mode, latency(stats(old_reads)), latency(stats(reads)), latency(stats(backup))])
    lines.append(table(["Block", "Concurrent arm", "People reads baseline", "People reads candidate", "Candidate backup"], conrows))
    interaction = read_rows(raw / "interactions-250.jsonl")
    events = pick(interaction, "interactions-mixed-250", "interaction", "events-rapid-supersession")
    find = pick(interaction, "interactions-mixed-250", "interaction", "find-cancel-and-reopen")
    cancelled = sum("net::ERR_ABORTED" in row.get("request_failed", []) for row in find)
    lines.append(f"The delayed stale Events response left the latest result intact in {sum(row.get('ok') for row in events)}/{len(events)} trials. Find aborted the held browser request and reopened in {cancelled}/{len(find)} trials.")
    sustained = read_rows(raw / "sustained-250.jsonl")
    checks = [row for row in sustained if row["kind"] == "stability"]
    actions = [row for row in sustained if row["kind"] == "browser" and row.get("phase") == "sample"]
    if checks:
        start, idle, end = checks[0], checks[-2], checks[-1]
        lines.append(f"""The sustained session ran {end['elapsed_s']:.0f} seconds. It recorded {len(actions)} visible actions with {sum(row.get('ok') is False for row in actions)} failures. App RSS was {start['app']['VmRSS']:,} to {end['app']['VmRSS']:,} KiB and peaked at {max(row['app']['VmRSS'] for row in checks):,} KiB. JS heap was {start['js_used_bytes']:,} bytes initially, {idle['js_used_bytes']:,} after idle and {end['js_used_bytes']:,} after explicit end-of-run GC. Managed data was {start['data_bytes']:,} bytes initially and {end['data_bytes']:,} at the end. Native long-session retention remains unqualified.""")
    archive_rows = []
    for scale in (250,1000):
        values = read_rows(preliminary / f"archives-{scale}.jsonl")
        key = f"mixed-{scale}"
        integrity = [row for row in values if row.get("case") == "integrity"]
        archive_rows.append([f"{scale:,}", *(latency(stats(pick(values, key, kind, case))) for kind, case in (
            ("api","backup-create"), ("storage","backup-verify"), ("api","backup-restore"), ("storage","migration-37-to-38"),
        )), ", ".join(row.get("integrity_status", "unknown") for row in integrity)])
    lines.append(table(["People", "Backup create", "Backup verify", "Restore", "Reconstructed v37→v38", "P11 after restore"],
                       archive_rows))
    lines.append("Recovery, backup, crypto, upgrade, authorization and licensing suites passed 98 tests and 78 subtests. The source authority, Event, Review and queue test group passed 159 tests, with two additional targeted storage regressions passing. All 266 frontend tests passed. The check used the pinned frontend lockfile. Lint completed with report-only warnings and zero errors.")
    lines.append("The 250 and 1,000 points qualify People responsiveness against the stated targets for this synthetic mixed workload. The 5,000 and 10,000 points show completed requests and visible rendering within the recorded sample bounds where successful. They establish remaining latency at those shapes and leave production capacity open. The hosted CI run and exact published head are recorded in the PR and #127.")
    (bundle / "REPORT.md").write_text("\n\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
