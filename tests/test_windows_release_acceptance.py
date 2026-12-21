import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("windows_release_acceptance", ROOT / "scripts/windows_release_acceptance.py")
acceptance = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(acceptance)
ERROR = acceptance.AcceptanceError


class PriorInstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.installer = self.dir / "SentriFaceEdge-3.1.0-Commercial-x64.exe"
        self.installer.write_bytes(b"published pilot")
        self.asset = {"name": self.installer.name, "size_bytes": 15,
                      "sha256": hashlib.sha256(b"published pilot").hexdigest()}

    def tearDown(self):
        self.tmp.cleanup()

    def manifest(self, **changes):
        path = self.dir / "release-manifest.json"
        path.write_text(json.dumps({"version": "3.1.0", "commit": "a" * 40, "assets": [{**self.asset, **changes}]}))
        return path

    def test_exact_manifest_asset_is_admitted(self):
        admitted = acceptance.verify_installer(self.installer, self.manifest())
        self.assertEqual((admitted["version"], admitted["sha256"]), ("3.1.0", self.asset["sha256"]))

    def test_name_size_and_digest_must_match(self):
        for changes, message in (({"name": "SentriFaceEdge-3.1.0-x64.exe"}, "not listed"),
                                 ({"size_bytes": 16}, "size"), ({"sha256": "0" * 64}, "SHA-256")):
            with self.subTest(message), self.assertRaisesRegex(ERROR, message):
                acceptance.verify_installer(self.installer, self.manifest(**changes))


class PrivateInputTests(unittest.TestCase):
    def write(self, folder, inputs):
        path = Path(folder) / "inputs.json"
        path.write_text(json.dumps(inputs))
        return path

    def test_inputs_need_authorization_and_stay_outside_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ERROR, "authorized"):
                acceptance.load_inputs(self.write(tmp, {"photos": {}}))
            with patch.object(acceptance, "ROOT", Path(tmp).resolve()), self.assertRaisesRegex(ERROR, "outside the checkout"):
                acceptance.load_inputs(self.write(tmp, {"authorization": "owner"}))

    def test_declared_model_hash_and_usage_declaration_are_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "detector.onnx").write_bytes(b"detector")
            pair = {"detector": "detector.onnx", "detector_sha256": "0" * 64, "install": {"accept_responsibility": True}}
            with self.assertRaisesRegex(ERROR, "SHA-256 mismatch"):
                acceptance.load_inputs(self.write(tmp, {"authorization": "owner", "models": pair}))
            pair.update(detector_sha256=hashlib.sha256(b"detector").hexdigest(), install={})
            with self.assertRaisesRegex(ERROR, "usage declaration"):
                acceptance.load_inputs(self.write(tmp, {"authorization": "owner", "models": pair}))

    def test_licence_token_is_read_and_its_path_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "licence.txt").write_text("signed-token\n")
            inputs = acceptance.load_inputs(self.write(tmp, {"authorization": "owner", "license_token_file": "licence.txt"}))
            self.assertEqual(inputs["license_token"], "signed-token")
            self.assertNotIn("license_token_file", inputs)


class ReportTests(unittest.TestCase):
    def test_failure_is_recorded_without_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = acceptance.Report(Path(tmp) / "report.json", "recognition")
            report.step("licence-activated")
            report.finish("FAIL", "AcceptanceError: refused")
            saved = json.loads((Path(tmp) / "report.json").read_text())
            self.assertEqual((saved["status"], saved["steps"][0]["name"]), ("FAIL", "licence-activated"))


if __name__ == "__main__":
    unittest.main()
