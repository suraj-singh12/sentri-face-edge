"""Encrypted, account-owned checkpoints of unfinished interface work (#238).

A draft is not evidence. It never writes identity data, confirms a recognition
suggestion or creates a record. Restoring one only reopens the interface state
the operator had; every save still goes through the ordinary review endpoints
with their idempotency, permission and journal rules.

Each account has one protected file inside its own library. The file key is
derived from the library storage key, so another library cannot read it, and the
owner comes from the authenticated session, never from the request.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sentriface.errors import InputValidationError
from sentriface.secure_files import ProtectedFileError, read_protected_bytes, write_protected_bytes

FORMAT = 1
STALE_AFTER = timedelta(days=14)
MAX_VALUE_BYTES = 2 * 1024 * 1024
MAX_FILE_BYTES = 6 * 1024 * 1024
# Interface state worth keeping across a restart, and the capability it needs.
# Preferences such as sort order or sidebar width are not drafts.
DRAFT_KEYS: dict[str, str] = {
    "sentriface.activeView": "view",
    "sentriface.recognize.result": "recognize",
    "sentriface.recognize.selectedFace": "recognize",
    "sentriface.recognize.gallery": "recognize",
    "sentriface.recognize.galleryImage": "recognize",
    "sentriface.recognize.followup": "recognize",
    "sentriface.recognize.followupDone": "recognize",
    "sentriface.recognize.targetPerson": "recognize",
    "sentriface.recognize.eventDraft": "recognize",
    "sentriface.queue.completionIds": "add",
    "sentriface.queue.sessionId": "add",
    "sentriface.queue.event": "add",
    "sentriface.queue.eventDraft": "add",
    "sentriface.queue.regroupedDrafts": "add",
    "sentriface.queue.selectedGroupId": "add",
    "sentriface.queue.selectedFaces": "add",
    "sentriface.queue.accepted": "add",
    "sentriface.queue.followup": "add",
    "sentriface.queue.followupDone": "add",
    "sentriface.reference.commands": "add",
}


# Follow-up drafts keep Rank and Country sealed to the installation key, so even a
# restricted (Civilian) shell can hold them without reading them (useFollowupDraft.js).
SEALED_DRAFT_KEYS = frozenset({"sentriface.recognize.followup", "sentriface.queue.followup"})
SEALED_FIELDS = frozenset({"rank", "country"})
# Sender public key (32) + nonce (24) + MAC (16) is the smallest sealed box.
SEALED_MINIMUM_BYTES = 72
SEALED_MAXIMUM_CHARS = 8192


def _sealed(value: Any) -> bool:
    if not isinstance(value, str) or len(value) > SEALED_MAXIMUM_CHARS:
        return False
    try:
        return len(base64.b64decode(value, validate=True)) >= SEALED_MINIMUM_BYTES
    except (binascii.Error, ValueError):
        return False


def restricted_entries(entries: dict[str, Any], project) -> dict[str, Any]:
    """Apply the Civilian projection without discarding sealed follow-up fields.

    The projection would otherwise drop ``boxes.rank`` and ``boxes.country``, so a
    Defence draft checkpointed or restored under Civilian would lose them for good.
    Only well-formed sealed boxes survive. Plaintext values are still removed.
    """
    result: dict[str, Any] = {}
    for key, value in entries.items():
        if value is None:
            result[key] = None
            continue
        projected = project(value)
        boxes = value.get("boxes") if key in SEALED_DRAFT_KEYS and isinstance(value, dict) else None
        if isinstance(boxes, dict) and isinstance(projected, dict):
            projected["boxes"] = {field: box for field, box in boxes.items() if field in SEALED_FIELDS and _sealed(box)}
        result[key] = projected
    return result


def _now() -> datetime:
    return datetime.now(timezone.utc)


class OperatorDrafts:
    def __init__(self, data_dir: Path, storage_key: bytes | None) -> None:
        if not storage_key:
            raise RuntimeError("Draft checkpoints require the library storage key")
        self.root = data_dir / "drafts"
        self._key = hmac.digest(storage_key, b"sentriface/operator-drafts/v1", "sha256")
        self._lock = threading.Lock()

    def _path(self, user_id: str) -> Path:
        digest = hmac.new(self._key, user_id.encode("utf-8"), hashlib.sha256).hexdigest()
        return self.root / f"{digest}.draft"

    def _load(self, user_id: str) -> dict[str, Any]:
        path = self._path(user_id)
        if not path.is_file():
            return {}
        try:
            record = json.loads(read_protected_bytes(path, self._key, require_protected=True, maximum_bytes=MAX_FILE_BYTES))
        except (ProtectedFileError, ValueError, OSError):
            # Fail closed. An unreadable checkpoint is never shown and never overwritten silently.
            raise InputValidationError("The saved unfinished work could not be read.", "draft_unreadable") from None
        if record.get("format") != FORMAT or record.get("user_id") != user_id or not isinstance(record.get("entries"), dict):
            raise InputValidationError("The saved unfinished work could not be read.", "draft_unreadable")
        return record["entries"]

    def _store(self, user_id: str, entries: dict[str, Any]) -> None:
        path = self._path(user_id)
        if not entries:
            path.unlink(missing_ok=True)
            return
        data = json.dumps({"format": FORMAT, "user_id": user_id, "entries": entries}, separators=(",", ":")).encode("utf-8")
        if len(data) > MAX_FILE_BYTES:
            raise InputValidationError("This unfinished work is too large to keep.", "draft_too_large")
        write_protected_bytes(path, data, self._key, mode=0o600)

    def read(self, user_id: str, capabilities: frozenset[str]) -> dict[str, Any]:
        """Return current entries the account may still see. Stale entries are removed."""
        with self._lock:
            entries = self._load(user_id)
            cutoff = _now() - STALE_AFTER
            fresh = {key: entry for key, entry in entries.items()
                     if key in DRAFT_KEYS and _saved_at(entry) and _saved_at(entry) >= cutoff}
            if fresh != entries:
                self._store(user_id, fresh)
        visible = {key: entry for key, entry in fresh.items() if DRAFT_KEYS[key] in capabilities}
        return {
            "entries": {key: entry["value"] for key, entry in visible.items()},
            "saved_at": max((entry["saved_at"] for entry in visible.values()), default=None),
            "withheld": len(fresh) - len(visible),
        }

    def save(self, user_id: str, capabilities: frozenset[str], changes: Any) -> dict[str, Any]:
        """Apply a partial update. A null value removes that entry."""
        if not isinstance(changes, dict) or not changes or len(changes) > len(DRAFT_KEYS):
            raise InputValidationError("Send between one and all draft entries.", "invalid_draft")
        stamp = _now().isoformat()
        prepared: dict[str, Any] = {}
        for key, value in changes.items():
            if key not in DRAFT_KEYS:
                raise InputValidationError("This interface state cannot be kept as a draft.", "invalid_draft")
            if DRAFT_KEYS[key] not in capabilities:
                raise InputValidationError("Your account cannot keep this unfinished work.", "draft_not_permitted")
            if value is not None and len(json.dumps(value, separators=(",", ":"))) > MAX_VALUE_BYTES:
                raise InputValidationError("This unfinished work is too large to keep.", "draft_too_large")
            prepared[key] = value
        with self._lock:
            try:
                entries = self._load(user_id)
            except InputValidationError:
                entries = None
            if entries is None:
                # Keep the unreadable file for investigation. Do not replace it.
                raise InputValidationError("The saved unfinished work could not be read.", "draft_unreadable")
            for key, value in prepared.items():
                if value is None:
                    entries.pop(key, None)
                else:
                    entries[key] = {"value": value, "saved_at": stamp}
            self._store(user_id, entries)
        return {"saved_at": stamp, "entries": len(entries)}

    def discard(self, user_id: str) -> None:
        with self._lock:
            self._path(user_id).unlink(missing_ok=True)

    def discard_all(self) -> int:
        """Used after a library restore. Drafts that predate the restored records are not reopened."""
        with self._lock:
            removed = 0
            if self.root.is_dir():
                for path in self.root.glob("*.draft"):
                    path.unlink(missing_ok=True)
                    removed += 1
            return removed


def _saved_at(entry: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(entry["saved_at"])
    except (KeyError, TypeError, ValueError):
        return None
