"""Contracts of the experimental Windows desktop package (#236 W3, #249, #251)."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

from sentriface import build_shell

ROOT = Path(__file__).resolve().parents[1]
ISS = (ROOT / "installer" / "SentriFaceEdgeDesktop.iss").read_text(encoding="utf-8")
BROWSER_ISS = (ROOT / "installer" / "SentriFaceEdge.iss").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github" / "workflows" / "desktop-packaging.yml").read_text(encoding="utf-8")
BUILD = (ROOT / "build_release.ps1").read_text(encoding="utf-8")


def _package_module():
    spec = importlib.util.spec_from_file_location("package_desktop_windows", ROOT / "scripts" / "package_desktop_windows.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _define(name: str) -> str:
    match = re.search(rf'^#define {name} "([^"]+)"', ISS, re.MULTILINE)
    assert match, name
    return match.group(1)


def test_the_installer_uses_its_own_identity_and_never_the_browser_one():
    app_id = _define("MyAppId")
    assert app_id not in BROWSER_ISS
    assert _define("MyBackendRule") == build_shell.DESKTOP_BACKEND_RULE
    assert _define("MyHostRule") == build_shell.DESKTOP_HOST_RULE
    assert _define("MyHostExe") == build_shell.DESKTOP_HOST_EXECUTABLE
    assert build_shell.BROWSER_RULE not in ISS
    assert "{autopf}\\SentriFace Edge Desktop Experimental" in ISS
    assert '"SentriFace Edge Desktop (Experimental)"' in ISS and '"SentriFace Edge Flex Desktop (Experimental)"' in ISS
    assert "{autoprograms}" in ISS and "{commondesktop}" not in ISS
    assert "PrivilegesRequired=admin" in ISS
    assert "#error Bundled models are not supported" in ISS


def test_the_installer_firewalls_both_programs_and_removes_only_its_rules():
    assert "InstallRule(ExpandConstant('{app}\\{#MyBackendExe}'), '{#MyBackendRule}'" in ISS
    assert "InstallRule(ExpandConstant('{app}\\{#MyHostExe}'), '{#MyHostRule}'" in ISS
    uninstall = ISS.split("[UninstallRun]", 1)[1].split("[Code]", 1)[0]
    assert "-Name '{#MyHostRule}','{#MyBackendRule}'" in uninstall and "Remove-NetFirewallRule" in uninstall
    # No installed removal script whose default is the browser rule.
    assert "Remove-OfflinePolicy.ps1" not in ISS
    # Setup refuses to continue when a rule cannot be verified, and rolls back a failed first install.
    assert "SentriFace offline firewall setup or verification failed" in ISS
    assert "procedure DeinitializeSetup" in ISS and "RemoveRules()" in ISS


def test_the_installer_closes_only_its_own_app_gracefully():
    assert "--request-shutdown" in ISS
    assert "$_.Path.StartsWith(" in ISS and "ExpandConstant('{app}\\')" in ISS
    assert "function InitializeUninstall" in ISS
    assert "Kill" not in ISS.split("function InvokeShutdownHelper", 1)[0]


def test_the_firewall_scripts_keep_the_browser_default_and_validate_names():
    install = (ROOT / "packaging" / "windows" / "Install-OfflinePolicy.ps1").read_text(encoding="utf-8")
    remove = (ROOT / "packaging" / "windows" / "Remove-OfflinePolicy.ps1").read_text(encoding="utf-8")
    for script in (install, remove):
        assert '"SentriFaceEdge-BlockOutbound"' in script
        assert "ValidatePattern('^[A-Za-z0-9][A-Za-z0-9-]{2,79}$')" in script
    assert build_shell.RULE_NAME_PATTERN.pattern == "^[A-Za-z0-9][A-Za-z0-9-]{2,79}$"
    # The browser installer still calls the scripts without a rule name.
    assert "-RuleName" not in BROWSER_ISS


def test_the_build_compiles_the_desktop_entry_with_the_desktop_marker():
    assert '$ShellMarker = \'BUILD_SHELL = "browser"\'' in BUILD
    assert "'BUILD_SHELL = \"desktop\"'" in BUILD
    assert '$EntryName = "desktop_entry"' in BUILD
    assert 'throw "The experimental desktop build is never a production release."' in BUILD
    assert "scripts\\package_desktop_windows.py" in BUILD
    marker = 'BUILD_SHELL = "browser"'
    assert (ROOT / "src" / "sentriface" / "build_shell.py").read_text(encoding="utf-8").count(marker) == 1


def test_the_workflow_never_uploads_an_installer_or_binary():
    upload = WORKFLOW.split("uses: actions/upload-artifact", 1)[1]
    paths = [line.strip() for line in upload.split("path: |", 1)[1].split("retention-days", 1)[0].splitlines() if line.strip()]
    assert paths and all(path.rsplit(".", 1)[1] in {"json", "sha256", "png", "log"} for path in paths)
    assert "A binary reached the evidence folder" in WORKFLOW
    assert "persist-credentials: false" in WORKFLOW
    assert "secrets." not in WORKFLOW and "contents: write" not in WORKFLOW


def test_the_runtime_pins_cover_electron_and_the_open_codec_ffmpeg():
    pins = json.loads((ROOT / "desktop" / "runtime.json").read_text(encoding="utf-8"))
    for value in (pins["archives"]["win32-x64"], pins["ffmpeg"]["archives"]["win32-x64"], pins["ffmpeg"]["library"]["win32-x64"]):
        assert re.fullmatch(r"[0-9a-f]{64}", value)
    assert "proprietary_codecs=false" in pins["ffmpeg"]["comment"]


def test_the_build_tools_are_exactly_locked_and_never_shipped():
    package = json.loads((ROOT / "desktop" / "packaging" / "package.json").read_text(encoding="utf-8"))
    lock = json.loads((ROOT / "desktop" / "packaging" / "package-lock.json").read_text(encoding="utf-8"))
    assert package["private"] is True and "dependencies" not in package
    for name, version in package["devDependencies"].items():
        assert re.fullmatch(r"\d+\.\d+\.\d+", version), name
        assert lock["packages"][f"node_modules/{name}"]["version"] == version
    assemble = (ROOT / "desktop" / "packaging" / "assemble.mjs").read_text(encoding="utf-8")
    assert "fs.readdirSync(path.join(app, 'lib'))" in assemble and "test" not in re.findall(r"HOST_FILES = .*", assemble)[0]


def test_package_identity_is_strict():
    module = _package_module()
    good = module.identity("flex", "a" * 40, "2.0.0")
    assert good["product"] == "SentriFace Edge Flex Desktop (Experimental)"
    assert good["executable"] == build_shell.DESKTOP_HOST_EXECUTABLE
    for edition, commit, version in (("pro", "a" * 40, "2.0.0"), ("edge", "A" * 40, "2.0.0"), ("edge", "a" * 39, "2.0.0"),
                                     ("edge", "a" * 40, "2.0")):
        with pytest.raises(SystemExit):
            module.identity(edition, commit, version)


def test_the_ffmpeg_notice_names_source_licence_and_replacement():
    module = _package_module()
    notice = module.ffmpeg_notice(module.pins())
    for text in ("proprietary_codecs=false", "Lesser General Public License", "Corresponding source", "replace ffmpeg.dll",
                 module.pins()["ffmpeg"]["library"]["win32-x64"]):
        assert text in notice


def test_only_sealed_installers_leave_the_runner_and_inputs_never_reach_script_text():
    # Plain text checks: the project does not depend on a YAML parser.
    package = WORKFLOW.split("\n  corresponding-source:", 1)[0]
    uploads = package.split("uses: actions/upload-artifact")[1:]
    assert len(uploads) == 2
    sealed = uploads[1]
    assert "path: desktop-delivery/*.sealed" in sealed and "retention-days: 1" in sealed
    assert "desktop-delivery" not in uploads[0]
    guard = package.split("- name: Retain the sealed delivery for one day", 1)[1].split("uses:", 1)[0]
    assert "workflow_dispatch" in guard and "RECIPIENT_KEY" in guard
    scripts = [block.split("\n      - ", 1)[0] for block in package.split("run: |")[1:]]
    assert scripts and all("${{" not in block for block in scripts)
    assert "- name: Accept only known editions" in package.split("steps:", 1)[1].split("- uses:", 1)[0]
    source = WORKFLOW.split("\n  corresponding-source:", 1)[1]
    assert "runs-on: ubuntu-latest" in source and "out/*.zip" in source
