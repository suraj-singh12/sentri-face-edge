from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sentriface.config import RuntimeConfig
from sentriface.engine import RecognitionRuntimeSnapshot
from sentriface.model_activation import (
    ModelActivationRefused,
    ModelActivationService,
    PreparedRecognitionRuntime,
    require_synthetic_root,
    resolve_startup_model_bundle,
)
from sentriface.model_bundle import ModelBundleAuthority
from sentriface.errors import ModelSetupError


RUNTIME_FACTS = {
    "runtime": "onnxruntime-cpu",
    "provider": "CPUExecutionProvider",
    "detector_input": [1, 3, 640, 640],
    "detector_outputs": 9,
    "recognizer_input": [1, 3, 112, 112],
    "embedding_dimension": 512,
    "calibration_valid": True,
    "usage_valid": True,
    "compatible": True,
}
ACTOR = {"user_id": "admin-id", "username": "admin"}


class _Engine:
    def __init__(self, config: RuntimeConfig) -> None:
        self.config = config
        self.detector = object()
        self.embedder = object()
        self.quality = object()
        self.model_usage = {"usage_basis": "development"}
        self.authority_marker = object()

    def replace_recognition_runtime(self, *, config, detector, embedder, model_usage):
        snapshot = RecognitionRuntimeSnapshot(
            self.config, self.detector, self.embedder, self.quality, self.model_usage,
        )
        self.config = config
        self.detector = detector
        self.embedder = embedder
        self.model_usage = model_usage
        return snapshot

    def restore_recognition_runtime(self, snapshot: RecognitionRuntimeSnapshot) -> None:
        self.config = snapshot.config
        self.detector = snapshot.detector
        self.embedder = snapshot.embedder
        self.quality = snapshot.quality
        self.model_usage = snapshot.model_usage


class ModelActivationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.clock = [datetime(2026, 8, 16, tzinfo=timezone.utc)]
        self.authority = ModelBundleAuthority(self.root / "models", now=lambda: self.clock[0])
        self.engine = _Engine(RuntimeConfig(data_dir=self.root))
        self.fail_at: str | None = None
        self.service = ModelActivationService(
            self.authority,
            self.engine,  # type: ignore[arg-type]
            self._runtime,
            token_secret=b"0123456789abcdef0123456789abcdef",
            now=lambda: self.clock[0],
            failure_injector=self._inject,
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_edge_commitment_survives_restart_and_refuses_stale_plans(self):
        from sentriface import recognition_policy as policy
        from sentriface.storage.sqlite_store import SQLiteIdentityStore

        store = SQLiteIdentityStore(self.root / "library.db", database_key=bytes(range(32)))
        store.initialize()
        self.engine.store = store
        store.commit_recognition_policy(None, policy.SETUP)
        first = self._bundle(b"first")
        second = self._bundle(b"second")
        plan = self.service.prepare_model_activation(first.bundle_id)
        competing = self.service.prepare_model_activation(second.bundle_id)
        self.fail_at = "before_receipt"
        with self.assertRaises(ModelActivationRefused):
            self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        self.assertEqual(store.recognition_policy(), policy.SETUP)
        self.fail_at = None
        self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        binding = SQLiteIdentityStore(store.db_path, database_key=store.database_key).recognition_policy()
        self.assertTrue(policy.protected(binding))
        with self.assertRaises(ModelActivationRefused):
            self.service.execute(competing["token"], str(uuid.uuid4()), actor=ACTOR)
        with self.assertRaises(ModelActivationRefused):
            self.service.prepare_model_activation(second.bundle_id)
        with self.assertRaises(ModelActivationRefused):
            self.service.prepare_rollback()
        with self.assertRaises(ModelSetupError):
            store.commit_recognition_policy(policy.SETUP, policy.FLEX)
        with self.assertRaises(ModelSetupError):
            policy.require_match(binding, first.components, self.engine.model_usage,
                                 replace(self.engine.config, min_quality_score=0.2))
        self.assertEqual(binding, store.recognition_policy())

    def test_edge_interruption_before_commit_allows_retry_and_repair_receipt_reconciles(self):
        from unittest.mock import patch

        from sentriface import recognition_policy as policy
        from sentriface.storage.sqlite_store import SQLiteIdentityStore

        store = SQLiteIdentityStore(self.root / "library.db", database_key=bytes(range(32)))
        store.initialize()
        self.engine.store = store
        store.commit_recognition_policy(None, policy.SETUP)
        first = self._bundle(b"same")
        plan = self.service.prepare_model_activation(first.bundle_id)

        class Interrupted(BaseException):
            pass

        with patch.object(store, "commit_recognition_policy", side_effect=Interrupted):
            with self.assertRaises(Interrupted):
                self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        self.assertEqual(store.recognition_policy(), policy.SETUP)
        self.assertIsNone(resolve_startup_model_bundle(
            self.authority, reconcile_interrupted=True, setup_pending=True, adopt_legacy=False,
        ))
        self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        binding = store.recognition_policy()
        self.assertTrue(policy.protected(binding))

        # A still-readable pointer may remain after the running app has paused recognition.
        repaired = self._bundle(b"same", repair_policy=binding, config=self.engine.config)
        retry = self.service.prepare_model_activation(repaired.bundle_id)
        operation = str(uuid.uuid4())
        with patch.object(self.service, "_write_receipt", side_effect=OSError("fixture")):
            with self.assertRaisesRegex(ModelActivationRefused, "requires restarting"):
                self.service.execute(retry["token"], operation, actor=ACTOR)
        self.assertEqual(resolve_startup_model_bundle(
            self.authority, reconcile_interrupted=True, adopt_legacy=False,
        ), repaired)
        self.assertIsNone(self.service._read_receipt(operation)["previous_bundle_id"])
        self.assertEqual(store.recognition_policy(), binding)

    def test_prepare_does_not_activate_and_execute_is_atomic_and_idempotent(self) -> None:
        bundle = self._bundle(b"one")
        stable_engine = self.engine
        stable_authority = self.engine.authority_marker
        prepared = self.service.prepare_model_activation(bundle.bundle_id)
        self.assertIsNone(self.service.active_state())
        self.assertEqual(prepared["runtime_facts"], RUNTIME_FACTS)
        self.assertNotIn(str(self.root), json.dumps(prepared))

        operation = str(uuid.uuid4())
        result = self.service.execute(prepared["token"], operation, actor=ACTOR)
        self.assertTrue(result["committed"])
        self.assertIs(self.engine, stable_engine)
        self.assertIs(self.engine.authority_marker, stable_authority)
        self.assertEqual(self.service.active_state().active_bundle_id, bundle.bundle_id)
        receipt_text = next(self.service.receipts_dir.glob("*.json")).read_text(encoding="utf-8")
        self.assertNotIn(str(self.root), receipt_text)
        self.assertNotIn(str(prepared["token"]), receipt_text)
        retry = self.service.execute(prepared["token"], operation, actor=ACTOR)
        self.assertTrue(retry["idempotent"])
        other = self._bundle(b"other")
        other_plan = self.service.prepare_model_activation(other.bundle_id)
        with self.assertRaisesRegex(ModelActivationRefused, "conflicting intent"):
            self.service.execute(other_plan["token"], operation, actor=ACTOR)

    def test_restart_reconciles_published_intent_and_preserves_receipt(self) -> None:
        bundle = self._bundle(b"checkpoint")
        plan = self.service.prepare_model_activation(bundle.bundle_id)
        operation = str(uuid.uuid4())

        class Interrupted(BaseException):
            pass

        def stop_after_publish(checkpoint):
            if checkpoint == "after_publish":
                raise Interrupted()

        self.service._failure_injector = stop_after_publish
        with self.assertRaises(Interrupted):
            self.service.execute(plan["token"], operation, actor=ACTOR)
        self.assertTrue(self.service.intent_path.exists())
        self.assertFalse((self.service.receipts_dir / f"{operation}.json").exists())
        with self.assertRaisesRegex(ModelSetupError, "requires restarting"):
            resolve_startup_model_bundle(self.authority)
        self.assertEqual(resolve_startup_model_bundle(self.authority, reconcile_interrupted=True), bundle)
        self.assertFalse(self.service.intent_path.exists())
        self.assertEqual(resolve_startup_model_bundle(self.authority, reconcile_interrupted=True), bundle)
        self.assertEqual(self.service._read_receipt(operation)["status"], "COMMITTED")

    def test_interruption_before_pointer_does_not_activate_candidate(self) -> None:
        from unittest.mock import patch

        bundle = self._bundle(b"unpublished")
        plan = self.service.prepare_model_activation(bundle.bundle_id)

        class Interrupted(BaseException):
            pass

        with patch.object(self.service, "_write_active_state", side_effect=Interrupted):
            with self.assertRaises(Interrupted):
                self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        self.assertTrue(self.service.intent_path.exists())
        self.assertIsNone(resolve_startup_model_bundle(self.authority, reconcile_interrupted=True))
        self.assertFalse(self.service.intent_path.exists())
        self.assertFalse(self.service.receipts_dir.exists())

    def test_receipt_write_failure_keeps_verified_pointer_and_recovery_intent(self) -> None:
        from unittest.mock import patch

        bundle = self._bundle(b"receipt")
        plan = self.service.prepare_model_activation(bundle.bundle_id)
        operation = str(uuid.uuid4())
        with patch.object(self.service, "_write_receipt", side_effect=OSError("fixture")):
            with self.assertRaisesRegex(ModelActivationRefused, "requires restarting"):
                self.service.execute(plan["token"], operation, actor=ACTOR)
        self.assertEqual(self.service.active_state().active_bundle_id, bundle.bundle_id)
        self.assertTrue(self.service.intent_path.exists())
        self.assertEqual(resolve_startup_model_bundle(self.authority, reconcile_interrupted=True), bundle)
        self.assertEqual(self.service._read_receipt(operation)["status"], "COMMITTED")

    def test_damaged_previous_does_not_block_startup_or_enable_rollback(self) -> None:
        first, second = (self._bundle(name) for name in (b"first", b"second"))
        for bundle in (first, second):
            plan = self.service.prepare_model_activation(bundle.bundle_id)
            self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        path = first.directory / "calibration.json"
        path.chmod(0o600)
        content = path.read_bytes()
        path.write_bytes(b" " + content[1:])
        self.assertEqual(resolve_startup_model_bundle(self.authority), second)
        self.assertEqual(self.service.rollback_status(self.service.active_state()), {
            "previous_bundle_retained": False, "rollback_available": False,
        })
        with self.assertRaisesRegex(ModelSetupError, "verification"):
            self.service.prepare_rollback()
        self.assertEqual(self.service.active_state().previous_bundle_id, first.bundle_id)
        with self.assertRaisesRegex(ModelSetupError, "separate data directory"):
            require_synthetic_root(self.authority)

    def test_library_guard_checks_preparation_and_execution(self) -> None:
        from sentriface.embedding_space import EmbeddingSpace
        from sentriface.storage.sqlite_store import SQLiteIdentityStore

        first, second = (self._bundle(name) for name in (b"first", b"second"))
        plan = self.service.prepare_model_activation(first.bundle_id)
        self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)

        def runtime(bundle, config):
            space = EmbeddingSpace("scrfd-arcface-cpu-v1", 512, bundle.components["detector"]["sha256"],
                                   bundle.components["recognizer"]["sha256"], 640, 640, 112, 0.55)
            return replace(self._runtime(bundle, config), embedding_space=space)

        self.engine.enforce_space = True
        self.engine.store = SQLiteIdentityStore(self.root / "sentriface.db")
        self.engine.store.initialize()
        self.service.runtime_factory = runtime
        self.engine.store.require_library_space(runtime(first, self.engine.config).embedding_space, bind=True)
        replacement = self.service.prepare_model_activation(second.bundle_id)
        person = self.engine.store.create_person("Original fixture")
        self.engine.store.add_embedding(person.person_id, (1.0,) + (0.0,) * 511, 1.0)
        with self.assertRaisesRegex(ModelActivationRefused, "saved or staged"):
            self.service.prepare_model_activation(second.bundle_id)
        with self.assertRaisesRegex(ModelActivationRefused, "saved or staged"):
            self.service.execute(replacement["token"], str(uuid.uuid4()), actor=ACTOR)
        self.assertEqual(self.service.active_state().active_bundle_id, first.bundle_id)

    def test_stale_expired_and_conflicting_preparations_are_refused(self) -> None:
        first = self._bundle(b"one")
        second = self._bundle(b"two")
        stale = self.service.prepare_model_activation(second.bundle_id)
        current = self.service.prepare_model_activation(first.bundle_id)
        self.service.execute(current["token"], str(uuid.uuid4()), actor=ACTOR)
        with self.assertRaisesRegex(ModelActivationRefused, "stale"):
            self.service.execute(stale["token"], str(uuid.uuid4()), actor=ACTOR)

        expiring = self.service.prepare_model_activation(second.bundle_id)
        self.clock[0] += timedelta(minutes=11)
        with self.assertRaisesRegex(ModelActivationRefused, "expired"):
            self.service.execute(expiring["token"], str(uuid.uuid4()), actor=ACTOR)

    def test_explicit_rollback_retains_known_good_bundle(self) -> None:
        first = self._bundle(b"one")
        second = self._bundle(b"two")
        first_plan = self.service.prepare_model_activation(first.bundle_id)
        self.service.execute(first_plan["token"], str(uuid.uuid4()), actor=ACTOR)
        second_plan = self.service.prepare_model_activation(second.bundle_id)
        self.service.execute(second_plan["token"], str(uuid.uuid4()), actor=ACTOR)
        rollback = self.service.prepare_rollback()
        result = self.service.execute(rollback["token"], str(uuid.uuid4()), actor=ACTOR)
        self.assertEqual(result["action"], "ROLLBACK")
        self.assertEqual(self.service.active_state().active_bundle_id, first.bundle_id)

    def test_reselecting_active_legacy_default_preserves_previous_bundle(self) -> None:
        first = self._bundle(b"one")
        legacy = {
            "schema_version": 1,
            "recognizer_sha256": hashlib.sha256(b"recognizer-two").hexdigest(),
            "calibration_method": "insightface-provider-baseline",
            "calibration_status": "accepted-provider-baseline",
            "calibration_profile": "buffalo-s-research",
            "provider": "InsightFace",
            "note": "Operationally accepted baseline for this known InsightFace research model. "
                    "These similarity tiers are not probabilities and make no target false-match-rate claim.",
            "thresholds": {"possible": 0.40, "likely": 0.50, "strong": 0.60},
        }
        original = (json.dumps(legacy, indent=2, sort_keys=True) + "\n").encode()
        active = self._bundle(b"two", calibration=original)
        for bundle in (first, active):
            plan = self.service.prepare_model_activation(bundle.bundle_id)
            self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        state = self.service.active_state()
        active_identity = (active.bundle_id, active.fingerprint)
        with self.assertRaisesRegex(ModelSetupError, "already active"):
            self._bundle(b"two", active_identity=active_identity)
        self.assertEqual(self.service.active_state(), state)
        self.assertEqual(state.previous_bundle_id, first.bundle_id)
        self.assertEqual((active.directory / "calibration.json").read_bytes(), original)
        self.assertEqual(len(self.authority.list_bundles()), 2)
        changed = self._bundle(b"two", active_identity=active_identity, organization="Another organization")
        self.assertNotEqual(changed.bundle_id, active.bundle_id)
        legacy["note"] = "Operator-supplied metadata"
        explicit = self._bundle(b"two", calibration=json.dumps(legacy).encode(), active_identity=active_identity)
        self.assertNotEqual(explicit.bundle_id, active.bundle_id)
        plan = self.service.prepare_rollback()
        self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)
        self.assertEqual(self.service.active_state().active_bundle_id, first.bundle_id)

    def test_failure_after_publication_restores_runtime_and_active_state(self) -> None:
        first = self._bundle(b"one")
        plan = self.service.prepare_model_activation(first.bundle_id)
        detector_before = self.engine.detector
        self.fail_at = "after_runtime_swap"
        operation = str(uuid.uuid4())
        with self.assertRaisesRegex(ModelActivationRefused, "previous runtime remains active"):
            self.service.execute(plan["token"], operation, actor=ACTOR)
        self.assertIsNone(self.service.active_state())
        self.assertIs(self.engine.detector, detector_before)
        retry = self.service.execute(plan["token"], operation, actor=ACTOR)
        self.assertFalse(retry["committed"])
        self.assertTrue(retry["idempotent"])

    def test_corrupted_bundle_and_actor_spoof_are_refused(self) -> None:
        bundle = self._bundle(b"one")
        plan = self.service.prepare_model_activation(bundle.bundle_id)
        with self.assertRaisesRegex(ModelActivationRefused, "actor"):
            self.service.execute(plan["token"], str(uuid.uuid4()), actor={"actor": "spoof"})
        component = bundle.directory / "detector.onnx"
        component.chmod(0o644)
        component.write_bytes(b"tampered")
        with self.assertRaises(Exception):
            self.service.execute(plan["token"], str(uuid.uuid4()), actor=ACTOR)

    def test_execution_requires_the_exact_server_preparation_token(self) -> None:
        bundle = self._bundle(b"one")
        plan = self.service.prepare_model_activation(bundle.bundle_id)
        with self.assertRaisesRegex(ModelActivationRefused, "signature|malformed"):
            self.service.execute(
                str(plan["token"]) + "changed",
                str(uuid.uuid4()),
                actor=ACTOR,
            )
        self.assertIsNone(self.service.active_state())

    def _runtime(self, bundle, base_config):
        usage = json.loads((bundle.directory / "model-usage.json").read_text(encoding="utf-8"))
        return PreparedRecognitionRuntime(
            config=replace(
                base_config,
                detector_model=bundle.directory / "detector.onnx",
                recognizer_model=bundle.directory / "recognizer.onnx",
            ),
            detector=object(),
            embedder=object(),
            usage=usage,
            facts=dict(RUNTIME_FACTS),
        )

    def _inject(self, checkpoint: str) -> None:
        if checkpoint == self.fail_at:
            raise RuntimeError("injected activation failure")

    def _bundle(self, payload: bytes, *, calibration=None, **options):
        detector = self._upload("detector", "detector.onnx", b"detector-" + payload)
        recognizer = self._upload("recognizer", "recognizer.onnx", b"recognizer-" + payload)
        calibration_id = self._upload("calibration", "thresholds.json", calibration).upload_id if calibration else None
        return self.authority.create_bundle(
            detector_upload_id=detector.upload_id,
            recognizer_upload_id=recognizer.upload_id,
            calibration_upload_id=calibration_id,
            calibration_profile="buffalo-s-research",
            usage_basis="noncommercial-research",
            authorized_by="Owner",
            **options,
        )

    def _upload(self, kind: str, filename: str, data: bytes):
        target = self.authority.begin_upload(kind, filename)
        target.path.write_bytes(data)
        return self.authority.complete_upload(
            target, sha256=hashlib.sha256(data).hexdigest(), size=len(data),
        )


if __name__ == "__main__":
    unittest.main()
