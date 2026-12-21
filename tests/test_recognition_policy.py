from dataclasses import replace

import pytest

from sentriface import recognition_policy as policy
from sentriface.api_server import create_server
from sentriface.errors import ModelSetupError
from sentriface.storage.sqlite_store import SQLiteIdentityStore


def test_invalid_compiled_build_cannot_grant_flex(monkeypatch):
    monkeypatch.setattr(policy, "__compiled__", True, raising=False)
    for edition in ("source", "", None, "FLEX", "unknown"):
        monkeypatch.setattr(policy, "BUILD_EDITION", edition)
        assert policy.edition() == "edge"


def test_library_admission_and_portable_binding(tmp_path, monkeypatch):
    def library(name):
        store = SQLiteIdentityStore(tmp_path / name)
        store.initialize()
        return store

    monkeypatch.setattr(policy, "BUILD_EDITION", "edge")
    source = library("first.db")
    with pytest.raises(ModelSetupError):
        policy.admit(source, existing=True)
    policy.admit(source, existing=False)
    digest = "edge-v1:960:linear:" + "2" * 64
    source.commit_recognition_policy(policy.SETUP, digest)
    fresh = library("fresh.db")
    policy.admit(fresh, existing=False)
    policy.preserve_on_restore(fresh, source)
    assert source.recognition_policy() == digest
    fresh.commit_recognition_policy(policy.SETUP, "edge-v1:960:linear:" + "1" * 64)
    with pytest.raises(ModelSetupError):
        policy.preserve_on_restore(fresh, source)
    with pytest.raises(ModelSetupError):
        policy.validate_policy(digest[:-1])
    monkeypatch.setattr(policy, "BUILD_EDITION", "flex")
    with pytest.raises(ModelSetupError):
        policy.admit(source, existing=True)
    legacy = library("legacy.db")
    assert policy.admit(legacy, existing=True) == policy.FLEX
    with pytest.raises(ModelSetupError):
        policy.preserve_on_restore(legacy, source)


def test_protected_repair_requires_original_inputs(tmp_path, monkeypatch):
    from test_browser_operator_flows import _model_rollback_server
    import hashlib
    import uuid

    monkeypatch.setattr(policy, "BUILD_EDITION", "edge")
    server, thread, (first,) = _model_rollback_server(tmp_path, bundles=1)
    try:
        binding = server.model_activation.policy()
        assert server.model_status(None)["protected"]
        assert server.models_available()
        with monkeypatch.context() as patch:
            # Ordinary requests rely on the startup verification, not repeated model hashing.
            patch.setattr(server.model_activation, "startup_bundle", lambda: pytest.fail("rehashed"))
            assert server.models_available()
        verified, server.verified_binding = server.verified_binding, "edge-v1:960:linear:" + "9" * 64
        assert not server.models_available()
        server.verified_binding = verified
        pointer = server.model_activation.state_path
        saved = pointer.read_bytes()
        pointer.unlink()
        assert not server.models_available()
        status = server.model_status(None)
        assert status["protected"] and not status["ready"]
        pointer.write_bytes(saved)
        authority = server.model_bundles
        with pytest.raises(ModelSetupError):
            policy.require_match(binding, first.components, server.model_usage,
                                 replace(server.config, min_face_size=88))
        # Simulate a missing file in a sealed bundle. POSIX checks parent write access.
        first.directory.chmod(0o700)
        (first.directory / "recognizer.onnx").chmod(0o600)
        (first.directory / "recognizer.onnx").unlink()
        first.directory.chmod(0o555)
        assert not server.models_available()
        assert not server.model_status(None)["ready"]

        def upload(kind, payload):
            target = authority.begin_upload(kind, "renamed.onnx")
            target.path.write_bytes(payload)
            return authority.complete_upload(
                target, sha256=hashlib.sha256(payload).hexdigest(), size=len(payload),
            ).upload_id

        def repair(recognizer):
            return authority.create_bundle(
                detector_upload_id=upload("detector", b"detector pair 0" * 200),
                recognizer_upload_id=upload("recognizer", recognizer),
                calibration_upload_id=None, calibration_profile=None,
                usage_basis="noncommercial-research", authorized_by="other-owner",
                repair_policy=binding, config=server.config,
            )

        with pytest.raises(ModelSetupError):
            repair(b"other" * 400)
        candidate = repair(b"recognizer pair 0" * 200)
        plan = server.model_activation.prepare_model_activation(candidate.bundle_id)
        server.model_activation.execute(plan["token"], str(uuid.uuid4()),
                                        actor={"user_id": "seed", "username": "seed"})
        server.sync_model_runtime_state()
        assert server.models_available()
        assert server.model_activation.policy() == binding
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="onnx")
    try:
        assert server.model_activation.policy() == binding
        assert not server.models_available()  # Synthetic text fixtures cannot initialize ONNX.
    finally:
        server.server_close()


@pytest.mark.parametrize("damaged", [None, policy.SETUP, policy.FLEX, "edge-v1:960:linear:" + "0" * 64])
def test_damaged_edge_binding_cannot_be_adopted_as_legacy(tmp_path, monkeypatch, damaged):
    store = SQLiteIdentityStore(tmp_path / "library.db", database_key=bytes(range(32)))
    store.initialize()
    store.commit_recognition_policy(None, policy.SETUP)
    store.commit_recognition_policy(policy.SETUP, "edge-v1:960:linear:" + "1" * 64)
    with store._connect() as conn:
        if damaged is None:
            conn.execute("DELETE FROM app_settings WHERE key='recognition_policy_v1'")
        else:
            conn.execute("UPDATE app_settings SET value=? WHERE key='recognition_policy_v1'", (damaged,))
    for product in ("edge", "flex"):
        monkeypatch.setattr(policy, "BUILD_EDITION", product)
        with pytest.raises(ModelSetupError, match="could not be verified"):
            policy.admit(store, existing=True)


def test_command_line_cannot_override_or_replace_protected_inputs(tmp_path, monkeypatch, capsys):
    import sys

    from test_browser_operator_flows import _model_rollback_server
    from sentriface import cli, model_setup

    monkeypatch.setattr(policy, "BUILD_EDITION", "edge")
    server, thread, (first,) = _model_rollback_server(tmp_path, bundles=1)
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)
    data = tmp_path / "data"
    store = server.engine.store
    binding = store.recognition_policy()
    assert policy.protected(binding)
    monkeypatch.setattr(cli, "require_os_network_policy", lambda: None)
    monkeypatch.setattr(cli, "install_offline_guard", lambda: None)
    for option in (["--max-image-edge", "777"], ["--min-quality-score", "0.99"]):
        monkeypatch.setattr(sys, "argv", [
            "sentriface", "--data-dir", str(data), "--runtime", "onnx", *option, "profile",
        ])
        assert cli.main() == 1
        assert policy.PROTECTED in capsys.readouterr().out
    monkeypatch.setattr(policy, "BUILD_EDITION", "source")
    monkeypatch.setattr(sys, "argv", [
        "setup", "--models-dir", str(data / "models"), "--force",
        "--detector-source", str(first.directory / "detector.onnx"),
        "--detector-sha256", first.components["detector"]["sha256"],
        "--recognizer-source", str(first.directory / "recognizer.onnx"),
        "--recognizer-sha256", first.components["recognizer"]["sha256"],
        "--usage-basis", "noncommercial-research", "--authorized-by", "owner",
        "--accept-model-responsibility",
    ])
    assert model_setup.main() == 2
    assert policy.PROTECTED in capsys.readouterr().out
    assert not (data / "models" / "detector.onnx").exists()
    assert store.recognition_policy() == binding


def test_linux_model_setup_opens_the_library_with_its_own_custody(tmp_path, monkeypatch, capsys):
    import secrets
    import sys

    from sentriface import model_setup, secure_storage

    key = secrets.token_bytes(32)
    data = tmp_path / "data"
    data.mkdir()
    store = SQLiteIdentityStore(data / "sentriface.db", database_key=key)
    store.initialize()
    monkeypatch.setattr(policy, "BUILD_EDITION", "edge")
    policy.admit(store, existing=False)
    store.commit_recognition_policy(policy.SETUP, "edge-v1:960:linear:" + "2" * 64)

    def unused(*_args, **_kwargs):
        raise AssertionError("Opened the library with the wrong key custody")

    monkeypatch.setattr(policy, "BUILD_EDITION", "source")
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(sys, "argv", [
        "setup", "--models-dir", str(data / "models"),
        "--detector-source", "d.onnx", "--detector-sha256", "0" * 64,
        "--recognizer-source", "r.onnx", "--recognizer-sha256", "0" * 64,
        "--usage-basis", "noncommercial-research", "--authorized-by", "owner",
        "--accept-model-responsibility",
    ])
    source_key = data / secure_storage.LINUX_SOURCE_KEY_NAME
    for source in (True, False):
        if source:
            source_key.write_bytes(b"fixture")
        else:
            source_key.unlink()
        monkeypatch.setattr(secure_storage, "load_or_create_master_key",
                            unused if source else (lambda data_dir: key))
        monkeypatch.setattr(secure_storage, "load_linux_source_master_key",
                            (lambda data_dir, *, explicit_source_onnx: key) if source else unused)
        assert model_setup.main() == 2
        assert policy.PROTECTED in capsys.readouterr().out


def test_malformed_protected_metadata_reaches_repair(tmp_path):
    from sentriface.model_activation import _read_json
    from sentriface.model_bundle import _read_json_object

    path = tmp_path / "active.json"
    path.write_bytes(bytes([0xFF, 0xFE]) + b"{")
    for reader in (_read_json, _read_json_object):
        with pytest.raises(ModelSetupError, match="malformed"):
            reader(path)


def test_interrupted_first_edge_launch_is_not_a_legacy_library(tmp_path, monkeypatch):
    monkeypatch.setattr(policy, "BUILD_EDITION", "edge")
    data = tmp_path / "data"

    def launch():
        server = create_server(port=0, data_dir=data, runtime="onnx")
        config = server.config
        return server, SQLiteIdentityStore(config.db_path, database_key=config.storage_key)

    def interrupt(store):
        with store._connect() as conn:
            conn.execute("DELETE FROM app_settings WHERE key IN ('recognition_policy_v1', 'recognition_check_v1')")

    server, store = launch()
    server.server_close()
    interrupt(store)
    server, store = launch()
    try:
        assert store.recognition_policy() == policy.SETUP
        server.auth.signup_initial("owner", "Owner", "Correct-horse-battery-9")
    finally:
        server.server_close()
    interrupt(store)
    with pytest.raises(ModelSetupError, match="original edition"):
        launch()
