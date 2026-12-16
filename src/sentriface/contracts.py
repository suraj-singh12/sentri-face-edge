from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol

from sentriface.embedding_space import EmbeddingSpace
from sentriface.models import (
    ArchivedCanonicalSurvivorRepairPrecondition,
    NoteReferenceReconciliationPrecondition,
    OperationRevertPrecondition,
    DetectedFace,
    Embedding,
    EmbeddingRecord,
    GlobalGraphProjection,
    GraphReadFilter,
    PersonGraphReadModel,
    WorldGraphReadModel,
    WorldGraphRequest,
    WorldGraphV2ReadModel,
    GraphConnection,
    InitFace,
    InitGroup,
    InitSession,
    IdentityCorrection,
    Note,
    NoteRevision,
    Observation,
    ObservationMedia,
    ObservationParticipant,
    PersonIntelligence,
    MergeOperation,
    PendingAddition,
    PhotoReview,
    Person,
    PersonAssociation,
    PersonChange,
    PersonSummary,
    PersonPortrait,
    RecognitionDetail,
    RelationshipEvidence,
    Sighting,
)


class FaceDetector(Protocol):
    def detect(self, image_path: Path) -> list[DetectedFace]:
        """Find faces in an image."""


class FaceEmbedder(Protocol):
    def encode(self, image_path: Path, face: DetectedFace) -> Embedding:
        """Convert an aligned face crop into a normalized vector."""


class FaceIndex(Protocol):
    def rebuild(self, embeddings: list[EmbeddingRecord]) -> None:
        """Replace the searchable index with current DB embeddings."""

    def add(self, record: EmbeddingRecord) -> None:
        """Add one embedding to the searchable index."""

    def search(self, vector: Embedding, top_k: int) -> list[Match]:
        """Return nearest identities by cosine similarity."""


class IdentityStore(Protocol):
    def require_library_space(
        self, space: EmbeddingSpace, *, bind: bool = False,
    ) -> None: ...

    def initialize(self) -> None:
        """Create or migrate durable storage."""

    def create_identified_person(
        self,
        name: str,
        metadata: dict,
        operation_id: str,
        *,
        actor: dict | None = None,
        source: str = "identity-service",
    ) -> Person:
        """Create one journaled identified person with no biometric data."""

    def list_embeddings(self) -> list[EmbeddingRecord]:
        """Load current embeddings with raw and canonical ownership."""

    def list_raw_embeddings_for_person(
        self, person_id: str, include_deleted: bool = False,
    ) -> list[EmbeddingRecord]:
        """Load embeddings retaining exact historical ownership."""

    def get_person(self, person_id: str, include_archived: bool = False) -> Person | None:
        """Load one person by id."""

    def get_effective_person(self, person_id: str) -> Person | None:
        """Resolve an identity and load its current canonical person."""

    def people_collection_counts(self) -> dict[str, int]:
        """Read People sidebar totals without constructing identity profiles."""

    def read_people_collection(self) -> tuple[list[PersonSummary], list[PersonSummary], dict[str, list[PersonPortrait]]]:
        """Read active and historical summaries and display sources together."""

    def list_persons(self, archived: bool = False) -> list[PersonSummary]:
        """List active or archived people with summary counts."""

    def list_embeddings_for_person(
        self,
        person_id: str,
        include_archived: bool = False,
    ) -> list[EmbeddingRecord]:
        """List embeddings belonging to one person."""

    def face_origins_for_embeddings(self, embedding_ids: list[str], person_id: str | None = None) -> dict[str, list[dict]]:
        """Read proved Encounter/Add Face origins or explicit legacy uncertainty."""

    def proof_only_duplicate_candidates(self, vectors: list[Embedding], threshold: float, *, review_id: str | None = None) -> list[dict]:
        """Exceptional proof-only duplicate hint, outside normal matching."""

    def list_encounter_draft_references(self, review_id: str) -> list[dict]:
        """Accepted faces of the active draft, with canonical or draft-created ownership."""

    def set_init_media_excluded(self, session_id: str, media_id: str, excluded: bool) -> None:
        """Persist review selection without deleting media; lock after grouping."""

    def set_init_session_quality_policy(self, session_id: str, quality_only: bool) -> None:
        """Persist the candidate preference for a Queue session."""

    def set_photo_review_face_decisions(self, review_id: str, decisions: list[dict], **values) -> PhotoReview:
        """Atomically stage one selected-face decision through the existing review mechanism."""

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
        """Update editable person profile fields and keep a change record."""

    def update_person_notes(
        self, person_id: str, notes: str, expected_previous_notes: str,
        editor_name: str, operation_id: str, mentioned_person_ids: list[str] | None = None,
        *, actor: dict | None = None, source: str | None = None,
    ) -> tuple[bool, Person, PersonChange | None]:
        """Update profile notes with optimistic concurrency and change history."""

    def create_note(
        self,
        owner_person_id: str,
        content: str,
        operation_id: str,
        *,
        mentioned_person_ids: list[str] | None = None,
        actor: dict | None = None,
        source: str | None = None,
    ) -> Note:
        """Create one revisioned profile note and its explicit references atomically."""

    def update_note(
        self,
        note_id: str,
        content: str,
        operation_id: str,
        *,
        mentioned_person_ids: list[str] | None = None,
        expected_revision_number: int | None = None,
        actor: dict | None = None,
        source: str | None = None,
    ) -> Note:
        """Append a note revision and reconcile its explicit references atomically."""

    def get_note(self, note_id: str, include_retired: bool = False) -> Note | None:
        """Load the current state of one note."""

    def get_person_note(
        self, person_id: str, include_retired: bool = False,
    ) -> Note | None:
        """Load the current revisioned profile note for one person."""

    def list_person_notes(
        self, person_id: str, *, raw: bool = False, include_retired: bool = False,
    ) -> list[Note]:
        """List current-view or exact-owner notes without rewriting provenance."""

    def list_note_revisions(self, note_id: str) -> list[NoteRevision]:
        """List immutable note revisions oldest first."""

    def retire_note(
        self,
        note_id: str,
        operation_id: str,
        *,
        actor: dict | None = None,
        source: str | None = None,
    ) -> Note:
        """Retire a note and only its active NOTE_REFERENCE evidence."""

    def list_person_changes(self, person_id: str) -> list[PersonChange]:
        """List profile changes for one person, newest first."""

    def list_raw_person_changes(self, person_id: str) -> list[PersonChange]:
        """List profile changes retaining exact historical ownership."""

    def list_person_operations(self, person_id: str) -> list[dict]:
        """List lifecycle operations involving one person, newest first."""

    def list_raw_person_operations(self, person_id: str) -> list[dict]:
        """List lifecycle operations involving the exact historical identity."""

    def list_person_associations(
        self,
        person_id: str,
        include_archived: bool = False,
        limit: int | None = None,
    ) -> list[PersonAssociation]:
        """List undirected associations involving a person."""

    def get_person_operation(self, operation_id: str, operation_type: str) -> dict | None:
        """Load a prior idempotent operation result, if one exists."""

    def begin_operation(
        self,
        operation_type: str,
        *,
        operation_id: str | None = None,
        actor: dict | None = None,
        source: str | None = None,
        context: dict | None = None,
        affected_entities: list[dict] | None = None,
        details: dict | None = None,
    ) -> dict:
        """Create a globally journaled operation in STARTED state."""

    def mark_operation_committed(self, operation_id: str, details: dict | None = None) -> dict:
        """Mark a started operation committed."""

    def mark_operation_failed(self, operation_id: str, details: dict | None = None) -> dict:
        """Mark a started operation failed."""

    def mark_operation_rolled_back(self, operation_id: str, details: dict | None = None) -> dict:
        """Mark a started or failed operation rolled back."""

    def mark_operation_reverted(self, operation_id: str, details: dict | None = None) -> dict:
        """Mark a committed operation reverted by a later operation."""

    def record_merge_attempt_failed(
        self, operation_id: str, *, actor: dict | None = None,
        source: str | None = None, context: dict | None = None,
        affected_entities: list[dict] | None = None, details: dict | None = None,
    ) -> dict:
        """Durably record a rolled-back merge attempt without merge state."""

    def get_operation(self, operation_id: str) -> dict | None:
        """Load one global operation and its append-only status history."""

    def list_recent_operations(self, limit: int = 50) -> list[dict]:
        """List recent global operations, newest first."""

    def create_observation(
        self,
        operation_id: str,
        *,
        observed_at: str | None = None,
        location: str | None = None,
        context: dict | None = None,
        source: str | None = None,
        actor: dict | None = None,
        participant_ids: list[str] | None = None,
        media: list[dict] | None = None,
    ) -> Observation:
        """Create one draft observation, optionally with initial media and participants."""

    def get_observation(self, observation_id: str) -> Observation | None:
        """Load one observation."""

    def create_photo_review(
        self, review_id: str, media_id: str, faces: list[dict], **values,
    ) -> PhotoReview:
        """Create non-authoritative staged review state."""

    def set_photo_review_face_decision(
        self, review_id: str, face_id: str, decision: str, **values,
    ) -> PhotoReview:
        """Persist a non-authoritative final decision for one staged face."""

    def get_photo_review(self, review_id: str) -> PhotoReview | None:
        """Load staged review state and face decisions."""

    def cancel_photo_review(self, review_id: str) -> PhotoReview:
        """Abandon staged state without creating authoritative records."""

    def complete_photo_review(
        self, review_id: str, operation_id: str, **values,
    ) -> dict:
        """Atomically commit the authoritative result of one complete review."""

    def correct_observation_identity(
        self, observation_id: str, from_person_id: str, to_person_id: str,
        operation_id: str, **values,
    ) -> dict:
        """Record one post-finalisation participant correction atomically."""

    def preview_move_face(self, embedding_id: str, to_person_id: str) -> dict:
        """Read affected Event relations and choices without changing authority."""

    def move_face(
        self, embedding_id: str, to_person_id: str, operation_id: str, **values,
    ) -> dict:
        """Move current face ownership while retaining correction provenance."""

    def add_face_to_person(
        self, review_id: str, person_id: str, operation_id: str, **values,
    ) -> dict:
        """Confirm the shared single-face Reference Only source admission."""

    def list_recognition_references(self, person_id: str) -> dict:
        """Read canonical source lifecycle, count and derived sample conflicts."""

    def set_reference_active(self, reference_id: str, person_id: str, active: bool,
                             operation_id: str, **values) -> dict:
        """Journal retirement/restoration of the existing immutable source."""

    def validate_reference_media(self, media_path: str, person_id: str) -> None:
        """Require active identity and enforce exact semantic media roles."""

    def validate_encounter_media(self, media_path: str) -> None:
        """Reject exact Reference Only media from occurrence admission."""

    def cancel_reference_review(self, review_id: str) -> None:
        """Abandon staging without promoting it to ordinary review work."""

    def list_corrections_for_observation(
        self, observation_id: str,
    ) -> list[IdentityCorrection]:
        """List immutable correction history for an observation."""

    def list_corrections_for_embedding(
        self, embedding_id: str,
    ) -> list[IdentityCorrection]:
        """List immutable ownership/correction history for a face."""

    def update_observation(
        self,
        observation_id: str,
        operation_id: str,
        *,
        observed_at: str | None = None,
        location: str | None = None,
        context: dict | None = None,
        source: str | None = None,
        actor: dict | None = None,
    ) -> Observation:
        """Update context fields while an observation is draft."""

    def attach_observation_media(
        self,
        observation_id: str,
        media_id: str,
        operation_id: str,
        *,
        media_path: str | None = None,
        source: str | None = None,
        actor: dict | None = None,
    ) -> ObservationMedia:
        """Attach an existing durable media reference to a draft observation."""

    def add_observation_participant(
        self,
        observation_id: str,
        person_id: str,
        operation_id: str,
        *,
        source: str | None = None,
        actor: dict | None = None,
    ) -> ObservationParticipant:
        """Idempotently add one historical identity to a draft observation."""

    def remove_observation_participant(
        self,
        observation_id: str,
        person_id: str,
        operation_id: str,
        *,
        source: str | None = None,
        actor: dict | None = None,
    ) -> dict:
        """Remove one participant while the observation is draft."""

    def list_observation_participants(
        self, observation_id: str,
    ) -> list[ObservationParticipant]:
        """List participants with original and current canonical identity."""

    def list_raw_observation_participants(
        self, observation_id: str,
    ) -> list[ObservationParticipant]:
        """List immutable originally accepted participant identities."""

    def list_effective_observation_participants(
        self, observation_id: str,
    ) -> list[ObservationParticipant]:
        """List corrected participants collapsed by current canonical identity."""

    def list_observation_media(self, observation_id: str) -> list[ObservationMedia]:
        """List durable media memberships for one observation."""

    def correct_encounter(self, observation_id: str, operation_id: str, **values) -> dict:
        ...

    def create_manual_association(self, first_person_id: str, second_person_id: str, operation_id: str, **values) -> dict:
        ...

    def retire_manual_association(self, evidence_id: str, operation_id: str, **values) -> dict:
        ...

    def list_person_encounter_media(self, person_id: str) -> list[dict]:
        ...

    def query_encounters(self, **filters) -> dict:
        """Page finalized Encounter history without changing graph authority."""

    def find(self, query: str, *, cancelled=None, rank_country: bool = True) -> dict:
        """Find a bounded set of active People, finalized Events and their places."""

    def get_encounter_read(self, observation_id: str, *, history_cursor: str = "") -> dict:
        """Read one finalized Encounter and its supporting records."""

    def list_observations_for_person(self, person_id: str) -> list[Observation]:
        """List observations for a person's current canonical identity."""

    def list_raw_observations_for_person(self, person_id: str) -> list[Observation]:
        """List observations retaining this exact historical participant identity."""

    def list_person_sightings(self, person_id: str) -> list[Sighting]:
        """List deduplicated finalized-observation sightings for an effective identity."""

    def get_person_intelligence(self, person_id: str) -> PersonIntelligence:
        """Build canonical presence, temporal, graph, and activity read models."""

    def list_observations_for_media(self, media_id: str) -> list[Observation]:
        """List observations containing a media identifier."""

    def record_observation_evidence(
        self,
        observation_id: str,
        operation_id: str,
        *,
        source: str | None = None,
        actor: dict | None = None,
    ) -> list[RelationshipEvidence]:
        """Idempotently derive co-observation evidence from one finalized observation."""

    def deactivate_relationship_evidence(
        self,
        evidence_id: str,
        operation_id: str,
        *,
        source: str | None = None,
        actor: dict | None = None,
    ) -> RelationshipEvidence:
        """Deactivate one evidence item without erasing its provenance."""

    def deactivate_relationship_evidence_for_source(
        self,
        evidence_type: str,
        source_entity_id: str,
        operation_id: str,
        *,
        source: str | None = None,
        actor: dict | None = None,
    ) -> list[RelationshipEvidence]:
        """Deactivate all evidence from one source without erasing provenance."""

    def get_person_neighbors(self, person_id: str) -> list[GraphConnection]:
        """Load projected connections for a person's current canonical identity."""

    def get_connection_evidence(
        self,
        source_person_id: str,
        target_person_id: str,
        *,
        include_inactive: bool = False,
    ) -> list[RelationshipEvidence]:
        """Explain one current canonical connection with normalized evidence."""

    def get_global_graph_projection(self) -> GlobalGraphProjection:
        """Load all identity nodes and derived connections in the one global graph."""

    def get_graph_revision(self) -> str:
        """Return the durable revision token for graph read invalidation."""

    def get_person_graph_read(
        self, person_id: str, filters: GraphReadFilter | None = None,
    ) -> PersonGraphReadModel:
        """Build one canonical identity-centred graph from authoritative evidence."""

    def get_world_graph_read(
        self, filters: GraphReadFilter | None = None,
    ) -> WorldGraphReadModel:
        """Build the canonical global graph read model using backend filter semantics."""

    def get_world_graph_v2_read(
        self, request: WorldGraphRequest | None = None,
        *, cancelled: Callable[[], bool] | None = None,
    ) -> WorldGraphV2ReadModel:
        """Build one bounded, revision-consistent World API v2 projection."""

    def rebuild_graph_projection(
        self,
        operation_id: str,
        *,
        source: str | None = None,
        actor: dict | None = None,
        reason: str | None = None,
        context: dict | None = None,
    ) -> dict:
        """Explicitly replace the derived projection after a read-only preflight."""

    def validate_graph_projection(self) -> dict:
        """Compare the current projection with normalized evidence."""

    def get_embedding_lifecycle(self, embedding_id: str) -> dict | None:
        """Load face ownership and deletion state."""

    def get_person_lifecycle(self, person_id: str) -> dict | None:
        """Load lifecycle, identity, biometric, and canonical state for one person."""

    def resolve_canonical_person_id(self, person_id: str) -> str:
        """Resolve a person through any canonical identity chain."""

    def get_merge_operation(self, merge_operation_id: str) -> MergeOperation | None:
        """Load immutable normalized merge provenance, when present."""

    def preview_identity_merge(
        self, source_person_id: str, target_person_id: str,
    ) -> dict:
        """Validate and inventory a merge without changing authoritative state."""

    def execute_identity_merge(
        self,
        source_person_id: str,
        target_person_id: str,
        operation_id: str,
        *,
        preserve_rank_country: bool = False,
        conflict_resolutions: list[dict] | dict[str, dict | str] | None = None,
        actor: dict | None = None,
        source: str | None = None,
        reason: str | None = None,
        context: dict | None = None,
        publish_index: Callable[[list[EmbeddingRecord]], None] | None = None,
        failure_injector: Callable[[str], None] | None = None,
    ) -> dict:
        """Execute one approved, journaled merge atomically."""

    def list_historical_persons(self) -> list[PersonSummary]:
        """List archived, deleted, and merged historical identities."""

    def validate_person_lifecycle_operation(self, person_id: str, operation_id: str, operation_type: str) -> None: ...

    def archive_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        """Atomically archive one person."""

    def restore_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        """Atomically restore one archived person."""

    def prepare_restore_archived_canonical_survivor(
        self, survivor_person_id: str,
    ) -> ArchivedCanonicalSurvivorRepairPrecondition:
        """Create a fresh finding-bound R01 precondition without mutation."""

    def execute_restore_archived_canonical_survivor(
        self,
        precondition: ArchivedCanonicalSurvivorRepairPrecondition,
        operation_id: str,
        *,
        actor: dict,
        reason: str,
        source: str | None = None,
    ) -> dict:
        """Execute only P11C-R01 under an immediate journaled transaction."""

    def prepare_note_reference_reconciliation(
        self, note_id: str, referenced_person_id: str,
    ) -> NoteReferenceReconciliationPrecondition:
        """Create a fresh finding-bound R02 precondition without mutation."""

    def execute_note_reference_reconciliation(
        self,
        precondition: NoteReferenceReconciliationPrecondition,
        operation_id: str,
        *,
        actor: dict,
        reason: str,
        source: str | None = None,
    ) -> dict:
        """Execute only P11C-R02 under an immediate journaled transaction."""

    def prepare_operation_revert(
        self, operation_id: str,
    ) -> OperationRevertPrecondition:
        """Create a fresh immutable P11-D precondition for a whitelisted operation."""

    def execute_operation_revert(
        self,
        precondition: OperationRevertPrecondition,
        operation_id: str,
        *,
        actor: dict,
        reason: str,
        source: str | None = None,
        failure_injector: Callable[[str], None] | None = None,
    ) -> dict:
        """Execute one guarded P11-D revert under an immediate transaction."""

    def soft_delete_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        """Atomically tombstone one person while retaining historical data."""

    def list_file_references_for_person(self, person_id: str) -> list[str]:
        """List image and crop paths owned or referenced by one person."""

    def permanently_delete_person(
        self, person_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        """Compatibility entry point that tombstones a person without historical erasure."""

    def delete_embedding(
        self, embedding_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        """Atomically soft-delete an embedding while retaining linked details."""

    def list_deleted_embeddings(self) -> list[dict]:
        """List soft-deleted faces and their retention metadata."""

    def restore_deleted_embedding(
        self, embedding_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
        *, undo_delete_operation_id: str | None = None,
    ) -> dict:
        """Restore one soft-deleted face."""

    def permanently_delete_embedding(
        self, embedding_id: str, operation_id: str,
        actor: dict | None = None, source: str | None = None,
    ) -> dict:
        """Erase a soft-deleted face and linked details from the live library."""

    def list_expired_deleted_embedding_ids(self, now: str | None = None) -> list[str]:
        """List soft-deleted faces whose retention period has elapsed."""

    def purge_expired_deleted_embeddings(
        self,
        embedding_ids: list[str],
        operation_id: str,
        now: str | None = None,
        actor: dict | None = None,
        source: str | None = None,
    ) -> dict:
        """Purge an expired-face batch atomically."""

    def update_person_preferences(
        self,
        person_id: str,
        operation_id: str,
        favorite: bool | None = None,
        representative_embedding_id: str | None = None,
        actor: dict | None = None,
        source: str | None = None,
    ) -> dict:
        """Persist favorite and representative-photo preferences."""

    def list_recognition_details_for_person(self, person_id: str) -> list[RecognitionDetail]:
        """Load recognition details for one current canonical identity."""

    def list_raw_recognition_details_for_person(
        self, person_id: str,
    ) -> list[RecognitionDetail]:
        """Load recognition details retaining exact historical ownership."""

    def current_embedding_person_ids(
        self, embedding_ids: list[str], *, quality_only: bool = True,
    ) -> dict[str, str]:
        """Resolve indexed embeddings to their current active identity owners."""

    def backup_to(self, target_path: Path) -> None:
        """Create a durable copy of the database."""

    def save_pending_addition(self, pending: PendingAddition) -> None:
        """Persist a pending face addition for later review."""

    def get_pending_addition(self, pending_id: str) -> PendingAddition | None:
        """Load a pending addition by id."""

    def list_pending_additions(self) -> list[PendingAddition]:
        """Load pending additions waiting for review."""

    def list_all_file_references(self) -> list[str]:
        """List every path still referenced by durable or pending state."""

    def delete_pending_addition(self, pending_id: str) -> None:
        """Remove a pending addition after review."""

    def create_init_session(self, source_path: str, *, quality_only: bool = True,
                            target_observation_id: str | None = None,
                            expected_revision: str | None = None) -> InitSession:
        """Create a durable initialization review session."""

    def bind_init_session_attachment(self, session_id: str, observation_id: str, expected_revision: str | None) -> None:
        """Retain attachment intent before planning can fail."""

    def retry_targeted_scan(self, session_id: str) -> InitSession:
        """Reset unplanned failed scan caches in the same targeted draft."""

    def finish_targeted_scan(self, session_id: str, media_paths: list[str]) -> None:
        """Retain successfully processed media in targeted staging."""

    def mark_targeted_scan_failed(self, session_id: str) -> None:
        """Preserve a failed targeted scan for Retry or explicit Cancel."""

    def save_init_faces(self, faces: list[InitFace]) -> None:
        """Persist clustered initialization faces."""

    def get_init_session(self, session_id: str) -> InitSession | None:
        """Load one initialization session."""

    def list_init_sessions(self) -> list[InitSession]:
        """List durable initialization sessions."""

    def get_init_session_queue(self, session_id: str, *, scanning: bool) -> tuple[dict, str]:
        """Read a selected queue and its attachment recovery state in one snapshot."""

    def delete_init_session(self, session_id: str, *, dismiss_attachment: bool = False) -> None:
        """Remove staging, with a recovery-state precondition for attachment dismissal."""

    def list_init_groups(self, session_id: str) -> list[InitGroup]:
        """List grouped faces in an initialization session."""

    def delete_init_faces(self, init_face_ids: list[str]) -> None:
        """Remove reviewed faces from an initialization/queue group."""

    def update_init_face_groups(self, assignments: dict[str, str], *, review_id=None, expected_review_revision=None, unplanned_session_id=None) -> None:
        """Move pending initialization/queue faces into review groups."""

    def replan_init_session_encounters(
        self, session_id: str, media_groups: list[list[str]], *, expected_grouping_revision: str,
        operation_id: str, detail_sources: list[str | None], cluster_faces: Callable,
    ) -> list[dict]:
        """Atomically regroup eligible drafts using existing staged faces and vectors."""

    def add_init_face_person_exclusions(
        self,
        session_id: str,
        init_face_ids: list[str],
        person_id: str,
    ) -> None:
        """Suppress a person suggestion for pending queue faces."""

    def list_init_face_person_exclusions(
        self,
        session_id: str,
        init_face_ids: list[str],
    ) -> dict[str, set[str]]:
        """Load suppressed person suggestions for queue faces."""

    def mark_init_group_status(self, session_id: str, group_id: str, status: str, *, review_id=None, expected_review_revision=None) -> None:
        """Mark an initialization group reviewed or rejected."""
