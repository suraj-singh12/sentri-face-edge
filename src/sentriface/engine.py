from __future__ import annotations

import uuid
import threading
from dataclasses import dataclass
from contextvars import ContextVar
from math import sqrt
from pathlib import Path
from typing import Callable

from sentriface.components.image_ops import load_bgr_image, save_face_crop
from sentriface.components.linear_index import LinearFaceIndex
from sentriface.cleanup_service import CleanupService
from sentriface.components.quality import FaceQualityEvaluator
from sentriface.correction_service import IdentityCorrectionService
from sentriface.config import RuntimeConfig
from sentriface.contracts import FaceDetector, FaceEmbedder, FaceIndex, IdentityStore
from sentriface.embedding_space import EmbeddingSpace
from sentriface.errors import InputImageError, ModelSetupError, QueueCancellationError
from sentriface.graph_service import GlobalIdentityGraphService
from sentriface.graph_read_service import GraphReadService
from sentriface.identity_service import IdentityService
from sentriface.intelligence_service import IntelligenceReadService
from sentriface.metrics import MetricsCollector
from sentriface.media_registry import media_content_identity
from sentriface.merge_service import IdentityMergeService
from sentriface.structured_repair_service import StructuredRepairService
from sentriface.revert_service import GuardedOperationRevertService
from sentriface.models import (
    ArchivedCanonicalSurvivorRepairPrecondition,
    NoteReferenceReconciliationPrecondition,
    DetectedFace,
    Embedding,
    FaceBox,
    Match,
    MatchDecision,
    InitFace,
    InitGroup,
    InitSession,
    Note,
    NoteRevision,
    Observation,
    ObservationMedia,
    ObservationParticipant,
    PendingAddition,
    PhotoReview,
    Person,
    PersonAssociation,
    PersonChange,
    PersonMatch,
    PersonSummary,
    RankedPersonCandidate,
    QualityStatus,
    RejectedFace,
    RecognitionResult,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
DUPLICATE_MATCH_SCORE = 0.9999
QUEUE_POSSIBLE_MATCH_THRESHOLD = 0.40
MAX_QUEUE_IMAGES = 10_000


class DomainWorkflowUnavailableError(RuntimeError):
    """Raised when a legacy workflow is gated pending its normalized phase."""


class _SynchronizedFaceIndex:
    """Serializes reads and atomically swaps complete index generations."""

    def __init__(self, index: FaceIndex) -> None:
        self._index = index
        self._lock = threading.RLock()

    @property
    def backend_name(self) -> str:
        with self._lock:
            return str(getattr(self._index, "backend_name", type(self._index).__name__))

    def replace(self, index: FaceIndex) -> None:
        with self._lock:
            self._index = index

    def rebuild(self, embeddings):
        with self._lock:
            self._index.rebuild(embeddings)

    def add(self, record):
        with self._lock:
            self._index.add(record)

    def search(self, vector, top_k):
        with self._lock:
            return self._index.search(vector, top_k)


@dataclass(frozen=True)
class RecognitionRuntimeSnapshot:
    config: RuntimeConfig
    detector: FaceDetector
    embedder: FaceEmbedder
    quality: FaceQualityEvaluator
    model_usage: dict[str, object]
    embedding_space: EmbeddingSpace | None = None

class FaceEngine:
    def __init__(
        self,
        config: RuntimeConfig,
        detector: FaceDetector,
        embedder: FaceEmbedder,
        index: FaceIndex,
        store: IdentityStore,
        *,
        embedding_space: EmbeddingSpace | None = None,
        enforce_space: bool = False,
    ) -> None:
        self.config = config
        self.detector = detector
        self.embedder = embedder
        self._recognition_runtime_lock = threading.RLock()
        self.index = _SynchronizedFaceIndex(index)
        self.store = store
        self.embedding_space = embedding_space
        self.enforce_space = enforce_space
        self.recognition_error: str | None = None
        self.graph = GlobalIdentityGraphService(store)
        self.graph_reads = GraphReadService(store)
        self.identity = IdentityService(store)
        self.intelligence = IntelligenceReadService(store)
        self.merges = IdentityMergeService(
            store,
            publish_index=self._publish_merge_index,
            reconcile_index=self._rebuild_index,
        )
        self.structured_repairs = StructuredRepairService(
            store, refresh_index=self._rebuild_index,
        )
        self.operation_reverts = GuardedOperationRevertService(
            store, refresh_index=self._rebuild_index,
        )
        self.corrections = IdentityCorrectionService(self.graph)
        self.index_degraded_reason: str | None = (
            "requested backend unavailable"
            if config.index_backend != self.index.backend_name
            else None
        )
        self.quality = FaceQualityEvaluator(config)
        self._metrics_context: ContextVar[MetricsCollector | None] = ContextVar("sentriface_metrics", default=None)
        # Mark admission before a queue read can mistake partial staging for a settled draft.
        self._attachment_scan_lock = threading.Lock()
        self._attachment_scans: set[str] = set()
        self.cleanup = CleanupService(
            config.data_dir,
            (
                config.data_dir / "uploads",
                config.face_dir / "pending",
                config.face_dir / "init",
                config.data_dir / "restored-media",
            ),
        )

    def replace_recognition_runtime(
        self,
        *,
        config: RuntimeConfig,
        detector: FaceDetector,
        embedder: FaceEmbedder,
        model_usage: dict[str, object],
        embedding_space: EmbeddingSpace | None = None,
    ) -> RecognitionRuntimeSnapshot:
        """Swap recognition-only components while all domain services remain stable."""
        with self._recognition_runtime_lock:
            if self.enforce_space:
                if embedding_space is None:
                    raise ModelSetupError("The prepared runtime has no embedding space")
                self.store.require_library_space(embedding_space, bind=True)
            snapshot = RecognitionRuntimeSnapshot(
                config=self.config,
                detector=self.detector,
                embedder=self.embedder,
                quality=self.quality,
                model_usage=dict(getattr(self, "model_usage", {})),
                embedding_space=self.embedding_space,
            )
            self.config = config
            self.detector = detector
            self.embedder = embedder
            self.quality = FaceQualityEvaluator(config)
            self.model_usage = dict(model_usage)
            self.embedding_space = embedding_space
            was_restricted = self.recognition_error is not None
            self.recognition_error = None
            if was_restricted:
                try:
                    self._rebuild_index()
                except Exception:
                    self.restore_recognition_runtime(snapshot)
                    raise
            return snapshot

    def restore_recognition_runtime(self, snapshot: RecognitionRuntimeSnapshot) -> None:
        with self._recognition_runtime_lock:
            self.config = snapshot.config
            self.detector = snapshot.detector
            self.embedder = snapshot.embedder
            self.quality = snapshot.quality
            self.model_usage = dict(snapshot.model_usage)
            self.embedding_space = snapshot.embedding_space
            if self.enforce_space:
                self._refresh_embedding_space()
                self._rebuild_index()

    def close(self) -> None:
        close = getattr(self.store, "close", None)
        if callable(close):
            close()

    @property
    def metrics(self) -> MetricsCollector:
        collector = self._metrics_context.get()
        if collector is None:
            collector = MetricsCollector()
            self._metrics_context.set(collector)
        return collector
    def initialize(self) -> None:
        with self.metrics.timer("storage_prepare_ms"):
            self.config.data_dir.mkdir(parents=True, exist_ok=True)
            self.config.face_dir.mkdir(parents=True, exist_ok=True)
            self.config.index_dir.mkdir(parents=True, exist_ok=True)
        with self.metrics.timer("db_initialize_ms"):
            self.store.initialize()
        self.cleanup.retry_all(self.store.list_all_file_references)
        self._refresh_embedding_space()
        self._rebuild_index()
        self.metrics.increment("embeddings_loaded", self._searchable_embedding_count)

    def reload_after_restore(self) -> None:
        """Revalidate storage and republish only derived in-memory state."""
        self.store.initialize()
        self._refresh_embedding_space()
        self._rebuild_index()

    def _refresh_embedding_space(self) -> None:
        if not self.enforce_space:
            return
        if self.embedding_space is None:
            self.recognition_error = "Recognition is unavailable until a model is activated"
            return
        try:
            self.store.require_library_space(self.embedding_space, bind=True)
        except ModelSetupError as exc:
            self.recognition_error = str(exc)
        else:
            self.recognition_error = None

    def require_recognition(self) -> None:
        if self.recognition_error is not None:
            raise ModelSetupError(self.recognition_error)

    def _encode_embedding(self, path: Path, face: DetectedFace) -> Embedding:
        self.require_recognition()
        return self.embedder.encode(path, face)

    def recognize(self, image_path: Path, *, quality_only: bool = True) -> list[RecognitionResult]:
        self.require_recognition()
        results: list[RecognitionResult] = []
        with self.metrics.timer("total_recognize_ms"):
            with self.metrics.timer("image_load_ms"):
                image = load_bgr_image(image_path, self.config.storage_key)
            with self.metrics.timer("detect_ms"):
                faces = self.detector.detect(image_path)
            self.metrics.increment("faces_detected", len(faces))
            for face in faces:
                with self.metrics.timer("quality_ms"):
                    quality = self.quality.evaluate(image, face)
                with self.metrics.timer("embed_ms"):
                    vector = self._encode_embedding(image_path, face)
                with self.metrics.timer("search_ms"):
                    matches = self._search_unique_people(vector, quality_only=quality_only)
                self.metrics.increment("faces_recognized")
                self.metrics.increment(f"quality_{quality.status.value}")
                results.append(
                    RecognitionResult(
                        face=face,
                        matches=matches,
                        decision=self._decide(matches),
                        quality=quality,
                    )
                )
        return results

    def metrics_snapshot(self) -> dict:
        return self.metrics.snapshot()

    def reset_metrics(self) -> None:
        self._metrics_context.set(MetricsCollector())
    def _process_additions(
        self,
        image_path: Path,
        allow_bad_quality: bool,
        face_index: int | None = None,
        expected_box: FaceBox | None = None,
        quality_only: bool = True,
    ) -> "PreparedAdditions":
        additions: list[PendingAddition] = []
        rejected: list[RejectedFace] = []
        canonical_source = _canonical_source_path(image_path, self.config.data_dir)
        with self.metrics.timer("image_load_ms"):
            image = load_bgr_image(image_path, self.config.storage_key)
        with self.metrics.timer("detect_ms"):
            faces = self.detector.detect(image_path)
        self.metrics.increment("faces_detected", len(faces))
        if face_index is not None:
            if face_index < 1 or face_index > len(faces):
                raise KeyError(f"Face {face_index} is no longer available in this image")
            selected_face = faces[face_index - 1]
            if expected_box is not None and _box_iou(selected_face.box, expected_box) < 0.5:
                selected_face = max(faces, key=lambda face: _box_iou(face.box, expected_box))
                if _box_iou(selected_face.box, expected_box) < 0.5:
                    raise KeyError(f"Face {face_index} is no longer available in this image")
            indexed_faces = [(face_index, selected_face)]
        else:
            indexed_faces = list(enumerate(faces, start=1))
        for _, face in indexed_faces:
            with self.metrics.timer("quality_ms"):
                quality = self.quality.evaluate(image, face)
            self.metrics.increment(f"quality_{quality.status.value}")
            if quality.status == QualityStatus.BAD and not allow_bad_quality:
                rejected.append(
                    RejectedFace(
                        source_image=canonical_source,
                        face=face,
                        quality=quality,
                    )
                )
                self.metrics.increment("faces_rejected")
                continue
            with self.metrics.timer("embed_ms"):
                vector = self._encode_embedding(image_path, face)
            with self.metrics.timer("search_ms"):
                matches = self._search_unique_people(vector, quality_only=quality_only)
            self.metrics.increment("faces_accepted")
            pending_id = str(uuid.uuid4())
            with self.metrics.timer("crop_save_ms"):
                crop_path = save_face_crop(
                    image,
                    face,
                    self.config.face_dir / "pending" / f"{pending_id}.jpg",
                    storage_key=self.config.storage_key,
                )
            additions.append(
                PendingAddition(
                    pending_id=pending_id,
                    source_image=canonical_source,
                    face=_with_crop_path(face, crop_path),
                    vector=vector,
                    matches=matches,
                    decision=self._decide(matches),
                    quality=quality,
                )
            )
        return PreparedAdditions(accepted=additions, rejected=rejected)

    def prepare_additions(self, image_path: Path, allow_bad_quality: bool = False) -> list[PendingAddition]:
        prepared = self.prepare_additions_with_rejections(image_path, allow_bad_quality)
        return prepared.accepted

    def prepare_face_addition(
        self,
        image_path: Path,
        face_index: int,
        allow_bad_quality: bool = False,
        expected_box: FaceBox | None = None,
    ) -> PendingAddition | None:
        """Prepare exactly the face selected in a previous recognition response."""
        with self.metrics.timer("total_prepare_additions_ms"):
            prepared = self._process_additions(
                image_path,
                allow_bad_quality,
                face_index=face_index,
                expected_box=expected_box,
            )
        return prepared.accepted[0] if prepared.accepted else None

    def prepare_additions_with_rejections(
        self,
        image_path: Path,
        allow_bad_quality: bool = False,
    ) -> "PreparedAdditions":
        with self.metrics.timer("total_prepare_additions_ms"):
            return self._process_additions(image_path, allow_bad_quality)

    def queue_additions(self, image_path: Path, allow_bad_quality: bool = False) -> "PreparedAdditions":
        prepared = self.prepare_additions_with_rejections(image_path, allow_bad_quality)
        for pending in prepared.accepted:
            with self.metrics.timer("db_save_pending_ms"):
                self.store.save_pending_addition(pending)
        return prepared

    def prepare_photo_review(
        self, image_path: Path, *, quality_only: bool = True, event_registration: bool = False,
    ) -> tuple[PhotoReview | None, list[PendingAddition]]:
        """Stage all detected faces without creating authoritative identity state."""
        self.store.validate_encounter_media(str(image_path))
        prepared = self._process_additions(
            image_path, allow_bad_quality=True, quality_only=quality_only,
        )
        if not prepared.accepted:
            return None, []
        for pending in prepared.accepted:
            self.store.save_pending_addition(pending)
        review_id = str(uuid.uuid4())
        media_path = prepared.accepted[0].source_image
        review = self.graph.create_photo_review(
            review_id,
            Path(media_path).name,
            [
                {
                    "face_id": f"face-{index}",
                    "staged_face_type": "PENDING_ADDITION",
                    "staged_face_id": pending.pending_id,
                }
                for index, pending in enumerate(prepared.accepted, 1)
            ],
            media_path=media_path,
            source="check-photo",
            event_registration=event_registration,
        )
        return review, prepared.accepted

    def prepare_reference_review(self, image_path: Path, person_id: str) -> dict:
        """One admission path for both biometric bootstrap and later references."""
        self.store.validate_reference_media(str(image_path), person_id)
        prepared = self._process_additions(image_path, allow_bad_quality=True)
        if len(prepared.accepted) != 1:
            paths = [image_path, *[p.face.crop_path for p in prepared.accepted if p.face.crop_path]]
            cleanup = self.cleanup.schedule(paths, "rejected-reference-upload")
            self.cleanup.run(cleanup, self.store.list_all_file_references)
            raise ValueError("No usable face detected" if not prepared.accepted else
                             "Multiple faces detected; crop the image so only this Person's face is visible and upload again")
        pending = prepared.accepted[0]
        self.store.save_pending_addition(pending)
        review = self.graph.create_photo_review(str(uuid.uuid4()), Path(pending.source_image).name,
            [{"face_id": "face-1", "staged_face_type": "PENDING_ADDITION", "staged_face_id": pending.pending_id}],
            media_path=pending.source_image, source="reference-only")
        self.graph.set_photo_review_face_decision(review.review_id, "face-1", "ACCEPT_EXISTING_PERSON", person_id=person_id,
            recognition_detail={"embedding_state": "PROOF_ONLY" if pending.quality.status.value.lower() == "bad" else "GOOD"})
        return {"review_id": review.review_id, "quality": pending.quality.status.value,
                "quality_score": pending.quality.score, "image_path": pending.source_image}

    def confirm_reference(self, review_id: str, person_id: str, operation_id: str,
                          *, no_context_acknowledged: bool, recognition_state: str, actor=None) -> dict:
        if recognition_state not in {"GOOD", "POOR_ACCEPTED", "PROOF_ONLY"}:
            raise ValueError("Invalid Reference quality choice")
        committed = self.store.get_operation(operation_id)
        if committed and committed.get("status") == "COMMITTED":
            saved = self.graph.get_photo_review(review_id)
            if saved and saved.faces[0].recognition_detail.get("embedding_state") != recognition_state:
                raise ValueError("Operation ID already used with another Reference quality choice")
            return self.add_face_to_person(review_id, person_id, operation_id, actor=actor,
                                          no_context_acknowledged=no_context_acknowledged)
        review = self.graph.get_photo_review(review_id)
        if review is None or review.source != "reference-only":
            raise ValueError("Use the cropped single-face Reference Only admission flow")
        if no_context_acknowledged is not True:
            raise ValueError("Confirm that no reliable Event context is available")
        if len(review.faces) != 1 or review.faces[0].person_id != person_id:
            raise ValueError("Reference confirmation must use its prepared Person")
        self.graph.set_photo_review_face_decision(review_id, "face-1", "ACCEPT_EXISTING_PERSON",
            person_id=person_id, recognition_detail={"embedding_state": recognition_state})
        paths = [review.media_path]
        for face in review.faces:
            pending = self.store.get_pending_addition(face.staged_face_id)
            if pending and pending.face.crop_path:
                paths.append(pending.face.crop_path)
        result = self.add_face_to_person(review_id, person_id, operation_id, actor=actor,
                                        no_context_acknowledged=no_context_acknowledged)
        if not result.get("created_reference_ids"):
            cleanup = self.cleanup.schedule([p for p in paths if p], "duplicate-reference-upload")
            self.cleanup.run(cleanup, self.store.list_all_file_references)
        return result

    def set_reference_active(self, reference_id: str, person_id: str, active: bool, operation_id: str, *, actor=None) -> dict:
        _require_mutation_context(operation_id, actor)
        result = self.store.set_reference_active(reference_id, person_id, active, operation_id, actor=actor)
        self._rebuild_index()
        return result

    def cancel_reference_review(self, review_id: str) -> None:
        review = self.graph.get_photo_review(review_id)
        paths = [review.media_path] if review and review.media_path else []
        for face in review.faces if review else []:
            pending = self.store.get_pending_addition(face.staged_face_id)
            if pending and pending.face.crop_path:
                paths.append(pending.face.crop_path)
        self.store.cancel_reference_review(review_id)
        cleanup = self.cleanup.schedule(paths, "cancelled-reference-upload")
        self.cleanup.run(cleanup, self.store.list_all_file_references)

    def list_pending_additions(self) -> list[PendingAddition]:
        with self.metrics.timer("db_list_pending_ms"):
            return self.store.list_pending_additions()

    def get_person(self, person_id: str, include_archived: bool = False) -> Person | None:
        with self.metrics.timer("db_get_person_ms"):
            return self.store.get_person(person_id, include_archived=include_archived)

    def get_effective_person(self, person_id: str) -> Person | None:
        with self.metrics.timer("db_get_person_ms"):
            return self.store.get_effective_person(person_id)

    def people_collection_counts(self) -> dict[str, int]:
        return self.store.people_collection_counts()

    def read_people_collection(self):
        with self.metrics.timer("db_list_persons_ms"):
            return self.store.read_people_collection()

    def list_persons(self, archived: bool = False) -> list[PersonSummary]:
        with self.metrics.timer("db_list_persons_ms"):
            return self.store.list_persons(archived=archived)

    def list_person_sightings(self, person_id: str):
        with self.metrics.timer("db_list_person_sightings_ms"):
            return self.intelligence.list_sightings(person_id)

    def get_person_intelligence(self, person_id: str):
        with self.metrics.timer("db_person_intelligence_ms"):
            return self.intelligence.get_person_intelligence(person_id)

    def create_identified_person(
        self,
        name: str,
        metadata: dict,
        operation_id: str,
        *,
        actor: dict | None = None,
        source: str = "identity-service",
    ) -> Person:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_create_identified_person_ms"):
            return self.identity.create_identified_person(
                name, metadata, operation_id, actor=actor, source=source,
            )

    def list_person_embeddings(
        self, person_id: str, include_archived: bool = False, *, raw: bool = False,
    ):
        person = (
            self.store.get_person(person_id, include_archived=True)
            if raw else self.store.get_person(self.store.resolve_canonical_person_id(person_id), include_archived=include_archived)
        )
        if person is None:
            raise KeyError(f"Unknown person: {person_id}")
        with self.metrics.timer("db_list_person_embeddings_ms"):
            if raw:
                return self.store.list_raw_embeddings_for_person(person_id)
            return self.store.list_embeddings_for_person(
                person_id,
                include_archived=include_archived,
            )

    def face_origins_for_embeddings(self, embedding_ids: list[str], person_id: str | None = None) -> dict[str, list[dict]]:
        return self.store.face_origins_for_embeddings(embedding_ids, person_id=person_id)

    def proof_only_duplicate_candidates_for_review_face(self, review_id: str, face_id: str) -> list[dict]:
        review = self.store.get_photo_review(review_id)
        if review is None or review.status != "IN_PROGRESS":
            raise KeyError(f"Unknown active review: {review_id}")
        face = next((item for item in review.faces if item.face_id == face_id), None)
        if face is None or face.staged_face_type != "PENDING_ADDITION":
            raise KeyError(f"Unknown recognition review face: {face_id}")
        pending = self.store.get_pending_addition(face.staged_face_id)
        if pending is None:
            raise KeyError(f"Unknown staged face: {face.staged_face_id}")
        return self.store.proof_only_duplicate_candidates([pending.vector], self.config.medium_confidence)

    def proof_only_duplicate_candidates_for_init_faces(
        self, session_id: str, group_id: str, face_ids: list[str], *, review_id: str | None = None,
    ) -> list[dict]:
        if review_id:
            review = self.store.get_encounter_review(review_id)
            unresolved = {face["face_id"] for face in review["faces"] if face["decision"] in (None, "SKIP")}
            if review["session_id"] != session_id or review["phase"] != "IDENTITIES" or not set(face_ids).issubset(unresolved):
                raise ValueError("Select unresolved faces from the active Event")
            faces = [face for group in self.list_init_groups(session_id) for face in group.faces if face.init_face_id in face_ids]
        else:
            faces = self._selected_init_faces(session_id, group_id, face_ids)
        return self.store.proof_only_duplicate_candidates(
            [face.vector for face in faces], self.config.medium_confidence, review_id=review_id,
        )

    def rename_person(
        self, person_id: str, name: str, operation_id: str,
        *, actor: dict | None = None, source: str | None = None,
    ) -> PersonChange:
        person = self.get_person(person_id)
        if person is None:
            raise KeyError(f"Unknown person: {person_id}")
        metadata = person.metadata
        return self.update_person_profile(
            person_id, name,
            metadata.get("rank"), metadata.get("country"), metadata.get("importance"),
            str((actor or {}).get("display_name") or (actor or {}).get("username") or "SentriFace CLI"),
            tags=list(metadata.get("tags") or []), operation_id=operation_id,
            actor=actor, source=source or "cli.rename-person",
        )

    def update_person_profile(
        self,
        person_id: str,
        name: str,
        rank: str | None,
        country: str | None,
        importance: str | None,
        editor_name: str,
        tags: list[str] | None = None,
        *,
        operation_id: str,
        preserve_profile_fields: frozenset[str] = frozenset(),
        actor: dict | None = None,
        source: str | None = None,
    ) -> PersonChange:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_update_person_profile_ms"):
            return self.store.update_person_profile(
                person_id=person_id,
                name=name,
                rank=rank,
                preserve_profile_fields=preserve_profile_fields,
                country=country,
                importance=importance,
                editor_name=editor_name,
                tags=tags,
                operation_id=operation_id,
                actor=actor,
                source=source,
            )

    def list_person_changes(
        self,
        person_id: str,
        include_archived: bool = False,
        *,
        raw: bool = False,
    ) -> list[PersonChange]:
        person = (
            self.store.get_person(person_id, include_archived=True)
            if raw else self.store.get_effective_person(person_id)
        )
        if person is None:
            raise KeyError(f"Unknown person: {person_id}")
        with self.metrics.timer("db_list_person_changes_ms"):
            return (
                self.store.list_raw_person_changes(person_id)
                if raw else self.store.list_person_changes(person_id)
            )

    def update_person_notes(
        self, person_id: str, notes: str, expected_previous_notes: str,
        editor_name: str, operation_id: str, mentioned_person_ids: list[str] | None = None,
        actor: dict | None = None, source: str | None = None,
    ) -> tuple[bool, Person, PersonChange | None]:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_update_person_notes_ms"):
            return self.graph.update_person_notes(
                person_id, notes, expected_previous_notes, editor_name, operation_id,
                mentioned_person_ids, actor=actor, source=source,
            )

    def create_note(
        self, owner_person_id: str, content: str, operation_id: str, **values,
    ) -> Note:
        return self.graph.create_note(owner_person_id, content, operation_id, **values)

    def update_note(
        self, note_id: str, content: str, operation_id: str, **values,
    ) -> Note:
        return self.graph.update_note(note_id, content, operation_id, **values)

    def get_note(self, note_id: str, include_retired: bool = False) -> Note | None:
        return self.graph.get_note(note_id, include_retired)

    def get_person_note(
        self, person_id: str, include_retired: bool = False,
    ) -> Note | None:
        return self.graph.get_person_note(person_id, include_retired)

    def list_person_notes(
        self, person_id: str, *, raw: bool = False, include_retired: bool = False,
    ) -> list[Note]:
        return self.store.list_person_notes(
            person_id, raw=raw, include_retired=include_retired,
        )

    def list_note_revisions(self, note_id: str) -> list[NoteRevision]:
        return self.graph.list_note_revisions(note_id)

    def retire_note(self, note_id: str, operation_id: str, **values) -> Note:
        return self.graph.retire_note(note_id, operation_id, **values)

    def list_person_operations(
        self,
        person_id: str,
        include_archived: bool = False,
        *,
        raw: bool = False,
    ) -> list[dict]:
        person = (
            self.store.get_person(person_id, include_archived=True)
            if raw else self.store.get_effective_person(person_id)
        )
        if person is None:
            raise KeyError(f"Unknown person: {person_id}")
        with self.metrics.timer("db_list_person_operations_ms"):
            return (
                self.store.list_raw_person_operations(person_id)
                if raw else self.store.list_person_operations(person_id)
            )

    def list_person_associations(
        self,
        person_id: str,
        include_archived: bool = False,
        limit: int | None = None,
    ) -> list[PersonAssociation]:
        with self.metrics.timer("db_list_person_associations_ms"):
            return self.store.list_person_associations(
                person_id,
                include_archived=include_archived,
                limit=limit,
            )

    def get_person_graph_neighbors(self, person_id: str):
        return self.graph.get_person_neighbors(person_id)

    def get_global_graph_projection(self):
        """Return the normalized derived graph projection for read contracts."""
        return self.graph.get_global_projection()

    def get_graph_revision(self):
        return self.graph_reads.revision()

    def get_person_graph_read(self, person_id, filters=None):
        with self.metrics.timer("db_person_graph_read_ms"):
            return self.graph_reads.person_graph(person_id, filters)

    def get_world_graph_read(self, filters=None):
        with self.metrics.timer("db_world_graph_read_ms"):
            return self.graph_reads.world_graph(filters)

    def get_world_graph_v2_read(self, request=None, *, cancelled=None):
        with self.metrics.timer("db_world_graph_v2_read_ms"):
            return self.graph_reads.world_graph_v2(request, cancelled=cancelled)

    def get_person_operation(self, operation_id: str, operation_type: str) -> dict | None:
        return self.store.get_person_operation(operation_id, operation_type)

    def begin_operation(self, operation_type: str, **metadata) -> dict:
        return self.store.begin_operation(operation_type, **metadata)

    def mark_operation_committed(self, operation_id: str, details: dict | None = None) -> dict:
        return self.store.mark_operation_committed(operation_id, details)

    def mark_operation_failed(self, operation_id: str, details: dict | None = None) -> dict:
        return self.store.mark_operation_failed(operation_id, details)

    def mark_operation_rolled_back(self, operation_id: str, details: dict | None = None) -> dict:
        return self.store.mark_operation_rolled_back(operation_id, details)

    def mark_operation_reverted(self, operation_id: str, details: dict | None = None) -> dict:
        return self.store.mark_operation_reverted(operation_id, details)

    def get_operation(self, operation_id: str) -> dict | None:
        return self.store.get_operation(operation_id)

    def list_recent_operations(self, limit: int = 50) -> list[dict]:
        return self.store.list_recent_operations(limit)

    def create_observation(self, operation_id: str, **values) -> Observation:
        return self.store.create_observation(operation_id, **values)

    def get_observation(self, observation_id: str) -> Observation | None:
        return self.store.get_observation(observation_id)

    def correct_encounter(self, observation_id: str, operation_id: str, **values) -> dict:
        _require_mutation_context(operation_id, values.get("actor"))
        result = self.store.correct_encounter(observation_id, operation_id, **values)
        self._rebuild_index()
        return result

    def create_manual_association(self, first_person_id: str, second_person_id: str, operation_id: str, **values) -> dict:
        _require_mutation_context(operation_id, values.get("actor"))
        return self.store.create_manual_association(first_person_id, second_person_id, operation_id, **values)

    def retire_manual_association(self, evidence_id: str, operation_id: str, **values) -> dict:
        _require_mutation_context(operation_id, values.get("actor"))
        return self.store.retire_manual_association(evidence_id, operation_id, **values)

    def list_person_encounter_media(self, person_id: str) -> list[dict]:
        return self.store.list_person_encounter_media(person_id)

    def query_encounters(self, **filters) -> dict:
        return self.store.query_encounters(**filters)

    def find(self, query: str, *, cancelled=None, rank_country: bool = True) -> dict:
        return self.store.find(query, cancelled=cancelled, rank_country=rank_country)

    def get_encounter_read(self, observation_id: str, *, history_cursor: str = "") -> dict:
        return self.store.get_encounter_read(observation_id, history_cursor=history_cursor)

    def update_observation(
        self, observation_id: str, operation_id: str, **values,
    ) -> Observation:
        return self.store.update_observation(observation_id, operation_id, **values)

    def attach_observation_media(
        self, observation_id: str, media_id: str, operation_id: str, **values,
    ) -> ObservationMedia:
        return self.store.attach_observation_media(
            observation_id, media_id, operation_id, **values,
        )

    def add_observation_participant(
        self, observation_id: str, person_id: str, operation_id: str, **values,
    ) -> ObservationParticipant:
        return self.store.add_observation_participant(
            observation_id, person_id, operation_id, **values,
        )

    def remove_observation_participant(
        self, observation_id: str, person_id: str, operation_id: str, **values,
    ) -> dict:
        return self.store.remove_observation_participant(
            observation_id, person_id, operation_id, **values,
        )

    def list_observation_participants(
        self, observation_id: str,
    ) -> list[ObservationParticipant]:
        return self.store.list_observation_participants(observation_id)

    def list_raw_observation_participants(
        self, observation_id: str,
    ) -> list[ObservationParticipant]:
        return self.store.list_raw_observation_participants(observation_id)

    def list_effective_observation_participants(
        self, observation_id: str,
    ) -> list[ObservationParticipant]:
        return self.store.list_effective_observation_participants(observation_id)

    def list_observation_media(self, observation_id: str) -> list[ObservationMedia]:
        return self.store.list_observation_media(observation_id)

    def finalize_observation(
        self, observation_id: str, operation_id: str, **values,
    ) -> Observation:
        raise DomainWorkflowUnavailableError(
            "Observation finalisation is only available through complete_photo_review"
        )

    def create_photo_review(
        self, review_id: str, media_id: str, faces: list[dict], **values,
    ) -> PhotoReview:
        return self.graph.create_photo_review(review_id, media_id, faces, **values)

    def list_init_session_media(self, session_id: str) -> list[dict]:
        media = self.store.list_init_session_media(session_id)
        session = self.store.get_init_session(session_id)
        return self._with_uploaded_folders(media, session.source_path if session else None)

    def get_init_session_queue(self, session_id: str) -> dict:
        with self._attachment_scan_lock:
            queue, source_path = self.store.get_init_session_queue(session_id, scanning=session_id in self._attachment_scans)
        queue["media"] = self._with_uploaded_folders(queue["media"], source_path)
        return queue

    def _with_uploaded_folders(self, media: list[dict], source_path: str | None) -> list[dict]:
        folders = _uploaded_media_folders(Path(source_path), self.config.data_dir) if source_path else {}
        return [{**item, "source_folder": folders.get(item["media_path"], "")} for item in media]

    def set_init_media_excluded(self, session_id: str, media_id: str, excluded: bool) -> None:
        self.store.set_init_media_excluded(session_id, media_id, excluded)

    def set_init_session_quality_policy(self, session_id: str, quality_only: bool) -> None:
        self.store.set_init_session_quality_policy(session_id, quality_only)

    def plan_init_session_encounters(self, session_id: str, media_groups: list[list[str]], **values) -> list[dict]:
        with self._attachment_scan_lock:
            if session_id in self._attachment_scans:
                raise ValueError("Wait for the attachment scan to finish before reviewing photos.")
            self.store.plan_init_session_encounters(session_id, media_groups, **values)
        self._regroup_pending_init_session(session_id)
        return self.store.list_init_session_encounter_reviews(session_id)

    def replan_init_session_encounters(self, session_id, media_groups, **values):
        with self._attachment_scan_lock:
            if session_id in self._attachment_scans:
                raise ValueError("Wait for the attachment scan to finish before reviewing photos.")
            faces = [face for group in self.store.list_init_groups(session_id) for face in group.faces]
            matches = self._matches_for_init_faces(faces)
            return self.store.replan_init_session_encounters(
                session_id, media_groups, **values,
                cluster_faces=lambda members: _assign_groups(
                    members, threshold=self.config.high_confidence,
                    medium_threshold=self.config.medium_confidence,
                    possible_threshold=self._queue_possible_threshold(), matches_by_face_id=matches,
                ),
            )

    def skip_encounter_identity_group(self, review_id: str, group_id: str) -> int:
        review = self.store.get_encounter_review(review_id)
        if review["status"] != "IN_PROGRESS" or review["phase"] != "IDENTITIES":
            raise ValueError("Only an active identity group can be skipped for now")
        unresolved_ids = {face["face_id"] for face in review["faces"] if face["decision"] in (None, "SKIP")}
        group = self._get_init_group(review["session_id"], group_id)
        if group.status != "pending" or not any(face.init_face_id in unresolved_ids for face in group.faces):
            raise ValueError("This identity group is not pending")
        self.store.mark_init_group_status(review["session_id"], group_id, "skipped", review_id=review_id,
                                          expected_review_revision=review["revision"])
        return self.resume_deferred_encounter_groups(review_id)

    def resume_deferred_encounter_groups(self, review_id: str) -> int:
        review = self.store.get_encounter_review(review_id)
        if review["status"] != "IN_PROGRESS" or review["phase"] != "IDENTITIES":
            return 0
        unresolved_ids = {face["face_id"] for face in review["faces"] if face["decision"] in (None, "SKIP")}
        groups = self.store.list_init_groups(review["session_id"])
        pending = [group for group in groups if group.status == "pending" and any(
            face.init_face_id in unresolved_ids for face in group.faces
        )]
        if pending:
            return 0
        deferred = [group for group in groups if group.status == "skipped" and any(
            face.init_face_id in unresolved_ids for face in group.faces
        )]
        for group in deferred:
            self.store.mark_init_group_status(review["session_id"], group.group_id, "pending")
        return len(deferred)

    def list_init_session_encounter_reviews(self, session_id: str) -> list[dict]:
        return self.store.list_init_session_encounter_reviews(session_id)

    def get_encounter_review(self, review_id: str) -> dict:
        return self.store.get_encounter_review(review_id)

    def draft_matches_for_init_group(self, group: InitGroup, review_id: str) -> list[dict]:
        """Compatibility read for draft-created candidates in the combined view."""
        return [item for item in self.encounter_matches_for_init_group(group, review_id) if item["draft_created"]]

    def encounter_matches_for_init_group(self, group: InitGroup, review_id: str, *, limit: bool = True) -> list[dict]:
        """Rank canonical committed + accepted active-draft references together, transiently."""
        session = self.store.get_init_session(group.session_id)
        quality_only = session.quality_only if session else True
        current_ids = {face.init_face_id for face in group.faces}
        references = [item for item in self.store.list_encounter_draft_references(review_id) if item["face_id"] not in current_ids]
        for record in self.store.list_embeddings():
            person = self.get_person(record.person_id)
            if person is None:
                continue
            references.append({"key": record.person_id, "person_id": record.person_id, "draft_created": False,
                               "name": person.name, "metadata": person.metadata, "vector": record.vector,
                               "recognition_state": record.recognition_state, "image": record.crop_path or record.source_image})
        by_key = {}
        for reference in references:
            by_key.setdefault((reference["draft_created"], reference["key"]), []).append(reference)
        exclusions = self.excluded_person_ids_for_init_faces(group.session_id, list(current_ids))
        candidates = []
        for (draft_created, key), samples in by_key.items():
            has_good = any(sample["recognition_state"] == "GOOD" for sample in samples)
            eligible = [sample for sample in samples if sample["recognition_state"] != "PROOF_ONLY"
                        and (not quality_only or sample["recognition_state"] == "GOOD" or not has_good)]
            if not eligible:
                continue
            allowed_faces = [face for face in group.faces if draft_created or key not in exclusions.get(face.init_face_id, set())]
            if not allowed_faces:
                continue
            best = max(eligible, key=lambda sample: max(_cosine(face.vector, sample["vector"]) for face in allowed_faces))
            score = max(_cosine(face.vector, best["vector"]) for face in allowed_faces)
            if score <= 0:
                continue
            candidates.append({"person_id": f"draft:{key}" if draft_created else key,
                               "draft_person_key": key if draft_created else None, "draft_created": draft_created,
                               "draft": draft_created, "name": best["name"], "metadata": best["metadata"],
                               "representative_image": best["image"], "score": score})
        ranked = sorted(candidates, key=lambda item: (-item["score"], item["person_id"]))
        return ranked[:self.config.top_k] if limit else ranked

    def set_photo_review_face_decisions(self, review_id: str, decisions: list[dict], **values):
        result = self.store.set_photo_review_face_decisions(
            review_id, decisions, proof_only_duplicate_threshold=self.config.medium_confidence, **values,
        )
        self.resume_deferred_encounter_groups(review_id)
        return result

    def save_encounter_review_event(self, review_id: str, event_details: dict, *, expected_review_revision=None, session_id=None) -> dict:
        return self.store.save_encounter_review_event(
            review_id, event_details, expected_review_revision=expected_review_revision, session_id=session_id,
        )

    def complete_encounter_identity_review(self, review_id: str) -> dict:
        return self.store.complete_encounter_identity_review(review_id)

    def set_encounter_relation_decision(
        self, review_id: str, first_ref: str, second_ref: str, disposition: str,
    ) -> dict:
        return self.store.set_encounter_relation_decision(review_id, first_ref, second_ref, disposition)

    def complete_encounter_review(self, review_id: str, operation_id: str, **values) -> dict:
        review = self.store.get_encounter_review(review_id)
        result = self.complete_photo_review(review_id, operation_id, **values)
        session_id = review["session_id"]
        if session_id:
            try:
                session = self.store.get_init_session(session_id)
                if session and session.status == "closed":
                    self.discard_init_session(session_id)
                elif session:
                    self._regroup_pending_init_session(session_id)
            except KeyError:
                pass
        return result

    def set_photo_review_face_decision(
        self, review_id: str, face_id: str, decision: str, **values,
    ) -> PhotoReview:
        result = self.graph.set_photo_review_face_decision(
            review_id, face_id, decision, **values,
        )
        self.resume_deferred_encounter_groups(review_id)
        return result

    def get_photo_review(self, review_id: str) -> PhotoReview | None:
        return self.graph.get_photo_review(review_id)

    def cancel_photo_review(self, review_id: str) -> PhotoReview:
        staged = self.graph.get_photo_review(review_id)
        if staged and staged.source == "reference-only":
            self.cancel_reference_review(review_id)
            return self.graph.get_photo_review(review_id)
        review = self.store.get_encounter_review(review_id)
        result = self.graph.cancel_photo_review(review_id)
        if review["session_id"]:
            self.resume_skipped_init_groups(review["session_id"])
            self._regroup_pending_init_session(review["session_id"])
        return result

    def complete_photo_review(
        self, review_id: str, operation_id: str, **values,
    ) -> dict:
        _require_mutation_context(operation_id, values.get("actor"))
        result = self.graph.complete_photo_review(
            review_id, operation_id,
            proof_only_duplicate_threshold=self.config.medium_confidence,
            **values,
        )
        self._rebuild_index()
        return result

    def correct_observation_identity(
        self, observation_id: str, from_person_id: str, to_person_id: str,
        operation_id: str, **values,
    ) -> dict:
        _require_mutation_context(operation_id, values.get("actor"))
        return self.corrections.correct_observation_identity(
            observation_id, from_person_id, to_person_id, operation_id, **values,
        )

    def add_face_to_person(
        self, review_id: str, person_id: str, operation_id: str, **values,
    ) -> dict:
        _require_mutation_context(operation_id, values.get("actor"))
        result = self.corrections.add_face_to_person(
            review_id, person_id, operation_id, **values,
        )
        self._rebuild_index()
        return result

    def list_observations_for_person(self, person_id: str) -> list[Observation]:
        return self.store.list_observations_for_person(person_id)

    def list_raw_observations_for_person(self, person_id: str) -> list[Observation]:
        return self.store.list_raw_observations_for_person(person_id)

    def list_observations_for_media(self, media_id: str) -> list[Observation]:
        return self.store.list_observations_for_media(media_id)

    def get_embedding_lifecycle(self, embedding_id: str) -> dict | None:
        return self.store.get_embedding_lifecycle(embedding_id)

    def get_person_lifecycle(self, person_id: str) -> dict | None:
        return self.store.get_person_lifecycle(person_id)

    def resolve_canonical_person_id(self, person_id: str) -> str:
        return self.store.resolve_canonical_person_id(person_id)

    def list_historical_persons(self) -> list[PersonSummary]:
        return self.store.list_historical_persons()

    def list_recognition_details_for_person(
        self,
        person_id: str,
        include_archived: bool = False,
        *,
        raw: bool = False,
    ):
        person = (
            self.store.get_person(person_id, include_archived=True)
            if raw else self.store.get_effective_person(person_id)
        )
        if person is None:
            raise KeyError(f"Unknown person: {person_id}")
        with self.metrics.timer("db_list_recognition_details_for_person_ms"):
            return (
                self.store.list_raw_recognition_details_for_person(person_id)
                if raw else self.store.list_recognition_details_for_person(person_id)
            )

    def archive_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_delete_person_ms"):
            result = self.store.archive_person(person_id, operation_id, actor, source)
        self._rebuild_index()
        return result

    def restore_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_restore_person_ms"):
            result = self.store.restore_person(person_id, operation_id, actor, source)
        self._rebuild_index()
        return result

    def prepare_restore_archived_canonical_survivor(
        self, survivor_person_id: str,
    ) -> ArchivedCanonicalSurvivorRepairPrecondition:
        return self.structured_repairs.prepare_restore_archived_canonical_survivor(
            survivor_person_id,
        )

    def repair_archived_canonical_survivor(
        self,
        precondition: ArchivedCanonicalSurvivorRepairPrecondition,
        operation_id: str,
        *,
        actor: dict,
        reason: str,
        source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        return self.structured_repairs.restore_archived_canonical_survivor(
            precondition,
            operation_id,
            actor=actor,
            reason=reason,
            source=source,
        )

    def prepare_note_reference_reconciliation(
        self, note_id: str, referenced_person_id: str,
    ) -> NoteReferenceReconciliationPrecondition:
        return self.structured_repairs.prepare_note_reference_reconciliation(
            note_id, referenced_person_id,
        )

    def repair_note_reference_state(
        self,
        precondition: NoteReferenceReconciliationPrecondition,
        operation_id: str,
        *,
        actor: dict,
        reason: str,
        source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        return self.structured_repairs.reconcile_note_reference_state(
            precondition,
            operation_id,
            actor=actor,
            reason=reason,
            source=source,
        )

    def soft_delete_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_purge_person_ms"):
            result = self.store.soft_delete_person(person_id, operation_id, actor, source)
        self._rebuild_index()
        return result

    def permanently_delete_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_purge_person_ms"):
            result = self.store.permanently_delete_person(person_id, operation_id, actor, source)
        self._rebuild_index()
        return result

    def set_canonical_person_id(
        self,
        person_id: str,
        canonical_person_id: str,
        operation_id: str,
        actor: dict | None = None,
        source: str | None = None,
    ) -> dict:
        raise DomainWorkflowUnavailableError(
            "Canonical identity mapping is temporarily unavailable until P8 merge support"
        )

    def delete_embedding(
        self, embedding_id: str, operation_id: str | None = None,
        *, actor: dict | None = None, source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_soft_delete_embedding_ms"):
            result = self.store.delete_embedding(
                embedding_id, operation_id or str(uuid.uuid4()), actor, source,
            )
        self._rebuild_index()
        return result

    def list_deleted_embeddings(self) -> list[dict]:
        with self.metrics.timer("db_list_deleted_embeddings_ms"):
            return self.store.list_deleted_embeddings()

    def restore_deleted_embedding(
        self,
        embedding_id: str,
        operation_id: str | None = None,
        *, actor: dict | None = None, source: str | None = None,
        undo_delete_operation_id: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        with self.metrics.timer("db_restore_deleted_embedding_ms"):
            result = self.store.restore_deleted_embedding(
                embedding_id,
                operation_id or str(uuid.uuid4()),
                actor,
                source,
                undo_delete_operation_id=undo_delete_operation_id,
            )
        self._rebuild_index()
        return result

    def permanently_delete_embedding(
        self,
        embedding_id: str,
        operation_id: str | None = None,
        *, actor: dict | None = None, source: str | None = None,
    ) -> dict:
        lifecycle = self.store.get_embedding_lifecycle(embedding_id)
        journal = self.cleanup.schedule(
            (
                lifecycle.get("source_image") if lifecycle else None,
                lifecycle.get("crop_path") if lifecycle else None,
            ),
            f"purge-embedding-{embedding_id}",
        )
        with self.metrics.timer("db_purge_deleted_embedding_ms"):
            result = self.store.permanently_delete_embedding(
                embedding_id,
                operation_id or str(uuid.uuid4()),
                actor,
                source,
            )
        self._rebuild_index()
        self.cleanup.run(journal, self.store.list_all_file_references)
        return result

    def list_expired_deleted_embedding_ids(self, now: str | None = None) -> list[str]:
        return self.store.list_expired_deleted_embedding_ids(now)

    def purge_expired_deleted_embeddings(
        self,
        embedding_ids: list[str],
        operation_id: str,
        now: str | None = None,
        *, actor: dict | None = None, source: str | None = None,
    ) -> dict:
        lifecycles = [self.store.get_embedding_lifecycle(item) for item in embedding_ids]
        journal = self.cleanup.schedule(
            (
                path
                for lifecycle in lifecycles
                if lifecycle
                for path in (lifecycle.get("source_image"), lifecycle.get("crop_path"))
            ),
            f"purge-expired-{operation_id}",
        )
        with self.metrics.timer("db_purge_expired_embeddings_ms"):
            result = self.store.purge_expired_deleted_embeddings(
                embedding_ids,
                operation_id,
                now,
                actor,
                source,
            )
        self._rebuild_index()
        self.cleanup.run(journal, self.store.list_all_file_references)
        return result

    def preview_move_embedding(self, embedding_id: str, person_id: str) -> dict:
        return self.store.preview_move_face(embedding_id, person_id)

    def move_embedding(
        self,
        embedding_id: str,
        person_id: str,
        operation_id: str | None = None,
        *, actor: dict | None = None, source: str | None = None,
        relation_resolution: dict | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        result = self.corrections.move_face(
            embedding_id,
            person_id,
            operation_id or str(uuid.uuid4()),
            actor=actor,
            source=source,
            relation_resolution=relation_resolution,
        )
        self._rebuild_index()
        return result

    def list_corrections_for_observation(self, observation_id: str):
        return self.corrections.list_corrections_for_observation(observation_id)

    def list_corrections_for_embedding(self, embedding_id: str):
        return self.corrections.list_corrections_for_embedding(embedding_id)

    def merge_persons(
        self,
        source_person_id: str,
        target_person_id: str,
        operation_id: str | None = None,
        *,
        preserve_rank_country: bool = False,
        conflict_resolutions: list[dict] | dict[str, dict | str] | None = None,
        actor: dict | None = None,
        source: str | None = None,
        reason: str | None = None,
        context: dict | None = None,
        failure_injector: Callable[[str], None] | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        service = getattr(self, "merges", None) or IdentityMergeService(
            self.store,
            publish_index=self._publish_merge_index if hasattr(self, "index") else None,
            reconcile_index=self._rebuild_index if hasattr(self, "index") else None,
        )
        return service.execute(
            source_person_id,
            target_person_id,
            operation_id or str(uuid.uuid4()),
            conflict_resolutions=conflict_resolutions,
            preserve_rank_country=preserve_rank_country,
            actor=actor,
            source=source,
            reason=reason,
            context=context,
            failure_injector=failure_injector,
        )

    def preview_merge_persons(
        self, source_person_id: str, target_person_id: str,
    ) -> dict:
        service = getattr(self, "merges", None) or IdentityMergeService(self.store)
        return service.preview(source_person_id, target_person_id)

    def undo_merge_persons(self, merge_operation_id: str, operation_id: str) -> dict:
        raise DomainWorkflowUnavailableError(
            "Merge undo is not exposed in P8-B"
        )

    def _legacy_merge_persons_for_compatibility(
        self,
        source_person_id: str,
        target_person_id: str,
        operation_id: str | None = None,
    ) -> dict:
        result = self.store._legacy_merge_persons(
            source_person_id, target_person_id, operation_id or str(uuid.uuid4()),
        )
        self._rebuild_index()
        return result

    def _legacy_undo_merge_persons_for_compatibility(
        self, merge_operation_id: str, operation_id: str,
    ) -> dict:
        result = self.store._legacy_undo_merge_persons(merge_operation_id, operation_id)
        self._rebuild_index()
        return result

    def update_person_preferences(
        self,
        person_id: str,
        operation_id: str,
        favorite: bool | None = None,
        representative_embedding_id: str | None = None,
        *, actor: dict | None = None, source: str | None = None,
    ) -> dict:
        _require_mutation_context(operation_id, actor)
        return self.store.update_person_preferences(
            person_id=person_id,
            operation_id=operation_id,
            favorite=favorite,
            representative_embedding_id=representative_embedding_id,
            actor=actor,
            source=source,
        )

    def backup_database(self, target_path: Path) -> None:
        with self.metrics.timer("db_backup_ms"):
            self.store.backup_to(target_path)

    def discard_prepared_addition(self, pending: PendingAddition) -> None:
        journal = self.cleanup.schedule(
            (pending.source_image, pending.face.crop_path),
            f"discard-prepared-{pending.pending_id}",
        )
        try:
            self.store.delete_pending_addition(pending.pending_id)
        finally:
            self.cleanup.run(journal, self.store.list_all_file_references)
    def reject_pending_addition(self, pending_id: str) -> None:
        pending = self.store.get_pending_addition(pending_id)
        journal = self.cleanup.schedule(
            (pending.source_image, pending.face.crop_path) if pending else (),
            f"reject-pending-{pending_id}",
        )
        with self.metrics.timer("db_delete_pending_ms"):
            self.store.delete_pending_addition(pending_id)
        self.cleanup.run(journal, self.store.list_all_file_references)
    def create_init_session(
        self,
        source_path: Path,
        allow_bad_quality: bool = False,
    ) -> InitSession:
        return self._create_init_session(source_path, allow_bad_quality).session

    def create_queue_session(
        self,
        source_path: Path,
        allow_bad_quality: bool = False,
        progress_callback: Callable[[dict], None] | None = None,
        cancel_check: Callable[[], bool] | None = None,
        quality_only: bool = True,
        target_observation_id: str | None = None,
        expected_revision: str | None = None,
        session_id: str | None = None,
    ) -> "QueueSessionResult":
        return self._create_init_session(
            source_path,
            allow_bad_quality,
            progress_callback=progress_callback,
            cancel_check=cancel_check,
            quality_only=quality_only,
            target_observation_id=target_observation_id,
            expected_revision=expected_revision,
            session_id=session_id,
        )

    def _create_init_session(
        self,
        source_path: Path,
        allow_bad_quality: bool = False,
        progress_callback: Callable[[dict], None] | None = None,
        cancel_check: Callable[[], bool] | None = None,
        quality_only: bool = True,
        target_observation_id: str | None = None,
        expected_revision: str | None = None,
        session_id: str | None = None,
    ) -> "QueueSessionResult":
        def report(**payload) -> None:
            if progress_callback:
                progress_callback(payload)

        with self.metrics.timer("total_init_scan_ms"):
            with self.metrics.timer("db_create_init_session_ms"), self._attachment_scan_lock:
                retry_media = None
                if session_id:
                    previous = self.store.get_init_session(session_id)
                    if previous is None or previous.target_observation_id != target_observation_id:
                        raise ValueError("A scan retry must retain its target Event")
                    quality_only = previous.quality_only
                    retry_media = [Path(item["media_path"]) for item in self.store.list_init_session_media(session_id)]
                    if not retry_media:
                        # Admission can fail before any media is retained (for example Reference
                        # Only material); revalidate the draft's own staged upload instead.
                        retained_source = Path(previous.source_path or "")
                        if not previous.source_path or not retained_source.exists():
                            raise ValueError("The photos for this Attach Media draft are no longer available. Cancel it and attach the photos again.")
                        retry_media = _iter_images(retained_source)
                    session = self.store.retry_targeted_scan(session_id)
                else:
                    session = self.store.create_init_session(str(source_path), quality_only=quality_only,
                        target_observation_id=target_observation_id, expected_revision=expected_revision)
                if session.target_observation_id:
                    self._attachment_scans.add(session.session_id)

            def cancellation_checkpoint(phase: str) -> None:
                if cancel_check is not None and cancel_check():
                    report(
                        phase="cancelling",
                        status="cancelling",
                        session_id=session.session_id,
                        cancellation_phase=phase,
                    )
                    raise QueueCancellationError(session.session_id, phase)

            try:
                cancellation_checkpoint("discovering_images")
                image_paths = retry_media if retry_media is not None else _iter_images(source_path, cancellation_checkpoint)
                for path in image_paths:
                    self.store.validate_encounter_media(str(path))
                if session.target_observation_id:
                    self.store.save_init_session_media(session.session_id,
                        [_canonical_source_path(path, self.config.data_dir) for path in image_paths])
                self.metrics.increment("images_scanned", len(image_paths))
                report(
                    phase="detecting",
                    session_id=session.session_id,
                    total_images=len(image_paths),
                    images_scanned=0,
                    faces_detected=0,
                    embeddings_generated=0,
                    groups=0,
                )
                init_faces: list[InitFace] = []
                scanned_media_paths: list[str] = []
                seen_media_ids: set[str] = set()
                embeddings_generated = 0
                invalid_images: list[str] = []
                for image_index, image_path in enumerate(image_paths, start=1):
                    cancellation_checkpoint("before_image")
                    canonical_source = _canonical_source_path(image_path, self.config.data_dir)
                    media_identity = media_content_identity(canonical_source)
                    if media_identity in seen_media_ids:
                        # Queue upload hard links may contain the same exact asset twice.
                        # Keep one media membership and one set of staged detections.
                        continue
                    try:
                        with self.metrics.timer("image_load_ms"):
                            image = load_bgr_image(image_path, self.config.storage_key)
                    except InputImageError:
                        invalid_images.append(str(image_path))
                        self.metrics.increment("images_rejected")
                        report(
                            phase="detecting",
                            session_id=session.session_id,
                            total_images=len(image_paths),
                            images_scanned=image_index,
                            invalid_images=len(invalid_images),
                            faces_detected=len(init_faces),
                            embeddings_generated=embeddings_generated,
                            groups=0,
                        )
                        continue
                    seen_media_ids.add(media_identity)
                    scanned_media_paths.append(canonical_source)
                    cancellation_checkpoint("before_detection")
                    with self.metrics.timer("detect_ms"):
                        faces = self.detector.detect(image_path)
                    cancellation_checkpoint("after_detection")
                    self.metrics.increment("faces_detected", len(faces))
                    for face in faces:
                        cancellation_checkpoint("before_face")
                        with self.metrics.timer("quality_ms"):
                            quality = self.quality.evaluate(image, face)
                        self.metrics.increment(f"quality_{quality.status.value}")
                        if quality.status == QualityStatus.BAD and not allow_bad_quality:
                            self.metrics.increment("faces_rejected")
                            continue
                        cancellation_checkpoint("before_embedding")
                        with self.metrics.timer("embed_ms"):
                            vector = self._encode_embedding(image_path, face)
                        cancellation_checkpoint("after_embedding")
                        embeddings_generated += 1
                        self.metrics.increment("faces_accepted")
                        init_face_id = str(uuid.uuid4())
                        with self.metrics.timer("crop_save_ms"):
                            crop_path = save_face_crop(
                                image,
                                face,
                                self.config.face_dir / "init" / session.session_id / f"{init_face_id}.jpg",
                                storage_key=self.config.storage_key,
                            )
                        init_faces.append(
                            InitFace(
                                init_face_id=init_face_id,
                                session_id=session.session_id,
                                group_id="unassigned",
                                source_image=canonical_source,
                                face=_with_crop_path(face, crop_path),
                                vector=vector,
                                quality=quality,
                            )
                        )
                        cancellation_checkpoint("after_face")
                    report(
                        phase="detecting" if image_index < len(image_paths) else "matching",
                        session_id=session.session_id,
                        total_images=len(image_paths),
                        images_scanned=image_index,
                        faces_detected=len(init_faces),
                        embeddings_generated=embeddings_generated,
                        groups=0,
                    )
                cancellation_checkpoint("before_matching")
                report(
                    phase="matching",
                    session_id=session.session_id,
                    total_images=len(image_paths),
                    images_scanned=len(image_paths),
                    faces_detected=len(init_faces),
                    embeddings_generated=embeddings_generated,
                    groups=0,
                )
                matches_by_face_id: dict[str, list[PersonMatch]] = {}
                with self.metrics.timer("search_ms"):
                    for face in init_faces:
                        cancellation_checkpoint("matching_face")
                        matches_by_face_id[face.init_face_id] = self._search_unique_people(
                            face.vector, quality_only=quality_only,
                        )
                cancellation_checkpoint("before_clustering")
                report(
                    phase="clustering",
                    session_id=session.session_id,
                    total_images=len(image_paths),
                    images_scanned=len(image_paths),
                    faces_detected=len(init_faces),
                    embeddings_generated=embeddings_generated,
                    groups=0,
                )
                with self.metrics.timer("cluster_ms"):
                    grouped = _assign_groups(
                        init_faces,
                        threshold=self.config.high_confidence,
                        medium_threshold=self.config.medium_confidence,
                        possible_threshold=self._queue_possible_threshold(),
                        matches_by_face_id=matches_by_face_id,
                    )
                cancellation_checkpoint("after_clustering")
                group_count = len({face.group_id for face in grouped})
                self.metrics.increment("init_groups", group_count)
                report(
                    phase="preparing",
                    session_id=session.session_id,
                    total_images=len(image_paths),
                    images_scanned=len(image_paths),
                    faces_detected=len(init_faces),
                    embeddings_generated=embeddings_generated,
                    groups=group_count,
                )
                cancellation_checkpoint("before_save")
                if session.target_observation_id and not scanned_media_paths:
                    raise ValueError("None of the selected photos could be read. Cancel this Attach Media draft or retry it.")
                with self.metrics.timer("db_save_init_faces_ms"):
                    self.store.save_init_session_media(session.session_id, scanned_media_paths)
                    self.store.save_init_faces(grouped)
                    if session.target_observation_id:
                        self.store.finish_targeted_scan(session.session_id, scanned_media_paths)
                cancellation_checkpoint("after_save")
                report(
                    phase="done",
                    session_id=session.session_id,
                    total_images=len(image_paths),
                    images_scanned=len(image_paths),
                    faces_detected=len(init_faces),
                    embeddings_generated=embeddings_generated,
                    groups=group_count,
                    invalid_images=len(invalid_images),
                )
                return QueueSessionResult(
                    session=session,
                    groups=_groups_from_faces(session.session_id, grouped),
                    matches_by_face_id=matches_by_face_id,
                    invalid_images=invalid_images,
                    media_paths=scanned_media_paths,
                )
            except QueueCancellationError:
                try:
                    self.discard_init_session(session.session_id)
                finally:
                    raise
            except Exception:
                try:
                    if session.target_observation_id:
                        self.store.mark_targeted_scan_failed(session.session_id)
                    else:
                        self.discard_init_session(session.session_id)
                finally:
                    raise
            finally:
                if session.target_observation_id:
                    with self._attachment_scan_lock:
                        self._attachment_scans.discard(session.session_id)

    def list_init_groups(self, session_id: str) -> list[InitGroup]:
        with self.metrics.timer("db_get_init_session_ms"):
            session = self.store.get_init_session(session_id)
        if session is None:
            raise KeyError(f"Unknown init session: {session_id}")
        with self.metrics.timer("db_list_init_groups_ms"):
            return self.store.list_init_groups(session_id)

    def list_init_sessions(self) -> list[InitSession]:
        with self.metrics.timer("db_list_init_sessions_ms"):
            return self.store.list_init_sessions()

    def discard_queue_session(self, session_id: str, *, dismiss_attachment: bool) -> None:
        with self._attachment_scan_lock:
            if session_id in self._attachment_scans:
                raise ValueError("This attachment is still preparing. Wait for it to finish or stop processing.")
            self.discard_init_session(session_id, dismiss_attachment=dismiss_attachment)

    def discard_init_session(
        self, session_id: str, *, delete_files: bool = True, dismiss_attachment: bool = False,
    ) -> None:
        session = self.store.get_init_session(session_id)
        if session is None:
            raise KeyError(f"Unknown init session: {session_id}")
        cleanup_paths: list[str | Path] = [self.config.face_dir / "init" / session_id]
        if session.target_observation_id:
            cleanup_paths.extend(item["media_path"] for item in self.store.list_init_session_media(session_id))
            source_path = Path(session.source_path).resolve()
            batch_root = (self.config.data_dir / "uploads" / "batches").resolve()
            # Restore reanchors scans to the shared media directory. Ownership
            # of one Attach draft never authorizes recursively sweeping it.
            if source_path.is_file() or batch_root in source_path.parents:
                if not (dismiss_attachment and source_path.is_dir() and self._queue_source_is_shared(session_id, source_path)):
                    cleanup_paths.append(source_path)
        else:
            cleanup_paths.append(session.source_path)
        journal = self.cleanup.schedule(
            cleanup_paths,
            f"discard-init-session-{session_id}",
        ) if delete_files else None
        with self.metrics.timer("db_delete_init_session_ms"):
            try:
                if dismiss_attachment:
                    self.store.delete_init_session(session_id, dismiss_attachment=True)
                else:
                    self.store.delete_init_session(session_id)
            except (KeyError, ValueError):
                if dismiss_attachment and journal:
                    journal.unlink(missing_ok=True)
                raise
        self.cleanup.run(journal, self.store.list_all_file_references)

    def _queue_source_is_shared(self, session_id: str, path: Path) -> bool:
        """Preserve a batch another live scan may still be reading before staging."""
        for session in self.store.list_init_sessions():
            if session.session_id == session_id:
                continue
            source = Path(session.source_path).resolve()
            if path == source or path in source.parents or source in path.parents:
                return True
        return False

    def _remove_managed_queue_path(self, path: Path, protected_paths: set[Path]) -> None:
        resolved = path.resolve()
        managed_roots = [
            (self.config.data_dir / "uploads").resolve(),
            (self.config.face_dir / "init").resolve(),
        ]
        if not any(resolved == root or root in resolved.parents for root in managed_roots):
            return
        if resolved.is_dir():
            for child in sorted(resolved.rglob("*"), key=lambda item: len(item.parts), reverse=True):
                if child.is_file() and child.resolve() not in protected_paths:
                    child.unlink()
                elif child.is_dir():
                    try:
                        child.rmdir()
                    except OSError:
                        pass
            try:
                resolved.rmdir()
            except OSError:
                pass
        elif resolved.exists() and resolved not in protected_paths:
            resolved.unlink()

    def get_init_group(self, session_id: str, group_id: str) -> InitGroup:
        return self._get_init_group(session_id, group_id)

    def refresh_init_groups(self, session_id: str) -> list[InitGroup]:
        self.list_init_groups(session_id)
        active = next((review for review in self.store.list_init_session_encounter_reviews(session_id)
                       if review["status"] == "IN_PROGRESS" and review["phase"] == "IDENTITIES"), None)
        if active is not None:
            self.resume_deferred_encounter_groups(active["review_id"])
        self._regroup_pending_init_session(session_id)
        return self.list_init_groups(session_id)

    def confirm_init_faces(
        self,
        session_id: str,
        group_id: str,
        init_face_ids: list[str],
        name: str,
        operation_id: str,
        notes: str = "",
        mentioned_person_ids: list[str] | None = None,
        recognition_detail: dict | None = None,
        quality_choices: dict[str, str] | None = None,
        actor: dict | None = None,
        rank_country: bool | None = None,
    ) -> tuple[str, list[dict]]:
        _require_mutation_context(operation_id, actor)
        result = self._complete_queue_face_review(
            session_id, group_id, init_face_ids, operation_id,
            name=name, notes=notes, mentioned_person_ids=mentioned_person_ids,
            recognition_detail=recognition_detail, quality_choices=quality_choices,
            actor=actor, rank_country=rank_country,
        )
        return str(result["created_person_ids"][0]), list(result["accepted"])

    def confirm_init_faces_existing(
        self,
        session_id: str,
        group_id: str,
        init_face_ids: list[str],
        person_id: str,
        operation_id: str,
        notes: str = "",
        mentioned_person_ids: list[str] | None = None,
        recognition_detail: dict | None = None,
        quality_choices: dict[str, str] | None = None,
        actor: dict | None = None,
        rank_country: bool | None = None,
    ) -> list[dict]:
        _require_mutation_context(operation_id, actor)
        result = self._complete_queue_face_review(
            session_id, group_id, init_face_ids, operation_id,
            person_id=person_id, notes=notes,
            mentioned_person_ids=mentioned_person_ids,
            recognition_detail=recognition_detail, quality_choices=quality_choices,
            actor=actor, rank_country=rank_country,
        )
        return list(result["accepted"])

    def _complete_queue_face_review(
        self,
        session_id: str,
        group_id: str,
        init_face_ids: list[str],
        operation_id: str,
        *,
        person_id: str | None = None,
        name: str | None = None,
        notes: str = "",
        mentioned_person_ids: list[str] | None = None,
        recognition_detail: dict | None = None,
        quality_choices: dict[str, str] | None = None,
        actor: dict | None = None,
        rank_country: bool | None = None,
    ) -> dict:
        existing = self.store.get_operation(operation_id)
        if existing and existing.get("operation_type") == "review.complete" and existing.get("status") == "COMMITTED":
            history = existing.get("status_history") or []
            result = dict(history[-1].get("details") or {}) if history else {}
        else:
            faces = self._selected_init_faces(session_id, group_id, init_face_ids)
            review_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"sentriface:queue-review:{operation_id}"))
            review = self.graph.get_photo_review(review_id)
            if review is None:
                first_path = faces[0].source_image
                self.graph.create_photo_review(
                    review_id,
                    Path(first_path).name,
                    [
                        {
                            "face_id": face.init_face_id,
                            "staged_face_type": "INIT_FACE",
                            "staged_face_id": face.init_face_id,
                        }
                        for face in faces
                    ],
                    media_path=first_path,
                    source="queue",
                )
                profile_fields = ("importance", "added_by")
                if rank_country is not False:
                    profile_fields += ("rank", "country")
                metadata = {key: (recognition_detail or {}).get(key, "") for key in profile_fields}
                for face in faces:
                    self.graph.set_photo_review_face_decision(
                        review_id,
                        face.init_face_id,
                        "ACCEPT_EXISTING_PERSON" if person_id else "ACCEPT_NEW_PERSON",
                        person_id=person_id,
                        new_person_key="queue-group-person" if not person_id else None,
                        new_person_name=name,
                        new_person_metadata=metadata if not person_id else None,
                        rank_country=rank_country,
                        notes=notes,
                        mentioned_person_ids=mentioned_person_ids,
                        recognition_detail={
                            **(recognition_detail or {}),
                            "embedding_state": (quality_choices or {}).get(face.init_face_id, "PROOF_ONLY"),
                            "image_id": Path(face.source_image).name,
                            "image_path": face.source_image,
                        },
                    )
            result = self.graph.complete_photo_review(
                review_id, operation_id, source="queue", actor=actor,
                proof_only_duplicate_threshold=self.config.medium_confidence,
                rank_country=rank_country,
            )
        result["accepted"] = [
            {
                "face_id": face_id,
                "embedding_id": embedding_id,
                "duplicate": embedding_id not in result.get("embedding_ids", []),
                "image_id": Path(result.get("face_media", {}).get(face_id, "")).name,
                "image_path": result.get("face_media", {}).get(face_id, ""),
            }
            for face_id, embedding_id in result.get("embedding_assignments", {}).items()
        ]
        confirmed_person_ids = list(result.get("participant_ids") or [])
        if confirmed_person_ids:
            try:
                remaining_group = next(
                    group for group in self.store.list_init_groups(session_id)
                    if group.group_id == group_id
                )
            except (KeyError, StopIteration):
                remaining_group = None
            if remaining_group is not None:
                self.store.add_init_face_person_exclusions(
                    session_id,
                    [face.init_face_id for face in remaining_group.faces],
                    confirmed_person_ids[0],
                )
        self._rebuild_index()
        try:
            self._regroup_pending_init_session(session_id)
        except KeyError:
            pass
        return result
    def discard_init_faces(self, session_id: str, group_id: str, init_face_ids: list[str]) -> None:
        self._selected_init_faces(session_id, group_id, init_face_ids)
        self._remove_reviewed_init_faces(session_id, group_id, init_face_ids, empty_status="rejected")

    def reject_init_group(self, session_id: str, group_id: str) -> None:
        self._get_init_group(session_id, group_id)
        with self.metrics.timer("db_mark_init_group_ms"):
            self.store.mark_init_group_status(session_id, group_id, "rejected")

    def skip_init_group(self, session_id: str, group_id: str) -> None:
        group = self._get_init_group(session_id, group_id)
        if group.status != "pending":
            raise KeyError(f"Queue group is not pending: {group_id}")
        with self.metrics.timer("db_mark_init_group_ms"):
            self.store.mark_init_group_status(session_id, group_id, "skipped")

    def resume_skipped_init_groups(self, session_id: str) -> int:
        skipped = [group for group in self.list_init_groups(session_id) if group.status == "skipped"]
        for group in skipped:
            with self.metrics.timer("db_mark_init_group_ms"):
                self.store.mark_init_group_status(session_id, group.group_id, "pending")
        return len(skipped)

    def reject_init_group_match(self, session_id: str, group_id: str, person_id: str) -> None:
        group = self._get_init_group(session_id, group_id)
        if group.status != "pending":
            raise KeyError(f"Queue group is not pending: {group_id}")
        face_ids = [face.init_face_id for face in group.faces]
        with self.metrics.timer("db_save_init_exclusions_ms"):
            self.store.add_init_face_person_exclusions(session_id, face_ids, person_id)
        self._regroup_pending_init_session(session_id)

    def reset_init_group(self, session_id: str, group_id: str) -> None:
        self._get_init_group(session_id, group_id)
        with self.metrics.timer("db_mark_init_group_ms"):
            self.store.mark_init_group_status(session_id, group_id, "pending")

    def _get_init_group(self, session_id: str, group_id: str) -> InitGroup:
        for group in self.list_init_groups(session_id):
            if group.group_id == group_id:
                return group
        raise KeyError(f"Unknown init group: {group_id}")

    def _selected_init_faces(self, session_id: str, group_id: str, init_face_ids: list[str]) -> list[InitFace]:
        if not init_face_ids:
            raise KeyError("Select at least one image")
        group = self._get_init_group(session_id, group_id)
        if group.status != "pending":
            raise KeyError(f"Queue group is not pending: {group_id}")
        selected = {face_id for face_id in init_face_ids if face_id}
        faces = [face for face in group.faces if face.init_face_id in selected]
        if len(faces) != len(selected):
            raise KeyError("One or more selected images are no longer in this group")
        return faces

    def _remove_reviewed_init_faces(
        self,
        session_id: str,
        group_id: str,
        init_face_ids: list[str],
        empty_status: str = "confirmed",
        accepted_person_id: str | None = None,
    ) -> None:
        reviewed = {face_id for face_id in init_face_ids if face_id}
        group = self._get_init_group(session_id, group_id)
        remaining_faces = [face for face in group.faces if face.init_face_id not in reviewed]
        reviewed_faces = [face for face in group.faces if face.init_face_id in reviewed]
        journal = self.cleanup.schedule(
            (
                path
                for face in reviewed_faces
                for path in (face.source_image, face.face.crop_path)
            ),
            f"review-init-faces-{session_id}-{group_id}",
        )
        with self.metrics.timer("db_delete_init_faces_ms"):
            self.store.delete_init_faces(init_face_ids)
        if remaining_faces:
            if accepted_person_id:
                with self.metrics.timer("db_save_init_exclusions_ms"):
                    self.store.add_init_face_person_exclusions(
                        session_id,
                        [face.init_face_id for face in remaining_faces],
                        accepted_person_id,
                    )
            self._regroup_init_faces(session_id, group_id, remaining_faces)
        status = "pending" if remaining_faces else empty_status
        with self.metrics.timer("db_mark_init_group_ms"):
            self.store.mark_init_group_status(session_id, group_id, status)
        self.cleanup.run(journal, self.store.list_all_file_references)

    def _regroup_init_faces(self, session_id: str, original_group_id: str, faces: list[InitFace]) -> None:
        regrouped = _assign_groups(faces, threshold=self.config.high_confidence)
        local_group_ids = list(dict.fromkeys(face.group_id for face in regrouped))
        local_to_actual = {
            local_group_id: original_group_id if index == 0 else f"{original_group_id}_split_{index:02d}_{uuid.uuid4().hex[:8]}"
            for index, local_group_id in enumerate(local_group_ids)
        }
        assignments = {
            face.init_face_id: local_to_actual[face.group_id]
            for face in regrouped
        }
        with self.metrics.timer("db_update_init_face_groups_ms"):
            self.store.update_init_face_groups(assignments)

    def _regroup_pending_init_session(self, session_id: str) -> None:
        reviews = self.store.list_init_session_encounter_reviews(session_id)
        active = next((review for review in reviews if review["status"] == "IN_PROGRESS" and review["phase"] != "WAITING"), None)
        active_face_ids = {face["face_id"] for face in active["faces"]} if active else None
        unresolved_face_ids = {face["face_id"] for face in active["faces"] if face["decision"] in (None, "SKIP")} if active else None
        pending_faces = [
            face
            for group in self.list_init_groups(session_id)
            if group.status == "pending"
            for face in group.faces
            if (active_face_ids is None or face.init_face_id in active_face_ids)
            and (unresolved_face_ids is None or face.init_face_id in unresolved_face_ids)
        ]
        if len(pending_faces) <= 1:
            return
        matches_by_face_id = self._matches_for_init_faces(pending_faces)
        if active:
            matches_by_face_id = {
                face.init_face_id: [PersonMatch(person_id=item["person_id"], score=item["score"], embedding_ids=(), embeddings_matched=1)
                                    for item in self.encounter_matches_for_init_group(
                                        InitGroup(session_id=session_id, group_id=face.group_id, status="pending", faces=[face]), active["review_id"],
                                    )]
                for face in pending_faces
            }
        regrouped = _assign_groups(
            pending_faces,
            threshold=self.config.high_confidence,
            medium_threshold=self.config.medium_confidence,
            possible_threshold=self._queue_possible_threshold(),
            matches_by_face_id=matches_by_face_id,
        )
        local_group_ids = {}
        if active:
            for face in regrouped:
                local_group_ids.setdefault(face.group_id, []).append(face.init_face_id)
        assignments = {
            face.init_face_id: (
                f"encounter_{active['sequence_number']}_{min(local_group_ids[face.group_id])}"
                if active else face.group_id
            )
            for face in regrouped
        }
        with self.metrics.timer("db_update_init_face_groups_ms"):
            self.store.update_init_face_groups(assignments, review_id=active["review_id"] if active else None,
                                               expected_review_revision=active["revision"] if active else None,
                                               unplanned_session_id=None if active else session_id)

    def _matches_for_init_faces(self, faces: list[InitFace]) -> dict[str, list[PersonMatch]]:
        session = self.store.get_init_session(faces[0].session_id) if faces else None
        quality_only = session.quality_only if session else True
        exclusions = self.excluded_person_ids_for_init_faces(
            faces[0].session_id,
            [face.init_face_id for face in faces],
        ) if faces else {}
        return {
            face.init_face_id: self.matches_for_vector(
                face.vector,
                excluded_person_ids=exclusions.get(face.init_face_id, set()),
                quality_only=quality_only,
            )
            for face in faces
        }

    def _rebuild_index(self) -> None:
        if self.recognition_error is not None:
            self._searchable_embedding_count = 0
            self.index.rebuild([])
            return
        with self.metrics.timer("db_list_embeddings_ms"):
            embeddings = [
                record for record in self.store.list_embeddings()
                if record.recognition_state != "PROOF_ONLY"
            ]
        self._searchable_embedding_count = len(embeddings)
        try:
            with self.metrics.timer("index_rebuild_ms"):
                self.index.rebuild(embeddings)
            self.index_degraded_reason = None
        except Exception as exc:
            if self.index.backend_name == "linear":
                raise
            fallback = LinearFaceIndex()
            fallback.rebuild(embeddings)
            self.index.replace(fallback)
            self.index_degraded_reason = f"{type(exc).__name__}: {exc}"
            self.metrics.increment("index_fallbacks")

    def _publish_merge_index(self, embeddings) -> None:
        """Publish the transaction's canonical ownership before its DB commit."""
        self.require_recognition()
        embeddings = [
            record for record in embeddings
            if record.recognition_state != "PROOF_ONLY"
        ]
        self._searchable_embedding_count = len(embeddings)
        with self.metrics.timer("index_rebuild_ms"):
            self.index.rebuild(embeddings)
        self.index_degraded_reason = None

    @property
    def index_status(self) -> dict[str, str | None]:
        return {
            "requested": self.config.index_backend,
            "actual": self.index.backend_name,
            "degraded_reason": self.index_degraded_reason,
        }
    def matches_for_vector(
        self, vector, excluded_person_ids: set[str] | None = None,
        *, quality_only: bool = True,
    ) -> list[PersonMatch]:
        self.require_recognition()
        with self.metrics.timer("search_ms"):
            return self._search_unique_people(
                vector, excluded_person_ids=excluded_person_ids, quality_only=quality_only,
            )

    def matches_for_init_group(self, group: InitGroup) -> list[PersonMatch]:
        representative = group_representative_embedding(group)
        if not representative:
            return []
        exclusions = self.excluded_person_ids_for_init_faces(
            group.session_id,
            [face.init_face_id for face in group.faces],
        )
        excluded_person_ids = set().union(*exclusions.values()) if exclusions else set()
        session = self.store.get_init_session(group.session_id)
        return self.matches_for_vector(
            representative, excluded_person_ids=excluded_person_ids,
            quality_only=session.quality_only if session else True,
        )

    def ranked_people_for_init_group(self, group: InitGroup) -> list[RankedPersonCandidate]:
        """Rank every active person for an explicit human-review browse action.

        This deliberately uses two bulk reads (people and embeddings) and ranks
        in memory, avoiding one database query per person.
        """
        representative = group_representative_embedding(group)
        exclusions = self.excluded_person_ids_for_init_faces(
            group.session_id,
            [face.init_face_id for face in group.faces],
        )
        excluded_person_ids = set().union(*exclusions.values()) if exclusions else set()
        session = self.store.get_init_session(group.session_id)
        return self._rank_people_for_vector(
            representative, excluded_person_ids,
            quality_only=session.quality_only if session else True,
        )

    def ranked_people_for_recognition_face(
        self,
        image_path: Path,
        face_index: int,
        expected_box: FaceBox | None = None,
        *, quality_only: bool = True,
    ) -> list[RankedPersonCandidate]:
        """Rank active people for one explicitly browsed recognition face."""
        with self.metrics.timer("detect_browse_face_ms"):
            faces = self.detector.detect(image_path)
        if face_index < 1 or face_index > len(faces):
            raise KeyError(f"Face {face_index} is no longer available in this image")
        selected_face = faces[face_index - 1]
        if expected_box is not None and _box_iou(selected_face.box, expected_box) < 0.5:
            selected_face = max(faces, key=lambda face: _box_iou(face.box, expected_box))
            if _box_iou(selected_face.box, expected_box) < 0.5:
                raise KeyError(f"Face {face_index} is no longer available in this image")
        with self.metrics.timer("embed_browse_face_ms"):
            vector = self._encode_embedding(image_path, selected_face)
        return self._rank_people_for_vector(vector, quality_only=quality_only)

    def _rank_people_for_vector(
        self,
        representative,
        excluded_person_ids: set[str] | None = None,
        *,
        quality_only: bool = True,
    ) -> list[RankedPersonCandidate]:
        self.require_recognition()
        excluded_person_ids = excluded_person_ids or set()
        with self.metrics.timer("db_list_people_candidates_ms"):
            people = self.store.list_persons()
            embeddings = self.store.list_embeddings()
        good_reference_people = {
            record.canonical_person_id or record.person_id
            for record in embeddings if record.recognition_state == "GOOD"
        }
        embeddings_by_person: dict[str, list] = {}
        for record in embeddings:
            if record.recognition_state == "PROOF_ONLY":
                continue
            effective_person_id = record.canonical_person_id or record.person_id
            if quality_only and record.recognition_state != "GOOD" and effective_person_id in good_reference_people:
                continue
            if effective_person_id not in excluded_person_ids:
                embeddings_by_person.setdefault(effective_person_id, []).append(record)

        candidates: list[RankedPersonCandidate] = []
        with self.metrics.timer("rank_people_candidates_ms"):
            for summary in people:
                if summary.person.person_id in excluded_person_ids:
                    continue
                records = embeddings_by_person.get(summary.person.person_id, [])
                scored = sorted(
                    (
                        Match(
                            person_id=summary.person.person_id,
                            score=_cosine(representative, record.vector),
                            embedding_id=record.embedding_id,
                        )
                        for record in records
                    ),
                    key=lambda item: item.score,
                    reverse=True,
                ) if representative else []
                match = PersonMatch(
                    person_id=summary.person.person_id,
                    score=scored[0].score,
                    embedding_ids=tuple(item.embedding_id for item in scored[: self.config.top_k]),
                    embeddings_matched=len(scored),
                ) if scored else None
                candidates.append(RankedPersonCandidate(summary, match, tuple(records)))
        candidates.sort(key=lambda item: (
            item.match is None,
            -(item.match.score if item.match else -2.0),
            item.summary.person.name.casefold(),
        ))
        return candidates

    def excluded_person_ids_for_init_faces(
        self,
        session_id: str,
        init_face_ids: list[str],
    ) -> dict[str, set[str]]:
        with self.metrics.timer("db_list_init_exclusions_ms"):
            return self.store.list_init_face_person_exclusions(session_id, init_face_ids)

    def changed_init_groups_for_person(self, session_id: str, person_id: str) -> list[InitGroup]:
        changed: list[InitGroup] = []
        for group in self.list_init_groups(session_id):
            if group.status != "pending":
                continue
            exclusions = self.excluded_person_ids_for_init_faces(
                session_id,
                [face.init_face_id for face in group.faces],
            )
            excluded_person_ids = set().union(*exclusions.values()) if exclusions else set()
            if person_id in excluded_person_ids:
                continue
            representative = group_representative_embedding(group)
            if not representative:
                continue
            session = self.store.get_init_session(session_id)
            match = self._match_group_to_person(
                representative, person_id,
                quality_only=session.quality_only if session else True,
            )
            if match is not None and match.score >= self.config.medium_confidence:
                changed.append(group)
        return changed

    def _search_unique_people(
        self, vector, excluded_person_ids: set[str] | None = None,
        *, quality_only: bool = True,
    ) -> list[PersonMatch]:
        excluded_person_ids = excluded_person_ids or set()
        search_count = max(self.config.top_k * 8, self.config.top_k)
        max_count = max(search_count, getattr(self, "_searchable_embedding_count", search_count))
        while True:
            raw_matches = self.index.search(vector, min(search_count, max_count))
            current_owners = self.store.current_embedding_person_ids(
                [match.embedding_id for match in raw_matches], quality_only=quality_only,
            )
            eligible_people = {
                current_owners[match.embedding_id] for match in raw_matches
                if match.embedding_id in current_owners
                and current_owners[match.embedding_id] not in excluded_person_ids
            }
            if len(eligible_people) >= self.config.top_k or search_count >= max_count:
                break
            search_count = min(max_count, search_count * 2)
        grouped: dict[str, list[Match]] = {}
        for match in raw_matches:
            current_person_id = current_owners.get(match.embedding_id)
            if current_person_id is None or current_person_id in excluded_person_ids:
                continue
            grouped.setdefault(current_person_id, []).append(Match(
                person_id=current_person_id,
                score=match.score,
                embedding_id=match.embedding_id,
            ))
        person_matches = [
            PersonMatch(
                person_id=person_id,
                score=max(match.score for match in matches),
                embedding_ids=tuple(match.embedding_id for match in matches),
                embeddings_matched=len(matches),
            )
            for person_id, matches in grouped.items()
        ]
        person_matches.sort(key=lambda match: match.score, reverse=True)
        return person_matches[: self.config.top_k]

    def _match_group_to_person(
        self, vector, person_id: str, *, quality_only: bool = True,
    ) -> PersonMatch | None:
        person_embeddings = [r for r in self.store.list_embeddings() if r.person_id == person_id]
        has_good_reference = any(record.recognition_state == "GOOD" for record in person_embeddings)
        matches = [
            Match(
                person_id=record.person_id,
                score=_cosine(vector, record.vector),
                embedding_id=record.embedding_id,
            )
            for record in person_embeddings
            if record.recognition_state != "PROOF_ONLY"
            and (not quality_only or record.recognition_state == "GOOD" or not has_good_reference)
        ]
        if not matches:
            return None
        matches.sort(key=lambda match: match.score, reverse=True)
        best = matches[0]
        if best.score <= 0:
            return None
        return PersonMatch(
            person_id=person_id,
            score=best.score,
            embedding_ids=tuple(match.embedding_id for match in matches[: self.config.top_k]),
            embeddings_matched=len(matches),
        )

    def _queue_possible_threshold(self) -> float:
        if self.config.phase2_calibration_version:
            return self.config.possible_confidence
        return QUEUE_POSSIBLE_MATCH_THRESHOLD

    def _decide(self, matches: list[PersonMatch]) -> MatchDecision:
        if not matches:
            return MatchDecision.UNKNOWN
        best = matches[0].score
        if best >= self.config.high_confidence:
            return MatchDecision.STRONG
        if best >= self.config.medium_confidence:
            return MatchDecision.AMBIGUOUS
        return MatchDecision.UNKNOWN


class PreparedAdditions:
    def __init__(self, accepted: list[PendingAddition], rejected: list[RejectedFace]) -> None:
        self.accepted = accepted
        self.rejected = rejected


class QueueSessionResult:
    def __init__(
        self,
        session: InitSession,
        groups: list[InitGroup],
        matches_by_face_id: dict[str, list[PersonMatch]],
        invalid_images: list[str] | None = None,
        media_paths: list[str] | None = None,
    ) -> None:
        self.session = session
        self.groups = groups
        self.matches_by_face_id = matches_by_face_id
        self.invalid_images = invalid_images or []
        self.media_paths = media_paths or []


def _iter_images(
    source_path: Path,
    checkpoint: Callable[[str], None] | None = None,
) -> list[Path]:
    if source_path.is_file():
        return [source_path] if source_path.suffix.lower() in IMAGE_EXTENSIONS else []
    if not source_path.exists():
        raise KeyError(f"Source path does not exist: {source_path}")
    images: list[Path] = []
    for path in source_path.rglob("*"):
        if checkpoint:
            checkpoint("discovering_images")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            images.append(path)
            if len(images) > MAX_QUEUE_IMAGES:
                raise KeyError(
                    f"Queue folders may contain at most {MAX_QUEUE_IMAGES} images"
                )
    images.sort()
    return images


def _uploaded_media_folders(source_root: Path, data_dir: Path) -> dict[str, str]:
    """Relative folder of each scanned image inside its session source.

    Uploaded images are stored once by content, so the canonical media path no
    longer carries the operator's folder structure; the staged hard links do.
    """
    if not source_root.is_dir():
        return {}
    folders: dict[str, str] = {}
    try:
        images = _iter_images(source_root)
    except (KeyError, OSError):
        return {}
    for image_path in images:
        folder = image_path.parent.relative_to(source_root).as_posix()
        folders.setdefault(_canonical_source_path(image_path, data_dir), "" if folder == "." else folder)
    return folders


def _canonical_source_path(image_path: Path, data_dir: Path) -> str:
    """Map a queue hard link back to its content-addressed upload object."""
    batch_root = data_dir / "uploads" / "batches"
    try:
        image_path.relative_to(batch_root)
    except ValueError:
        return str(image_path)
    digest = image_path.stem.split("-", 1)[0]
    if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
        return str(image_path)
    candidate = data_dir / "uploads" / "objects" / f"{digest}{image_path.suffix.lower()}"
    try:
        if candidate.exists() and image_path.samefile(candidate):
            return str(candidate)
    except OSError:
        pass
    return str(image_path)

def _assign_groups(
    faces: list[InitFace],
    threshold: float,
    matches_by_face_id: dict[str, list[PersonMatch]] | None = None,
    medium_threshold: float | None = None,
    possible_threshold: float = QUEUE_POSSIBLE_MATCH_THRESHOLD,
) -> list[InitFace]:
    known_groups: dict[tuple[str, str], list[InitFace]] = {}
    unknown_faces: list[InitFace] = []
    for face in faces:
        bucket = _best_match_bucket(
            matches_by_face_id.get(face.init_face_id, []) if matches_by_face_id else [],
            threshold,
            medium_threshold,
            possible_threshold,
        )
        if bucket:
            person_id, strength = bucket
            known_groups.setdefault((person_id, strength), []).append(face)
        else:
            unknown_faces.append(face)

    unknown_groups: list[list[InitFace]] = []
    for face in unknown_faces:
        best_group_index = None
        best_score = -1.0
        for index, group in enumerate(unknown_groups):
            score = max(_cosine(face.vector, existing.vector) for existing in group)
            if score > best_score:
                best_group_index = index
                best_score = score
        if best_group_index is None or best_score < threshold:
            unknown_groups.append([face])
        else:
            unknown_groups[best_group_index].append(face)

    assigned: list[InitFace] = []
    groups = [*known_groups.values(), *unknown_groups]
    for index, group in enumerate(groups, start=1):
        group_id = f"group_{index:04d}"
        for face in group:
            assigned.append(
                InitFace(
                    init_face_id=face.init_face_id,
                    session_id=face.session_id,
                    group_id=group_id,
                    source_image=face.source_image,
                    face=face.face,
                    vector=face.vector,
                    quality=face.quality,
                    created_at=face.created_at,
                )
            )
    return assigned


def _best_match_bucket(
    matches: list[PersonMatch],
    high_threshold: float,
    medium_threshold: float | None,
    possible_threshold: float,
) -> tuple[str, str] | None:
    if not matches:
        return None
    best = matches[0]
    if best.score >= high_threshold:
        return best.person_id, "strong"
    if medium_threshold is not None and best.score >= medium_threshold:
        return best.person_id, "likely"
    if medium_threshold is not None and best.score >= possible_threshold:
        return best.person_id, "possible"
    return None


def _groups_from_faces(session_id: str, faces: list[InitFace]) -> list[InitGroup]:
    groups: dict[str, InitGroup] = {}
    for face in faces:
        if face.group_id not in groups:
            groups[face.group_id] = InitGroup(group_id=face.group_id, session_id=session_id, faces=[])
        groups[face.group_id].faces.append(face)
    return list(groups.values())


def group_representative_embedding(group: InitGroup):
    if not group.faces:
        return ()
    dimensions = len(group.faces[0].vector)
    centroid = [
        sum(face.vector[index] for face in group.faces) / len(group.faces)
        for index in range(dimensions)
    ]
    norm = sqrt(sum(value * value for value in centroid))
    if norm == 0:
        return tuple(centroid)
    return tuple(value / norm for value in centroid)


def _accepted_init_face(face: InitFace, embedding_id: str, duplicate: bool) -> dict:
    return {
        "face_id": face.init_face_id,
        "embedding_id": embedding_id,
        "image_id": Path(face.source_image).name,
        "image_path": face.source_image,
        "duplicate": duplicate,
    }


def _require_mutation_context(operation_id: str | None, actor: dict | None) -> None:
    if not str(operation_id or "").strip():
        raise ValueError("Operation ID is required")
    if not isinstance(actor, dict) or not any(
        str(actor.get(key) or "").strip()
        for key in ("user_id", "username", "display_name")
    ):
        raise ValueError("Operation actor identity is required")


def _cosine(left, right) -> float:
    return sum(a * b for a, b in zip(left, right))


def _duplicate_embedding(vector, embeddings) -> object | None:
    for record in embeddings:
        if _cosine(vector, record.vector) >= DUPLICATE_MATCH_SCORE:
            return record
    return None


def _box_iou(left: FaceBox, right: FaceBox) -> float:
    intersection_width = max(0, min(left.x + left.width, right.x + right.width) - max(left.x, right.x))
    intersection_height = max(0, min(left.y + left.height, right.y + right.height) - max(left.y, right.y))
    intersection = intersection_width * intersection_height
    union = left.width * left.height + right.width * right.height - intersection
    return intersection / union if union > 0 else 0.0


def _with_crop_path(face, crop_path: str):
    return type(face)(
        box=face.box,
        quality_score=face.quality_score,
        landmarks=face.landmarks,
        crop_path=crop_path,
    )
