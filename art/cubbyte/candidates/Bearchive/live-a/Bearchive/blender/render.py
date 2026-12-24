"""Render every validation image and the spin video from the saved .blend. Does not save the .blend.
blender -b blender/Bearchive.blend --python-exit-code 1 -P blender/render.py [-- views|poses|maps|match|faces|spin]
Without a name it renders everything. Separate Blenders can render the parts at the same time."""
from pathlib import Path
import runpy
import sys
import tempfile
import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(bpy.data.filepath).resolve().parents[1]
OUT = ROOT / "validation"
REPO = next(p for p in ROOT.parents if (p / "scripts/character_views.py").is_file())
views = runpy.run_path(str(REPO / "scripts/character_views.py"))
Stage, flat, load, save, fit = (views[k] for k in ("Stage", "flat", "load", "save", "fit"))
POSES = {m.name: m.frame for m in bpy.context.scene.timeline_markers}
BEARS = dict(Archer=((-1.15, -.1, 1.68), 1.1, (0, 40)), Herbalist=((1.15, -.1, 1.42), 1.0, (0, -38)))  # head, width of the picture, turns
CONCEPT = flat(load(ROOT / "references/ps1-concept/Bearchive-PS1-v2.png"))
ART = flat(load(ROOT / "references/official-art/Bearchive-Official-Art-v2.png"))
SIDES = {"Front": (0, 3), "Rear": (180, 3), "Left": (-90, 3), "Right": (90, 3), "ThreeQuarter": (40, 10), "BackQuarter": (145, 12), "Top": (0, 89)}


def matched(camera, reference, frame, look="texture"):
    height, width = reference.shape[:2]
    with Stage(None, look, frame) as stage:
        stage.scene.camera = bpy.data.objects[camera]
        return flat(stage.shoot(width, height))


def one(turn, rise, frame, size=900, look="texture", span=5.2, centre=(0, 0, 1.2), change=None, wide=1.6, bodies=None):
    with Stage(bodies, look, frame) as stage:
        extra = change(stage) if change else []
        stage.centre = Vector(centre)
        stage.orbit(turn, rise, span)
        picture = flat(stage.shoot(int(size * wide), size))
        stage.made += extra
    return picture


def wire(stage):
    """Black tubes along every edge, over grey."""
    stage.scene.display.shading.color_type = "OBJECT"
    tubes = []
    for o in stage.made:
        o.color = (.62, .62, .66, 1)
        tube = bpy.data.objects.new("Views", o.data.copy())
        tube.color = (.02, .02, .03, 1)
        stage.scene.collection.objects.link(tube)
        wires = tube.modifiers.new("Wire", "WIREFRAME")
        wires.thickness, wires.offset, wires.use_boundary = .009, 0, True
        tubes.append(tube)
    return tubes


def checker(stage):
    """A 16 x 16 checker in place of the atlases, so a square is eight texels."""
    y, x = np.mgrid[:128, :128] // 8
    pixels = np.ones((128, 128, 4), np.float32)
    pixels[..., :3] = np.where(((x + y) % 2)[..., None], (.93, .55, .25), (.18, .35, .6))
    image = bpy.data.images.new("Checker", 128, 128)
    image.pixels.foreach_set(pixels.ravel())
    paint = bpy.data.materials.new("Checker")
    paint.use_nodes = True
    node = paint.node_tree.nodes.new("ShaderNodeTexImage")
    node.image, node.interpolation = image, "Closest"
    paint.node_tree.nodes.active = node
    for o in stage.made:
        for i in range(len(o.data.materials)):
            o.data.materials[i] = paint
    return []


def grid(cells, columns):
    cells = cells + [np.full_like(cells[0], views["BACK"])] * (-len(cells) % columns)
    return np.vstack([np.hstack(cells[i:i + columns]) for i in range(0, len(cells), columns)])


def spins(out, frames):
    """One full turn per frame, joined."""
    with tempfile.TemporaryDirectory() as folder:
        scene = bpy.data.scenes.new("Join")
        strips = scene.sequence_editor_create().strips
        start = 1
        for i, frame in enumerate(frames):
            part = str(Path(folder) / f"{i}.mp4")
            views["spin"](part, look="texture", frame=frame)
            start += strips.new_movie(str(i), part, 1, start).frame_final_duration
        scene.frame_start, scene.frame_end = 1, start - 1
        scene.view_settings.view_transform = "Standard"
        r = scene.render
        r.resolution_x = r.resolution_y = 720
        r.fps, r.use_file_extension = 24, False
        r.image_settings.media_type, r.image_settings.file_format = "VIDEO", "FFMPEG"
        r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
        Path(out).parent.mkdir(exist_ok=True)
        r.filepath = str(out)
        bpy.ops.render.render(animation=True, scene=scene.name)
        bpy.data.scenes.remove(scene)
    print("Joined", start - 1, "frames")


rest, concept, illustration = POSES["Rest"], POSES["Concept"], POSES["Illustration"]


def render_views():
    for name, (turn, rise) in SIDES.items():
        save(OUT / f"a-pose/{name}.png", one(turn, rise, rest))
    views["sheet"](OUT / "Clay.png", look="grey", frame=concept)
    views["sheet"](OUT / "Views.png", look="texture", frame=concept)


def render_poses():
    sheet = []
    for name, frame in POSES.items():
        pair = [one(turn, 8, frame, 600) for turn in (25, 150)]
        save(OUT / f"articulation/{name}.png", np.hstack(pair))
        sheet.append(np.hstack([fit(p, 480, 300) for p in pair]))
    save(OUT / "Poses.png", grid(sheet, 2))


def render_maps():
    for name, turn in (("Front", 0), ("Back", 180)):
        save(OUT / f"wireframe/{name}.png", one(turn, 3, rest, 1200, change=wire))
        save(OUT / f"uv-checker/{name}.png", one(turn, 3, rest, 1200, change=checker))
    atlases = [flat(load(ROOT / f"blender/textures/{who}{n}.png")).repeat(3, 0).repeat(3, 1) for who in BEARS for n in ("Body", "Gear", "BodyBlink", "BodyAngry", "BodyHurt")]
    save(OUT / "Atlases.png", grid(atlases, 5))


def render_match():
    model = matched("Match", CONCEPT, concept)
    posed = matched("Match Illustration", ART, illustration)
    save(OUT / "comparisons/Concept.png", model)
    save(OUT / "comparisons/Illustration.png", posed)
    save(OUT / "comparisons/Character.png", np.hstack([ART, posed]))
    save(OUT / "comparisons/Overlay.png", (CONCEPT + model) / 2)
    save(OUT / "comparisons/Triptych.png", np.hstack([CONCEPT, matched("Match", CONCEPT, concept, "grey"), model]))


def render_faces():
    rows = []
    for who, (head, span, turns) in BEARS.items():
        atlas = bpy.data.materials[who + "Body"].node_tree.nodes["Atlas"]
        base, faces = atlas.image, []
        for name in ("", "Blink", "Angry", "Hurt"):
            atlas.image = bpy.data.images[f"{who}Body{name}.png"]
            faces += [one(turn, 0, rest, 480, span=span, centre=head, wide=1, bodies=[who]) for turn in turns]
        atlas.image = base
        rows.append(np.hstack(faces))
    save(OUT / "comparisons/Faces.png", np.vstack(rows))


PARTS = dict(views=render_views, poses=render_poses, maps=render_maps, match=render_match, faces=render_faces, spin=lambda: spins(OUT / "turntable/Spin.mp4", (concept, rest)))
for part in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else PARTS:
    PARTS[part]()
