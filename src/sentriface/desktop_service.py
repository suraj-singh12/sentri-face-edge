"""Supervised backend for the opt-in SentriFace desktop host (#239).

The Electron host starts this module without a shell. Standard output carries
one readiness record, then only short status records (drain progress and the
reason for a stop the host did not request). Standard input carries short
control records from the host. End of input means the host has gone and
requests a safe stop.

Browser operation through ``sentriface.ui`` is unchanged. This module adds one
launch proof that every request must carry, an exact loopback authority and an
OS-assigned port. The proof never appears in a URL, a log or a command line.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import threading
import time
from http import HTTPStatus
from pathlib import Path
from typing import IO, Any

from sentriface import api_server
from sentriface import build_shell
from sentriface import recognition_policy as policy
from sentriface import __version__
from sentriface.api_server import (
    SentriFaceApiHandler,
    SentriFaceApiServer,
    WindowsShutdownSignal,
    _install_shutdown_signal_handlers,
    _startup_network_policy,
    create_server,
    default_log_dir,
    validate_managed_storage,
)
from sentriface.offline_guard import require_local_path
from sentriface.os_network_policy import require_os_network_policy
from sentriface.development_profile import PROFILES as DEVELOPMENT_PROFILES, require_eligible
from sentriface.licensing.authority import packaged_windows_license_enforced
from sentriface.runtime_hardening import InstanceLock, RuntimeReadinessError
from sentriface.secure_storage import load_linux_source_master_key, load_or_create_master_key

PROTOCOL = 1
PROOF_HEADER = "X-SentriFace-Desktop"
CONTROL_LINE_LIMIT = 64
# Session end reasons the host can request. The interface explains each one.
LOCK_REASONS = {"lock": "workstation_locked", "recover": "desktop_recovered"}
# A socket that sends nothing for this long is abandoned, so a stalled upload or
# a vanished client cannot hold shutdown open forever (#236 W2). Database work is
# never interrupted: only waiting on the network times out.
IDLE_SOCKET_SECONDS = 120
DRAIN_REPORT_SECONDS = 2.0
DRAIN_SLOW_SECONDS = 60.0


class StatusPipe:
    """Serialize readiness and status records from several threads."""

    def __init__(self, stream: IO[str]) -> None:
        self._stream = stream
        self._lock = threading.Lock()

    def write(self, record: dict[str, Any]) -> None:
        with self._lock:
            try:
                write_record(self._stream, record)
            except (OSError, ValueError):
                pass  # The host has gone. Shutdown continues regardless.


class DesktopRequestHandler(SentriFaceApiHandler):
    """Refuse anything that is not the owning desktop window before routing.

    The existing page token, account cookie, window, role, licence and model
    checks still apply afterwards. The proof alone grants no user data.
    """

    timeout = IDLE_SOCKET_SECONDS

    def parse_request(self) -> bool:
        if not super().parse_request():
            return False
        if getattr(self.server, "network_policy_violation", False):
            # Offline protection was lost: nothing more is served, not even on an open
            # keep-alive connection. Work already admitted finishes (#236 W3).
            self.close_connection = True
            self.send_error(HTTPStatus.SERVICE_UNAVAILABLE)
            return False
        authority = f"127.0.0.1:{self.server.server_port}"
        proofs = self.headers.get_all(PROOF_HEADER) or []
        origins = self.headers.get_all("Origin") or []
        expected = getattr(self.server, "desktop_proof", "")
        if (
            not expected
            or (self.headers.get_all("Host") or []) != [authority]
            or origins not in ([], [f"http://{authority}"])
            or len(proofs) != 1
            or not proofs[0].isascii()
            or not secrets.compare_digest(proofs[0].encode("ascii"), expected.encode("ascii"))
        ):
            self.close_connection = True
            self.send_error(HTTPStatus.FORBIDDEN)
            return False
        del self.headers[PROOF_HEADER]
        return True

    def _serve_index(self) -> None:
        template = (api_server.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        marker = "__SENTRIFACE_SESSION_TOKEN__"
        if marker not in template or "</head>" not in template:
            raise RuntimeError("UI index is missing the session-token injection point")
        # The host supplies the page token on media requests, so image URLs carry none.
        body = (
            template.replace(marker, self.server.session_token)
            .replace("</head>", '<meta name="sentriface-shell" content="desktop"></head>', 1)
            .encode("utf-8")
        )
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def product_name() -> str:
    return "SentriFace Edge Flex" if policy.edition() == policy.FLEX else "SentriFace Edge"


def readiness_record(server: SentriFaceApiServer) -> dict[str, Any]:
    return {
        "protocol": PROTOCOL,
        "status": "ready",
        "port": server.server_port,
        "proof": server.desktop_proof,
        "session": server.session_token,
        "product": product_name(),
        "edition": policy.edition(),
        "version": __version__,
    }


def failure_record(reason: str) -> dict[str, Any]:
    # Reasons only. Messages can contain paths, so the host maps reasons to copy.
    return {"protocol": PROTOCOL, "status": "failed", "reason": reason}


def write_record(stream: IO[str], record: dict[str, Any]) -> None:
    stream.write(json.dumps(record, separators=(",", ":")) + "\n")
    stream.flush()


def attach_desktop_boundary(server: SentriFaceApiServer) -> None:
    server.desktop_proof = secrets.token_hex(32)
    server.RequestHandlerClass = DesktopRequestHandler


def follow_host(server: SentriFaceApiServer, control: IO[bytes], stop: threading.Event) -> None:
    """Apply host control records until a stop record or end of input."""
    try:
        while not stop.is_set():
            line = control.readline(CONTROL_LINE_LIMIT + 1)
            if not line or len(line) > CONTROL_LINE_LIMIT:
                break
            command = line.strip().decode("ascii", "replace")
            if command == "stop":
                break
            if command in LOCK_REASONS:
                ended = server.auth.revoke_all_sessions(LOCK_REASONS[command])
                server.log_event("desktop-lock", reason=LOCK_REASONS[command], sessions=ended)
    finally:
        stop.set()
        threading.Thread(target=server.graceful_shutdown, name="sentriface-desktop-stop", daemon=True).start()


def status_record(status: str, **details: Any) -> dict[str, Any]:
    return {"protocol": PROTOCOL, "status": status, **details}


def wait_for_durable_idle(server: SentriFaceApiServer, report=None, *, interval: float = DRAIN_REPORT_SECONDS,
                          slow_after: float = DRAIN_SLOW_SECONDS) -> float:
    """Wait for admitted work to finish, reporting progress. Never abandons a write.

    The drain timeout is not a safe-to-kill signal. New work is already refused;
    work in progress is allowed to finish however long it takes, and the host is
    told how much remains so the operator is never left without an explanation.
    """
    gate = server.operation_gate
    gate.begin_shutdown()
    started = time.monotonic()
    logged_slow = False
    while not gate.wait_for_idle(interval):
        elapsed = time.monotonic() - started
        active = gate.active_count()
        if report is not None:
            report(status_record("draining", active=active, elapsed=round(elapsed)))
        if not logged_slow and elapsed >= slow_after:
            logged_slow = True
            server.log_event("desktop-drain-slow", active=active, seconds=round(elapsed))
    return time.monotonic() - started


def request_stop(server: SentriFaceApiServer, pipe: StatusPipe, reason: str) -> None:
    """A stop the host did not ask for, such as the installer or Windows sign-out."""
    pipe.write(status_record("stopping", reason=reason))
    server.graceful_shutdown()


def protection_lost(server: SentriFaceApiServer, pipe: StatusPipe, rule: str, detail: str) -> None:
    """Fail closed after a confirmed loss of either firewall rule during a session.

    New requests are refused at once, admitted writes finish, and the host is told
    why the service is stopping so it can explain it. Firewall policy is never touched.
    """
    server.network_policy_violation = True
    server.log_event("desktop-protection-lost", rule=rule, error=detail[:200])
    pipe.write(status_record("stopping", reason="protection"))
    server.graceful_shutdown()


def protection_targets() -> list[tuple[Path, str]]:
    """The compiled service and the desktop window, each with its own outbound rule."""
    return [
        (Path(sys.executable).resolve(), build_shell.backend_rule_name()),
        (host_executable(), build_shell.DESKTOP_HOST_RULE),
    ]


def start_protection_monitor(server: SentriFaceApiServer, pipe: StatusPipe, stop: threading.Event):
    from sentriface.protection_monitor import ProtectionMonitor

    # The browser server's 30-second check covers only the service. This one covers both programs.
    server.network_policy_stop.set()
    monitor = ProtectionMonitor(protection_targets(), lambda rule, detail: protection_lost(server, pipe, rule, detail))
    threading.Thread(target=monitor.run, args=(stop,), name="sentriface-desktop-protection", daemon=True).start()
    return monitor


def packaged() -> bool:
    return bool(getattr(sys, "frozen", False)) or "__compiled__" in globals()


def host_executable() -> Path:
    """The installed desktop host. The backend lives in its backend folder."""
    return Path(sys.executable).resolve().parent.parent / build_shell.DESKTOP_HOST_EXECUTABLE


def require_packaged_desktop() -> None:
    """A compiled backend serves the desktop host only from a desktop build, with both rules active."""
    if build_shell.shell() != build_shell.DESKTOP:
        raise PermissionError("This build does not include the desktop shell")
    if sys.platform == "win32":
        # The backend's own rule is checked by the normal startup policy. The host and
        # all of its Chromium child processes run from one executable, covered here.
        require_os_network_policy(host_executable(), build_shell.DESKTOP_HOST_RULE)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SentriFace desktop backend. Started by the desktop host.")
    parser.add_argument("--desktop-service", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--runtime", choices=("dev", "onnx"), default="onnx")
    parser.add_argument("--allow-unpackaged-source-onnx", action="store_true")
    parser.add_argument("--development-profile", choices=DEVELOPMENT_PROFILES)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    # Keep stray output away from the readiness pipe.
    pipe, sys.stdout = sys.stdout, sys.stderr
    if sys.stdin is None or sys.stdin.isatty() or pipe.isatty():
        write_record(pipe, failure_record("not_supervised"))
        return 2
    if args.runtime == "dev" and policy.edition() != "source":
        write_record(pipe, failure_record("runtime"))
        return 2
    if packaged():
        if args.allow_unpackaged_source_onnx or args.development_profile or args.runtime != "onnx":
            # Development switches are never honoured by an installed build (#242).
            write_record(pipe, failure_record("runtime"))
            return 2
        try:
            require_packaged_desktop()
        except Exception:
            # Fail closed without detail: no protected host, no backend.
            write_record(pipe, failure_record("protection"))
            return 2
    try:
        # Refuse an ineligible simulated profile before opening any data or keys (#242).
        require_eligible(args.development_profile, license_enforced=packaged_windows_license_enforced())
    except ValueError:
        write_record(pipe, failure_record("profile"))
        return 2
    from sentriface.logging_config import setup_logging

    runtime_lock: InstanceLock | None = None
    server: SentriFaceApiServer | None = None
    try:
        os_network_policy = _startup_network_policy(
            args.runtime, allow_unpacked_source=args.allow_unpackaged_source_onnx,
        )
        require_local_path(args.data_dir)
        data_dir = args.data_dir.expanduser().absolute()
        try:
            runtime_lock = InstanceLock(data_dir).acquire()
        except RuntimeReadinessError:
            write_record(pipe, failure_record("already_running"))
            return 3
        validate_managed_storage(
            data_dir,
            tuple(data_dir / name for name in ("faces", "index", "backups", "logs", "models")),
        )
        linux_source_onnx = sys.platform == "linux" and args.allow_unpackaged_source_onnx
        storage_key = (
            load_linux_source_master_key(data_dir, explicit_source_onnx=True)
            if linux_source_onnx else load_or_create_master_key(data_dir)
        )
        setup_logging(debug=False, log_dir=default_log_dir(data_dir), storage_key=storage_key, require_persistent=True)
        if sys.platform == "win32":
            # Load the imaging and inference libraries on this thread before
            # readiness, never during the first upload (W0 finding at c5cc246f).
            import cv2  # noqa: F401
            import onnxruntime  # noqa: F401
        server = create_server(
            host="127.0.0.1",
            port=0,
            data_dir=data_dir,
            runtime=args.runtime,
            os_network_policy=os_network_policy,
            instance_lock=runtime_lock,
            linux_source_onnx=linux_source_onnx,
            source_runtime_admitted=args.allow_unpackaged_source_onnx,
            development_profile=args.development_profile,
        )
    except Exception as exc:  # Fail closed with a reason, never a stack trace or path.
        if runtime_lock is not None and server is None:
            runtime_lock.release()
        # A missing or altered backend firewall rule is the same offline-protection failure
        # the host reports for its own rule, not a library problem.
        reason = {"ModelSetupError": "models", "OsNetworkPolicyError": "protection"}.get(type(exc).__name__, "startup")
        write_record(pipe, failure_record(reason))
        return 2

    attach_desktop_boundary(server)
    status = StatusPipe(pipe)
    stop = threading.Event()
    previous_handlers = _install_shutdown_signal_handlers(server)
    installer_signal = WindowsShutdownSignal(data_dir).create()
    if os.name == "nt":
        threading.Thread(
            target=lambda: installer_signal.wait() and request_stop(server, status, "requested"),
            name="sentriface-installer-shutdown", daemon=True,
        ).start()
    if packaged() and sys.platform == "win32":
        monitor = start_protection_monitor(server, status, stop)
        server.log_event("desktop-protection-watch", mode="starting", targets=len(monitor.targets))
    server.log_event("desktop-ready", port=server.server_port)
    status.write(readiness_record(server))
    threading.Thread(
        target=follow_host, args=(server, sys.stdin.buffer, stop), name="sentriface-desktop-host", daemon=True,
    ).start()
    try:
        server.serve_forever(poll_interval=0.1)
    finally:
        stop.set()
        waited = wait_for_durable_idle(server, status.write)
        status.write(status_record("stopped", elapsed=round(waited)))
        installer_signal.close()
        import signal

        for handled_signal, previous in previous_handlers.items():
            signal.signal(handled_signal, previous)
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
