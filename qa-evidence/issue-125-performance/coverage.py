"""Rebuild the operation and route ledger from the pinned source and sample rows."""
import argparse
import ast
import collections
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
from sentriface.api_server import _required_capability

API = Path("src/sentriface/api_server.py")
REGISTER = Path("qa-evidence/m8/operation-register.md")
FOLLOWUP = Path("qa-evidence/issue-122-followup/OPERATION-COVERAGE.md")

# Operator group => route names; mixed groups retain an explicit component disposition.
GROUPS = {
    "SH01": "health auth/status persons encounters", "SH02": "queue-skip", "SH03": "", "SH04": "auth/change-password auth/logout",
    "SH05": "backups recovery/readiness", "SH06": "find persons encounters queue-sessions", "SH07": "", "SH08": "profile models/status",
    "FI01": "find", "FI02": "find person", "FI03": "find encounter", "FI04": "find encounters", "FI05": "person encounter queue-sessions", "FI06": "",
    "GA01": "auth/signup", "GA02": "recovery/readiness recovery/destinations recovery/configure recovery/acknowledge",
    "GA03": "auth/login auth/set-password", "GA04": "auth/window", "GA05": "auth/status users/update", "GA06": "auth/change-password",
    "GA07": "auth/status recovery/readiness", "GA08": "models/status models/upload models/install",
    "CH01": "upload upload-file-discard", "CH02": "recognize photo-review", "CH03": "recognize", "CH04": "persons person",
    "CH05": "recognition-person-candidates proof-only-duplicate-check temporary-names/next temporary-names/reserve",
    "CH06": "photo-review-decision", "CH07": "photo-review-decision proof-only-duplicate-check",
    "CH08": "upload input-rejections photo-review-cancel", "CH09": "recognize upload", "CH10": "photo-review photo-review-complete",
    "RV01": "upload-batch upload-chunk queue-scan", "RV02": "queue-encounters queue-encounters-plan queue-media-selection",
    "RV03": "queue-encounter-event photo-review", "RV04": "queue-groups queue-person-candidates queue-skip",
    "RV05": "queue-encounter-identities-complete queue-encounter-relation", "RV06": "queue-encounter-complete queue-sessions",
    "RV07": "queue-discard queue-encounter-discard queue-session upload-batch-discard", "RV08": "queue-encounters-plan queue-encounters queue-sessions",
    "PE01": "persons media", "PE02": "persons find", "PE03": "persons person-preferences deleted-faces", "PE04": "person-create temporary-names/next temporary-names/reserve", "PE05": "persons",
    "PP01": "person person-intelligence", "PP02": "person media", "PP03": "person-sightings encounters encounter",
    "PP04": "person-relationship-graph person-graph person-association-neighbors person-association person-association-remove person-association-placeholder",
    "PP05": "person person-update", "PP06": "person-notes queue-encounter-decision encounter-correct",
    "PP07": "person-preferences media", "PP08": "reference-prepare reference-confirm reference-lifecycle reference-cancel",
    "PP09": "person-photo-move-preview person-photo-move", "PP10": "person-archive person-restore",
    "PP11": "persons person-archive person-restore person-purge", "PP12": "person-merge-preview person-merge person-merge-undo",
    "EV01": "encounters encounter find", "EV02": "encounter media", "EV03": "encounter encounter-correct",
    "EV04": "encounter-correct observation-correct", "EV05": "encounter-attach-media queue-scan", "EV06": "queue-session queue-encounter-discard", "EV07": "encounter",
    "WO01": "world-graph graph-revision", "WO02": "world-graph", "WO03": "world-graph find",
    "WO04": "world-graph", "WO05": "world-graph media", "WO06": "world-graph encounter", "WO07": "world-graph",
    "WO08": "world-graph", "WO09": "world-graph media", "WO10": "world-graph encounter", "WO11": "world-graph",
    "SE01": "profile support-package", "SE02": "events", "SE03": "integrity/check integrity/revert-operations integrity/graph-rebuild/prepare integrity/graph-rebuild/execute integrity/repairs/r01/prepare integrity/repairs/r01/execute integrity/repairs/r02/prepare integrity/repairs/r02/execute integrity/reverts/prepare integrity/reverts/execute",
    "SE04": "users users/update users/reset-password", "SE05": "backups backups/{id}/encrypted-download",
    "SE06": "backups/import", "SE07": "backups/restore", "SE08": "backups/restore", "SE09": "backups/{id}",
    "SE10": "recovery recovery/destinations recovery/configure recovery/code", "SE11": "recovery/configure", "SE12": "recovery recovery/code",
    "SE13": "license/status license/activate", "SE14": "models/status models/upload models/install models/activation/prepare models/activation/execute models/rollback/prepare models/rollback/execute",
    "NA01": "", "NA02": "", "DF01": "",
}
EXCLUDED = set("""
recognize recognize-batch recognition-person-candidates proof-only-duplicate-check recognition-accept-existing recognition-new
placeholder-enroll recognition-followup confirm-new confirm-existing enroll reference-prepare reference-confirm reference-lifecycle
reference-cancel queue-add queue-scan queue-person-candidates queue-confirm-new queue-confirm-existing queue-refresh-suggestions
queue-reject-match reject-pending person-intelligence person-relationship-graph person-graph person-sightings person-association-neighbors
world-graph person-association person-association-remove person-association-placeholder person-photo-move-preview person-photo-move
person-photo-delete person-photo-restore person-photo-purge observation-correct person-merge-preview person-merge person-merge-undo
encounter-correct encounter-attach-media photo-review-decision photo-review-complete queue-encounter-decision
queue-encounter-identities-complete queue-encounter-relation queue-encounter-complete review-faces-reopen review-face-edit photo-review-reopen-identities
""".split())
LEGACY_REFUSAL = set("recognition-accept-existing recognition-new placeholder-enroll recognition-followup confirm-new confirm-existing enroll".split())
NATIVE_UI = {"FI06", "NA01", "NA02", "SE11", "SE12"}
EXCLUDED_UI = set("CH02 CH03 CH05 CH06 CH07 CH09 RV05 PP03 PP04 PP07 PP08 PP09 PP12 EV04 EV05 WO01 WO02 WO03 WO04 WO05 WO06 WO07 WO08 WO09 WO10 WO11".split())
UI_CASE = {
    "SH01": "ui-sign-in ui-events ui-people-first-open ui-settings", "SH02": "ui-draft-skip",
    "SH03": "ui-dismiss-toast", "SH05": "ui-settings-backups", "SH07": "ui-theme-dark ui-theme-light",
    "FI01": "ui-find-open", "FI02": "ui-find-search", "FI03": "ui-find-search",
    "GA03": "ui-sign-in", "PE01": "ui-people ui-people-search", "PE02": "ui-people ui-people-search",
    "EV01": "ui-events ui-events-search ui-events-next", "RV04": "ui-draft-skip",
    "SE01": "ui-settings ui-settings-backups ui-diagnostic", "SE02": "ui-settings-activity",
    "SE03": "ui-integrity", "SE05": "ui-backup-create",
}


def docs(path):
    return {cols[0]: cols[1:] for line in path.read_text().splitlines()
            if re.match(r"\| [A-Z]+[0-9]+ \|", line)
            for cols in [[cell.strip() for cell in line.strip("|").split("|")]]}


def discover():
    source = API.read_text()
    cls = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == "SentriFaceApiHandler")
    for func in cls.body:
        if not isinstance(func, ast.FunctionDef) or func.name not in {"_do_GET", "_do_POST", "_do_DELETE"}:
            continue
        method = func.name.removeprefix("_do_")
        dispatch = next(n for n in func.body if isinstance(n, ast.Try))
        for conditional in dispatch.body:
            if not isinstance(conditional, ast.If):
                continue
            condition = ast.get_source_segment(source, conditional.test)
            if "parsed.path" not in condition or condition.startswith(("parsed.path in MODEL", "parsed.path in INTEGRITY")):
                continue
            if 'startswith("/api/backups/")' in condition:
                routes = ["/api/backups/{id}" + ("/encrypted-download" if "endswith" in condition else "")]
            else:
                routes = sorted({n.value for n in ast.walk(conditional.test)
                                 if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith("/")})
            calls = []
            for statement in conditional.body:
                for node in ast.walk(statement):
                    if isinstance(node, ast.Call):
                        name = ast.unparse(node.func).replace("self.server.", "")
                        if name.startswith(("engine.", "auth.", "backups.", "recovery.", "integrity_recovery.",
                                            "model_activation.", "model_bundles.", "license.", "self._download")) or name in {
                            "_people_collection_payload", "_support_package_bytes", "_save_upload", "_save_upload_batch",
                            "_save_upload_chunk", "auth_status_payload", "available_recovery_destinations", "self._profile",
                            "self._serve_index", "self._media", "_discard_upload_batch", "self.server.log_event",
                            "_person_relationship_graph", "_world_graph_v2_payload",
                        }:
                            calls.append(name)
            for route in routes:
                yield method, route, conditional.lineno, "; ".join(dict.fromkeys(calls))


def states(method, route):
    core = route.removeprefix("/api/")
    if route == "/{bundled_asset}" or route == "/":
        return ("Index/static response available", "Fresh page or no file", "Bundled asset or injected index", "Invalid host or missing asset")
    if core.startswith(("auth/", "users")):
        return ("Session or account action applied", "Fresh setup, no session or absent account", "Authorized active account and role", "Invalid credentials, forced password, denied role, expired session or conflicting window/account")
    if core.startswith(("backups", "backup-db", "recovery")):
        return ("Authorized custody operation or readiness data", "No archive, mount or recovery configuration", "Verified or pending encrypted artifact and configured destination", "Wrong passphrase, unsafe destination, incomplete closure, retention block, confirmation or role refusal")
    if core.startswith(("integrity", "support-package")):
        return ("Bounded check or package, or authorized recovery receipt", "Clean/no findings or no eligible operations", "Findings, journal history, collector records", "Stale action token, incomplete collector, unsupported action, permission or postcheck failure")
    if core.startswith(("models", "license")):
        return ("Read readiness or apply admitted licensed action", "Absent activation/approved model bundle", "Configured, active or stored compatible bundle", "Invalid/expired token, unsupported bundle, wrong role or invalid payload")
    if core == "photo-review-cancel":
        return ("Cancel staged review and return its final draft state", "No review for supplied ID",
                "One staged review with retained media", "Unknown review or disallowed state/role")
    if core == "queue-discard":
        return ("Discard selected staged items and refresh remaining groups",
                "Missing session/group or session closes after last group",
                "One staged group removed while other groups remain",
                "Unknown session/group or active Event requires a review decision")
    if core.startswith(("queue", "photo-review", "review-face", "review-faces", "pending")):
        return ("Return snapshot/receipt or transition the selected draft", "No live session, selected group or eligible draft", "One or more staged media groups and decisions", "Stale revision, invalid transition, conflicting admission, cancellation or forbidden role")
    if core.startswith(("upload", "input-rejections", "reference")) or route == "/media":
        return ("Accept/admit eligible media, discard it, or serve bytes", "No media, absent reference or no rejection records", "Managed source bytes, metadata or registered lifecycle", "Invalid length/type, unsafe path, missing reference, content mismatch, role or workflow refusal")
    if core.startswith(("find", "person", "encounter", "world", "graph", "observat", "temporary")):
        return ("Return authorized records or commit the requested scoped action", "Empty collection/no matches or unknown item", "Bounded page, populated record, history or selected metadata", "Unknown record/filter, stale revision or role/lifecycle refusal")
    return ("Return state or result for supported request", "No recorded rows or no qualifying input", "Configured or populated state", "Invalid request, authentication or role refusal")


def samples(folders):
    by_route, by_case = collections.defaultdict(list), collections.defaultdict(list)
    for file in (file for folder in folders for file in sorted(folder.glob("*.jsonl"))):
        for line in file.read_text().splitlines():
            row = json.loads(line)
            if row.get("phase") != "sample" or "case" not in row or "ok" not in row:
                continue
            if row.get("kind") == "api" and row.get("route"):
                by_route[row["method"], row["route"]].append(row)
            by_case[row["case"]].append(row)
    return by_route, by_case


def describe(rows):
    return "; ".join(f"{name} [{' '.join(str(code) for code in sorted(codes))}]"
                     for name, codes in sorted({r["case"]: {s["status"] for s in rows if s["case"] == r["case"] and s.get("status") is not None} for r in rows}.items()))


def route_disposition(method, route, rows):
    core = route.removeprefix("/api/")
    success = any(r.get("ok") and 200 <= (r.get("status") or 0) < 300 for r in rows)
    if core in LEGACY_REFUSAL:
        return "unavailable", "Dedicated legacy refusal at the accepted candidate. Atomic finalization is the supported path."
    if core in EXCLUDED or (method == "POST" and core == "photo-review"):
        return "excluded", "Biometric workflow, identity evidence/correction, or person relationship/tracking projection. Inventory from source only."
    if success:
        return "measured", "Successful scoped API case. Named refusals and input states appear beside the case."
    if route == "/":
        return "measured", "Fresh-process document readiness plus Chromium navigation."
    if route == "/{bundled_asset}":
        return "represented by a stated equivalent case", "Included in fresh-process Chromium form readiness; no standalone resource campaign."
    if core.startswith(("models/", "license/")) and method == "POST":
        return "unavailable", "Licensed, verified bundles and installed activation inputs were outside this audit fixture."
    if core in {"recovery/configure", "recovery/code"}:
        return "blocked", "Real external mount, kit and independent proof absent. Any selector/error timings are only for the available hosted state."
    if rows:
        return "measured", "Listed refusal/error path observed; successful or populated path remains unmeasured."
    if core == "backup-db":
        return "represented by a stated equivalent case", "Alias calls the archive creation service measured as POST /api/backups."
    if core.startswith("integrity/"):
        return "deferred", "Only the clean read-only checker is timed. No admissible repair or revert token was seeded for this route."
    if core == "graph-revision":
        return "deferred", "Generic revision lookup inventoried; graph projections excluded."
    return "deferred", "Supported route or variant inventoried; a standalone trial was not obtained."


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--additional-raw", type=Path, action="append", default=[])
    args = parser.parse_args()
    by_route, by_case = samples([args.raw, *args.additional_raw])
    frontend = [(str(path), path.read_text()) for path in sorted(Path("frontend/src").rglob("*"))
                if path.suffix in (".jsx", ".js")]
    coverage, observed = [], {}
    found = list(discover())
    assert len(found) == len({item[:2] for item in found}), "Duplicate route discovered"
    found += [("GET", "/{bundled_asset}", 1774, "SimpleHTTPRequestHandler.do_GET"),
              ("HEAD", "/{bundled_asset}", 1021, "Inherited SimpleHTTPRequestHandler.do_HEAD"),
              ("GET", "/api/{unmatched}", 1774, "Static fallback after guards"),
              ("POST", "/api/{unmatched}", 3248, "Unknown endpoint"),
              ("DELETE", "/api/{unmatched}", 3272, "Unknown endpoint")]
    for method, route, line, service in found:
        cases = by_route.get((method, route), [])
        disp, reason = route_disposition(method, route, cases)
        if route.endswith("{unmatched}"):
            disp, reason = "unavailable", "Fallback only; no supported operator operation."
        observed[method, route] = disp
        links = [file for file, src in frontend if route in src and not route == "/"]
        if not links and route.startswith("/api/backups/{id}"):
            links = ["frontend/src/hooks/useAppData.js (constructed path)"]
        caps = _required_capability(method, route) if route == "/media" or route.startswith("/api/") else "loopback host"
        if route in {"/api/backups/{id}", "/api/backups/{id}/encrypted-download"}:
            caps = "backup_delete" if method == "DELETE" else "backups"
        success, empty, populated, error = states(method, route)
        coverage.append(dict(kind="route", id=f"{method} {route}", operation=f"{method} {route}",
            entry="; ".join(links) or "HTTP handler", service=service or "Inline handler / state / refusal",
            source=f"{API}:{line}", capability_or_dependency=caps or "public page-session route",
            success=success, empty=empty, populated=populated, material_error=error, disposition=disp,
            cases=describe(cases), explanation=reason))
    m8, followup = docs(REGISTER), docs(FOLLOWUP)
    assert set(m8) == set(GROUPS) == set(followup)
    for code, (operation, outcome, reference) in m8.items():
        routes = {"/api/" + item if item != "media" else "/media" for item in GROUPS[code].split()}
        related = [(key, val) for key, val in observed.items() if key[1] in routes]
        api_codes = [r for key, _ in related for r in by_route.get(key, [])]
        ui = list(UI_CASE.get(code, "").split())
        ui_ok = [name for name in ui if any(r["ok"] for r in by_case.get(name, []))]
        if code == "DF01":
            disp, note = "deferred", "Approved distinct Encounter split/merge is beyond #6."
        elif code in NATIVE_UI:
            disp, note = "native-only", "Hosted path or error may be present in API samples. Native integration remained unverified."
        elif code in EXCLUDED_UI:
            disp, note = "excluded", "Only generic subcontrols or data reads may have samples. The biometric/identity capability was not profiled."
        elif ui_ok:
            disp, note = "measured", "Listed Chromium actions were observed; remaining variants use source and repository coverage."
        elif api_codes:
            disp, note = "represented by a stated equivalent case", "Named HTTP cases cover the underlying request only; action-specific browser timing remains open."
        elif code in {"CH10", "RV06"}:
            disp, note = "excluded", "Biometric finalization is inventoried only; draft reads are separately listed."
        else:
            disp, note = "deferred", "Operation identified from current source/test coverage without an audit latency trial."
        core = next(iter(sorted(routes))) if routes else "/"
        _, empty, populated, error = states("GET", core)
        if code == "SH03":
            empty = "No visible dismissible notification"
            populated = "A timed notification with focus on its close button"
            error = "Focus or timer is lost after dismissing a message"
        if code == "SH07":
            empty = "Fresh profile shows the default theme"
            populated = "Stored appearance preference and narrow or wide viewport"
            error = "Inaccessible theme control or clipped controls at narrow widths"
        caps = sorted({_required_capability(method, route) or "public page-session route"
                       for (method, route), _ in related})
        coverage.append(dict(kind="operator", id=code, operation=operation, entry=operation,
            service="; ".join(f"{method} {route}" for (method, route), _ in related) or "Client / platform",
            source=f"{REGISTER}; {FOLLOWUP}; {reference}", capability_or_dependency="; ".join(caps) or "Client or native",
            success=outcome, empty=empty, populated=populated, material_error=error,
            disposition=disp, cases="; ".join([describe(api_codes), *ui_ok]).strip("; "), explanation=note))
    added = (
        ("A125-01", "Fresh server, document and usable auth form", "main; create_server; /; auth status", "measured", "fresh-process-ready"),
        ("A125-02", "Skip for now in active Review", "POST /api/queue-skip → GET /api/queue-groups; useQueueController.js", "measured", "draft-skip; draft-groups-mock; ui-draft-skip"),
        ("A125-03", "Local support ZIP download", "POST /api/support-package → _support_package_bytes → diagnostics collectors", "measured", "diagnostic"),
        ("A125-04", "Automatic Safety Copy retention and proof", "RecoveryService maintenance thread", "blocked", "Same-overlay test can prove recovery on the simulated drive only; physical custody and long-run automatic retention remain open"),
        ("A125-05", "Inline Sighting Note", "QueueView.jsx → POST /api/queue-encounter-decision; sqlite_store.py", "excluded", "Recorded identity decision path; independent generic Person note timed"),
        ("A125-06", "Temporary name placeholder and exact reservation", "GET /api/temporary-names/next; POST /api/temporary-names/reserve", "measured", "temp-name-preview; temp-name-reserve; temp-name-conflict"),
    )
    for code, op, svc, disp, case in added:
        coverage.append(dict(kind="operator-extra", id=code, operation=op, entry=op, service=svc,
            source="FOLLOWUP-EXECUTION-STATE.md; src/sentriface/api_server.py; frontend/src",
            capability_or_dependency={"A125-01":"loopback Linux", "A125-02":"add, stubbed candidate work",
             "A125-03":"technical", "A125-04":"external custody", "A125-05":"add", "A125-06":"add"}[code],
            success="Completed workflow or visible expected state", empty="Fresh library or no eligible action", populated="Synthetic staged or stored data",
            material_error="Invalid state, stale request, permission refusal or missing native prerequisite",
            disposition=disp, cases=case, explanation="Additional coverage directly required by #125 or #123."))
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=coverage[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(coverage)
    print(collections.Counter(row["kind"] for row in coverage))


if __name__ == "__main__":
    main()
