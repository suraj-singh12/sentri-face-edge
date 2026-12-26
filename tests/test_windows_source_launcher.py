from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "run.ps1"
POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")


def _run_launcher(
    *arguments: str, env: dict[str, str], script: Path = LAUNCHER
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            POWERSHELL,
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            *arguments,
        ],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        # A cold PowerShell process competes with parallel CI packaging jobs.
        # Bound launcher smoke tests without treating runner load as a hang.
        timeout=120,
        check=False,
    )


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "Windows PowerShell is required")
class WindowsSourceLauncherTest(unittest.TestCase):
    def _run(
        self, *arguments: str, env: dict[str, str], script: Path = LAUNCHER
    ) -> subprocess.CompletedProcess[str]:
        return _run_launcher(*arguments, env=env, script=script)

    def test_help_does_not_bootstrap_and_documents_modes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            env = dict(os.environ, LOCALAPPDATA=temporary)
            result = self._run("help", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("dev|onnx|desktop|models|reset|help", result.stdout)
        # The desktop window stays opt-in and labelled unreleased (#239).
        self.assertIn("opt-in desktop window (unreleased)", result.stdout)
        self.assertIn("installed-product", result.stdout)

    def test_moved_requirements_preserve_existing_dependency_fingerprint(self) -> None:
        # Run the launcher's fingerprint calculation without installing packages or starting the UI.
        launcher = LAUNCHER.read_text(encoding="utf-8")
        start = launcher.index("$DependencyFiles =")
        end = launcher.index("$FingerprintFile =", start)
        with tempfile.TemporaryDirectory() as temporary:
            script = Path(temporary) / "fingerprint.ps1"
            script.write_text(
                "$ErrorActionPreference = 'Stop'\n"
                "$ProjectDir = $PWD.Path\n"
                + launcher[start:end]
                + "\n$DependencyFingerprint\n",
                encoding="utf-8-sig",
            )
            result = self._run(env=dict(os.environ), script=script)
        self.assertEqual(result.returncode, 0, result.stderr)
        files = [
            ROOT / "pyproject.toml",
            ROOT / "requirements/requirements-runtime.txt",
            ROOT / "requirements/requirements-test.txt",
            ROOT / "requirements/requirements-index.txt",
            ROOT / "requirements-release.lock",
        ]
        material = "\n".join(
            f"{path.name}={hashlib.sha256(path.read_bytes()).hexdigest().upper()}" for path in files
        )
        self.assertEqual(result.stdout.strip(), hashlib.sha256(material.encode()).hexdigest())

    def test_reset_helper_is_exactly_scoped_to_windows_development_credentials(self) -> None:
        helper = (ROOT / "scripts" / "reset_windows_dev_credentials.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('Path(local_app_data) / "SentriFace-Dev"', helper)
        self.assertIn('Path(local_app_data) / "SentriFace"', helper)
        self.assertIn("supplied != expected", helper)
        self.assertIn('"SentriFace Edge storage"', helper)
        self.assertIn('"SentriFace Edge disaster recovery"', helper)
        self.assertNotIn("CredEnumerate", helper)

    def test_launcher_refuses_product_authority_and_nested_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            product = Path(temporary) / "SentriFace"
            for target in (product, product / "nested"):
                env = dict(
                    os.environ,
                    LOCALAPPDATA=temporary,
                    SENTRIFACE_DEV_DATA_DIR=str(target),
                )
                result = self._run("help", env=env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("installed-product data directory", result.stderr)

    def test_reset_removes_only_default_development_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            local = Path(temporary)
            development = local / "SentriFace-Dev"
            production = local / "SentriFace"
            development.mkdir()
            production.mkdir()
            (development / "remove.txt").write_text("development", encoding="utf-8")
            (production / "preserve.txt").write_text("production", encoding="utf-8")
            env = dict(os.environ, LOCALAPPDATA=temporary)
            env.pop("SENTRIFACE_DEV_DATA_DIR", None)
            # The release suite can invoke its venv Python without activating it.
            # Make the launcher's PATH fallback find that same locked interpreter.
            env["PATH"] = os.pathsep.join((str(Path(sys.executable).parent), env.get("PATH", "")))
            result = self._run("reset", "--yes", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(development.exists())
            self.assertEqual(
                (production / "preserve.txt").read_text(encoding="utf-8"),
                "production",
            )

    def test_reset_refuses_custom_development_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            custom = Path(temporary) / "custom-development"
            custom.mkdir()
            marker = custom / "preserve.txt"
            marker.write_text("preserve", encoding="utf-8")
            env = dict(
                os.environ,
                LOCALAPPDATA=temporary,
                SENTRIFACE_DEV_DATA_DIR=str(custom),
            )
            result = self._run("reset", "--yes", env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(marker.is_file())


DEPENDENCY_FILES = (
    "pyproject.toml",
    "requirements/requirements-runtime.txt",
    "requirements/requirements-test.txt",
    "requirements/requirements-index.txt",
    "requirements-release.lock",
)


@unittest.skipUnless(POWERSHELL, "PowerShell is required")
class SourceLauncherProfileTest(unittest.TestCase):
    """Development profile forwarding (#242) without bootstrapping or starting the UI."""

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        # Windows runners report TEMP as an 8.3 short path. The launcher prints
        # the long form, so compare against the resolved directory.
        self.root = Path(os.path.realpath(self._temporary.name))
        self.checkout = self.root / "checkout"
        self.record = self.root / "python-argv.txt"
        self.local = self.root / "local"
        self.local.mkdir()
        self.checkout.mkdir()
        shutil.copy2(LAUNCHER, self.checkout / "run.ps1")
        for name in DEPENDENCY_FILES:
            (self.checkout / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, self.checkout / name)
        self.env = dict(os.environ, LOCALAPPDATA=str(self.local), SENTRIFACE_TEST_ARGV=str(self.record))
        self.env.pop("SENTRIFACE_DEV_DATA_DIR", None)
        venv = self.checkout / ".venv312"
        if os.name == "nt":
            # A real AMD64 Python 3.12 venv whose imports resolve to recording stubs.
            subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True, timeout=120)
            stubs = self.root / "stubs"
            (stubs / "sentriface").mkdir(parents=True)
            for module in ("cv2", "onnxruntime", "pytest", "sqlcipher3"):
                (stubs / f"{module}.py").write_text("", encoding="utf-8")
            (stubs / "sentriface" / "__init__.py").write_text("", encoding="utf-8")
            (stubs / "sentriface" / "ui.py").write_text(
                "import os, sys\n"
                "with open(os.environ['SENTRIFACE_TEST_ARGV'], 'a', encoding='utf-8') as record:\n"
                "    record.write('\\n'.join(['-m', 'sentriface.ui', *sys.argv[1:]]) + '\\n--end--\\n')\n",
                encoding="utf-8",
            )
            self.env["PYTHONPATH"] = str(stubs)
        else:
            # PowerShell on macOS and Linux resolves Scripts\python.exe with a forward slash.
            python = venv / "Scripts" / "python.exe"
            python.parent.mkdir(parents=True)
            python.write_text(
                "#!/bin/sh\n"
                '[ "$1" = "-c" ] && exit 0\n'
                'printf "%s\\n" "$@" "--end--" >> "$SENTRIFACE_TEST_ARGV"\n',
                encoding="utf-8",
            )
            python.chmod(0o755)
        material = "\n".join(
            f"{Path(name).name}={hashlib.sha256((ROOT / name).read_bytes()).hexdigest().upper()}"
            for name in DEPENDENCY_FILES
        )
        (venv / ".sentriface-dependencies.sha256").write_text(
            hashlib.sha256(material.encode()).hexdigest(), encoding="ascii",
        )

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def _launch(self, *arguments: str) -> tuple[subprocess.CompletedProcess[str], list[list[str]]]:
        result = _run_launcher(*arguments, env=self.env, script=self.checkout / "run.ps1")
        calls = []
        if self.record.exists():
            calls = [call.splitlines() for call in self.record.read_text(encoding="utf-8").split("--end--\n")[:-1]]
        return result, calls

    def test_profile_port_and_custom_data_root_are_forwarded(self) -> None:
        custom = self.root / "custom development root"
        self.env["SENTRIFACE_DEV_DATA_DIR"] = str(custom)
        for mode, runtime in (
            ("dev", ["--runtime", "dev"]),
            ("onnx", ["--runtime", "onnx", "--allow-unpackaged-source-onnx"]),
        ):
            for profile in ("civilian", "defence"):
                self.record.unlink(missing_ok=True)
                result, calls = self._launch(mode, "--port", "8790", "--profile", profile)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls, [[
                    "-m", "sentriface.ui", *runtime, "--data-dir", str(custom),
                    "--development-profile", profile, "--port", "8790",
                ]])
                self.assertIn(f"Development profile: {profile} (simulated;", result.stdout)

    def test_desktop_mode_forwards_the_profile_to_the_desktop_launcher(self) -> None:
        # A recording stand-in, so nothing downloads or starts a window.
        (self.checkout / "scripts").mkdir()
        (self.checkout / "scripts" / "desktop_dev.py").write_text(
            "import os, sys\n"
            "with open(os.environ['SENTRIFACE_TEST_ARGV'], 'a', encoding='utf-8') as record:\n"
            "    record.write('\\n'.join(sys.argv) + '\\n--end--\\n')\n",
            encoding="utf-8",
        )
        custom = self.root / "custom development root"
        self.env["SENTRIFACE_DEV_DATA_DIR"] = str(custom)
        for profile in ("civilian", "defence", None):
            self.record.unlink(missing_ok=True)
            result, calls = self._launch("desktop", *(("--profile", profile) if profile else ()))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(calls), 1)
            self.assertTrue(calls[0][0].endswith("desktop_dev.py"), calls)
            self.assertEqual(calls[0][1:], ["--data-dir", str(custom), *(("--development-profile", profile) if profile else ())])

    def test_omitted_profile_keeps_existing_arguments_and_equals_form_is_accepted(self) -> None:
        result, calls = self._launch("dev", "--port", "8791")
        self.assertEqual(result.returncode, 0, result.stderr)
        default = str(self.local / "SentriFace-Dev")
        self.assertEqual(calls, [["-m", "sentriface.ui", "--runtime", "dev", "--data-dir", default, "--port", "8791"]])
        self.assertIn("Development profile: not selected", result.stdout)
        self.record.unlink()
        result, calls = self._launch("onnx", "--profile=Defence")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls[0][-2:], ["--development-profile", "defence"])

    def test_invalid_profile_is_rejected_before_bootstrap(self) -> None:
        for arguments, message in (
            (("dev", "--profile", "defense"), "Unknown development profile: defense"),
            (("dev", "--profile=commercial"), "Unknown development profile: commercial"),
            (("onnx", "--profile"), "--profile requires civilian or defence"),
            (("dev", "--profile", "civilian", "--profile", "defence"), "Specify --profile only once"),
            (("models", "--profile", "civilian"), "--profile applies only to dev, onnx and desktop"),
            (("reset", "--profile", "civilian"), "--profile applies only to dev, onnx and desktop"),
        ):
            result, calls = self._launch(*arguments)
            self.assertEqual(result.returncode, 2, (arguments, result.stdout, result.stderr))
            self.assertIn(message, result.stderr)
            self.assertEqual(calls, [])

    def test_usage_documents_profile_selection(self) -> None:
        result, calls = self._launch("help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--profile civilian|defence", result.stdout)
        self.assertIn("No licence is issued, activated or changed.", result.stdout)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
