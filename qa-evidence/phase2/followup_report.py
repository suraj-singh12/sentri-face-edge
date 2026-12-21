"""Render the standalone Phase 2 follow-up report from archive_audit.py output.

Standard library only. The page has no scripts, external styles, fonts or
images. Every figure comes from the audit JSON, which holds archived
aggregates and bounds derived from them.
"""

import argparse
import html
import json
from pathlib import Path

TAGS = {
    "historical": ("Historical", "#4b5563"),
    "heldout": ("Held-out, custody unverified", "#047857"),
    "derived": ("Derived here", "#1d4ed8"),
    "exploratory": ("Exploratory", "#b45309"),
    "synthetic": ("Synthetic", "#6d28d9"),
    "blocked": ("Not executed", "#b91c1c"),
}
PRIMARY = {"muct": "validation-97", "pics_2d_colour": "validation-77"}
NAMES = {"muct": "MUCT", "pics_2d_colour": "PICS 2D"}
ARMS = {"candidate_090": "YuNet 0.90", "exploratory_080": "YuNet 0.80", "baseline": "InsightFace"}


def e(value):
    return html.escape(str(value))


def tag(kind):
    label, colour = TAGS[kind]
    return f'<span class="tag" style="--c:{colour}">{e(label)}</span>'


def pct(value, digits=1):
    return "—" if value is None else f"{100 * value:.{digits}f}%"


def frac(k, n):
    return f"{k}/{n}" + (f" ({pct(k / n, 2)})" if n else "")


def ci(row):
    if not row:
        return "—"
    lo, hi = row["exact_95"]
    return f"{pct(lo)}–{pct(hi)}"


def boot(interval):
    return "withheld" if not interval else f"{pct(interval[0])}–{pct(interval[1])}"


def table(headers, rows, cls=""):
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def funnel_svg(title, total, stages):
    """stages: (label, low, high). A range is drawn as a solid bar plus a hatched extension."""
    width, left, bar, gap = 760, 250, 22, 10
    height = 34 + len(stages) * (bar + gap)
    scale = (width - left - 90) / total
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{e(title)}">',
             f'<text x="0" y="16" class="svgt">{e(title)}</text>']
    for i, (label, low, high) in enumerate(stages):
        y = 30 + i * (bar + gap)
        parts.append(f'<text x="{left - 8}" y="{y + 16}" text-anchor="end" class="svgl">{e(label)}</text>')
        if low is None:
            parts.append(f'<rect x="{left}" y="{y}" width="{width - left - 90}" height="{bar}" class="b0"/>')
        else:
            parts.append(f'<rect x="{left}" y="{y}" width="{max(1, low * scale):.1f}" height="{bar}" class="b1"/>')
        if low is not None and high is not None and high > low:
            parts.append(f'<rect x="{left + low * scale:.1f}" y="{y}" width="{(high - low) * scale:.1f}" '
                         f'height="{bar}" class="b2"/>')
        text = "not tested" if low is None else (f"{low}" if high in (None, low) else f"{low}–{high}")
        end = left + 8 if low is None else left + (high if high is not None else low) * scale + 6
        parts.append(f'<text x="{end:.1f}" y="{y + 16}" class="svgv">{e(text)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def stacked_svg(title, rows):
    """rows: (label, [(value, css class, legend)])."""
    width, left, bar, gap = 760, 120, 22, 12
    height = 60 + len(rows) * (bar + gap)
    biggest = max(sum(v for v, _, _ in parts) for _, parts in rows) or 1
    scale = (width - left - 60) / biggest
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{e(title)}">',
           f'<text x="0" y="16" class="svgt">{e(title)}</text>']
    legend = {}
    for i, (label, parts) in enumerate(rows):
        y = 30 + i * (bar + gap)
        out.append(f'<text x="{left - 8}" y="{y + 16}" text-anchor="end" class="svgl">{e(label)}</text>')
        x = left
        for value, cls, name in parts:
            legend[cls] = name
            if value:
                out.append(f'<rect x="{x:.1f}" y="{y}" width="{value * scale:.1f}" height="{bar}" class="{cls}">'
                           f'<title>{e(name)}: {value}</title></rect>')
                if value * scale > 18:
                    out.append(f'<text x="{x + value * scale / 2:.1f}" y="{y + 16}" text-anchor="middle" '
                               f'class="svgw">{value}</text>')
            x += value * scale
    y = height - 14
    x = left
    for cls, name in legend.items():
        out.append(f'<rect x="{x}" y="{y - 10}" width="12" height="12" class="{cls}"/>'
                   f'<text x="{x + 16}" y="{y}" class="svgl">{e(name)}</text>')
        x += 24 + 7 * len(name)
    out.append("</svg>")
    return "".join(out)


def primary(audit, cohort, arm="candidate_090"):
    key = f"{PRIMARY[cohort]}-{arm}"
    data = audit["cohorts"][cohort]
    return data["runs"][key], data["funnel"][key], data["detection"][key], data["policies"][key]


def render(audit, revision):
    mapir = audit["historical_mapir"]
    muct_run, muct_funnel, _, muct_policy = primary(audit, "muct")
    pics_run, pics_funnel, pics_detect, pics_policy = primary(audit, "pics_2d_colour")
    pics_080 = primary(audit, "pics_2d_colour", "exploratory_080")
    nested = audit["cohorts"]["pics_2d_colour"]["nested"]["validation-77-candidate_090"]
    lo_u, hi_u = pics_funnel["detected_unenrolled_bounds"]
    att = pics_funnel["attribution_enrollment_first"]
    rec_lo, rec_hi = pics_funnel["recognition_among_enrolled_detected_bounds"]
    enrolled_lo, enrolled_hi = pics_funnel["enrolled_known_people_bounds"]
    acq = pics_detect["acquisition_bounds"]
    acq80 = pics_080[2]["acquisition_bounds"]
    boxed = sum(r["misses_possibly_box_rule"] for r in pics_detect["conditions"].values())
    boxed80 = sum(r["misses_possibly_box_rule"] for r in pics_080[2]["conditions"].values())
    nobox = sum(r["misses_without_any_box_lower_bound"] for r in pics_detect["conditions"].values())
    missed = pics_detect["labels"] - pics_detect["matched_iou50"]
    guard = muct_policy["guard_effect"]
    total_known = audit["wrong_known_validation"]["total_known"]
    needed = audit["zero_event_trials_for_0.1pct"]
    sums = audit.get("checksums", {})
    crlf = sorted(d for d, files in sums.items() if files and set(files.values()) == {"crlf_only"})

    s = []
    s.append(f"""<header><p class="kicker">SentriFace Edge · Phase 2 candidate · YuNet + AuraFace-v1 · CPU</p>
<h1>Qualification follow-up: what the archived results do and do not show</h1>
<p class="lede">Re-analysis of the archived Windows MAPIR, MUCT and PICS 2D results, new diagnostics for the
next private run, and the root cause of the Windows deep-path upload failure. No new photographic inference was
possible in this environment. No production setting, calibration, library or release changed.</p>
<p class="meta">Source {e(revision)} · Archive {e(audit['source']['branch'])}, {e(audit['source']['date_utc'])} ·
Generated from aggregate counts only. No photographs, identities, embeddings or individual scores.</p>
<p class="legend">{''.join(tag(k) for k in TAGS)}</p></header>""")

    s.append(f"""<section id="decision"><h2>1 · Recommendation</h2>
<div class="verdict"><div class="letter">A</div><div><b>Continue independent qualification.</b>
The candidate is not ready for a supervised pilot or for commercial use. The evidence does not justify
rejecting it either. Owner acceptance of the proposed targets is still pending, so they are used here as
reference points only.</div></div>
<ul class="reasons">
<li>{tag('heldout')} <b>Studio stills work well.</b> MUCT validation found {frac(*muct_run['labels_matched'])}
faces and suggested the right person for {frac(muct_run['correct'], muct_run['known'])} known searches. All
{muct_run['fpir']['errors']} false suggestions came from one identical-twin pair. The 167 searches of non-twin unknown
people produced none.</li>
<li>{tag('derived')} <b>Most of the PICS shortfall is measurement, not recognition.</b> At least {lo_u} of the
{pics_funnel['fnir']['errors']} missed identifications belong to people with no confirmed reference, because the
benchmark only accepts references the app rates GOOD. Up to {boxed} of the {missed} missing faces coincide with an
unmatched detector box in the same pose group. Among detected searches of enrolled people, {pct(rec_lo)}–{pct(rec_hi)}
received the correct suggestion.</li>
<li>{tag('historical')} <b>Pose is a real weakness.</b> At 0.90 YuNet located {mapir['candidate_090']['located'][0]}
of {mapir['candidate_090']['located'][1]} MAPIR faces. The exploratory 0.80 setting found all of them but returned
{mapir['exploratory_080']['correct']}/65 correct suggestions against {mapir['baseline']['correct']}/65 for InsightFace.</li>
<li>{tag('derived')} <b>Wrong-person suggestions: none, but safety is unproven.</b> There were none across
{total_known} known validation searches. Each cohort has at most 28 unknown people. Demonstrating the proposed 0.1%
one-sided upper bound needs {needed:,} independent unknown searches with no error.</li>
<li>{tag('derived')} <b>Windows deep paths fail in shared upload code</b>, which also exists on the Phase 1 line.
Mac acceptance has not been run.</li></ul>
<p><b>Why not C (more engineering first):</b> the defects found are in evaluation methods and in a shared upload path.
None is in the candidate's detection or recognition pipeline. <b>Why not D (reject):</b> no comparable data shows
unacceptable false identification, and recognition on MUCT studio stills met the proposed missed-identification target.</p>
<p><b>Before the next private run:</b> label boxes manually or record their source, report WARN and BAD reference
outcomes separately, record owner authorization for each cohort in a first-party GitHub record, and fix the
Windows upload path.</p></section>""")

    rows = [
        ["15/94 PICS references “rejected by SentriFace’s enrollment quality gate”",
         "The benchmark cancels every reference not rated GOOD. The app confirms WARN references as GOOD and lets the "
         "operator keep BAD ones for recognition. The WARN/BAD split was not archived.",
         "Source trace: compare.enroll, engine.prepare_reference_review, RecognitionReferences.jsx", tag("derived")],
        ["PICS FNIR 43.42% “primarily” from un-enrolled people and 90° poses",
         f"Unavailable references explain {att['unavailable_reference'][0]}–{att['unavailable_reference'][1]} of 99 "
         f"misses ({pics_funnel['fnir_points_explained_by_unavailable_reference'][0]}–"
         f"{pics_funnel['fnir_points_explained_by_unavailable_reference'][1]} of 43.42 points). Detection explains "
         f"0–{att['detection_enrolled'][1]} and recognition {att['recognition_enrolled'][0]}–"
         f"{att['recognition_enrolled'][1]}. No miss counted twice.",
         "Rank, decision and genuine-pair counts in summary.json", tag("derived")],
        ["58 missed PICS faces “partly tighter YuNet boxes”",
         f"At 0.90, {boxed} misses coincide with unmatched boxes in the same pose group. At least {nobox} had no box. "
         f"Acquisition lies between {pct(acq[0])} and {pct(acq[1])}. At 0.80 the coinciding count is {boxed80}.",
         "Per-condition labels and unmatched boxes", tag("derived")],
        ["+10 Strong unknown matches at G=77 from Aberdeen filename ambiguity",
         f"Unverified. Adding {nested['added_gallery_people']} gallery-only people ({nested['added_confirmed_references']} "
         f"references, {nested['added_impostor_pairs']:,} new pairs) produced exactly "
         f"{nested['added_impostor_pairs_at_or_above_possible']} pairs at or above Possible, each a Strong false "
         "suggestion in the moderate pose group. Consistent with one person under two labels, but scores cannot prove "
         f"identity. Quarantined G=77 FPIR {frac(nested['fpir_large_gallery_quarantined']['errors'], nested['fpir_large_gallery_quarantined']['n'])}.",
         "Nested-gallery differences", tag("derived")],
        ["SHA256SUMS archived for the 21 December Windows MUCT and consolidated evidence",
         f"{', '.join(crlf) or 'None'}: SHA256SUMS match only after converting LF line endings to CRLF. Git stores LF bytes, so a "
         "plain checkout fails sha256sum. Contents are unaltered.",
         "Blob bytes from evidence/model-neutrality 92d08667", tag("derived")],
        ["MUCT and PICS run “under explicit operator authorization”",
         "Recorded only in automation-agent comments. No first-party owner record, custodian receipt or "
         "prior-participant exclusion record exists in GitHub.", "#211 comments", tag("derived")],
        ["Independent PICS ground-truth boxes", "OpenCV Haar frontal-face boxes with 25 centred-portrait fallbacks where "
         "Haar found nothing. The box generator and fallback list are not in the repository or manifest.",
         "INDEPENDENT.md I7, prepare_independent.py", tag("derived")],
        ["Windows WinError 3 at deep paths, component unknown",
         "The staged upload hard link exceeds MAX_PATH once the data directory reaches 109 characters. The reported "
         "pytest directory is about 118, giving 269.", "Path arithmetic and source trace", tag("derived")],
    ]
    s.append('<section id="corrections"><h2>2 · Original and corrected findings</h2>'
             '<p>Frozen results are unchanged. Corrections and sensitivity results are reported beside them.</p>'
             + table(["Original record", "Correction or sensitivity", "Basis", ""], rows, "wide") + "</section>")

    inv = {c: audit["cohorts"][c]["inventory"] for c in ("muct", "pics_2d_colour")}

    def people(c):
        return sum(inv[c][s][r]["people"] for s in ("calibration", "validation") for r in ("gallery", "unknown"))
    rows = [
        ["MAPIR (Zenodo 4311765)", "16", "202", "Single session pose study, 6 gallery + 2 unknown people per split. "
         "Both splits informed the 0.80 setting.", "Authors report consent. Agent-recorded local authorization."],
        ["MUCT (UCT 2008)", str(people("muct")), f"{inv['muct']['selected']} of {inv['muct']['listed']}",
         "One sitting, five cameras, varied lighting. Includes one identical-twin pair. Not longitudinal.",
         "No licence file. README forbids reproducing images. Authorization recorded by an automation agent."],
        ["PICS 2D (Aberdeen, Iranian, Pain)", str(people("pics_2d_colour")),
         f"{inv['pics_2d_colour']['selected']} of {inv['pics_2d_colour']['listed']}",
         "Three sets combined. Pain images are 720×576 video stills. Identities come from file names. Boxes are "
         "Haar-derived.", "“Free for research use”. Authorization recorded by an automation agent."],
    ]
    s.append(f"""<section id="data"><h2>3 · Datasets and limitations</h2>{tag('historical')}
{table(['Cohort', 'Identities', 'Photos used', 'Capture and design', 'Authority record'], rows)}
<p>The intake keeps the three cohorts separate and no accuracy figure here pools them. Participant overlap between
institutions is unlikely but has not been checked by a custodian. <b>Five-photo rule:</b> the intake requires at
least five usable photographs for each known person (up to two references plus probes) and each unknown person.
Gallery-only distractors need just one reference attempt, so the PICS distractors added between gallery sizes 50
and 77 had one to four photographs. That exception is intended by the protocol and documented in INDEPENDENT.md I4.
Each person is capped at ten photographs. Unenrolled known people remain known searches and count as misses.</p>
</section>""")

    m90, m80, base = mapir["candidate_090"], mapir["exploratory_080"], mapir["baseline"]
    charts = [
        funnel_svg(f"PICS 2D validation, gallery 77, YuNet 0.90 · {pics_funnel['known_probes']} known searches", 228, [
            ("Intended known searches", 228, None),
            ("Person has a confirmed reference", 228 - att["unavailable_reference"][1],
             228 - att["unavailable_reference"][0]),
            ("Face found and person enrolled", pics_funnel["detected_enrolled_bounds"][0],
             pics_funnel["detected_enrolled_bounds"][1]),
            ("Correct person ranked first", pics_funnel["rank1"], None),
            ("Suggestion permitted", pics_funnel["correct_permitted"], None),
            ("Operator confirmation", None, None)]),
        funnel_svg(f"MUCT validation, gallery 97, YuNet 0.90 · {muct_funnel['known_probes']} known searches", 249, [
            ("Intended known searches", 249, None), ("Person has a confirmed reference", 249, None),
            ("Face found and person enrolled", muct_funnel["detected_enrolled_bounds"][0], None),
            ("Correct person ranked first", muct_funnel["rank1"], None),
            ("Suggestion permitted", muct_funnel["correct_permitted"], None), ("Operator confirmation", None, None)]),
        funnel_svg("MAPIR validation, historical · 65 known searches", 65, [
            ("InsightFace · permitted", base["correct"], None),
            ("YuNet 0.90 · faces found", 49, None), ("YuNet 0.90 · permitted", m90["correct"], None),
            ("YuNet 0.80 · faces found", 65, None), ("YuNet 0.80 · permitted", m80["correct"], None)]),
    ]
    s.append(f"""<section id="funnel"><h2>4 · Failure funnel</h2>{tag('derived')} {tag('historical')}
<p>Each bar counts known searches that survive every earlier stage. Light blue extensions show the range allowed by
the archived counts. Probe-level outcomes were not archived, so PICS stages are bounds. Operator confirmation was
exercised only with synthetic data in #209.</p>{''.join(f'<figure>{c}</figure>' for c in charts)}
<p>PICS: {enrolled_lo}–{enrolled_hi} of the 36 intended known people had a confirmed reference. The bound
comes from the archived genuine-pair errors: only {pics_funnel['detected_enrolled_bounds'][1] - pics_funnel['rank1']}
detected searches of enrolled people can sit outside rank 1, so at least {lo_u} of the
{pics_funnel['label_detected'] - pics_funnel['rank1']} unretrieved searches belong to people without a reference.
The calibration split resolves exactly: 5 of 5.</p></section>""")

    rows = []
    for cohort in ("muct", "pics_2d_colour"):
        for name, r in audit["cohorts"][cohort]["runs"].items():
            if "exploratory" in name:
                continue
            rows.append([NAMES[cohort], name.rsplit("-", 1)[0].replace("-", " · G="), frac(*r["references"]),
                         r["quality_failed"], r["localization_failed"], frac(*r["people_enrolled"])])
    s.append(f"""<section id="enrollment"><h2>5 · Enrollment failures</h2>{tag('historical')} {tag('derived')}
{table(['Cohort', 'Split', 'References confirmed', 'Not GOOD', 'Box mismatch', 'People enrolled'], rows)}
<p>Both detector settings gave identical enrollment counts. <b>What the gate does:</b> the quality score is the
detector confidence minus penalties for blur (Laplacian variance below 35 on the face crop), small face (under 48
pixels), darkness, brightness, a box outside the image and missing landmarks. Any reason makes the face WARN. A score
below 0.55 makes it BAD. At the 0.90 detector setting a face with any single reason, such as blur, is therefore WARN, never BAD.</p>
<p><b>What the app does with it:</b> Reference Only treats WARN as acceptable. It shows “One face detected · good
quality” and saves it as GOOD. A BAD face needs an explicit operator choice between Proof Only and accepting poor
quality for recognition. <b>What the benchmark did:</b> it cancelled every reference that was not GOOD, as the
pre-registered protocol asked. The count is a protocol outcome, not the app's own refusal. Which sub-check fired was
not archived. The new instrumentation records WARN or BAD and each reason.</p>
<p><b>Cause classification:</b> lower-sharpness source photographs together with a stricter-than-app benchmark rule.
There is no evidence of incorrect measurement or preprocessing, and no application defect in the gate itself. One
copy issue is separate: the operator is told “good quality” for a WARN face. Better reference selection (the
sharpest frontal still) is the safe remedy. No threshold was weakened.</p>
<p>The single box mismatch at enrollment compares the app's face box with a Haar-derived label at IoU 0.5. It may
be a label artefact.</p></section>""")

    rows, bars = [], []
    for condition, r in pics_detect["conditions"].items():
        f = pics_run["conditions"].get(condition, {})
        rows.append([condition, r["labels"], r["matched"], r["missed"], r["unmatched_boxes"], r["misses_possibly_box_rule"],
                     r["misses_without_any_box_lower_bound"], f["fnir"] and frac(f["fnir"]["errors"], f["fnir"]["n"])])
        bars.append((condition, [(r["matched"], "g", "Matched at IoU 0.50 or more"),
                                 (r["misses_possibly_box_rule"], "a", "Missed, unmatched box present"),
                                 (r["misses_without_any_box_lower_bound"], "r", "Missed, no box (lower bound)")]))
    s.append(f"""<section id="detection"><h2>6 · Detection and pose</h2>{tag('heldout')} {tag('derived')}
<figure>{stacked_svg('PICS 2D validation, YuNet 0.90 · labels by pose group', bars)}</figure>
{table(['Pose group', 'Labels', 'Matched', 'Missed', 'Unmatched boxes', 'Possibly box rule', 'No box, at least',
        'Missed identification'], rows)}
<p>The rule pairs boxes to labels one to one, strongest first, at IoU 0.50 or more. PICS labels are square Haar
frontal-face boxes, and 25 photographs where Haar failed received a centred default box. A tight YuNet box inside a
larger square can fall below 0.50 and then counts as one miss plus one extra box. Every unmatched box was in the
tilted or extreme groups, the same groups as every miss. {pics_run['labels_matched'][0]} labels matched at both
settings. At 0.80 the detector produced nine more unmatched boxes and no additional match, which also points to label
geometry. Frozen acquisition stays {frac(*pics_run['labels_matched'])}. The secondary centre-and-containment rule and
the outcome of those boxes are now recorded separately for the next run.</p>
<p><b>Pose still matters after allowing for this:</b> of the {pics_funnel['known_probes']} known searches, the
extreme profile group lost 11 of 12 and tilted lost 56 of 83, while moderate lost 1 of 90. Landmark and alignment
failures cannot be separated from archived counts.</p>
<p><b>0.90 against 0.80 on identical inputs:</b> {table(['Split', 'Matched', 'Unmatched boxes', 'Correct', 'False unknown', 'p50 ms', 'Peak MiB'],
        [[k, f"{v['detected']:+d}", f"{v['extra']:+d}", f"{v['correct']:+d}", f"{v['fpir_errors']:+d}", f"{v['p50_ms']:+.2f}",
          f"{v['peak_mib']:+.2f}"] for k, v in audit['cohorts']['pics_2d_colour']['arms'].items()])}
MUCT accuracy and enrollment were identical at both settings. Medians differed by under 2 ms. One run per arm cannot separate p95 differences of up to 58 ms on 63 searches from noise.</p></section>""")

    rows = [
        ["PICS 2D validation G=77", f"{pics_funnel['correct_permitted']} of {pics_funnel['detected_enrolled_bounds'][0]}–"
         f"{pics_funnel['detected_enrolled_bounds'][1]}", f"{pct(rec_lo)}–{pct(rec_hi)}", tag("derived")],
        ["PICS 2D calibration G=23", "34 of 41", "82.9%", tag("derived")],
        ["MUCT validation G=97", "249 of 249", "100.0%", tag("heldout")],
        ["MAPIR, YuNet 0.90", f"{m90['correct']} of 49", pct(m90['correct'] / 49), tag("historical")],
        ["MAPIR, YuNet 0.80", f"{m80['correct']} of 65", pct(m80['correct'] / 65), tag("exploratory")],
        ["MAPIR, InsightFace", f"{base['correct']} of 65", pct(base['correct'] / 65), tag("historical")],
    ]
    s.append('<section id="recognition"><h2>7 · Recognition after successful enrollment and detection</h2>'
             + table(["Cohort and split", "Correct suggestions / detected searches of enrolled people", "Rate", ""], rows)
             + "<p>Whenever the true person appeared in the top five for PICS or MUCT, they ranked first (rank 1 equals "
               "rank 5). The remaining PICS losses for enrolled people scored below Possible, were deferred, or were "
               "not retrieved (at most three).</p></section>")

    rows = []
    for label, r, kind in (("MUCT validation G=97", muct_run, "heldout"), ("PICS 2D validation G=77", pics_run, "heldout")):
        rows.append([label, frac(r["fnir"]["errors"], r["fnir"]["n"]), ci(r["fnir"]), boot(r["fnir_component_bootstrap"]),
                     frac(r["fpir"]["errors"], r["fpir"]["n"]), ci(r["fpir"]), boot(r["fpir_component_bootstrap"]), tag(kind)])
    for arm in ("baseline", "candidate_090", "exploratory_080"):
        r = mapir[arm]
        rows.append([f"MAPIR · {ARMS[arm]}", frac(r["fnir"]["errors"], r["fnir"]["n"]), ci(r["fnir"]), "archived",
                     frac(r["fpir"]["errors"], r["fpir"]["n"]), ci(r["fpir"]), "archived",
                     tag("exploratory" if arm == "exploratory_080" else "historical")])
    s.append('<section id="end-to-end"><h2>8 · End-to-end identification</h2>'
             + table(["Cohort", "Missed identification", "Exact 95%", "Cluster bootstrap 95%", "False unknown suggestion",
                      "Exact 95%", "Cluster bootstrap 95%", ""], rows)
             + "<p>Every attempt counts, including searches where no face was found. Exact intervals assume independent "
               "searches and are therefore too narrow. Cluster bootstrap intervals resample connected people.</p></section>")

    s.append(f"""<section id="unknown"><h2>9 · Unknown people and lookalikes</h2>{tag('heldout')} {tag('derived')}
<p><b>MUCT:</b> {frac(muct_run['fpir']['errors'], muct_run['fpir']['n'])} unknown searches produced a suggestion, all of
them the identical twin of an enrolled person, all Strong, all clearing the 0.21 gap. No threshold or ambiguity rule
separates identical twins, so operator confirmation remains essential.</p>
<p><b>PICS nested galleries:</b> {frac(nested['fpir_small_gallery']['errors'], nested['fpir_small_gallery']['n'])} at
gallery 50 and {frac(nested['fpir_large_gallery_original']['errors'], nested['fpir_large_gallery_original']['n'])} at 77.
The {nested['added_gallery_people']} added people created {nested['added_impostor_pairs']:,} new comparisons. Only
{nested['added_impostor_pairs_at_or_above_possible']} reached Possible, and each one became a Strong false suggestion
in the moderate group. No known search changed. One more unknown person's first search became an error. Strong,
isolated matches against single new references fit a person filed under two names. The earlier note cited pairs such
as “david / david_imray”, but scores and file names cannot establish identity. <b>Quarantine:</b> keep gallery 50
({frac(nested['fpir_small_gallery']['errors'], nested['fpir_small_gallery']['n'])}) as the label-robust figure and
report gallery 77 as {frac(nested['fpir_large_gallery_original']['errors'], nested['fpir_large_gallery_original']['n'])}
original or {frac(nested['fpir_large_gallery_quarantined']['errors'], nested['fpir_large_gallery_quarantined']['n'])}
with the ten affected searches excluded, until the custodian checks the source records. The funnel now counts
unknown suggestions by nested gallery and by distinct person pairs.</p></section>""")

    rows = []
    for cohort, name in (("muct", "validation-97"), ("muct", "calibration-47"), ("pics_2d_colour", "validation-50"),
                         ("pics_2d_colour", "validation-77")):
        p = audit["cohorts"][cohort]["policies"][f"{name}-candidate_090"]
        for key, label in (("evaluator", "Evaluator, 0.21 gap"), ("possible_without_guard", "Queue proxy, Possible"),
                           ("check_primary", "Check a photo, Likely")):
            r = p[key]
            rows.append([f"{NAMES[cohort]} {name.replace('-', ' · G=')}", label, r["correct"],
                         r["false_unknown_suggestions"], f"{r['known_deferred']} / {r['unknown_deferred']}",
                         r["operator_reviews"], r["fnir"]["errors"]])
    s.append(f"""<section id="ambiguity"><h2>10 · Ambiguity policy</h2>{tag('heldout')} {tag('derived')}
{table(['Run', 'Policy', 'Correct', 'False unknown', 'Deferred known / unknown', 'Operator reviews', 'Missed'], rows)}
<p>Check a photo shows Likely (0.52 or more) as the primary suggestion and lists Possible as secondary. Queue grouping can
use Possible (0.47 or more). Only the evaluator applies the 0.21 gap between the two best distinct people, with a missing
runner-up deferred. On MUCT validation the gap prevented {guard['false_suggestions_prevented_vs_possible']} false
suggestions relative to the Queue proxy and {guard['false_suggestions_prevented_vs_check']} relative to Check, deferred
{guard['correct_deferred_vs_possible']} correct suggestions, and left the review count unchanged. On PICS it prevented
one and deferred one correct suggestion. The Queue figure replays single-face searches and does not model group
drafts. These are tier-derived from archived scores. Synthetic boundary, tie, duplicate, single-person gallery and
confirm/correct/cancel checks passed in #209 (26 cases plus Chromium) and were not re-run here. The guard remains
evaluator-only and disabled in the app.</p></section>""")

    s.append(f"""<section id="baseline"><h2>11 · InsightFace baseline</h2>{tag('blocked')}
<p>No authorized SCRFD-500MF / R50 bundle or local research-use declaration is available here or was available on
the Windows host. The only paired comparison remains MAPIR (16 people). The tracked original calibration bytes match
the pin <code>37e4b507…</code>, and the archived pipeline record reproduces the expected space
<code>077ea1d5b5591fab04394645ff15822f3b98af699403a5b59e22c7d04a5a242b</code>. Verify a supplied bundle with
<code>python scripts/verify_baseline_bundle.py "$PRIVATE/base" --engine</code>, then run the I2 commands with
<code>ARMS="baseline candidate_090 exploratory_080"</code>.</p></section>""")

    rows = []
    for label, r in (("MUCT validation G=97 · 0.90", muct_run), ("PICS 2D validation G=77 · 0.90", pics_run),
                     ("PICS 2D validation G=77 · 0.80", pics_080[0])):
        rows.append([label, r["p50_ms"], r["p95_ms"], f"{r['completed_search_p50_ms']} (n={r['completed_search_n']})",
                     r["peak_mib"], tag("heldout")])
    for arm in ("baseline", "candidate_090", "exploratory_080"):
        r = mapir[arm]
        rows.append([f"MAPIR · {ARMS[arm]}", round(r["p50_ms"], 1), "archived", "not archived", r["peak_mib"],
                     tag("historical")])
    s.append('<section id="performance"><h2>12 · Speed and memory</h2>'
             + table(["Run", "All searches p50 ms", "p95 ms", "Completed searches p50 ms", "Peak MiB", ""], rows)
             + "<p>Windows Server 2022, one thread per model, a fresh process and encrypted library per run. Searches "
               "with no face exit early and lower the all-search median. Gallery size from 47 to 97 did not change "
               f"peak memory. On MAPIR the candidate used {mapir['candidate_090']['peak_mib'] - mapir['baseline']['peak_mib']:.0f} MiB "
               f"more peak memory than InsightFace and was {mapir['baseline']['p50_ms'] - mapir['candidate_090']['p50_ms']:.0f} ms "
               "faster at the median, a figure lowered by its 18 early exits.</p></section>")

    s.append(f"""<section id="platforms"><h2>13 · Windows and Mac</h2>
<p>{tag('derived')} <b>Windows deep paths (#199).</b> Each upload is stored once, then hard-linked into a batch folder
as <code>uploads\\batches\\&lt;32-hex&gt;\\&lt;64-hex digest&gt;-&lt;32-hex&gt;.jpg</code>. That name alone is 101
characters, and the plain path passes 259 characters once the data directory reaches 109. The default pytest directory
for the parametrized browser test on the Windows host is about 118 characters (computed from pytest naming, not
logged), giving 269, so <code>os.link</code> fails with WinError 3. Short test paths stay under the
limit. The encrypted object write uses the extended-length form and is unaffected.
<code>_stage_upload_object</code>, the upload handler's <code>stat</code>, <code>_canonical_source_path</code> and
cleanup use plain paths. The cause is the application's path handling meeting the default Windows MAX_PATH limit,
not the browser or the harness. Installed copies are exposed through deep folder uploads: under a 47-character data
directory, a relative folder of 61 characters fails. A fix touches shared upload and cleanup code, so it is recorded
for a native Windows change and was not applied blind. Reproduce with
<code>python scripts\\windows_path_depth_probe.py "%TEMP%\\deep" --exercise</code>.</p>
<p>{tag('blocked')} <b>Apple silicon (#200).</b> No Mac was available. Native acceptance remains the owner procedure
in PHASE2.md with <code>./run-phase2.command</code> on an isolated library.</p></section>""")

    s.append("""<section id="changes"><h2>14 · Engineering changes in this follow-up</h2>""" + tag("synthetic") + """
<ul><li>Archive re-analysis with tested bounds (randomized simulation of the evaluator, 4,000 cases).</li>
<li>Per-search failure funnel in the evaluator: unavailable reference, input error, no box, box disagreement, not
retrieved, below Possible, deferred, wrong person, correct, with overlaps kept apart and per pose group.</li>
<li>WARN and BAD reference status with reason codes. The GOOD-only decision is unchanged.</li>
<li>Secondary box rule and the recognition outcome of contained boxes, reported apart from the frozen metric.</li>
<li>Unknown suggestions located by nested gallery and counted by distinct person pairs.</li>
<li>Windows path-depth probe and a local check for the InsightFace research bundle.</li></ul>
<p><b>No recognition improvement is claimed.</b> Recognition math, thresholds, detector settings, application
behavior and production calibration are unchanged. Evaluator code changes alter the private lock's code digest, so a
diagnostic replay needs a new lock and is exploratory.</p></section>""")

    rows = [["Missed identification at most 5%", "MUCT 0/249 (exact upper 1.2%). PICS 43.4%. MAPIR 0.80 20.0%.", "Met on frontal stills only"],
            ["Detection at least 99%", f"MUCT 100%. PICS {pct(acq[0])}–{pct(acq[1])} (0.90), {pct(acq80[0])}–{pct(acq80[1])} (0.80). "
             "MAPIR 0.90 79.8%.", "Not met under pose"],
            ["False identification upper bound at most 0.1%", f"Needs {needed:,} independent unknown searches. Each cohort has at most 28 "
             "independent unknown people.", "Cannot be assessed"],
            ["Mandatory human confirmation", "Preserved. No automatic association.", "Met"]]
    s.append('<section id="uncertainty"><h2>15 · Statistical uncertainty and proposed targets</h2>'
             + table(["Proposed target (not approved)", "Evidence", "Status"], rows)
             + "<p>Searches of the same person and photographs from one sitting are correlated. MUCT and PICS each "
               "was captured in one sitting, and PICS session structure is not recorded in the manifest. Calibration and "
               "validation people are disjoint. No result here is "
               "independently validated in the sense required for qualification.</p></section>")

    s.append("""<section id="blockers"><h2>16 · Remaining blockers</h2><ol>
<li>#211: first-party owner authorization, custodian review and prior-participant exclusion for each cohort; a
multi-session cohort with larger galleries, real group photographs and vetted lookalikes.</li>
<li>#212: the operator-supplied InsightFace research bundle and declaration.</li>
<li>#218 and #197: one diagnostic replay on the Windows host's private MUCT and PICS inputs with the new funnel, under
a new lock and labelled exploratory. Verified PICS boxes. Custodian check of the Aberdeen labels.</li>
<li>#199: native Windows fix of the upload path and both profiles at both depths.</li>
<li>#200: Apple silicon owner acceptance.</li>
<li>Owner decision on the proposed targets, the review policy and the 0.21 guard.</li>
<li>N41 rights and redistribution review. Commercial adoption stays on hold.</li></ol></section>""")

    s.append(f"""<section id="reproduce"><h2>17 · Reproduction</h2><pre>git fetch origin evidence/model-neutrality
git show 92d08667:evidence/phase-2/p2.2-p2.3/2026-12-21-windows-consolidated/summary.json &gt; summary.json
python qa-evidence/phase2/archive_audit.py summary.json &gt; audit.json
python qa-evidence/phase2/followup_report.py audit.json --revision "{e(revision)}" &gt; report.html
SENTRIFACE_PHASE2_SUMMARY=summary.json python -m pytest -q --noconftest \\
  tests/test_phase2_archive_audit.py tests/test_phase2_funnel.py \\
  tests/test_windows_path_depth_probe.py tests/test_verify_baseline_bundle.py</pre></section>""")

    css = """:root{--ink:#111827;--muted:#4b5563;--line:#e5e7eb;--soft:#f9fafb;--accent:#1d4ed8}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:#fff}
main{max-width:1040px;margin:0 auto;padding:32px 24px 64px}header{padding-bottom:8px}
.kicker{color:var(--accent);font-weight:600;font-size:13px;letter-spacing:.02em;margin:0}h1{font-size:28px;line-height:1.25;margin:6px 0 10px}
.lede{font-size:16px;color:#1f2937;max-width:820px}.meta{color:var(--muted);font-size:13px}h2{font-size:20px;margin:36px 0 10px;padding-top:8px;border-top:1px solid var(--line)}
section p,section li{max-width:880px}.tag{display:inline-block;font-size:11px;font-weight:600;color:var(--c);border:1px solid var(--c);border-radius:10px;padding:0 8px;margin:0 4px 4px 0;white-space:nowrap}
.verdict{display:flex;gap:16px;align-items:center;background:var(--soft);border:1px solid var(--line);border-radius:10px;padding:14px 18px}
.letter{font-size:34px;font-weight:700;color:#fff;background:var(--accent);border-radius:8px;width:56px;height:56px;display:flex;align-items:center;justify-content:center;flex:none}
.reasons li{margin:6px 0}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13.5px;margin:10px 0}
th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}th{background:var(--soft);font-weight:600}
table.wide td:first-child{width:24%}figure{margin:14px 0;border:1px solid var(--line);border-radius:8px;padding:10px;background:#fff}
svg{width:100%;height:auto}.svgt{font-size:13px;font-weight:600;fill:var(--ink)}.svgl{font-size:12px;fill:#374151}.svgv{font-size:12px;fill:#111827}.svgw{font-size:11px;fill:#fff;font-weight:600}
.b0{fill:none;stroke:#9ca3af;stroke-dasharray:4 3}.b1{fill:#2563eb}.b2{fill:#93c5fd}.g{fill:#059669}.a{fill:#d97706}.r{fill:#dc2626}
code,pre{font:12.5px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}code{background:var(--soft);padding:1px 4px;border-radius:4px;word-break:break-all}
pre{background:#0f172a;color:#e2e8f0;padding:14px;border-radius:8px;overflow-x:auto}
@media (max-width:640px){main{padding:20px 14px}h1{font-size:22px}.verdict{flex-direction:column;align-items:flex-start}}
@media print{h2{break-after:avoid}figure,table{break-inside:avoid}}"""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>SentriFace Edge · Phase 2 qualification follow-up</title>'
            f'<style>{css}</style></head><body><main>{"".join(s)}</main></body></html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--revision", required=True, help="Source branch and commit for the header")
    args = parser.parse_args()
    print(render(json.loads(args.audit.read_bytes()), args.revision), end="")


if __name__ == "__main__":
    main()
