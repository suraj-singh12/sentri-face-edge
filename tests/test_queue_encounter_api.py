from __future__ import annotations

import http.client
import json
import tempfile
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from unittest.mock import patch
from pathlib import Path

from sentriface.api_server import create_server
from sentriface.models import DetectedFace, FaceBox, InitFace, QualityReport, QualityStatus
from sentriface.auth import AUTH_COOKIE_NAME
from sentriface.storage.sqlite_helpers import media_content_identity
from tests.api_auth_helpers import bootstrap_admin_cookie, clear_required_password


class QueueEncounterApiTest(unittest.TestCase):
    def test_media_summary_batches_legacy_paths_ids_and_face_counts(self):
        with self._attachment_server() as server:
            store = server.engine.store
            session = store.create_init_session("/managed/batch")
            paths = [f"/managed/batch-{index}.jpg" for index in range(3)]
            store.save_init_session_media(session.session_id, paths)
            queued = {row["media_path"]: row["media_id"] for row in store.list_init_session_media(session.session_id)}
            person = store.create_person("Queue witness")
            for key, path, media_id in (
                ("first", paths[0], "legacy-path-match"),
                ("later", "/managed/rebound.jpg", queued[paths[0]]),
                ("other", "/managed/rebound-other.jpg", queued[paths[1]]),
            ):
                event = store.create_observation(f"queue-{key}", context={"occasion": key}, participant_ids=[person.person_id])
                # Historical imports may retain a registered ID at an older path.
                with store._connect() as conn:
                    conn.execute("""INSERT INTO observation_media(observation_id, media_id, media_path, source, operation_id, created_at)
                                  VALUES (?, ?, ?, 'fixture', ?, '2026-10-01T00:00:00Z')""",
                                 (event.observation_id, media_id, path, f"queue-{key}"))
                store._finalize_observation_without_graph_evidence(event.observation_id, f"finalize-{key}")
            store.set_init_media_excluded(session.session_id, queued[paths[2]], True)
            vector = (1., *([0.] * (server.engine.config.embedding_dim - 1)))
            store.save_init_faces([InitFace(
                init_face_id="queued-summary-face", session_id=session.session_id, group_id="scan",
                source_image=paths[2], face=DetectedFace(FaceBox(0, 0, 20, 20, .9), .9),
                vector=vector, quality=QualityReport(QualityStatus.GOOD, .9),
            )])
            with store._connect() as conn:
                statements = []
                conn.set_trace_callback(statements.append)
                media = {row["media_path"]: row for row in store._init_session_media(conn, session.session_id)}
            self.assertEqual(media[paths[0]]["finalized_encounter"]["occasion"], "first")
            self.assertEqual(media[paths[1]]["finalized_encounter"]["occasion"], "other")
            self.assertIsNone(media[paths[2]]["finalized_encounter"])
            self.assertEqual([media[path]["face_count"] for path in paths], [0, 0, 1])
            self.assertTrue(media[paths[2]]["excluded"])
            self.assertEqual(len(statements), 1)

    def test_revision_checked_regrouping_contract_and_retry(self):
        with self._attachment_server() as server:
            server._test_admin_cookie = bootstrap_admin_cookie(server)
            store = server.engine.store
            session = store.create_init_session("/managed/regroup-api")
            paths = [f"/managed/regroup-api-{index}.jpg" for index in range(2)]
            store.save_init_session_media(session.session_id, paths)
            vector = (1., *([0.] * (server.engine.config.embedding_dim - 1)))
            store.save_init_faces([InitFace(
                init_face_id=f"regroup-api-{index}", session_id=session.session_id, group_id="scan",
                source_image=path, face=DetectedFace(FaceBox(0, 0, 20, 20, .9), .9),
                vector=vector, quality=QualityReport(QualityStatus.GOOD, .9),
            ) for index, path in enumerate(paths)])
            ids = [item["media_id"] for item in store.list_init_session_media(session.session_id)]
            server.engine.plan_init_session_encounters(session.session_id, [ids])
            endpoint = f"/api/queue-encounters?session_id={session.session_id}"
            status, queue = self._request(server, "GET", endpoint)
            self.assertEqual(status, 200)
            payload = {"session_id": session.session_id, "media_groups": [[item] for item in ids],
                       "expected_grouping_revision": queue["grouping"]["revision"], "operation_id": "regroup-api", "detail_sources": [None, None]}
            plan = "/api/queue-encounters-plan"
            self.assertEqual(self._request(server, "POST", plan, {**payload, "operation_id": ""})[0], 400)
            self.assertEqual(self._request(server, "POST", plan, {**payload, "detail_sources": [[]]})[0], 400)
            status, result = self._request(server, "POST", plan, payload)
            self.assertEqual(status, 200)
            self.assertEqual(len(result["reviews"]), 2)
            self.assertEqual(self._request(server, "POST", plan, payload), (status, result))
            self.assertEqual(self._request(server, "POST", plan, {**payload, "operation_id": "stale-api"})[0], 400)

    def test_draft_endpoints_commit_only_after_relations(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
            server._test_admin_cookie = bootstrap_admin_cookie(server)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                store = server.engine.store
                session = store.create_init_session("/managed/api-queue")
                media = ["/managed/api-one.jpg", "/managed/api-two.jpg"]
                store.save_init_session_media(session.session_id, media)
                vector = (1.0, *([0.0] * (server.engine.config.embedding_dim - 1)))
                store.save_init_faces([InitFace(
                    init_face_id=f"api-face-{index}", session_id=session.session_id,
                    group_id=f"api-group-{index}", source_image=path,
                    face=DetectedFace(FaceBox(1, 1, 10, 10, 0.9), 0.9), vector=vector,
                    quality=QualityReport(QualityStatus.GOOD, 0.9),
                ) for index, path in enumerate(media)])
                status, snapshot = self._request(server, "GET", f"/api/queue-encounters?session_id={session.session_id}")
                self.assertEqual(status, 200)
                self.assertEqual(len(snapshot["media"]), 2)
                media_id = snapshot["media"][0]["media_id"]
                selection = {"session_id": session.session_id, "media_id": media_id, "excluded": True}
                status, removed = self._request(server, "POST", "/api/queue-media-selection", selection)
                self.assertEqual(status, 200)
                self.assertTrue(next(item for item in removed["media"] if item["media_id"] == media_id)["excluded"])
                status, _ = self._request(server, "POST", "/api/queue-encounters-plan", {"session_id": session.session_id, "media_groups": [[item["media_id"] for item in snapshot["media"]]]})
                self.assertNotEqual(status, 200)
                status, _ = self._request(server, "POST", "/api/queue-media-selection", {**selection, "excluded": False})
                self.assertEqual(status, 200)
                status, planned = self._request(server, "POST", "/api/queue-encounters-plan", {
                    "session_id": session.session_id,
                    "media_groups": [[item["media_id"] for item in snapshot["media"]]],
                })
                self.assertEqual(status, 200)
                review_id = planned["reviews"][0]["review_id"]
                status, _ = self._request(server, "POST", "/api/queue-media-selection", selection)
                self.assertNotEqual(status, 200)
                status, event = self._request(server, "POST", "/api/queue-encounter-event", {
                    "review_id": review_id,
                    "event_details": {"date": "2026-09-28", "time_precision": "unknown", "event_occasion": "Meeting"},
                })
                self.assertEqual(status, 200)
                self.assertEqual(event["review"]["phase"], "IDENTITIES")
                status, groups = self._request(server, "GET", f"/api/queue-groups?session_id={session.session_id}")
                self.assertEqual(status, 200)
                first_group = next(group for group in groups["groups"] if any(
                    face["init_face_id"] == "api-face-0" for face in group["faces"]
                ))
                status, skipped = self._request(server, "POST", "/api/queue-skip", {
                    "session_id": session.session_id, "group_id": first_group["group_id"],
                })
                self.assertEqual(status, 200)
                self.assertEqual(skipped["review"]["identity_resolved"], 0)
                self.assertEqual(store.query_encounters()["events"], [])
                status, rejected_skip = self._request(server, "POST", "/api/queue-encounter-decision", {
                    "review_id": review_id, "face_ids": ["api-face-0"], "decision": "SKIP",
                })
                self.assertNotEqual(status, 200)
                for index in range(2):
                    status, decision = self._request(server, "POST", "/api/queue-encounter-decision", {
                        "review_id": review_id, "face_ids": [f"api-face-{index}"],
                        "decision": "ACCEPT_NEW_PERSON", "new_person_key": f"api-person-{index}",
                        "new_person_name": f"Person {index}",
                    })
                    self.assertEqual(status, 200)
                    self.assertEqual(decision["review"]["identity_resolved"], index + 1)
                self.assertEqual(store.query_encounters()["events"], [])
                status, ready = self._request(server, "POST", "/api/queue-encounter-identities-complete", {
                    "review_id": review_id,
                })
                self.assertEqual(status, 200)
                pair = ready["review"]["relation_candidates"][0]
                status, relation = self._request(server, "POST", "/api/queue-encounter-relation", {
                    "review_id": review_id, "first_ref": pair["first_ref"],
                    "second_ref": pair["second_ref"], "disposition": "EXCLUDE",
                })
                self.assertEqual(status, 200)
                self.assertEqual(relation["review"]["relations"][0]["disposition"], "EXCLUDE")
                completion = {"review_id": review_id, "operation_id": str(uuid.uuid4())}
                status, completed = self._request(server, "POST", "/api/queue-encounter-complete", completion)
                self.assertEqual(status, 200)
                self.assertEqual(completed["result"]["graph_evidence_count"], 0)
                retry_status, retry = self._request(server, "POST", "/api/queue-encounter-complete", completion)
                self.assertEqual(retry_status, 200)
                self.assertEqual(retry["result"], completed["result"])
                self.assertEqual(len(store.query_encounters()["events"]), 1)
                self.assertEqual(len(store.list_observation_media(completed["result"]["observation_id"])), 2)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)

    def test_draft_duplicate_guard_and_combined_candidates_after_regrouping(self):
        with tempfile.TemporaryDirectory() as temp:
            server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
            server._test_admin_cookie = bootstrap_admin_cookie(server)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                store = server.engine.store
                session = store.create_init_session("/managed/draft-api")
                paths = [f"/managed/draft-api-{index}.jpg" for index in range(3)]
                store.save_init_session_media(session.session_id, paths)
                vector = (1.0, *([0.0] * (server.engine.config.embedding_dim - 1)))
                store.save_init_faces([InitFace(init_face_id=f"draft-api-{index}", session_id=session.session_id, group_id=f"group_{index:04d}", source_image=path, face=DetectedFace(FaceBox(1, 1, 10, 10, 0.9), 0.9), vector=vector, quality=QualityReport(QualityStatus.BAD if index == 0 else QualityStatus.GOOD, 0.9)) for index, path in enumerate(paths)])
                _, planned = self._request(server, "POST", "/api/queue-encounters-plan", {"session_id": session.session_id, "media_groups": [[item["media_id"] for item in store.list_init_session_media(session.session_id)]]})
                review_id = planned["reviews"][0]["review_id"]
                self._request(server, "POST", "/api/queue-encounter-event", {"review_id": review_id, "event_details": {"time_precision": "unknown"}})
                first = {"review_id": review_id, "face_ids": ["draft-api-0"], "decision": "ACCEPT_NEW_PERSON", "new_person_key": "tony", "new_person_name": "Tony", "quality_choices": {"draft-api-0": "PROOF_ONLY"}}
                status, _ = self._request(server, "POST", "/api/queue-encounter-decision", first)
                self.assertEqual(status, 200)
                status, duplicate = self._request(server, "POST", "/api/proof-only-duplicate-check", {"review_id": review_id, "session_id": session.session_id, "group_id": "stale-scan-group", "face_ids": ["draft-api-1"]})
                self.assertEqual(status, 200)
                self.assertEqual(duplicate["candidates"][0]["draft_person_key"], "tony")
                attempt = {**first, "face_ids": ["draft-api-1"], "new_person_key": "tony2", "new_person_name": "Tony 2"}
                status, _ = self._request(server, "POST", "/api/queue-encounter-decision", attempt)
                self.assertNotEqual(status, 200)
                self.assertEqual(store.get_encounter_review(review_id)["identity_resolved"], 1)
                status, _ = self._request(server, "POST", "/api/queue-encounter-decision", {**attempt, "new_person_key": "tony", "new_person_name": "Tony"})
                self.assertEqual(status, 200)
                for quality_only in (True, False):
                    status, _ = self._request(server, "POST", "/api/queue-quality-policy", {"session_id": session.session_id, "quality_only": quality_only})
                    self.assertEqual(status, 200)
                    status, groups = self._request(server, "GET", f"/api/queue-groups?session_id={session.session_id}")
                    self.assertEqual(status, 200)
                    self.assertEqual(groups["quality_only"], quality_only)
                    self.assertEqual(groups["groups"][0]["matches"][0]["draft_person_key"], "tony")
                    self.assertTrue(groups["groups"][0]["matches"][0]["draft_created"])
                    status, browse = self._request(server, "GET", f"/api/queue-person-candidates?session_id={session.session_id}&group_id={groups['groups'][0]['group_id']}")
                    self.assertEqual(status, 200)
                    self.assertEqual(browse["candidates"][0]["name"], "Tony")
                    # Include committed NO_FACE authority in the active-draft
                    # browse projection, rather than only draft-created people.
                    committed = store.create_person("Committed without face")
                    status, with_committed = self._request(server, "GET", f"/api/queue-person-candidates?session_id={session.session_id}&group_id={groups['groups'][0]['group_id']}")
                    self.assertEqual(status, 200)
                    self.assertIn(committed.person_id, {item["person_id"] for item in with_committed["candidates"]})
                    store.permanently_delete_person(committed.person_id, operation_id=f"remove-committed-{quality_only}")
                self.assertEqual(store.list_embeddings(), [])
                self.assertEqual(store.list_persons(), [])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)

    def test_deferred_group_can_be_resumed_while_other_groups_are_pending(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev", debug=False)
            server._test_admin_cookie = bootstrap_admin_cookie(server)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                store = server.engine.store
                session = store.create_init_session("/managed/deferred")
                media = [f"/managed/deferred-{index}.jpg" for index in range(3)]
                store.save_init_session_media(session.session_id, media)
                dimensions = server.engine.config.embedding_dim
                store.save_init_faces([InitFace(
                    init_face_id=f"deferred-face-{index}", session_id=session.session_id,
                    group_id=f"deferred-group-{index}", source_image=path,
                    face=DetectedFace(FaceBox(1, 1, 10, 10, 0.9), 0.9),
                    vector=tuple(1.0 if axis == index else 0.0 for axis in range(dimensions)),
                    quality=QualityReport(QualityStatus.GOOD, 0.9),
                ) for index, path in enumerate(media)])
                _, snapshot = self._request(server, "GET", f"/api/queue-encounters?session_id={session.session_id}")
                _, planned = self._request(server, "POST", "/api/queue-encounters-plan", {
                    "session_id": session.session_id, "media_groups": [[item["media_id"] for item in snapshot["media"]]],
                })
                review_id = planned["reviews"][0]["review_id"]
                self._request(server, "POST", "/api/queue-encounter-event", {
                    "review_id": review_id,
                    "event_details": {"date": "2026-09-28", "time_precision": "unknown", "event_occasion": "Meeting"},
                })
                status, _ = self._request(server, "POST", "/api/queue-encounter-decision", {
                    "review_id": review_id, "face_ids": ["deferred-face-0"], "decision": "ACCEPT_NEW_PERSON",
                    "new_person_key": "deferred-person-0", "new_person_name": "Person 0",
                })
                self.assertEqual(status, 200)
                _, groups = self._request(server, "GET", f"/api/queue-groups?session_id={session.session_id}")
                deferred = next(group for group in groups["groups"] if any(
                    face["init_face_id"] == "deferred-face-1" for face in group["faces"]
                ))
                status, skipped = self._request(server, "POST", "/api/queue-skip", {
                    "session_id": session.session_id, "group_id": deferred["group_id"],
                })
                self.assertEqual((status, skipped["resumed"]), (200, 0))
                status, resumed = self._request(server, "POST", "/api/queue-resume-skipped", {"session_id": session.session_id})
                self.assertEqual((status, resumed["resumed"]), (200, 1))
                statuses = {group["group_id"]: group["status"] for group in resumed["groups"]}
                self.assertEqual(statuses[deferred["group_id"]], "pending")
                for index in (1, 2):
                    status, _ = self._request(server, "POST", "/api/queue-encounter-decision", {
                        "review_id": review_id, "face_ids": [f"deferred-face-{index}"], "decision": "ACCEPT_NEW_PERSON",
                        "new_person_key": f"deferred-person-{index}", "new_person_name": f"Person {index}",
                    })
                    self.assertEqual(status, 200)
                status, ready = self._request(server, "POST", "/api/queue-encounter-identities-complete", {"review_id": review_id})
                self.assertEqual(status, 200)
                self.assertEqual(ready["review"]["phase"], "RELATIONS")
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)

    @contextmanager
    def _attachment_server(self):
        with tempfile.TemporaryDirectory() as temp:
            server = create_server(port=0, data_dir=Path(temp) / "data", runtime="dev")
            bootstrap_admin_cookie(server)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                yield server
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)

    @staticmethod
    def _finalized_target(store, name, media_path=None):
        person = store.create_person(name)
        media = []
        if media_path:
            vector = (1.0, *([0.0] * (store.embedding_dim - 1)))
            store.add_embedding(person.person_id, vector, 1.0, source_image=str(media_path))
            media = [{"media_id": media_content_identity(str(media_path)), "media_path": str(media_path)}]
        event = store.create_observation(f"{name}-create", participant_ids=[person.person_id], media=media)
        store._finalize_observation_without_graph_evidence(event.observation_id, f"{name}-finalize")
        return store.get_encounter_read(event.observation_id)

    def test_attachment_classification_and_validated_dismissal(self):
        with self._attachment_server() as server:
            store = server.engine.store
            objects = server.engine.config.data_dir / "uploads" / "objects"
            objects.mkdir(parents=True, exist_ok=True)
            target_media = objects / "target.jpg"
            other_media = objects / "other.jpg"
            unique_media = objects / "unique.jpg"
            for path in (target_media, other_media, unique_media):
                path.write_bytes(path.name.encode())
            target = self._finalized_target(store, "target", target_media)
            other = self._finalized_target(store, "other", other_media)

            def stage(paths, *, source=objects):
                session = store.create_init_session(str(source),
                    target_observation_id=target["observation_id"], expected_revision=target["revision"])
                store.save_init_session_media(session.session_id, [str(path) for path in paths])
                return session.session_id

            def read(session_id):
                status, queue = self._request(server, "GET", f"/api/queue-encounters?session_id={session_id}")
                self.assertEqual(status, 200)
                self.assertEqual(queue["session_id"], session_id)
                self.assertEqual(queue["attachment"]["observation_id"], target["observation_id"])
                self.assertEqual(queue["reviews"], [])
                return queue["attachment"]["recovery_state"]

            def dismiss(session_id):
                return self._request(server, "DELETE", f"/api/queue-session?session_id={session_id}&dismiss_attachment=true")

            empty = stage([])
            failed = stage([])
            store.mark_targeted_scan_failed(failed)
            conflicting = stage([other_media])
            mixed = stage([target_media, other_media, unique_media])
            excluded = stage([unique_media])
            store.set_init_media_excluded(excluded, media_content_identity(str(unique_media)), True)
            batch = objects.parent / "batches" / "shared"
            batch.mkdir(parents=True)
            unscanned = batch / "unscanned.jpg"
            unscanned.write_bytes(b"photo another session still needs to scan")
            sharing = store.create_init_session(str(batch))
            satisfied = stage([target_media], source=batch)
            for session_id, state in ((empty, "unknown"), (failed, "preparation_failed"), (conflicting, "other_event"),
                                      (mixed, "retryable"), (excluded, "excluded"), (satisfied, "already_attached")):
                self.assertEqual(read(session_id), state)
                self.assertEqual(self._request(server, "GET", "/api/queue-sessions?view=count"),
                                 (200, {"unresolved_face_count": 0, "by_session": {}}))
                if session_id != satisfied:
                    status, _ = dismiss(session_id)
                    self.assertEqual(status, 400)
                    self.assertEqual(read(session_id), state)

            admin = server.auth.authenticate(server._test_admin_cookie.split("=", 1)[1])
            viewer = server.auth.create_user(admin, "queue-viewer", "Viewer", "synthetic viewer password", ["viewer"])
            clear_required_password(server, viewer["user_id"])
            operator = server.auth.create_user(admin, "queue-operator", "Operator", "synthetic operator password", ["operator"])
            clear_required_password(server, operator["user_id"])
            _, token = server.auth.login("queue-viewer", "synthetic viewer password")
            server._test_admin_cookie = f"{AUTH_COOKIE_NAME}={token}"
            self.assertEqual(self._request(server, "GET", f"/api/encounter?observation_id={target['observation_id']}")[0], 200)
            self.assertEqual(self._request(server, "GET", f"/api/queue-encounters?session_id={satisfied}")[0], 403)
            self.assertEqual(dismiss(satisfied)[0], 403)
            for path in ("/api/review-faces-reopen", "/api/review-face-edit"):
                self.assertEqual(self._request(server, "POST", path, {"review_id": "other"})[0], 403)
            _, token = server.auth.login("queue-operator", "synthetic operator password")
            server._test_admin_cookie = f"{AUTH_COOKIE_NAME}={token}"

            self.assertEqual(read(satisfied), "already_attached")
            self.assertEqual(dismiss(satisfied), (200, {"deleted": True, "session_id": satisfied}))
            self.assertIsNone(store.get_init_session(satisfied))
            self.assertEqual(store.get_init_session(sharing.session_id), sharing)
            self.assertEqual(unscanned.read_bytes(), b"photo another session still needs to scan")
            self.assertEqual(read(mixed), "retryable")
            self.assertEqual(read(conflicting), "other_event")
            self.assertEqual(store.get_encounter_read(target["observation_id"]), target)
            self.assertEqual(store.get_encounter_read(other["observation_id"]), other)
            self.assertEqual(target_media.read_bytes(), b"target.jpg")
            # This no-face media has no init_face or Event reference. A different
            # draft's init_session_media row still protects it during cleanup.
            self.assertEqual(self._request(server, "DELETE", f"/api/queue-session?session_id={excluded}")[0], 200)
            self.assertEqual(unique_media.read_bytes(), b"unique.jpg")
            self.assertEqual(read(mixed), "retryable")
            self.assertFalse(list(server.engine.cleanup.journal_dir.glob("*.json")))

    def test_attachment_dismiss_refuses_scan_before_first_staged_media(self):
        import cv2
        import numpy as np

        with self._attachment_server() as server:
            store = server.engine.store
            target = self._finalized_target(store, "scan-target")
            source = server.engine.config.data_dir / "uploads" / "scan.png"
            source.parent.mkdir(exist_ok=True)
            pixels = np.random.default_rng(102).integers(0, 255, (240, 240, 3), dtype=np.uint8)
            self.assertTrue(cv2.imwrite(str(source), pixels))
            started, release = threading.Event(), threading.Event()
            validate = store.validate_encounter_media

            def pause_first_media(path):
                started.set()
                if not release.wait(timeout=10):
                    raise TimeoutError("test did not release the scan")
                return validate(path)

            payload = {"path": str(source), "target_observation_id": target["observation_id"],
                       "expected_revision": target["revision"], "force_bad_quality": True}
            with patch.object(store, "validate_encounter_media", side_effect=pause_first_media), ThreadPoolExecutor(1) as executor:
                future = executor.submit(self._request, server, "POST", "/api/queue-scan", payload)
                try:
                    self.assertTrue(started.wait(timeout=8))
                    session_id = store.list_init_sessions()[0].session_id
                    endpoint = f"/api/queue-encounters?session_id={session_id}"
                    status, queue = self._request(server, "GET", endpoint)
                    self.assertEqual(status, 200)
                    self.assertEqual(queue["media"], [])
                    self.assertEqual(queue["attachment"]["recovery_state"], "scanning")
                    discard = f"/api/queue-session?session_id={session_id}"
                    self.assertEqual(self._request(server, "DELETE", discard)[0], 400)
                    self.assertEqual(self._request(server, "DELETE", discard + "&dismiss_attachment=true")[0], 400)
                    self.assertEqual(self._request(server, "POST", "/api/encounter-attach-media", {
                        "session_id": session_id, "observation_id": target["observation_id"],
                        "expected_revision": target["revision"], "media_ids": ["not-ready"],
                    })[0], 400)
                finally:
                    release.set()
                self.assertEqual(future.result(timeout=10)[0], 200)
            status, queue = self._request(server, "GET", endpoint)
            self.assertEqual(status, 200)
            self.assertEqual(queue["attachment"]["recovery_state"], "retryable")
            self.assertEqual(len(queue["media"]), 1)
            self.assertEqual(self._request(server, "POST", "/api/encounter-attach-media", {
                "session_id": session_id, "observation_id": target["observation_id"],
                "expected_revision": target["revision"], "media_ids": [queue["media"][0]["media_id"]],
            })[0], 200)
            status, review = self._request(server, "GET", endpoint)
            self.assertEqual(status, 200)
            self.assertEqual(review["attachment"]["recovery_state"], "active_review")
            total = sum(item["identity_total"] for item in review["reviews"])
            self.assertGreater(total, 0)
            self.assertEqual(store.unresolved_queue_faces(), {session_id: total})
            self.assertEqual(self._request(server, "DELETE", discard + "&dismiss_attachment=true")[0], 400)
            self.assertEqual(store.get_encounter_read(target["observation_id"]), target)

    @staticmethod
    def _request(server, method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        try:
            headers = {
                "X-SentriFace-Session": server.session_token,
                "Cookie": server._test_admin_cookie,
            }
            if body is not None:
                headers.update({"Content-Type": "application/json", "Content-Length": str(len(body))})
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read().decode("utf-8"))
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
