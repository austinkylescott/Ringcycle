"""Render every validation image and the spin video from the saved .blend. Does not save the .blend.
blender -b blender/Orphanode.blend --python-exit-code 1 -P blender/render.py -- [views|matches|spin]
Without a word it renders everything. The three parts can run side by side."""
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
POSES = {m.name: m.frame for m in bpy.data.actions["Poses"].pose_markers} or {m.name: m.frame for m in bpy.context.scene.timeline_markers}
CONCEPT = flat(load(ROOT / "references/ps1-concept/Orphanode-PS1-v2.png"))
ART = flat(load(ROOT / "references/official-art/Orphanode-Official-Art-v2.png"))
SIDES = {"Front": (0, 3), "Rear": (180, 3), "Left": (-90, 3), "Right": (90, 3), "ThreeQuarter": (40, 10), "BackQuarter": (145, 12), "Top": (0, 89)}


def matched(camera, reference, frame, look="texture"):
    height, width = reference.shape[:2]
    with Stage(None, look, frame) as stage:
        stage.scene.camera = bpy.data.objects[camera]
        return flat(stage.shoot(width, height))


def one(turn, rise, frame, size=900, look="texture", span=3.0, centre=(0, 0, 1.1), change=None):
    with Stage(None, look, frame) as stage:
        extra = change(stage) if change else []
        stage.centre = Vector(centre)
        stage.orbit(turn, rise, span)
        picture = flat(stage.shoot(size, size))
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
    """A 32 x 32 checker in place of both atlases, so a square is eight texels."""
    y, x = np.mgrid[:256, :256] // 8
    pixels = np.ones((256, 256, 4), np.float32)
    pixels[..., :3] = np.where(((x + y) % 2)[..., None], (.93, .55, .25), (.18, .35, .6))
    image = bpy.data.images.new("Checker", 256, 256)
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
part = sys.argv[-1] if sys.argv[-1] in ("views", "matches", "spin") else ""
if part in ("", "views"):
    for name, (turn, rise) in SIDES.items():
        save(OUT / f"a-pose/{name}.png", one(turn, rise, rest))
    sheet = []
    for name, frame in POSES.items():
        pair = [one(turn, 8, frame, 600, span=3.2) for turn in (25, 150)]
        save(OUT / f"articulation/{name}.png", np.hstack(pair))
        sheet.append(np.hstack([fit(p, 340, 340) for p in pair]))
    save(OUT / "Poses.png", grid(sheet, 4))
    views["sheet"](OUT / "Clay.png", look="grey", frame=concept)
    views["sheet"](OUT / "Views.png", look="texture", frame=concept)
    for name, turn in (("Front", 0), ("Back", 180)):
        save(OUT / f"wireframe/{name}.png", one(turn, 3, rest, 1200, change=wire))
        save(OUT / f"uv-checker/{name}.png", one(turn, 3, rest, 1200, change=checker))
    atlases = [flat(load(ROOT / f"blender/textures/{n}.png")).repeat(3, 0).repeat(3, 1) for n in ("Orphanode", "OrphanodeBody", "OrphanodeBlink", "OrphanodeAngry", "OrphanodeHurt")]
    save(OUT / "Atlases.png", grid(atlases, 3))
if part in ("", "matches"):
    rig = bpy.data.objects["Rig"]
    rig.data.pose_position = "REST"  # the target stands in the rig's own rest
    views["target"](OUT / "comparisons/TargetBody.png", ROOT / "references/target", without=("Scythe",), look="texture", frame=rest, size=900)
    views["target"](OUT / "comparisons/TargetHead.png", ROOT / "references/target", parts=["Hood", "Bolt", "Head", "Muzzle", "Nose", "Ear"], look="texture", frame=rest, size=900)
    rig.data.pose_position = "POSE"

    model = matched("Match", CONCEPT, concept)
    posed = matched("Match Illustration", ART, illustration)
    save(OUT / "comparisons/Concept.png", model)
    save(OUT / "comparisons/Illustration.png", posed)
    save(OUT / "comparisons/Character.png", np.hstack([ART, posed]))
    save(OUT / "comparisons/Overlay.png", (CONCEPT + model) / 2)
    save(OUT / "comparisons/Triptych.png", np.hstack([CONCEPT, matched("Match", CONCEPT, concept, "grey"), model]))

    atlas = bpy.data.materials["Orphanode"].node_tree.nodes["Atlas"]
    base, faces = atlas.image, []
    bpy.data.objects["Scythe"].hide_render = True
    for name in ("", "Blink", "Angry", "Hurt"):
        atlas.image = bpy.data.images[f"Orphanode{name}.png"]
        faces.append(np.vstack([one(turn, 4, rest, 560, span=1.1, centre=(0, -.1, 1.5)) for turn in (0, 35)]))
    save(OUT / "comparisons/Faces.png", np.hstack(faces))
    atlas.image = base
    bpy.data.objects["Scythe"].hide_render = False
if part in ("", "spin"):
    spins(OUT / "turntable/Spin.mp4", (concept, rest))
