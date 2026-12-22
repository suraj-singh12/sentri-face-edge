"""Repeat the #205 same-host recovery exercise with the installed, unlicensed application."""
import secrets
import sys
import tempfile
import uuid
from pathlib import Path

from sentriface.backup_service import BackupService
from sentriface.recovery import RECOVERY_KIT_NAME, RecoveryService
from sentriface.secure_storage import load_or_create_master_key
from windows_release_acceptance import App, owner_account, require, running, sign_in


def check(app, edition, owner, first=False):
    sign_in(app, owner, first)
    require(app.call("models/status")["edition"] == edition, "Unexpected installed edition")
    status = app.call("license/status")
    require(status["enforced"] and not status["licensed"], "Expected licence enforcement")
    app.call("persons", reject={"license_required"})


def restore(app, backup_id):
    result = app.call("backups/restore", {"backup_id": backup_id, "operation_id": str(uuid.uuid4())})
    require(result["restore"]["outcome"] == "COMMITTED", "Restore did not commit")


def exercise(exe, edition, root):
    source, target, external = root / "original", root / "empty", root / "external"
    source.mkdir()
    target.mkdir()
    owner = owner_account()
    with running(App(source, exe)) as app:
        check(app, edition, owner, first=True)
        restore(app, app.call("backups", {})["backup"]["backup_id"])

    key = load_or_create_master_key(source)
    backups = BackupService(source / "sentriface.db", source / "backups", data_dir=source, database_key=key)
    code = RecoveryService(source, key, backups).configure(external)["recovery_code"]
    password = secrets.token_urlsafe(32) + "-Aa9"
    with running(App(source, exe)) as app:
        check(app, edition, owner)
        current = app.call("backups", {})["backup"]["backup_id"]
        archive = app.call(f"backups/{current}/encrypted-download", {"passphrase": password})
        require(archive and not archive.startswith(b"PK"), "Expected encrypted Safety Copy")

    with running(App(target, exe), (external / RECOVERY_KIT_NAME, code)) as app:
        check(app, edition, owner, first=True)
        imported = app.call("backups/import?filename=test.sfbackup.enc", archive, backup_password=password)
        restore(app, imported["backup"]["backup_id"])
    with running(App(target, exe)) as app:
        check(app, edition, owner)
        require(not list(target.rglob("*.onnx")), "Unexpected model in restored data")
    print("PASS", edition, "Safety Copy restore, fresh-directory kit recovery and restart")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        exercise(Path(sys.argv[1]).resolve(), sys.argv[2], Path(temp))
