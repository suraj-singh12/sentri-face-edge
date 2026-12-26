from __future__ import annotations

import json
import os
import plistlib
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


from sentriface import build_shell

# The browser installer's rule. A desktop build checks its own rules (build_shell).
WINDOWS_RULE_NAME = build_shell.BROWSER_RULE


class OsNetworkPolicyError(RuntimeError):
    """Raised when production starts without a verifiable OS network boundary."""


@dataclass(frozen=True)
class OsNetworkPolicyStatus:
    enforced: bool
    mechanism: str
    detail: str

    def as_dict(self) -> dict[str, object]:
        return {
            "enforced": self.enforced,
            "mechanism": self.mechanism,
            "detail": self.detail,
        }


def inspect_os_network_policy(executable: Path | None = None, rule_name: str | None = None) -> OsNetworkPolicyStatus:
    """Inspect active kernel/OS policy without generating any network traffic."""
    executable = (executable or Path(sys.executable)).resolve()
    if sys.platform == "win32":
        return _inspect_windows_firewall(executable, rule_name or build_shell.backend_rule_name())
    if sys.platform == "darwin":
        return _inspect_macos_sandbox(executable)
    if sys.platform.startswith("linux"):
        return _inspect_linux_systemd()
    return OsNetworkPolicyStatus(
        False,
        "unsupported-platform",
        f"No SentriFace OS network policy verifier exists for {sys.platform}",
    )


def require_os_network_policy(executable: Path | None = None, rule_name: str | None = None) -> OsNetworkPolicyStatus:
    status = inspect_os_network_policy(executable, rule_name)
    if not status.enforced:
        raise OsNetworkPolicyError(
            "SentriFace refused real-model startup because OS-enforced offline mode "
            f"is not active: {status.detail}"
        )
    return status


def _inspect_windows_firewall(executable: Path, rule_name: str = WINDOWS_RULE_NAME) -> OsNetworkPolicyStatus:
    if not build_shell.RULE_NAME_PATTERN.fullmatch(rule_name):
        return OsNetworkPolicyStatus(False, "windows-firewall", "The firewall rule name is invalid")
    if executable.name.casefold() in {"python.exe", "pythonw.exe", "py.exe"}:
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            "A standalone SentriFace executable is required; blocking a shared Python interpreter is unsafe",
        )
    command = (
        "$svc=Get-Service -Name 'mpssvc' -ErrorAction SilentlyContinue;"
        "$svcStatus=if($svc){[string]$svc.Status}else{'Missing'};"
        "$profMap=[ordered]@{};"
        "foreach($p in (Get-NetFirewallProfile -PolicyStore ActiveStore -ErrorAction SilentlyContinue)){"
        "$profMap[[string]$p.Name]=[string]$p.Enabled"
        "};"
        f"$rule=Get-NetFirewallRule -Name '{rule_name}' "
        "-PolicyStore ActiveStore -ErrorAction SilentlyContinue;"
        "$ruleObj=$null;"
        "if($rule){"
        "$app=$rule|Get-NetFirewallApplicationFilter;"
        "$ruleObj=[ordered]@{"
        "enabled=[string]$rule.Enabled;"
        "direction=[string]$rule.Direction;"
        "action=[string]$rule.Action;"
        "profile=[string]$rule.Profile;"
        "program=[IO.Path]::GetFullPath([Environment]::ExpandEnvironmentVariables($app.Program))"
        "}};"
        "[ordered]@{service=$svcStatus;profiles=$profMap;rule=$ruleObj}|ConvertTo-Json -Compress -Depth 4"
    )
    result = _run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            command,
        ]
    )
    if result.returncode != 0:
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            f"Unable to inspect Windows Defender Firewall policy for {rule_name}",
        )
    try:
        payload = json.loads(result.stdout)
    except (TypeError, ValueError, json.JSONDecodeError):
        return OsNetworkPolicyStatus(False, "windows-firewall", "Firewall policy details were invalid")
    if not isinstance(payload, dict):
        return OsNetworkPolicyStatus(False, "windows-firewall", "Firewall policy details were invalid")

    service_status = str(payload.get("service") or "")
    if service_status != "Running":
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            f"Windows Defender Firewall service (mpssvc) is not running (status: {service_status or 'unknown'})",
        )

    profiles = payload.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            "Windows Defender Firewall profile state could not be verified",
        )
    required_profiles = ("Domain", "Private", "Public")
    missing_profiles = [name for name in required_profiles if name not in profiles]
    if missing_profiles:
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            f"Windows Defender Firewall profile state missing for: {', '.join(missing_profiles)}",
        )
    disabled_profiles = [name for name in required_profiles if str(profiles.get(name)) != "True"]
    if disabled_profiles:
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            "Windows Defender Firewall is disabled for profile(s): "
            f"{', '.join(disabled_profiles)}; outbound block rule is not effectively enforced",
        )

    rule = payload.get("rule")
    if not isinstance(rule, dict):
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            f"Active firewall rule {rule_name} was not found",
        )
    try:
        program = str(Path(rule["program"]).resolve())
    except (KeyError, OSError, TypeError, ValueError):
        return OsNetworkPolicyStatus(False, "windows-firewall", "Firewall rule details were invalid")

    rule_profile = str(rule.get("profile") or "")
    rule_profiles = {part.strip() for part in rule_profile.split(",") if part.strip()}
    covers_all_profiles = "Any" in rule_profiles or set(required_profiles).issubset(rule_profiles)
    if not covers_all_profiles:
        return OsNetworkPolicyStatus(
            False,
            "windows-firewall",
            f"Firewall rule {rule_name} does not cover all firewall profiles (profile: {rule_profile or 'none'})",
        )

    enforced = (
        rule.get("enabled") == "True"
        and rule.get("direction") == "Outbound"
        and rule.get("action") == "Block"
        and program.casefold() == str(executable).casefold()
    )
    return OsNetworkPolicyStatus(
        enforced,
        "windows-firewall",
        (
            f"Outbound initiation is blocked for {executable} across active Windows Defender Firewall profiles"
            if enforced
            else f"Firewall rule {rule_name} does not match the running executable {executable}"
        ),
    )


def _inspect_macos_sandbox(executable: Path) -> OsNetworkPolicyStatus:
    result = _run(["/usr/bin/codesign", "-d", "--entitlements", ":-", str(executable)])
    raw = result.stdout or result.stderr
    start = raw.find("<?xml")
    end = raw.find("</plist>", start)
    if result.returncode != 0 or start < 0 or end < 0:
        return OsNetworkPolicyStatus(
            False,
            "macos-app-sandbox",
            "The running executable has no readable signed App Sandbox entitlements",
        )
    try:
        entitlements = plistlib.loads(raw[start:end + len("</plist>")].encode("utf-8"))
    except (plistlib.InvalidFileException, ValueError):
        return OsNetworkPolicyStatus(False, "macos-app-sandbox", "Signed entitlements were invalid")
    enforced = (
        entitlements.get("com.apple.security.app-sandbox") is True
        and entitlements.get("com.apple.security.network.server") is True
        and entitlements.get("com.apple.security.network.client") is not True
    )
    return OsNetworkPolicyStatus(
        enforced,
        "macos-app-sandbox",
        (
            "App Sandbox permits inbound server connections but denies client-initiated network access"
            if enforced
            else "App must enable App Sandbox and network.server without network.client"
        ),
    )


def _inspect_linux_systemd() -> OsNetworkPolicyStatus:
    try:
        cgroup = Path("/proc/self/cgroup").read_text(encoding="utf-8")
    except OSError as exc:
        return OsNetworkPolicyStatus(False, "systemd-ip-firewall", f"Cannot read process cgroup: {exc}")
    matches = re.findall(r"(?:^|/)([^/\n]+\.service)(?:/|$)", cgroup, re.MULTILINE)
    if not matches:
        return OsNetworkPolicyStatus(
            False,
            "systemd-ip-firewall",
            "Production must run inside the SentriFace systemd service",
        )
    unit = matches[-1]
    result = _run(
        [
            "systemctl",
            "show",
            unit,
            "--property=IPAddressDeny",
            "--property=IPAddressAllow",
            "--no-pager",
        ]
    )
    if result.returncode != 0:
        return OsNetworkPolicyStatus(False, "systemd-ip-firewall", f"Cannot inspect {unit}")
    properties = dict(
        line.split("=", 1)
        for line in result.stdout.splitlines()
        if "=" in line
    )
    denied = properties.get("IPAddressDeny", "")
    allowed = properties.get("IPAddressAllow", "")
    deny_all = "0.0.0.0/0" in denied and "::/0" in denied
    allow_loopback = "127.0.0.0/8" in allowed and "::1/128" in allowed
    enforced = deny_all and allow_loopback
    return OsNetworkPolicyStatus(
        enforced,
        "systemd-ip-firewall",
        (
            f"{unit} denies all IP traffic except loopback"
            if enforced
            else f"{unit} must set IPAddressDeny=any and IPAddressAllow=localhost"
        ),
    )


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        creation_flags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if sys.platform == "win32"
            else 0
        )
        return subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
            env={**os.environ, "LC_ALL": "C"},
            creationflags=creation_flags,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(command, 127, "", str(exc))
