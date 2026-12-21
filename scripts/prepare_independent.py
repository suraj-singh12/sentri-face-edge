"""Private, ordered ZIP intake for #211. No inference or inferred permissions."""

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

import cv2
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "qa-evidence/phase2"), str(ROOT / "src")]
import validate as trial  # noqa: E402
from sentriface.api_server import InputValidationError  # noqa: E402


def acquire(folder, plan):
    archive = folder / "source.zip"
    part = folder / "source.part"
    expected = plan["archive_sha256"]
    if not re.fullmatch("[a-f0-9]{64}", expected):
        raise ValueError("Require pinned SHA-256")
    if archive.exists():
        if trial.digest(archive) != expected:
            raise ValueError("Local archive mismatch")
        return archive
    url = plan["url"]
    if not url.startswith("https://"):
        raise ValueError("Direct HTTPS required")
    start = part.stat().st_size if part.exists() else 0
    headers = {"Accept-Encoding": "identity"}
    if start:
        headers["Range"] = f"bytes={start}-"
    if not start or trial.digest(part) != expected:
        with requests.get(
            url, headers=headers, timeout=(15, 60), stream=True, allow_redirects=False
        ) as res:
            if res.status_code == 206 and start:
                if not res.headers.get("Content-Range", "").startswith(
                    f"bytes {start}-"
                ):
                    raise ValueError("Unexpected offset")
            elif res.status_code == 200:
                start = 0
            else:
                raise ValueError(f"Stopped at HTTP {res.status_code}")
            with part.open("ab" if start else "wb") as out:
                for chunk in res.iter_content(1024 * 1024):
                    out.write(chunk)
                    print("bytes", out.tell(), flush=True)
        if trial.digest(part) != expected:
            raise ValueError(
                "Incomplete or incorrect archive. Inspect private partial before retry."
            )
    part.rename(archive)
    return archive


def save(path, data):
    raw = json.dumps(data, sort_keys=True, indent=2).encode()
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError("Changed inputs require a fresh private directory")
        return
    with path.open("xb") as out:
        out.write(raw)


def prepare(folder):
    folder = folder.resolve()
    if any(
        (p / ".git").is_file() or (p / ".git" / "HEAD").exists()
        for p in [folder, *folder.parents]
    ) or folder.is_relative_to(ROOT):
        raise ValueError("Use storage outside Git")
    if os.name == "posix" and folder.stat().st_mode & 0o077:
        raise ValueError("Require owner-only directory")
    path = folder / "plan.json"
    plan = json.loads(path.read_bytes())
    auth = plan["biometric_use_authorization"]
    review = plan["independent_review"]
    if (
        auth.get("reviewed") is not True
        or not auth.get("reference", "").strip()
        or any(not plan[k].strip() for k in ("version", "custody", "exclusion_receipt"))
        or not all(
            review.get(k) is True
            for k in (
                "absent_from_prior_studies",
                "labels_verified",
                "sessions_verified",
                "derivatives_excluded",
                "genuine_photos_verified",
            )
        )
    ):
        raise ValueError("Private custodian review required")
    save(
        folder / "provenance.json",
        {
            "plan_sha256": trial.digest(path),
            "archive_sha256": plan["archive_sha256"],
            "version": plan["version"],
        },
    )
    archive = acquire(folder, plan)
    groups = defaultdict(list)
    splits, roles, sessions = {}, {}, {}
    rejected, photos = {}, []
    hashes, captures, frames, crops = set(), set(), set(), set()
    members = set()
    intended_known = {r["id"] for r in plan["rows"] if r["role"] == "known"}
    with ZipFile(archive) as source:
        if len(set(source.namelist())) != len(source.infolist()):
            raise ValueError("Ambiguous archive names")
        for row in plan["rows"]:
            member, key = row["member"], row["id"]
            split, role, session = row["split"], row["role"], row["session"]
            if member in members or not all(
                isinstance(v, str) and v.strip() for v in (key, session, row["capture"])
            ):
                raise ValueError("Repeated member or missing label")
            members.add(member)
            kind = "unknown" if role == "unknown" else "enrolled"
            if (
                split not in ("calibration", "validation")
                or role not in ("gallery", "known", "unknown")
                or splits.setdefault(key, split) != split
                or roles.setdefault(key, kind) != kind
                or sessions.setdefault((key, session), role) != role
            ):
                raise ValueError("Invalid partition or leakage")
            if row["reviewed"] is not True or row.get("exclude"):
                rejected[member] = row.get("exclude") or "unreviewed"
                continue
            if source.getinfo(member).file_size > trial.UPLOAD_RESIZE_LIMIT_BYTES:
                rejected[member] = "oversize"
                continue
            raw = source.read(member)
            digest = hashlib.sha256(raw).hexdigest()
            if digest != row["sha256"]:
                raise ValueError("Member mismatch")
            if digest in hashes or row["capture"] in captures:
                rejected[member] = "exact" if digest in hashes else "capture"
                continue
            try:
                gray = cv2.cvtColor(trial._decode_upload_image(raw), cv2.COLOR_BGR2GRAY)
            except (InputValidationError, cv2.error):
                rejected[member] = "decode"
                continue
            x, y, w, h = row["box"]
            if (
                min(x, y) < 0
                or min(w, h) < 1
                or x + w > gray.shape[1]
                or y + h > gray.shape[0]
            ):
                rejected[member] = "box"
                continue
            try:
                trial.check_duplicate(gray, frames)
                trial.check_duplicate(gray[y : y + h, x : x + w], crops)
            except ValueError:
                rejected[member] = "near_or_mirror"
                continue
            hashes.add(digest)
            captures.add(row["capture"])
            groups[key].append(row)
            if len(hashes) % 50 == 0:
                print("screened candidates", len(hashes), flush=True)
        for key, rows in groups.items():
            refs = [r for r in rows if r["role"] == "gallery"]
            probes = [r for r in rows if r["role"] != "gallery"]
            if (
                roles[key] == "enrolled"
                and (
                    not refs
                    or (
                        key in intended_known
                        and (not probes or min(2, len(refs)) + len(probes) < 5)
                    )
                )
                or (roles[key] == "unknown" and len(probes) < 5)
            ):
                rejected.update({r["member"]: "insufficient" for r in rows})
                continue
            for row in refs[:2] + probes[: 10 - len(refs[:2])]:
                suffix = Path(row["member"]).suffix.lower()
                if suffix not in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
                    raise ValueError("Unsupported image extension")
                name = row["sha256"] + suffix
                target = folder / name
                if not target.exists():
                    with target.open("xb") as out:
                        out.write(source.read(row["member"]))
                face = {k: row[k] for k in ("id", "role", "capture", "session", "box")}
                photos.append(
                    dict(
                        file=name,
                        sha256=row["sha256"],
                        faces=[face],
                        reviewed=True,
                        split=row["split"],
                        condition=row["condition"],
                    )
                )
            for row in refs[2:] + probes[10 - len(refs[:2]) :]:
                rejected[row["member"]] = "sampling_cap"
    save(folder / "exclusions.json", rejected)
    candidate = folder / "screening.json"
    manifest = dict(
        biometric_use_authorization=auth, independent_review=review, photos=photos
    )
    save(candidate, manifest)
    counts = {
        "listed": len(members),
        "excluded": dict(Counter(rejected.values())),
        "selected": len(photos),
    }
    for split in ("calibration", "validation"):
        faces = [p["faces"][0] for p in photos if p["split"] == split]
        counts[split] = {
            role: {
                "people": len({f["id"] for f in faces if f["role"] == role}),
                "photos": sum(f["role"] == role for f in faces),
            }
            for role in ("gallery", "known", "unknown")
        }
    save(folder / "inventory.json", counts)
    print(json.dumps(counts))
    trial.screen(candidate)
    if (
        sum(counts[s]["known"]["people"] for s in ("calibration", "validation")) < 30
        or sum(counts[s]["unknown"]["people"] for s in ("calibration", "validation"))
        < 20
    ):
        raise ValueError("Below minimum")
    final = folder / "manifest.json"
    save(final, manifest)
    print("manifest SHA-256", trial.digest(final))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    prepare(parser.parse_args().private)
