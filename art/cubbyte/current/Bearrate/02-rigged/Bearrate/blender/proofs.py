"""The pictures in validation:  blender -b Bearrate.blend --python-exit-code 1 -P proofs.py -- REPO illustration|poses|motion|spin|sheet|pins|faces"""
from pathlib import Path
import runpy
import sys
import tempfile

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(bpy.data.filepath).parent
OUT = HERE.parent / "validation"
REPO, WHAT = sys.argv[-2:]
views = runpy.run_path(str(Path(REPO) / "scripts/character_views.py"))
marks = {m.name: m.frame for m in bpy.context.scene.timeline_markers}


def shot(frame, turn, rise, span, size, height=1.0, bodies=None, x=0):
    with views["Stage"](bodies, "texture", frame) as stage:
        stage.centre = Vector((x, -.1, height))
        stage.orbit(turn, rise, span)
        return views["flat"](stage.shoot(*size))


def illustration():
    art = views["flat"](views["load"](next((HERE.parent / "references").glob("*Official-Art*.png"))))
    views["save"](OUT / "Illustration.png", np.hstack([views["fit"](art[130:1190], 1100, 940), shot(marks["Illustration"], 0, 5, 4.0, (1240, 940), .95, x=-.2)]))


def poses():
    rows = []
    for body, x in ((n, bpy.data.objects[n].location.x) for n in ("Older", "Younger")):
        for turn in (25, -60, 155):
            rows.append(np.hstack([shot(f, turn, 6, 2.95, (300, 330), 1.22, [body], x) for f in marks.values()]))
    views["save"](OUT / "Poses.png", np.vstack(rows))
    print("Poses, by column:", ", ".join(marks))


def motion():
    scene = bpy.data.scenes.new("Motion")
    with tempfile.TemporaryDirectory() as folder:
        strips = scene.sequence_editor_create().strips
        number = 0
        for name, start in marks.items():
            for f in [start] * 14 + list(range(start + 1, start + 12)):  # hold each pose for a moment
                path = Path(folder) / f"{f:03}.png"
                if not path.exists():
                    views["save"](path, shot(f, 18, 8, 4.3, (960, 720), 1.25, x=-.1))
                strip = strips.new_image(name="f", filepath=str(path), channel=1, frame_start=number + 1)
                strip.right_handle = number + 2
                number += 1
        r = scene.render
        scene.view_settings.view_transform = "Standard"
        scene.frame_start, scene.frame_end, r.fps = 1, number, 24
        r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 720, 100
        r.image_settings.media_type, r.image_settings.file_format = "VIDEO", "FFMPEG"
        r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
        r.use_file_extension = False
        r.filepath = str(OUT / "Motion.mp4")
        bpy.ops.render.render(animation=True, scene=scene.name)


def spin():
    views["spin"](str(OUT / "Spin.mp4"), look="texture", frame=marks["Illustration"])


def sheet():
    views["sheet"](str(OUT / "Views.png"), look="texture", frame=marks["Rest"])


def pins():
    paint = runpy.run_path(str(Path(REPO) / "scripts/character_paint.py"))
    art = str(next((HERE.parent / "references").glob("*Official-Art*.png")))
    for body in ("Older", "Younger"):
        paint["pins"](str(OUT / f"Pins-{body}.png"), art, objects=[body + "Body"])


def faces():
    """One row per eye frame: open, angry, hurt, closed. The game shows a frame by moving the eye UVs 32 texels along."""
    halves = []
    for body, height, turn in (("Older", 1.58, 45), ("Younger", 1.38, -45)):
        mesh, x = bpy.data.objects[body + "Body"].data, bpy.data.objects[body].location.x
        eyes = [i for f in mesh.polygons if mesh.materials[f.material_index].name == body + "Eyes" for i in f.loop_indices]
        rows = []
        for frame in range(4):
            rows.append(np.hstack([shot(marks["Rest"], t, 5, 1.0, (360, 360), height, [body], x) for t in (0, turn, turn * 2)]))
            for i in eyes:
                mesh.uv_layers["Atlas"].data[i].uv.x += 32 / 256
        halves.append(np.vstack(rows))
    views["save"](OUT / "Faces.png", np.hstack(halves))


globals()[WHAT]()
