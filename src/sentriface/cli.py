from __future__ import annotations
import argparse
import getpass
import json
import uuid
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from typing import Any

from sentriface.auth import AuthError, AuthService
from sentriface.components.dev_components import HashFaceEmbedder, WholeImageFaceDetector
from sentriface.components.hnsw_index import HnswFaceIndex
from sentriface.components.linear_index import LinearFaceIndex
from sentriface.components.onnx_components import (
    OnnxArcFaceEmbedder,
    OnnxScrfdDetector,
    validate_onnx_runtime_pair,
)
from sentriface.components.yunet_auraface import AuraFaceEmbedder, YuNetDetector
from sentriface.backup_service import BackupService
from sentriface.config import HardwareProfile, RuntimeConfig, config_for_hardware
from sentriface.engine import DomainWorkflowUnavailableError, IMAGE_EXTENSIONS, FaceEngine
from sentriface.errors import ModelSetupError, SentriFaceError
from sentriface.model_setup import load_similarity_calibration, require_model_usage_declaration
from sentriface.embedding_space import EmbeddingSpace
from sentriface.model_activation import PreparedRecognitionRuntime, require_synthetic_root, resolve_startup_model_bundle
from sentriface.model_bundle import ModelBundle, ModelBundleAuthority
from sentriface.hardware import assess_hardware
from sentriface.models import PersonMatch
from sentriface.paths import default_data_dir
from sentriface.phase2_models import (
    AURAFACE_SHA256, DETECTOR_CONFIDENCE, DETECTOR_MAX_EDGE, EVALUATION_METHOD,
    PIPELINE as PHASE2_PIPELINE, RECOGNIZER_CROP_SIZE, YUNET_SHA256,
)
from sentriface.offline_guard import install_offline_guard, require_local_path
from sentriface.os_network_policy import OsNetworkPolicyError, require_os_network_policy
from sentriface.storage.sqlite_store import SQLiteIdentityStore
from sentriface.runtime_hardening import InstanceLock, RuntimeReadinessError
from sentriface.secure_storage import StorageSecurityError, load_or_create_master_key, protect_existing_managed_data


def build_dev_engine(
    data_dir: Path, config: RuntimeConfig | None = None, *, recovery_only: bool = False,
) -> FaceEngine:
    config = config or config_for_hardware(assess_hardware(), data_dir=data_dir)
    return FaceEngine(
        config=config,
        detector=WholeImageFaceDetector(config.storage_key),
        embedder=HashFaceEmbedder(config.embedding_dim, config.storage_key),
        index=_face_index(config),
        store=_identity_store(config),
        embedding_space=None if recovery_only else EmbeddingSpace("sentriface-hash-v1", config.embedding_dim),
        enforce_space=True,
    )


def build_onnx_engine(config: RuntimeConfig) -> FaceEngine:
    runtime = build_onnx_recognition_runtime_from_config(config)
    engine = FaceEngine(
        config=runtime.config,
        detector=runtime.detector,
        embedder=runtime.embedder,
        index=_face_index(runtime.config),
        store=_identity_store(runtime.config),
        embedding_space=runtime.embedding_space,
        enforce_space=True,
    )
    engine.model_usage = runtime.usage
    return engine


def build_onnx_recognition_runtime(
    bundle: ModelBundle,
    base_config: RuntimeConfig,
) -> PreparedRecognitionRuntime:
    config = replace(
        base_config,
        detector_model=bundle.directory / "detector.onnx",
        recognizer_model=bundle.directory / "recognizer.onnx",
    )
    return build_onnx_recognition_runtime_from_config(config)


def build_onnx_recognition_runtime_from_config(
    config: RuntimeConfig,
) -> PreparedRecognitionRuntime:
    for model_path in (config.detector_model, config.recognizer_model):
        if not model_path.exists():
            raise ModelSetupError(f"Model file not found: {model_path}")
    declaration = require_model_usage_declaration(config.detector_model, config.recognizer_model)
    detector_hash = declaration["models"]["detector.onnx"]["sha256"].strip().lower()
    recognizer_hash = declaration["models"]["recognizer.onnx"]["sha256"].strip().lower()
    if detector_hash == YUNET_SHA256:
        if recognizer_hash != AURAFACE_SHA256 or config.embedding_dim != 512:
            raise ModelSetupError("This YuNet detector requires the pinned AuraFace v1 recognizer")
        space = _phase2_space()
        config = _apply_similarity_calibration(config, space)
        detector = YuNetDetector(config.detector_model, storage_key=config.storage_key)
        embedder = AuraFaceEmbedder(
            config.recognizer_model, config.onnx_intra_threads, storage_key=config.storage_key,
        )
        # Probe the real arithmetic at preparation and startup before opening recognition.
        import numpy as np

        detector.detect_image(np.zeros((320, 480, 3), dtype=np.uint8))
        embedder.encode_aligned(np.zeros((RECOGNIZER_CROP_SIZE, RECOGNIZER_CROP_SIZE, 3), dtype=np.uint8))
        facts = {
            "runtime": "opencv-dnn-and-onnxruntime-cpu",
            "provider": "CPUExecutionProvider",
            "detector_input": [1, 3, "dynamic", "dynamic"],
            "detector_outputs": 12,
            "recognizer_input": [1, 3, RECOGNIZER_CROP_SIZE, RECOGNIZER_CROP_SIZE],
            "embedding_dimension": space.dimension,
            "calibration_valid": True,
            "usage_valid": True,
            "compatible": True,
        }
    else:
        config = _apply_similarity_calibration(config)
        detector = OnnxScrfdDetector(
            model_path=config.detector_model,
            max_image_edge=config.max_image_edge,
            input_size=config.detector_input_size,
            intra_op_threads=config.onnx_intra_threads,
            storage_key=config.storage_key,
        )
        embedder = OnnxArcFaceEmbedder(
            model_path=config.recognizer_model,
            intra_op_threads=config.onnx_intra_threads,
            storage_key=config.storage_key,
        )
        facts = validate_onnx_runtime_pair(
            detector, embedder, expected_embedding_dimension=config.embedding_dim,
        )
        space = EmbeddingSpace(
            "scrfd-arcface-cpu-v1", config.embedding_dim, detector_hash, recognizer_hash,
            *detector.input_size, embedder.output_size, detector.confidence_threshold,
        )
    return PreparedRecognitionRuntime(config, detector, embedder, declaration, facts, space)


def _phase2_space() -> EmbeddingSpace:
    return EmbeddingSpace(
        PHASE2_PIPELINE, 512, YUNET_SHA256, AURAFACE_SHA256, DETECTOR_MAX_EDGE,
        DETECTOR_MAX_EDGE, RECOGNIZER_CROP_SIZE, DETECTOR_CONFIDENCE,
    )


def _apply_similarity_calibration(
    config: RuntimeConfig, space: EmbeddingSpace | None = None, *, for_profile: bool = False,
) -> RuntimeConfig:
    payload = load_similarity_calibration(
        config.recognizer_model.parent / "calibration.json",
        config.recognizer_model,
        space.recognizer_sha256 if space else None,
    )
    if for_profile and payload.get("calibration_method") == EVALUATION_METHOD:
        declaration = require_model_usage_declaration(config.detector_model, config.recognizer_model)
        if (
            declaration["models"]["detector.onnx"]["sha256"].strip().lower() == YUNET_SHA256
            and payload["recognizer_sha256"].strip().lower() == AURAFACE_SHA256
            and config.embedding_dim == 512
        ):
            space = _phase2_space()
    version = None
    if space:
        version = payload.get("calibration_version")
        if (
            payload.get("pipeline") != space.pipeline
            or payload.get("detector_sha256") != space.detector_sha256
            or payload.get("embedding_space_id") != space.fingerprint
            or type(payload.get("schema_version")) is not int or payload["schema_version"] != 1
            or payload.get("calibration_method") != EVALUATION_METHOD
            or payload.get("calibration_status") != "evaluation-only"
            or not isinstance(version, str) or not version or len(version) > 60
            or not version.isascii() or not version.isprintable()
        ):
            raise ModelSetupError("Evaluation calibration must bind to this exact YuNet/AuraFace pipeline")
    elif payload.get("calibration_method") == EVALUATION_METHOD:
        raise ModelSetupError("YuNet/AuraFace evaluation calibration requires its exact model pair")
    thresholds = payload["thresholds"]
    return replace(
        config,
        high_confidence=thresholds["strong"],
        medium_confidence=thresholds["likely"],
        possible_confidence=thresholds["possible"],
        phase2_calibration_version=version,
    )


def _face_index(config: RuntimeConfig):
    if config.index_backend == "hnswlib":
        try:
            from sentriface.components.hnsw_index import _hnswlib
            _hnswlib()
        except RuntimeError:
            return LinearFaceIndex()
        return HnswFaceIndex(config.embedding_dim)
    return LinearFaceIndex()
def _identity_store(config: RuntimeConfig) -> SQLiteIdentityStore:
    return SQLiteIdentityStore(
        config.db_path,
        config.embedding_dim,
        backup_dir=config.backup_dir,
        backup_retention_limit=config.backup_retention_limit,
        database_key=config.storage_key,
    )


def _pre_deletion_backup(
    config: RuntimeConfig,
    reason: str,
    operation_id: str,
):
    return BackupService(
        config.db_path,
        config.backup_dir,
        retention_limit=config.backup_retention_limit,
        database_key=config.storage_key,
    ).create_backup(reason=reason, operation_id=operation_id, rotate=False)


_RECOGNITION_COMMANDS = {
    "recognize", "recognize-batch", "benchmark", "queue-add",
    "init-scan", "init-groups",
}


_CLI_CAPABILITIES = {
    "backup-db": "backups",
    "profile": "technical",
    "inspect-library-model": "administer",
    "bind-library-model": "administer",
    "recognize": "recognize",
    "recognize-batch": "recognize",
    "enroll": "add",
    "queue-add": "add",
    "pending": "add",
    "confirm-new": "add",
    "confirm-existing": "add",
    "reject-pending": "add",
    "init-scan": "add",
    "init-groups": "add",
    "init-confirm": "add",
    "init-confirm-existing": "add",
    "init-reject": "add",
    "init-reset": "add",
    "persons": "view",
    "person": "view",
    "rename-person": "add",
    "delete-person": "destroy",
    "restore-person": "destroy",
    "delete-embedding": "destroy",
    "deleted-faces": "destroy",
    "restore-embedding": "destroy",
    "purge-embedding": "destroy",
    "move-embedding": "destroy",
    "merge-persons": "destroy",
    "benchmark": "technical",
}


def _authorize_cli(auth: AuthService, command: str, username: str | None) -> None:
    if command == "init-db" and auth.setup_required():
        return
    if auth.setup_required():
        raise AuthError(
            "Complete first-run administrator signup in the SentriFace UI",
            "setup_required",
            428,
        )
    if not username:
        raise AuthError(
            "This command requires --username; the password is requested securely",
            "authentication_required",
            401,
        )
    password = getpass.getpass("SentriFace password: ")
    user, token = auth.login(username, password)
    try:
        if user.must_change_password:
            raise AuthError(
                "An administrator set this password. Sign in to the SentriFace window and choose your own first",
                "password_change_required",
                403,
            )
        capability = "technical" if command == "init-db" else _CLI_CAPABILITIES[command]
        if not user.has(capability):
            raise AuthError(
                f"Account '{user.username}' is not permitted to run {command}",
                "permission_denied",
                403,
            )
    finally:
        auth.logout(token)

def main() -> int:
    parser = argparse.ArgumentParser(description="SentriFace Edge")
    parser.add_argument("--data-dir", type=Path, default=default_data_dir())
    parser.add_argument(
        "--profile",
        choices=("auto", "low", "medium", "high"),
        default="auto",
        help="Runtime profile. Use auto on real machines.",
    )
    parser.add_argument(
        "--runtime",
        choices=("dev", "onnx"),
        default="dev",
        help="Use dev placeholders or real ONNX CPU components.",
    )
    parser.add_argument("--onnx-threads", type=int, help="Override ONNX Runtime intra-op threads")
    parser.add_argument("--max-image-edge", type=int, help="Override image downscale edge before detection")
    parser.add_argument("--high-confidence", type=float, help="Similarity needed for a strong match")
    parser.add_argument("--medium-confidence", type=float, help="Similarity needed for an ambiguous match")
    parser.add_argument("--min-quality-score", type=float, help="Minimum face quality allowed for adding")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    parser.add_argument("--metrics", action="store_true", help="Include timing and count metrics")
    parser.add_argument(
        "--username",
        help="Local SentriFace account. The password is prompted and never accepted as an argument.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    subcommands.add_parser("init-db", help="Create or migrate the local database")
    backup_db = subcommands.add_parser("backup-db", help="Create a SQLite database backup")
    backup_db.add_argument("target", type=Path)
    subcommands.add_parser("profile", help="Show detected hardware and selected config")

    recognize = subcommands.add_parser("recognize", help="Run recognition")
    recognize.add_argument("image", type=Path)

    recognize_batch = subcommands.add_parser("recognize-batch", help="Run recognition on an image or folder")
    recognize_batch.add_argument("source", type=Path)

    enroll = subcommands.add_parser("enroll", help="Create a person from the first face in an image")
    enroll.add_argument("name")
    enroll.add_argument("image", type=Path)
    enroll.add_argument("--force-bad-quality", action="store_true")

    queue = subcommands.add_parser("queue-add", help="Queue detected faces for review")
    queue.add_argument("image", type=Path)
    queue.add_argument("--force-bad-quality", action="store_true")

    subcommands.add_parser("pending", help="List queued face additions")

    confirm_new = subcommands.add_parser("confirm-new", help="Confirm a pending face as a new person")
    confirm_new.add_argument("pending_id")
    confirm_new.add_argument("name")

    confirm_existing = subcommands.add_parser(
        "confirm-existing",
        help="Confirm a pending face as an existing person embedding",
    )
    confirm_existing.add_argument("pending_id")
    confirm_existing.add_argument("person_id")

    reject = subcommands.add_parser("reject-pending", help="Reject a pending face addition")
    reject.add_argument("pending_id")

    init_scan = subcommands.add_parser("init-scan", help="Scan images and cluster faces for initial setup")
    init_scan.add_argument("source", type=Path)
    init_scan.add_argument("--force-bad-quality", action="store_true")

    init_groups = subcommands.add_parser("init-groups", help="List groups in an init session")
    init_groups.add_argument("session_id")

    init_confirm = subcommands.add_parser("init-confirm", help="Confirm an init group as a new person")
    init_confirm.add_argument("session_id")
    init_confirm.add_argument("group_id")
    init_confirm.add_argument("name")

    init_confirm_existing = subcommands.add_parser(
        "init-confirm-existing",
        help="Confirm an init group as embeddings for an existing person",
    )
    init_confirm_existing.add_argument("session_id")
    init_confirm_existing.add_argument("group_id")
    init_confirm_existing.add_argument("person_id")

    init_reject = subcommands.add_parser("init-reject", help="Reject an init group")
    init_reject.add_argument("session_id")
    init_reject.add_argument("group_id")

    init_reset = subcommands.add_parser("init-reset", help="Reset an init group to pending")
    init_reset.add_argument("session_id")
    init_reset.add_argument("group_id")

    subcommands.add_parser("persons", help="List active people")

    person = subcommands.add_parser("person", help="Show one person and embeddings")
    person.add_argument("person_id")

    rename = subcommands.add_parser("rename-person", help="Rename a person")
    rename.add_argument("person_id")
    rename.add_argument("name")

    delete_person = subcommands.add_parser("delete-person", help="Archive a person")
    delete_person.add_argument("person_id")

    restore_person = subcommands.add_parser("restore-person", help="Restore an archived person")
    restore_person.add_argument("person_id")

    delete_embedding = subcommands.add_parser(
        "delete-embedding",
        help="Move one face to Deleted Faces for 30 days",
    )
    delete_embedding.add_argument("embedding_id")

    subcommands.add_parser("deleted-faces", help="List soft-deleted faces")

    restore_embedding = subcommands.add_parser(
        "restore-embedding",
        help="Restore a face from Deleted Faces",
    )
    restore_embedding.add_argument("embedding_id")

    purge_embedding = subcommands.add_parser(
        "purge-embedding",
        help="Erase a face from the live library after creating a safety backup",
    )
    purge_embedding.add_argument("embedding_id")

    move_embedding = subcommands.add_parser("move-embedding", help="Move one embedding to another person")
    move_embedding.add_argument("embedding_id")
    move_embedding.add_argument("person_id")

    merge_persons = subcommands.add_parser("merge-persons", help="Merge source person into target person")
    merge_persons.add_argument("source_person_id")
    merge_persons.add_argument("target_person_id")

    merge_preview = subcommands.add_parser("merge-preview", help="Preview source-to-target identity merge")
    merge_preview.add_argument("source_person_id")
    merge_preview.add_argument("target_person_id")

    benchmark = subcommands.add_parser("benchmark", help="Run repeated recognition benchmark")
    benchmark.add_argument("source", type=Path)
    benchmark.add_argument("--repeat", type=int, default=1)
    benchmark.add_argument(
        "--compare-threads",
        help="Comma-separated ONNX thread counts to compare, for example 1,2,4",
    )

    subcommands.add_parser("inspect-library-model", help="Report the saved and verified ONNX embedding spaces")
    bind_model = subcommands.add_parser("bind-library-model", help="Record the verified model identity of a legacy library")
    bind_model.add_argument("--verified-space-id", required=True, help="Original embedding-space fingerprint from verified evidence")
    bind_model.add_argument("--verified-inventory", required=True, help="Fingerprint of the library vector inventory covered by the lineage evidence")
    bind_model.add_argument("--evidence-reference", required=True, help="Non-secret reference to the verified historical lineage record")

    args = parser.parse_args()
    if args.runtime == "onnx":
        try:
            require_os_network_policy()
        except OsNetworkPolicyError as exc:
            return _emit_error(args, str(exc))
    install_offline_guard()

    instance_lock = None
    try:
        for value in vars(args).values():
            if isinstance(value, Path):
                require_local_path(value)
        instance_lock = InstanceLock(args.data_dir).acquire()
        if args.runtime == "dev":
            require_synthetic_root(ModelBundleAuthority(args.data_dir / "models"))
        profile = _select_profile(args.profile)
        config = config_for_hardware(profile, data_dir=args.data_dir)
        config = replace(
            config,
            storage_key=load_or_create_master_key(args.data_dir),
            detector_model=args.data_dir / "models" / "detector.onnx",
            recognizer_model=args.data_dir / "models" / "recognizer.onnx",
        )
        protect_existing_managed_data(args.data_dir, config.storage_key, backup_dir=config.backup_dir)
        config = _apply_runtime_overrides(config, args)
        if args.runtime == "onnx":
            authority = ModelBundleAuthority(args.data_dir / "models")
            authority.cleanup_stale_uploads()
            lineage_command = args.command in {"inspect-library-model", "bind-library-model"}
            active_bundle = resolve_startup_model_bundle(authority, adopt_legacy=not lineage_command)
            if active_bundle is None and not lineage_command:
                raise ModelSetupError("An active server-owned model bundle is required")
            if active_bundle is not None:
                config = replace(
                    config,
                    detector_model=active_bundle.directory / "detector.onnx",
                    recognizer_model=active_bundle.directory / "recognizer.onnx",
                )
        if args.command == "benchmark" and args.compare_threads and args.runtime != "onnx":
            return _emit_error(args, "--compare-threads requires --runtime onnx")
        identity_store = _identity_store(config)
        identity_store.initialize()
        _authorize_cli(AuthService(config.db_path, config.storage_key), args.command, args.username)
        if args.command in {"inspect-library-model", "bind-library-model"}:
            if args.runtime != "onnx":
                raise ModelSetupError("Library identity inspection and binding require --runtime onnx")
            runtime = build_onnx_recognition_runtime_from_config(config)
            space = runtime.embedding_space
            current = identity_store.library_embedding_space()
            if args.command == "bind-library-model":
                reference = args.evidence_reference.strip()
                if not reference or len(reference) > 240 or not reference.isprintable():
                    raise ModelSetupError("Supply a bounded non-secret lineage evidence reference")
                if args.verified_space_id != space.fingerprint:
                    raise ModelSetupError("The effective runtime differs from the verified embedding space")
                identity_store.require_library_space(
                    space, bind=True, evidence=reference, verified_inventory=args.verified_inventory,
                )
                current = space
            return _emit(args, {
                "verified_runtime": json.loads(space.serialize()),
                "runtime_space_id": space.fingerprint,
                "library_space_id": current.fingerprint if current else None,
                "embedding_inventory": identity_store.embedding_inventory_fingerprint(),
            })
        if args.command == "profile":
            if args.runtime == "onnx":
                config = _apply_similarity_calibration(config, for_profile=True)
            return _emit(
                args,
                {
                    "tier": profile.tier,
                    "cpu_count": profile.cpu_count,
                    "memory_gb": profile.memory_gb,
                    "reason": profile.reason,
                    "max_workers": config.max_workers,
                    "onnx_intra_threads": config.onnx_intra_threads,
                    "max_image_edge": config.max_image_edge,
                    "detector_input_size": config.detector_input_size,
                    "batch_size": config.batch_size,
                    "prefer_small_models": config.prefer_small_models,
                    "index_backend": config.index_backend,
                    **({"phase2_calibration_version": config.phase2_calibration_version,
                        "detector_max_edge": DETECTOR_MAX_EDGE}
                       if config.phase2_calibration_version else {}),
                    "threshold_source": "model-calibration" if args.runtime == "onnx" else "runtime-config",
                    "high_confidence": config.high_confidence,
                    "medium_confidence": config.medium_confidence,
                    "possible_confidence": config.possible_confidence,
                    "min_quality_score": config.min_quality_score,
                    "runtime": args.runtime,
                    "detector_model": str(config.detector_model),
                    "recognizer_model": str(config.recognizer_model),
                },
            )

        if args.command == "benchmark" and args.compare_threads:
            return _run_thread_comparison(args, config)

        engine = build_dev_engine(args.data_dir, config) if args.runtime == "dev" else build_onnx_engine(config)
        engine.initialize()
        if args.command in _RECOGNITION_COMMANDS:
            engine.require_recognition()
        if args.metrics:
            engine.reset_metrics()
        cli_actor = {
            "username": args.username or "local-cli",
            "display_name": args.username or "Local CLI",
            "roles": [],
        }

        gated_commands = {
            "enroll": "Photo enrollment is only available through atomic review finalisation",
            "confirm-new": "Pending faces can only be confirmed through atomic review finalisation",
            "confirm-existing": "Pending faces can only be confirmed through atomic review finalisation",
            "init-confirm": "Queue faces can only be confirmed through atomic review finalisation",
            "init-confirm-existing": "Queue faces can only be confirmed through atomic review finalisation",
        }
        if args.command in gated_commands:
            raise DomainWorkflowUnavailableError(gated_commands[args.command])

        if args.command == "init-db":
            return _emit_engine(args, engine, {"initialized": str(args.data_dir)})

        if args.command == "backup-db":
            engine.backup_database(args.target)
            return _emit_engine(args, engine, {"backup": str(args.target)})

        if args.command == "recognize":
            results = engine.recognize(args.image)
            return _emit_engine(
                args,
                engine,
                {"faces": _recognition_faces(engine, results)},
            )

        if args.command == "recognize-batch":
            images = _image_paths(args.source)
            if not images:
                raise KeyError(f"No supported images found: {args.source}")
            return _emit_engine(
                args,
                engine,
                {
                    "batch": [
                        {
                            "image": str(image_path),
                            "faces": _recognition_faces(engine, engine.recognize(image_path)),
                        }
                        for image_path in images
                    ]
                },
            )

        if args.command == "queue-add":
            prepared = engine.queue_additions(
                args.image,
                allow_bad_quality=args.force_bad_quality,
            )
            return _emit_engine(
                args,
                engine,
                {
                    "pending": [
                        {
                            "pending_id": pending.pending_id,
                            "decision": pending.decision.value,
                            "crop_path": pending.face.crop_path,
                            "quality": _quality(pending.quality),
                            "matches": _matches(engine, pending.matches),
                        }
                        for pending in prepared.accepted
                    ],
                    "rejected": [_rejected(rejected, index) for index, rejected in enumerate(prepared.rejected, start=1)],
                },
            )

        if args.command == "pending":
            additions = engine.list_pending_additions()
            return _emit_engine(
                args,
                engine,
                {
                    "pending": [
                        {
                            "pending_id": pending.pending_id,
                            "decision": pending.decision.value,
                            "source_image": pending.source_image,
                            "crop_path": pending.face.crop_path,
                            "quality": _quality(pending.quality),
                            "matches": _matches(engine, pending.matches),
                        }
                        for pending in additions
                    ]
                },
            )

        if args.command == "reject-pending":
            engine.reject_pending_addition(args.pending_id)
            return _emit_engine(args, engine, {"rejected": 1})

        if args.command == "init-scan":
            session = engine.create_init_session(
                args.source,
                allow_bad_quality=args.force_bad_quality,
            )
            groups = engine.list_init_groups(session.session_id)
            return _emit_engine(
                args,
                engine,
                {
                    "session_id": session.session_id,
                    "groups": [_init_group(group) for group in groups],
                },
            )

        if args.command == "init-groups":
            groups = engine.list_init_groups(args.session_id)
            return _emit_engine(args, engine, {"groups": [_init_group(group) for group in groups]})

        if args.command == "init-reject":
            engine.reject_init_group(args.session_id, args.group_id)
            return _emit_engine(args, engine, {"session_id": args.session_id, "group_id": args.group_id, "rejected": 1})

        if args.command == "init-reset":
            engine.reset_init_group(args.session_id, args.group_id)
            return _emit_engine(args, engine, {"session_id": args.session_id, "group_id": args.group_id, "status": "pending"})

        if args.command == "persons":
            return _emit_engine(args, engine, {"persons": [_person_summary(summary) for summary in engine.list_persons()]})

        if args.command == "person":
            person = engine.get_person(args.person_id)
            if person is None:
                raise KeyError(f"Unknown person: {args.person_id}")
            embeddings = engine.list_person_embeddings(args.person_id)
            return _emit_engine(
                args,
                engine,
                {
                    "person": _person(person),
                    "embeddings": [_embedding(record) for record in embeddings],
                },
            )

        if args.command == "rename-person":
            engine.rename_person(
                args.person_id, args.name, str(uuid.uuid4()),
                actor=cli_actor, source="cli.rename-person",
            )
            return _emit_engine(args, engine, {"person_id": args.person_id, "renamed": args.name})

        if args.command == "delete-person":
            person = engine.get_person(args.person_id)
            if person is None:
                raise KeyError(f"Unknown person: {args.person_id}")
            operation_id = str(uuid.uuid4())
            backup = _pre_deletion_backup(
                config,
                f"before-person-archive-{person.name}-{args.person_id[:8]}",
                operation_id,
            )
            result = engine.archive_person(
                args.person_id, operation_id, cli_actor, "cli.delete-person",
            )
            return _emit_engine(args, engine, {**result, "backup_id": backup.backup_id})

        if args.command == "restore-person":
            result = engine.restore_person(
                args.person_id, str(uuid.uuid4()), cli_actor, "cli.restore-person",
            )
            return _emit_engine(args, engine, result)

        if args.command == "delete-embedding":
            lifecycle = engine.get_embedding_lifecycle(args.embedding_id)
            if lifecycle is None:
                raise KeyError(f"Unknown embedding: {args.embedding_id}")
            if lifecycle.get("deleted_at"):
                raise KeyError("Face is already in Deleted Faces")
            operation_id = str(uuid.uuid4())
            backup = _pre_deletion_backup(
                config,
                (
                    f"before-face-delete-{lifecycle['person_name']}-"
                    f"{args.embedding_id[:8]}"
                ),
                operation_id,
            )
            result = engine.delete_embedding(
                args.embedding_id, operation_id,
                actor=cli_actor, source="cli.delete-embedding",
            )
            return _emit_engine(args, engine, {**result, "backup_id": backup.backup_id})

        if args.command == "move-embedding":
            result = engine.move_embedding(
                args.embedding_id,
                args.person_id,
                str(uuid.uuid4()),
                actor=cli_actor,
                source="cli.move-embedding",
            )
            return _emit_engine(args, engine, result)

        if args.command == "merge-preview":
            return _emit_engine(
                args,
                engine,
                engine.preview_merge_persons(
                    args.source_person_id, args.target_person_id,
                ),
            )

        if args.command == "merge-persons":
            preview = engine.preview_merge_persons(
                args.source_person_id, args.target_person_id,
            )
            result = engine.merge_persons(
                args.source_person_id,
                args.target_person_id,
                str(uuid.uuid4()),
                conflict_resolutions=preview["proposed_conflict_resolutions"],
                actor=cli_actor,
                source="cli.merge-persons",
            )
            return _emit_engine(args, engine, result)

        if args.command == "deleted-faces":
            return _emit_engine(
                args,
                engine,
                {"deleted_faces": engine.list_deleted_embeddings()},
            )

        if args.command == "restore-embedding":
            result = engine.restore_deleted_embedding(
                args.embedding_id, str(uuid.uuid4()),
                actor=cli_actor, source="cli.restore-embedding",
            )
            return _emit_engine(args, engine, result)

        if args.command == "purge-embedding":
            lifecycle = engine.get_embedding_lifecycle(args.embedding_id)
            if lifecycle is None or not lifecycle.get("deleted_at"):
                raise KeyError(f"Unknown deleted face: {args.embedding_id}")
            operation_id = str(uuid.uuid4())
            backup = _pre_deletion_backup(
                config,
                (
                    f"before-face-permanent-delete-{lifecycle['person_name']}-"
                    f"{args.embedding_id[:8]}"
                ),
                operation_id,
            )
            result = engine.permanently_delete_embedding(
                args.embedding_id, operation_id,
                actor=cli_actor, source="cli.purge-embedding",
            )
            return _emit_engine(args, engine, {**result, "backup_id": backup.backup_id})

        if args.command == "benchmark":
            images = _image_paths(args.source)
            if not images:
                raise KeyError(f"No supported images found: {args.source}")
            if args.repeat < 1:
                raise KeyError("Repeat must be at least 1")
            started = perf_counter()
            faces_seen = 0
            for _ in range(args.repeat):
                for image_path in images:
                    faces_seen += len(engine.recognize(image_path))
            engine.metrics.timings_ms["total_benchmark_ms"] = (perf_counter() - started) * 1000.0
            engine.metrics.increment("benchmark_images", len(images))
            engine.metrics.increment("benchmark_repeat", args.repeat)
            engine.metrics.increment("benchmark_runs", len(images) * args.repeat)
            engine.metrics.increment("benchmark_faces", faces_seen)
            return _emit_engine(
                args,
                engine,
                {
                    "effective_thresholds": _effective_thresholds(engine.config),
                    "benchmark": {
                        "images": len(images),
                        "repeat": args.repeat,
                        "runs": len(images) * args.repeat,
                        "faces": faces_seen,
                    }
                },
            )

        return 1
    except (AuthError, SentriFaceError, StorageSecurityError, RuntimeReadinessError, OSError, ValueError) as exc:
        return _emit_error(args, str(exc))
    except KeyError as exc:
        return _emit_error(args, str(exc).strip("'"))
    finally:
        if instance_lock is not None:
            instance_lock.release()


def _apply_runtime_overrides(config: RuntimeConfig, args: argparse.Namespace) -> RuntimeConfig:
    values = {
        **config.__dict__,
        "onnx_intra_threads": args.onnx_threads or config.onnx_intra_threads,
        "max_image_edge": args.max_image_edge or config.max_image_edge,
        "high_confidence": args.high_confidence if args.high_confidence is not None else config.high_confidence,
        "medium_confidence": args.medium_confidence if args.medium_confidence is not None else config.medium_confidence,
        "min_quality_score": args.min_quality_score if args.min_quality_score is not None else config.min_quality_score,
    }
    _validate_positive_int("onnx threads", values["onnx_intra_threads"])
    _validate_positive_int("max image edge", values["max_image_edge"])
    _validate_unit_interval("high confidence", values["high_confidence"])
    _validate_unit_interval("medium confidence", values["medium_confidence"])
    _validate_unit_interval("min quality score", values["min_quality_score"])
    if values["medium_confidence"] > values["high_confidence"]:
        raise KeyError("Medium confidence must be less than or equal to high confidence")
    return RuntimeConfig(**values)


def _validate_positive_int(name: str, value: int) -> None:
    if value < 1:
        raise KeyError(f"{name.title()} must be at least 1")


def _validate_unit_interval(name: str, value: float) -> None:
    if value < 0.0 or value > 1.0:
        raise KeyError(f"{name.title()} must be between 0 and 1")


def _select_profile(profile_name: str):
    if profile_name == "auto":
        return assess_hardware()
    forced = {
        "low": HardwareProfile(
            cpu_count=4,
            memory_gb=4.0,
            tier="low",
            reason="forced low profile",
        ),
        "medium": HardwareProfile(
            cpu_count=8,
            memory_gb=8.0,
            tier="medium",
            reason="forced medium profile",
        ),
        "high": HardwareProfile(
            cpu_count=12,
            memory_gb=16.0,
            tier="high",
            reason="forced high profile",
        ),
    }
    return forced[profile_name]


def _emit(args, payload: dict[str, Any], exit_code: int = 0) -> int:
    if args.json:
        print(json.dumps(payload, separators=(",", ":")))
    else:
        _print_human(payload)
    return exit_code


def _emit_engine(args, engine: FaceEngine, payload: dict[str, Any], exit_code: int = 0) -> int:
    if args.metrics:
        payload = {**payload, "metrics": engine.metrics_snapshot()}
    return _emit(args, payload, exit_code)


def _emit_error(args, message: str) -> int:
    if args.json:
        print(json.dumps({"error": message}, separators=(",", ":")))
    else:
        print(f"error={message}")
    return 1


def _run_thread_comparison(args, base_config: RuntimeConfig) -> int:
    if args.runtime != "onnx":
        return _emit_error(args, "--compare-threads requires --runtime onnx")
    thread_counts = [
        int(value.strip())
        for value in args.compare_threads.split(",")
        if value.strip()
    ]
    if not thread_counts or any(value < 1 for value in thread_counts):
        return _emit_error(args, "Thread counts must be positive integers")

    images = _image_paths(args.source)
    if not images:
        return _emit_error(args, f"No supported images found: {args.source}")
    if args.repeat < 1:
        return _emit_error(args, "Repeat must be at least 1")

    results = []
    for threads in thread_counts:
        config = RuntimeConfig(**{**base_config.__dict__, "onnx_intra_threads": threads})
        engine = build_onnx_engine(config)
        engine.initialize()
        engine.require_recognition()
        engine.reset_metrics()
        started = perf_counter()
        faces_seen = 0
        for _ in range(args.repeat):
            for image_path in images:
                faces_seen += len(engine.recognize(image_path))
        engine.metrics.timings_ms["total_benchmark_ms"] = (perf_counter() - started) * 1000.0
        engine.metrics.increment("benchmark_images", len(images))
        engine.metrics.increment("benchmark_repeat", args.repeat)
        engine.metrics.increment("benchmark_runs", len(images) * args.repeat)
        engine.metrics.increment("benchmark_faces", faces_seen)
        results.append(
            {
                "onnx_intra_threads": threads,
                "effective_thresholds": _effective_thresholds(engine.config),
                "benchmark": {
                    "images": len(images),
                    "repeat": args.repeat,
                    "runs": len(images) * args.repeat,
                    "faces": faces_seen,
                },
                "metrics": engine.metrics_snapshot(),
            }
        )
    return _emit(args, {"thread_comparison": results})


def _effective_thresholds(config: RuntimeConfig) -> dict[str, float]:
    return {
        "possible": config.possible_confidence,
        "likely": config.medium_confidence,
        "strong": config.high_confidence,
    }


def _print_human(payload: dict[str, Any]) -> None:
    if "thread_comparison" in payload:
        for item in payload["thread_comparison"]:
            print(f"onnx_intra_threads={item['onnx_intra_threads']}")
            print(f"effective_thresholds={item['effective_thresholds']}")
            benchmark = item["benchmark"]
            print(
                f"benchmark.images={benchmark['images']} "
                f"benchmark.repeat={benchmark['repeat']} "
                f"benchmark.runs={benchmark['runs']} "
                f"benchmark.faces={benchmark['faces']}"
            )
            _print_metrics(item["metrics"])
        return
    if "batch" in payload:
        for item in payload["batch"]:
            print(f"image={item['image']} faces={len(item['faces'])}")
            for face in item["faces"]:
                print(
                    f"  face={face['index']} decision={face['decision']} "
                    f"quality={face['quality']['status']} quality_score={face['quality']['score']:.3f} "
                    f"matches={len(face['matches'])}"
                )
                _print_reasons(face["quality"]["reasons"])
                for match in face["matches"]:
                    print(
                        f"    match={match['rank']} person_id={match['person_id']} "
                        f"name={match['name']} score={match['score']:.4f}"
                    )
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "faces" in payload:
        faces = payload["faces"]
        if not faces:
            print("faces=0")
            if "metrics" in payload:
                _print_metrics(payload["metrics"])
            return
        for face in faces:
            print(
                f"face={face['index']} decision={face['decision']} "
                f"quality={face['quality']['status']} quality_score={face['quality']['score']:.3f} "
                f"matches={len(face['matches'])}"
            )
            _print_reasons(face["quality"]["reasons"])
            _print_match_rows(face["matches"])
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "pending" in payload:
        pending = payload["pending"]
        rejected = payload.get("rejected", [])
        if not pending and not rejected:
            print("pending=0")
            if "metrics" in payload:
                _print_metrics(payload["metrics"])
            return
        for item in pending:
            print(
                f"pending_id={item['pending_id']} decision={item['decision']} "
                f"quality={item['quality']['status']} quality_score={item['quality']['score']:.3f} "
                f"source={item.get('source_image', '')} crop={item.get('crop_path')} "
                f"matches={len(item['matches'])}"
            )
            _print_reasons(item["quality"]["reasons"])
            _print_match_rows(item["matches"])
        for item in rejected:
            print(
                f"rejected face={item['index']} quality={item['quality']['status']} "
                f"quality_score={item['quality']['score']:.3f}"
            )
            _print_reasons(item["quality"]["reasons"])
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "groups" in payload:
        if "session_id" in payload:
            print(f"session_id={payload['session_id']}")
        groups = payload["groups"]
        if not groups:
            print("groups=0")
            if "metrics" in payload:
                _print_metrics(payload["metrics"])
            return
        for group in groups:
            print(
                f"group_id={group['group_id']} status={group['status']} "
                f"faces={len(group['faces'])} avg_quality={group['avg_quality']:.3f}"
            )
            for face in group["faces"]:
                print(
                    f"  face_id={face['init_face_id']} source={face['source_image']} "
                    f"crop={face['crop_path']} "
                    f"quality={face['quality']['status']} quality_score={face['quality']['score']:.3f}"
                )
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "persons" in payload:
        persons = payload["persons"]
        if not persons:
            print("persons=0")
            if "metrics" in payload:
                _print_metrics(payload["metrics"])
            return
        for item in persons:
            print(
                f"person_id={item['person_id']} name={item['name']} "
                f"embeddings={item['embedding_count']}"
            )
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "person" in payload:
        person = payload["person"]
        embeddings = payload["embeddings"]
        print(f"person_id={person['person_id']} name={person['name']} embeddings={len(embeddings)}")
        for embedding in embeddings:
            print(
                f"  embedding_id={embedding['embedding_id']} "
                f"quality_score={embedding['quality_score']:.3f} "
                f"source={embedding['source_image']}"
            )
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "benchmark" in payload:
        print(f"effective_thresholds={payload['effective_thresholds']}")
        benchmark = payload["benchmark"]
        print(
            f"benchmark.images={benchmark['images']} "
            f"benchmark.repeat={benchmark['repeat']} "
            f"benchmark.runs={benchmark['runs']} "
            f"benchmark.faces={benchmark['faces']}"
        )
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "quality" in payload:
        quality = payload["quality"]
        for key, value in payload.items():
            if key == "quality":
                print(f"quality={quality['status']} quality_score={quality['score']:.3f}")
                _print_reasons(quality["reasons"])
            elif key == "metrics":
                continue
            else:
                print(f"{key}={value}")
        if "metrics" in payload:
            _print_metrics(payload["metrics"])
        return
    if "metrics" in payload:
        _print_metrics(payload["metrics"])
        return
    for key, value in payload.items():
        if key == "metrics":
            _print_metrics(value)
        else:
            print(f"{key}={value}")


def _recognition_faces(engine: FaceEngine, results) -> list[dict[str, Any]]:
    return [
        {
            "index": index,
            "decision": result.decision.value,
            "quality": _quality(result.quality),
            "matches": _matches(engine, result.matches),
        }
        for index, result in enumerate(results, start=1)
    ]


def _matches(engine: FaceEngine, matches: list[PersonMatch]) -> list[dict[str, Any]]:
    rows = []
    for rank, match in enumerate(matches, start=1):
        person = engine.get_person(match.person_id)
        rows.append(
            {
                "rank": rank,
                "person_id": match.person_id,
                "name": person.name if person else "unknown",
                "score": match.score,
                "embedding_ids": list(match.embedding_ids),
                "embeddings_matched": match.embeddings_matched,
            }
        )
    return rows


def _quality(report) -> dict[str, Any] | None:
    if report is None:
        return None
    return {
        "status": report.status.value,
        "score": report.score,
        "reasons": list(report.reasons),
    }


def _rejected(rejected, index: int) -> dict[str, Any]:
    return {
        "index": index,
        "source_image": rejected.source_image,
        "quality": _quality(rejected.quality),
    }


def _init_group(group) -> dict[str, Any]:
    qualities = [face.quality.score for face in group.faces]
    avg_quality = sum(qualities) / len(qualities) if qualities else 0.0
    return {
        "group_id": group.group_id,
        "session_id": group.session_id,
        "status": group.status,
        "avg_quality": avg_quality,
        "faces": [
            {
                "init_face_id": face.init_face_id,
                "source_image": face.source_image,
                "crop_path": face.face.crop_path,
                "quality": _quality(face.quality),
            }
            for face in group.faces
        ],
    }


def _print_reasons(reasons: list[str]) -> None:
    if reasons:
        print(f"  reasons={','.join(reasons)}")


def _print_metrics(metrics: dict[str, Any]) -> None:
    for key, value in metrics.get("timings_ms", {}).items():
        print(f"metrics.{key}={value:.3f}")
    for key, value in metrics.get("counts", {}).items():
        print(f"metrics.{key}={value}")


def _image_paths(source: Path) -> list[Path]:
    if source.is_file():
        return [source] if source.suffix.lower() in IMAGE_EXTENSIONS else []
    if not source.exists():
        raise KeyError(f"Source path does not exist: {source}")
    return sorted(
        path
        for path in source.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def _print_match_rows(matches: list[dict[str, Any]]) -> None:
    for match in matches:
        print(
            f"  match={match['rank']} person_id={match['person_id']} "
            f"name={match['name']} score={match['score']:.4f} "
            f"embeddings_matched={match['embeddings_matched']} "
            f"embedding_ids={','.join(match['embedding_ids'])}"
        )


def _person_summary(summary) -> dict[str, Any]:
    return {
        "person_id": summary.person.person_id,
        "name": summary.person.name,
        "metadata": summary.person.metadata,
        "created_at": summary.person.created_at,
        "embedding_count": summary.embedding_count,
    }


def _person(person) -> dict[str, Any]:
    return {
        "person_id": person.person_id,
        "name": person.name,
        "metadata": person.metadata,
        "created_at": person.created_at,
    }


def _embedding(record) -> dict[str, Any]:
    return {
        "embedding_id": record.embedding_id,
        "person_id": record.person_id,
        "quality_score": record.quality_score,
        "source_image": record.source_image,
        "crop_path": record.crop_path,
        "created_at": record.created_at,
    }


if __name__ == "__main__":
    raise SystemExit(main())
