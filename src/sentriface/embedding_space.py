"""Identity of the vector-producing pipeline for one local library."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass

from sentriface.errors import ModelSetupError
from sentriface.phase2_models import PIPELINE as PHASE2_PIPELINE


LIBRARY_SPACE_KEY = "embedding_space_v1"


@dataclass(frozen=True)
class EmbeddingSpace:
    pipeline: str
    dimension: int
    detector_sha256: str | None = None
    recognizer_sha256: str | None = None
    detector_input_width: int | None = None
    detector_input_height: int | None = None
    recognizer_crop_size: int | None = None
    detector_confidence: float | None = None

    def __post_init__(self) -> None:
        if type(self.dimension) is not int or not 0 < self.dimension <= 8192:
            raise ModelSetupError("Embedding space dimension is invalid")
        hashes = (self.detector_sha256, self.recognizer_sha256)
        sizes = (self.detector_input_width, self.detector_input_height, self.recognizer_crop_size)
        if self.pipeline == "sentriface-hash-v1":
            if any(value is not None for value in (*hashes, *sizes, self.detector_confidence)):
                raise ModelSetupError("Synthetic embedding space has unexpected model fields")
        elif self.pipeline in {"scrfd-arcface-cpu-v1", PHASE2_PIPELINE}:
            if not (
                all(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) for value in hashes)
                and all(type(value) is int and 0 < value <= 8192 for value in sizes)
                and type(self.detector_confidence) in (int, float) and 0 <= self.detector_confidence <= 1
            ):
                raise ModelSetupError("ONNX embedding space metadata is invalid")
        else:
            raise ModelSetupError("Embedding space pipeline is unsupported")

    def serialize(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), allow_nan=False)

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self.serialize().encode("utf-8")).hexdigest()

    @classmethod
    def parse(cls, value: object) -> EmbeddingSpace:
        if not isinstance(value, dict) or value.keys() != cls.__dataclass_fields__.keys():
            raise ModelSetupError("Saved embedding space metadata is invalid")
        return cls(**value)
