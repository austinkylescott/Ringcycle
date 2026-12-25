"""Orphanode's key poses, one every 12 frames. Runs inside Blender on the open Orphanode.blend.

Directions are in the world: the character faces -Y and its left is +X. Turns are in degrees, positive toward its left.
Rebuilds every key, so change a pose here and not only in the window.
"""
import bpy
from math import radians
from mathutils import Matrix, Vector as V

STEP = 12
rig, scene = bpy.data.objects["Rig"], bpy.context.scene
bones = rig.pose.bones

HANG = (0, .18, -.98)
# right=(upper arm, forearm, up the pole), left=(upper arm, forearm, hand, from the outer digit to the inner one)
CARRY = ((-.66, .1, -.74), (-.96, -.24, -.08), (.0, -.02, 1))
EASY = ((.68, .1, -.72), (.62, -.12, -.78), (.42, -.2, -.88), None)
WIDE = dict(L=((.62, -.5, -.6), (.12, .3, -.95), 0, 18), R=((-.62, -.5, -.6), (-.12, .3, -.95), 0, -18))
LOW = dict(L=((.78, -.5, -.36), (.05, .42, -.9), 0, 25), R=((-.78, -.5, -.36), (-.05, .42, -.9), 0, -25))
STAND = dict(L=(None, None, 0, 0), R=(None, None, 0, 0))
# legs=side: (thigh, shin, toes down, toes out)
POSES = dict(
    Rest=dict(),
    Concept=dict(turn=-18, chest=(11, -4), roll=-7, head=(9, -40), right=((-.66, .12, -.72), (-.5, -.86, .1), (-.47, -.02, .88)),
                 left=((.95, -.1, .0), (.93, -.28, .16), (.9, -.3, .3), (.1, -.25, .95)),
                 legs=dict(L=((.85, -.4, -.34), (.58, .1, -.81), 0, 22), R=((-.85, -.42, -.28), (-.4, .14, -.9), 0, -30)), cape=(.66, .3, -.68), fan=.28),
    Illustration=dict(turn=-18, chest=(18, -4), roll=-12, head=(10, -43), right=((-.76, .12, -.48), (-.5, -.86, .1), (-.47, -.1, .87)),
                      left=((.95, -.15, .02), (.95, -.28, .1), (.92, -.36, .12), (.1, -.25, .95)),
                      legs=dict(L=((.9, .02, -.4), (.8, .1, -.58), 0, 24), R=((-.9, -.42, -.06), (-.16, .16, -.97), 0, -28)), cape=(.66, .3, -.7), fan=.28),
    Left=dict(head=(0, 45)),
    Right=dict(head=(0, -45)),
    Up=dict(head=(-22, 0)),
    Down=dict(head=(16, 0)),
    Raise=dict(right=((-.85, -.15, .4), (-.75, -.55, .4), (-.25, -.05, 1)), left=((.85, -.15, .45), (.72, -.25, .65), (.6, -.3, .75), None), head=(-6, 0)),
    Reach=dict(right=((-.65, -.7, -.15), (-.35, -.93, .05), (-.5, 0, .85)), left=((.5, -.85, .0), (.2, -1, .1), (.15, -1, .15), (.9, .1, .3))),
    Flex=dict(right=((-.9, -.2, -.3), (-.55, -.8, .2), (-.45, -.1, .88)), left=((.9, -.2, -.3), (.5, -.75, .45), (.4, -.75, .5), (.6, .4, .7))),
    Stride=dict(chest=(4, 6), left=((.78, .45, -.5), (.72, .05, -.7), (.5, -.1, -.86), None),
                legs=dict(L=((.2, -.75, -.6), (.05, -.05, -1), 0, 5), R=((-.22, .3, -.9), (-.05, .62, -.75), 30, -5)), cape=(.05, .5, -.85)),
    Crouch=dict(chest=(18, 0), head=(-14, 0), right=((-.8, -.3, -.4), (-.7, -.7, .05), (-.4, .1, .9)), left=((.75, -.5, -.4), (.55, -.75, -.3), (.45, -.8, -.4), None), legs=LOW, cape=(0, .35, -.93)),
    Guard=dict(chest=(8, 0), head=(-6, 0), right=((-.75, -.5, -.4), (-.4, -.9, .1), (-.5, .1, .85)), left=((.7, -.6, -.3), (.35, -.85, .4), (.25, -.85, .5), (.7, .3, .6)), legs=WIDE),
    Overhead=dict(chest=(-5, 0), right=((-.8, -.3, .45), (-.7, -.5, .5), (-.35, .3, .9)), left=((.7, -.6, .1), (.5, -.8, .25), (.4, -.8, .4), None), head=(-4, 0), legs=WIDE),
)

VIA = (9, 45, ".R"), (19, 10, ".R"), (28, 45, ".R"), (15, 12, ".L"), (20, 14, ".L"), (125, -10, ".L")


def rest(name):
    return rig.data.bones[name].matrix_local.to_3x3()


def turn(name, delta):
    """Give a bone the world rotation `delta` away from its rest direction, keeping its joint."""
    m = (delta @ rest(name)).to_4x4()
    m.translation = bones[name].matrix.translation
    bones[name].matrix = m
    bpy.context.view_layer.update()


def frame_of(a, b):
    x = V(a).normalized()
    y = (V(b) - x * V(b).dot(x)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def along(name):
    return rest(name) @ V((0, 1, 0))


def swing(name, to):
    return along(name).rotation_difference(V(to)).to_matrix()


def spin(axis, degrees):
    return Matrix.Rotation(radians(degrees), 3, axis)


def lowest(names=("Body",)):
    deps, low = bpy.context.evaluated_depsgraph_get(), 9
    for name in names:
        e = bpy.data.objects[name].evaluated_get(deps)
        mesh = e.to_mesh()
        low = min(low, min((e.matrix_world @ v.co).z for v in mesh.vertices))
        e.to_mesh_clear()
    return low


POLE = along("Grip.R")                                  # up the pole
INNER = V((-.63 * .002622, -.78 * .00265, 0)).normalized()  # from the outer digit to the inner one


def strike(p):
    """Put the rig in one pose."""
    for pb in bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    whole, (lean, twist) = p.get("turn", 0), p.get("chest", (0, 0))
    pitch, yaw = p.get("head", (0, 0))
    turn("Pelvis", spin("Z", whole))
    turn("Spine", spin("Z", whole + twist / 2) @ spin("X", lean / 2))
    roll = spin("Y", p.get("roll", 0))
    turn("Chest", roll @ spin("Z", whole + twist) @ spin("X", lean))
    turn("Neck", roll @ spin("Z", whole + twist) @ spin("X", lean))
    turn("Head", spin("Z", yaw or whole + twist) @ spin("X", pitch))
    upper, fore, pole = p.get("right", CARRY)
    turn("UpperArm.R", swing("UpperArm.R", upper))
    # forearm and hand turn as one, so the wrist never twists
    fist = frame_of(fore, pole) @ frame_of(along("Hand.R"), POLE).transposed()
    turn("Forearm.R", fist @ along("Forearm.R").rotation_difference(along("Hand.R")).to_matrix())
    turn("Hand.R", fist)
    upper, fore, hand, inner = p.get("left", EASY)
    turn("UpperArm.L", swing("UpperArm.L", upper))
    for name, to in (("Forearm.L", fore), ("Hand.L", hand)):
        turn(name, frame_of(to, inner) @ frame_of(along(name), INNER).transposed() if inner else swing(name, to))
    for side, (thigh, shin, down, out) in p.get("legs", STAND).items():
        if thigh:
            turn("Thigh." + side, swing("Thigh." + side, thigh))
            turn("Shin." + side, swing("Shin." + side, shin))
        turn("Foot." + side, spin("Z", out) @ spin("X", down))
    x, y, z = p.get("cape", HANG)
    fan = p.get("fan", .14)
    for sfx, sway in (("", 0), (".L", fan), (".R", -fan)):
        for part in ("CapeTop", "CapeLow"):
            turn(part + sfx, swing(part + sfx, (x + sway, y, z)))
    bones["Root"].matrix = Matrix.Translation((0, 0, -lowest())) @ bones["Root"].matrix
    bpy.context.view_layer.update()


def key_all():
    if rig.animation_data:
        rig.animation_data_clear()
    for old in [x for x in bpy.data.actions if x.name.split(".")[0] == "Poses" and not x.users]:  # or the new one becomes Poses.001
        bpy.data.actions.remove(old)
    for pb in bones:
        pb.rotation_mode = "QUATERNION"
    scene.timeline_markers.clear()
    last = {}
    for i, (label, p) in enumerate(POSES.items()):
        strike(p)
        for pb in bones:
            q = pb.rotation_quaternion.copy()
            if pb.name in last and q.dot(last[pb.name]) < 0:  # the short way round between keys
                q.negate(); pb.rotation_quaternion = q
            last[pb.name] = q
            for path in ("location", "rotation_quaternion", "scale"):
                pb.keyframe_insert(path, frame=1 + i * STEP)
        scene.timeline_markers.new(label, frame=1 + i * STEP)
    for frame, angle, side in VIA:  # carry the pole over the right foot, and the thumb under the hood, between two poses
        scene.frame_set(frame)
        chain = "UpperArm" + side, "Forearm" + side, "Hand" + side
        was = {n: bones[n].matrix.to_3x3() @ rest(n).inverted() for n in chain}
        for n in chain:  # only the upper arm turns, the hand keeps its direction
            turn(n, spin("Y", angle) @ was[n] if n == chain[0] else was[n])
            bones[n].keyframe_insert("rotation_quaternion", frame=frame)
    scene.frame_start, scene.frame_end = 1, 1 + STEP * (len(POSES) - 1)
    rig.animation_data.action.name = "Poses"
