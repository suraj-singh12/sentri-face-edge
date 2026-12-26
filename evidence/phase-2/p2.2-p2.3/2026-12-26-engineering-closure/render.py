"""Render the standalone offline report from summary.json. Standard library only.

    python render.py summary.json > SentriFace-Phase2-Engineering-Closure.html
"""
import html
import json
import sys

E = html.escape
GH = "https://github.com/suraj-singh12/sentri-face-edge"


def link(url, text):
    return f'<a href="{E(url)}">{E(text)}</a>'


def table(head, rows, cls=""):
    out = [f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{E(h)}</th>" for h in head) + "</tr></thead><tbody>"]
    for row in rows:
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def badge(ok, text=None):
    return f'<span class="b {"ok" if ok else "no"}">{E(text or ("PASS" if ok else "FAIL"))}</span>'


def render(s):
    parts = []
    add = parts.append
    final = s["runs"][-1]
    green = all(h["green"] for h in final["hosts"].values())
    add(f"<h1>{E(s['title'])}</h1>")
    add(f"<p class='meta'>{E(s['date'])} · Research branch <code>{E(s['branch'])}</code> · "
        f"{link(GH + '/pull/' + str(s['pr']), 'PR #' + str(s['pr']))} · "
        f"Tested revision <code>{E(final['sha'])}</code> · Research head when archived <code>{E(s['head'])}</code></p>")
    add("<div class='callout'><strong>Decision: continue independent qualification.</strong> "
        + E(s["headline"]) + "</div>")

    add("<h2>1 · Final consolidated CI result</h2>")
    add(f"<p>{badge(green, 'ALL HOSTS GREEN' if green else 'NOT GREEN')} "
        f"{link(final['url'], 'Workflow run ' + str(final['id']))} on "
        f"{link(GH + '/commit/' + final['sha'], final['sha'])}. {E(s['scope_note'])}</p>")
    rows = []
    for run in s["runs"]:
        for name, h in run["hosts"].items():
            t = h["totals"]
            extra = []
            if h.get("node"):
                extra.append(f"Node {h['node']['pass']}/{h['node']['tests']}")
            if "ui_bundle_matches" in h:
                extra.append("UI bundle " + ("matches" if h["ui_bundle_matches"] else "differs"))
            rows.append([link(run["url"], str(run["id"])), f"<code>{E(run['sha'][:12])}</code>",
                         link(h["job"], name), badge(h["green"]), str(t["passed"]), str(t["skipped"]),
                         str(t["failed"] + t["errors"]), E(", ".join(extra))])
    add(table(["Run", "Revision", "Host", "Result", "Passed", "Skipped", "Failed", "Other"], rows))
    add("<p class='note'>" + E(s["skip_note"]) + "</p>")
    lanes = sorted({lane for h in final["hosts"].values() for lane in h["lanes"]})
    rows = [[E(lane)] + [(str(h["lanes"][lane]["passed"]) if lane in h["lanes"] else "—")
                         for h in final["hosts"].values()] for lane in lanes]
    add("<h3>Lanes in the final run (passed cases)</h3>")
    add(table(["Lane"] + list(final["hosts"]), rows))
    add("<h3>Defects found and fixed</h3><ul>" + "".join(
        f"<li><strong>{E(f['id'])} · {E(f['issue'])}.</strong> {E(f['text'])} "
        f"{link(GH + '/commit/' + f['commit'], f['commit'][:12])}</li>" for f in s["fixes"]) + "</ul>")

    add("<h2>2 · Exact tested revisions</h2>")
    add(table(["Item", "Revision"], [[E(k), f"<code>{E(v)}</code>"] for k, v in s["revisions"].items()]))

    add("<h2>3 · Platform acceptance matrix</h2>")
    add(table(["Check", "Linux x64", "macOS ARM64", "Windows x64", "Scope"],
              [[E(r[0])] + [badge(c == "PASS", c) if c in ("PASS", "FAIL") else E(c) for c in r[1:4]] + [E(r[4])]
               for r in s["platform_matrix"]]))
    add("<p class='note'>" + E(s["platform_note"]) + "</p>")

    add("<h2>4 · Existing photographic evidence (historical, exploratory)</h2>")
    add(table(["Cohort", "Arm", "Result", "Limits"], [[E(c) for c in r] for r in s["photographic"]]))

    add("<h2>5 · Dataset recovery status</h2>")
    add(table(["Cohort", "Preserved", "Missing", "Verdict"], [[E(c) for c in r] for r in s["recovery"]]))
    add("<p>" + E(s["recovery_note"]) + "</p>")

    add("<h2>6 · Recommended acquisition shortlist</h2>")
    for i, d in enumerate(s["shortlist"], 1):
        add(f"<h3>{i} · {E(d['name'])}</h3>")
        add(table(["Field", "Finding"], [[E(k), E(v)] for k, v in d["fields"].items()], "kv"))
    add("<p class='note'>" + E(s["shortlist_note"]) + "</p>")

    add("<h2>7 · InsightFace baseline requirements (#212)</h2>")
    add(table(["Bundle file", "Upstream file", "Source", "SHA-256"],
              [[f"<code>{E(r[0])}</code>", E(r[1]), E(r[2]), f"<code>{E(r[3])}</code>"] for r in s["baseline"]["files"]]))
    add("<ol>" + "".join(f"<li>{E(x)}</li>" for x in s["baseline"]["checklist"]) + "</ol>")

    add("<h2>8 · Recognition-policy decision table (proposal, not implemented)</h2>")
    add("<p>" + E(s["policy_note"]) + "</p>")
    add(table(["Topic", "Application today", "Evaluator", "Recommended", "Trade-off"],
              [[E(c) for c in r] for r in s["policy"]]))

    add("<h2>9 · Remaining acceptance by issue</h2>")
    add(table(["Issue", "State", "Remaining requirement", "Who"],
              [[link(GH + "/issues/" + r[0].lstrip("#"), r[0]), E(r[1]), E(r[2]), E(r[3])] for r in s["issues"]]))

    add("<h2>10 · Recommended next private evaluation</h2>")
    add("<ol>" + "".join(f"<li>{E(x)}</li>" for x in s["procedure"]) + "</ol>")
    add("<p>" + E(s["next"]) + "</p>")
    add("<h2>Boundaries</h2><ul>" + "".join(f"<li>{E(x)}</li>" for x in s["boundaries"]) + "</ul>")

    css = ("body{font:15px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1d1d1f;max-width:1100px;"
           "margin:2em auto;padding:0 1.2em}h1{font-size:1.7em;margin-bottom:.2em}h2{margin-top:1.8em;border-bottom:1px "
           "solid #ddd;padding-bottom:.2em}h3{margin-top:1.2em}table{border-collapse:collapse;width:100%;margin:.6em 0;"
           "font-size:.92em}th,td{border:1px solid #d9d9de;padding:.35em .5em;text-align:left;vertical-align:top}"
           "th{background:#f4f4f6}code{font:.88em ui-monospace,Menlo,Consolas,monospace;word-break:break-all}"
           ".meta{color:#555}.note{color:#555;font-size:.9em}.callout{background:#eef5ff;border-left:4px solid #2f6fd6;"
           "padding:.7em 1em;margin:1em 0}.b{display:inline-block;padding:0 .45em;border-radius:4px;font-weight:600;"
           "font-size:.85em}.ok{background:#e3f6e8;color:#11632b}.no{background:#fde8e8;color:#8d1c1c}"
           ".kv td:first-child{width:22%;font-weight:600}a{color:#2459b5}")
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            "content='width=device-width,initial-scale=1'><title>" + E(s["title"]) + "</title><style>" + css
            + "</style></head><body>" + "".join(parts) + "</body></html>\n")


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as source:
        sys.stdout.write(render(json.load(source)))
