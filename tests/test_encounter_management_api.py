from __future__ import annotations

import http.client
import json
import tempfile
import threading
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from sentriface.api_server import create_server
from sentriface.auth import AUTH_COOKIE_NAME
from sentriface.models import DetectedFace, FaceBox, MatchDecision, PendingAddition, QualityReport, QualityStatus
from sentriface.integrity import ReadOnlyIntegrityChecker
from api_auth_helpers import SignInEachTime, clear_required_password
from tests.test_encounter_display_read import photograph


class EncounterManagementApiTest(unittest.TestCase):
    def test_permissions_tombstone_history_corrections_and_manual_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            server = create_server(port=0, data_dir=Path(temp) / 'data', runtime='dev', debug=False)
            admin, token = server.auth.signup_initial('admin-test', 'Administrator', 'administrator test password')
            credentials = {'administrator': ('admin-test', 'administrator test password')}
            for role in ('viewer', 'operator', 'custodian', 'technician'):
                created = server.auth.create_user(admin, f'{role}-test', role, f'{role} test password secure', [role])
                clear_required_password(server, created['user_id'])
                credentials[role] = (f'{role}-test', f'{role} test password secure')
            cookies = SignInEachTime(server, credentials)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                store = server.engine.store
                a, b = [store.create_person(name) for name in ('Alice', 'Bob')]
                faces = []
                paths = [photograph(server.engine.config.data_dir / f"api-{i}.jpg", i+1) for i in range(2)]
                for index, person in enumerate((a, b)):
                    pending_id = f'api-{index}'
                    vector = tuple([1.0-index*.2, index*.2] + [0.0]*(server.engine.config.embedding_dim-2))
                    store.save_pending_addition(PendingAddition(pending_id=pending_id, source_image=str(paths[index]),
                        face=DetectedFace(FaceBox(1, 1, 10, 10, .9), .9), vector=vector, matches=[], decision=MatchDecision.UNKNOWN,
                        quality=QualityReport(QualityStatus.GOOD, .9)))
                    faces.append({'face_id': pending_id, 'staged_face_type': 'PENDING_ADDITION', 'staged_face_id': pending_id})
                store.create_photo_review('api-encounter', 'api-image', faces, media_path=str(paths[0]))
                for index, person in enumerate((a, b)):
                    store.set_photo_review_face_decision('api-encounter', f'api-{index}', 'ACCEPT_EXISTING_PERSON', person_id=person.person_id,
                        recognition_detail={'nested': {'face_geometry': {'x': 99}}})
                completion = str(uuid.uuid4())
                receipt = store.complete_photo_review('api-encounter', completion)
                oid = receipt['observation_id']
                with patch.object(store, "list_all_file_references", wraps=store.list_all_file_references) as references:
                    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                    query = urlencode({"path": str(paths[0]), "session": server.session_token})
                    connection.request("GET", f"/media?{query}", headers={"Cookie": cookies["viewer"]})
                    response = connection.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.read(), paths[0].read_bytes())
                    connection.close()
                    references.assert_not_called()
                def request(method, path, role='administrator', payload=None):
                    connection = http.client.HTTPConnection('127.0.0.1', server.server_address[1], timeout=20)
                    headers = {'X-SentriFace-Session': server.session_token, 'Cookie': cookies[role], 'Content-Type': 'application/json', 'Origin': f'http://127.0.0.1:{server.server_address[1]}'}
                    connection.request(method, path, body=json.dumps(payload) if payload is not None else None, headers=headers)
                    response = connection.getresponse()
                    body = json.loads(response.read())
                    connection.close()
                    return response.status, body
                for role in cookies:
                    status, event = request('GET', f'/api/encounter?observation_id={oid}', role)
                    self.assertEqual(status, 200)
                    self.assertEqual([face['geometry']['box']['x'] for face in event['faces']], [1, 1])
                    self.assertNotIn('face_geometry', json.dumps(event))
                    status, page = request('GET', '/api/encounters?events_mode=1', role)
                    self.assertEqual((status, page['matching_total']), (200, 1))
                    for suffix in ('', '&view=event'):
                        status, review = request('GET', '/api/photo-review?review_id=api-encounter' + suffix, role)
                        self.assertEqual(status, 403 if role in ('viewer', 'technician') else 200)
                        self.assertNotIn('face_geometry', json.dumps(review))
                        self.assertNotIn('source_sha256', json.dumps(review))
                replay = request('POST', '/api/photo-review-complete', payload={'review_id': 'api-encounter', 'operation_id': completion})
                self.assertEqual(replay, (200, receipt))
                self.assertNotIn('face_geometry', json.dumps(replay))
                sample = receipt['embedding_assignments']['api-0']
                store.delete_embedding(sample, str(uuid.uuid4()))
                self.assertIsNone(request('GET', f'/api/encounter?observation_id={oid}', 'viewer')[1]['faces'][0]['geometry'])
                store.restore_deleted_embedding(sample, str(uuid.uuid4()))
                self.assertIsNotNone(request('GET', f'/api/encounter?observation_id={oid}', 'viewer')[1]['faces'][0]['geometry'])
                detail = request('GET', f'/api/encounter?observation_id={oid}')[1]
                correction = {'observation_id': oid, 'operation_id': str(uuid.uuid4()), 'expected_revision': detail['revision'],
                    'event_details': {'place_seen': 'Agra', 'event_mentioned_person_ids': [b.person_id]}}
                for role in ('viewer', 'operator', 'technician'):
                    self.assertEqual(request('POST', '/api/encounter-correct', role, correction)[0], 403)
                status, result = request('POST', '/api/encounter-correct', 'custodian', correction)
                self.assertEqual(status, 200, result)
                self.assertEqual(request('POST', '/api/encounter-correct', 'custodian', correction)[1], result)
                for role in ('viewer', 'technician'):
                    self.assertEqual(request('POST', '/api/encounter-attach-media', role, {})[0], 403)
                association = {'first_person_id': a.person_id, 'second_person_id': b.person_id, 'operation_id': str(uuid.uuid4())}
                self.assertEqual(request('POST', '/api/person-association', 'viewer', association)[0], 403)
                status, manual = request('POST', '/api/person-association', 'operator', association)
                self.assertEqual(status, 200, manual)
                self.assertEqual(request('POST', '/api/person-association', 'operator', association)[1], manual)
                for role in ('viewer', 'technician'):
                    self.assertEqual(request('POST', '/api/person-association-remove', role,
                        {'evidence_id': manual['evidence_id'], 'operation_id': str(uuid.uuid4())})[0], 403)
                store.create_note(a.person_id, 'Remember @Bob', str(uuid.uuid4()), mentioned_person_ids=[b.person_id])
                store.soft_delete_person(b.person_id, str(uuid.uuid4()))
                for path in ('/api/persons', '/api/encounters', f'/api/encounter?observation_id={oid}',
                             f'/api/person?person_id={a.person_id}', f'/api/person?person_id={b.person_id}&view=raw&include_archived=1',
                             f'/api/person-graph?person_id={a.person_id}&version=1', '/api/world-graph?version=2'):
                    status, history = request('GET', path)
                    self.assertEqual(status, 200, (path, history))
                    self.assertNotIn('Unknown person:', json.dumps(history))
                status, profile = request('GET', f'/api/person?person_id={a.person_id}')
                self.assertEqual(profile['relationships'][0]['person']['lifecycle_status'], 'DELETED')
                self.assertEqual(profile['relationships'][0]['person']['allowed_actions'], ['VIEW_HISTORY', 'RESTORE'])
                removed = request('POST', '/api/person-association-remove', 'operator', {'evidence_id': manual['evidence_id'], 'operation_id': str(uuid.uuid4())})
                self.assertEqual(removed[0], 200, removed)
                self.assertTrue(any('CO_OBSERVED' in item.evidence_types for item in store.get_person_neighbors(a.person_id)))
                c = store.create_person('Charlie')
                detail = request('GET', f'/api/encounter?observation_id={oid}')[1]
                status, added = request('POST', '/api/encounter-correct', 'custodian', {
                    'observation_id': oid, 'operation_id': str(uuid.uuid4()), 'expected_revision': detail['revision'],
                    'participant_correction': {'action': 'ADD', 'person_id': c.person_id},
                    'relations': [
                        {'first_person_id': a.person_id, 'second_person_id': c.person_id, 'disposition': 'INCLUDE'},
                        {'first_person_id': b.person_id, 'second_person_id': c.person_id, 'disposition': 'EXCLUDE'},
                    ]})
                self.assertEqual(status, 200, added)
                status, conflict = request('POST', '/api/person-merge-preview', 'custodian',
                    {'source_person_id': c.person_id, 'target_person_id': a.person_id})
                self.assertEqual(status, 409, conflict)
                self.assertEqual(conflict['code'], 'encounter_relation_conflict')
                self.assertEqual(conflict['observation_id'], oid)
                report = ReadOnlyIntegrityChecker(store.db_path, database_key=store.database_key).run()
                self.assertEqual(report.findings, ())
            finally:
                server.shutdown(); server.server_close(); thread.join(timeout=2)
