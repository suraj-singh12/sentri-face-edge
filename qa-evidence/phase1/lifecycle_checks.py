"""Read-only checks for private Phase 1 lifecycle evidence."""
from datetime import datetime
from pathlib import Path

from sentriface.backup_proof import identity
from sentriface.recovery import RecoveryService
from sentriface.recovery_volumes import legacy_path


def compare_world_at_fixed_time(reference: dict, candidate: dict, *, as_of: str) -> bool:
    """Compare exact World v2 replies to a pinned query except generation time."""
    pinned = _timestamp(as_of)
    for reply in (reference, candidate):
        if reply.get("contract") != "sentriface.world-graph" or reply.get("contract_version") != 2:
            raise ValueError("Expected the World v2 contract")
        if reply.get("as_of") != as_of or _timestamp(reply.get("generated_at")) < pinned:
            raise ValueError("Response timing does not match the pinned query")
        _check_world_scopes(reply, as_of)
    return {k: v for k, v in reference.items() if k != "generated_at"} == {
        k: v for k, v in candidate.items() if k != "generated_at"
    }


def _timestamp(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("Expected a timezone-aware timestamp")
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is None:
        raise ValueError("Expected a timezone-aware timestamp")
    return timestamp


def _check_world_scopes(node: object, as_of: str) -> None:
    if isinstance(node, list):
        for child in node:
            _check_world_scopes(child, as_of)
    elif isinstance(node, dict):
        if "calculation_scope" in node and node["calculation_scope"]:
            scope = node["calculation_scope"]
            if not isinstance(scope, dict) or scope.get("as_of") != as_of:
                raise ValueError("A calculation scope does not match the response as_of")
        for child in node.values():
            _check_world_scopes(child, as_of)


def verify_copy_recovery_proof(
    recovery: RecoveryService, *, sealed_kit_sha256: str, sealed_archives: dict[str, str],
) -> None:
    """Prove the selected archive on an isolated copy belongs to the sealed set."""
    settings = recovery._read_settings()
    if not settings.get("destination") or not sealed_archives:
        raise ValueError("Missing recovery destination or sealed archive inventory")
    destination = legacy_path(Path(settings["destination"]))
    code = recovery._load_code()
    if not code:
        raise ValueError("Recovery custody is unavailable")
    with recovery._held_destination(destination, settings) as (_, held, _, _):
        kit_digest = recovery._kit_digest(destination, code)
        if kit_digest != sealed_kit_sha256:
            raise ValueError("Recovery kit differs from the sealed kit")
        _, kit_present, receipt = recovery._external_status(destination, code)
        if not kit_present or not receipt or sealed_archives.get(receipt["name"]) != receipt["digest"]:
            raise ValueError("No authenticated recovery proof for a sealed archive")
        if (identity(destination, directory=True) != held
                or not recovery._archive_matches(destination, receipt)
                or recovery._kit_digest(destination, code) != kit_digest):
            raise ValueError("Recovery destination or proven files changed during verification")
