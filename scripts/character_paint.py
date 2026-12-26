"""Turn the official art into the small texture a Digimon World character wears.

Runs inside Blender, on meshes with the UV maps Atlas and Art from character_rings.py.
  import runpy; paint = runpy.run_path(r"REPO/scripts/character_paint.py")
  paint["bake"](r"PACKAGE/blender/textures/Form.png", r"ART.png", touch=r"PACKAGE/blender/textures/Touch.png")
  paint["pins"](r"PACKAGE/validation/Pins.png", r"ART.png")
  paint["export"](r"PACKAGE/godot/Form.glb")

bake    shrinks the pinned art into the atlas, so ink lines and highlights become painted shading. Then:
        the white background is left out, near-black ink inside a coloured area becomes a dark tone of that colour,
        the touch picture goes on top, and everything is reduced to a small palette
pins    draws every part's pins over the art, and names the parts that reach into the background
export  writes the GLB without the Art map
Options for bake: objects=[...], size=(256, 128), colours=96, ink=.42 (0 keeps black ink), holes=[(x, y)] for background
enclosed by the drawing, such as the gap between an arm and the body. cut=["Mane"] names flat sheets of fur or torn cloth:
where their pins reach past the drawing the texture is see-through, so the drawn edge becomes their edge.
Touch is a PNG of the atlas size. Its opaque pixels replace the bake: eyes, other expressions, anything the art hides.
"""
from collections import deque
from pathlib import Path
import runpy

import bpy
import numpy as np

views = runpy.run_path(str(Path(__file__).with_name("character_views.py")))
SIZE = (256, 128)
FINE = 6  # samples across one texel


def pinned(names=None):
    found = [o for o in bpy.context.scene.objects if o.type == "MESH" and {"Atlas", "Art"} <= set(o.data.uv_layers.keys())
             and (names is None or o.name in names)]
    if not found or names and len(found) != len(set(names)):
        raise ValueError(f"No mesh with the UV maps Atlas and Art among {names or 'the objects'}")
    return found


def triangles(o):
    """Corners of each triangle in both maps, as rows from the top."""
    mesh = o.data
    mesh.calc_loop_triangles()
    loops = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get("loops", loops)
    out = []
    for name in ("Atlas", "Art"):
        uv = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers[name].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)[loops].reshape(-1, 3, 2).astype(float)
        uv[..., 1] = 1 - uv[..., 1]
        out.append(uv)
    return out


def background(art, holes=()):
    """The plain colour around the drawing, reached from the edge of the picture and from the holes."""
    plain = np.median(np.concatenate([art[0], art[-1], art[:, 0], art[:, -1]]), 0)
    near = np.abs(art - plain).max(-1) < .12
    out = np.zeros(near.shape, bool)
    high, wide = near.shape
    edge = [(y, x) for x in range(wide) for y in (0, high - 1)] + [(y, x) for y in range(high) for x in (0, wide - 1)]
    queue = deque(p for p in edge + [(int(y), int(x)) for x, y in holes] if near[p])
    for p in queue:
        out[p] = True
    while queue:
        y, x = queue.popleft()
        for p in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= p[0] < high and 0 <= p[1] < wide and near[p] and not out[p]:
                out[p] = True
                queue.append(p)
    return out


def spread(picture, reach, best):
    """Sliding maximum or mean over a square."""
    for axis in (0, 1):
        moved = [np.roll(picture, i, axis) for i in range(-reach, reach + 1)]
        picture = np.maximum.reduce(moved) if best else sum(moved) / len(moved)
    return picture


def soften(art, empty, ink):
    """Lift ink to a dark tone of the colour beside it. Large black areas have no colour beside them and stay black."""
    if not ink:
        return art
    fur = np.where(empty[..., None], 0, art)
    beside = spread(spread(fur, 4, True), 6, False)
    coloured = beside.max(-1) - beside.min(-1) > .12  # white claws and steel keep their black lines
    return np.where((coloured & ~empty)[..., None], np.maximum(art, ink * beside), art)


def palette(texels, colours, rounds=12):
    """Reduce to a few colours. Starts from colours far apart, so a small green eye keeps its green."""
    kinds, back, weight = np.unique(np.round(texels * 255).astype(np.uint8), axis=0, return_inverse=True, return_counts=True)
    back, points = back.ravel(), kinds.astype(float)
    if len(kinds) <= colours:
        return texels
    chosen = [int(weight.argmax())]
    gap = ((points - points[chosen[0]]) ** 2).sum(-1)
    while len(chosen) < colours:
        chosen.append(int(gap.argmax()))
        gap = np.minimum(gap, ((points - points[chosen[-1]]) ** 2).sum(-1))
    centres = points[chosen]
    for _ in range(rounds):
        near = ((points[:, None] - centres[None]) ** 2).sum(-1).argmin(1)
        for i in np.unique(near):
            mine = near == i
            centres[i] = np.average(points[mine], axis=0, weights=weight[mine])
    near = ((points[:, None] - centres[None]) ** 2).sum(-1).argmin(1)
    return (np.round(centres)[near] / 255)[back]


def stray(o, empty):
    """The share of a part's pinned area that lies outside the drawing."""
    high, wide = empty.shape
    mix = np.random.default_rng(0).dirichlet((1, 1, 1), 40)
    corners = triangles(o)[1]
    size = np.abs(np.cross(np.c_[corners[:, 1] - corners[:, 0], np.zeros(len(corners))], np.c_[corners[:, 2] - corners[:, 0], np.zeros(len(corners))])[:, 2])
    spots = np.einsum("sk,tkd->tsd", mix, corners)
    y, x = (spots[..., 1] * high).astype(int).clip(0, high - 1), (spots[..., 0] * wide).astype(int).clip(0, wide - 1)
    return float((empty[y, x].mean(1) * size).sum() / max(size.sum(), 1e-9))


def bake(out, art, touch=None, objects=None, size=SIZE, colours=96, ink=.42, holes=(), cut=()):
    wide, high = size
    picture = views["flat"](views["load"](art)).astype(float)
    empty = background(picture, holes)
    source = soften(picture, empty, ink)
    tall, broad = empty.shape
    total, count, wanted = np.zeros((high, wide, 3)), np.zeros((high, wide)), np.zeros((high, wide), bool)
    clear = np.zeros((high, wide), bool)
    for o in pinned(objects):
        blank, seen = np.zeros((high, wide)), np.zeros((high, wide))
        for atlas, art_uv in zip(*triangles(o)):
            p = atlas * (wide * FINE, high * FINE)
            low, top = np.floor(p.min(0)).astype(int), np.ceil(p.max(0)).astype(int) + 1
            low, top = low.clip(0), np.minimum(top, (wide * FINE, high * FINE))
            x, y = np.meshgrid(np.arange(low[0], top[0]) + .5, np.arange(low[1], top[1]) + .5)
            (ax, ay), (bx, by), (cx, cy) = p
            area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(area) < 1e-9 or not x.size:
                continue
            v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
            w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
            inside = (v >= -1e-6) & (w >= -1e-6) & (v + w <= 1 + 1e-6)
            v, w = v[inside], w[inside]
            spot = art_uv[0] * (1 - v - w)[:, None] + art_uv[1] * v[:, None] + art_uv[2] * w[:, None]
            row, col = (y[inside] // FINE).astype(int), (x[inside] // FINE).astype(int)
            sy, sx = (spot[:, 1] * tall).astype(int).clip(0, tall - 1), (spot[:, 0] * broad).astype(int).clip(0, broad - 1)
            wanted[row, col] = True
            good = ~empty[sy, sx]
            np.add.at(total, (row[good], col[good]), source[sy[good], sx[good]])
            np.add.at(count, (row[good], col[good]), 1)
            np.add.at(seen, (row, col), 1)
            np.add.at(blank, (row[~good], col[~good]), 1)
        if o.name in cut:
            clear |= blank > seen / 2
            continue
        share = stray(o, empty)
        if share > .08:
            print(f"{o.name}: {share:.0%} of its pins lie outside the drawing. Look at the pins picture")
    if not count.any():
        raise ValueError("The pins touch no part of the drawing")
    painted, texels = count > 0, total / np.maximum(count, 1)[..., None]
    if touch and Path(touch).is_file():
        over = views["load"](touch)
        if over.shape[:2] != (high, wide):
            raise ValueError(f"The touch picture must be {wide} x {high}")
        opaque = over[..., 3] > .5
        clear &= ~opaque
        texels[opaque], painted = over[opaque][:, :3], painted | opaque
    texels[painted] = palette(texels[painted], colours)
    margin = 0
    while (~painted & wanted).any() or margin < 2:  # background pins and tile edges take the nearest colour
        grown = painted.copy()
        for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            take = ~grown & np.roll(painted, step, axis)
            texels[take] = np.roll(texels, step, axis)[take]
            grown |= take
        painted, margin = grown, margin + 1
    texels[~painted] = 0
    views["save"](out, np.dstack([texels, ~clear]))
    for image in bpy.data.images:
        if image.source == "FILE" and Path(bpy.path.abspath(image.filepath)).resolve() == Path(out).resolve():
            image.reload()
    print(len({tuple(c) for c in np.round(texels[painted] * 255).astype(int)}), "colours")


def material(name, atlas, objects=None, both_sides=False):
    """One matte, unfiltered material for the atlas, on every pinned mesh. Give cut-out sheets their own, with both_sides=True."""
    paint = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    paint.use_nodes = True
    nodes = paint.node_tree.nodes
    image = next((n for n in nodes if n.type == "TEX_IMAGE"), None) or nodes.new("ShaderNodeTexImage")
    image.image, image.interpolation = bpy.data.images.load(str(Path(atlas).resolve()), check_existing=True), "Closest"
    surface = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    surface.inputs["Roughness"].default_value, surface.inputs["Metallic"].default_value = 1, 0
    paint.node_tree.links.new(image.outputs["Color"], surface.inputs["Base Color"])
    if both_sides:  # the exporter turns a rounded alpha into a cut-out
        solid = next((n for n in nodes if n.type == "MATH"), None) or nodes.new("ShaderNodeMath")
        solid.operation = "ROUND"
        paint.node_tree.links.new(image.outputs["Alpha"], solid.inputs[0])
        paint.node_tree.links.new(solid.outputs[0], surface.inputs["Alpha"])
    paint.use_backface_culling = not both_sides
    nodes.active = image
    for o in pinned(objects):
        o.data.materials.clear()
        o.data.materials.append(paint)
    return paint


def pins(out, art, objects=None, holes=()):
    picture = views["flat"](views["load"](art)).astype(float)
    empty = background(picture, holes)
    high, wide = empty.shape
    shown = np.where(empty[..., None], picture * .8, picture * .55 + .45)
    colours = [(.9, .1, .1), (0, .45, .9), (0, .6, .2), (.8, .3, .9), (.95, .5, 0), (0, .6, .65)]
    for i, o in enumerate(pinned(objects)):
        for corners in triangles(o)[1]:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                steps = int(np.abs((corners[b] - corners[a]) * (wide, high)).max()) + 2
                line = np.linspace(corners[a], corners[b], steps) * (wide, high)
                x, y = line[:, 0].astype(int).clip(1, wide - 1), line[:, 1].astype(int).clip(1, high - 1)
                for dx, dy in ((0, 0), (1, 0), (0, 1)):
                    shown[y - dy, x - dx] = colours[i % len(colours)]
        share = stray(o, empty)
        print(f"{o.name}: {colours[i % len(colours)]}" + (f", {share:.0%} outside the drawing" if share > .02 else ""))
    views["save"](out, shown.astype(np.float32))


def export(out):
    """The GLB, with only the map the game needs. The open file is unchanged."""
    kept = {}
    for o in pinned():
        if o.data.users > 1 and o.data.name in kept:
            continue
        uv = np.empty(len(o.data.loops) * 2, np.float32)
        o.data.uv_layers["Art"].data.foreach_get("uv", uv)
        kept[o.data.name] = uv
    try:
        for name in kept:
            bpy.data.meshes[name].uv_layers.remove(bpy.data.meshes[name].uv_layers["Art"])
        bpy.ops.export_scene.gltf(filepath=str(Path(out).resolve()), export_format="GLB", export_yup=True, export_cameras=False,
                                  export_lights=False, export_apply=False, export_animations=True, export_force_sampling=True,
                                  export_vertex_color="NONE", use_renderable=True)
    finally:
        for name, uv in kept.items():
            layers = bpy.data.meshes[name].uv_layers
            layers.new(name="Art", do_init=False).data.foreach_set("uv", uv)
            layers.active = layers["Atlas"]
