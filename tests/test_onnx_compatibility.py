from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from types import SimpleNamespace

from sentriface.components.onnx_components import _validated_embedding, identify_detector, validate_onnx_runtime_pair
from sentriface.errors import ModelSetupError


class _Session:
    def __init__(self, outputs, providers=("CPUExecutionProvider",)) -> None:
        self._outputs = [SimpleNamespace(shape=shape) for shape in outputs]
        self._providers = list(providers)

    def get_outputs(self):
        return self._outputs

    def get_providers(self):
        return self._providers


def _component(input_shape, outputs, providers=("CPUExecutionProvider",)):
    return SimpleNamespace(
        output_size=112,
        runtime=SimpleNamespace(
            input_shape=input_shape,
            session=_Session(outputs, providers),
        )
    )


class OnnxCompatibilityTest(unittest.TestCase):
    def test_identification_requires_one_assignment_regardless_of_names_or_order(self):
        finder = _component([1, 3, 640, 640], [[1, 5]]).runtime
        matcher = _component([1, 3, 112, 112], [[1, 512]]).runtime
        first, second = Path("matching.onnx"), Path("finder.onnx")
        with patch("sentriface.components.onnx_components.OnnxRuntimeSession",
                   side_effect=[finder, matcher, matcher, finder, finder, finder, matcher, matcher]):
            self.assertEqual(identify_detector(first, second, embedding_dim=512), 0)
            self.assertEqual(identify_detector(second, first, embedding_dim=512), 1)
            with self.assertRaisesRegex(ModelSetupError, "Unsupported"):
                identify_detector(first, second, embedding_dim=512)
            with self.assertRaisesRegex(ModelSetupError, "Ambiguous"):
                identify_detector(first, second, embedding_dim=512)

    def test_supported_detector_and_recognizer_contracts_are_bounded(self) -> None:
        detector = _component([1, 3, 640, 640], [[1, 100, 4]] * 9)
        recognizer = _component([1, 3, 112, 112], [[1, 512]])
        facts = validate_onnx_runtime_pair(
            detector, recognizer, expected_embedding_dimension=512,
        )
        self.assertEqual(facts["embedding_dimension"], 512)
        self.assertEqual(facts["provider"], "CPUExecutionProvider")

    def test_recognizer_spatial_dimensions_must_accept_the_inference_crop(self) -> None:
        detector = _component([1, 3, 640, 640], [[1, 100, 4]] * 9)
        for height, width in [(160, 160), (112, 160), (160, 112), (None, 160), (160, "width")]:
            with self.subTest(height=height, width=width), self.assertRaisesRegex(ModelSetupError, "112x112"):
                validate_onnx_runtime_pair(
                    detector, _component([1, 3, height, width], [[1, 512]]),
                    expected_embedding_dimension=512,
                )
        for height, width in [(112, None), ("height", 112), (None, None), ("height", "width")]:
            with self.subTest(height=height, width=width):
                facts = validate_onnx_runtime_pair(
                    detector, _component([1, 3, height, width], [[1, 512]]),
                    expected_embedding_dimension=512,
                )
                self.assertTrue(facts["compatible"])

    def test_runtime_output_rejects_wrong_length_nonfinite_and_zero(self) -> None:
        for raw in (np.ones((2, 512)), np.zeros(512), np.full(512, np.nan), np.full(512, np.inf)):
            with self.subTest(shape=raw.shape), self.assertRaisesRegex(ModelSetupError, "finite, nonzero"):
                _validated_embedding(raw)
        self.assertEqual(_validated_embedding([1.0] + [0.0] * 511), (1.0,) + (0.0,) * 511)

    def test_wrong_embedding_detector_or_provider_contract_refuses(self) -> None:
        valid_detector = _component([1, 3, 640, 640], [[1, 100, 4]] * 9)
        with self.assertRaisesRegex(ModelSetupError, "512-dimensional"):
            validate_onnx_runtime_pair(
                valid_detector,
                _component([1, 3, 112, 112], [[1, 256]]),
                expected_embedding_dimension=512,
            )
        with self.assertRaisesRegex(ModelSetupError, "SCRFD"):
            validate_onnx_runtime_pair(
                _component([1, 3, 640, 640], [[1, 2, 4]]),
                _component([1, 3, 112, 112], [[1, 512]]),
                expected_embedding_dimension=512,
            )
        with self.assertRaisesRegex(ModelSetupError, "CPUExecutionProvider"):
            validate_onnx_runtime_pair(
                valid_detector,
                _component([1, 3, 112, 112], [[1, 512]], providers=("Other",)),
                expected_embedding_dimension=512,
            )


if __name__ == "__main__":
    unittest.main()
