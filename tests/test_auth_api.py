from __future__ import annotations

import http.client
import json
import tempfile
import threading
import unittest
from uuid import uuid4
from pathlib import Path

from sentriface.api_server import create_server
from sentriface.auth import AuthError

from api_auth_helpers import SignInEachTime, clear_required_password


PASSWORD = "correct horse battery staple"


class AuthenticationApiTest(unittest.TestCase):
    def test_person_notes_save_preserves_an_archived_graph_neighbor(self) -> None:
        with self._running_server() as server:
            server.auth.signup_initial("owner", "Owner", PASSWORD)
            cookie = self._login_cookie(server, "owner", PASSWORD)
            store = server.engine.store
            person = store.create_person("Profile owner")
            archived = store.create_person("Historical contact")
            active = store.create_person("Current contact")
            old_note = "Met @Historical contact"
            store.update_person_notes(
                person.person_id, old_note, "", "Owner", str(uuid4()), [archived.person_id],
            )
            store.archive_person(archived.person_id, str(uuid4()))
            new_note = old_note + " and @Current contact"
            status, response, _ = self._request(server, "POST", "/api/person-notes", {
                "person_id": person.person_id,
                "notes": new_note,
                "expected_previous_notes": old_note,
                "mentioned_person_ids": [archived.person_id, active.person_id],
                "operation_id": str(uuid4()),
            }, cookie=cookie)
            self.assertEqual(status, 200, response)
            self.assertEqual(response["notes"], new_note)
            self.assertEqual(
                {item["person"]["person_id"]: item["person"]["lifecycle_status"]
                 for item in response["associations"]},
                {archived.person_id: "ARCHIVED", active.person_id: "ACTIVE"},
            )

    def test_person_profile_defaults_to_effective_view_for_every_entry_point(self) -> None:
        with self._running_server() as server:
            server.auth.signup_initial("owner", "Owner", PASSWORD)
            cookie = self._login_cookie(server, "owner", PASSWORD)
            status, created, _ = self._request(server, "POST", "/api/person-create", {
                "name": "Profile Entry", "rank": "Visitor", "country": "India",
                "importance": "Regular", "added_by": "Someone Else",
                "seen_date": "2026-09-23", "seen_time": "10:00",
                "place_seen": "Office", "individual_count": 0,
                "event_occasion": "Visit", "operation_id": str(uuid4()),
            }, cookie=cookie)
            self.assertEqual(status, 200, created)
            self.assertEqual(created["person"]["metadata"]["added_by"], "Owner")
            person_id = created["person"]["person_id"]
            # People and recognition use the same URL; a fresh direct request
            # exercises the reload path without relying on frontend state.
            for suffix in ("", "&view=effective", "&view=raw"):
                status, profile, _ = self._request(server, "GET", f"/api/person?person_id={person_id}{suffix}", cookie=cookie)
                self.assertEqual(status, 200, profile)
                self.assertEqual(profile["person"]["person_id"], person_id)
            status, _, _ = self._request(server, "GET", f"/api/person?person_id={person_id}&view=invalid", cookie=cookie)
            self.assertEqual(status, 400)

    def test_first_run_signup_cookie_status_and_logout(self) -> None:
        with self._running_server() as server:
            status, payload, _ = self._request(server, "GET", "/api/profile")
            self.assertEqual(status, 428)
            self.assertEqual(payload["code"], "setup_required")

            status, payload, headers = self._request(server, "POST", "/api/auth/signup", {
                "username": "owner", "display_name": "Machine Owner", "password": PASSWORD,
            })
            self.assertEqual(status, 201)
            self.assertTrue(payload["authenticated"])
            cookie_header = headers["set-cookie"]
            self.assertIn("HttpOnly", cookie_header)
            self.assertIn("SameSite=Strict", cookie_header)
            cookie = cookie_header.split(";", 1)[0]

            status, payload, _ = self._request(server, "GET", "/api/auth/status", cookie=cookie)
            self.assertEqual(status, 200)
            self.assertEqual(payload["user"]["roles"], ["administrator"])

            status, payload, headers = self._request(server, "POST", "/api/auth/logout", {}, cookie=cookie)
            self.assertEqual(status, 200)
            self.assertTrue(payload["logged_out"])
            self.assertIn("Max-Age=0", headers["set-cookie"])

    def test_backend_enforces_each_role_boundary(self) -> None:
        with self._running_server() as server:
            admin, _ = server.auth.signup_initial("owner", "Owner", PASSWORD)
            self.assertEqual(self._request(server, "GET", "/api/encounters")[0], 401)
            administrator_cookie = self._login_cookie(server, "owner", PASSWORD)
            self.assertEqual(self._request(server, "GET", "/api/encounters", cookie=administrator_cookie)[0], 200)
            self.assertNotEqual(self._request(server, "POST", "/api/encounters", {}, cookie=administrator_cookie)[0], 200)
            users = {}
            for role in ("viewer", "operator", "custodian", "technician"):
                users[role] = server.auth.create_user(admin, role, role.title(), f"{role} password long enough", [role])
                clear_required_password(server, users[role]["user_id"])

            def login(role):
                # One sign-in at a time: each role signs in again before acting.
                return self._login_cookie(server, role, f"{role} password long enough")
            for role in ("viewer", "operator", "custodian", "technician"):
                with self.subTest(profile_role=role):
                    status, profile, _ = self._request(server, "GET", "/api/profile", cookie=login(role))
                    self.assertEqual(status, 200)
                    self.assertEqual(profile["application"]["database_schema_version"], 38)
                    if role == "technician":
                        self.assertIn("hardware", profile)
                        self.assertIn("storage_security", profile)
                    else:
                        self.assertEqual(set(profile), {
                            "application", "runtime", "hardware_tier", "recovery_readiness", "index", "model_usage",
                        })
                        self.assertEqual(set(profile["index"]), {"degraded_reason"})
                        self.assertEqual(set(profile["model_usage"]), {"research_only"})
            self.assertEqual(self._request(server, "GET", "/api/events", cookie=login("viewer"))[0], 403)
            self.assertEqual(self._request(server, "GET", "/api/encounters", cookie=login("viewer"))[0], 200)
            self.assertNotEqual(self._request(server, "POST", "/api/encounters", {}, cookie=login("viewer"))[0], 200)
            self.assertEqual(self._request(server, "POST", "/api/person-archive", {"person_id": "missing"}, cookie=login("viewer"))[0], 403)
            self.assertEqual(self._request(server, "POST", "/api/person-restore", {"person_id": "missing"}, cookie=login("viewer"))[0], 403)
            self.assertEqual(self._request(server, "POST", "/api/backups/restore", {"backup_id": "missing"}, cookie=login("viewer"))[0], 403)
            self.assertEqual(self._request(server, "GET", "/api/encounters", cookie=login("operator"))[0], 200)
            self.assertEqual(self._request(server, "POST", "/api/queue-photo-discard", {}, cookie=login("viewer"))[0], 403)
            self.assertEqual(self._request(server, "POST", "/api/queue-cancel", {"job_id": "role-test"}, cookie=login("operator"))[0], 200)
            self.assertEqual(self._request(server, "POST", "/api/person-archive", {"person_id": "missing"}, cookie=login("operator"))[0], 403)
            self.assertEqual(self._request(server, "POST", "/api/backups/restore", {"backup_id": "missing"}, cookie=login("operator"))[0], 403)
            self.assertEqual(self._request(server, "GET", "/api/encounters", cookie=login("custodian"))[0], 200)
            self.assertNotEqual(self._request(server, "POST", "/api/person-archive", {"person_id": "missing"}, cookie=login("custodian"))[0], 403)
            person = server.engine.store.create_person("Archived history")
            server.engine.store.archive_person(person.person_id, "role-archive")
            status, historical, _ = self._request(server, "GET", f"/api/person?person_id={person.person_id}&include_archived=1&view=raw", cookie=login("viewer"))
            self.assertEqual(status, 200)
            self.assertEqual(historical["person"]["lifecycle_status"], "ARCHIVED")
            status, restored, _ = self._request(server, "POST", "/api/person-restore", {"person_id": person.person_id, "operation_id": str(uuid4())}, cookie=login("custodian"))
            self.assertEqual(status, 200)
            self.assertEqual(restored["lifecycle_status"], "ACTIVE")
            archived = server.engine.store.create_person("Still archived")
            server.engine.store.archive_person(archived.person_id, "role-archive-kept")
            binned = server.engine.store.create_person("Binned history")
            server.engine.store.soft_delete_person(binned.person_id, "role-delete")
            status, collection, _ = self._request(server, "GET", "/api/persons", cookie=login("viewer"))
            self.assertEqual(status, 200)
            self.assertEqual({item["name"] for item in collection["archived_persons"]}, {"Still archived", "Binned history"})
            self.assertEqual(collection["statistics"]["archived"]["people_count"], 1)
            self.assertEqual(collection["statistics"]["bin"]["people_count"], 1)
            self.assertEqual(collection["sort_orders"]["bin"]["name"], [binned.person_id])
            self.assertEqual(collection["sort_orders"]["archived"]["name"], [archived.person_id])
            binned_payload = next(item for item in collection["archived_persons"] if item["person_id"] == binned.person_id)
            self.assertEqual(binned_payload["allowed_actions"], ["VIEW_HISTORY", "RESTORE"])
            self.assertEqual(self._request(server, "POST", "/api/person-restore", {"person_id": binned.person_id, "operation_id": str(uuid4())}, cookie=login("operator"))[0], 403)
            status, restored, _ = self._request(server, "POST", "/api/person-restore", {"person_id": binned.person_id, "operation_id": str(uuid4())}, cookie=login("custodian"))
            self.assertEqual(status, 200)
            self.assertEqual(restored["previous_lifecycle_status"], "DELETED")
            self.assertEqual(restored["lifecycle_status"], "ACTIVE")
            status, collection, _ = self._request(server, "GET", "/api/persons", cookie=login("viewer"))
            self.assertIn(binned.person_id, {item["person_id"] for item in collection["persons"]})
            self.assertEqual(collection["statistics"]["bin"]["people_count"], 0)
            self.assertEqual(self._request(server, "POST", "/api/backups/restore", {"backup_id": "missing"}, cookie=login("custodian"))[0], 403)
            self.assertEqual(self._request(server, "GET", "/api/encounters", cookie=login("technician"))[0], 200)
            self.assertEqual(self._request(server, "GET", "/api/events", cookie=login("technician"))[0], 200)
            status, created, _ = self._request(server, "POST", "/api/backups", {}, cookie=login("technician"))
            self.assertEqual(status, 200)
            backup_id = created["backup"]["backup_id"]
            self.assertEqual(self._request(server, "DELETE", f"/api/backups/{backup_id}?confirm={backup_id}", cookie=login("technician"))[0], 403)
            self.assertEqual(self._request(server, "POST", "/api/backups/restore", {"backup_id": backup_id}, cookie=login("technician"))[0], 403)

    def test_combined_operator_technician_has_both_capabilities_without_recovery(self) -> None:
        with self._running_server() as server:
            owner, _ = server.auth.signup_initial("owner", "Owner", PASSWORD)
            combined = server.auth.create_user(
                owner, "combined", "Combined Test", PASSWORD, ["operator", "technician"],
            )
            clear_required_password(server, combined["user_id"])
            cookie = self._login_cookie(server, "combined", PASSWORD)
            for path in ("/api/queue-sessions?view=count", "/api/events", "/api/backups"):
                with self.subTest(path=path):
                    self.assertEqual(self._request(server, "GET", path, cookie=cookie)[0], 200)
            for method, path in (
                ("GET", "/api/recovery/destinations"), ("POST", "/api/recovery/configure"),
                ("POST", "/api/person-archive"), ("POST", "/api/backups/restore"),
                ("POST", "/api/license/activate"), ("GET", "/api/users"),
            ):
                with self.subTest(path=path):
                    self.assertEqual(self._request(server, method, path, cookie=cookie)[0], 403)

    def test_expired_person_refuses_an_authenticated_direct_restore(self) -> None:
        with self._running_server() as server:
            server.auth.signup_initial("owner", "Owner", PASSWORD)
            cookie = self._login_cookie(server, "owner", PASSWORD)
            person = server.engine.store.create_person("Expired profile")
            server.engine.store.soft_delete_person(person.person_id, "expire-profile")
            with server.engine.store._connect() as conn:
                conn.execute("UPDATE persons SET restore_until = ? WHERE person_id = ?", (
                    "2000-01-01T00:00:00+00:00", person.person_id,
                ))
            _, collection, _ = self._request(server, "GET", "/api/persons", cookie=cookie)
            _, profile, _ = self._request(
                server, "GET", f"/api/person?person_id={person.person_id}&view=raw", cookie=cookie,
            )
            for item in (collection["archived_persons"][0], profile["person"]):
                self.assertEqual(item["recovery_status"], "EXPIRED")
                self.assertEqual(item["allowed_actions"], ["VIEW_HISTORY"])
            operation_id = str(uuid4())
            status, payload, _ = self._request(server, "POST", "/api/person-restore", {
                "person_id": person.person_id, "operation_id": operation_id,
            }, cookie=cookie)
            self.assertEqual(status, 422)
            self.assertEqual(payload["reason"], "person_recovery_expired")
            self.assertIsNone(server.engine.store.get_operation(operation_id))

    def test_ended_sessions_report_why_they_ended(self) -> None:
        with self._running_server() as server:
            admin, _ = server.auth.signup_initial("owner", "Owner", PASSWORD)
            user = server.auth.create_user(admin, "asha", "Asha", "asha password long enough", ["operator"])
            uid = user["user_id"]
            clear_required_password(server, uid)

            def assert_ended(cookie, reason, text):
                status, payload, _ = self._request(server, "GET", "/api/profile", cookie=cookie)
                self.assertEqual(status, 401)
                self.assertEqual(payload["code"], "authentication_required")
                self.assertEqual(payload["session_ended"]["reason"], reason)
                self.assertIn(text, payload["error"])
                status, auth_status, _ = self._request(server, "GET", "/api/auth/status", cookie=cookie)
                self.assertEqual(status, 200)
                self.assertFalse(auth_status["authenticated"])
                self.assertEqual(auth_status["session_ended"]["reason"], reason)

            cookie = self._login_cookie(server, "asha", "asha password long enough")
            server.auth.update_user(admin, uid, "Asha", ["viewer"], False)
            assert_ended(cookie, "access_changed", "changed this account's access")

            cookie = self._login_cookie(server, "asha", "asha password long enough")
            server.auth.update_user(admin, uid, "Asha K", ["viewer"], False)
            assert_ended(cookie, "account_updated", "updated this account")

            cookie = self._login_cookie(server, "asha", "asha password long enough")
            server.auth.reset_password(admin, uid, "asha new password long enough")
            assert_ended(cookie, "password_reset", "password was reset")

            cookie = self._login_cookie(server, "asha", "asha new password long enough")
            server.auth.update_user(admin, uid, "Asha K", ["viewer"], True)
            assert_ended(cookie, "account_disabled", "disabled this account")

            server.auth.update_user(admin, uid, "Asha K", ["viewer"], False)
            cookie = self._login_cookie(server, "asha", "asha new password long enough")
            self.assertEqual(self._request(server, "POST", "/api/auth/logout", {}, cookie=cookie)[0], 200)
            status, payload, _ = self._request(server, "GET", "/api/profile", cookie=cookie)
            self.assertEqual(status, 401)
            self.assertIsNone(payload["session_ended"])
            self.assertEqual(payload["error"], "Sign in to continue")

            status, payload, _ = self._request(server, "GET", "/api/auth/status")
            self.assertIsNone(payload["session_ended"])

    def test_stale_page_session_after_restart_has_a_reload_code(self) -> None:
        with self._running_server() as server:
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=20)
            try:
                connection.request("GET", "/api/auth/status", headers={"X-SentriFace-Session": "from-a-previous-run"})
                response = connection.getresponse()
                payload = json.loads(response.read().decode("utf-8"))
            finally:
                connection.close()
            self.assertEqual(response.status, 401)
            self.assertEqual(payload["code"], "page_session_expired")
            self.assertIn("Reload", payload["error"])

    def test_disaster_recovery_requires_explicit_administrator_acknowledgement(self) -> None:
        with self._running_server() as server:
            admin, _ = server.auth.signup_initial("owner", "Machine Owner", PASSWORD)
            viewer = server.auth.create_user(admin, "viewer", "Viewer", "viewer password long enough", ["viewer"])
            clear_required_password(server, viewer["user_id"])
            cookies = SignInEachTime(server, {"admin": ("owner", PASSWORD), "viewer": ("viewer", "viewer password long enough")})

            status, readiness, _ = self._request(server, "GET", "/api/recovery/readiness", cookie=cookies["viewer"])
            self.assertEqual(status, 200)
            self.assertFalse(readiness["ready"])
            self.assertFalse(readiness["acknowledged"])
            self.assertNotIn("destination", readiness)

            status, destinations, _ = self._request(server, "GET", "/api/recovery/destinations", cookie=cookies["admin"])
            self.assertEqual(status, 200)
            self.assertIsInstance(destinations["destinations"], list)
            self.assertEqual(self._request(server, "GET", "/api/recovery/destinations", cookie=cookies["viewer"])[0], 403)
            forged = {"selection_id": "0" * 64}
            for role, expected in (("viewer", 403), ("admin", 422)):
                status, rejection, _ = self._request(
                    server, "POST", "/api/recovery/configure", forged, cookie=cookies[role],
                )
                self.assertEqual(status, expected)
                if role == "admin":
                    self.assertEqual(rejection["reason"], "safety_copy_destination_unavailable")
            self.assertFalse(server.recovery.status()["configured"])

            status, _, _ = self._request(
                server,
                "POST",
                "/api/recovery/acknowledge",
                {"acknowledge_risk": True, "acknowledgement_version": readiness["acknowledgement_version"]},
                cookie=cookies["viewer"],
            )
            self.assertEqual(status, 403)

            status, payload, _ = self._request(
                server,
                "POST",
                "/api/recovery/acknowledge",
                {"acknowledge_risk": False, "acknowledgement_version": readiness["acknowledgement_version"]},
                cookie=cookies["admin"],
            )
            self.assertEqual(status, 422)
            self.assertEqual(payload["reason"], "acknowledgement_required")

            status, payload, _ = self._request(
                server,
                "POST",
                "/api/recovery/acknowledge",
                {"acknowledge_risk": True, "acknowledgement_version": readiness["acknowledgement_version"]},
                cookie=cookies["admin"],
            )
            self.assertEqual(status, 200)
            self.assertTrue(payload["readiness"]["acknowledged"])
            self.assertFalse(payload["readiness"]["ready"])
            self.assertEqual(payload["readiness"]["acknowledged_by"], "Machine Owner")

            status, profile, _ = self._request(server, "GET", "/api/profile", cookie=cookies["viewer"])
            self.assertEqual(status, 200)
            self.assertTrue(profile["recovery_readiness"]["acknowledged"])
            self.assertNotIn("recovery", profile)
    def test_lockout_and_last_administrator_protection(self) -> None:
        with self._running_server() as server:
            admin, _ = server.auth.signup_initial("owner", "Owner", PASSWORD)
            with self.assertRaises(AuthError) as caught:
                server.auth.update_user(admin, admin.user_id, "Owner", ["viewer"], False)
            self.assertEqual(caught.exception.code, "last_administrator")
            for _ in range(4):
                status, payload, _ = self._request(server, "POST", "/api/auth/login", {"username": "owner", "password": "wrong password value"})
                self.assertEqual(status, 401)
                self.assertEqual(payload["code"], "invalid_credentials")
            status, payload, _ = self._request(server, "POST", "/api/auth/login", {"username": "owner", "password": "wrong password value"})
            self.assertEqual(status, 429)
            self.assertEqual(payload["code"], "account_locked")
            self.assertEqual(self._request(server, "POST", "/api/auth/login", {"username": "owner", "password": PASSWORD})[0], 429)
            recovered = server.auth.emergency_reset_administrator("owner", "new administrator password")
            self.assertEqual(recovered.username, "owner")
            self.assertEqual(self._request(server, "POST", "/api/auth/login", {"username": "owner", "password": "new administrator password"})[0], 200)

    @staticmethod
    def _running_server():
        class Context:
            def __enter__(self):
                self.temp = tempfile.TemporaryDirectory()
                self.server = create_server(port=0, data_dir=Path(self.temp.name) / "data", runtime="dev", debug=False)
                self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
                self.thread.start()
                return self.server

            def __exit__(self, exc_type, exc, traceback):
                self.server.shutdown()
                self.server.server_close()
                self.thread.join(timeout=5)
                self.temp.cleanup()
        return Context()

    def _login_cookie(self, server, username: str, password: str) -> str:
        status, _, headers = self._request(server, "POST", "/api/auth/login", {"username": username, "password": password})
        self.assertEqual(status, 200)
        return headers["set-cookie"].split(";", 1)[0]

    @staticmethod
    def _request(server, method: str, path: str, payload: dict | None = None, *, cookie: str = ""):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"X-SentriFace-Session": server.session_token}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if cookie:
            headers["Cookie"] = cookie
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=20)
        try:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw.decode("utf-8")), {key.casefold(): value for key, value in response.getheaders()}
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()


class AuthenticatedAttributionTest(unittest.TestCase):
    def test_nested_added_by_fields_name_the_signed_in_account(self):
        from sentriface.api_server import _with_authenticated_attribution

        payload = {
            "added_by": "Typed",
            "recognition_detail": {"added_by": ""},
            "new_person_metadata": {"rank": "R", "added_by": ""},
            "notes": "keep",
        }
        result = _with_authenticated_attribution(payload, {"display_name": "Owner", "username": "owner"})
        self.assertEqual(result["added_by"], "Owner")
        self.assertEqual(result["recognition_detail"]["added_by"], "Owner")
        self.assertEqual(result["new_person_metadata"]["added_by"], "Owner")
        self.assertEqual(result["new_person_metadata"]["rank"], "R")
        self.assertEqual(result["notes"], "keep")
