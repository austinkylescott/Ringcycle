"""Turns the mitts of both cubs into flat boxes with solid claws rooted in the finger ends. Ran once on the .blend of Cubbyte 12, before pose.py. The atlas stays the same. Hands and thumbs keep their corners and UVs, the claws are new.

  blender -b Cubbyte.blend --python-exit-code 1 -P hands.py -- save

Sizes are shares of the width of the old mitt. Places are (across, down, out): across from the thumb side to the far side, down from the wrist to the fingers, out of the back of the hand.
"""
import sys

import bmesh
import bpy
from mathutils import Vector

KNUCKLES, FINGERS = (.38, .20, .23), (.40, .68, .17)  # half width, distance from the wrist, half thickness
WRIST = .88  # the box has corners, so the cuff must stay inside the forearm
SPREAD, CLAW, ABOVE, BELOW = .275, .125, .10, .14  # between claws, half width, height above and depth below the back of the hand
BASE, BEND, TIP, DROP = -.17, -.01, .25, -.07  # along a claw, from the finger edge, and how far the tip hangs
THUMB_ROOT, THUMB_END = (-.32, .22, .0), (-.55, .46, .0)


def corners(body, part):
    index = body.vertex_groups[f"Part {body.name[:-4]}{part}"].index
    return [v for v in body.data.vertices if any(g.group == index for g in v.groups)]


def middle(points):
    return sum((v.co for v in points), Vector()) / len(points)


def put(points, places):
    for v, place in zip(points, places, strict=True):
        v.co = place


def spike(at, half, above, below, base, bend, tip, drop):
    """Left, top and right of the root, then a full ring of four with the underside last, then the tip. The root lies in the finger, so it needs no underside."""
    return [at(-half * .8, base, -.01), at(0, base, above * .4), at(half * .8, base, -.01),
            at(-half, bend, 0), at(0, bend, above), at(half, bend, 0), at(0, bend, -below), at(0, tip, drop)]


SIDES = (3, 4, 1, 0), (4, 5, 2, 1), (3, 7, 4), (4, 7, 5), (5, 7, 6), (6, 7, 3)
LEFT, RIDGE, RIGHT = 242.5, 249.8, 253.5  # columns of the claw tiles, lit side then shaded side
COLUMNS = (LEFT, RIDGE, RIDGE, LEFT), (RIDGE, RIGHT, RIGHT, RIDGE), (LEFT, RIDGE, RIDGE), (RIDGE, RIGHT, RIGHT), (RIDGE, RIGHT, RIGHT), (RIGHT, RIDGE, RIDGE)


def replace(body, part, places, rows):
    """New claw in place of the old one, with the same bone, material and paint tile. `rows` are the tile's rows at the root, the ring and the tip."""
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    mesh.verts.ensure_lookup_table()
    weights, uv = mesh.verts.layers.deform.verify(), mesh.loops.layers.uv.active
    index = body.vertex_groups[f"Part {body.name[:-4]}{part}"].index
    old = [v for v in mesh.verts if index in v[weights]]
    groups, face = dict(old[0][weights].items()), old[0].link_faces[0]
    material, smooth = face.material_index, face.smooth
    new = [mesh.verts.new(p) for p in places]
    for v in new:
        for group, weight in groups.items():
            v[weights][group] = weight
    centre = sum(places, Vector()) / len(places)
    for corner, column in zip(SIDES, COLUMNS, strict=True):
        side = mesh.faces.new([new[i] for i in corner])
        side.material_index, side.smooth = material, smooth
        for loop, i, x in zip(side.loops, corner, column, strict=True):
            loop[uv].uv = x / 256, rows[(i > 2) + (i > 6)] / 128
        side.normal_update()
        if side.normal.dot(side.calc_center_median() - centre) < 0:
            side.normal_flip()
    bmesh.ops.delete(mesh, geom=old, context="VERTS")
    mesh.to_mesh(body.data)
    mesh.free()


for name in ("Older", "Younger"):
    rig, body = bpy.data.objects[name], bpy.data.objects[name + "Body"]
    if body.get("flat hands"):
        raise ValueError("The hands are already flat")
    ends, spikes = {}, {}
    for side in (".L", ".R"):
        hand, thumb = corners(body, "Hand" + side), corners(body, "Thumb" + side)
        wrist = middle(hand[:6])  # three rings of six from the wrist, then the tip
        down = (middle(hand[12:18]) - wrist).normalized()
        wide = hand[9].co - hand[6].co  # corners 0 to 3 are the painted back of the hand, 4 and 5 the palm
        across = (wide - down * wide.dot(down)).normalized()
        size = wide.length
        out = across.cross(down)
        if out.dot(hand[7].co + hand[8].co - hand[10].co - hand[11].co) < 0:
            out = -out
        at = lambda a, d, o: wrist + (across * a + down * d + out * o) * size
        for ring, (w, d, t) in ((hand[6:12], KNUCKLES), (hand[12:18], FINGERS)):
            put(ring, [at(-w, d, t), at(-w / 3, d, t * 1.08), at(w / 3, d, t * 1.08), at(w, d, t), at(w, d, -t), at(-w, d, -t)])
        put(hand[:6], [wrist + (v.co - wrist) * WRIST for v in hand[:6]])
        edge, top = FINGERS[1], FINGERS[2]
        hand[18].co = at(0, edge + .02, 0)
        slope = (KNUCKLES[2] - top) / (edge - KNUCKLES[1])
        on = lambda a, d, o: at(a, edge + d, top + o - min(d, 0) * slope)  # on the back of the hand, near the finger edge
        for i in range(3):
            finger = lambda a, d, o, x=(i - 1) * SPREAD: on(a + x, d, o)
            spikes[f"Claw{i}{side}"] = spike(finger, CLAW, ABOVE, BELOW, BASE, BEND, TIP, DROP), (103.5, 96, 88.5)
        root, end = Vector(THUMB_ROOT), Vector(THUMB_END)
        along = (end - root).normalized()
        beside = Vector((along.y, -along.x, 0))
        t = lambda a, d, o: at(*(end + beside * a + along * d + Vector((0, 0, o))))
        length = (end - root).length
        box = lambda d, w, h: [t(-w, d, h), t(w, d, h), t(w, d, -h), t(-w, d, -h)]
        put(thumb, box(-length, .11, .11) + box(0, .10, .09) + [t(0, .02, 0)])
        spikes["ClawThumb" + side] = spike(lambda a, d, o: t(a, d, o + .09), .085, .07, .12, -.13, -.01, .22, -.06), (87.5, 80, 72.5)
        ends[side] = {"Fingers": (at(0, KNUCKLES[1], 0), at(0, edge, 0)), "Claws": (at(0, edge, 0), at(0, edge + TIP, 0)), "Thumb": (at(*root), t(0, .22, 0))}
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for side, bones in ends.items():
        for bone, (head, tail) in bones.items():
            bone = rig.data.edit_bones[bone + side]
            bone.head, bone.tail = head, tail
    bpy.ops.object.mode_set(mode="OBJECT")
    for part, (places, rows) in spikes.items():
        replace(body, part, places, rows)
    body.data.update()
    body["flat hands"] = True
if "save" in sys.argv:
    bpy.ops.wm.save_mainfile()
