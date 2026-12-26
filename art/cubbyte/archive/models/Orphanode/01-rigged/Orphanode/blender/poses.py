"""Key poses that test Orphanode's rig, one every 12 frames after the two reference poses.

Runs inside Blender on the open Orphanode.blend. Rest, Concept and Illustration (frames 1, 13, 25) were posed by hand and stay as they are.
Directions are in the world: the character faces -Y and its left is +X."""
import bpy
from math import radians
from mathutils import Matrix, Vector as V

STEP = 12
FIRST = ("Rest", "Concept", "Illustration")
rig = bpy.data.objects["Rig"]
scene = bpy.context.scene
bones = rig.pose.bones
CARRY = "carry"                                      # the right arm as the concept holds the scythe

HANG = (.0, .28, -.96)
WIDE = dict(thigh=(.55, -.35, -.62), shin=(.02, .2, -.95))
LOW = dict(thigh=(.72, -.55, -.28), shin=(-.02, .38, -.9))
# right=(upper arm, forearm, pole), left=(upper arm, forearm, finger spread)
POSES = dict(
    Left=dict(head=(0, 45)),
    Right=dict(head=(0, -40)),
    Up=dict(head=(-22, 0)),
    Down=dict(head=(18, 0)),
    Raise=dict(right=((-.8, -.15, .5), (-.95, -.25, .3), (-.25, -.05, 1)), left=((.85, -.15, .45), (.72, -.25, .65), (0, -.9, -.3)), head=(-6, 0)),
    Reach=dict(right=((-.6, -.75, -.15), (-.3, -.95, .05), (-.6, 0, .8)), left=((.4, -.9, .0), (.2, -1, .1), (.9, .2, .3))),
    Flex=dict(right=((-.9, -.2, -.3), (-.55, -.75, .3), (-.65, -.1, .75)), left=((.9, -.2, -.3), (.5, -.75, .45), (.5, .4, .8))),
    Stride=dict(chest=(4, 0, 6), right=CARRY, left=((.6, .45, -.65), (.6, .0, -.8), None), legs=dict(
        L=((.18, -.72, -.62), (.0, -.05, -1), 0), R=((-.2, .30, -.9), (-.05, .62, -.75), 32)), cape=(.05, .62, -.78)),
    Crouch=dict(chest=(20, 0, 0), head=(-16, 0), right=((-.75, -.4, -.45), (-.75, -.6, -.1), (-.7, .4, .55)), left=((.7, -.55, -.4), (.5, -.8, -.3), None), squat=LOW, cape=(0, .5, -.85)),
    Guard=dict(chest=(8, 0, 0), head=(-6, 0), right=((-.75, -.5, -.4), (-.5, -.85, .1), (-.6, .25, .75)), left=((.65, -.6, -.4), (.35, -.85, .4), (.8, .3, .4)), squat=WIDE),
    Overhead=dict(chest=(-5, 0, 0), right=((-.75, -.4, .5), (-.85, -.3, .4), (-.35, .4, .87)), left=((.6, -.65, .1), (.5, -.8, .25), None), head=(-4, 0), squat=WIDE),
)


def update():
    bpy.context.view_layer.update()


def rest(name):
    return rig.data.bones[name].matrix_local.to_3x3()


def turn(name, delta):
    """Give a bone the world rotation `delta` away from its rest direction, keeping its joint."""
    pb = bones[name]
    m = (delta @ rest(name)).to_4x4()
    m.translation = pb.matrix.translation
    pb.matrix = m
    update()


def frame_of(a, b):
    x = V(a).normalized()
    y = (V(b) - x * V(b).dot(x)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def direction(name):
    return rest(name) @ V((0, 1, 0))


def swing(name, to):
    return direction(name).rotation_difference(V(to)).to_matrix()


def arm(side, upper, fore, across):
    """Forearm and hand turn as one, so the wrist never twists."""
    f = direction("Forearm." + side)
    if across:
        spread = SPREAD[side]
        whole = frame_of(fore, across) @ frame_of(f, spread).transposed()
    else:
        whole = swing("Forearm." + side, fore)
    first = swing("UpperArm." + side, upper)
    turn("UpperArm." + side, first)
    turn("Forearm." + side, whole)
    turn("Hand." + side, whole)


def lowest():

    deps = bpy.context.evaluated_depsgraph_get()
    e = bpy.data.objects["Body"].evaluated_get(deps)
    mesh = e.to_mesh()
    low = min((e.matrix_world @ v.co).z for v in mesh.vertices)
    e.to_mesh_clear()
    return low


scene.frame_set(1)
update()
scythe = bpy.data.objects["Scythe"]
SPREAD = dict(R=scythe.matrix_world.to_3x3() @ V((0, 0, 1)), L=V((0, .82, 0)) + direction("Hand.L").cross(V((0, 1, 0))).normalized() * .57)
scene.frame_set(13)
update()
carry = {n: bones[n].matrix_basis.copy() for n in ("UpperArm.R", "Forearm.R", "Hand.R", "Fingers.R")}
relaxed = {n: bones[n].matrix_basis.copy() for n in ("Fingers.L",)}

labels = list(FIRST) + list(POSES)
for i, (label, p) in enumerate(POSES.items(), len(FIRST)):
    at = 1 + i * STEP
    scene.frame_set(1)
    for pb in bones:
        pb.matrix_basis = Matrix()
    update()
    if "chest" in p:
        x, y, z = p["chest"]
        turn("Spine", Matrix.Rotation(radians(z / 2), 3, "Z") @ Matrix.Rotation(radians(x / 2), 3, "X"))
        turn("Chest", Matrix.Rotation(radians(z), 3, "Z") @ Matrix.Rotation(radians(x), 3, "X"))
    pitch, yaw = p.get("head", (0, 0))
    if pitch or yaw:
        lean = p.get("chest", (0, 0, 0))[0]
        turn("Head", Matrix.Rotation(radians(yaw), 3, "Z") @ Matrix.Rotation(radians(pitch + lean), 3, "X"))
    right = p.get("right", CARRY)
    if right == CARRY:
        for n, m in carry.items():
            bones[n].matrix_basis = m
        update()
    else:
        arm("R", *right)
    if "left" in p:
        arm("L", *p["left"])
    for side, s in (("L", 1), ("R", -1)):
        if "legs" in p:
            thigh, shin, toe = p["legs"][side]
        elif "squat" in p:
            thigh, shin = (V((v[0] * s, v[1], v[2])) for v in (p["squat"]["thigh"], p["squat"]["shin"]))
            toe = 0
        else:
            continue
        turn("Thigh." + side, swing("Thigh." + side, thigh))
        turn("Shin." + side, swing("Shin." + side, shin))
        turn("Foot." + side, Matrix.Rotation(radians(toe), 3, "X"))
    for sfx, sway in (("", 0), (".L", .16), (".R", -.16)):
        x, y, z = p.get("cape", HANG)
        for part in ("CapeTop", "CapeLow"):
            turn(part + sfx, swing(part + sfx, (x + sway, y, z)))
    bones["Pelvis"].matrix = Matrix.Translation((0, 0, -lowest())) @ bones["Pelvis"].matrix
    update()
    for pb in bones:
        pb.rotation_mode = "QUATERNION"
        for path in ("location", "rotation_quaternion", "scale"):
            pb.keyframe_insert(path, frame=at)

scene.timeline_markers.clear()
for i, label in enumerate(labels):
    scene.timeline_markers.new(label, frame=1 + i * STEP)
scene.frame_start, scene.frame_end = 1, 1 + STEP * (len(labels) - 1)
rig.animation_data.action.name = "Poses"
scene.frame_set(13)
