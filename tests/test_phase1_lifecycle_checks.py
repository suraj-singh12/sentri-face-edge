import runpy
from copy import deepcopy
from pathlib import Path

import pytest

from sentriface.api_payloads import _world_graph_v2_payload
from sentriface.cli import build_dev_engine
from sentriface.models import WorldGraphRequest

CHECKS = runpy.run_path(str(Path(__file__).parents[1] / "qa-evidence/phase1/lifecycle_checks.py"))


def test_fixed_world_query_retains_all_fields_except_generation_time(tmp_path):
    engine = build_dev_engine(tmp_path)
    engine.initialize()
    as_of = "2026-08-09T00:00:00+00:00"
    request = WorldGraphRequest(as_of=as_of)
    try:
        reference = _world_graph_v2_payload(engine.get_world_graph_v2_read(request))
        candidate = _world_graph_v2_payload(engine.get_world_graph_v2_read(request))
    finally:
        engine.close()
    compare = CHECKS["compare_world_at_fixed_time"]
    assert compare(reference, candidate, as_of=as_of)
    candidate["scope_totals"]["people"] += 1
    assert not compare(reference, candidate, as_of=as_of)
    divergent = deepcopy(reference)
    divergent["patterns"] = [{"calculation_scope": {"as_of": "2026-08-10T00:00:00+00:00"}}]
    with pytest.raises(ValueError, match="calculation scope"):
        compare(reference, divergent, as_of=as_of)


def test_recovery_proof_accepts_only_an_authenticated_sealed_archive(tmp_path, monkeypatch):
    from sentriface import recovery as module
    from sentriface.backup_proof import file_digest, identity
    from sentriface.backup_service import BackupService
    from sentriface.recovery_volumes import legacy_path

    data = legacy_path(tmp_path / "data")
    data.mkdir()
    destination = legacy_path(tmp_path / "copy")
    key = b"Q" * 32
    backups = BackupService(data / "sentriface.db", data / "backups",
                            database_key=key, retention_limit=5)
    recovery = module.RecoveryService(data, key, backups)
    custody = {}
    monkeypatch.setattr(recovery, "_load_code", lambda: custody.get("code"))
    monkeypatch.setattr(recovery, "_store_code", lambda code: custody.update(code=code))
    recovery.configure(destination)
    code = custody["code"]
    kit = recovery._kit_digest(destination, code)
    book = recovery._proof_book(destination, code, kit)
    book.path.parent.mkdir(exist_ok=True)
    inventory = {}
    verify = CHECKS["verify_copy_recovery_proof"]
    for name in ("first.sfbackup.enc", "second.sfbackup.enc"):
        archive = destination / name
        archive.write_bytes(f"synthetic sealed bytes for {name}".encode())
        inventory[name] = file_digest(archive)
        book.publish(name, inventory[name], identity(archive),
                     present=lambda file: (destination / file).is_file())
        verify(recovery, sealed_kit_sha256=kit, sealed_archives=inventory)
    with pytest.raises(ValueError, match="sealed archive"):
        verify(recovery, sealed_kit_sha256=kit, sealed_archives={"first.sfbackup.enc": inventory["first.sfbackup.enc"]})
    with pytest.raises(ValueError, match="sealed kit"):
        verify(recovery, sealed_kit_sha256="0" * 64, sealed_archives=inventory)
    book.path.unlink()
    with pytest.raises(ValueError, match="authenticated recovery proof"):
        verify(recovery, sealed_kit_sha256=kit, sealed_archives=inventory)
