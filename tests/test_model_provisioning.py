import sys

from sentriface.api_server import create_server


def test_packaged_byom_ignores_and_preserves_legacy_sibling_payload(monkeypatch, tmp_path):
    install = tmp_path / "install"
    payload = install / "bundled-models"
    payload.mkdir(parents=True)
    copies = {
        "det_500m.onnx": b"inert detector fixture",
        "w600k_r50.onnx": b"inert recognizer fixture",
        "THIRD-PARTY-MODEL-NOTICE.txt": b"local test notice",
    }
    for name, content in copies.items():
        (payload / name).write_bytes(content)
    monkeypatch.setattr(sys, "executable", str(install / "SentriFaceEdge.exe"))
    server = create_server(port=0, data_dir=tmp_path / "data", runtime="onnx")
    try:
        status = server.model_status(None)
        assert status["ready"] is False
        assert status["error_code"] == "model_file_missing"
        assert server.model_activation.active_state() is None
        assert server.model_bundles.list_bundles() == ()
        assert {entry.name: entry.read_bytes() for entry in payload.iterdir()} == copies
    finally:
        server.server_close()
