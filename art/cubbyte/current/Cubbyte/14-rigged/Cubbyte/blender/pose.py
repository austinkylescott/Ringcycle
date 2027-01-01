"""The proof clip "Poses" for both rigs. It changes no shape or paint, so it can run again at any time.
It also adds the finger bones and softens the weights at elbows, wrists and knees.

  blender -b Cubbyte.blend --python-exit-code 1 -P pose.py -- save

A pose names where things are, in metres, in the space of the rig: the character faces -Y and its left is +X.
  hips, head   (x, y, z) away from rest        turn, lean, tilt   degrees for hips, chest and head: yaw to its left, forward, to its left side
  hand   (wrist, elbow points to, fingers point to, palm looks to, bend of fingers, claws and thumb in degrees)
  foot   (x, y, lift, turn, heel)        where the ankle stands, how far the foot is off the ground
Between two poses these goals are blended and the limbs are solved again, so planted feet stay planted.
"""
from math import acos, cos, pi, radians, sin
from pathlib import Path
import json
import os
import runpy
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = Path(bpy.data.filepath).parent
SWING = .105  # metres a stepping foot moves outwards to pass the other leg
STEP, EVERY = 12, 1  # frames between poses, frames between keys

OPEN = (12, 8, 0)
PLACE = {"Older": -.90, "Younger": .80}  # as in rig.py

# Seen from the game camera a level head hides the laugh and makes round eyes scowl, so both cubs keep the chin up in every pose.
POSES = {
    "Older": {
        "Rest": None,
        "Illustration": dict(
            hips=(-0.02, -0.07, -0.06),
            turn=(-4, 2, 24),
            lean=(14, 18, -11),
            tilt=(0, 5, 13),
            head=(0, -0.01, -0.125),
            L=((0.44, -0.32, 0.65), (1, 0.5, 0.2), (0.1, -0.6, -1), (-0.3, 1, -0.5), (18, 12, 125)),
            R=((-0.52, -0.36, 0.93), (-0.7, 0.3, -1), (-0.25, -0.8, -0.6), (0.2, 0.7, -0.7), (20, 15, 125)),
            footL=(0.24, 0.15, 0, 12, 24),
            footR=(-0.23, -0.18, 0, -14, 0)),
        "Guard": dict(
            hips=(0, .01, -.04), turn=(-10, -12, 8), lean=(4, 8, -12), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.45, -.35, .76), (1, .5, -.7), (-.1, -1, .25), (-.5, 0, -.8), OPEN),
            R=((-.46, -.22, .74), (-1, .5, -.7), (.1, -1, .25), (.5, 0, -.8), OPEN),
            footL=(.25, -.11, 0, 8, 0), footR=(-.26, .10, 0, -22, 0)),
        "Stride": dict(
            hips=(0, 0, -.01), turn=(8, -10, 0), lean=(5, 6, -12), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.45, -.22, .56), (.5, 1, 0), (.25, -.45, -1), (-.8, .5, 0), OPEN),
            R=((-.55, .14, .60), (-.7, 1, .2), (-.3, .25, -1), (.8, .5, 0), OPEN),
            footL=(.20, .14, 0, 0, 34), footR=(-.20, -.14, 0, 0, -8)),
        "Crouch": dict(
            hips=(0, .04, -.12), turn=(0, 0, 0), lean=(10, 22, -12), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.57, -.27, .55), (1, .5, .2), (.15, -.6, -1), (-.5, .8, -.3), OPEN),
            R=((-.57, -.27, .55), (-1, .5, .2), (-.15, -.6, -1), (.5, .8, -.3), OPEN),
            footL=(.28, .0, 0, 24, 0), footR=(-.28, .0, 0, -24, 0)),
        "ReachUp": dict(
            hips=(0, 0, 0), turn=(0, 0, 0), lean=(-2, -4, -12), tilt=(0, 0, 0),
            L=((.62, -.24, 1.06), (1, .2, -.4), (.25, -.15, 1), (-.2, -1, 0), (5, 0, 0)),
            R=((-.62, -.24, 1.06), (-1, .2, -.4), (-.25, -.15, 1), (.2, -1, 0), (5, 0, 0)),
            footL=(.22, .02, 0, 5, 0), footR=(-.22, .02, 0, -5, 0)),
        "ReachForward": dict(
            hips=(0, -.02, -.02), turn=(0, 0, 0), lean=(5, 10, -12), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.38, -.42, .78), (.9, .2, -.5), (0, -1, 0), (-.2, 0, -1), OPEN),
            R=((-.38, -.42, .78), (-.9, .2, -.5), (0, -1, 0), (.2, 0, -1), OPEN),
            footL=(.23, -.10, 0, 5, 0), footR=(-.23, .10, 0, -12, 0)),
        "HeadTurn": dict(
            hips=(0, 0, 0), turn=(0, 0, 45), lean=(0, 0, -12), head=(0, -.01, -.05), tilt=(0, 0, 12), rest=True),
    },
    "Younger": {
        "Rest": None,
        "Illustration": dict(
            hips=(0.03, 0, 0.03),
            turn=(-8, -10, -24),
            lean=(-4, -8, -19),
            tilt=(0, 4, 13),
            head=(0, -0.01, -0.05),
            L=((0.51, -0.12, 0.69), (0.6, 0.4, -1), (0.6, -0.6, -0.35), (-0.1, 0.7, -0.7), (20, 15, 125)),
            R=((-0.42, -0.14, 0.86), (-0.4, 0.5, -1), (-0.5, -0.6, -0.35), (0.1, 0.7, -0.7), (20, 15, 125)),
            footL=(0.125, 0.02, 0, 10, 26),
            footR=(-0.22, -0.2, 0.24, -16, 20)),
        "Guard": dict(
            hips=(0, .01, -.03), turn=(10, 12, -6), lean=(4, 8, -26), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.35, -.18, .62), (1, .5, -.7), (-.1, -1, .25), (-.5, 0, -.8), OPEN),
            R=((-.32, -.28, .67), (-1, .5, -.7), (.1, -1, .25), (.5, 0, -.8), OPEN),
            footL=(.19, .08, 0, 22, 0), footR=(-.18, -.09, 0, -8, 0)),
        "Stride": dict(
            hips=(0, 0, -.01), turn=(-8, 10, 0), lean=(5, 6, -26), head=(0, -.01, -.05), tilt=(0, 0, 0),
            R=((-.34, -.17, .49), (-.5, 1, 0), (-.25, -.45, -1), (.8, .5, 0), OPEN),
            L=((.42, .10, .52), (.7, 1, .2), (.3, .25, -1), (-.8, .5, 0), OPEN),
            footR=(-.137, .115, 0, 0, 34), footL=(.137, -.115, 0, 0, -8)),
        "Crouch": dict(
            hips=(0, .03, -.10), turn=(0, 0, 0), lean=(10, 20, -26), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.41, -.23, .41), (1, .5, .2), (.15, -.6, -1), (-.5, .8, -.3), OPEN),
            R=((-.41, -.23, .41), (-1, .5, .2), (-.15, -.6, -1), (.5, .8, -.3), OPEN),
            footL=(.20, .0, 0, 24, 0), footR=(-.20, .0, 0, -24, 0)),
        "ReachUp": dict(
            hips=(0, 0, 0), turn=(0, 0, 0), lean=(-2, -4, -26), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.39, -.17, .92), (1, .2, -.4), (.25, -.15, 1), (-.2, -1, 0), (5, 0, 0)),
            R=((-.39, -.17, .92), (-1, .2, -.4), (-.25, -.15, 1), (.2, -1, 0), (5, 0, 0)),
            footL=(.15, .015, 0, 5, 0), footR=(-.15, .015, 0, -5, 0)),
        "ReachForward": dict(
            hips=(0, -.02, -.02), turn=(0, 0, 0), lean=(5, 10, -26), head=(0, -.01, -.05), tilt=(0, 0, 0),
            L=((.29, -.34, .65), (.9, .2, -.5), (0, -1, 0), (-.2, 0, -1), OPEN),
            R=((-.29, -.34, .65), (-.9, .2, -.5), (0, -1, 0), (.2, 0, -1), OPEN),
            footL=(.16, .08, 0, 12, 0), footR=(-.16, -.08, 0, -5, 0)),
        "HeadTurn": dict(
            hips=(0, 0, 0), turn=(0, 0, -45), lean=(0, 0, -26), head=(0, -.01, -.05), tilt=(0, 0, -12), rest=True),
    },
}

if os.environ.get("CUBBYTE_POSES"):  # trying a pose: {"Older": {"Illustration": {"lean": [..], ...}}}
    for cub, changes in json.loads(Path(os.environ["CUBBYTE_POSES"]).read_text()).items():
        for pose, fields in changes.items():
            POSES[cub][pose] = {**(POSES[cub][pose] or {}), **fields}


def palm_of(sign):
    """Where the palm looks at rest: inwards and a little back."""
    return Vector((-.8 * sign, .55, 0)).normalized()


def frame(along, side):
    """A rotation whose Y runs along and whose X lies towards side."""
    y = Vector(along).normalized()
    x = Vector(side)
    x = (x - y * x.dot(y)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def add_fingers(rig, body):
    """Fingers, claws and thumb of each mitt get their own bones, so a fist can close."""
    if "Fingers.L" in rig.data.bones:
        return
    held = {}
    for side, sign in ((".L", 1), (".R", -1)):
        def corners(part):
            index = body.vertex_groups[f"Part {rig.name}{part}{side}"].index
            return [v for v in body.data.vertices if any(g.group == index for g in v.groups)]

        def middle(points):
            return sum((v.co for v in points), Vector()) / len(points)

        hand = corners("Hand")  # three rings of six from the wrist, then the tip
        claws = [corners(f"Claw{i}") for i in range(3)]
        thumb, nail = corners("Thumb"), corners("ClawThumb")
        knuckle, tip, points = middle(hand[6:12]), middle(hand[12:18]), sum(claws, [])
        palm = palm_of(sign)
        low = min(points, key=lambda v: v.co.z).co.z
        top = sorted(thumb, key=lambda v: -v.co.z)[:3]
        held[side] = {"Fingers": (hand[12:], knuckle + palm * .045, tip, "Hand"),
                      "Claws": (points, tip + palm * .035, Vector((tip.x, tip.y, low)), "Fingers"),
                      "Thumb": (thumb + nail, middle(top), min(nail, key=lambda v: v.co.z).co.copy(), "Hand")}
        held[side] = {k: ([v.index for v in c], h, e, up) for k, (c, h, e, up) in held[side].items()}
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for side, new in held.items():
        for name, (_, head, tail, parent) in new.items():
            bone = rig.data.edit_bones.new(name + side)
            bone.head, bone.tail, bone.parent = head, tail, rig.data.edit_bones[parent + side]
            bone.align_roll(Vector((0, -1, 0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    for side, new in held.items():
        for name, (corners, _, _, _) in new.items():
            body.vertex_groups["Hand" + side].remove(corners)
            body.vertex_groups.new(name=name + side).add(corners, 1, "REPLACE")


def soften(rig, body):
    """The rings that meet in an elbow, a wrist or a knee turn halfway, so a bend shows no gap."""
    for side in (".L", ".R"):
        for part, rows, own, other in (("UpperArm", 2, "UpperArm", "Forearm"), ("Forearm", 0, "Forearm", "UpperArm"), ("Hand", 0, "Hand", "Forearm"), ("Forearm", 2, "Forearm", "Hand"),
                                       ("Thigh", 2, "Thigh", "Shin"), ("Shin", 0, "Shin", "Thigh")):
            index = body.vertex_groups[f"Part {rig.name}{part}{side}"].index
            corners = [v.index for v in body.data.vertices if any(g.group == index for g in v.groups)]
            ring = corners[rows * 6:rows * 6 + 6]  # six corners a ring, the lids come last
            for bone in (own, other):
                body.vertex_groups[bone + side].add(ring, .5, "REPLACE")


def goals(rig, spec):
    """One pose as positions and rotations that can be blended."""
    bones = rig.data.bones
    out = {}
    rest = spec is None
    still = rest or spec.get("rest")  # the limbs stay as they are
    for i, name in enumerate(("Hips", "Chest", "Head")):
        turn, lean, tilt = (0, 0, 0) if rest else (radians(spec[k][i]) for k in ("turn", "lean", "tilt"))
        out[name] = (Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(lean, 3, "X") @ Matrix.Rotation(tilt, 3, "Y")).to_quaternion()
    out["hips"] = Vector((0, 0, 0) if rest else spec["hips"])
    out["head"] = Vector((0, 0, 0) if rest else spec.get("head", (0, 0, 0)))  # a raised chin would leave the collar, so the head may sink a little
    for side, sign in (("L", 1), ("R", -1)):
        hand, upper, fore = bones["Hand." + side], bones["UpperArm." + side], bones["Forearm." + side]
        along = hand.tail_local - hand.head_local
        base = frame(along, palm_of(sign))
        if still:
            wrist, turned, curl = hand.head_local, Quaternion(), (0, 0, 0)
            pole = upper.tail_local - (upper.head_local + fore.tail_local) / 2
        else:
            wrist, pole, points, palm, curl = spec[side]
            turned = (frame(points, palm) @ base.transposed()).to_quaternion()
        out["wrist" + side], out["pole" + side], out["hand" + side], out["curl" + side] = Vector(wrist), Vector(pole).normalized(), turned, Vector([radians(c) for c in curl])
        ankle = bones["Foot." + side].head_local
        x, y, lift, turn, heel = (ankle.x, ankle.y, 0, 0, 0) if still else spec["foot" + side]
        out["ankle" + side] = Vector((x, y, lift))
        out["foot" + side] = (Matrix.Rotation(radians(turn), 3, "Z") @ Matrix.Rotation(radians(heel), 3, "X")).to_quaternion()
    return out


def blend(a, b, t):
    one, two = t * 2, t * 2 - 1  # one foot, then the other. A raised foot lands before the other one steps
    if a["ankleR"].z > .01:
        one, two = two, one
    steps = dict(ankleL=one, footL=one, ankleR=two, footR=two)
    out = {}
    for k in a:
        own = min(1, max(0, steps.get(k, t)))
        ease = own * own * (3 - 2 * own)
        if isinstance(a[k], Quaternion):
            out[k] = a[k].slerp(b[k], ease)
        elif isinstance(a[k], Vector):
            out[k] = a[k].lerp(b[k], ease)
        else:
            out[k] = a[k] + (b[k] - a[k]) * ease
        if k.startswith("ankle"):  # a foot that changes place or turns is lifted there
            turned = a["foot" + k[-1]].rotation_difference(b["foot" + k[-1]]).angle
            step = min(1, max((a[k] - b[k]).length / .15, turned / radians(40))) * sin(pi * own)
            out[k] += Vector(((SWING if k[-1] == "L" else -SWING) * step, 0, .05 * step))  # and swings wide of the other leg
    return out


def bend(root, goal, one, two, pole):
    """Where the middle joint of a limb goes, and where its end can reach."""
    way = goal - root
    far = min(max(way.length, abs(one - two) + 1e-3), (one + two) * .998)
    way.normalize()
    pole = (pole - way * pole.dot(way)).normalized()
    a = acos(max(-1, min(1, (one * one + far * far - two * two) / (2 * one * far))))
    return root + (way * cos(a) + pole * sin(a)) * one, root + way * far, pole


def standing(rig, side, turned):
    """How high the ankle is when the lowest corner of the turned foot touches the ground."""
    body = bpy.data.objects[rig.name + "Body"]
    index, ankle = body.vertex_groups["Foot." + side].index, rig.data.bones["Foot." + side].head_local
    return -min((turned @ (v.co - ankle)).z for v in body.data.vertices if any(g.group == index for g in v.groups))


def solve(rig, at):
    """Matrices of every bone in the space of the rig."""
    bones, out = rig.data.bones, {}

    def put(name, turned, head):
        out[name] = Matrix.Translation(head) @ (turned.to_matrix() if isinstance(turned, Quaternion) else turned).to_4x4() @ bones[name].matrix_local.to_3x3().to_4x4()

    def carried(name, by):
        return out[by] @ bones[by].matrix_local.inverted() @ bones[name].head_local

    feet = {side: at["ankle" + side] + Vector((0, 0, standing(rig, side, at["foot" + side]))) for side in "LR"}
    middle = bones["Hips"].head_local + at["hips"]
    put("Hips", at["Hips"], middle)
    while any((carried("Thigh." + side, "Hips") - foot).length > (bones["Thigh." + side].length + bones["Shin." + side].length) * .995 for side, foot in feet.items()):
        middle.z -= .003  # sink until both feet reach the ground
        put("Hips", at["Hips"], middle)
    put("Chest", at["Chest"], carried("Chest", "Hips"))
    put("Head", at["Head"], carried("Head", "Chest") + at["head"])
    if "Jaw" in bones:
        put("Jaw", at["Head"], carried("Jaw", "Head"))
    for side in "LR":
        for upper, lower, end, goal, turned, away in (("UpperArm.", "Forearm.", "Hand.", at["wrist" + side], at["hand" + side], -1),
                                                      ("Thigh.", "Shin.", "Foot.", feet[side], at["foot" + side], 1)):
            upper, lower, end = (n + side for n in (upper, lower, end))
            root = carried(upper, "Chest" if away < 0 else "Hips")
            back = bones[upper].tail_local - (bones[upper].head_local + bones[lower].tail_local) / 2  # where the joint points at rest
            pole = at["pole" + side] if away < 0 else at["foot" + side] @ back
            joint, reached, pole = bend(root, goal, bones[upper].length, bones[lower].length, pole)
            for name, start, stop in ((upper, root, joint), (lower, joint, reached)):
                rest = bones[name].tail_local - bones[name].head_local
                put(name, frame(stop - start, (stop - start).cross(pole)) @ frame(rest, rest.cross(back)).transposed(), start)
            put(end, turned, reached)
        sign = 1 if side == "L" else -1
        axis = Vector((0, 0, -1)).cross(palm_of(sign))  # fingers down, palm inwards
        fingers, claws, thumb = at["curl" + side]
        put("Fingers." + side, at["hand" + side] @ Quaternion(axis, fingers), carried("Fingers." + side, "Hand." + side))
        put("Claws." + side, at["hand" + side] @ Quaternion(axis, fingers + claws), carried("Claws." + side, "Fingers." + side))
        put("Thumb." + side, at["hand" + side] @ Quaternion((1, 0, 0), thumb / 7) @ Quaternion((0, 0, -sign), thumb), carried("Thumb." + side, "Hand." + side))
    return out


def key(rig, matrices, number):
    for name, matrix in matrices.items():
        bone, pose = rig.data.bones[name], rig.pose.bones[name]
        base = matrices[bone.parent.name] @ bone.parent.matrix_local.inverted() @ bone.matrix_local if bone.parent else bone.matrix_local
        place, turned, _ = (base.inverted() @ matrix).decompose()
        pose.rotation_mode = "QUATERNION"
        if pose.rotation_quaternion.dot(turned) < 0:
            turned.negate()
        pose.rotation_quaternion = turned
        pose.keyframe_insert("rotation_quaternion", frame=number)
        if name in ("Hips", "Head"):
            pose.location = place
            pose.keyframe_insert("location", frame=number)


def clip():
    scene = bpy.context.scene
    old = bpy.data.actions.get("Poses")
    if old:
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new("Poses")
    action.use_fake_user = True
    for name, poses in POSES.items():
        rig = bpy.data.objects[name]
        rig.location.x = PLACE[name]
        add_fingers(rig, bpy.data.objects[name + "Body"])
        soften(rig, bpy.data.objects[name + "Body"])
        rig.animation_data_create().action = action
        rig.animation_data.action_slot = action.slots.new("OBJECT", name)
        steps = [goals(rig, spec) for spec in poses.values()] + [goals(rig, None)]
        for i in range(0, STEP * (len(steps) - 1) + 1, EVERY):
            n = min(i // STEP, len(steps) - 2)
            key(rig, solve(rig, blend(steps[n], steps[n + 1], (i - n * STEP) / STEP)), i)
    for bag in (s.channelbag(slot) for layer in action.layers for s in layer.strips for slot in action.slots):
        for curve in bag.fcurves:
            for k in curve.keyframe_points:
                k.interpolation = "LINEAR"
    scene.timeline_markers.clear()
    for i, pose in enumerate(POSES["Older"]):
        scene.timeline_markers.new(pose, frame=i * STEP)
    scene.render.fps, scene.frame_start, scene.frame_end = 24, 0, STEP * len(POSES["Older"])
    scene.frame_set(0)


clip()
if "save" in sys.argv:
    bpy.ops.wm.save_mainfile()
