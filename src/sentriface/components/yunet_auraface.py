"""CPU adapters for the exact Phase 2 detector and recognizer."""

from __future__ import annotations

import math
import threading
from pathlib import Path
from typing import Any

from sentriface.components.image_ops import ARCFACE_TEMPLATE, load_bgr_image
from sentriface.components.onnx_components import OnnxRuntimeSession, _cv2, _numpy, _validated_embedding
from sentriface.errors import InputImageError, ModelSetupError
from sentriface.models import DetectedFace, Embedding, FaceBox
from sentriface.phase2_models import DETECTOR_CONFIDENCE, DETECTOR_MAX_EDGE, RECOGNIZER_CROP_SIZE


class YuNetDetector:
    """Use OpenCV's FaceDetectorYN BGR blob, stride decoder and NMS."""

    input_size = (DETECTOR_MAX_EDGE, DETECTOR_MAX_EDGE)
    confidence_threshold = DETECTOR_CONFIDENCE

    def __init__(self, model_path: Path, storage_key: bytes | None = None) -> None:
        self.storage_key = storage_key
        self._lock = threading.Lock()
        cv2 = _cv2()
        try:
            self._detector = cv2.FaceDetectorYN.create(
                str(model_path), "", self.input_size, self.confidence_threshold, 0.3, 5000,
                cv2.dnn.DNN_BACKEND_OPENCV, cv2.dnn.DNN_TARGET_CPU,
            )
        except cv2.error as exc:
            raise ModelSetupError("Could not load the YuNet detector") from exc

    def detect(self, image_path: Path) -> list[DetectedFace]:
        return self.detect_image(load_bgr_image(image_path, self.storage_key))

    def detect_image(self, image: Any) -> list[DetectedFace]:
        cv2 = _cv2()
        height, width = image.shape[:2]
        scale = min(1.0, DETECTOR_MAX_EDGE / max(width, height))
        resized_size = (max(1, round(width * scale)), max(1, round(height * scale)))
        if resized_size != (width, height):
            image = cv2.resize(image, resized_size, interpolation=cv2.INTER_AREA)
        try:
            with self._lock:
                self._detector.setInputSize(resized_size)
                _, rows = self._detector.detect(image)
        except cv2.error as exc:
            raise ModelSetupError("YuNet detector inference failed") from exc
        return decode_yunet_faces(rows, resized_size, (width, height))


def decode_yunet_faces(
    rows: Any, input_size: tuple[int, int], original_size: tuple[int, int],
) -> list[DetectedFace]:
    if rows is None:
        return []
    np = _numpy()
    if rows.ndim != 2 or rows.shape[1] != 15 or not np.isfinite(rows).all():
        raise ModelSetupError("YuNet returned invalid boxes, landmarks or confidence")
    width, height = original_size
    sx, sy = width / input_size[0], height / input_size[1]
    faces = []
    for row in rows.tolist():
        x, y, w, h, *landmarks, score = row
        if not 0 <= score <= 1 or w <= 0 or h <= 0:
            raise ModelSetupError("YuNet returned invalid box dimensions or confidence")
        # Float32 output can round the configured confidence boundary down.
        if score < float(np.float32(DETECTOR_CONFIDENCE)):
            continue
        left = max(0, math.floor(x * sx))
        top = max(0, math.floor(y * sy))
        right = min(width, math.ceil((x + w) * sx))
        bottom = min(height, math.ceil((y + h) * sy))
        if right <= left or bottom <= top:
            continue
        # OpenCV returns anatomical right eye, left eye, nose, right mouth,
        # left mouth, which already matches the InsightFace template order.
        points = tuple((px * sx, py * sy) for px, py in zip(landmarks[::2], landmarks[1::2]))
        faces.append(DetectedFace(FaceBox(left, top, right - left, bottom - top, score), score, points))
    return faces


class AuraFaceEmbedder:
    output_size = RECOGNIZER_CROP_SIZE

    def __init__(
        self, model_path: Path, intra_op_threads: int = 1, storage_key: bytes | None = None,
    ) -> None:
        self.storage_key = storage_key
        self.runtime = OnnxRuntimeSession(model_path, intra_op_threads)
        shape = self.runtime.input_shape
        outputs = self.runtime.session.get_outputs()
        if (
            self.runtime.input_name != "data" or len(shape) != 4
            or (isinstance(shape[0], int) and shape[0] != 1)
            or tuple(shape[1:]) != (3, self.output_size, self.output_size)
            or len(outputs) != 1 or outputs[0].name != "1333"
            or outputs[0].type != "tensor(float)" or len(outputs[0].shape) != 2
            or (isinstance(outputs[0].shape[0], int) and outputs[0].shape[0] != 1)
            or outputs[0].shape[1] != 512
            or self.runtime.session.get_providers() != ["CPUExecutionProvider"]
        ):
            raise ModelSetupError("ONNX model does not match the AuraFace v1 CPU contract")

    def encode(self, image_path: Path, face: DetectedFace) -> Embedding:
        image = load_bgr_image(image_path, self.storage_key)
        return self.encode_aligned(align_auraface(image, face))

    def encode_aligned(self, crop: Any) -> Embedding:
        outputs = self.runtime.run(auraface_tensor(crop))
        if len(outputs) != 1 or outputs[0].shape != (1, 512):
            raise ModelSetupError("AuraFace must return one 512-dimensional embedding")
        return _validated_embedding(outputs[0])


def auraface_tensor(crop: Any) -> Any:
    np = _numpy()
    if crop.shape != (RECOGNIZER_CROP_SIZE, RECOGNIZER_CROP_SIZE, 3) or crop.dtype != np.uint8:
        raise InputImageError("AuraFace requires an aligned 112 × 112 color crop")
    rgb = crop[:, :, ::-1].astype(np.float32)
    rgb = (rgb - np.float32(127.5)) * np.float32(1 / 127.5)
    return np.ascontiguousarray(rgb.transpose(2, 0, 1)[None, ...])


def align_auraface(image: Any, face: DetectedFace) -> Any:
    """Least-squares similarity transform over all five landmarks."""
    np, cv2 = _numpy(), _cv2()
    source = np.asarray(face.landmarks, dtype=np.float64)
    if source.shape != (5, 2) or not np.isfinite(source).all():
        raise InputImageError("AuraFace requires five valid ordered face landmarks")
    target = np.asarray(ARCFACE_TEMPLATE, dtype=np.float64)
    source_center = source.mean(axis=0)
    target_center = target.mean(axis=0)
    sx, sy = (source - source_center).T
    tx, ty = (target - target_center).T
    squared_length = np.dot(sx, sx) + np.dot(sy, sy)
    if squared_length <= 1e-12:
        raise InputImageError("AuraFace landmarks do not define a face alignment")
    a = (np.dot(sx, tx) + np.dot(sy, ty)) / squared_length
    b = (np.dot(sx, ty) - np.dot(sy, tx)) / squared_length
    if not math.isfinite(a * a + b * b) or a * a + b * b <= 1e-12:
        raise InputImageError("AuraFace landmarks do not define a face alignment")
    matrix = np.array([[a, -b], [b, a]])
    affine = np.column_stack((matrix, target_center - matrix @ source_center))
    return cv2.warpAffine(image, affine, (RECOGNIZER_CROP_SIZE,) * 2, flags=cv2.INTER_LINEAR)
