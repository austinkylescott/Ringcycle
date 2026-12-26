"""Build the head from corners read off the approved head sheet. Ran in the live window, the .blend is the source afterwards.

Corners are (across, down, deep): across in sheet pixels from the middle, down on the front view, deep on the side view.
"""
import bpy, bmesh
from mathutils import Vector

K, TOP, MID = .001375, 1.717, 1060


def P(c):
    return Vector((c[0] * K, (c[2] - MID) * K, TOP - (c[1] - 81) * K))


def zone(face):
    """1 black lining, 2 rim of the hood, 3 hollow of the ear, 0 the rest."""
    f = {n.lstrip("-") for n in face}
    return 3 if "c" in f and len(f) == 3 else 1 if f & set("g1 g2 g3 h0 h1 h2".split()) else 2 if f & set("i3 i3c e0 e1 e2".split()) or f == {"a1", "i1", "i2", "a2"} else 0


def solid(corners, faces, mirror=True):
    """Corners by name on the character's left. A name ending in 0 lies on the middle line. '-a' is the mirrored a."""
    used = {n for f in faces for n in f}
    pos = {}
    for n in used:
        base = n.lstrip("-")
        c = corners[base]
        pos[n] = P((-c[0], c[1], c[2]) if n.startswith("-") else c)
    faces = [tuple(f) for f in faces]
    if mirror:
        flip = lambda n: n if corners[n.lstrip("-")][0] == 0 else (n[1:] if n.startswith("-") else "-" + n)
        seen = {frozenset(f) for f in faces}
        for f in list(faces):
            g = tuple(flip(n) for n in reversed(f))
            if frozenset(g) not in seen:
                seen.add(frozenset(g)); faces.append(g)
                for n in g:
                    if n not in pos:
                        c = corners[n.lstrip("-")]; pos[n] = P((-c[0], c[1], c[2]) if n.startswith("-") else c)
    names = list(pos)
    return [pos[n] for n in names], [[names.index(n) for n in f] for f in faces], [zone(f) for f in faces]


HOOD = dict(
    p0=(0, 81, 1109), p1=(0, 114, 1021), p0c=(0, 186, 927), p3c=(0, 330, 842), p2=(84, 202, 980), p3=(92, 307, 910), v1=(66, 131, 1240),
    a1=(194, 289, 988), a2=(306, 440, 1125), q1=(156, 205, 1012), q2=(226, 264, 1172), t1=(134, 149, 1165),
    k1=(118, 222, 1355), k2=(143, 436, 1411), s2=(306, 436, 1275), r2=(232, 268, 1262),
    l2=(125, 545, 1316), ls=(212, 553, 1195), b1=(84, 594, 1242), d3=(84, 612, 1120),
    d2=(204, 555, 1046), d1=(81, 616, 1012), d0=(0, 632, 1034),
    # inner edge of the rim, then the lining behind it
    i3c=(0, 342, 852), i3=(92, 316, 920), i1=(182, 300, 1000), i2=(287, 440, 1126), e2=(188, 543, 1052), e1=(72, 598, 1010), e0=(0, 612, 1040),
    g3c=(0, 372, 892), g3=(92, 340, 970), g1=(170, 306, 1090), g2=(200, 440, 1190), h2=(150, 530, 1130), h1=(62, 575, 1100), h0=(0, 585, 1100))
HOOD_FACES = [
    "p0 p1 q1 t1", "p1 p2 q1", "p1 p0c p2", "p0c p3c p3 p2", "p3c i3c i3 p3", "i3c g3c g3 i3", "p2 p3 a1 q1", "q1 a1 q2", "t1 q1 q2", "a1 a2 q2", "a2 s2 r2 q2",
    "t1 q2 r2 k1", "p0 t1 v1", "p0 v1 -v1", "t1 k1 v1", "v1 k1 -k1 -v1", "k1 k2 -k2 -k1", "r2 s2 k2 k1",
    "k2 l2 -l2 -k2", "s2 ls l2 k2", "a2 d2 ls s2", "l2 b1 -b1 -l2", "ls b1 l2", "ls d3 b1", "d2 d1 d3 ls", "d1 d0 -d1 -d3 d3", "d3 -d3 -b1 b1",
    "p3 i3 i1 a1", "a1 i1 i2 a2", "a2 i2 e2 d2", "d2 e2 e1 d1", "d1 e1 e0 d0",
    "i3 g3 g1 i1", "i1 g1 g2 i2", "i2 g2 h2 e2", "e2 h2 h1 e1", "e1 h1 h0 e0",
    "g3 g3c -g3 h0", "g3 h0 h1 h2 g2 g1"]
SKULL = dict(
    a=(45, 284, 912), b=(160, 284, 1040), c=(182, 286, 1070), d=(172, 290, 1175),
    e=(45, 356, 880), f=(171, 352, 1022), g=(187, 360, 1062),
    h=(45, 432, 904), i=(171, 438, 1031), j=(187, 440, 1062), k=(187, 440, 1175),
    l=(50, 515, 985), m=(163, 505, 1038), n=(187, 482, 1062),
    o=(52, 592, 980), u=(52, 618, 1016), q=(122, 566, 1040), r=(140, 556, 1066), s=(130, 550, 1175))
SKULL_FACES = ["a e -e -a", "e h -h -e", "h l -l -h", "l o -o -l", "a b f e", "e f i h", "h i m l", "l m q o",
               "b c g f", "f g j i", "i j n m", "m n r q", "c d k g", "g k j", "j k n", "n k s r",
               "a -a -b -c -d d c b", "d -d -k k", "k -k -s s", "o u -u -o", "o q u", "q r s u", "u s -s -u"]
MUZZLE = dict(
    m0=(46, 430, 899), m1=(130, 474, 986), m2=(146, 508, 1012), m3=(124, 553, 1008), m4=(74, 579, 976), m5=(0, 597, 962),
    n1=(38, 451, 836), f1=(66, 468, 893), f2=(62, 511, 910), f3=(46, 554, 902), f0=(0, 508, 822), f5=(0, 556, 846),
    r0=(30, 440, 940), r1=(110, 480, 1035), r3=(100, 545, 1060), r5=(0, 570, 1040))
MUZZLE_FACES = ["m0 n1 -n1 -m0", "m0 m1 f1 n1", "m1 m2 f2 f1", "m2 m3 f3 f2", "m3 m4 f3", "m4 m5 f5 f3",
                "n1 f1 f2 f0", "f2 f3 f5 f0", "n1 f0 -n1",
                "m0 r0 r1 m1", "m1 r1 r3 m2", "m2 r3 m3", "m3 r3 r5 m4", "m4 r5 m5", "m0 -m0 -r0 r0", "r0 -r0 -r1 -r3 r5 r3 r1"]
NOSE = dict(a=(30, 449, 838), b=(43, 465, 852), c0=(0, 506, 832), d=(27, 457, 797), e=(35, 467, 802), f0=(0, 496, 812))
NOSE_FACES = ["a d -d -a", "a b e d", "b c0 f0 e", "d e f0 -e -d", "a -a -b c0 b"]
EAR = dict(
    o1=(147, 121, 1117), o2=(209, 97, 1150), o3=(264, 139, 1197), o4=(275, 206, 1208), o5=(227, 266, 1176), o6=(125, 176, 1106),
    i1=(168, 151, 1130), i2=(208, 137, 1152), i3=(240, 159, 1179), i4=(247, 205, 1189), i5=(209, 250, 1164), i6=(151, 194, 1122),
    b1=(153, 116, 1160), b2=(210, 90, 1186), b3=(269, 133, 1236), b4=(282, 207, 1250), b5=(231, 270, 1222), b6=(131, 176, 1150),
    c=(197, 190, 1196), z=(203, 178, 1262))
EAR_FACES = [f for n in range(1, 7) for m in [n % 6 + 1] for f in
             (f"o{n} o{m} i{m} i{n}", f"i{n} i{m} c", f"o{n} b{n} b{m} o{m}", f"b{n} z b{m}")]
FLAP = dict(a=(-21, 319, 838), b=(10, 321, 837), t=(-31, 378, 832), c=(-16, 346, 880), d=(10, 346, 880), u=(-18, 362, 884))
FLAP_FACES = ["a b t", "c u d", "a c d b", "b d u t", "a t u c"]

PARTS = [("Hood", HOOD, HOOD_FACES, True, "Hood"), ("Bolt", FLAP, FLAP_FACES, False, "Hood"),
         ("Head", SKULL, SKULL_FACES, True, "Head"), ("Muzzle", MUZZLE, MUZZLE_FACES, True, "Head"),
         ("Nose", NOSE, NOSE_FACES, True, "Head"), ("Ear.L", EAR, EAR_FACES, False, "Head"), ("Ear.R", EAR, EAR_FACES, False, "Head")]


def settle(b, z, rounds=80, hold=.04):
    """Nudge corners until each quad is nearly flat, so a facet shades as one plane."""
    home = {v: v.co.copy() for v in b.verts}
    for _ in range(rounds):
        push = {v: [Vector(), 0] for v in b.verts}
        for f in b.faces:
            if len(f.verts) == 4 and f[z] != 1:
                v = f.verts
                n = (v[2].co - v[0].co).cross(v[3].co - v[1].co).normalized()
                lift = ((v[0].co + v[2].co) / 2 - (v[1].co + v[3].co) / 2).dot(n) / 2
                for i, w in enumerate(v):
                    push[w][0] += n * (-lift if i % 2 == 0 else lift); push[w][1] += 1
        for v, (p, n) in push.items():
            if n:
                v.co += p / n * .6 + (home[v] - v.co) * hold
    print("settled by up to", round(max((v.co - home[v]).length for v in b.verts) / K, 1), "sheet pixels")


def fold_out(b, z):
    """Split bent quads along the diagonal that bulges, so no plane caves in."""
    for f in [f for f in b.faces if len(f.verts) == 4 and f[z] != 1]:
        v, n = [x.co for x in f.verts], f.normal
        lift = ((v[0] + v[2]) / 2 - (v[1] + v[3]) / 2).dot(n)
        if abs(lift) > .008:
            pair = (f.verts[0], f.verts[2]) if lift > 0 else (f.verts[1], f.verts[3])
            bmesh.utils.face_split(f, *pair)


def build():
    rig = bpy.data.objects["Rig"]
    for owner in ("Hood", "Head"):
        verts, faces, part, zones = [], [], [], []
        for name, corners, fs, mirror, where in PARTS:
            if where != owner:
                continue
            v, f, z = solid(corners, [x.split() for x in fs], mirror)
            if name == "Ear.R":
                v = [Vector((-p.x, p.y, p.z)) for p in v]
            faces += [[i + len(verts) for i in g] for g in f]
            verts += v
            part += [name] * len(v)
            zones += [k if name in ("Hood", "Ear.L", "Ear.R") else 0 for k in z]
        mesh = bpy.data.meshes.new(owner)
        mesh.from_pydata(verts, [], faces)
        b = bmesh.new(); b.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        z = b.faces.layers.int.new("Zone")
        for f, k in zip(list(b.faces), zones):
            f[z] = k
        settle(b, z)
        fold_out(b, z)
        bad = [e for e in b.edges if len(e.link_faces) != 2]
        b.to_mesh(mesh); b.free()
        old = bpy.data.objects.get(owner)
        if old:
            data = old.data; old.data = mesh; old.vertex_groups.clear()
            if not data.users: bpy.data.meshes.remove(data)
        else:
            old = bpy.data.objects.new(owner, mesh); bpy.context.scene.collection.objects.link(old)
            old.parent = rig; old.modifiers.new("Armature", "ARMATURE").object = rig
        old.vertex_groups.new(name="Head").add(range(len(verts)), 1, "REPLACE")
        for name in dict.fromkeys(part):
            old.vertex_groups.new(name="Part " + name).add([i for i, p in enumerate(part) if p == name], 1, "REPLACE")
        print(owner, "tris", sum(len(p.vertices) - 2 for p in mesh.polygons), "open edges", len(bad))


def drop_old_head():
    """Take 01's head out of the Body mesh."""
    o = bpy.data.objects["Body"]
    groups = {g.index for g in o.vertex_groups if g.name in ("Part Head", "Part Muzzle", "Part Nose", "Part Ear.L", "Part Ear.R")}
    b = bmesh.new(); b.from_mesh(o.data)
    d = b.verts.layers.deform.active
    bmesh.ops.delete(b, geom=[v for v in b.verts if groups & set(v[d].keys())], context="VERTS")
    b.to_mesh(o.data); b.free()
