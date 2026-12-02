"""Isolated M3C storage experiment. Imported only by the experiment tests."""
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from sentriface.media_registry import media_content_identity
from sentriface.models import utc_now
from sentriface.storage.sqlite_store import _encounter_review_read


def require_operator(user):
    if not user or user.disabled or user.must_change_password or not user.has("add"):
        raise PermissionError("An active operator with add permission is required")


def transfer(store, review_id, expected_revision, user):
    require_operator(user)
    session_id = str(uuid5(NAMESPACE_URL, "sentriface:check-transfer:" + review_id))
    with store._connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owner = conn.execute("SELECT * FROM photo_reviews WHERE review_id=?", (review_id,)).fetchone()
        if not owner or owner["source"] != "check-photo" or owner["target_observation_id"]:
            raise ValueError("Expected a single-photo Check review")
        if owner["session_id"] == session_id:
            return session_id
        if owner["session_id"] or owner["status"] != "IN_PROGRESS" or owner["review_phase"] != "IDENTITIES":
            raise ValueError("Only an unfinished Check identity review can transfer")
        draft = _encounter_review_read(conn, review_id)
        if draft["revision"] != expected_revision:
            raise ValueError("Review changed")
        decisions = {face["decision"] for face in draft["faces"]}
        if "SKIP" not in decisions or None in decisions or len(draft["media"]) != 1:
            raise ValueError("Decide or explicitly skip every face first")
        # Every original pending row, including saved proposals, stays in place.
        media = Path(owner["media_path"])
        staged = conn.execute("""
            SELECT p.source_image FROM photo_review_faces f LEFT JOIN pending_additions p
              ON f.staged_face_type='PENDING_ADDITION' AND f.staged_face_id=p.pending_id
            WHERE f.review_id=?
        """, (review_id,)).fetchall()
        if not media.is_file() or any(row["source_image"] != str(media) for row in staged):
            raise ValueError("Missing source or pending face")
        now = utc_now()
        private_root = store.db_path.parent / "faces" / "init" / session_id
        conn.execute("""
            INSERT INTO init_sessions(session_id, source_path, status, quality_only, created_at)
            VALUES (?, ?, 'pending', 1, ?)
        """, (session_id, str(private_root), now))
        conn.execute("""
            INSERT INTO init_session_media(session_id, media_id, media_path, created_at)
            VALUES (?, ?, ?, ?)
        """,
                     (session_id, media_content_identity(media), str(media), now))
        conn.execute("UPDATE photo_reviews SET session_id=?, sequence_number=0 WHERE review_id=?",
                     (session_id, review_id))
    return session_id


def resume(store, session_id, user):
    """Queue projection using the original detections and saved recognition proposals."""
    require_operator(user)
    reviews = store.list_init_session_encounter_reviews(session_id)
    review, = reviews
    if review["status"] != "IN_PROGRESS":
        raise ValueError("Review has ended")
    raw = store.get_photo_review(review["review_id"])
    pending = {face.face_id: store.get_pending_addition(face.staged_face_id)
               for face in raw.faces if face.decision in (None, "SKIP")}
    return review, pending


def cancel(store, cleanup, session_id, user):
    require_operator(user)
    review, _ = resume(store, session_id, user)
    raw = store.get_photo_review(review["review_id"])
    paths = [raw.media_path]
    for face in raw.faces:
        pending = store.get_pending_addition(face.staged_face_id)
        paths.append(pending.face.crop_path)
    journal = cleanup.schedule(paths, "cancel-transferred-check")
    store.delete_init_session(session_id)
    cleanup.run(journal, store.list_all_file_references)
