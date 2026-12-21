"""Non-photographic file and partition controls only."""

import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_independent as intake  # noqa: E402


def test_range(tmp_path, monkeypatch):
    class Response:
        headers = {"Content-Range": "bytes 2-3/4"}
        status_code = 206

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def iter_content(self, size):
            yield b"cd"

    def get(url, **kwargs):
        assert kwargs["headers"]["Range"] == "bytes=2-"
        assert kwargs["timeout"] == (15, 60)
        return Response()

    monkeypatch.setattr(intake.requests, "get", get)
    (tmp_path / "source.part").write_bytes(b"ab")
    plan = dict(
        url="https://example.invalid",
        archive_sha256=hashlib.sha256(b"abcd").hexdigest(),
    )
    assert intake.acquire(tmp_path, plan).read_bytes() == b"abcd"
    (tmp_path / "source.zip").write_bytes(b"wrong")
    with pytest.raises(ValueError, match="mismatch"):
        intake.acquire(tmp_path, plan)


def test_ordered_intake(tmp_path):
    review = dict(
        absent_from_prior_studies=True,
        labels_verified=True,
        sessions_verified=True,
        derivatives_excluded=True,
        genuine_photos_verified=True,
    )
    rows = []
    plan = dict(
        rows=rows,
        independent_review=review,
        version="test",
        custody="test",
        exclusion_receipt="test",
        biometric_use_authorization=dict(reviewed=True, reference="test only"),
    )
    rng = np.random.default_rng(22)
    with ZipFile(tmp_path / "source.zip", "w") as z:
        for i in range(50):
            for j in range(5):
                img = rng.integers(0, 256, (64, 64), dtype=np.uint8)
                raw = cv2.imencode(".png", img)[1].tobytes()
                name = f"{i}-{j}.png"
                z.writestr(name, raw)
                rows.append(
                    dict(
                        id=str(i),
                        member=name,
                        sha256=hashlib.sha256(raw).hexdigest(),
                        split="validation" if i >= 10 else "calibration",
                        reviewed=True,
                        role="unknown" if i % 5 >= 3 else "known" if j else "gallery",
                        session=str(j),
                        capture=name,
                        box=[0, 0, 64, 64],
                        condition="other",
                    )
                )
        for name, data in [
            ("exact", raw),
            ("mirror", cv2.imencode(".png", cv2.flip(img, 1))[1].tobytes()),
            ("bad", b"junk"),
            ("reuse", b"reuse"),
        ]:
            z.writestr(name, data)
            rows.append(
                dict(
                    rows[-1],
                    member=name,
                    capture="49-4.png" if name == "reuse" else name,
                    sha256=hashlib.sha256(data).hexdigest(),
                )
            )
    plan["archive_sha256"] = intake.trial.digest(tmp_path / "source.zip")
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan))
    intake.prepare(tmp_path)
    intake.prepare(tmp_path)
    counts = json.loads((tmp_path / "inventory.json").read_bytes())
    assert counts["selected"] == 250
    assert counts["excluded"] == dict(exact=1, near_or_mirror=1, decode=1, capture=1)
    assert len(intake.trial.screen(tmp_path / "manifest.json")) == 250
    with pytest.raises(ValueError, match="Changed inputs"):
        path.write_text(json.dumps(dict(plan, version="other")))
        intake.prepare(tmp_path)


@pytest.mark.parametrize(
    "change", [dict(session="0"), dict(split="validation"), dict(role="unknown")]
)
def test_leakage(tmp_path, change):
    test_ordered_intake(tmp_path)
    plan = json.loads((tmp_path / "plan.json").read_bytes())
    plan["rows"][1].update(change)
    folder = tmp_path / "new"
    folder.mkdir(mode=0o700)
    (folder / "plan.json").write_text(json.dumps(plan))
    (folder / "source.zip").write_bytes((tmp_path / "source.zip").read_bytes())
    with pytest.raises(ValueError, match="leakage"):
        intake.prepare(folder)
