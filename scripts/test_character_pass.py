"""Run with python scripts/test_character_pass.py."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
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
        self.assertTrue((first / "blender/fit").is_dir())
        second = Path(self.start("Two"))
        self.assertNotEqual(first, second)
        self.assertTrue((first.parent / ".gdignore").is_file())
        self.start("One", ok=False)
        self.start("../escape", ok=False)
        self.assertIn("No approved target", self.cli("check", first, ok=False))
        (first / "references/ps1-concept/One-PS1-v2.png").write_bytes(b"changed")
        self.assertIn("Changed reference", self.cli("check", first, ok=False))

    def test_revision(self):
        current = self.family / "current/One/01-rigged/One"
        render = Path("validation/comparisons/Concept.png")
        (current / render).parent.mkdir(parents=True)
        Image.new("RGB", (128, 128), "red").save(current / render)
        (current / "blender/fit").mkdir(parents=True)
        (current / "blender/fit/trace.json").write_text("{}")
        package = Path(self.start("One", "01-rigged"))
        self.assertFalse((package / render).exists())
        self.assertTrue((package / "blender/fit/trace.json").is_file())
        Image.new("RGB", (128, 128), "blue").save(package / render)
        self.cli("compare", package)
        with Image.open(package / render.with_name("Revision.png")) as sheet:
            self.assertEqual(sheet.size, (384, 172))
            self.assertEqual(sheet.getpixel((0, 50)), (255, 0, 0))
            self.assertEqual(sheet.getpixel((256, 50)), (0, 0, 255))
        Image.new("RGB", (128, 128), "green").save(current / render)
        self.assertIn("baseline render", self.cli("compare", package, ok=False))

    def complete(self, package):
        """Fill in the inventory that check requires, with a minimal skinned GLB."""
        import character_pass as tool
        files = ["README.md", "blender/One.blend", "godot/project.godot", "godot/preview/a.tscn",
                 "blender/textures/a.png", "references/construction/a.md"]
        files += [f"references/target/{v}.png" for v in tool.TARGET]
        files += [f"validation/locks/{v}.json" for v in tool.LOCKS]
        files += [f"validation/Stage-{v.rstrip('*')}.png" for v in tool.STAGE]
        files += ["validation/" + f for f in ("Clay.png", "Atlases.png", "wireframe/Front.png",
                  "uv-checker/Front.png", "turntable/Spin.mp4", "Godot1.png")]
        files += [f"validation/a-pose/{v}.png" for v in tool.VIEWS]
        files += [f"validation/articulation/{v}.png" for v in tool.POSES]
        files += [f"validation/comparisons/{v}.png" for v in
                  ("Concept", "Illustration", "Direct", "Triptych", "Revision", "Target", "TargetHead")]
        for file in files:
            (package / file).parent.mkdir(parents=True, exist_ok=True)
            (package / file).write_bytes(b"x")
        attrs = dict.fromkeys(("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0", "JOINTS_0", "WEIGHTS_0"), 0)
        model = dict(meshes=[dict(primitives=[dict(attributes=attrs)])], accessors=[dict(count=3)],
                     skins=[dict(joints=[0])], **{k: [{}] for k in ("animations", "materials", "textures", "images")})
        body = json.dumps(model).encode()
        head = struct.pack("<4sIII4s", b"glTF", 2, 20 + len(body), len(body), b"JSON")
        (package / "godot/One.glb").write_bytes(head + body)

    def test_prop_on_a_bone(self):
        import character_pass as tool
        skin = dict.fromkeys(("POSITION", "NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0"), 0)
        prop = dict.fromkeys(("POSITION", "NORMAL", "TEXCOORD_0"), 0)
        path = self.family / "prop.glb"

        def report(hand, shaded=False):
            model = dict(meshes=[dict(primitives=[dict(attributes=a)]) for a in (skin, prop)],
                         accessors=[dict(count=3)], skins=[dict(joints=[0])],
                         nodes=[hand, dict(mesh=0, skin=0, name="Head"), dict(mesh=1)],
                         **{k: [{}] for k in ("animations", "materials", "textures", "images")})
            body = json.dumps(model).encode()
            path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 20 + len(body), len(body), b"JSON") + body)
            tool.glb_report(path, shaded)

        report(dict(children=[2]))
        with self.assertRaisesRegex(ValueError, "No baked shade"):
            tool.glb_report(path, shaded=True)
        with self.assertRaisesRegex(ValueError, "held by a bone"):
            report({})
        with self.assertRaisesRegex(ValueError, "share a name.*Head"):
            report(dict(name="Head", children=[2]), shaded=True)

    @staticmethod
    def refuse(locked):
        real = Path.rename

        def rename(source, dest):
            if source.name == locked.name and "candidates" in source.parts:
                raise PermissionError("locked")
            return real(source, dest)
        return rename

    def test_promote(self):
        import character_pass as tool
        base = self.family / "current/One/09-rigged"
        render = base / "One/validation/comparisons/Concept.png"
        render.parent.mkdir(parents=True)
        render.write_bytes(b"nine")
        package = Path(self.start("One", "09-rigged"))
        self.assertIn("No approved target", self.cli("promote", package, ok=False))
        self.assertIn("Missing target", self.cli("pin-target", package, ok=False))
        self.complete(package)
        self.assertIn("No approved target", self.cli("check", package, ok=False))
        self.cli("pin-target", package)
        side = package / "references/target/Side.png"
        side.write_bytes(b"redrawn")
        self.assertIn("Changed target", self.cli("check", package, ok=False))
        side.write_bytes(b"x")
        render.write_bytes(b"edited")
        self.assertIn("baseline render changed", self.cli("promote", package, ok=False))
        self.assertTrue(package.is_dir() and base.is_dir())
        render.write_bytes(b"nine")
        with mock.patch.object(tool, "ART", self.family.parent), mock.patch.object(Path, "rename", autospec=True,
                side_effect=self.refuse(package.parent)), self.assertRaisesRegex(ValueError, "Nothing moved"):
            tool.promote(package.resolve())
        self.assertTrue(package.is_dir() and base.is_dir() and not (base.parent / "10-rigged").exists())
        self.cli("promote", package)
        self.assertEqual((self.family / "archive/models/One/09-rigged/One/validation/comparisons/Concept.png").read_bytes(), b"nine")
        self.assertTrue((self.family / "current/One/10-rigged/.gdignore").is_file())
        self.assertFalse(base.exists() or (self.family / "candidates").exists())
        self.cli("check", self.family / "current/One/10-rigged/One")


if __name__ == "__main__":
    unittest.main()
