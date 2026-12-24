"""Lay out the UVs and paint Orphanode's two 128 x 128 atlases.

Runs inside Blender on the open Orphanode.blend:
  exec(compile(open(r"PACKAGE/blender/paint.py").read(), "paint", "exec"))
Body.png holds fur, face, muzzle and claws. Gear.png holds the cloth, the clasp and the scythe.
The face and the muzzle are unrolled and painted texel by texel in the grids below. Every other face takes a patch of a small tile.
The colours are the greys of the official illustration."""
import bpy
import numpy as np
from pathlib import Path
from mathutils import Vector

HERE = Path(bpy.data.filepath).parent
SIZE, D = 128, 88                                   # atlas size, texels per unit
C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in dict(
    fur="929292", light="b6b6b6", fold="585858", bone="f6f4f0", line="6e6c6a", ink="0c0c0c", dark="0e0e0e", nose="161616", gloss="b8b8b8",
    iris="b4b4b4", irisdark="6c6c6c", lid="2e2e2e", white="ffffff", sclera="dcdcdc", tooth="ffffff", gum="262626", cloth="4c4c4c", under="363636", inside="0e0e0e",
    bolt="ffffff", steel="dedede", glint="ffffff", bevel="8a8a8a", pole="383838", iron="7e7e7e", metal="d2d0d0", metaldark="565656", metalmid="969696").items()}
KEY = dict(K="ink", I="iris", D="irisdark", P="ink", W="white", w="sclera", T="tooth", G="gum", F="fold", S="lid")

# The character's left eye, seen from the front, inner corner on the left. EYE_AT is its first column and row in the face chart.
EYE_AT = 53, 13
EYE = """
...................KKKK
.................KKKKKK
...............KKKKKKKK
.............KKKKKKKKKK
...........KKKKKKKKKSSK
.........KKKKKKDDIISSKK
.......KKKKKDDPPDIIIDK.
.....KKKKSKWWWPPPDIIDK.
...KKKKSSSKWWWPPPDIIDK.
.KKKKSSSSKIWWWPPPDIIDK.
KKKSS..SSKwIDPPPDIIIK..
KS......SKwIIDDDIIIDK..
.........SKwIIIIIIDK...
..........SKwIIIIDK....
...........SKKKKKK.....
"""
FOLD_AT = 51, 18
FOLD = """
.F
F.
F.
F.
.F
"""
# The snarl on the character's left cheek, on the unrolled muzzle
SNARL_AT = 54, 7
SNARL = """
...............KKK......
.............KKKTKK.....
...........KKKGTTTKK....
..........KKGGGTTTGKK...
........KKKTGGTTTTTGKK..
......KKKGTTGGTTTTTGGK..
....KKKGGGTTGTTTTTTTGKK.
...KKKKKKKKKKKKKKKKKKKK.
..KK....................
.KK.....................
KK......................
"""
# The bolt, on the hood's front chart and running on down the brow
BOLT = [(36, 3), (32.2, 26.5), (39, 25), (31.6, 50), (28.4, 50), (30, 37), (21.5, 38.5), (27, 20)]
BOLT_TIP = [(50.5, 5), (56, 5), (46.5, 27)]


# Expressions: the eye, and the mouth on the left cheek. Only the body atlas changes.
BLINK = """
.......................
.......................
.......................
.......................
...................KKKK
.................KKKKKK
...............KKKKKLLK
.............KKKKKLLLLK
...........KKKKKLLLLLK.
.........KKKKKLLLLLLLK.
KK.....KKKKKKKLLLLLLKK.
SKKKKKKKKKKKKKKKKKKKK..
....SS.....KKKKKKKK....
.......................
.......................
"""
ANGRY = """
...................KKKK
.................KKKKKK
...............KKKKKKKK
.............KKKKKKKKKK
...........KKKKKKKKKKKK
.........KKKKKKKKKKKKKK
.......KKKKKKKKKKKKKSKK
.....KKKKKKKKKKDDIISSK.
...KKKKKKKKWWPPPDDIISK.
.KKKKKKKSwwWWPPPDDIIIK.
KKKKSSSKwwwIDPPPDIIIK..
KSS....SKwwIIDDDIIIDK..
.........SKwIIIIIIDK...
..........SKKKKKKKK....
.......................
"""
HURT = """
.......................
.......................
...................KK..
................KKKKKK.
.............KKKKKKKS..
..........KKKKKKSS.....
.......KKKKKKSS........
....KKKKKKSS...........
...KKKKSS..............
....KKKKKKKKSS.........
.......KKKKKKKKKKSS....
............KKKKKKKKK..
.................KKKKK.
.......................
.......................
"""
ROAR = """
.............KKKKKKKK...
...........KKKTTKTTKKK..
.........KKKGGTGGGTTGKK.
.......KKKTGGGGGGGGTGGK.
.....KKKTTGGGGGGGGGGGGK.
....KKTGGGGGGGGTTGGGGKK.
...KKGGGGTTGGGTTTTGGKK..
...KKKGGTTTTGTTTTTTKK...
..KK.KKKKKKKKKKKKKKK....
.KK.....................
KK......................
"""
GRIT = """
........................
........................
............KKKKKKKK....
.........KKKKTTKTTKKKK..
.......KKKTKTTTKTTKTTKK.
......KKTTKTTTKTTTKTTTK.
.....KKKKKKKKKKKKKKKKKK.
......KKTTKTTTKTTTKTTK..
.......KKKKKKKKKKKKKK...
........................
........................
"""
FACES = {"": (EYE, SNARL), "Blink": (BLINK, SNARL), "Angry": (ANGRY, ROAR), "Hurt": (HURT, GRIT)}


def grid(text):
    return [list(r) for r in text.strip("\n").split("\n")]


rng = np.random.default_rng(7)


def cloth_noise(h, w, soft=.045, fine=.02):
    """Blocky tone changes, as in a small hand-made texture."""
    blocks = np.kron(rng.uniform(-1, 1, (h // 3 + 1, w // 4 + 1)), np.ones((3, 4)))[:h, :w]
    return 1 + soft * blocks + fine * rng.uniform(-1, 1, (h, w))


def fill(img, box, colour, soft=.045, fine=.02):
    x, y, w, h = box
    img[y:y + h, x:x + w] = np.array(C[colour]) * cloth_noise(h, w, soft, fine)[..., None]


def dot(img, col, row, colour):
    img[row, col] = C[colour]


# ---- where things lie, in texels: x, y, width, height
FACE, MUZZLE = (0, 0, 99, 49), (0, 49, 97, 25)
BT = dict(fur=(0, 74, 44, 54), light=(44, 74, 30, 30), bone=(74, 74, 30, 30), ear=(99, 0, 24, 24), nose=(99, 24, 16, 14), sole=(44, 104, 30, 24), jaw=(74, 104, 30, 24))
FRONT = (0, 0, 57, 50)
GT = dict(cloth=(57, 0, 50, 50), under=(0, 50, 50, 50), inside=(107, 0, 21, 50), steel=(50, 50, 44, 14), bevel=(50, 64, 44, 14), pole=(94, 50, 16, 50), iron=(110, 50, 18, 34), metal=(50, 78, 21, 8), rivet=(71, 78, 8, 8))


def face_uv(p):
    side = 1 if p.x > 0 else -1
    u = p.x if p.y < -.19 or abs(p.x) < 1e-5 else side * .55
    return FACE[0] + 49.5 + u * D, FACE[1] + .5 + (1.70 - p.z) * D


def muzzle_uv(p):
    side = 0 if abs(p.x) < 1e-5 else 1 if p.x > 0 else -1
    return MUZZLE[0] + 48.5 + (p.x + side * (p.y + .505) * .95) * D, MUZZLE[1] + .5 + (1.415 - p.z) * D


def nose_uv(p):
    return BT["nose"][0] + 8 + p.x * D, BT["nose"][1] + 1 + (1.40 - p.z) * D + (p.y + .535) * -20


def front_uv(p):
    return FRONT[0] + 28.5 + p.x * 100, FRONT[1] + 44 - ((p.y + .45) * .785 + (p.z - 1.58) * .62) * 100


def patch(me, f, box, seed, density=D):
    """Square texels on the plane of the face, anywhere in the tile."""
    n = f.normal
    up = Vector((0, 0, 1)) if abs(n.z) < .9 else Vector((0, 1, 0))
    right = up.cross(n).normalized()
    up = n.cross(right)
    q = np.array([[me.vertices[i].co @ right, -(me.vertices[i].co @ up)] for i in f.vertices]) * density
    q -= q.min(0)
    room = np.array([box[2] - 1, box[3] - 1], float)
    q *= min(1, *(room / np.maximum(q.max(0), 1e-6)))
    free = room - q.max(0)
    r = np.random.default_rng(seed)
    return q + np.array(box[:2]) + .5 + r.uniform(0, 1, 2) * free


def part_of(o, f):
    names = {g.index: g.name for g in o.vertex_groups}
    sets = [{names[g.group] for g in o.data.vertices[i].groups if names[g.group].startswith("Part ")} for i in f.vertices]
    return sorted(set.intersection(*sets))[0][5:].split(".")[0]


def choose(o, f, part):
    """Atlas, and either an unrolling function or the name of a tile."""
    me = o.data
    P = [me.vertices[i].co for i in f.vertices]
    c = f.center
    n = f.normal
    if o.name == "Body":
        if part == "Head" and n.y < -.1 and all(p.y < .05 for p in P):
            return "Body", face_uv
        if part == "Muzzle" and n.y < .5:
            return "Body", muzzle_uv if abs(n.z) < .85 else "bone" if n.z > 0 else "jaw"
        if part == "Nose":
            return "Body", nose_uv
        if part == "Ear" and n.y < -.5:
            return "Body", "ear" if len(P) > 4 else "light"
        if part == "Torso" and n.y < -.7:
            return "Body", "light"
        if part == "Foot" and n.z < -.8:
            return "Body", "sole"
    if part in ("Claws", "FootClaws"):
        return "Body", "bone"
    if o.name in ("Body", "Hand.L", "Hand.R"):
        return "Body", "fur"
    if o.name == "Hood":
        if all(p.y < -.05 and p.z > 1.5 for p in P) and abs(c.x) < .3 and not (n.z < -.7):
            return "Gear", front_uv
        inner = f.index in inner_faces(o)
        return "Gear", "inside" if inner else "cloth"
    if o.name == "Collar":
        return "Gear", "under" if n.z < -.2 else "cloth"
    if o.name == "Cape":
        return "Gear", "cloth" if n.y > .2 else "under"
    if o.name == "Clasp":
        return "Gear", "metal"
    return "Gear", dict(Pole="pole", Ferrule="iron", Rivets="rivet", Blade="blade")[part]


def inner_faces(o):
    """The lining: faces that touch the deep centre point, on both halves."""
    me = o.data
    deep = [v.index for v in me.vertices if abs(v.co.x) < 1e-4 and abs(v.co.y - .30) < .01 and abs(v.co.z - 1.42) < .01]
    return {f.index for f in me.polygons if any(i in deep for i in f.vertices)}


def unwrap(o):
    me = o.data
    layer = me.uv_layers.get("UV") or me.uv_layers.new(name="UV")
    me.materials.clear()
    for name in ("Body", "Gear"):
        me.materials.append(material(name))
    for f in me.polygons:
        part = part_of(o, f)
        atlas, how = choose(o, f, part)
        tiles = BT if atlas == "Body" else GT
        if callable(how):
            uv = [how(me.vertices[i].co) for i in f.vertices]
        elif how == "blade":                         # along the blade, light above the ridge and dark below it
            y = [me.vertices[i].co.y for i in f.vertices]
            ridge = [abs(me.vertices[i].co.x) > .001 for i in f.vertices]
            upper = np.mean([me.vertices[i].co.z for i, r in zip(f.vertices, ridge) if not r] or [0]) > np.mean([me.vertices[i].co.z for i, r in zip(f.vertices, ridge) if r])
            box = tiles["steel" if upper else "bevel"]
            uv = [(box[0] + 1 + max(0, min(1, v / 1.25)) * (box[2] - 2), box[1] + (box[3] - .7 if r == upper else .7)) for v, r in zip(y, ridge)]
        elif how == "metal":                         # each ring is light in front and dark inside its hole
            box = tiles[how]
            shade = f.index % 3 * 7 if f.index < 21 or f.index % 3 else 14      # the ring behind is a tone darker
            uv = [(box[0] + shade + (1, 6, 6, 1)[k], box[1] + (1, 1, 7, 7)[k]) for k in range(len(f.vertices))]
        else:
            uv = patch(me, f, tiles[how], f.index)
        f.material_index = 0 if atlas == "Body" else 1
        for k, i in enumerate(f.loop_indices):
            layer.data[i].uv = (uv[k][0] / SIZE, 1 - uv[k][1] / SIZE)


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_backface_culling = True
    if not m.node_tree or "Atlas" not in m.node_tree.nodes:
        m.use_nodes = True
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.name, t.interpolation = "Atlas", "Closest"
        s = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
        s.inputs["Roughness"].default_value = 1
        s.inputs["Specular IOR Level"].default_value = 0
        m.node_tree.links.new(t.outputs["Color"], s.inputs["Base Color"])
    m.node_tree.nodes.active = m.node_tree.nodes["Atlas"]
    return m


def inside(p, poly):
    x, y = p[..., 0], p[..., 1]
    hit = np.zeros(x.shape, bool)
    q = np.array(poly, float)
    for (ax, ay), (bx, by) in zip(q, np.roll(q, 1, 0)):
        if ay != by:
            hit ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return hit


def texels(box):
    return np.stack(np.meshgrid(np.arange(box[2]) + .5, np.arange(box[3]) + .5), -1)


def stamp(img, col, row, rows, mirror=False):
    for r, line in enumerate(rows):
        for c, k in enumerate(line):
            if k in KEY:
                dot(img, col - c if mirror else col + c, row + r, KEY[k])


def paint_body(eye, mouth):
    global rng
    rng = np.random.default_rng(7)                   # the same fur under every expression
    img = np.zeros((SIZE, SIZE, 3))
    for name, colour in dict(fur="fur", light="light", bone="bone", ear="dark", nose="nose", sole="fold", jaw="bone").items():
        fill(img, BT[name], colour, *((.045, .02) if name != "nose" else (0, 0)))
    x, y, w, h = BT["nose"]
    img[y + 3:y + 5, x + 4:x + 7] = C["gloss"]
    fill(img, FACE, "fur")
    fill(img, MUZZLE, "bone", .03, .015)
    col, row = EYE_AT
    stamp(img, col, row, grid(eye))
    stamp(img, 98 - col, row, grid(eye), True)
    c, r = FOLD_AT
    stamp(img, c, r, grid(FOLD))
    stamp(img, 98 - c, r, grid(FOLD), True)
    img[:FACE[3], :FACE[2]][inside(texels(FACE), BOLT_TIP)] = C["bolt"]
    mx, my = MUZZLE[:2]
    stamp(img, mx + SNARL_AT[0], my + SNARL_AT[1], grid(mouth))
    for r in range(8, 15):                           # the line under the nose
        dot(img, mx + 48, my + r, "line")
    return img


def paint_gear():
    img = np.zeros((SIZE, SIZE, 3))
    for name, colour in dict(cloth="cloth", under="under", inside="inside", steel="steel", bevel="bevel", pole="pole", iron="iron").items():
        fill(img, GT[name], colour)
    fill(img, FRONT, "cloth")
    x, y, w, h = GT["steel"]
    img[y:y + 3, x:x + w] = np.array(C["glint"]) * cloth_noise(3, w)[..., None]
    x, y, w, h = GT["metal"]
    for k, colour in enumerate(("metal", "metaldark", "metalmid")):
        fill(img, (x + k * 7, y, 7, h), colour)
    x, y, w, h = GT["rivet"]
    img[y:y + h, x:x + w] = C["metal"]
    img[:FRONT[3], :FRONT[2]][inside(texels(FRONT), BOLT)] = C["bolt"]
    return img


def save(img, name):
    path = HERE / "textures" / f"{name}.png"
    path.parent.mkdir(exist_ok=True)
    image = bpy.data.images.get(name + ".png") or bpy.data.images.new(name + ".png", SIZE, SIZE)
    out = np.ones((SIZE, SIZE, 4), np.float32)
    out[..., :3] = np.clip(img / 255, 0, 1)
    if image.source != "GENERATED":
        image.source = "GENERATED"
    image.pixels.foreach_set(out[::-1].ravel())
    image.filepath_raw, image.file_format = str(path), "PNG"
    image.save()
    image.source = "FILE"
    image.filepath = f"//textures/{name}.png"
    image.reload()
    return image


def expressions(images):
    """The rig property "expression", 0 to 3, picks the face."""
    rig = bpy.data.objects["Rig"]
    if "expression" not in rig:
        rig["expression"] = 0
        rig.id_properties_ui("expression").update(min=0, max=3, description="Base, Blink, Angry, Hurt")
    tree = bpy.data.materials["Body"].node_tree
    atlas = tree.nodes["Atlas"]
    atlas.image = images[""]
    last = atlas.outputs["Color"]
    target = next(x for x in tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    for i, face in enumerate(list(images)[1:], 1):
        picture, mix = tree.nodes.get(face), tree.nodes.get("Use " + face)
        if not mix:
            picture, mix = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeMix")
            picture.name, mix.name, picture.interpolation, mix.data_type = face, "Use " + face, "Closest", "RGBA"
            driver = mix.inputs["Factor"].driver_add("default_value").driver
            driver.type = "SCRIPTED"
            variable = driver.variables.new()
            variable.name = "face"
            variable.targets[0].id, variable.targets[0].data_path = rig, '["expression"]'
            driver.expression = f"face == {i}"
        picture.image = images[face]
        a, b = [s for s in mix.inputs if s.type == "RGBA"][:2]
        tree.links.new(last, a)
        tree.links.new(picture.outputs["Color"], b)
        last = next(s for s in mix.outputs if s.type == "RGBA")
    tree.links.new(last, target)
    tree.nodes.active = atlas


PAINTED = ("Body", "Hand.L", "Hand.R", "Hood", "Collar", "Cape", "Clasp", "Scythe")


def run():
    for n in PAINTED:
        o = bpy.data.objects[n]
        if "Mirror" in o.modifiers:                  # the snarl and the bolt are not symmetrical
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                bpy.ops.object.modifier_apply(modifier="Mirror")
        for f in o.data.polygons:
            f.use_smooth = False
        unwrap(o)
    body = {face: save(paint_body(*look), "Body" + face) for face, look in FACES.items()}
    expressions(body)
    bpy.data.materials["Gear"].node_tree.nodes["Atlas"].image = save(paint_gear(), "Gear")


run()
