"""Prepare only the two publisher ONNX files for source evaluation."""

import argparse
import hashlib
import os
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

# This preparation precedes installation of the repository's Python package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sentriface import phase2_models as pins  # noqa: E402


ARTIFACTS = (
    (
        pins.YUNET_FILENAME, pins.YUNET_SHA256, pins.YUNET_SIZE,
        f"https://media.githubusercontent.com/media/opencv/opencv_zoo/{pins.YUNET_REVISION}"
        f"/models/face_detection_yunet/{pins.YUNET_FILENAME}",
    ),
    (
        pins.AURAFACE_FILENAME, pins.AURAFACE_SHA256, pins.AURAFACE_SIZE,
        f"https://huggingface.co/fal/AuraFace-v1/resolve/{pins.AURAFACE_REVISION}/{pins.AURAFACE_FILENAME}",
    ),
)


def verify(path: Path, digest: str, length: int) -> bool:
    if path.is_symlink() or not path.is_file() or path.stat().st_size != length:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def prepare(cache: Path, *, offline: bool) -> None:
    if cache.is_symlink():
        raise ValueError("The evaluation model cache cannot be a symlink")
    cache.mkdir(mode=0o700, exist_ok=True)
    for filename, digest, length, url in ARTIFACTS:
        path = cache / filename
        if verify(path, digest, length):
            print(f"Verified {filename}")
            continue
        if path.exists() or path.is_symlink() or offline:
            raise ValueError(f"Missing or invalid {filename}. Check the cache and publisher SHA-256.")
        print(f"Downloading {filename} from its pinned publisher revision", flush=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=cache, delete=False) as output:
                temporary = Path(output.name)
                with urlopen(url, timeout=60) as response:
                    remaining = length
                    while remaining:
                        chunk = response.read(min(1024 * 1024, remaining))
                        if not chunk:
                            break
                        output.write(chunk)
                        remaining -= len(chunk)
                    if response.read(1):
                        raise ValueError(f"Publisher response exceeds the pinned size for {filename}")
            if not verify(temporary, digest, length):
                raise ValueError(f"Publisher SHA-256 or size mismatch for {filename}")
            os.replace(temporary, path)
            print(f"Verified {filename}")
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    try:
        prepare(args.cache, offline=args.offline)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Phase 2 model preparation failed: {exc}\n")


if __name__ == "__main__":
    main()
