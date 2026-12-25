"""Source-only synthetic server. stdout is a private readiness pipe."""
import json
import os
from pathlib import Path
import re
import secrets
import sys
import threading

from sentriface import api_server
from sentriface.api_server import SentriFaceApiHandler, create_server
from sentriface.logging_config import setup_logging
from sentriface.recognition_policy import edition


class DesktopHandler(SentriFaceApiHandler):
    def parse_request(self):
        if not super().parse_request():
            return False
        origin = f"127.0.0.1:{self.server.server_port}"
        keys = self.headers.get_all("X-SentriFace-Desktop", [])
        origins = self.headers.get_all("Origin", [])
        if (self.headers.get_all("Host") != [origin]
                or origins not in ([], ["http://" + origin])
                or len(keys) != 1 or not keys[0].isascii()
                or not secrets.compare_digest(keys[0], self.server.desktop_key)):
            self.close_connection = True
            self.send_error(403)
            return False
        del self.headers["X-SentriFace-Desktop"]
        return True


def start():
    root = Path(os.environ["SFE_LAB"])
    if (not root.is_absolute() or root.resolve() != root
            or not re.fullmatch(r"sfe-lab-[a-z0-9_]{8}", root.name)
            or not (root / ".synthetic").is_file() or (root / "library").is_symlink()
            or edition() != "source" or getattr(sys, "frozen", False)
            or sys.stdin.isatty() or sys.stdout.isatty()):
        raise RuntimeError("Requires a disposable source lab")
    data = root / "library"
    if os.environ.get("SFE_UI"):
        api_server.STATIC_DIR = Path(os.environ["SFE_UI"])
    server = create_server(port=0, data_dir=data, runtime="dev")
    try:
        setup_logging(log_dir=data / "logs", storage_key=server.config.storage_key,
                      require_persistent=True)
        ready = {"port": server.server_port}
        if sys.argv[1:] != ["--browser-baseline"]:
            server.desktop_key = secrets.token_hex(32)
            server.RequestHandlerClass = DesktopHandler
            ready["key"] = server.desktop_key
            if os.environ.get("SFE_UI"):
                ready["media"] = server.session_token

        def watch_owner():
            # A close message or lost parent has the same meaning.
            try:
                sys.stdin.buffer.read(1)
            finally:
                server.graceful_shutdown()

        threading.Thread(target=watch_owner, daemon=True).start()
        print(json.dumps(ready), flush=True)
        server.serve_forever(poll_interval=0.1)
    finally:
        # The existing drain timeout alone is not a safe-to-kill signal.
        server.maintenance_stop.set()
        server.maintenance_wake.set()
        server.operation_gate.begin_shutdown()
        server.maintenance_thread.join()
        while not server.operation_gate.wait_for_idle(1):
            pass
        server.server_close()


if __name__ == "__main__":
    start()
