"""Internal finalized photo geometry and disclosure boundaries.

Geometry is sensitive immutable history. Only the Event display read discloses
validated coordinates. Full encrypted database backups retain the raw record.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from sentriface.secure_files import read_protected_bytes


def public_review_metadata(value):
    """Strip reserved metadata recursively, including historic/client JSON."""
    if isinstance(value, dict):
        return {key: public_review_metadata(item) for key, item in value.items()
                if key != "face_geometry"}
    if isinstance(value, (list, tuple)):
        return [public_review_metadata(item) for item in value]
    return value


def retained_frame(path: str, key: bytes | None) -> dict | None:
    """Decode the actual retained bytes, applying the detector's EXIF policy.

    Deliberately hash decrypted bytes, even for content-addressed object paths.
    A filename or equal image dimensions cannot establish source identity.
    Missing optional display data must never prevent legitimate finalization.
    """
    try:
        import cv2
        import numpy as np
        from sentriface.engine import IMAGE_EXTENSIONS
    except ImportError:
        return None
    try:
        if Path(path).suffix.lower() not in IMAGE_EXTENSIONS:
            return None
        data = read_protected_bytes(Path(path), key)
        if not data:
            return None
        image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return None
        height, width = image.shape[:2]
        return {"width": int(width), "height": int(height),
                "sha256": hashlib.sha256(data).hexdigest()}
    except (cv2.error, OSError, ValueError, RuntimeError):
        return None


def finalized_geometry(staged, frame: dict | None, media_id: str) -> dict | None:
    if frame is None or any(type(staged[field]) is not int for field in
                            ("box_x", "box_y", "box_width", "box_height")):
        return None
    x = max(0, staged["box_x"])
    y = max(0, staged["box_y"])
    right = min(frame["width"], staged["box_x"] + staged["box_width"])
    bottom = min(frame["height"], staged["box_y"] + staged["box_height"])
    if right <= x or bottom <= y:
        return None
    return {"version": 1, "media_id": media_id, "frame": frame,
            "coordinate_space": "exif-upright-pixels",
            "box": {"x": x, "y": y, "width": right - x, "height": bottom - y}}


def display_geometry(value, frame: dict | None, media_id: str) -> dict | None:
    """Fail closed for unknown, malformed, mismatched or unavailable sources."""
    if not isinstance(value, dict) or frame is None:
        return None
    if (value.get("version") != 1 or value.get("media_id") != media_id
            or value.get("coordinate_space") != "exif-upright-pixels"
            or value.get("frame") != frame):
        return None
    box = value.get("box")
    if not isinstance(box, dict) or set(box) != {"x", "y", "width", "height"}:
        return None
    if any(type(number) is not int for number in box.values()):
        return None
    if (box["x"] < 0 or box["y"] < 0 or box["width"] <= 0 or box["height"] <= 0
            or box["x"] + box["width"] > frame["width"]
            or box["y"] + box["height"] > frame["height"]):
        return None
    return {"box": box, "frame": {"width": frame["width"], "height": frame["height"]},
            "source_sha256": frame["sha256"]}
