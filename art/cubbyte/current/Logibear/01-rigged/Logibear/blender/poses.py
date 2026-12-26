"""Logibear's key poses, one every 12 frames. Runs inside Blender on the open file.

Directions are in the world: the character faces -Y and its left is +X. Turns are in degrees, positive toward its left.
Rebuilds every key, so change a pose here and not only in the window.
"""
import bpy
from math import radians
from mathutils import Matrix, Vector as V

STEP = 12
rig, scene = bpy.data.objects["Rig"], bpy.context.scene
bones = rig.pose.bones

EASY = dict(to=(.766, 0, -.643))
HANG = dict(to=(.44, -.62, -.65), shift=(.12, -.08, 0), roll=-20)  # as both pictures hold them, just clear of the belly
STAND = dict(to=(.74, -.20, -.64), shift=(.15, -.03, 0))
# arm: to=where the mouth points, roll=turn round that line, shift=how far the shoulder moves. x counts outwards on both sides.
# leg: thigh and shin directions, x outwards, then the foot's pitch. toes=(up, out). ring: back, up, tilt (top to the back), side. float: height over the floor
# There are no hands. Reach aims both mouths forward, Flex lifts them outwards, Guard holds them up in front, Overhead raises them past the ears.
POSES = dict(
    Rest=dict(),
    Concept=dict(turn=1, twist=4, lean=6, head=(2, -5, 0), left=HANG, right=HANG, toes=(30, 4), ring=(0, .05, 0, 0), float=.03),
    Illustration=dict(turn=5, twist=3, lean=-4, head=(-7, 1, 0), left=HANG, right=HANG, toes=(30, 4), ring=(-.06, 0, 0, 0), float=.05),
    Left=dict(head=(0, 40, 0), left=STAND, right=STAND),
    Right=dict(head=(0, -40, 0), left=STAND, right=STAND),
    Up=dict(head=(-18, 0, 0), left=STAND, right=STAND),
    Down=dict(head=(9, 0, 0), left=STAND, right=STAND),
    Raise=dict(head=(-6, 0, 0), left=dict(to=(.88, -.25, .40), shift=(.12, -.02, .02)), right=dict(to=(.88, -.25, .40), shift=(.12, -.02, .02)), ring=(.08, .05, 0, 0)),
    Reach=dict(lean=6, head=(-4, 0, 0), left=dict(to=(.36, -.93, .05), shift=(.16, -.08, .02)), right=dict(to=(.36, -.93, .05), shift=(.16, -.08, .02))),
    Flex=dict(lean=-4, head=(2, 0, 0), left=dict(to=(.72, -.55, .42), shift=(.13, -.06, .02), roll=-25), right=dict(to=(.72, -.55, .42), shift=(.13, -.06, .02), roll=-25), ring=(.05, .05, 0, 0)),
    Stride=dict(twist=6, lean=4, head=(-2, -6, 0), left=dict(to=(.74, .22, -.63), shift=(.12, 0, 0)), right=dict(to=(.56, -.62, -.55), shift=(.13, -.08, 0)),
                legL=((0, -.5, -.87), (0, -.15, -1), -8), legR=((0, .42, -.9), (0, .5, -.86), 22), ring=(.05, .04, 0, 0)),
    Crouch=dict(lean=18, head=(-1, 0, 0), left=dict(to=(.70, -.45, -.55), shift=(.13, -.05, 0)), right=dict(to=(.70, -.45, -.55), shift=(.13, -.05, 0)),
                legL=((.55, -.55, -.63), (.1, .45, -.89), 0), legR=((.55, -.55, -.63), (.1, .45, -.89), 0), ring=(.05, .12, 0, 0)),
    Guard=dict(lean=2, head=(6, 0, 0), left=dict(to=(-.24, -.95, .20), shift=(.15, -.13, -.02)), right=dict(to=(-.24, -.95, .20), shift=(.15, -.13, -.02))),
    Overhead=dict(lean=-4, head=(-4, 0, 0), left=dict(to=(.52, -.42, .74), shift=(.16, -.06, .02)), right=dict(to=(.52, -.42, .74), shift=(.16, -.06, .02)), ring=(.10, .05, 0, 0)),
)


def rest(name):
    return rig.data.bones[name].matrix_local.to_3x3()


def turn(name, delta, shift=None):
    """Give a bone the world rotation `delta` away from its rest direction, keeping its joint."""
    m = (delta @ rest(name)).to_4x4()
    m.translation = bones[name].matrix.translation + (V(shift) if shift else V())
    bones[name].matrix = m
    bpy.context.view_layer.update()


def spin(axis, degrees):
    return Matrix.Rotation(radians(degrees), 3, axis)


def swing(name, to):
    return (rest(name) @ V((0, 1, 0))).rotation_difference(V(to)).to_matrix()


def lowest(names=("Body",)):
    deps, low = bpy.context.evaluated_depsgraph_get(), 9
    for name in names:
        e = bpy.data.objects[name].evaluated_get(deps)
        mesh = e.to_mesh()
        low = min(low, min((e.matrix_world @ v.co).z for v in mesh.vertices))
        e.to_mesh_clear()
    return low


def strike(p):
    """Put the rig in one pose."""
    for pb in bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    whole, lean, twist, roll = p.get("turn", 0), p.get("lean", 0), p.get("twist", 0), p.get("roll", 0)
    pitch, yaw, tip = p.get("head", (0, 0, 0))
    base = spin("Z", whole)
    turn("Pelvis", base @ spin("Y", roll / 2) @ spin("X", lean / 3))
    turn("Spine", base @ spin("Z", twist / 2) @ spin("Y", roll) @ spin("X", lean * 2 / 3))
    chest = base @ spin("Z", twist) @ spin("Y", roll) @ spin("X", lean)
    turn("Chest", chest)
    turn("Neck", chest)
    turn("Head", base @ spin("Z", twist + yaw) @ spin("Y", roll + tip) @ spin("X", pitch))
    for side, sign, arm in (("L", 1, p.get("left", EASY)), ("R", -1, p.get("right", EASY))):
        to = V((sign * arm["to"][0], *arm["to"][1:])).normalized()
        x, y, z = arm.get("shift", (0, 0, 0))
        own = Matrix.Rotation(radians(sign * arm.get("roll", 0)), 3, to) @ swing("UpperArm." + side, to)
        turn("Shoulder." + side, chest, chest @ V((sign * x, y, z)))
        turn("UpperArm." + side, chest @ own)
    up, out = p.get("toes", (0, 0))
    for side, sign, leg in (("L", 1, p.get("legL")), ("R", -1, p.get("legR"))):
        if leg:
            for name, to in zip(("Thigh.", "Shin."), leg):
                turn(name + side, base @ swing(name + side, (sign * to[0], *to[1:])))
        else:
            turn("Thigh." + side, base)
            turn("Shin." + side, base)
        turn("Foot." + side, base @ spin("Z", sign * out) @ spin("X", -up if not leg else -leg[2] if len(leg) > 2 else 0))
    back, rise, tilt, aside = p.get("ring", (0, 0, 0, 0))
    m = (base @ spin("X", -tilt) @ rest("Ring")).to_4x4()
    m.translation = base @ (rig.data.bones["Ring"].head_local + V((aside, back, rise)))
    bones["Ring"].matrix = m
    bpy.context.view_layer.update()
    bones["Root"].matrix = Matrix.Translation((0, 0, p.get("float", 0) - lowest())) @ bones["Root"].matrix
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
                q.negate()
                pb.rotation_quaternion = q
            last[pb.name] = q
            for path in ("location", "rotation_quaternion", "scale"):
                pb.keyframe_insert(path, frame=1 + i * STEP)
        scene.timeline_markers.new(label, frame=1 + i * STEP)
    root = bones["Root"]
    for frame in range(1, 1 + STEP * (len(POSES) - 1)):  # lift the frames between two poses in which a foot would sink
        scene.frame_set(frame)
        if (low := lowest()) < -.003:
            root.matrix = Matrix.Translation((0, 0, -low)) @ root.matrix
            root.keyframe_insert("location", frame=frame)
    scene.frame_start, scene.frame_end = 1, 1 + STEP * (len(POSES) - 1)
    rig.animation_data.action.name = "Poses"
    scene.frame_set(1)


if __name__ == "__main__":
    key_all()
