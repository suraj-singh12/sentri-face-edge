"""Integration checks for the synthetic sidecar, run inside a disposable vault."""
import http.client
import json
import re
import subprocess
import sys
import unittest

from lab import HERE, lab


class DesktopTests(unittest.TestCase):
    def test_launch_boundary_and_eof(self):
        with lab() as env:
            def start():
                return subprocess.Popen([sys.executable, "-I", HERE / "sidecar.py"], env=env,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL)

            with start() as child:
                try:
                    ready = json.loads(child.stdout.readline())
                    port, key = ready["port"], ready["key"]
                    origin = f"http://127.0.0.1:{port}"

                    def get(path="/", **headers):
                        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                        try:
                            conn.request("GET", path, headers=headers)
                            response = conn.getresponse()
                            return response.status, response.read()
                        finally:
                            conn.close()

                    desktop = {"X-SentriFace-Desktop": key}
                    self.assertEqual(get()[0], 403)
                    self.assertEqual(get("/api/health")[0], 403)
                    self.assertEqual(get("/media")[0], 403)
                    self.assertEqual(get(Host="localhost", **desktop)[0], 403)
                    self.assertEqual(get(Origin="null", **desktop)[0], 403)
                    self.assertEqual(get(Origin=origin + "0", **desktop)[0], 403)
                    status, body = get(Origin=origin, **desktop)
                    self.assertEqual(status, 200)
                    self.assertNotIn(key.encode(), body)
                    self.assertEqual(get("/api/auth/status", **desktop)[0], 401)
                    token = re.search(rb'sentriface-session-token" content="([^"]+)', body)[1].decode()
                    desktop["X-SentriFace-Session"] = token
                    self.assertEqual(get("/api/auth/status", **desktop)[0], 200)
                    self.assertNotEqual(get("/api/profile", **desktop)[0], 200)
                    with start() as duplicate:
                        self.assertNotEqual(duplicate.wait(timeout=15), 0)
                    self.assertEqual(get("/api/health", **desktop)[0], 200)
                finally:
                    child.stdin.close()
                    self.assertEqual(child.wait(timeout=15), 0)
            with start() as restarted:
                try:
                    self.assertNotEqual(json.loads(restarted.stdout.readline())["key"], key)
                finally:
                    restarted.stdin.close()
                    self.assertEqual(restarted.wait(timeout=15), 0)


if __name__ == "__main__":
    unittest.main()
