"""Run with python scripts/test_blender_live.py."""
import json
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest import mock

import blender_live


class BlenderLiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        patch = mock.patch.object(blender_live, "ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def blend(self, path):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
        return file

    def test_only_working_copies_open(self):
        for path in ("art/f/candidates/One/job/One/blender/One.blend", "art/f/candidates/Two/job/Two/blender/Two.blend", "elsewhere/One.blend"):
            self.assertEqual(blender_live.editable(self.blend(path)), self.root / path)
        for path in ("art/f/current/One/01-rigged/One/blender/One.blend", "art/f/archive/models/One.blend"):
            with self.assertRaisesRegex(ValueError, "stay untouched"):
                blender_live.editable(self.blend(path))
        with self.assertRaisesRegex(ValueError, "Missing"):
            blender_live.editable(self.root / "none.blend")

    def test_a_taken_port_starts_nothing(self):
        with socket.socket() as other, mock.patch.object(blender_live.subprocess, "Popen") as run:
            other.bind(("127.0.0.1", 0))
            other.listen()
            with self.assertRaisesRegex(ValueError, "is taken"):
                blender_live.launch(self.blend("a.blend"), other.getsockname()[1])
            run.assert_not_called()

    def window(self, reply):
        """A stand-in for Blender that answers one request. Returns its port and the requests it saw."""
        server, seen = socket.create_server(("127.0.0.1", 0)), []

        def answer():
            link, _ = server.accept()
            with link:
                asked = b""
                while b"\0" not in asked:
                    asked += link.recv(65536)
                seen.append(json.loads(asked[:-1]))
                link.sendall(json.dumps(reply).encode() + b"\0")
        thread = threading.Thread(target=answer, daemon=True)
        thread.start()
        self.addCleanup(server.close)
        return server.getsockname()[1], seen

    def test_run_reaches_the_window_on_that_port(self):
        port, seen = self.window(dict(status="ok", stdout="hello\n"))
        self.assertEqual(blender_live.run("print('hello')", port), "hello\n")
        self.assertEqual(seen[0]["code"], "print('hello')")

    def test_run_reports_a_failed_script(self):
        port, _ = self.window(dict(status="error", message="NameError: x"))
        with self.assertRaisesRegex(ValueError, "NameError"):
            blender_live.run("x", port)

    def test_run_without_a_window(self):
        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]
        with self.assertRaisesRegex(ValueError, "No Blender window"):
            blender_live.run("pass", port)


if __name__ == "__main__":
    unittest.main()
