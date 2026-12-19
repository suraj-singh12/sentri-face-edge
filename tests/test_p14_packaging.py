from __future__ import annotations

import json
import shutil
import struct
import subprocess
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from types import SimpleNamespace

import pytest

from sentriface import __version__
from sentriface._version import APP_VERSION
from sentriface.licensing.public_keys import production_public_keys
from sentriface.runtime_hardening import WindowsShutdownSignal
from scripts import verify_release_lock as lock
from scripts.inspect_release_artifacts import inspect, inspect_distribution
from scripts.write_dependency_inventory import _frontend_runtime_packages, _package_record


ROOT = Path(__file__).resolve().parents[1]


def _write_pe(path: Path, machine: int = 0x8664) -> None:
    payload = bytearray(70)
    payload[:2] = b"MZ"
    struct.pack_into("<I", payload, 0x3C, 64)
    payload[64:68] = b"PE\x00\x00"
    struct.pack_into("<H", payload, 68, machine)
    path.write_bytes(payload)


class _DistributionFixture:
    def __init__(self, metadata: Message, version: str = "1.0") -> None:
        self.metadata = metadata
        self.version = version


@pytest.mark.parametrize(
    "guest,host,translated,expected_host",
    [
        (0, lock.AMD64, False, "AMD64"),
        (lock.AMD64, lock.ARM64, True, "ARM64"),
        (0, lock.ARM64, True, "ARM64"),
        (lock.AMD64, lock.ARM64, False, None),
        (0, lock.ARM64, False, None),
        (0x014C, lock.ARM64, True, None),
        (lock.AMD64, 0, True, None),
        (0, lock.AMD64, True, None),
    ],
)
def test_windows_x64_build_hosts(tmp_path, monkeypatch, guest, host, translated, expected_host):
    _mock_windows_python(tmp_path, monkeypatch, guest=guest, host=host)
    if expected_host:
        assert lock.verify_architecture(translated_x64=translated) == expected_host
    else:
        with pytest.raises(ValueError):
            lock.verify_architecture(translated_x64=translated)


@pytest.mark.parametrize("overrides", [
    {"image": lock.ARM64, "abi": "win-arm64"},
    {"image": lock.ARM64},
    {"abi": "win-arm64"},
    {"bits": 32},
    {"build": 19045},
])
def test_translation_rejects_incompatible_or_conflicting_evidence(tmp_path, monkeypatch, overrides):
    _mock_windows_python(tmp_path, monkeypatch, guest=0, host=lock.ARM64, **overrides)
    with pytest.raises(ValueError):
        lock.verify_architecture(translated_x64=True)


def _mock_windows_python(
    tmp_path, monkeypatch, *, guest, host, image=lock.AMD64, abi="win-amd64", bits=64, build=22631
):
    python = tmp_path / "python.exe"
    _write_pe(python, image)
    monkeypatch.setattr(lock.sys, "executable", str(python))
    monkeypatch.setattr(lock.sys, "getwindowsversion", lambda: SimpleNamespace(build=build), raising=False)
    monkeypatch.setattr(lock, "_windows_machines", lambda: (guest, host))
    monkeypatch.setattr(lock.sysconfig, "get_platform", lambda: abi)
    monkeypatch.setattr(lock, "struct", SimpleNamespace(calcsize=lambda _: bits // 8))


def test_failed_machine_query_and_mismatched_lock_both_block_translation(tmp_path, monkeypatch):
    def failed_query():
        raise OSError("IsWow64Process2 failed")

    monkeypatch.setattr(lock, "_windows_machines", failed_query)
    pins = tmp_path / "requirements.lock"
    pins.write_text("example==1.0\n")
    monkeypatch.setattr(lock.importlib.metadata, "distributions", lambda: [])
    errors = lock.verify(pins, translated_x64=True)
    assert any("IsWow64Process2 failed" in error for error in errors)
    assert "locked package is missing: example==1.0" in errors


@pytest.mark.parametrize("options", [
    [],
    ["-ProductionRelease"],
    ["-DevelopmentBuild", "-SignToolPath", "tool", "-CertificateSubject", "name", "-CertificateThumbprint", "id"],
])
def test_translation_switch_requires_unsigned_development(options):
    shell = shutil.which("powershell") or shutil.which("pwsh")
    if not shell:
        pytest.skip("PowerShell is required")
    result = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-File", str(ROOT / "build_release.ps1"),
         "-AllowTranslatedX64", "-PythonExecutable", "missing-python", *options],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode != 0
    assert "requires an unsigned" in result.stderr


class P14PackagingContractTest(unittest.TestCase):
    def test_dependency_inventory_uses_license_classifier_when_fields_are_absent(self) -> None:
        metadata = Message()
        metadata["Name"] = "example-package"
        metadata["Classifier"] = "License :: OSI Approved :: MIT License"
        record = _package_record(_DistributionFixture(metadata))  # type: ignore[arg-type]
        self.assertEqual(record["license"], "MIT License")

    def test_one_release_version_authority_drives_python_build_and_installer(self) -> None:
        self.assertEqual(__version__, APP_VERSION)
        self.assertRegex(APP_VERSION, r"^\d+\.\d+\.\d+$")
        build = (ROOT / "build_release.ps1").read_text(encoding="utf-8")
        installer = (ROOT / "installer" / "SentriFaceEdge.iss").read_text(encoding="utf-8")
        self.assertIn("src\\sentriface\\_version.py", build)
        self.assertIn('/DMyAppVersion=$Version', build)
        self.assertIn("#error MyAppVersion must be supplied", installer)
        self.assertNotIn('#define MyAppVersion "', installer)

    def test_release_tag_guard_fails_cleanly_without_git_describe(self) -> None:
        build = (ROOT / "build_release.ps1").read_text(encoding="utf-8")
        self.assertIn("git tag --points-at HEAD", build)
        self.assertIn('"rc-v$Version", "release-v$Version"', build)
        self.assertIn("$AcceptedTagsAtHead.Count -ne 1", build)
        self.assertNotIn('$ExpectedTag = "v$Version"', build)
        self.assertNotIn("git describe", build)

    def test_installer_preserves_per_user_authority_and_has_no_activation_helper(self) -> None:
        installer = (ROOT / "installer" / "SentriFaceEdge.iss").read_text(encoding="utf-8")
        folded = installer.casefold()
        self.assertIn("defaultdirname={autopf}\\sentriface edge", folded)
        self.assertNotIn("programdata", folded)
        self.assertNotIn("commonappdata", folded)
        self.assertNotIn("activation", folded)
        self.assertNotIn("[dirs]", folded)
        self.assertIn("--request-shutdown", installer)
        self.assertIn("downgrades are not supported", folded)
        self.assertIn("removesentrifacefirewall", folded)
        self.assertIn("procedure deinitializesetup", folded)
        self.assertIn("previousinstallation", folded)

    def test_one_command_build_uses_locked_isolated_evidence_pipeline(self) -> None:
        build = (ROOT / "build_release.ps1").read_text(encoding="utf-8")
        self.assertIn("requirements-release.lock", build)
        self.assertIn("frontend\\package-lock.json", build)
        self.assertIn("npm --prefix frontend ci", build)
        self.assertIn("scripts\\verify_release_lock.py", build)
        self.assertIn("$PythonExecutable $LockVerifier --architecture-only @ArchitectureArgs", build)
        self.assertIn("$ReleasePython $LockVerifier --lock requirements-release.lock @ArchitectureArgs", build)
        self.assertIn("$ReleasePython @MetadataArguments @ArchitectureArgs", build)
        self.assertIn("scripts\\inspect_release_artifacts.py", build)
        self.assertIn("scripts\\windows_packaged_smoke.py", build)
        self.assertIn("scripts\\write_dependency_inventory.py", build)
        self.assertIn("dist\\windows-x64\\$Version", build)
        self.assertIn("$ProductionRelease", build)
        self.assertIn("$AcceptedTagsAtHead.Count -ne 1", build)
        self.assertNotIn("installer_output", build)
        self.assertIn("Inno Setup 7 or later", build)
        self.assertIn("Install current SentriFace source", build)
        self.assertIn("-p no:cacheprovider", build)
        self.assertIn("--installer", build)

    def test_controlled_machine_signing_uses_exact_nonexportable_identity(self) -> None:
        build = (ROOT / "build_release.ps1").read_text(encoding="utf-8")
        create = (
            ROOT / "packaging" / "windows" / "New-SentriFaceCodeSigningCertificate.ps1"
        ).read_text(encoding="utf-8")
        trust = (
            ROOT / "packaging" / "windows" / "Trust-SentriFaceCodeSigningCertificate.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("CertificateSubject", build)
        self.assertIn("CertificateThumbprint", build)
        self.assertIn("Get-AuthenticodeSignature", build)
        self.assertIn("KeyAlgorithm RSA", create)
        self.assertIn("HashAlgorithm SHA256", create)
        self.assertIn("KeyExportPolicy NonExportable", create)
        self.assertIn("AllowPlaintextExport", create)
        self.assertIn("private key must be non-exportable", build)
        self.assertNotIn("Export-PfxCertificate", create)
        self.assertIn("Cert:\\CurrentUser\\Root", trust)
        self.assertIn("Cert:\\CurrentUser\\TrustedPublisher", trust)
        self.assertIn("ExpectedSubject", trust)

    def test_packaging_has_one_byom_variant_and_preserves_legacy_payloads(self) -> None:
        build = (ROOT / "build_release.ps1").read_text()
        installer = (ROOT / "installer/SentriFaceEdge.iss").read_text()
        installed = (ROOT / "scripts/inspect_installed_variant.ps1").read_text()
        self.assertIn('[ValidateSet("Commercial")]', build)
        self.assertNotIn("acquire_research_models", build)
        self.assertNotIn("bundled-models", installer)
        self.assertIn("Bundled models are not supported", installer)
        self.assertIn("ExactCleanCommercial", installed)
        self.assertIn("must not include a bundled model payload", (ROOT / "scripts/inspect_release_artifacts.py").read_text())

    def test_build_excludes_models_and_requires_native_runtime_components(self) -> None:
        build = (ROOT / "build_release.ps1").read_text(encoding="utf-8")
        self.assertIn("--mode=standalone", build)
        for package in ("sqlcipher3", "onnxruntime", "cv2", "keyring.backends.Windows"):
            self.assertIn(f"--include-package={package}", build)
        self.assertNotIn("packaging\\runtime\\core", build)
        self.assertNotIn("--include-data-file", build)

    def test_amd64_installer_allows_emulation_only_for_translated_development(self) -> None:
        installer_source = (ROOT / "installer" / "SentriFaceEdge.iss").read_text(
            encoding="utf-8"
        )
        self.assertIn("SetupArchitecture=x64", installer_source)
        translated, default = installer_source.split("#ifdef TranslatedX64Development")[1].split("#else", 1)
        self.assertIn("ArchitecturesAllowed=x64compatible", translated)
        self.assertIn("ArchitecturesInstallIn64BitMode=x64compatible", translated)
        self.assertIn("ArchitecturesAllowed=x64os", default)
        self.assertIn("ArchitecturesInstallIn64BitMode=x64os", default)
        self.assertNotIn("x64compatible", default)
        build = (ROOT / "build_release.ps1").read_text(encoding="utf-8")
        self.assertIn('if ($AllowTranslatedX64) {\n        $InnoArguments += "/DTranslatedX64Development"', build)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            distribution = root / "distribution"
            distribution.mkdir()
            for name in (
                "SentriFaceEdge.exe",
                "sentriface.pyd",
                "onnxruntime.dll",
                "cv2.pyd",
                "sqlcipher3.pyd",
            ):
                _write_pe(distribution / name)
            setup = root / "setup.exe"
            _write_pe(setup)
            report = inspect_distribution(
                distribution,
                APP_VERSION,
                installer=setup,
            )
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["installer"]["architecture"], "AMD64")
            _write_pe(setup, 0x014C)
            report = inspect_distribution(
                distribution,
                APP_VERSION,
                installer=setup,
            )
            self.assertTrue(
                any("installer architecture I386" in error for error in report["errors"])
            )
            _write_pe(setup, lock.ARM64)
            _write_pe(distribution / "cv2.pyd", lock.ARM64)
            errors = inspect_distribution(distribution, APP_VERSION, installer=setup)["errors"]
            self.assertTrue(any("installer architecture ARM64" in error for error in errors))
            self.assertTrue(any("PE architecture ARM64: cv2.pyd" in error for error in errors))

    def test_firewall_install_is_exact_and_self_verifying(self) -> None:
        script = (ROOT / "packaging" / "windows" / "Install-OfflinePolicy.ps1").read_text(encoding="utf-8")
        for text in ('Direction = "Outbound"', 'Program = $resolved', 'Action = "Block"', "PolicyStore ActiveStore", "$installedProgram -ine $resolved"):
            self.assertIn(text, script)
        installer = (ROOT / "installer" / "SentriFaceEdge.iss").read_text(encoding="utf-8")
        self.assertIn("ExtractTemporaryFile('Install-OfflinePolicy.ps1')", installer)
        self.assertIn("function PrepareToInstall", installer)
        self.assertIn("SentriFace offline firewall setup or verification failed. Diagnostic log:", installer)
        self.assertNotIn("ssPostInstall then InstallOfflinePolicy", installer)

        self.assertIn('Flags: dontcopy', installer)
        self.assertNotIn('-File ""', installer.split('[Code]', 1)[1])

    def test_public_trust_root_contains_only_ed25519_public_bytes(self) -> None:
        keys = production_public_keys()
        self.assertEqual(set(keys), {"prod-2026-01"})
        self.assertEqual(len(keys["prod-2026-01"]), 32)
        source = (ROOT / "src" / "sentriface" / "licensing" / "public_keys.py").read_text(encoding="utf-8")
        self.assertNotIn("PRIVATE KEY", source)
        self.assertNotIn("private_key", source.casefold())

    def test_artifact_inspector_refuses_model_weights_and_private_keys(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            distribution = Path(temporary)
            for name in ("SentriFaceEdge.exe", "sentriface.pyd", "onnxruntime.dll", "cv2.pyd", "sqlcipher3.pyd"):
                _write_pe(distribution / name)
            self.assertEqual(inspect(distribution, APP_VERSION), [])
            _write_pe(distribution / "unexpected-x86.dll", 0x014C)
            self.assertTrue(any("unexpected Windows PE architecture I386" in item for item in inspect(distribution, APP_VERSION)))
            (distribution / "unexpected-x86.dll").unlink()
            (distribution / "detector.onnx").write_bytes(b"weights")
            self.assertTrue(any("forbidden release content" in item for item in inspect(distribution, APP_VERSION)))
            (distribution / "detector.onnx").unlink()
            (distribution / "cv2" / "data").mkdir(parents=True)
            (distribution / "cv2" / "data" / "haarcascade_frontalface_default.xml").write_text("<cascade/>", encoding="utf-8")
            self.assertTrue(any("forbidden release content" in item for item in inspect(distribution, APP_VERSION)))
            (distribution / "cv2" / "data" / "haarcascade_frontalface_default.xml").unlink()
            (distribution / "secret.txt").write_bytes(b"-----BEGIN PRIVATE KEY-----")
            self.assertTrue(any("private key material" in item for item in inspect(distribution, APP_VERSION)))

    def test_installer_includes_license_notices_and_bounded_verified_shutdown(self) -> None:
        installer = (ROOT / "installer" / "SentriFaceEdge.iss").read_text(encoding="utf-8")
        self.assertIn(
            "LicenseFile=..\\EULA.txt",
            installer,
        )
        self.assertIn('Source: "..\\EULA.txt"; DestDir: "{app}"', installer)
        self.assertIn('Source: "..\\LICENSE"; DestDir: "{app}"', installer)
        self.assertIn('Source: "..\\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"', installer)
        self.assertIn('#define MyPublisher "Suraj Singh"', installer)
        self.assertIn("VersionInfoCopyright={#MyCopyright}", installer)
        copyright_notice = "Copyright (c) 2026 Suraj Singh. All rights reserved."
        self.assertIn(f'#define MyCopyright "{copyright_notice}"', installer)
        proprietary_notice = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn(copyright_notice, proprietary_notice)
        self.assertIn("personal, non-commercial", proprietary_notice)
        self.assertIn("Distribution is restricted to the owner.", proprietary_notice)
        self.assertIn("Keep Microsoft's notices intact.", proprietary_notice)
        eula = (ROOT / "EULA.txt").read_text(encoding="utf-8")
        for required in (
            "contact@sentriface.in",
            "https://sentriface.in",
            "https://downloads.sentriface.in",
            "BYOM",
            "Suraj Singh",
            "Keep Microsoft's notices intact.",
            "human verification",
            "LGPL-2.1+",
            "laws\nof India",
        ):
            self.assertIn(required, eula)
        self.assertIn("function QueryApplicationRunning(var Running: Boolean): Boolean;", installer)
        self.assertIn("function WaitForApplicationExit(TimeoutSeconds: Integer; var Exited: Boolean): Boolean;", installer)
        self.assertIn("function InvokeShutdownHelper(TimeoutSeconds: Integer; var HelperExitCode: Integer): Boolean;", installer)
        self.assertIn("Executed := InvokeShutdownHelper(10, ResultCode);", installer)
        self.assertIn("if ResultCode = 124 then begin", installer)
        self.assertIn("function RequestGracefulShutdown(var FailureReason: String): Boolean;", installer)
        self.assertIn("if ResultCode = 3 then begin", installer)
        self.assertIn("if not RequestGracefulShutdown(ShutdownError) then begin", installer)
        self.assertIn("if not FirewallTouched then exit;", installer)
        self.assertNotIn("Sleep(1500);", installer)
        self.assertNotIn("taskkill", installer.casefold())

    def test_third_party_notices_and_frontend_inventory_cover_commercial_closure(self) -> None:
        notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        for required in (
            "LGPL-2.1",
            "opencv_videoio_ffmpeg",
            "libquadmath",
            "onnxruntime",
            "Inno Setup 7",
            "react",
            "tweetnacl",
            "Corresponding source",
            "vcruntime140_1.dll",
            "third_party_licenses/compliance-manifest.json",
            "third_party_licenses/LGPL_SOURCE_AND_REPLACEMENT.md",
        ):
            self.assertIn(required, notices)
        self.assertNotIn("at least three (3) years", notices)
        frontend_packages = _frontend_runtime_packages(ROOT / "frontend" / "package-lock.json")
        names = {item["name"] for item in frontend_packages}
        self.assertIn("react", names)
        self.assertIn("@mantine/core", names)
        self.assertIn("tweetnacl", names)
        self.assertNotIn("vite", names)
        self.assertNotIn("eslint", names)

    def test_collect_third_party_licenses_generates_verbatim_bundle_and_lgpl_manifest(self) -> None:
        import json
        from scripts.collect_third_party_licenses import collect_compliance_bundle

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "ui.dist"
            (dist / "cv2").mkdir(parents=True)
            (dist / "numpy.libs").mkdir(parents=True)
            (dist / "cv2" / "opencv_videoio_ffmpeg4110_64.dll").write_bytes(b"ffmpeg-dll")
            (dist / "numpy.libs" / "libopenblas64_test.dll").write_bytes(b"openblas-dll")
            fake_frontend = root / "frontend"
            (fake_frontend / "node_modules" / "react").mkdir(parents=True)
            (fake_frontend / "node_modules" / "react" / "LICENSE").write_text("MIT License\nCopyright Meta\n", encoding="utf-8")
            inventory = root / "dependency-inventory.json"
            inventory.write_text(
                json.dumps(
                    {
                        "bundled_packages": [
                            {"name": "sentriface-edge", "version": APP_VERSION, "license": "Proprietary"},
                            {"name": "packaging", "version": "26.3", "license": "Apache-2.0 OR BSD-2-Clause"},
                        ],
                        "frontend_runtime_packages": [
                            {"name": "react", "version": "18.3.1", "license": "MIT"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            out_dir = dist / "third_party_licenses"
            manifest_out = root / "compliance-manifest.json"
            manifest = collect_compliance_bundle(
                inventory_path=inventory,
                distribution_dir=dist,
                frontend_dir=fake_frontend,
                output_dir=out_dir,
                supplemental_dir=ROOT / "packaging" / "licenses",
                manifest_output=manifest_out,
            )
            self.assertEqual(manifest["contract"], "sentriface.distribution-compliance-manifest")
            self.assertEqual(len(manifest["lgpl_native_libraries"]), 2)
            self.assertTrue((out_dir / "tooling" / "InnoSetup-license.txt").is_file())
            self.assertTrue((out_dir / "LGPL_SOURCE_AND_REPLACEMENT.md").is_file())
            self.assertTrue((out_dir / "compliance-manifest.json").is_file())
            self.assertTrue(manifest_out.is_file())
            lgpl_text = (out_dir / "LGPL_SOURCE_AND_REPLACEMENT.md").read_text(encoding="utf-8")
            self.assertIn("opencv_videoio_ffmpeg4110_64.dll", lgpl_text)
            self.assertIn("libopenblas64_test.dll", lgpl_text)
            self.assertNotIn("at least three (3) years", lgpl_text)
            self.assertTrue(
                any(
                    item["id"] == "lgpl-companion-corresponding-source"
                    for item in manifest["unresolved_pre_distribution_obligations"]
                )
            )

    def test_build_lgpl_companion_source_package_binds_detected_dlls(self) -> None:
        import json
        import zipfile
        from scripts.build_lgpl_companion_source import build_companion_source_package

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            compliance_path = root / "compliance-manifest.json"
            compliance_path.write_text(
                json.dumps(
                    {
                        "lgpl_native_libraries": [
                            {
                                "relative_path": "cv2/opencv_videoio_ffmpeg4110_64.dll",
                                "size_bytes": 100,
                                "sha256": "a" * 64,
                            },
                            {
                                "relative_path": "numpy.libs/libopenblas64_test.dll",
                                "size_bytes": 200,
                                "sha256": "b" * 64,
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            cache_dir = root / "cache"
            out_dir = root / "out"

            def fake_download(url: str, dest: Path) -> None:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(f"source-archive:{url}".encode("utf-8"))

            manifest = build_companion_source_package(
                compliance_manifest_path=compliance_path,
                output_dir=out_dir,
                cache_dir=cache_dir,
                version="2.0.0",
                notices_path=ROOT / "THIRD_PARTY_NOTICES.md",
                download_fn=fake_download,
            )
            self.assertEqual(manifest["contract"], "sentriface.lgpl-corresponding-source-manifest")
            self.assertFalse(manifest["three_year_written_offer_assumed"])
            self.assertEqual(len(manifest["source_archives"]), 3)
            bundle = out_dir / manifest["bundle_filename"]
            self.assertTrue(bundle.is_file())
            with zipfile.ZipFile(bundle, "r") as zf:
                names = set(zf.namelist())
            self.assertIn("README.md", names)
            self.assertIn("SHA256SUMS.txt", names)
            self.assertIn("compliance-manifest.json", names)
            self.assertIn("THIRD_PARTY_NOTICES.md", names)
            self.assertIn("sources/ffmpeg-4.4.5.tar.xz", names)
            self.assertIn("sources/OpenBLAS-c2f4bdbb.tar.gz", names)
            self.assertIn("sources/gcc-10.3.0.tar.xz", names)

    def test_installer_shutdown_signal_name_does_not_leak_data_path(self) -> None:
        signal = WindowsShutdownSignal(Path("C:/Users/Secret/AppData/Local/SentriFace"))
        self.assertTrue(signal.name.startswith("Local\\SentriFaceEdge-Shutdown-"))
        self.assertNotIn("Secret", signal.name)


if __name__ == "__main__":
    unittest.main()


def test_commercial_publication_checks_exact_inspection_and_provenance(tmp_path, monkeypatch):
    from scripts.prepare_ci_installer import prepare

    commands = [("init", "-q"), ("add", "."), ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
                                              "commit", "-qm", "Fixture source")]
    version_file = tmp_path / "src/sentriface/_version.py"
    version_file.parent.mkdir(parents=True)
    version_file.write_text(f'APP_VERSION = "{APP_VERSION}"\n')
    (tmp_path / ".gitignore").write_text("dist/\nreference/\nqa-fixtures/\n")
    for command in commands:
        subprocess.run(["git", *command], cwd=tmp_path, check=True)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True).strip()
    reference = tmp_path / "reference"
    reference.mkdir()
    for name in ("SentriFaceEdge.exe", "sentriface.pyd", "onnxruntime.dll", "cv2.pyd", "sqlcipher3.pyd"):
        _write_pe(reference / name)
    dist = tmp_path / "dist/windows-x64" / APP_VERSION
    dist.mkdir(parents=True)
    installer = f"SentriFaceEdge-{APP_VERSION}-Commercial-x64.exe"
    _write_pe(dist / installer)
    report = inspect_distribution(reference, APP_VERSION, installer=dist / installer)
    assert report["status"] == "PASS"
    digest = report["installer"]["sha256"]
    (dist / "artifact-inspection-commercial.json").write_text(json.dumps(report), encoding="utf8")
    (dist / f"{installer}.sha256").write_text(f"{digest}  {installer}\n", encoding="ascii")
    (dist / f"{installer}.provenance.json").write_text(json.dumps({
        "commit": sha, "version": APP_VERSION, "working_tree_clean": True, "development_build": True,
        "authenticode_signed": False, "variant": "Commercial",
        "artifacts": [{"kind": "installer", "name": installer, "sha256": digest,
                       "size": (dist / installer).stat().st_size}],
    }), encoding="utf8")
    monkeypatch.setenv("SENTRIFACE_CI_VARIANT", "Commercial")
    assert prepare(tmp_path) == installer
    assert not (tmp_path / "qa-fixtures/installer-public" / installer.replace("Commercial", "Research")).exists()
