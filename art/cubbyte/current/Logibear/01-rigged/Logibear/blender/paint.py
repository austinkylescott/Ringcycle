"""Pack the pattern into the atlases and paint them from layout.py. Reads the shape with its mirror, writes the painted model without it.

blender -b blender/Logibear-Shape.blend --python-exit-code 1 -P blender/paint.py -- blender/Logibear.blend
Every texel is the average of 16 places on the body, so slanted lines stay clean.
"""
import json
from pathlib import Path
import runpy
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np

HERE = Path(__file__).resolve().parent
plan, shape = runpy.run_path(str(HERE / "layout.py")), runpy.run_path(str(HERE / "shape_body.py"))
SIZE, SUB, PAD = 256, 4, 1
# Texels per metre against the rest of the same atlas. The face is finer.
FINE = {"Head/front": 1.7, "Muzzle/side": 1.7, "Muzzle/end": 1.7, "Nose/side": 1.4, "Nose/end": 1.4,
        "Ear/front": 1.5, "Ear/back": 1.0, "Ear/rim": .7, "Ear/hole": .7, "Head/back": 1.0, "Head/crown": 1.0,
        "Foot/sole": 2.2, "Foot/side": .8, "Foot/top": .3, "Gauntlet/side": 1.25, "Drop/side": .8, "Drop/tip": .8, "Drop/end": .6, "Gauntlet/inside": .5, "Gauntlet/deep": .3, "Stub/side": .4, "Ring/side": .5,
        "GemAmber/face": 1.8, "GemLavender/face": 1.8, "Torso/bottom": .6}
FLAT = {"Gauntlet", "Drop", "Foot", "Ring", "Stub"}  # one tone for each plane, as metal has
ATLAS = {"Head": "Logibear", "Muzzle": "Logibear", "Nose": "Logibear", "Ear": "Logibear"}
SHARED = ("Ear/rim", "Ear/hole", "Gauntlet", "Drop", "Foot", "Stub", "Ring")  # both sides look the same, so they share one place


def hexes(ramp):
    return np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for h in ramp])


RAMPS = {k: hexes(v) for k, v in plan["RAMPS"].items()}


def apply_mirror(o):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    for m in [m for m in o.modifiers if m.type == "MIRROR"]:
        bpy.ops.object.modifier_apply(modifier=m.name)


def join(o, other):
    """Take the other object into this one, with its islands."""
    names = list(o["islands"])
    shift = len(names)
    for d in other.data.attributes["island"].data:
        d.value += shift
    o["islands"] = names + list(other["islands"])
    bpy.ops.object.select_all(action="DESELECT")
    other.select_set(True)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()


class Face:
    def __init__(self, o, polygon, name, key, uv, side):
        self.o, self.index, self.name, self.key, self.uv, self.side = o, polygon.index, name, key, uv, side
        self.corners = np.array([o.data.vertices[i].co[:] for i in polygon.vertices])
        self.normal = np.array(polygon.normal[:])


def read(o):
    """Faces with their pattern. Right halves are unrolled to the other side, so a part across the middle is one island."""
    mesh, names = o.data, list(o["islands"])
    place, pattern = mesh.attributes["island"].data, mesh.uv_layers["Pattern"].data
    out, reach = [], {}
    for p in mesh.polygons:
        part, island = names[place[p.index].value].split("/")
        uv = np.array([pattern[i].uv[:] for i in p.loop_indices])
        side = 1 if p.center.x > 0 else -1
        sided, part = part.endswith(".L") or part in ("RingL", "RingR"), part.removesuffix(".L")
        if part.startswith("Drop"):
            part = "Drop"
        elif part.startswith("Ring"):
            part = "Ring"
        name = f"{part}/{island}"
        if sided:
            key = name if name.startswith(SHARED) else f"{name}{'L' if side > 0 else 'R'}"
        else:
            key = name
            if side < 0 and not part.startswith("Gem"):
                uv[:, 0] *= -1
            reach[name] = max(reach.get(name, 0), np.abs(uv[:, 0]).max())
        out.append(Face(o, p, name, key, uv, side))
    for f in out:  # the back meets at the far ends of the pattern: bring those together
        if f.name.endswith("/back") and f.name in reach:
            f.uv[:, 0] -= f.side * reach[f.name]
    return out


def pack(faces, size):
    """Largest islands first, each as high up as it fits, at the largest scale that fits them all."""
    boxes = {}
    for f in faces:
        low, high = f.uv.min(0), f.uv.max(0)
        if f.key in boxes:
            low, high = np.minimum(low, boxes[f.key][0]), np.maximum(high, boxes[f.key][1])
        boxes[f.key] = (low, high, FINE.get(f.name, 1.0) if not f.name.endswith("hidden") else .02)

    def place(scale):
        sizes = {k: tuple(np.maximum(np.ceil((b - a) * scale * fine), 2).astype(int) + 2 * PAD) for k, (a, b, fine) in boxes.items()}
        top, spots = np.zeros(size, int), {}
        for k in sorted(sizes, key=lambda k: (-max(sizes[k]), k)):
            best = None
            for turned in (False, True):
                w, h = sizes[k][::-1] if turned else sizes[k]
                if w > size:
                    continue
                ys = np.lib.stride_tricks.sliding_window_view(top, w).max(1)
                x = int(ys.argmin())
                if ys[x] + h <= size and (best is None or ys[x] + h < best[0]):
                    best = ys[x] + h, x, int(ys[x]), w, turned
            if best is None:
                return None
            low, x, y, w, turned = best
            top[x:x + w] = low
            spots[k] = (x, y, turned)
        return spots
    scale = 400.
    while not (spots := place(scale)):
        scale *= .99
    for f in faces:
        low, high, fine = boxes[f.key]
        x, y, turned = spots[f.key]
        span = np.maximum(np.ceil((high - low) * scale * fine), 2)
        f.texel = (f.uv - low) / np.maximum(high - low, 1e-6) * span + PAD
        f.texel = (f.texel[:, ::-1] if turned else f.texel) + (x, y)
    print(f"{len(boxes)} islands at {scale:.0f} texels a metre")


def fill(faces, size):
    """For every texel: its face and 16 places on the resting body."""
    best = np.full((size, size), -9.)
    face = np.full((size, size), -1)
    spot = np.zeros((size, size, SUB * SUB, 3), np.float32)
    steps = (np.arange(SUB) + .5) / SUB
    sub = np.stack(np.meshgrid(steps, steps), -1).reshape(-1, 2)
    for number, f in enumerate(faces):
        co = f.corners
        for i in range(1, len(co) - 1):
            t, c = f.texel[[0, i, i + 1]], co[[0, i, i + 1]]
            m = np.array([t[1] - t[0], t[2] - t[0]])
            if abs(np.linalg.det(m)) < 1e-6:
                continue
            back = np.linalg.inv(m)
            x0, y0 = np.maximum(np.floor(t.min(0)).astype(int) - PAD, 0)
            x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + PAD, size)
            gy, gx = np.mgrid[y0:y1, x0:x1]
            mid = (np.stack([gx, gy], -1) + .5 - t[0]) @ back
            depth = np.minimum(np.minimum(mid[..., 0], mid[..., 1]), 1 - mid.sum(-1))
            take = depth > best[y0:y1, x0:x1] + 1e-6
            ys, xs = gy[take], gx[take]
            st = (np.stack([xs, ys], -1)[:, None] + sub - t[0]) @ back
            best[ys, xs], face[ys, xs] = depth[take], number
            spot[ys, xs] = c[0] + st @ np.array([c[1] - c[0], c[2] - c[0]])
    return face, spot


def paints(name, side, normal, p):
    """Names of paints for places p on one face group."""
    part, island = name.split("/")
    xz = p[:, [0, 2]]
    if part in ("Head", "Torso", "Leg"):
        return plan["body"](xz, (normal[:, 1] < 0) & (normal[:, 2] > -.95), normal[:, 2] < -.8, part == "Head")
    if part == "Muzzle":
        return plan["muzzle"](xz)
    if part == "Nose":
        return np.full(len(p), "nose", "U6")
    if part == "Ear":
        if island in ("rim", "hole"):
            return np.full(len(p), "gold" if island == "rim" else "hole", "U6")
        turn = Matrix.Rotation(np.radians(-10 * side), 3, "Z").inverted()
        local = (p - np.array((side * .335, .06, 1.575))) @ np.array(turn).T
        return plan["ear"](np.column_stack([local[:, 0] * side, local[:, 2]]), island == "front", "pale" if side > 0 else "dark")
    if part == "Gauntlet":
        if island in ("inside", "deep"):
            return np.full(len(p), "hole", "U8")
        if island != "side":
            return np.full(len(p), "gold", "U8")
        local = arm(side, p)
        return plan["gauntlet"](np.degrees(np.arctan2(local[:, 0], -local[:, 1])), -local[:, 2])
    if part == "Drop":
        local = arm(side, p)
        return plan["drop"](np.degrees(np.arctan2(local[:, 0], -local[:, 1])), -local[:, 2])
    if part == "Foot" and island == "sole":
        return plan["sole"](np.column_stack([p[:, 0] - side * .325, -p[:, 1]]))
    if part.startswith("Gem"):
        x, z, _ = shape["GEMS"][part[3:]]
        return plan["gem"](np.column_stack([p[:, 0] - x, (p[:, 2] - z) / .97]), part[3:].lower())
    return np.full(len(p), {"Foot": "gold", "Stub": "stub", "Ring": "ring"}[part], "U8")


def arm(side, p):
    """Places on the resting body as the left gauntlet sees them: z back to the shoulder, -y to the front."""
    frame = np.array(shape["gauntlet_frame"]().inverted())
    return (p * (side, 1, 1)) @ frame[:3, :3].T + frame[:3, 3]


def tone(normal, p, low, high):
    """0 to 3 on the ramp, in thirds: light on planes that look up, darker downwards."""
    height = (p[:, 2] - low) / max(high - low, 1e-6)
    return np.clip(np.round(3 * (1.8 - 1.5 * normal[:, 2] - 1.3 * (height - .5))) / 3, 0, 3)


def colour(faces, size):
    face, spot = fill(faces, size)
    rgb = np.zeros((size, size, 3))
    done = face >= 0
    normals = np.array([f.normal for f in faces])
    heights = {}
    for f in faces:
        z = f.corners[:, 2]
        a, b = heights.get(f.name.split("/")[0], (9, -9))
        heights[f.name.split("/")[0]] = (min(a, *z), max(b, *z))
    groups = {}
    for i in np.unique(face[done]):
        groups.setdefault((faces[i].name, faces[i].side), []).append(i)
    for (name, side), members in groups.items():
        ys, xs = np.nonzero(np.isin(face, members))
        p = spot[ys, xs].reshape(-1, 3).astype(float)
        n = np.repeat(normals[face[ys, xs]], SUB * SUB, 0)
        kind = paints(name, side, n, p)
        flat = name.split("/")[0] in FLAT
        middle = np.array([f.corners.mean(0) for f in faces])[face[ys, xs]] if flat else spot[ys, xs].mean(1)
        middle = np.repeat(middle, SUB * SUB, 0).astype(float)
        step = tone(n, middle, *heights[name.split("/")[0]])
        if name.startswith("Gem"):  # the rim is light above and dark below, all the way round its edge
            x, z, _ = shape["GEMS"][name.split("/")[0][3:]]
            way = p[:, [0, 2]] - (x, z)
            step = np.where(kind == "gold", np.clip(1.2 - 1.4 * way[:, 1] / np.hypot(*way.T), 0, 3), step)
        out = np.zeros((len(p), 3))
        for k in np.unique(kind):
            s, r = step[kind == k], RAMPS[k]
            low = np.minimum(s.astype(int), 2)
            out[kind == k] = r[low] + (r[low + 1] - r[low]) * (s - low)[:, None]
        rgb[ys, xs] = out.reshape(len(ys), -1, 3).mean(1)
    for _ in range(3):  # bleed into the gaps
        for axis, way in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near, has = np.roll(rgb, way, axis), np.roll(done, way, axis)
            new = has & ~done
            rgb[new] = near[new]
            done = done | new
    return rgb


def image(name, rgb, folder):
    size = rgb.shape[0]
    img = bpy.data.images.get(name) or bpy.data.images.new(name, size, size)
    px = np.ones((size, size, 4), np.float32)
    px[..., :3] = rgb
    img.pixels.foreach_set(px[::-1].ravel())
    img.filepath_raw, img.file_format = str(folder / f"{name}.png"), "PNG"
    img.save()
    return img


def material(name, img):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    tex = nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation = img, "Closest"
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Roughness"].default_value, shader.inputs["Specular IOR Level"].default_value = 1, 0
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    links.new(shader.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    nodes.active, tex.name = tex, "Atlas"
    m.use_backface_culling = True
    return m


def run(objects, folder):
    folder.mkdir(parents=True, exist_ok=True)
    faces = [f for o in objects for f in read(o)]
    atlas = lambda f: ATLAS.get(f.name.split("/")[0], "LogibearBody")
    for o in objects:
        o.data.materials.clear()
        o.data.uv_layers.active = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active.active_render = True
    for name in ("Logibear", "LogibearBody"):
        mine = [f for f in faces if atlas(f) == name]
        pack(mine, SIZE)
        paint = material(name, image(name, colour(mine, SIZE), folder))
        for mood in ("Blink", "Angry", "Hurt") if name == "Logibear" else ():
            plan["eyes"].__globals__["MOOD"][0] = mood
            image(name + mood, colour(mine, SIZE), folder).use_fake_user = True
        plan["eyes"].__globals__["MOOD"][0] = ""
        for f in mine:
            slots, p = f.o.data.materials, f.o.data.polygons[f.index]
            if name not in slots:
                slots.append(paint)
            p.material_index = slots.find(name)
            for i, t in zip(p.loop_indices, f.texel):
                f.o.data.uv_layers.active.data[i].uv = (t[0] / SIZE, 1 - t[1] / SIZE)


# How much of the baked shade stays. It turns to dirt on the face, and the eyes and gems must look lit.
KEEP = {"Muzzle": .12, "Nose": .1, "Head": .5, "Ear": .7, "GemAmber": 0, "GemLavender": 0, "Gauntlet": .8, "Drop": .7}


def shade(objects):
    tool = runpy.run_path(str(next(p for p in HERE.parents if (p / "scripts/character_shade.py").is_file()) / "scripts/character_shade.py"))
    tool["bake"](alone=["RingMesh"])
    for o in objects:
        lift(o)


def lift(o):
    layer, by = o.data.color_attributes["Shade"], {f.index: f for f in read(o)}
    for p in o.data.polygons:
        part = by[p.index].name.split("/")[0]
        keep = KEEP.get(part, 1)
        if part == "Head" and p.normal.y < 0 and 1.42 < p.center.z < 1.55 and abs(p.center.x) < .3:
            keep = 0  # the eyes
        if by[p.index].name == "Foot/sole":
            keep = .3
        for i in p.loop_indices:
            c = layer.data[i].color
            layer.data[i].color = (*(1 - (1 - x) * keep for x in c[:3]), 1)


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    bpy.context.scene.frame_set(1)
    body, gems, ring = (bpy.data.objects[n] for n in ("Body", "Gems", "RingMesh"))
    apply_mirror(body)
    join(body, gems)
    run([body, ring], out.parent / "textures")
    shade([body, ring])
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    bpy.ops.file.make_paths_relative()  # or the textures are lost when the package moves
    bpy.ops.wm.save_mainfile()
