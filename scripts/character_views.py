"""Look at a character the way a reviewer would: every side, framed, in a few seconds.

Runs inside Blender. It copies the posed meshes into a temporary scene, so the open file is not changed.
The character faces -Y, as in the front view.

In the live window, through execute_blender_code:
  import runpy; views = runpy.run_path(r"REPO/scripts/character_views.py")
  views["sheet"](r"OUT.png", bodies=["Body"], refs=[r"FRONT.png", r"SIDE.png"])
On a saved file:
  blender -b FILE --python-exit-code 1 -P scripts/character_views.py -- sheet OUT.png [options]
  blender -b FILE --python-exit-code 1 -P scripts/character_views.py -- match OUT.png --refs ART.png
  blender -b FILE --python-exit-code 1 -P scripts/character_views.py -- spin OUT.mp4

sheet  eight views in one image. References go in a row above them
match  reference, model and both overlaid, through the scene camera named Match
spin   one turn in five seconds
Options: --bodies ARMATURE_OR_MESH ...  --look grey|texture  --frame N  --refs PNG ...

A part is a vertex group named "Part X", or a whole object without such groups. ".L" and ".R" are left off.
Texture looks use the light of the game, smooth shading and unfiltered texels.
"""
import argparse
from math import cos, pi, radians, sin
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector
import numpy as np

VIEWS = [("front", 0, 3), ("left", -90, 3), ("right", 90, 3), ("back", 180, 3),
         ("three-quarter", 40, 10), ("other side", -40, 10), ("back quarter", 145, 12), ("top", 0, 89)]
BACK = (.15, .19, .24)
SUN, AMBIENT = .5, .55  # the light of scenes/combat/FighterLight.tscn


def parts_of(o, mesh):
    """The part name of each face. The mesh may be an evaluated copy of the object's own."""
    groups = {g.index: g.name[5:] for g in o.vertex_groups if g.name.startswith("Part ")}
    held = [{groups[g.group] for g in v.groups if g.group in groups} for v in mesh.vertices]
    out = []
    for f in mesh.polygons:
        shared = set.intersection(*(held[i] for i in f.vertices))
        out.append((sorted(shared)[0] if shared else o.name).removesuffix(".L").removesuffix(".R"))
    return out


class Stage:
    """A temporary scene holding still copies of the chosen bodies in their current pose."""

    def __init__(self, bodies=None, look="grey", frame=None):
        self.home = bpy.context.scene
        self.look, self.at = look, frame
        self.bodies = bodies
        self.made, self.paints, self.lights = [], [], []

    def __enter__(self):
        before = self.home.frame_current
        if self.at is not None:
            self.home.frame_set(self.at)
        deps = bpy.context.evaluated_depsgraph_get()
        self.scene = bpy.data.scenes.new("Views")
        try:
            meshes = [o for o in self.home.objects if o.type == "MESH" and not o.hide_render]
            if self.bodies:
                missing = [n for n in self.bodies if n not in self.home.objects]
                if missing:
                    raise ValueError(f"No object named {missing}")
                meshes = [o for o in meshes if self.wanted(o)]
            if not meshes:
                raise ValueError("No mesh to show")
            low, high = Vector((1e9,) * 3), Vector((-1e9,) * 3)
            for o in meshes:
                e = o.evaluated_get(deps)
                mesh = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=deps)
                mesh.transform(e.matrix_world)
                if e.matrix_world.determinant() < 0:
                    mesh.flip_normals()
                copy = bpy.data.objects.new("Views", mesh)
                self.scene.collection.objects.link(copy)
                self.made.append(copy)
                for v in mesh.vertices:
                    low = Vector(map(min, low, v.co))
                    high = Vector(map(max, high, v.co))
            size = high - low
            self.centre, self.span = (low + high) / 2, max(1.06 * size.z, 1.06 * size.xy.length, 1e-3)
        except Exception:
            self.__exit__()
            raise
        finally:
            if self.at is not None:
                self.home.frame_set(before)
        self.camera = bpy.data.objects.new("Views", bpy.data.cameras.new("Views"))
        self.scene.collection.objects.link(self.camera)
        self.scene.camera = self.camera
        r, shade = self.scene.render, self.scene.display.shading
        r.engine = "BLENDER_WORKBENCH"
        r.resolution_percentage = 100
        r.film_transparent = True
        self.scene.view_settings.view_transform = "Standard"
        self.scene.view_settings.exposure = 0
        shade.light = "STUDIO"
        shade.color_type = "SINGLE"
        shade.single_color = (.62, .62, .64)
        shade.show_specular_highlight = False
        shade.show_cavity = self.look == "grey"
        shade.show_backface_culling = True
        if self.look == "texture":
            self.light_paint()
        return self

    def light_paint(self):
        """The atlas in the light of the game's character stage."""
        self.scene.render.engine = "BLENDER_EEVEE"
        world = bpy.data.worlds.new("Views light")
        world.use_nodes = True
        background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
        background.inputs["Color"].default_value = (1, 1, 1, 1)
        background.inputs["Strength"].default_value = AMBIENT
        self.scene.world = world
        light = bpy.data.lights.new("Views", "SUN")
        light.energy, light.use_shadow = SUN * pi, False
        sun = bpy.data.objects.new("Views", light)
        sun.rotation_euler = Vector((sin(radians(25)) * cos(radians(42)), -cos(radians(25)) * cos(radians(42)), sin(radians(42)))).to_track_quat("Z", "Y").to_euler()
        self.scene.collection.objects.link(sun)
        self.lights = [sun, light, world]
        for o in self.made:
            for i, m in enumerate(list(o.data.materials)):
                image = atlas(m)
                paint = bpy.data.materials.new("Views")
                self.paints.append(paint)
                paint.use_nodes = True
                nodes, links = paint.node_tree.nodes, paint.node_tree.links
                nodes.clear()
                colour = nodes.new("ShaderNodeRGB").outputs[0]
                colour.default_value = tuple(m.diffuse_color) if m else (1, 1, 1, 1)
                solid = None
                if image:
                    node = nodes.new("ShaderNodeTexImage")
                    node.image, node.interpolation = image, "Closest"
                    colour = node.outputs["Color"]
                    solid = nodes.new("ShaderNodeMath")  # cut-out fur edges
                    solid.operation = "ROUND"
                    links.new(node.outputs["Alpha"], solid.inputs[0])
                surface = nodes.new("ShaderNodeBsdfDiffuse")
                links.new(colour, surface.inputs["Color"])
                shown = surface
                if solid:
                    shown = nodes.new("ShaderNodeMixShader")
                    links.new(solid.outputs[0], shown.inputs[0])
                    links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], shown.inputs[1])
                    links.new(surface.outputs[0], shown.inputs[2])
                links.new(shown.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
                paint.use_backface_culling = m.use_backface_culling if m else True
                o.data.materials[i] = paint

    def wanted(self, o):
        armatures = [m.object for m in o.modifiers if m.type == "ARMATURE" and m.object]
        while o:
            if o.name in self.bodies or any(a.name in self.bodies for a in armatures):
                return True
            o = o.parent
        return False

    def __exit__(self, *_):
        meshes = [o.data for o in self.made]
        camera = getattr(self, "camera", None)
        for o in self.made:
            bpy.data.objects.remove(o)
        for m in meshes:
            bpy.data.meshes.remove(m)
        if camera:
            data = camera.data
            bpy.data.objects.remove(camera)
            bpy.data.cameras.remove(data)
        for m in self.paints:
            bpy.data.materials.remove(m)
        if self.lights:
            sun, light, world = self.lights
            bpy.data.objects.remove(sun)
            bpy.data.lights.remove(light)
            bpy.data.worlds.remove(world)
        bpy.data.scenes.remove(self.scene)

    def orbit(self, turn, rise, span=None):
        a, e = radians(turn), radians(rise)
        way = Vector((sin(a) * cos(e), -cos(a) * cos(e), sin(e)))
        self.camera.location = self.centre + way * self.span * 4
        self.camera.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
        self.camera.data.type = "ORTHO"
        self.camera.data.ortho_scale = span or self.span
        self.camera.data.clip_end = self.span * 10

    def shoot(self, width, height):
        r = self.scene.render
        r.resolution_x, r.resolution_y = width, height
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        with tempfile.TemporaryDirectory() as folder:
            r.filepath = str(Path(folder) / "view.png")
            bpy.ops.render.render(write_still=True, scene=self.scene.name)
            return load(r.filepath)


def atlas(material):
    """The image a material shows: its active texture node, or its first."""
    nodes = material.node_tree.nodes if material and material.node_tree else []
    images = [n for n in nodes if n.type == "TEX_IMAGE" and n.image]
    return next((n.image for n in images if n == material.node_tree.nodes.active), images[0].image if images else None)


def load(path):
    """Image as rows from the top, with alpha."""
    image = bpy.data.images.load(str(Path(path).resolve()))
    try:
        width, height = image.size
        if not width:
            raise ValueError(f"Cannot read {path}")
        p = np.empty(width * height * 4, np.float32)
        image.pixels.foreach_get(p)
        return p.reshape(height, width, 4)[::-1].copy()
    finally:
        bpy.data.images.remove(image)


def save(path, rgb):
    height, width = rgb.shape[:2]
    image = bpy.data.images.new("Views", width, height, alpha=rgb.shape[2] == 4)
    try:
        out = np.ones((height, width, 4), np.float32)
        out[..., :rgb.shape[2]] = rgb
        image.pixels.foreach_set(out[::-1].ravel())
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        image.filepath_raw, image.file_format = str(Path(path).resolve()), "PNG"
        image.save()
    finally:
        bpy.data.images.remove(image)
    print("Wrote", path)


def flat(rgba):
    return rgba[..., :3] * rgba[..., 3:] + np.array(BACK, np.float32) * (1 - rgba[..., 3:])


def fit(rgb, width, height):
    """Scale into a box without stretching."""
    h, w = rgb.shape[:2]
    scale = min(width / w, height / h)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    rows = ((np.arange(nh) + .5) / scale).astype(int).clip(0, h - 1)
    cols = ((np.arange(nw) + .5) / scale).astype(int).clip(0, w - 1)
    box = np.full((height, width, 3), BACK, np.float32)
    y, x = (height - nh) // 2, (width - nw) // 2
    box[y:y + nh, x:x + nw] = rgb[rows][:, cols]
    return box


def sheet(out, bodies=None, look="grey", frame=None, refs=(), size=480):
    with Stage(bodies, look, frame) as stage:
        cells = []
        for _, turn, rise in VIEWS:
            stage.orbit(turn, rise)
            cells.append(flat(stage.shoot(size, size)))
    rows = [np.hstack(cells[:4]), np.hstack(cells[4:])]
    if refs:
        rows.insert(0, np.hstack([fit(flat(load(r)), size * 4 // len(refs), size) for r in refs])[:, :size * 4])
        rows[0] = fit(rows[0], size * 4, size)
    save(out, np.vstack(rows))
    print("Views, by row:", ", ".join(v[0] for v in VIEWS))


def match(out, refs, bodies=None, look="texture", frame=None):
    camera = bpy.context.scene.objects.get("Match")
    if not camera or camera.type != "CAMERA":
        raise ValueError("Add a camera named Match that sees the character as the reference does")
    if len(refs) != 1:
        raise ValueError("match takes one reference")
    ref = flat(load(refs[0]))
    height, width = ref.shape[:2]
    with Stage(bodies, look, frame) as stage:
        stage.scene.camera = camera
        model = flat(stage.shoot(width, height))
    save(out, np.hstack([ref, model, (ref + model) / 2]))


def show_background(world):
    """Show the backdrop to the camera while the world keeps lighting the model."""
    nodes, links = world.node_tree.nodes, world.node_tree.links
    lit = next(n for n in nodes if n.type == "BACKGROUND")
    seen = nodes.new("ShaderNodeBackground")
    seen.inputs["Color"].default_value = (*(c ** 2.2 for c in BACK), 1)
    mix = nodes.new("ShaderNodeMixShader")
    links.new(nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
    links.new(lit.outputs[0], mix.inputs[1])
    links.new(seen.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], next(n for n in nodes if n.type == "OUTPUT_WORLD").inputs["Surface"])


def spin(out, bodies=None, look="grey", frame=None, size=720, turn=120):
    with Stage(bodies, look, frame) as stage:
        stage.scene.frame_start, stage.scene.frame_end = 1, turn
        flat_span = max(Vector((v.co.x - stage.centre.x, v.co.y - stage.centre.y)).length for o in stage.made for v in o.data.vertices)
        tall = max(abs(v.co.z - stage.centre.z) for o in stage.made for v in o.data.vertices)
        for i in range(turn):
            stage.orbit(360 / turn * i, 8, 2.15 * max(flat_span, tall))
            stage.camera.rotation_mode = "QUATERNION"
            stage.camera.rotation_quaternion = (stage.camera.location - stage.centre).to_track_quat("Z", "Y")
            stage.camera.keyframe_insert("location", frame=i + 1)
            stage.camera.keyframe_insert("rotation_quaternion", frame=i + 1)
        r = stage.scene.render
        r.film_transparent = False
        world = None
        if stage.lights:
            show_background(stage.scene.world)
        else:
            world = bpy.data.worlds.new("Views")
            world.color = tuple(c ** 2.2 / 2 ** stage.scene.view_settings.exposure for c in BACK)
            stage.scene.world = world
        r.resolution_x = r.resolution_y = size
        r.fps = 24
        r.image_settings.media_type = "VIDEO"
        r.image_settings.file_format = "FFMPEG"
        r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        r.use_file_extension = False
        r.filepath = str(Path(out).resolve())
        bpy.ops.render.render(animation=True, scene=stage.scene.name)
        action = stage.camera.animation_data.action
    if world:
        bpy.data.worlds.remove(world)
    bpy.data.actions.remove(action)
    if not Path(out).is_file():
        raise ValueError(f"No video at {out}")
    print("Wrote", out)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("sheet", "match", "spin"))
    parser.add_argument("out", type=lambda p: Path(p).resolve())
    parser.add_argument("--bodies", nargs="+")
    parser.add_argument("--look", choices=("grey", "texture"))
    parser.add_argument("--frame", type=int)
    parser.add_argument("--refs", nargs="+", default=[])
    args = parser.parse_args(argv)
    options = dict(bodies=args.bodies, frame=args.frame)
    if args.look:
        options["look"] = args.look
    if args.command != "spin":
        options["refs"] = args.refs
    globals()[args.command](args.out, **options)


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
