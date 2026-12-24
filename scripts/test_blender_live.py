"""Run with python scripts/test_blender_live.py."""
from pathlib import Path
import socket
import tempfile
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
        for path in ("art/f/candidates/One/job/One/blender/One.blend", "art/bases/Bear/Bear.blend", "elsewhere/One.blend"):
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


if __name__ == "__main__":
    unittest.main()
