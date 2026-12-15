from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sentriface.models import DetectedFace, FaceBox, InitFace, QualityReport, QualityStatus
from sentriface.storage.sqlite_store import SQLiteIdentityStore, SCHEMA_VERSION, SchemaMigrationError, _schema_migrations
from sentriface.integrity import ReadOnlyIntegrityChecker
from sentriface.models import WorldGraphRequest, WorldDetailLevel
from sentriface.errors import EncounterRelationConflict, OperationRevertRefused
from sentriface.merge_service import IdentityMergeService
from tests import test_identity_corrections as correction_helpers


class EncounterManagementTest(unittest.TestCase):
    _pending = correction_helpers.IdentityCorrectionTest._pending
    _finalize = correction_helpers.IdentityCorrectionTest._finalize

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = SQLiteIdentityStore(Path(self.temp.name) / 'identity.db', embedding_dim=2)
        self.store.initialize()
        self.a, self.b, self.c, self.d = [self.store.create_person(name) for name in ('A', 'B', 'C', 'D')]
        self.oid = self._finalize(self.store, 'original', [self.a, self.b])['observation_id']

    def correct(self, op, **values):
        return self.store.correct_encounter(self.oid, op, expected_revision=self.store.get_encounter_read(self.oid)['revision'], **values)

    def pair(self, a, b, decision='INCLUDE'):
        return {'first_person_id': a.person_id, 'second_person_id': b.person_id, 'disposition': decision}

    def evidence(self):
        with self.store._connect() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM relationship_evidence WHERE active = 1 AND evidence_type = 'CO_OBSERVED'")]

    def test_sighting_mention_read_retains_raw_target_and_resolves_current_profile(self):
        review_id = "structured-sighting"
        self._pending(self.store, review_id, (0.0, 1.0))
        self.store.create_photo_review(review_id, f"{review_id}.jpg", [{
            "face_id": "face",
            "staged_face_type": "PENDING_ADDITION",
            "staged_face_id": review_id,
        }], media_path=f"/managed/{review_id}.jpg")
        self.store.set_photo_review_face_decision(
            review_id, "face", "ACCEPT_EXISTING_PERSON", person_id=self.a.person_id,
            notes="Selected @C. Literal @B.", mentioned_person_ids=[self.c.person_id],
            recognition_detail={"image_id": "sighting-image"},
        )
        observation_id = self.store.complete_photo_review(review_id, "save-structured-sighting")["observation_id"]

        def check_target(target, status):
            detail = self.store.get_encounter_read(observation_id)
            self.assertEqual(detail["participant_ids"], [self.a.person_id])
            self.assertEqual(detail["mentioned_person_ids"], [])
            note, = detail["sighting_notes"]
            self.assertEqual(note["content"], "Selected @C. Literal @B.")
            self.assertEqual(note["mentions"], [{
                "raw_person_id": self.c.person_id,
                "person_id": target.person_id,
                "name": target.name,
                "lifecycle_status": status,
            }])
            rows = self.store.query_encounters(person_id=self.a.person_id)["events"]
            sighting = next(row for row in rows if row["observation_id"] == observation_id)
            self.assertEqual(sighting["person_status"], "PRESENT")
            self.assertEqual(sighting["sighting_note_details"], [note])
            self.assertEqual(sighting["sighting_notes"], [note["content"]])

        check_target(self.c, "ACTIVE")
        IdentityMergeService(self.store).execute(self.c.person_id, self.d.person_id, "merge-mentioned")
        check_target(self.d, "ACTIVE")
        self.store.archive_person(self.d.person_id, "archive-mentioned")
        check_target(self.d, "ARCHIVED")
        self.store.permanently_delete_person(self.d.person_id, "delete-mentioned")
        check_target(self.d, "DELETED")

    def test_metadata_mentions_history_stale_and_retry(self):
        previous = self.store.get_encounter_read(self.oid)
        result = self.correct('metadata', event_details={'date': '2026-09-29', 'place_seen': 'Delhi', 'event_occasion': 'Meeting', 'event_notes': '@C and literal @D', 'event_mentioned_person_ids': [self.c.person_id]})
        current = self.store.get_encounter_read(self.oid)
        self.assertEqual(current['location'], 'Delhi')
        self.assertNotEqual(result['historical_value']['location'], 'Delhi')
        self.assertEqual(current['mentioned_person_ids'], [self.c.person_id])
        self.assertEqual(self.store.query_encounters(person_id=self.c.person_id)['events'][0]['person_status'], 'MENTIONED')
        self.assertEqual(self.store.list_person_encounter_media(self.c.person_id), [])
        retry = self.store.correct_encounter(self.oid, 'metadata', expected_revision=previous['revision'])
        self.assertEqual(result, retry)
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.store.correct_encounter(self.oid, 'stale', expected_revision=previous['revision'])
        self.correct('mention-remove', event_details={'event_mentioned_person_ids': []})
        self.assertEqual(self.store.get_encounter_read(self.oid)['mentioned_person_ids'], [])
        with self.store._connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM relationship_evidence WHERE evidence_type = 'NOTE_REFERENCE'").fetchone()[0], 0)
        self.assertTrue(any(item['operation_id'] == 'metadata' for item in current['history']))

    def test_rejected_attachment_keeps_ownership_across_restart_and_retry(self):
        original = self.store.get_encounter_read(self.oid)
        session = self.store.create_init_session('/managed/targeted',
            target_observation_id=self.oid, expected_revision=original['revision'])
        self.store.save_init_session_media(session.session_id, ['/managed/retry.jpg'])
        media = self.store.list_init_session_media(session.session_id)[0]['media_id']
        self.correct('change-before-plan', event_details={'place_seen': 'Revised place'})
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.store.plan_init_session_encounters(session.session_id, [[media]],
                target_observation_id=self.oid, expected_revision=original['revision'])
        restarted = SQLiteIdentityStore(self.store.db_path, embedding_dim=2)
        restarted.initialize()
        retained = restarted.get_init_session(session.session_id)
        self.assertEqual(retained.target_observation_id, self.oid)
        self.assertEqual(retained.expected_encounter_revision, original['revision'])
        self.assertEqual(restarted.list_init_session_encounter_reviews(session.session_id), [])
        with self.assertRaisesRegex(ValueError, 'targeted Attach'):
            restarted.plan_init_session_encounters(session.session_id, [[media]])
        before = restarted.get_encounter_read(self.oid)
        reviews = restarted.plan_init_session_encounters(session.session_id, [[media]],
            target_observation_id=self.oid, expected_revision=before['revision'])
        rid = reviews[0]['review_id']
        restarted.complete_encounter_identity_review(rid)
        result = restarted.complete_photo_review(rid, 'retry-attachment')
        self.assertEqual(result['observation_id'], self.oid)
        self.assertEqual(result, restarted.complete_photo_review(rid, 'retry-attachment'))
        self.assertEqual(len(restarted.query_encounters()['events']), 1)
        self.assertEqual(restarted.get_encounter_read(self.oid)['participant_ids'], before['participant_ids'])

    def test_compatibility_attachment_failure_cannot_change_workflow_or_target(self):
        session = self.store.create_init_session('/managed/compatibility')
        self.store.save_init_session_media(session.session_id, ['/managed/compatibility.jpg'])
        media = self.store.list_init_session_media(session.session_id)[0]['media_id']
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.store.plan_init_session_encounters(session.session_id, [[media]],
                target_observation_id=self.oid, expected_revision='stale')
        self.assertEqual(self.store.get_init_session(session.session_id).target_observation_id, self.oid)
        with self.assertRaisesRegex(ValueError, 'targeted Attach'):
            self.store.plan_init_session_encounters(session.session_id, [[media]])
        other = self._finalize(self.store, 'other-target', [self.c, self.d])['observation_id']
        with self.assertRaisesRegex(ValueError, 'cannot change its target'):
            self.store.plan_init_session_encounters(session.session_id, [[media]],
                target_observation_id=other, expected_revision=self.store.get_encounter_read(other)['revision'])
        before = self.store.get_encounter_read(self.oid)
        self.store.delete_init_session(session.session_id)
        self.assertEqual(self.store.get_encounter_read(self.oid), before)
        self.assertEqual(self.store.list_init_session_media(session.session_id) if self.store.get_init_session(session.session_id) else [], [])
        self.assertNotIn(session.session_id, [s.session_id for s in self.store.list_init_sessions()])

    def test_attachment_ownership_survives_planner_rollback(self):
        session = self.store.create_init_session('/managed/failing-plan')
        self.store.save_init_session_media(session.session_id, ['/managed/failing-plan.jpg'])
        media = self.store.list_init_session_media(session.session_id)[0]['media_id']
        before = self.store.get_encounter_read(self.oid)
        with patch('sentriface.storage.sqlite_store._require_no_encounter_amendment', side_effect=RuntimeError('planner failure')):
            with self.assertRaisesRegex(RuntimeError, 'planner failure'):
                self.store.plan_init_session_encounters(session.session_id, [[media]],
                    target_observation_id=self.oid, expected_revision=before['revision'])
        self.assertEqual(self.store.get_encounter_read(self.oid), before)
        self.assertEqual(self.store.get_init_session(session.session_id).target_observation_id, self.oid)
        self.assertEqual(self.store.list_init_session_encounter_reviews(session.session_id), [])

    def test_attachment_ownership_migration_rollback_and_repeat(self):
        path = Path(self.temp.name) / 'v32.db'
        with sqlite3.connect(path) as conn:
            conn.row_factory = sqlite3.Row
            for migration in _schema_migrations():
                if migration.to_version <= 32:
                    migration.apply(conn)
        old = SQLiteIdentityStore(path, embedding_dim=2)
        from sentriface.storage.sqlite_store import _migrate_32_to_33
        def fail_after_extension(conn):
            _migrate_32_to_33(conn)
            raise RuntimeError('forced ownership migration failure')
        with patch('sentriface.storage.sqlite_store._migrate_32_to_33', fail_after_extension):
            with self.assertRaisesRegex(SchemaMigrationError, 'forced ownership migration failure'):
                old.initialize()
        with sqlite3.connect(path) as conn:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], 32)
            self.assertNotIn('target_observation_id', [r[1] for r in conn.execute('PRAGMA table_info(init_sessions)')])
        old.initialize()
        old.initialize()
        with sqlite3.connect(path) as conn:
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
        self.assertTrue(list(old.backup_dir.iterdir()))

    def test_migration_recovers_existing_attachment_target_and_preserves_history(self):
        rid = self.amendment([], path='/managed/legacy-attachment.jpg')
        original = self.store.get_encounter_review(rid)
        original_revision = self.store.get_init_session(original['session_id']).expected_encounter_revision
        path = Path(self.temp.name) / 'populated-v32.db'
        self.store.backup_to(path)
        # A disposable schema fixture, never a running authority.
        with sqlite3.connect(path) as conn:
            conn.execute('DROP TRIGGER init_session_attachment_target_immutable')
            conn.execute('ALTER TABLE init_sessions DROP COLUMN target_observation_id')
            conn.execute('ALTER TABLE init_sessions DROP COLUMN expected_encounter_revision')
            conn.execute('DROP TABLE recognition_reference_revisions')
            conn.execute('DROP TRIGGER biometric_enrollment_history_no_update')
            for column in ('source_media_id','source_image','crop_path','recognition_state','no_context_declared'):
                conn.execute(f'ALTER TABLE biometric_enrollment_history DROP COLUMN {column}')
            conn.execute("CREATE TRIGGER biometric_enrollment_history_no_update BEFORE UPDATE ON biometric_enrollment_history BEGIN SELECT RAISE(ABORT, 'Enrollment history is immutable'); END")
            conn.execute('PRAGMA user_version = 32')
        upgraded = SQLiteIdentityStore(path, embedding_dim=2)
        upgraded.initialize()
        upgraded.initialize()
        session = upgraded.get_init_session(original['session_id'])
        self.assertEqual(session.target_observation_id, self.oid)
        self.assertEqual(session.expected_encounter_revision, original_revision)
        self.assertEqual(upgraded.get_encounter_review(rid), original)
        self.assertEqual(upgraded.get_encounter_read(self.oid), self.store.get_encounter_read(self.oid))

    def test_target_is_immutable_and_malformed_ownership_fails_closed(self):
        session = self.store.create_init_session('/managed/immutable-target',
            target_observation_id=self.oid, expected_revision=self.store.get_encounter_read(self.oid)['revision'])
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'target is immutable'):
            with self.store._connect() as conn:
                conn.execute('UPDATE init_sessions SET target_observation_id = NULL WHERE session_id = ?', (session.session_id,))
        invalid = self.store.create_init_session('/managed/invalid-target')
        # Safe malformed fixture: a scan claimed by a draft rather than a finalized Encounter.
        draft = self.store.create_observation('invalid-target-observation')
        with self.store._connect() as conn:
            conn.execute('UPDATE init_sessions SET target_observation_id = ?, expected_encounter_revision = ? WHERE session_id = ?',
                         (draft.observation_id, 'fixture-revision', invalid.session_id))
        report = ReadOnlyIntegrityChecker(self.store.db_path).run()
        self.assertTrue(any(f.invariant_id == 'P11-REVIEW-001' for f in report.findings))
        with self.assertRaisesRegex(SchemaMigrationError, 'Invalid Attach Media ownership'):
            self.store.initialize()

    def test_remove_add_relations_rebuild_and_mention_independence(self):
        self.correct('mention-b', event_details={'event_mentioned_person_ids': [self.b.person_id]})
        self.correct('remove-b', participant_correction={'action': 'REMOVE', 'person_id': self.b.person_id})
        self.assertEqual(self.store.get_encounter_read(self.oid)['participant_ids'], [self.a.person_id])
        self.assertEqual(self.store.query_encounters(person_id=self.b.person_id)['events'][0]['person_status'], 'MENTIONED')
        self.assertEqual(self.evidence(), [])
        with self.assertRaisesRegex(ValueError, 'explicit'):
            self.correct('add-no-pairs', participant_correction={'action': 'ADD', 'person_id': self.c.person_id})
        self.assertIsNone(self.store.get_operation('add-no-pairs'))
        self.correct('add-c', participant_correction={'action': 'ADD', 'person_id': self.c.person_id}, relations=[self.pair(self.a, self.c, 'EXCLUDE')])
        self.correct('include-c', relations=[self.pair(self.a, self.c)])
        self.assertEqual(len(self.evidence()), 1)
        result = self.correct('exclude-c', relations=[self.pair(self.a, self.c, 'EXCLUDE')])
        self.assertEqual(self.evidence(), [])
        self.assertEqual(result, self.store.correct_encounter(self.oid, 'exclude-c', expected_revision='old'))
        self.store.rebuild_graph_projection('rebuild')
        self.assertEqual(self.evidence(), [])
        self.assertTrue(self.store.validate_graph_projection()['valid'])
        with self.store._connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM observation_participants WHERE observation_id = ? AND person_id = ?", (self.oid, self.b.person_id)).fetchone()[0], 1)
            self.assertGreater(conn.execute("SELECT COUNT(*) FROM encounter_relation_decisions WHERE active = 0").fetchone()[0], 0)

    def test_reassignment_preserves_face_and_effective_photos(self):
        self.correct('reassign-b', participant_correction={'action': 'REASSIGN', 'person_id': self.b.person_id, 'to_person_id': self.d.person_id})
        current = self.store.get_encounter_read(self.oid)
        self.assertEqual(set(current['participant_ids']), {self.a.person_id, self.d.person_id})
        self.assertEqual(self.store.list_person_encounter_media(self.b.person_id), [])
        self.assertTrue(self.store.list_person_encounter_media(self.d.person_id))
        with self.store._connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM observation_face_assignments WHERE original_person_id = ?", (self.b.person_id,)).fetchone()[0], 1)
        self.assertTrue(self.store.validate_graph_projection()['valid'])

    def amendment(self, faces, path='/managed/attached.jpg'):
        session = self.store.create_init_session('/managed/attach')
        self.store.save_init_session_media(session.session_id, [path])
        self.store.save_init_faces([InitFace(init_face_id=f'{session.session_id}-face-{index}', session_id=session.session_id,
            group_id=f'group-{index}', source_image=path, face=DetectedFace(FaceBox(1, 1, 10, 10, .9), .9),
            vector=(.3+index*.1, .7-index*.1), quality=QualityReport(QualityStatus.GOOD, .9)) for index in range(len(faces))])
        ids = [item['media_id'] for item in self.store.list_init_session_media(session.session_id)]
        reviews = self.store.plan_init_session_encounters(session.session_id, [ids], target_observation_id=self.oid,
            expected_revision=self.store.get_encounter_read(self.oid)['revision'])
        rid = reviews[0]['review_id']
        for face, person in zip(reviews[0]['faces'], faces):
            self.store.set_photo_review_face_decision(rid, face['face_id'], 'ACCEPT_EXISTING_PERSON', person_id=person.person_id)
        return rid

    def test_attach_same_occurrence_existing_pair_preserved_new_pairs_explicit(self):
        rid = self.amendment([self.a, self.b, self.c])
        review = self.store.complete_encounter_identity_review(rid)
        self.assertEqual(len(review['relation_candidates']), 2)
        for pair in review['relation_candidates']:
            self.store.set_encounter_relation_decision(rid, pair['first_ref'], pair['second_ref'], 'EXCLUDE')
        before_media = len(self.store.list_observation_media(self.oid))
        result = self.store.complete_photo_review(rid, 'attach')
        self.assertEqual(result['observation_id'], self.oid)
        self.assertEqual(len(self.store.query_encounters()['events']), 1)
        self.assertEqual(len(self.store.list_observation_media(self.oid)), before_media+1)
        self.assertEqual(len(self.evidence()), 1)
        relations = self.store.get_encounter_read(self.oid)['relations']
        ab = next(row for row in relations if {row['first_person_id'], row['second_person_id']} == {self.a.person_id, self.b.person_id})
        self.assertEqual(ab['support'], 'SHARED_FRAME')
        self.assertEqual(ab['disposition'], 'INCLUDE')
        self.assertEqual(result, self.store.complete_photo_review(rid, 'attach'))
        self.store.rebuild_graph_projection('after-attach-rebuild')
        self.assertEqual(len(self.evidence()), 1)

    def test_attachment_guards_and_rollback(self):
        rid = self.amendment([self.a])
        with self.assertRaisesRegex(ValueError, 'active Attach'):
            self.correct('blocked', event_details={'place_seen': 'Elsewhere'})
        with self.assertRaisesRegex(ValueError, 'unfinished Attach Media review'):
            self.store.archive_person(self.b.person_id, 'archive-blocked')
        competing = self.store.create_init_session('/managed/competing-attach')
        self.store.save_init_session_media(competing.session_id, ['/managed/unplanned-competition.jpg'])
        ids = [item['media_id'] for item in self.store.list_init_session_media(competing.session_id)]
        before = self.store.get_encounter_read(self.oid)
        with self.assertRaisesRegex(ValueError, 'active Attach'):
            self.store.plan_init_session_encounters(competing.session_id, [ids], target_observation_id=self.oid,
                                                      expected_revision=before['revision'])
        self.assertEqual(self.store.list_init_session_encounter_reviews(competing.session_id), [])
        self.store.complete_encounter_identity_review(rid)
        with patch('sentriface.storage.sqlite_helpers._encounter_revision', return_value='changed-after-planning'):
            with self.assertRaisesRegex(ValueError, 'Event changed'):
                self.store.complete_photo_review(rid, 'stale-attach-completion')
        self.assertIsNone(self.store.get_operation('stale-attach-completion'))
        self.assertEqual(self.store.get_encounter_read(self.oid), before)
        with patch('sentriface.storage.sqlite_store._replace_graph_projection', side_effect=RuntimeError('injected')):
            with self.assertRaisesRegex(RuntimeError, 'injected'):
                self.store.complete_photo_review(rid, 'failed-attach')
        self.assertIsNone(self.store.get_operation('failed-attach'))
        self.assertEqual(self.store.get_encounter_read(self.oid), before)
        self.assertEqual(self.store.get_encounter_review(rid)['status'], 'IN_PROGRESS')
        self.assertEqual(len(self.store.query_encounters()['events']), 1)

    def test_dedup_refuses_existing_encounter_media(self):
        with self.assertRaisesRegex(ValueError, 'already belongs'):
            self.amendment([self.a], '/managed/original-pending-0.jpg')
        other = self._finalize(self.store, 'other', [self.c])['observation_id']
        with self.assertRaisesRegex(ValueError, other):
            self.amendment([self.c], '/managed/other-pending-0.jpg')

    def test_attachment_rechecks_exact_media_at_completion(self):
        other = self._finalize(self.store, 'competing-target', [self.c, self.d])['observation_id']
        path = '/managed/competing-photo.jpg'

        def plan(event_id):
            session = self.store.create_init_session('/managed/competing-photo')
            self.store.save_init_session_media(session.session_id, [path])
            ids = [item['media_id'] for item in self.store.list_init_session_media(session.session_id)]
            [review] = self.store.plan_init_session_encounters(session.session_id, [ids], target_observation_id=event_id,
                                                              expected_revision=self.store.get_encounter_read(event_id)['revision'])
            self.store.complete_encounter_identity_review(review['review_id'])
            return review['review_id']

        winner, waiting = plan(other), plan(self.oid)
        self.store.complete_photo_review(winner, 'claim-exact-media')
        before = self.store.get_encounter_read(self.oid)
        with self.assertRaisesRegex(ValueError, f'already belongs to finalized Event {other}'):
            self.store.complete_photo_review(waiting, 'duplicate-exact-media')
        self.assertEqual(self.store.get_encounter_read(self.oid), before)
        self.assertEqual(self.store.get_encounter_review(waiting)['status'], 'IN_PROGRESS')
        self.assertIsNone(self.store.get_operation('duplicate-exact-media'))

    def test_manual_evidence_independent_retirement_retry_and_rollback(self):
        manual = self.store.create_manual_association(self.a.person_id, self.b.person_id, 'manual')
        self.assertEqual(manual, self.store.create_manual_association(self.a.person_id, self.b.person_id, 'manual'))
        self.assertEqual(set(self.store.get_person_neighbors(self.a.person_id)[0].evidence_types), {'MANUAL_ASSOCIATION', 'CO_OBSERVED'})
        with patch('sentriface.storage.sqlite_store._replace_graph_projection', side_effect=RuntimeError('injected')):
            with self.assertRaises(RuntimeError):
                self.store.retire_manual_association(manual['evidence_id'], 'failed-retire')
        self.assertIsNone(self.store.get_operation('failed-retire'))
        retired = self.store.retire_manual_association(manual['evidence_id'], 'retire')
        self.assertEqual(retired, self.store.retire_manual_association(manual['evidence_id'], 'retire'))
        self.assertEqual(self.store.get_person_neighbors(self.a.person_id)[0].evidence_types, ('CO_OBSERVED',))
        with patch('sentriface.storage.sqlite_store._replace_graph_projection', side_effect=RuntimeError('injected')):
            with self.assertRaises(RuntimeError):
                self.store.create_manual_association(self.a.person_id, self.c.person_id, 'failed-create')
        self.assertIsNone(self.store.get_operation('failed-create'))

    def test_manual_assertion_deduplicates_separate_requests_and_canonical_aliases(self):
        original = self.store.create_manual_association(self.a.person_id, self.c.person_id, 'manual-original')
        revision = self.store.get_graph_revision()
        duplicate = self.store.create_manual_association(self.c.person_id, self.a.person_id, 'manual-duplicate')
        self.assertEqual(original, duplicate)
        self.assertEqual(self.store.get_graph_revision(), revision)
        self.store.execute_identity_merge(self.d.person_id, self.c.person_id, 'manual-merge')
        alias = self.store.create_manual_association(self.a.person_id, self.d.person_id, 'manual-alias')
        self.assertEqual(original, alias)
        with self.store._connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM relationship_evidence WHERE active = 1 AND evidence_type = 'MANUAL_ASSOCIATION'").fetchone()[0], 1)
        self.store.retire_manual_association(original['evidence_id'], 'manual-remove')
        replacement = self.store.create_manual_association(self.a.person_id, self.c.person_id, 'manual-replacement')
        self.assertNotEqual(replacement['evidence_id'], original['evidence_id'])
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_attachment_reused_vectors_preserve_actual_media_and_shared_frame(self):
        # These exact vectors already belong to reference photos, not this frame.
        first = self.store.add_embedding(self.a.person_id, (.3, .7), .9, source_image='/managed/reference-a.jpg')
        second = self.store.add_embedding(self.b.person_id, (.4, .6), .9, source_image='/managed/reference-b.jpg')
        rid = self.amendment([self.a, self.b], '/managed/shared-new-frame.jpg')
        self.store.complete_encounter_identity_review(rid)
        result = self.store.complete_photo_review(rid, 'reused-vector-attach')
        self.assertEqual(set(result['embedding_assignments'].values()), {first.embedding_id, second.embedding_id})
        current = self.store.get_encounter_read(self.oid)
        self.assertEqual(current['relations'][0]['support'], 'SHARED_FRAME')
        for person in (self.a, self.b):
            media = [item['media_path'] for item in self.store.list_person_encounter_media(person.person_id)]
            self.assertIn('/managed/shared-new-frame.jpg', media)
            self.assertNotIn('/managed/reference-a.jpg', media)
            self.assertNotIn('/managed/reference-b.jpg', media)
        self.assertEqual(len(self.evidence()), 1)
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_move_face_refuses_active_amendment_without_changing_authority(self):
        rid = self.amendment([self.a])
        with self.store._connect() as conn:
            embedding_id = conn.execute('SELECT embedding_id FROM observation_face_assignments WHERE observation_id = ? AND original_person_id = ?', (self.oid, self.b.person_id)).fetchone()[0]
        before = self.store.get_encounter_read(self.oid)
        with self.assertRaisesRegex(ValueError, 'active Attach'):
            self.store.move_face(embedding_id, self.d.person_id, 'blocked-face-move')
        self.assertEqual(before, self.store.get_encounter_read(self.oid))
        self.assertIsNone(self.store.get_operation('blocked-face-move'))
        self.assertEqual(self.store.get_encounter_review(rid)['status'], 'IN_PROGRESS')

    def test_attachment_can_explicitly_restore_removed_participation(self):
        self.correct('remove-before-attach', participant_correction={'action': 'REMOVE', 'person_id': self.b.person_id})
        rid = self.amendment([self.b])
        review = self.store.complete_encounter_identity_review(rid)
        self.assertEqual(len(review['relation_candidates']), 1)
        for pair in review['relation_candidates']:
            self.store.set_encounter_relation_decision(rid, pair['first_ref'], pair['second_ref'], 'INCLUDE')
        self.store.complete_photo_review(rid, 'restored-by-attachment')
        self.assertEqual(set(self.store.get_encounter_read(self.oid)['participant_ids']), {self.a.person_id, self.b.person_id})
        self.assertEqual(len(self.evidence()), 1)
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_existing_identity_correction_respects_explicit_presence_revisions(self):
        self.correct('add-c-before-correction', participant_correction={'action': 'ADD', 'person_id': self.c.person_id},
                     relations=[self.pair(self.a, self.c), self.pair(self.b, self.c, 'EXCLUDE')])
        self.store.correct_observation_identity(self.oid, self.c.person_id, self.d.person_id, 'legacy-correct-explicit')
        self.assertEqual(set(self.store.get_encounter_read(self.oid)['participant_ids']), {self.a.person_id, self.b.person_id, self.d.person_id})
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_manual_retry_returns_original_result_after_endpoint_merge(self):
        result = self.store.create_manual_association(self.a.person_id, self.c.person_id, 'manual-before-merge')
        self.store.execute_identity_merge(self.c.person_id, self.d.person_id, 'manual-endpoint-merge')
        self.assertEqual(result, self.store.create_manual_association(self.a.person_id, self.c.person_id, 'manual-before-merge'))

    def test_each_correction_rolls_back_before_and_after_authority(self):
        for op, values in [('metadata', {'event_details': {'place_seen': 'Agra'}}),
                           ('remove', {'participant_correction': {'action': 'REMOVE', 'person_id': self.b.person_id}}),
                           ('relation', {'relations': [self.pair(self.a, self.b, 'EXCLUDE')]})]:
            before = self.store.get_encounter_read(self.oid)
            with patch('sentriface.storage.sqlite_store._replace_graph_projection', side_effect=RuntimeError('injected')):
                with self.assertRaises(RuntimeError):
                    self.correct(f'failed-{op}', **values)
            self.assertEqual(before, self.store.get_encounter_read(self.oid))
            self.assertIsNone(self.store.get_operation(f'failed-{op}'))

    def test_schema_upgrade_backup_foreign_keys_repeat_and_rollback(self):
        path = Path(self.temp.name) / 'old.db'
        with sqlite3.connect(path) as conn:
            conn.row_factory = sqlite3.Row
            for migration in _schema_migrations():
                if migration.to_version <= 31:
                    migration.apply(conn)
        old = SQLiteIdentityStore(path, embedding_dim=2)
        from sentriface.storage.sqlite_store import _migrate_31_to_32
        def fail_after_extension(conn):
            _migrate_31_to_32(conn)
            raise RuntimeError('forced amendment migration failure')
        with patch('sentriface.storage.sqlite_store._migrate_31_to_32', fail_after_extension):
            with self.assertRaisesRegex(SchemaMigrationError, 'forced amendment migration failure'):
                old.initialize()
        with sqlite3.connect(path) as conn:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], 31)
            self.assertIsNone(conn.execute("SELECT name FROM sqlite_master WHERE name = 'encounter_participant_revisions'").fetchone())
            self.assertNotIn('target_observation_id', [row[1] for row in conn.execute('PRAGMA table_info(photo_reviews)')])
        old.initialize()
        old.initialize()
        with sqlite3.connect(path) as conn:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
        self.assertTrue(list(old.backup_dir.iterdir()))

    def test_removed_identity_later_merge_preserves_survivor_participation(self):
        self.correct('remove-before-merge', participant_correction={'action': 'REMOVE', 'person_id': self.b.person_id})
        self.store.execute_identity_merge(self.b.person_id, self.a.person_id, 'removed-merge')
        self.assertEqual(self.store.get_encounter_read(self.oid)['participant_ids'], [self.a.person_id])
        self.assertEqual(len(self.store.list_person_sightings(self.a.person_id)), 1)
        self.assertTrue(self.store.validate_graph_projection()['valid'])
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_merge_relation_conflict_can_be_corrected_then_deduplicated(self):
        self.correct('add-for-merge', participant_correction={'action': 'ADD', 'person_id': self.c.person_id},
                     relations=[self.pair(self.a, self.c), self.pair(self.b, self.c, 'EXCLUDE')])
        with self.assertRaisesRegex(EncounterRelationConflict, "combine conflicting Relation decisions in Event") as conflict:
            self.store.preview_identity_merge(self.b.person_id, self.a.person_id)
        self.assertEqual(conflict.exception.observation_id, self.oid)
        self.assertNotIn(self.oid, str(conflict.exception))
        self.correct('resolve-merge', relations=[self.pair(self.b, self.c)])
        self.store.execute_identity_merge(self.b.person_id, self.a.person_id, 'resolved-merge')
        self.assertEqual(set(self.store.get_encounter_read(self.oid)['participant_ids']), {self.a.person_id, self.c.person_id})
        self.assertEqual(len(self.evidence()), 1)
        with self.assertRaisesRegex(OperationRevertRefused, 'safely reversible|Relations'):
            self.store.prepare_operation_revert('resolved-merge')
        self.store.rebuild_graph_projection('merged-rebuild')
        self.assertEqual(len(self.evidence()), 1)
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_attachment_without_faces_keeps_occurrence_and_participants(self):
        rid = self.amendment([])
        self.store.complete_encounter_identity_review(rid)
        result = self.store.complete_photo_review(rid, 'no-face-attachment')
        self.assertEqual(result['observation_id'], self.oid)
        self.assertEqual(set(self.store.get_encounter_read(self.oid)['participant_ids']), {self.a.person_id, self.b.person_id})
        self.assertEqual(len(self.evidence()), 1)
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_all_excluded_attachment_reuses_standalone_media_reference(self):
        path = '/managed/standalone.jpg'
        embedding = self.store.add_embedding(self.d.person_id, (.5, .5), .9, source_image=path)
        rid = self.amendment([self.a], path)
        face = self.store.get_encounter_review(rid)['faces'][0]
        self.store.set_photo_review_face_decision(rid, face['face_id'], 'EXCLUDE')
        self.store.complete_encounter_identity_review(rid)
        self.store.complete_photo_review(rid, 'excluded-attachment')
        self.assertEqual(set(self.store.get_encounter_read(self.oid)['participant_ids']), {self.a.person_id, self.b.person_id})
        self.assertEqual(self.store.list_raw_embeddings_for_person(self.d.person_id)[0].embedding_id, embedding.embedding_id)
        self.assertEqual(self.store.list_person_encounter_media(self.d.person_id), [])
        self.assertEqual(len(self.store.query_encounters()['events']), 1)
        self.assertTrue(self.store.validate_graph_projection()['valid'])

    def test_new_person_attachment_is_nonauthoritative_until_completion(self):
        rid = self.amendment([self.a])
        face = self.store.get_encounter_review(rid)['faces'][0]
        self.store.set_photo_review_face_decision(rid, face['face_id'], 'ACCEPT_NEW_PERSON', new_person_key='new-key', new_person_name='New Person')
        review = self.store.complete_encounter_identity_review(rid)
        self.assertEqual(len(self.store.list_persons()), 4)
        for pair in review['relation_candidates']:
            self.store.set_encounter_relation_decision(rid, pair['first_ref'], pair['second_ref'], 'INCLUDE')
        result = self.store.complete_photo_review(rid, 'new-person-attachment')
        self.assertEqual(result['observation_id'], self.oid)
        self.assertEqual(len(self.store.list_persons()), 5)
        self.assertEqual(len(self.store.get_encounter_read(self.oid)['participant_ids']), 3)
        self.assertEqual(len(self.evidence()), 3)
        self.assertEqual(ReadOnlyIntegrityChecker(self.store.db_path).run().findings, ())

    def test_world_reads_current_metadata_and_participation(self):
        self.correct('world-metadata', event_details={'place_seen': 'Agra'})
        self.correct('world-removal', participant_correction={'action': 'REMOVE', 'person_id': self.b.person_id})
        world = self.store.get_world_graph_v2_read(WorldGraphRequest(detail_level=WorldDetailLevel.EVENT, focus_type='EVENT', focus_id=self.oid))
        self.assertEqual(world.events[0].location, 'Agra')
        self.assertEqual({p['person_id'] for p in world.events[0].participants}, {self.a.person_id})
