"""Windows edition authority and portable recognition commitment."""

from __future__ import annotations

import hashlib
import json
import re
import sys

from sentriface.errors import ModelSetupError


# Replaced only in the isolated compiler input. Unknown packaged values fail closed.
BUILD_EDITION = "source"
SETUP = "edge-setup"
FLEX = "flex"
PROTECTED = "Use the original recognition files and the same usage details to repair recognition."


def edition() -> str:
    if BUILD_EDITION == "source" and "__compiled__" not in globals() and not getattr(sys, "frozen", False):
        return "source"
    return FLEX if BUILD_EDITION == FLEX else "edge"


def validate_policy(value: str | None) -> str | None:
    if value is None or value in (SETUP, FLEX):
        return value
    if isinstance(value, str) and re.fullmatch(r"edge-v1:[a-f0-9]{64}", value):
        return value
    raise ModelSetupError("Recognition protection could not be verified. Contact support.")


def protected(value: str | None) -> bool:
    return validate_policy(value) not in (None, SETUP, FLEX)


def admit(store, *, existing: bool) -> str | None:
    """Run under the data directory instance lock before live bundle adoption."""
    policy = store.recognition_policy()
    product = edition()
    if product == "source":
        return policy
    if policy is None:
        if product == "edge" and existing:
            raise ModelSetupError("This library needs its original edition. Contact support.")
        policy = FLEX if product == FLEX else SETUP
        store.commit_recognition_policy(None, policy)
    if (product == FLEX) != (policy == FLEX):
        raise ModelSetupError("Open this library with its original edition.")
    return policy


def commitment(components, usage, config) -> str:
    # Upload names, local paths, actor, acceptance time and scheduling are not recognition inputs.
    content = {role: components[role]["sha256"] for role in ("detector", "recognizer", "calibration")}
    rights = {key: usage.get(key) for key in (
        "usage_basis", "organization", "licensor", "license_reference", "license_name",
    )}
    recognition = {key: getattr(config, key) for key in (
        "embedding_dim", "top_k", "high_confidence", "medium_confidence", "possible_confidence",
        "min_detector_confidence", "min_face_size", "min_quality_score", "warn_quality_score",
        "blur_threshold", "dark_threshold", "bright_threshold", "max_image_edge", "detector_input_size",
    )}
    payload = json.dumps([content, rights, recognition], sort_keys=True, allow_nan=False)
    return "edge-v1:" + hashlib.sha256(payload.encode()).hexdigest()


def require_match(policy, components, usage, config) -> None:
    if protected(policy) and policy != commitment(components, usage, config):
        raise ModelSetupError(PROTECTED)


def preserve_on_restore(live, staged) -> None:
    """Carry forward local protection when restoring a copy made before setup."""
    current = live.recognition_policy()
    incoming = staged.recognition_policy()
    if current == incoming or current is None:
        return
    if incoming is None or (incoming == SETUP and protected(current)):
        staged.commit_recognition_policy(incoming, current)
    elif current != SETUP or not protected(incoming):
        raise ModelSetupError("This backup needs its original recognition configuration.")
