from __future__ import annotations

import io
import json
import tempfile
import uuid
import unittest
from dataclasses import replace
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from sentriface import cli
from sentriface.config import config_for_hardware
from sentriface.hardware import assess_hardware
from sentriface.secure_storage import load_or_create_master_key
from sentriface.cli import build_dev_engine


class CliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.authorization_patch = patch("sentriface.cli._authorize_cli")
        self.authorization_patch.start()

    def tearDown(self) -> None:
        self.authorization_patch.stop()

    def test_profile_command_prints_runtime_settings(self) -> None:
        output = io.StringIO()

        with patch("sys.argv", ["sentriface", "--profile", "low", "profile"]):
            with redirect_stdout(output):
                code = cli.main()

        self.assertEqual(code, 0)
        text = output.getvalue()
        self.assertIn("tier=low", text)
        self.assertIn("max_workers=1", text)
        self.assertIn("runtime=dev", text)

    def test_json_profile_command(self) -> None:
        output = io.StringIO()

        with patch("sys.argv", ["sentriface", "--json", "--profile", "low", "profile"]):
            with redirect_stdout(output):
                code = cli.main()

        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["tier"], "low")
        self.assertEqual(payload["max_workers"], 1)
        self.assertEqual(payload["onnx_intra_threads"], 1)

    def test_profile_accepts_runtime_threshold_overrides(self) -> None:
        output = io.StringIO()

        with patch(
            "sys.argv",
            [
                "sentriface",
                "--json",
                "--profile",
                "low",
                "--high-confidence",
                "0.7",
                "--medium-confidence",
                "0.5",
                "--min-quality-score",
                "0.6",
                "--max-image-edge",
                "720",
                "profile",
            ],
        ):
            with redirect_stdout(output):
                code = cli.main()

        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["high_confidence"], 0.7)
        self.assertEqual(payload["medium_confidence"], 0.5)
        self.assertEqual(payload["min_quality_score"], 0.6)
        self.assertEqual(payload["max_image_edge"], 720)

    def test_onnx_profile_reports_effective_calibration(self) -> None:
        import hashlib
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as temporary:
            data = Path(temporary)
            model_dir = data / "fixture"
            model_dir.mkdir()
            recognizer = model_dir / "recognizer.onnx"
            recognizer.write_bytes(b"test bytes")
            (model_dir / "calibration.json").write_text(json.dumps({
                "recognizer_sha256": hashlib.sha256(recognizer.read_bytes()).hexdigest(),
                "calibration_method": "sentriface-default",
                "thresholds": {"possible": 0.42, "likely": 0.58, "strong": 0.71},
            }), encoding="utf-8")
            output = io.StringIO()
            argv = ["sentriface", "--runtime", "onnx", "--data-dir", str(data),
                    "--high-confidence", "0.8", "--json", "profile"]
            with (patch("sys.argv", argv), redirect_stdout(output),
                  patch.object(cli, "resolve_startup_model_bundle", return_value=SimpleNamespace(directory=model_dir)),
                  patch.object(cli, "require_os_network_policy")):
                self.assertEqual(cli.main(), 0, output.getvalue())
            payload = json.loads(output.getvalue())
            self.assertEqual(payload["threshold_source"], "model-calibration")
            self.assertEqual(payload["high_confidence"], 0.71)

    def test_legacy_model_binding_requires_the_verified_space_and_inventory(self) -> None:
        from types import SimpleNamespace

        from sentriface.embedding_space import EmbeddingSpace
        from sentriface.storage.sqlite_store import SQLiteIdentityStore

        space = EmbeddingSpace("scrfd-arcface-cpu-v1", 512, "a" * 64, "b" * 64, 640, 640, 112, 0.55)
        with tempfile.TemporaryDirectory() as temporary:
            data = Path(temporary)
            key = load_or_create_master_key(data)
            store = SQLiteIdentityStore(data / "sentriface.db", database_key=key)
            store.initialize()
            person = store.create_person("Legacy fixture")
            store.add_embedding(person.person_id, (1.0,) + (0.0,) * 511, 1.0)
            inventory = store.embedding_inventory_fingerprint()
            arguments = ["sentriface", "--data-dir", str(data), "--runtime", "onnx", "--json",
                         "bind-library-model", "--verified-inventory", inventory,
                         "--evidence-reference", "test:original", "--verified-space-id"]
            with (patch.object(cli, "require_os_network_policy"),
                  patch.object(cli, "build_onnx_recognition_runtime_from_config",
                               return_value=SimpleNamespace(embedding_space=space)),
                  redirect_stdout(io.StringIO())):
                with patch("sys.argv", arguments + ["0" * 64]):
                    self.assertEqual(cli.main(), 1)
                self.assertIsNone(store.library_embedding_space())
                with patch("sys.argv", arguments + [space.fingerprint]):
                    self.assertEqual(cli.main(), 0)
            self.assertEqual(store.library_embedding_space(), space)
            self.assertFalse((data / "models" / ".model-authority" / "active.json").exists())

    def test_invalid_confidence_override_is_user_facing_error(self) -> None:
        output = io.StringIO()

        with patch(
            "sys.argv",
            [
                "sentriface",
                "--high-confidence",
                "0.4",
                "--medium-confidence",
                "0.8",
                "profile",
            ],
        ):
            with redirect_stdout(output):
                code = cli.main()

        self.assertEqual(code, 1)
        self.assertIn("Medium confidence must be less than or equal to high confidence", output.getvalue())

    def test_missing_onnx_model_is_user_facing_error(self) -> None:
        output = io.StringIO()

        with patch(
            "sys.argv",
            [
                "sentriface",
                "--runtime",
                "onnx",
                "init-db",
            ],
        ), patch("sentriface.cli.require_os_network_policy"):
            with redirect_stdout(output):
                code = cli.main()

        self.assertEqual(code, 1)
        self.assertIn("error=An active server-owned model bundle is required", output.getvalue())

    def test_metrics_are_emitted_with_json(self) -> None:
        output = io.StringIO()

        with patch("sys.argv", ["sentriface", "--json", "--metrics", "--profile", "low", "init-db"]):
            with redirect_stdout(output):
                code = cli.main()

        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertIn("metrics", payload)
        self.assertIn("timings_ms", payload["metrics"])
        self.assertIn("counts", payload["metrics"])

    def test_benchmark_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / "face.jpg"
            canvas = np.full((120, 120, 3), 128, dtype=np.uint8)
            cv2.imwrite(str(image), canvas)
            output = io.StringIO()

            with patch(
                "sys.argv",
                [
                    "sentriface",
                    "--json",
                    "--metrics",
                    "--profile",
                    "low",
                    "--data-dir",
                    str(Path(temp) / "data"),
                    "benchmark",
                    str(image),
                    "--repeat",
                    "2",
                ],
            ):
                with redirect_stdout(output):
                    code = cli.main()

        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["benchmark"]["images"], 1)
        self.assertEqual(payload["benchmark"]["repeat"], 2)
        self.assertEqual(payload["benchmark"]["runs"], 2)
        self.assertIn("total_benchmark_ms", payload["metrics"]["timings_ms"])
        self.assertEqual(payload["metrics"]["counts"]["benchmark_runs"], 2)

    def test_recognize_batch_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            images = temp_path / "images"
            images.mkdir()
            canvas = np.full((120, 120, 3), 128, dtype=np.uint8)
            cv2.imwrite(str(images / "a.jpg"), canvas)
            cv2.imwrite(str(images / "b.jpg"), canvas)
            output = io.StringIO()

            with patch(
                "sys.argv",
                [
                    "sentriface",
                    "--json",
                    "--profile",
                    "low",
                    "--data-dir",
                    str(temp_path / "data"),
                    "recognize-batch",
                    str(images),
                ],
            ):
                with redirect_stdout(output):
                    code = cli.main()

        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(len(payload["batch"]), 2)
        self.assertEqual(payload["batch"][0]["faces"][0]["decision"], "unknown")

    def test_compare_threads_requires_onnx_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / "face.jpg"
            canvas = np.full((120, 120, 3), 128, dtype=np.uint8)
            cv2.imwrite(str(image), canvas)
            output = io.StringIO()

            with patch(
                "sys.argv",
                [
                    "sentriface",
                    "--runtime",
                    "dev",
                    "benchmark",
                    str(image),
                    "--compare-threads",
                    "1,2",
                ],
            ):
                with redirect_stdout(output):
                    code = cli.main()

        self.assertEqual(code, 1)
        self.assertIn("--compare-threads requires --runtime onnx", output.getvalue())

    def test_restore_person_cli_refuses_expired_profile(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            data_dir = Path(temp)
            config = replace(
                config_for_hardware(assess_hardware(), data_dir=data_dir),
                storage_key=load_or_create_master_key(data_dir),
            )
            engine = build_dev_engine(data_dir, config)
            engine.initialize()
            person = engine.store.create_person("Expired CLI profile")
            with patch("sentriface.storage.sqlite_store.utc_now", return_value="2000-01-01T00:00:00+00:00"):
                engine.store.soft_delete_person(person.person_id, "expire-cli")
            output = io.StringIO()
            with patch("sys.argv", [
                "sentriface", "--json", "--data-dir", str(data_dir), "restore-person", person.person_id,
            ]), redirect_stdout(output):
                self.assertEqual(cli.main(), 1)
            self.assertIn("Non-recoverable", json.loads(output.getvalue())["error"])
            self.assertEqual(engine.store.get_person(person.person_id, include_archived=True).lifecycle_status, "DELETED")

    def test_face_delete_cli_creates_backup_and_supports_restore(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data_dir = root / "data"
            image = root / "face.jpg"
            canvas = np.full((120, 120, 3), 128, dtype=np.uint8)
            cv2.imwrite(str(image), canvas)
            config = replace(
                config_for_hardware(assess_hardware(), data_dir=data_dir),
                storage_key=load_or_create_master_key(data_dir),
            )
            engine = build_dev_engine(data_dir, config)
            engine.initialize()
            review, pending = engine.prepare_photo_review(image)
            self.assertIsNotNone(review)
            self.assertEqual(len(pending), 1)
            engine.store.set_photo_review_face_decision(
                review.review_id, "face-1", "ACCEPT_NEW_PERSON",
                new_person_name="CLI Person",
            )
            finalized = engine.store.complete_photo_review(review.review_id, str(uuid.uuid4()))
            person_id = finalized["created_person_ids"][0]
            embedding_id = engine.list_person_embeddings(person_id)[0].embedding_id

            delete_output = io.StringIO()
            with patch(
                "sys.argv",
                [
                    "sentriface",
                    "--json",
                    "--profile",
                    "low",
                    "--data-dir",
                    str(data_dir),
                    "delete-embedding",
                    embedding_id,
                ],
            ):
                with redirect_stdout(delete_output):
                    self.assertEqual(cli.main(), 0)
            deleted = json.loads(delete_output.getvalue())
            self.assertTrue(deleted["backup_id"].startswith("backup_"))
            self.assertTrue((data_dir / "backups" / deleted["backup_id"]).is_dir())

            list_output = io.StringIO()
            with patch(
                "sys.argv",
                [
                    "sentriface",
                    "--json",
                    "--profile",
                    "low",
                    "--data-dir",
                    str(data_dir),
                    "deleted-faces",
                ],
            ):
                with redirect_stdout(list_output):
                    self.assertEqual(cli.main(), 0)
            self.assertEqual(
                json.loads(list_output.getvalue())["deleted_faces"][0]["embedding_id"],
                embedding_id,
            )

            restore_output = io.StringIO()
            with patch(
                "sys.argv",
                [
                    "sentriface",
                    "--json",
                    "--profile",
                    "low",
                    "--data-dir",
                    str(data_dir),
                    "restore-embedding",
                    embedding_id,
                ],
            ):
                with redirect_stdout(restore_output):
                    self.assertEqual(cli.main(), 0)
            self.assertTrue(json.loads(restore_output.getvalue())["restored"])


if __name__ == "__main__":
    unittest.main()
