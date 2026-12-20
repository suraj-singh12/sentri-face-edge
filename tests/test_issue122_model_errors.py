"""Issue #122 A12: model setup responses carry stable codes, never ONNX Runtime text or paths."""
from __future__ import annotations

import http.client
import json
import threading
from pathlib import Path

import pytest

from sentriface.api_server import create_server
from sentriface.auth import AUTH_COOKIE_NAME
from sentriface.errors import ModelSetupError
from sentriface.model_activation import ModelActivationRefused
from sentriface.model_errors import ModelBundleAlreadyPresent, classify_model_failure, plain_model_message, sanitized_model_detail

PASSWORD = "correct horse battery staple"
RAW_TERMS = ("onnxruntime", "INVALID_PROTOBUF", "InferenceSession", "Traceback", "pybind11", ".model-authority")


def _ort_error(path: str) -> Exception:
    error_type = type("InvalidProtobuf", (RuntimeError,), {"__module__": "onnxruntime.capi.onnxruntime_pybind11_state"})
    return error_type(f"[ONNXRuntimeError] : 7 : INVALID_PROTOBUF : Load model from {path} failed:Protobuf parsing failed.")


@pytest.mark.parametrize("error_type", [ModelSetupError, OSError])
def test_launch_warning_omits_unexpected_details(monkeypatch, error_type):
    from sentriface import api_server

    def fail_startup(*args, **kwargs):
        raise error_type("UnexpectedError /fixture/DummyVendor-secret-202.onnx")

    warnings = []
    monkeypatch.setattr("sys.argv", ["sentriface"])
    monkeypatch.setattr(api_server, "_startup_network_policy", fail_startup)
    monkeypatch.setattr(api_server, "_show_packaged_startup_error", warnings.append)
    assert api_server.main() == 2
    assert len(warnings) == 1
    assert not any(term in warnings[0] for term in ("UnexpectedError", "fixture", "DummyVendor", "onnx"))
    assert "try again" in warnings[0] or "Restart" in warnings[0]


@pytest.mark.parametrize(("exc", "code", "retry"), [
    (_ort_error("/home/operator/.sentriface/models/.model-authority/bundles/abc/detector.onnx"), "model_file_unusable", "choose_both_files"),
    (ModelSetupError("Recognizer must expose exactly one embedding output"), "model_pair_unsupported", "choose_both_files"),
    (ModelSetupError("Model upload reference is unknown or already consumed"), "model_upload_unavailable", "choose_both_files"),
    (ModelActivationRefused("No previous known-good model bundle is retained"), "model_rollback_unavailable", "none"),
    (ModelActivationRefused("Model preparation token expired"), "model_preparation_expired", "prepare_again"),
    (ModelActivationRefused("Prepared active model state is stale"), "model_preparation_stale", "prepare_again"),
    (ModelActivationRefused("Model activation failed; the previous runtime remains active"), "model_activation_failed", "prepare_again"),
    (ModelActivationRefused("The selected model bundle is already active"), "model_already_active", "none"),
    (ModelSetupError("Model bundle was not found"), "model_bundle_unavailable", "choose_both_files"),
    (OSError(28, "No space left on device"), "model_storage_full", "choose_file"),
    (RuntimeError("something nobody anticipated at C:\\Users\\op\\models\\x.onnx"), "model_setup_failed", "choose_both_files"),
])
def test_failures_map_to_stable_codes_and_plain_messages(exc, code, retry):
    failure = classify_model_failure(exc)
    assert (failure.code, failure.retry) == (code, retry)
    body = json.dumps(failure.payload())
    assert not any(term.casefold() in body.casefold() for term in RAW_TERMS)
    assert "/home/" not in body and "C:\\\\" not in body and "Users" not in body


def test_runtime_cause_is_classified_and_detail_is_sanitized():
    try:
        try:
            raise _ort_error("/srv/data/models/.model-authority/bundles/abc/recognizer.onnx")
        except RuntimeError as inner:
            raise ModelActivationRefused("Model activation failed before publication; the current runtime is unchanged") from inner
    except ModelActivationRefused as wrapped:
        failure = classify_model_failure(wrapped)
        detail = sanitized_model_detail(wrapped)
    assert failure.code == "model_activation_failed"
    assert "/srv/data" not in detail and "[REDACTED_PATH]" in detail and len(detail) <= 600


def test_missing_file_status_message_names_only_the_bundle_file():
    code, message = plain_model_message("Model setup file is missing or unreadable: detector.onnx")
    assert code == "model_file_missing" and "detector.onnx" not in message and "/" not in message


class _Server:
    def __init__(self, root: Path):
        self.server = create_server(port=0, data_dir=root / "data", runtime="onnx", debug=False)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        _, token = self.server.auth.signup_initial("owner", "Owner", PASSWORD)
        self.cookie = f"{AUTH_COOKIE_NAME}={token}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def request(self, method, path, payload=None, *, raw: bytes | None = None):
        headers = {"X-SentriFace-Session": self.server.session_token, "Cookie": self.cookie}
        body = raw
        if payload is not None:
            body = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        elif raw is not None:
            headers["Content-Type"] = "application/octet-stream"
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=60)
        try:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read().decode())
        finally:
            connection.close()

    def upload_pair(self):
        ids = {}
        for kind, name in (("detector", "det_500m.onnx"), ("recognizer", "w600k_r50.onnx")):
            status, payload = self.request("POST", f"/api/models/upload?kind={kind}&filename={name}", raw=f"damaged {kind} graph".encode() * 64)
            assert status == 201, payload
            ids[kind] = payload["upload_id"]
        return ids

    def install(self, ids, **options):
        return self.request("POST", "/api/models/install", {
            "combination_id": "buffalo-s-research", "detector_upload_id": ids["detector"],
            "recognizer_upload_id": ids["recognizer"], "accept_responsibility": True, **options,
        })


def _assert_clean(payload, root):
    body = json.dumps(payload)
    assert str(root) not in body
    assert not any(term.casefold() in body.casefold() for term in RAW_TERMS), body


@pytest.mark.parametrize("role", ["viewer", "technician"])
def test_legacy_lineage_inspection_and_binding_require_administrator(tmp_path, role):
    app = _Server(tmp_path)
    try:
        owner = app.server.auth.list_users()[0]
        actor = app.server.auth.get_user(owner["user_id"])
        user = app.server.auth.create_user(actor, "lineage-fixture", "Lineage fixture", PASSWORD, [role])
        account, _ = app.server.auth.login(user["username"], PASSWORD)
        changed_password = PASSWORD + "-changed"
        app.server.auth.change_password(account, PASSWORD, changed_password)
        _, token = app.server.auth.login(user["username"], changed_password)
        app.cookie = f"{AUTH_COOKIE_NAME}={token}"
        for method, path, payload in (
            ("GET", "/api/models/lineage?bundle_id=missing", None),
            ("POST", "/api/models/lineage", {}),
        ):
            status, result = app.request(method, path, payload)
            assert status == 403 and result["required_capability"] == "administer"
    finally:
        app.close()


def test_custom_calibration_is_preserved_and_checked_before_activation(tmp_path):
    import hashlib

    pytest.importorskip("onnxruntime")
    app = _Server(tmp_path)
    try:
        def submit(digest):
            ids = app.upload_pair()
            data = json.dumps({
                "recognizer_sha256": digest,
                "representative_dataset": "synthetic fixture",
                "target_false_match_rate": 0.001,
                "thresholds": {"possible": 0.42, "likely": 0.58, "strong": 0.71},
            }).encode()
            status, upload = app.request("POST", "/api/models/upload?kind=calibration&filename=custom.json", raw=data)
            assert status == 201
            return data, app.install(ids, calibration_upload_id=upload["upload_id"])

        _, (status, failed) = submit("0" * 64)
        assert status == 422 and failed["code"] == "model_calibration_failed"
        assert not app.server.model_bundles.list_bundles()
        digest = hashlib.sha256(b"damaged recognizer graph" * 64).hexdigest()
        data, (status, failed) = submit(digest)
        assert status == 422 and failed["code"] == "model_file_unusable"
        bundle, = app.server.model_bundles.list_bundles()
        assert (bundle.directory / "calibration.json").read_bytes() == data
        assert app.server.model_activation.active_state() is None
    finally:
        app.close()


def test_install_reports_already_active_without_a_retry_candidate(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import patch

    pytest.importorskip("onnxruntime")
    app = _Server(tmp_path)
    try:
        status, _ = app.install(app.upload_pair())
        assert status == 422
        bundle, = app.server.model_bundles.list_bundles()
        active = SimpleNamespace(active_bundle_id=bundle.bundle_id, active_fingerprint=bundle.fingerprint)
        with patch.object(app.server.model_activation, "active_state", return_value=active):
            status, response = app.install(app.upload_pair())
        assert status == 409
        assert response["code"] == "model_already_active"
        assert "candidate_bundle" not in response
        assert response.get("retry", "none") == "none"
        assert app.server.model_bundles.list_bundles() == (bundle,)
    finally:
        app.close()


def test_api_returns_codes_and_a_structured_candidate_for_check_again(tmp_path):
    pytest.importorskip("onnxruntime")
    app = _Server(tmp_path)
    try:
        status, failed = app.install(app.upload_pair())
        assert status == 422 and failed["code"] == "model_file_unusable" and failed["retry"] == "choose_both_files"
        _assert_clean(failed, tmp_path)
        bundle, = app.server.model_bundles.list_bundles()
        calibration = json.loads((bundle.directory / "calibration.json").read_bytes())
        assert calibration["provider"] is None and calibration["calibration_method"] == "sentriface-default"
        logged = [item for item in app.server.events if item["event"] == "model-setup-refused"]
        assert logged and logged[-1]["code"] == "model_file_unusable" and str(tmp_path) not in json.dumps(logged)

        # Re-selecting the same two files finds the copy made by the failed check.
        status, duplicate = app.install(app.upload_pair())
        assert status == 422 and duplicate["code"] == "model_bundle_exists" and duplicate["retry"] == "check_again"
        candidate = duplicate["candidate_bundle"]
        assert set(candidate) >= {"bundle_id", "components", "fingerprint"} and "directory" not in candidate
        _assert_clean(duplicate, tmp_path)
        status, models = app.request("GET", "/api/models/status")
        assert [item["bundle_id"] for item in models["candidate_bundles"]] == [candidate["bundle_id"]]
        assert models["error_code"] and "/" not in models["error"]

        # Check again prepares that exact candidate; the damaged files still fail plainly.
        status, again = app.request("POST", "/api/models/activation/prepare", {"bundle_id": candidate["bundle_id"]})
        assert status == 422 and again["code"] == "model_file_unusable"
        _assert_clean(again, tmp_path)

        status, rollback = app.request("POST", "/api/models/rollback/prepare", {})
        assert status == 409 and rollback["code"] == "model_rollback_unavailable" and rollback["retry"] == "none"
        status, execute = app.request("POST", "/api/models/activation/execute", {"token": "x.y", "operation_id": "6f1c2d1e-4f2b-4c55-9b55-6f3e2f3b8a11"})
        assert status == 409 and execute["code"] == "model_preparation_stale" and execute["committed"] is False
    finally:
        app.close()


def test_duplicate_bundle_error_carries_the_existing_bundle():
    class Bundle:
        def dto(self):
            return {"bundle_id": "b" * 32, "components": {}, "fingerprint": "f" * 64}

    failure = classify_model_failure(ModelBundleAlreadyPresent(Bundle()))
    assert failure.payload()["candidate_bundle"]["bundle_id"] == "b" * 32


def _qa_models():
    import os

    root = Path(os.environ.get("SENTRIFACE_QA_MODELS", "") or "/nonexistent")
    pair = (
        root / os.environ.get("SENTRIFACE_QA_DETECTOR", "det_500m.onnx"),
        root / os.environ.get("SENTRIFACE_QA_RECOGNIZER", "w600k_r50.onnx"),
    )
    return pair if all(path.is_file() for path in pair) else None


@pytest.mark.skipif(_qa_models() is None, reason="Supply an authorized detector and recognizer via SENTRIFACE_QA_MODELS")
def test_real_models_cancel_reselect_check_again_activate_and_reselect_active(tmp_path):
    """Re-selecting the same files resumes a cancelled replacement through the structured candidate."""
    detector, recognizer = _qa_models()
    app = _Server(tmp_path)
    try:
        def upload_real():
            ids = {}
            for kind, path in (("detector", detector), ("recognizer", recognizer)):
                status, payload = app.request("POST", f"/api/models/upload?kind={kind}&filename={path.name}", raw=path.read_bytes())
                assert status == 201, payload
                ids[kind] = payload["upload_id"]
            return ids

        status, prepared = app.install(upload_real())
        assert status == 201 and prepared["preparation"]["token"]
        # The operator cancels the confirmation, then chooses the same two files again.
        status, duplicate = app.install(upload_real())
        assert status == 422 and duplicate["code"] == "model_bundle_exists"
        candidate = duplicate["candidate_bundle"]["bundle_id"]
        assert candidate == prepared["bundle"]["bundle_id"]
        status, again = app.request("POST", "/api/models/activation/prepare", {"bundle_id": candidate})
        assert status == 200
        status, active = app.request("POST", "/api/models/activation/execute", {
            "token": again["preparation"]["token"], "operation_id": "0b7d8c5e-9a41-4d2f-8f53-5b1d0a2c6e77"})
        assert status == 200 and active["ready"] and active["result"]["committed"]
        status, same = app.install(upload_real())
        assert status == 409 and same["code"] == "model_already_active" and "candidate_bundle" not in same
        status, refused = app.request("POST", "/api/models/activation/prepare", {"bundle_id": candidate})
        assert status == 409 and refused["code"] == "model_already_active"
        _assert_clean(refused, tmp_path)
    finally:
        app.close()
