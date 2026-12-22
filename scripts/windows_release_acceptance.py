"""Installed Windows release acceptance for the paired Edge and Edge Flex installers.

  verify-installer  admit a prior published installer by exact name, size and SHA-256
  upgrade           genuine upgrade from a published pilot to the paired build
  recognition       licensed in-app recognition with mandatory operator finalization

Runs use the real installed executable and authorized private inputs declared in a
JSON file kept outside the checkout. Reports record hashes, counts and outcomes only.
Use a disposable Windows host as administrator, never a customer machine. Same-machine
backup and recovery runs in the installed lifecycle with disposable data.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import http.cookiejar
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNINSTALL_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{9B86BE35-3E8F-47F0-A9C2-A4CF4933B985}_is1"
EXECUTABLE = "SentriFaceEdge.exe"
PORT = 18765
REFUSED = {400, 403, 409, 422}


class AcceptanceError(RuntimeError):
    pass


def require(ok, message):
    if not ok:
        raise AcceptanceError(message)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_installer(installer, manifest):
    """Admit a prior installer only by exact name, size and digest from its trusted release manifest."""
    installer = Path(installer)
    record = json.loads(Path(manifest).read_text(encoding="utf-8"))
    asset = next((item for item in record.get("assets", []) if item.get("name") == installer.name), None)
    require(asset is not None, f"{installer.name} is not listed in the trusted manifest")
    require(installer.stat().st_size == asset.get("size_bytes"), "Installer size differs from the trusted manifest")
    digest = sha256(installer)
    require(digest == asset.get("sha256"), "Installer SHA-256 differs from the trusted manifest")
    return {"name": installer.name, "version": record.get("version"), "commit": record.get("commit"), "sha256": digest}


def load_inputs(path):
    """Read private operator inputs; every file stays outside the checkout and matches any declared hash."""
    source = Path(path).resolve(strict=True)
    require(not source.is_relative_to(ROOT), "Keep private acceptance inputs outside the checkout")
    inputs = json.loads(source.read_text(encoding="utf-8"))
    require(str(inputs.get("authorization") or "").strip(), "Record who authorized the licence, recognition files and photos")

    def resolve(value, digest=None):
        file = Path(value)
        file = (file if file.is_absolute() else source.parent / file).resolve(strict=True)
        require(not file.is_relative_to(ROOT), "Private acceptance files must stay outside the checkout")
        require(digest is None or sha256(file) == digest, f"SHA-256 mismatch for declared input {file.name}")
        return file

    for key in ("models", "replacement_models"):
        pair = inputs.get(key)
        if not pair:
            continue
        for role in ("detector", "recognizer", "calibration"):
            if pair.get(role):
                pair[role] = resolve(pair[role], pair.get(role + "_sha256"))
        require(pair.get("install", {}).get("accept_responsibility") is True,
                f"{key} needs the operator's explicit usage declaration")
    photos = inputs.get("photos") or {}
    photos["known"] = [{"enroll": resolve(p["enroll"]), "query": resolve(p["query"])} for p in photos.get("known", [])]
    for key in ("unknown", "multi_face"):
        photos[key] = [resolve(p) for p in photos.get(key, [])]
    inputs["photos"] = photos
    if inputs.get("license_token_file"):
        inputs["license_token"] = resolve(inputs.pop("license_token_file")).read_text(encoding="utf-8").strip()
    return inputs


class Report:
    def __init__(self, path, kind, **facts):
        self.path = Path(path)
        self.data = {"contract": "sentriface.windows-release-acceptance", "contract_version": 1,
                     "kind": kind, "status": "RUNNING", "started": now(), **facts, "steps": []}
        self.save()

    def step(self, name, **detail):
        self.data["steps"].append({"name": name, "status": "PASS", **detail})
        self.save()
        print("PASS", name, flush=True)

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2, default=str) + "\n", encoding="utf-8")

    def finish(self, status, failure=None):
        self.data.update(status=status, finished=now(), **({"failure": failure[:500]} if failure else {}))
        self.save()


class App:
    """The installed executable on an isolated data directory, or an attached server for harness checks."""

    def __init__(self, data_dir, exe=None, attach=None):
        self.data_dir, self.exe, self.process = Path(data_dir), Path(exe) if exe else None, None
        self.base = (attach or f"http://127.0.0.1:{PORT}").rstrip("/")

    def env(self):
        return dict(os.environ, SENTRIFACE_DATA_DIR=str(self.data_dir))

    def start(self, recovery=None):
        if self.exe:
            args = [str(self.exe), "--port", str(PORT)]
            if recovery:
                args.extend(["--recover-kit", str(recovery[0])])
            self.process = subprocess.Popen(args, cwd=self.exe.parent, env=self.env(),
                                            stdin=subprocess.PIPE if recovery else None)
            if recovery:
                with self.process.stdin as stream:
                    stream.write((recovery[1] + "\n").encode())
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        for _ in range(180):
            require(not self.process or self.process.poll() is None, "The installed application exited during startup")
            try:
                with self.opener.open(self.base + "/", timeout=3) as response:
                    page = response.read().decode("utf-8")
                self.session = re.search('name="sentriface-session-token" content="([^"]+)"', page)[1]
                return self
            except OSError:
                time.sleep(1)
        raise AcceptanceError("The installed application did not start")

    def stop(self):
        if self.process and self.process.poll() is None:
            subprocess.run([str(self.exe), "--request-shutdown"], env=self.env(), check=True, timeout=60)
            require(self.process.wait(timeout=90) == 0, "The application did not shut down cleanly")
        self.process = None

    def call(self, path, payload=None, *, reject=None, backup_password=None):
        binary = isinstance(payload, bytes)
        request = urllib.request.Request(
            f"{self.base}/api/{path}", data=payload if binary or payload is None else json.dumps(payload).encode(),
            headers={"X-SentriFace-Session": self.session,
                     "Content-Type": "application/octet-stream" if binary else "application/json"})
        if backup_password:
            request.add_header("X-SentriFace-Backup-Passphrase",
                               base64.urlsafe_b64encode(backup_password.encode()).decode())
        try:
            with self.opener.open(request, timeout=900) as response:
                if path.endswith("/encrypted-download"):
                    return response.read()
                result = json.load(response)
        except urllib.error.HTTPError as error:
            try:
                result = json.load(error)
            except ValueError:
                result = {}
            code = result.get("code") or result.get("error_code")
            if reject and (code in reject or error.code in reject):
                return result
            detail = str(result.get("error") or result.get("message") or "")[:200]
            raise AcceptanceError(f"{path.split('?')[0]} failed with HTTP {error.code} {code or ''} {detail}".strip()) from None
        require(not reject, f"{path.split('?')[0]} was accepted but must be refused")
        return result


@contextmanager
def running(app, recovery=None):
    try:
        app.start(recovery)
        yield app
    finally:
        app.stop()


def registration():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, UNINSTALL_KEY, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            return {name: winreg.QueryValueEx(key, name)[0] for name in ("DisplayVersion", "InstallLocation")}
    except FileNotFoundError:
        return None


EDITION_REFUSAL = "This installation needs its original edition"


def setup(installer, log, *, refused=False):
    """Run Inno Setup silently; a refused setup must leave the earlier registration untouched."""
    before = registration()
    code = subprocess.run([str(installer), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={log}"],
                          timeout=1800).returncode
    if refused:
        require(code != 0, f"{Path(installer).name} was not refused")
        require(EDITION_REFUSAL in Path(log).read_text(encoding="utf-8-sig", errors="replace"),
                "Setup failed for a reason other than the edition guard")
        require(registration() == before, "A refused setup changed the existing installation")
        return before
    require(code == 0, f"{Path(installer).name} failed with exit code {code}")
    after = registration()
    require(after is not None, "Setup completed without registering the application")
    return after


def executable(info):
    exe = Path(info["InstallLocation"]) / EXECUTABLE
    require(exe.is_file(), "Installed executable is missing")
    return exe


def sign_in(app, owner, first=False):
    app.call("auth/signup" if first else "auth/login", owner)


def licence(app, token):
    status = app.call("license/status")
    if status.get("enforced") and not status.get("licensed"):
        require(token, "An authorized evaluation licence token is required")
        app.call("persons", reject={402, "license_required"})
        status = app.call("license/activate", {"token": token})
    require(status.get("licensed") or not status.get("enforced"), "Licence activation failed")
    return status


def upload_models(app, pair, reject=None):
    values = dict(pair["install"])
    for role in ("detector", "recognizer", "calibration"):
        if pair.get(role):
            upload = app.call(f"models/upload?kind={role}&filename={uuid.uuid4().hex}{pair[role].suffix}",
                              pair[role].read_bytes(), reject=reject)
            if "upload_id" not in upload:
                return upload
            values[f"{role}_upload_id"] = upload["upload_id"]
    return app.call("models/install", values, reject=reject)


def install_models(app, pair, reject=None):
    """Assign recognition files under fresh names and activate; Edge refusals may come at upload or install."""
    plan = upload_models(app, pair, reject)
    return plan if reject else execute(app, plan, "activation")


def execute(app, plan, action):
    result = app.call(f"models/{action}/execute",
                      {"token": plan["preparation"]["token"], "operation_id": str(uuid.uuid4())})
    require(app.call("models/status")["ready"], f"Recognition is not ready after {action}")
    return result


def active_files(app):
    """Identify the active recognition files; activation time and previous bundle legitimately change."""
    active = app.call("models/status").get("active_bundle") or {}
    return active.get("active_bundle_id"), active.get("active_fingerprint")


def replace_and_switch_back(app, replacement):
    original = active_files(app)
    require(all(original), "No active recognition files to replace")
    bundle = upload_models(app, replacement)["bundle"]["bundle_id"]
    execute(app, app.call("models/activation/prepare", {"bundle_id": bundle}), "activation")
    require(active_files(app) != original, "Replacement did not take effect")
    execute(app, app.call("models/rollback/prepare", {}), "rollback")
    require(active_files(app) == original, "Switch back did not restore the original files")


def persons(app):
    result = app.call("persons")
    return result.get("persons", result.get("items", [])) if isinstance(result, dict) else result


def upload_photo(app, path):
    data = base64.b64encode(Path(path).read_bytes()).decode()
    return app.call("upload", {"filename": f"{uuid.uuid4().hex}{Path(path).suffix.lower()}", "data": data})["path"]


def check_photo(app, path):
    return app.call("recognize", {"path": upload_photo(app, path), "quality_only": False})


def event_details():
    return {"date": datetime.date.today().isoformat(), "time": "", "end_time": "", "time_precision": "unknown",
            "place_seen": "Release acceptance", "event_occasion": "Release acceptance", "event_context": "unknown",
            "event_notes": "", "event_mentioned_person_ids": []}


def complete(app, review_id, revision, reject=None):
    return app.call("photo-review-complete", {"review_id": review_id, "operation_id": str(uuid.uuid4()),
                    "expected_review_revision": revision, "source": "check-photo"}, reject=reject)


def enroll(app, label, photo):
    """Create one Person only through operator decisions and explicit completion."""
    checked = check_photo(app, photo)
    require(checked["review_id"] and len(checked["faces"]) == 1, "Enrollment photos must show exactly one face")
    review_id = checked["review_id"]
    review = app.call("queue-encounter-event", {"review_id": review_id, "event_details": event_details()})["review"]
    before = len(persons(app))
    complete(app, review_id, review.get("revision"), reject=REFUSED)
    require(len(persons(app)) == before, "An undecided review created a Person")
    review = app.call("photo-review-decision", {
        "review_id": review_id, "face_id": "face-1", "view": "event", "decision": "ACCEPT_NEW_PERSON",
        "new_person_name": label, "new_person_metadata": {"importance": "Regular", "added_by": "Release acceptance"}})
    review = app.call("queue-encounter-identities-complete", {"review_id": review_id})["review"]
    complete(app, review_id, review.get("revision"))
    created = [p for p in persons(app) if p.get("name") == label]
    require(len(created) == 1, "Completion did not create exactly one Person")
    return created[0]["person_id"]


def top_match(face):
    return (face.get("matches") or [{}])[0]


def recognized(face, person_id):
    """Count only matches the app presents to the operator, never a ranked candidate for an unknown face."""
    return face.get("decision") != "unknown" and top_match(face).get("person_id") == person_id


def recognition_suite(app, photos, report, complete_set=True):
    known = photos["known"]
    require(known and photos["unknown"] and (photos["multi_face"] or not complete_set),
            "Supply known, unknown and multi-face photos")
    people = {index: enroll(app, f"Acceptance {index}", pair["enroll"]) for index, pair in enumerate(known, 1)}
    report.step("operator-finalized-enrollment", people=len(people), undecided_completion="refused")
    count = len(persons(app))
    for index, pair in enumerate(known, 1):
        checked = check_photo(app, pair["query"])
        face = checked["faces"][0]
        require(recognized(face, people[index]), f"Known query {index} was not recognized as its Person")
        app.call("photo-review-cancel", {"review_id": checked["review_id"]})
        report.step(f"known-{index}", decision=face.get("decision"), score=round(top_match(face).get("score", 0), 4))
    for index, photo in enumerate(photos["unknown"], 1):
        checked = check_photo(app, photo)
        decisions = [face.get("decision") for face in checked["faces"]]
        require(checked["faces"] and "strong" not in decisions, f"Unknown photo {index} produced a strong match")
        app.call("photo-review-cancel", {"review_id": checked["review_id"]})
        report.step(f"unknown-{index}", decisions=decisions)
    for index, photo in enumerate(photos["multi_face"], 1):
        checked = check_photo(app, photo)
        faces, review_id = checked["faces"], checked["review_id"]
        require(len(faces) >= 2, f"Multi-face photo {index} detected fewer than two faces")
        app.call("queue-encounter-event", {"review_id": review_id, "event_details": event_details()})
        review = app.call("photo-review-decision", {"review_id": review_id, "face_id": "face-1", "view": "event", "decision": "EXCLUDE"})
        complete(app, review_id, review.get("revision"), reject=REFUSED)
        app.call("photo-review-cancel", {"review_id": review_id})
        report.step(f"multi-face-{index}", faces=len(faces), partial_completion="refused")
    require(len(persons(app)) == count, "Cancelled reviews changed the library")
    report.step("cancellation-without-persistence", people=count)
    return people


def private_workspace(path):
    workspace = Path(path).resolve()
    require(not workspace.is_relative_to(ROOT), "Use a workspace outside the checkout")
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace


def owner_account():
    return {"username": "acceptance-owner", "password": secrets.token_urlsafe(18) + "-Aa9"}


def require_release_inputs(inputs):
    for key in ("license_token", "models", "replacement_models"):
        require(inputs.get(key), f"Release acceptance requires {key}")


def run_recognition(args, report):
    inputs, workspace = load_inputs(args.inputs), private_workspace(args.workspace)
    owner, edge, attached = owner_account(), args.edition == "edge", bool(args.attach)
    if not attached:
        require_release_inputs(inputs)
    if attached:
        app = App(workspace / "data", attach=args.attach)
        report.data.update(target="attached-source-server")
    else:
        require(registration() is None, "Start from a host without SentriFace installed")
        report.data.update(installer_sha256=sha256(args.installer))
        info = setup(args.installer, workspace / "setup.log")
        app = App(workspace / "data", exe=executable(info))
        report.step("clean-install", version=info["DisplayVersion"])
    with running(app):
        sign_in(app, owner, first=True)
        if not attached:
            licence(app, inputs.get("license_token"))
            report.step("licence-activated")
            require(app.call("models/status").get("edition") == args.edition, "Installed edition differs from the request")
            install_models(app, inputs["models"])
            require(app.call("models/status").get("protected") == edge, "Edition protection state is wrong")
            report.step("recognition-ready", protected=edge)
        people = recognition_suite(app, inputs["photos"], report, complete_set=not attached)
        if not attached:
            if edge:
                install_models(app, inputs["replacement_models"], reject={"recognition_protected", 403, 409})
                app.call("models/rollback/prepare", {}, reject={"recognition_protected", 403, 409})
                report.step("edge-replacement-and-rollback-refused")
            else:
                replace_and_switch_back(app, inputs["replacement_models"])
                report.step("flex-replacement-and-switch-back")
    with running(app):
        sign_in(app, owner)
        require({p["person_id"] for p in persons(app)} >= set(people.values()), "Finalized People did not persist")
        if not attached:
            require(app.call("models/status")["ready"], "Recognition did not persist across restart")
        report.step("restart-persistence", people=len(people))
    return "HARNESS-ONLY" if attached else "PASS"


def snapshot(data_dir, out):
    subprocess.run([sys.executable, str(ROOT / "scripts/capture_installation_state.py"), "--data-dir", str(data_dir),
                    "--output", str(out)], check=True, env=dict(os.environ, PYTHONPATH=str(ROOT / "src")))


def run_upgrade(args, report):
    inputs, workspace = load_inputs(args.inputs), private_workspace(args.workspace)
    require_release_inputs(inputs)
    prior = verify_installer(args.prior_installer, args.prior_manifest)
    report.data.update(prior=prior, edge_sha256=sha256(args.edge_installer), flex_sha256=sha256(args.flex_installer))
    require(registration() is None, "Start from a host without SentriFace installed")
    info = setup(args.prior_installer, workspace / "prior.log")
    require(info["DisplayVersion"] == prior["version"], "Prior installer registered an unexpected version")
    app, owner = App(workspace / "data", exe=executable(info)), owner_account()
    models = inputs["models"]
    with running(app):
        sign_in(app, owner, first=True)
        licence(app, inputs.get("license_token"))
        install_models(app, {**models, "install": models.get("prior_install", models["install"])})
        people = recognition_suite(app, inputs["photos"], report)
    snapshot(app.data_dir, workspace / "before.json")
    report.step("prior-library-populated", version=prior["version"], people=len(people))
    setup(args.edge_installer, workspace / "edge.log", refused=True)
    with running(app):
        sign_in(app, owner)
        require(len(persons(app)) >= len(people), "Refused Edge upgrade changed the prior library")
    report.step("edge-upgrade-refused-and-prior-intact")
    info = setup(args.flex_installer, workspace / "flex.log")
    app.exe = executable(info)
    with running(app):
        sign_in(app, owner)
        licence(app, inputs.get("license_token"))
        status = app.call("models/status")
        require(status["ready"] and status.get("edition") == "flex" and not status.get("protected"),
                "Upgraded configurable library is not a ready, unprotected Flex library")
        for index, pair in enumerate(inputs["photos"]["known"], 1):
            checked = check_photo(app, pair["query"])
            require(recognized(checked["faces"][0], people[index]), f"Known query {index} failed after upgrade")
            app.call("photo-review-cancel", {"review_id": checked["review_id"]})
        app.call("backups", {})
    snapshot(app.data_dir, workspace / "after.json")
    subprocess.run([sys.executable, str(ROOT / "scripts/compare_installation_snapshots.py"),
                    str(workspace / "before.json"), str(workspace / "after.json"),
                    "--report", str(workspace / "comparison.json")], check=True)
    report.step("flex-upgrade-preserved-library", version=info["DisplayVersion"])
    with running(app):
        sign_in(app, owner)
        replace_and_switch_back(app, inputs["replacement_models"])
    report.step("flex-replacement-and-switch-back")
    return "PASS"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify-installer")
    verify.add_argument("--installer", required=True)
    verify.add_argument("--manifest", required=True)
    for name in ("upgrade", "recognition"):
        command = commands.add_parser(name)
        command.add_argument("--inputs", required=True, help="Private acceptance inputs JSON outside the checkout")
        command.add_argument("--workspace", required=True, help="Disposable private workspace outside the checkout")
        command.add_argument("--report", required=True)
    for flag in ("--prior-installer", "--prior-manifest", "--edge-installer", "--flex-installer"):
        commands.choices["upgrade"].add_argument(flag, required=True)
    recognition = commands.choices["recognition"]
    recognition.add_argument("--edition", choices=("edge", "flex"), required=True)
    target = recognition.add_mutually_exclusive_group(required=True)
    target.add_argument("--installer")
    target.add_argument("--attach", help="Harness check against a running source server; never a release PASS")
    args = parser.parse_args(argv)
    if args.command == "verify-installer":
        print(json.dumps(verify_installer(args.installer, args.manifest), indent=2))
        return 0
    report = Report(args.report, args.command)
    try:
        report.finish((run_upgrade if args.command == "upgrade" else run_recognition)(args, report))
    except Exception as error:
        report.finish("FAIL", f"{type(error).__name__}: {error}")
        raise
    print(report.data["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
