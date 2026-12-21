import os
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


class PrivateSetupTests(unittest.TestCase):
    def test_private_output_and_interactive_consent(self):
        build = (ROOT / "build_release.ps1").read_text(encoding="utf8")
        setup = (ROOT / "installer/SentriFaceEdge.iss").read_text(encoding="utf8")
        self.assertIn(r'dist\private-research\windows-x64\$Version', build)
        self.assertIn('if ($PrivateResearch) {\n        $InnoArguments += "/DPrivateResearch=1"', build)
        self.assertIn('SentriFaceEdgeFlex-PrivateResearch', build)
        self.assertIn('if WizardSilent then Exit;', setup)
        self.assertIn('MB_YESNO or MB_DEFBUTTON2) <> IDYES then Exit;', setup)
        self.assertIn('#error Bundled models are not supported', setup)

    @unittest.skipUnless(shutil.which("powershell"), "requires Windows PowerShell")
    def test_refuse_unsafe_modes_before_build(self):
        with TemporaryDirectory() as directory:
            script = shutil.copy(ROOT / "build_release.ps1", directory)
            for args, ci in [
                (["-DevelopmentBuild"], ""),
                (["-Edition", "flex"], ""),
                (["-Edition", "flex", "-DevelopmentBuild", "-ProductionRelease"], ""),
                (["-Edition", "flex", "-DevelopmentBuild"], "true"),
            ]:
                with self.subTest(args=args, ci=ci):
                    result = subprocess.run(
                        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                         "-File", script, "-PrivateResearch", *args],
                        cwd=directory, env=dict(os.environ, CI=ci, GITHUB_ACTIONS=""),
                        capture_output=True, text=True, timeout=30, check=False,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Private research requires", result.stderr)
                    self.assertFalse((Path(directory) / "dist").exists())
