from __future__ import annotations

import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from sentriface.cli import build_dev_engine
from sentriface.config import RuntimeConfig
from sentriface.embedding_space import EmbeddingSpace
from sentriface.engine import _assign_groups
from sentriface.models import DetectedFace, FaceBox, InitFace, QualityReport, QualityStatus
from sentriface.storage.sqlite_store import SCHEMA_VERSION, SQLiteIdentityStore


class QueueRegroupingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = SQLiteIdentityStore(self.root / "sentriface.db", embedding_dim=2)
        self.store.initialize()
        self.store.require_library_space(EmbeddingSpace("sentriface-hash-v1", 2), bind=True)
        self.session = self.store.create_init_session("/managed/regroup").session_id
        paths = [f"/managed/regroup-{index}.jpg" for index in range(4)]
        self.store.save_init_session_media(self.session, paths)
        self.store.save_init_faces([InitFace(
            init_face_id=f"face-{index}", session_id=self.session, group_id="scan-group",
            source_image=path, face=DetectedFace(FaceBox(1, 2, 10, 12, .99), .9),
            vector=(1., 0.), quality=QualityReport(QualityStatus.GOOD, .9),
        ) for index, path in enumerate(paths)])
        by_path = {item["media_path"]: item["media_id"] for item in self.store.list_init_session_media(self.session)}
        self.ids = [by_path[path] for path in paths]
        self.reviews = self.store.plan_init_session_encounters(self.session, [self.ids[:2], self.ids[2:]])

    def snapshot(self):
        return self.store.get_init_session_queue(self.session, scanning=False)[0]

    def regroup(self, groups, sources=None, **values):
        return self.store.replan_init_session_encounters(
            self.session, groups, expected_grouping_revision=values.pop("revision", self.snapshot()["grouping"]["revision"]),
            operation_id=values.pop("operation_id", str(uuid.uuid4())), detail_sources=sources or [None] * len(groups),
            cluster_faces=values.pop("cluster", lambda faces: _assign_groups(faces, .9)), **values,
        )

    def test_skip_discard_and_reimport_ten_photos(self):
        session = self.store.create_init_session("/managed/ten").session_id
        paths = [f"/managed/ten/{index}.jpg" for index in range(10)]
        self.store.save_init_session_media(session, paths)
        self.store.save_init_faces([InitFace(
            init_face_id=f"ten-{index}", session_id=session, group_id=f"group-{index}",
            source_image=path, face=DetectedFace(FaceBox(1, 2, 10, 12, .99), .9),
            vector=(1., 0.), quality=QualityReport(QualityStatus.GOOD, .9),
        ) for index, path in enumerate(paths + [paths[9]])])
        ids = {item["media_path"]: item["media_id"] for item in self.store.list_init_session_media(session)}
        review_id = self.store.plan_init_session_encounters(session, [list(ids.values())])[0]["review_id"]
        self.store.save_encounter_review_event(review_id, {"date": "2026-12-03"})
        self.store.mark_init_group_status(session, "group-5", "skipped")
        self.store.set_photo_review_face_decision(review_id, "ten-0", "ACCEPT_NEW_PERSON", new_person_name="Removed")
        self.store.set_photo_review_face_decision(review_id, "ten-9", "EXCLUDE")
        review = self.store.get_encounter_review(review_id)
        original = review["revision"]
        for path in paths[:5]:
            review = self.store.discard_event_photo(review_id, session, review["revision"], ids[path])
        self.assertEqual({item["media_path"] for item in review["media"]}, set(paths[5:]))
        self.assertTrue(next(face for face in review["faces"] if face["face_id"] == "ten-5")["skipped"])
        with self.assertRaisesRegex(ValueError, "changed"):
            self.store.discard_event_photo(review_id, session, original, ids[paths[5]])
        for index in (6, 7, 8, 10):
            self.store.set_photo_review_face_decision(review_id, f"ten-{index}", "EXCLUDE")
        with self.assertRaisesRegex(ValueError, "final identity"):
            self.store.complete_encounter_identity_review(review_id)
        review = self.store.get_encounter_review(review_id)
        self.store.discard_event_photo(review_id, session, review["revision"], ids[paths[5]])
        self.store.set_photo_review_face_decision(review_id, "ten-10", "ACCEPT_NEW_PERSON", new_person_name="Retained")
        self.store.complete_encounter_identity_review(review_id)
        result = self.store.complete_photo_review(review_id, "finish-ten")
        self.assertEqual(len(result["participant_ids"]), 1)
        self.assertEqual({item.media_path for item in self.store.list_observation_media(result["observation_id"])}, set(paths[6:]))
        with self.assertRaises(ValueError):
            self.store.discard_event_photo(review_id, session, review["revision"], ids[paths[6]])
        again = self.store.create_init_session("/managed/reimport").session_id
        self.store.save_init_session_media(again, paths)
        media = self.store.list_init_session_media(again)
        self.assertEqual({item["media_path"] for item in media if item["finalized_encounter"]}, set(paths[6:]))
        with self.store._connect() as conn:
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(conn.execute("SELECT name FROM persons").fetchone()[0], "Retained")

    def test_discard_photo_rollback_and_sibling_isolation(self):
        first, second = self.reviews
        review = self.store.save_encounter_review_event(first["review_id"], {"date": "2026-12-03"})
        args = (first["review_id"], self.session, review["revision"])
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.store.discard_event_photo(*args, self.ids[2])
        with patch("sentriface.storage.sqlite_store._encounter_review_read", side_effect=[review, RuntimeError]):
            with self.assertRaises(RuntimeError):
                self.store.discard_event_photo(*args, self.ids[0])
        self.assertEqual(self.snapshot(), before)
        remaining = self.store.discard_event_photo(*args, self.ids[0])
        self.assertEqual(self.snapshot()["reviews"][1], second)
        with self.assertRaisesRegex(ValueError, "Keep a photo"):
            self.store.discard_event_photo(first["review_id"], self.session, remaining["revision"], self.ids[1])

    def test_preserves_exact_draft_when_reordered_and_reconfirms_changed_details(self):
        first = self.reviews[0]
        details = {"date": "2026-12-03", "event_occasion": "Briefing", "place_seen": "Studio", "event_notes": "Keep this note"}
        first = self.store.save_encounter_review_event(first["review_id"], details)
        reordered = self.regroup([self.ids[2:], self.ids[:2]], [self.reviews[1]["review_id"], first["review_id"]])
        self.assertEqual(reordered[1]["review_id"], first["review_id"])
        self.assertEqual(reordered[1]["event_details"], details)
        self.assertTrue(reordered[1]["event_details_complete"])
        self.assertEqual([item["phase"] for item in reordered], ["EVENT", "WAITING"])
        changed = self.regroup([self.ids[:3], self.ids[3:]], [first["review_id"], None])
        self.assertEqual(changed[0]["event_details"], details)
        self.assertFalse(changed[0]["event_details_complete"])
        self.assertNotEqual(changed[0]["review_id"], first["review_id"])
        with self.assertRaises(ValueError):
            self.store.save_encounter_review_event(first["review_id"], details)

    def test_rejects_unrelated_or_duplicate_detail_source(self):
        before = self.snapshot()
        for groups, sources in [([self.ids[2:], self.ids[:2]], [self.reviews[0]["review_id"], self.reviews[1]["review_id"]]),
                                 ([self.ids[:1], self.ids[1:]], [self.reviews[0]["review_id"]] * 2)]:
            with self.assertRaises(ValueError):
                self.regroup(groups, sources)
            self.assertEqual(self.snapshot(), before)

    def test_unchanged_confirmed_event_resumes_at_faces_after_its_new_predecessor(self):
        first, second = self.reviews
        self.store.save_encounter_review_event(first["review_id"], {"date": "2026-12-03"})
        self.regroup([self.ids[2:], self.ids[:2]], [second["review_id"], first["review_id"]])
        self.store.save_encounter_review_event(second["review_id"], {"date": "2026-12-04"})
        self.store.set_photo_review_face_decision(second["review_id"], "face-2", "ACCEPT_NEW_PERSON", new_person_name="Visitor")
        self.store.set_photo_review_face_decision(second["review_id"], "face-3", "EXCLUDE")
        self.store.complete_encounter_identity_review(second["review_id"])
        self.store.complete_photo_review(second["review_id"], "finish-reordered")
        resumed = self.store.get_encounter_review(first["review_id"])
        self.assertEqual(resumed["phase"], "IDENTITIES")
        self.assertEqual(resumed["event_details"], {"date": "2026-12-03"})
        self.assertTrue(all(face["decision"] is None for face in resumed["faces"]))

    def test_reconciles_memberships_and_rejoins_vectors_inside_each_event(self):
        before_faces = [face for group in self.store.list_init_groups(self.session) for face in group.faces]
        before_media = self.store.list_init_session_media(self.session)
        reviews = self.regroup([[self.ids[0], self.ids[2]], [self.ids[1], self.ids[3]]])
        groups = [{face["group_id"] for face in review["faces"]} for review in reviews]
        self.assertEqual([len(item) for item in groups], [1, 1])
        self.assertFalse(groups[0] & groups[1])
        self.assertEqual({face["face_id"] for face in reviews[0]["faces"]}, {"face-0", "face-2"})
        self.assertEqual(self.store.list_init_session_media(self.session), before_media)
        after_faces = [face for group in self.store.list_init_groups(self.session) for face in group.faces]
        for before in before_faces:
            after = next(face for face in after_faces if face.init_face_id == before.init_face_id)
            self.assertEqual((before.face, before.vector, before.quality, before.created_at, before.source_image),
                             (after.face, after.vector, after.quality, after.created_at, after.source_image))
        one = self.regroup([self.ids])
        self.assertEqual(len({face["group_id"] for face in one[0]["faces"]}), 1)
        self.assertEqual(len(self.regroup([[item] for item in self.ids])), 4)
        with self.store._connect() as conn:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION)
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_selection_is_part_of_atomic_confirm(self):
        self.regroup([self.ids[:1], self.ids[2:]], [None, self.reviews[1]["review_id"]])
        self.assertTrue(next(item for item in self.snapshot()["media"] if item["media_id"] == self.ids[1])["excluded"])
        restored = self.regroup([self.ids])
        self.assertEqual(len(restored[0]["faces"]), 4)
        self.assertFalse(any(item["excluded"] for item in self.snapshot()["media"]))

    def test_rollback_includes_all_membership_groups_and_selection(self):
        before = self.snapshot()
        calls = []
        def failing_cluster(faces):
            calls.append(faces)
            if len(calls) == 2:
                raise RuntimeError("injected failure")
            return _assign_groups(faces, .9)
        with self.assertRaisesRegex(RuntimeError, "injected failure"):
            self.regroup([[self.ids[0], self.ids[2]], [self.ids[3]]], cluster=failing_cluster)
        self.assertEqual(self.snapshot(), before)

    def test_stale_requests_replay_and_operation_id_reuse(self):
        revision = self.snapshot()["grouping"]["revision"]
        operation_id = str(uuid.uuid4())
        result = self.regroup([self.ids], revision=revision, operation_id=operation_id)
        self.assertEqual(self.regroup([self.ids], revision=revision, operation_id=operation_id), result)
        with self.assertRaisesRegex(ValueError, "changed"):
            self.regroup([self.ids], revision=revision)
        with self.assertRaisesRegex(ValueError, "already used"):
            self.regroup([self.ids[:1], self.ids[1:]], revision=revision, operation_id=operation_id)

    def test_stale_metadata_snapshot_and_grouping_cycle(self):
        initial = self.snapshot()["grouping"]["revision"]
        first = self.reviews[0]
        self.store.save_encounter_review_event(first["review_id"], {"date": "2026-12-03"})
        with self.assertRaisesRegex(ValueError, "changed"):
            self.regroup([self.ids], revision=initial)
        before = self.snapshot()["grouping"]["revision"]
        self.regroup([self.ids[2:], self.ids[:2]], [self.reviews[1]["review_id"], first["review_id"]])
        self.regroup([self.ids[:2], self.ids[2:]], [first["review_id"], self.reviews[1]["review_id"]])
        with self.assertRaisesRegex(ValueError, "changed"):
            self.regroup([self.ids], revision=before)

    def test_rejects_after_face_decision_and_keeps_receipt_retry_safe(self):
        revision = self.snapshot()["grouping"]["revision"]
        op = str(uuid.uuid4())
        reviews = self.regroup([self.ids], revision=revision, operation_id=op)
        review = self.store.save_encounter_review_event(reviews[0]["review_id"], {"date": "2026-12-03"})
        self.store.set_photo_review_face_decision(review["review_id"], "face-0", "EXCLUDE")
        before = self.snapshot()
        self.assertFalse(before["grouping"]["editable"])
        with self.assertRaisesRegex(ValueError, "face review"):
            self.regroup([self.ids[:2], self.ids[2:]])
        self.regroup([self.ids], revision=revision, operation_id=op)
        self.assertEqual(self.snapshot(), before)

    def test_rejects_deferral_even_after_resuming(self):
        group = self.store.list_init_groups(self.session)[0]
        self.store.mark_init_group_status(self.session, group.group_id, "skipped")
        self.store.mark_init_group_status(self.session, group.group_id, "pending")
        with self.assertRaisesRegex(ValueError, "face review"):
            self.regroup([self.ids])

    def test_rejects_attachment_without_changing_ownership(self):
        # Target admission is durable even before a target can be reviewed.
        target = self.store.create_observation("target-fixture", source="fixture")
        with self.store._connect() as conn:
            conn.execute("UPDATE init_sessions SET target_observation_id=? WHERE session_id=?", (target.observation_id, self.session))
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "Attach Media"):
            self.regroup([self.ids])
        self.assertEqual(self.snapshot(), before)

    def test_serial_completion_after_regroup_locks_finalized_sibling(self):
        reviews = self.regroup([[self.ids[0]], self.ids[1:]])
        self.store.save_encounter_review_event(reviews[0]["review_id"], {"date": "2026-12-03"})
        self.store.set_photo_review_face_decision(reviews[0]["review_id"], "face-0", "ACCEPT_NEW_PERSON", new_person_name="Visitor")
        self.store.complete_encounter_identity_review(reviews[0]["review_id"])
        self.store.complete_photo_review(reviews[0]["review_id"], "finish-first")
        current = self.snapshot()
        self.assertEqual(current["reviews"][1]["phase"], "EVENT")
        self.assertTrue(all(face["decision"] is None for face in current["reviews"][1]["faces"]))
        with self.assertRaisesRegex(ValueError, "finalized"):
            self.regroup([self.ids])

    def test_concurrent_decision_and_regroup_have_one_winner(self):
        first = self.store.save_encounter_review_event(self.reviews[0]["review_id"], {"date": "2026-12-03"})
        revision = self.snapshot()["grouping"]["revision"]
        barrier = Barrier(2)

        def decide():
            barrier.wait()
            try:
                self.store.set_photo_review_face_decision(first["review_id"], "face-0", "EXCLUDE")
            except KeyError as error:
                self.assertEqual(error.args, (f"Unknown photo review: {first['review_id']}",))
                return False
            return True

        def regroup():
            barrier.wait()
            try:
                self.regroup([self.ids], revision=revision)
            except ValueError as error:
                self.assertIn("face review has started", str(error))
                return False
            return True

        with ThreadPoolExecutor(max_workers=2) as pool:
            decision = pool.submit(decide)
            regrouping = pool.submit(regroup)
            decision_won = decision.result()
            self.assertNotEqual(decision_won, regrouping.result())

        reviews = self.snapshot()["reviews"]
        if decision_won:
            self.assertEqual(len(reviews), 2)
            self.assertEqual(reviews[0]["review_id"], first["review_id"])
            face = next(face for face in reviews[0]["faces"] if face["face_id"] == "face-0")
            self.assertEqual(face["decision"], "EXCLUDE")
        else:
            self.assertEqual(len(reviews), 1)
            self.assertNotEqual(reviews[0]["review_id"], first["review_id"])
            self.assertTrue(all(face["decision"] is None for face in reviews[0]["faces"]))

    def test_delayed_suggestion_refresh_cannot_cross_new_event_boundaries(self):
        first = self.reviews[0]
        self.regroup([[self.ids[0], self.ids[2]], [self.ids[1], self.ids[3]]])
        before = self.snapshot()
        self.store.update_init_face_groups({"face-0": "stale-group", "face-1": "stale-group"},
                                           review_id=first["review_id"], expected_review_revision=first["revision"])
        self.store.update_init_face_groups({"face-0": "before-planning", "face-1": "before-planning"},
                                          unplanned_session_id=self.session)
        with self.assertRaisesRegex(ValueError, "active Event review"):
            self.store.mark_init_group_status(self.session, first["faces"][0]["group_id"], "skipped",
                                              review_id=first["review_id"], expected_review_revision=first["revision"])
        self.assertEqual(self.snapshot(), before)

    def test_engine_uses_stored_vectors_without_inference(self):
        engine = build_dev_engine(self.root, RuntimeConfig(data_dir=self.root, embedding_dim=2))
        engine.initialize()
        with patch.object(engine.detector, "detect", side_effect=AssertionError("detection repeated")), patch.object(engine.embedder, "encode", side_effect=AssertionError("embedding repeated")):
            reviews = engine.replan_init_session_encounters(
                self.session, [self.ids], expected_grouping_revision=self.snapshot()["grouping"]["revision"],
                operation_id="stored-vectors", detail_sources=[None],
            )
        self.assertEqual(len(reviews[0]["faces"]), 4)
