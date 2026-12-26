"""Run with uv run --no-project --with pillow python scripts/test_character_pass.py."""
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

SKIN = dict.fromkeys(("POSITION", "NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0"), 0)
PROP = dict.fromkeys(("POSITION", "NORMAL", "TEXCOORD_0"), 0)


def write_glb(path, meshes=(SKIN,), nodes=({},), triangles=300, picture=None, skins=([0],)):
    blob = io.BytesIO()
    (picture or Image.new("RGB", (256, 128))).save(blob, "PNG")
    blob = blob.getvalue()
    model = dict(meshes=[dict(primitives=[dict(attributes=a)]) for a in meshes], accessors=[dict(count=triangles * 3)],
                 skins=[dict(joints=j) for j in skins], nodes=list(nodes), images=[dict(bufferView=0)],
                 bufferViews=[dict(byteLength=len(blob))], **{k: [{}] for k in ("animations", "materials", "textures")})
    body = json.dumps(model).encode()
    body += b" " * (-len(body) % 4)
    size = 28 + len(body) + len(blob)
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, size, len(body), b"JSON") + body + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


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
            Image.new("RGB", (128, 128)).save(folder / f"{form}-Official-Art-v2.png")

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, self.tool, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout.strip() if ok else result.stderr

    def start(self, form, base="new", ok=True):
        return self.cli("start", "family", form, "study", "--base", base, "--beside", "LEOM", "OGRE", ok=ok)

    def complete(self, package):
        import character_pass as tool
        files = ["README.md", "blender/One.blend", "blender/textures/One.png"]
        files += ["validation/" + p.replace("*", "") for p in tool.PROOFS]
        files += [f"validation/locks/{lock}.json" for lock in tool.LOCKS]
        for file in files:
            (package / file).write_bytes(b"x")
        write_glb(package / "godot/One.glb")

    def test_start_keeps_jobs_apart(self):
        first, second = Path(self.start("One")), Path(self.start("Two"))
        self.assertNotEqual(first, second)
        self.assertTrue((first.parent / ".gdignore").is_file())
        self.assertEqual(json.loads((first / "pass.json").read_text())["beside"], ["LEOM", "OGRE"])
        self.start("One", ok=False)
        self.start("../escape", ok=False)
        self.assertIn("Missing baseline", self.cli("start", "family", "Two", "b", "--base", "03-rigged", "--beside", "LEOM", ok=False))

    def test_check_names_what_is_missing(self):
        package = Path(self.start("One"))
        self.assertIn("Lineup*.png", self.cli("check", package, ok=False))
        self.complete(package)
        self.assertIn("300 triangles", self.cli("check", package))
        (package / "references/One-Official-Art-v2.png").write_bytes(b"changed")
        self.assertIn("Changed reference", self.cli("check", package, ok=False))

    def test_glb_limits(self):
        import character_pass as tool
        path = self.family / "a.glb"

        def refused(text, **options):
            write_glb(path, **options)
            with self.assertRaisesRegex(ValueError, text):
                tool.glb_report(path)
        write_glb(path, triangles=1700, skins=([0], [0]))  # a pair has two bodies
        tool.glb_report(path)
        refused("1700 triangles for 1 bodies", triangles=1700)
        refused(r"texture \(512, 512\)", picture=Image.new("RGB", (512, 512)))
        many = Image.new("RGB", (256, 1))
        many.putdata([(i, 0, 0) for i in range(256)])
        refused("256 colours", picture=many)
        refused("vertex colours or a second UV map", meshes=[SKIN | {"COLOR_0": 0}])
        refused("vertex colours or a second UV map", meshes=[SKIN | {"TEXCOORD_1": 0}])

    def test_prop_on_a_bone(self):
        import character_pass as tool
        path = self.family / "prop.glb"
        body, prop = dict(mesh=0, skin=0, name="Head"), dict(mesh=1)
        write_glb(path, [SKIN, PROP], [dict(children=[2]), body, prop])
        tool.glb_report(path)
        write_glb(path, [SKIN, PROP], [{}, body, prop])
        with self.assertRaisesRegex(ValueError, "held by a bone"):
            tool.glb_report(path)
        write_glb(path, nodes=[dict(name="Head"), dict(name="Head"), dict(mesh=0, skin=0, name="Body")], skins=([0], [1]))
        tool.glb_report(path)  # each rig of a pair has its own Head
        write_glb(path, [SKIN, PROP], [dict(name="Head", children=[2]), body, prop])
        with self.assertRaisesRegex(ValueError, "share a name.*Head"):
            tool.glb_report(path)

    @staticmethod
    def refuse(locked):
        real = Path.rename

        def rename(source, dest):
            if source.name == locked.name and "candidates" in source.parts:
                raise PermissionError("locked")
            return real(source, dest)
        return rename

    def test_first_promotion_counts_on_from_the_archive(self):
        (self.family / "archive/models/One/11-rigged").mkdir(parents=True)
        package = Path(self.start("One"))
        self.complete(package)
        self.cli("promote", package)
        self.assertTrue((self.family / "current/One/12-rigged/One/godot/One.glb").is_file())

    def test_promote_replaces_the_baseline(self):
        import character_pass as tool
        base = self.family / "current/One/09-rigged"
        (base / "One").mkdir(parents=True)
        package = Path(self.start("One", "09-rigged"))
        self.cli("promote", package, ok=False)
        self.complete(package)
        with mock.patch.object(tool, "ART", self.family.parent), mock.patch.object(Path, "rename", autospec=True,
                side_effect=self.refuse(package.parent)), self.assertRaisesRegex(ValueError, "Nothing moved"):
            tool.promote(package.resolve())
        self.assertTrue(package.is_dir() and base.is_dir() and not (base.parent / "10-rigged").exists())
        self.cli("promote", package)
        self.assertTrue((self.family / "archive/models/One/09-rigged/One").is_dir())
        self.assertTrue((self.family / "current/One/10-rigged/.gdignore").is_file())
        self.assertFalse(base.exists() or (self.family / "candidates").exists())
        self.cli("check", self.family / "current/One/10-rigged/One")


if __name__ == "__main__":
    unittest.main()
