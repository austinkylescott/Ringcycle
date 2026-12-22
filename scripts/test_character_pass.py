"""Run with python scripts/test_character_pass.py."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import shutil

from PIL import Image


class CharacterPassTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.tool = root / "scripts/character_pass.py"
        self.tool.parent.mkdir()
        shutil.copyfile(Path(__file__).with_name(self.tool.name), self.tool)
        self.family = root / "art/family"
        for form in ("One", "Two"):
            folder = self.family / "current" / form
            folder.mkdir(parents=True)
            for tag in ("PS1", "Official-Art"):
                Image.new("RGB", (128, 128)).save(folder / f"{form}-{tag}-v2.png")

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, self.tool, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout.strip() if ok else result.stderr

    def start(self, form, base="new", ok=True):
        return self.cli("start", "family", form, "study", "--base", base,
                        "--focus", "eyes", "--keep", "ears", ok=ok)

    def test_isolation(self):
        first = Path(self.start("One"))
        second = Path(self.start("Two"))
        self.assertNotEqual(first, second)
        self.assertTrue((first.parent / ".gdignore").is_file())
        self.start("One", ok=False)
        self.start("../escape", ok=False)
        self.assertIn("Missing or empty", self.cli("check", first, ok=False))
        (first / "references/ps1-concept/One-PS1-v2.png").write_bytes(b"changed")
        self.assertIn("Changed reference", self.cli("check", first, ok=False))

    def test_revision(self):
        current = self.family / "current/One/01-rigged/One"
        render = Path("validation/comparisons/Concept.png")
        (current / render).parent.mkdir(parents=True)
        Image.new("RGB", (128, 128), "red").save(current / render)
        package = Path(self.start("One", "01-rigged"))
        self.assertFalse((package / render).exists())
        Image.new("RGB", (128, 128), "blue").save(package / render)
        self.cli("compare", package)
        with Image.open(package / render.with_name("Revision.png")) as sheet:
            self.assertEqual(sheet.size, (384, 172))
            self.assertEqual(sheet.getpixel((0, 50)), (255, 0, 0))
            self.assertEqual(sheet.getpixel((256, 50)), (0, 0, 255))
        Image.new("RGB", (128, 128), "green").save(current / render)
        self.assertIn("baseline render", self.cli("compare", package, ok=False))


if __name__ == "__main__":
    unittest.main()
