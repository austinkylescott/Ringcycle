"""The proof clip "Poses" for both rigs. It changes no shape or paint, so it can run again at any time.
It also adds the finger bones and softens the weights at elbows, wrists and knees.

  blender -b Bearrate.blend --python-exit-code 1 -P pose.py -- save

A pose names where things are, in metres, in the space of the rig: the character faces -Y and its left is +X.
  hips   (x, y, z) away from rest        turn, lean, tilt   degrees for hips, chest and head: yaw to its left, forward, to its left side
  hand   (wrist, elbow points to, fingers point to, palm looks to, bend of fingers, claws and thumb in degrees)
  foot   (x, y, lift, turn, heel)        where the ankle stands, how far the foot is off the ground
Between two poses these goals are blended and the limbs are solved again, so planted feet stay planted.
"""
from math import acos, cos, pi, radians, sin
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = Path(bpy.data.filepath).parent
STEP, EVERY = 12, 3  # frames between poses, frames between keys

FIST = (85, 75, 140)  # the thumb and its claw end up inside the mitt
PLACE = {"Older": -.98, "Younger": .92}  # far enough apart that their hands do not meet

POSES = {
    "Older": {
        "Rest": None,
        "Illustration": dict(
            hips=(-.04, .04, -.17), turn=(-30, -34, -46), lean=(4, 14, 2), tilt=(0, 0, 0),
            L=((.30, -.46, .60), (.8, .6, .1), (-.15, -.25, -1), (-.35, 1, 0), (15, 10, 0)),
            R=((-.82, -.05, .73), (.2, .6, -.8), (-1, -.55, .1), (.3, -1, -.1), FIST),
            footL=(.35, -.12, 0, -8, 0), footR=(-.48, -.08, 0, -38, 0)),
        "Guard": dict(
            hips=(0, .02, -.08), turn=(-12, -14, 0), lean=(4, 12, 0), tilt=(0, 0, 0),
            L=((.58, -.56, .92), (1, .5, -.7), (-.1, -1, .35), (-.8, 0, -.5), FIST),
            R=((-.62, -.36, .86), (-1, .5, -.7), (.1, -1, .35), (.8, 0, -.5), FIST),
            footL=(.32, -.14, 0, 8, 0), footR=(-.34, .12, 0, -25, 0)),
        "Stride": dict(
            hips=(0, 0, -.045), turn=(10, -10, 0), lean=(5, 8, 0), tilt=(0, 0, 0),
            L=((.72, -.30, .68), (.4, 1, 0), (.05, -.35, -1), (-1, 0, 0), (25, 15, 0)),
            R=((-.70, .30, .70), (-.6, 1, .2), (-.05, .25, -1), (1, 0, 0), (25, 15, 0)),
            footL=(.21, .20, 0, 0, 38), footR=(-.21, -.24, 0, 0, -8)),
        "Crouch": dict(
            hips=(0, .08, -.20), turn=(0, 0, 0), lean=(12, 28, 4), tilt=(0, 0, 0),
            L=((.50, -.52, .52), (1, .5, .2), (-.05, -.4, -1), (-.6, .8, 0), (20, 10, 0)),
            R=((-.50, -.52, .52), (-1, .5, .2), (.05, -.4, -1), (.6, .8, 0), (20, 10, 0)),
            footL=(.36, .0, 0, 28, 0), footR=(-.36, .0, 0, -28, 0)),
        "ReachUp": dict(
            hips=(0, 0, 0), turn=(0, 0, 0), lean=(-2, -5, -14), tilt=(0, 0, 0),
            L=((.62, -.12, 1.98), (1, .2, -.1), (-.1, -.1, 1), (-.3, -1, 0), (5, 0, 0)),
            R=((-.62, -.12, 1.98), (-1, .2, -.1), (.1, -.1, 1), (.3, -1, 0), (5, 0, 0)),
            footL=(.25, .03, 0, 5, 0), footR=(-.25, .03, 0, -5, 0)),
        "ReachForward": dict(
            hips=(0, -.02, -.05), turn=(0, 0, 0), lean=(5, 14, -2), tilt=(0, 0, 0),
            L=((.44, -.80, 1.00), (.9, .2, -.7), (-.05, -1, 0), (-.2, 0, -1), (5, 0, 0)),
            R=((-.44, -.80, 1.00), (-.9, .2, -.7), (.05, -1, 0), (.2, 0, -1), (5, 0, 0)),
            footL=(.28, -.12, 0, 5, 0), footR=(-.28, .12, 0, -12, 0)),
        "HeadTurn": dict(
            hips=(0, 0, 0), turn=(0, 0, 50), lean=(0, 0, 4), tilt=(0, 0, 14),
            L=((.77, -.035, .645), (.3, 1, 0), (.12, -.18, -1), (-1, 0, 0), (0, 0, 0)),
            R=((-.77, -.035, .645), (-.3, 1, 0), (-.12, -.18, -1), (1, 0, 0), (0, 0, 0)),
            footL=(.235, .03, 0, 0, 0), footR=(-.235, .03, 0, 0, 0)),
    },
    "Younger": {
        "Rest": None,
        "Illustration": dict(
            hips=(0, .02, -.08), turn=(28, 34, 42), lean=(2, 8, -8), tilt=(0, 0, 0),
            L=((.70, -.04, 1.15), (.5, .4, -1), (.2, -.2, 1), (-.2, -1, 0), FIST),
            R=((-.24, -.36, .56), (-.8, .6, .1), (.15, -.25, -1), (.35, 1, 0), (20, 10, 0)),
            footL=(.38, -.08, 0, 36, 0), footR=(-.25, -.08, 0, 8, 0)),
        "Guard": dict(
            hips=(0, .02, -.07), turn=(12, 14, 0), lean=(4, 10, 0), tilt=(0, 0, 0),
            L=((.49, -.30, .80), (1, .5, -.7), (-.1, -1, .35), (-.8, 0, -.5), FIST),
            R=((-.46, -.46, .85), (-1, .5, -.7), (.1, -1, .35), (.8, 0, -.5), FIST),
            footL=(.27, .10, 0, 25, 0), footR=(-.25, -.12, 0, -8, 0)),
        "Stride": dict(
            hips=(0, 0, -.04), turn=(-10, 10, 0), lean=(5, 8, -2), tilt=(0, 0, 0),
            R=((-.52, -.28, .68), (-.4, 1, 0), (-.05, -.35, -1), (1, 0, 0), (25, 15, 0)),
            L=((.52, .24, .68), (.6, 1, .2), (.05, .25, -1), (-1, 0, 0), (25, 15, 0)),
            footR=(-.165, .19, 0, 0, 38), footL=(.165, -.21, 0, 0, -8)),
        "Crouch": dict(
            hips=(0, .06, -.18), turn=(0, 0, 0), lean=(12, 26, 2), tilt=(0, 0, 0),
            L=((.38, -.42, .48), (1, .5, .2), (-.05, -.4, -1), (-.6, .8, 0), (20, 10, 0)),
            R=((-.38, -.42, .48), (-1, .5, .2), (.05, -.4, -1), (.6, .8, 0), (20, 10, 0)),
            footL=(.29, .0, 0, 28, 0), footR=(-.29, .0, 0, -28, 0)),
        "ReachUp": dict(
            hips=(0, 0, 0), turn=(0, 0, 0), lean=(-2, -5, -14), tilt=(0, 0, 0),
            L=((.48, -.10, 1.72), (1, .2, -.1), (-.1, -.1, 1), (-.3, -1, 0), (5, 0, 0)),
            R=((-.48, -.10, 1.72), (-1, .2, -.1), (.1, -.1, 1), (.3, -1, 0), (5, 0, 0)),
            footL=(.20, .025, 0, 5, 0), footR=(-.20, .025, 0, -5, 0)),
        "ReachForward": dict(
            hips=(0, -.02, -.04), turn=(0, 0, 0), lean=(5, 12, -4), tilt=(0, 0, 0),
            L=((.36, -.62, .84), (.9, .2, -.7), (-.05, -1, 0), (-.2, 0, -1), (5, 0, 0)),
            R=((-.36, -.62, .84), (-.9, .2, -.7), (.05, -1, 0), (.2, 0, -1), (5, 0, 0)),
            footL=(.21, .10, 0, 12, 0), footR=(-.21, -.10, 0, -5, 0)),
        "HeadTurn": dict(
            hips=(0, 0, 0), turn=(0, 0, -50), lean=(0, 0, 0), tilt=(0, 0, -14),
            L=((.56, -.03, .62), (.3, 1, 0), (.12, -.14, -1), (-1, 0, 0), (0, 0, 0)),
            R=((-.56, -.03, .62), (-.3, 1, 0), (-.12, -.14, -1), (1, 0, 0), (0, 0, 0)),
            footL=(.185, .025, 0, 0, 0), footR=(-.185, .025, 0, 0, 0)),
    },
}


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
        palm = min(v.co.x * sign for v in hand[6:12]) * sign
        low = min(points, key=lambda v: v.co.z).co.z
        top = sorted(thumb, key=lambda v: -v.co.z)[:3]
        held[side] = {"Fingers": (hand[12:], Vector((knuckle.x * .6 + palm * .4, knuckle.y, knuckle.z)), tip, "Hand"),
                      "Claws": (points, Vector((tip.x * .7 + palm * .3, tip.y, tip.z)), Vector((tip.x, tip.y, low)), "Fingers"),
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
        for part, rows, own, other in (("UpperArm", -1, "UpperArm", "Forearm"), ("Forearm", 0, "Forearm", "UpperArm"), ("Hand", 0, "Hand", "Forearm"),
                                       ("Thigh", -1, "Thigh", "Shin"), ("Shin", 0, "Shin", "Thigh")):
            index = body.vertex_groups[f"Part {rig.name}{part}{side}"].index
            corners = [v.index for v in body.data.vertices if any(g.group == index for g in v.groups)]
            ring = corners[-6:] if rows else corners[:6]
            for bone in (own, other):
                body.vertex_groups[bone + side].add(ring, .5, "REPLACE")


def goals(rig, spec):
    """One pose as positions and rotations that can be blended."""
    bones = rig.data.bones
    out = {}
    rest = spec is None
    for i, name in enumerate(("Hips", "Chest", "Head")):
        turn, lean, tilt = (0, 0, 0) if rest else (radians(spec[k][i]) for k in ("turn", "lean", "tilt"))
        out[name] = (Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(lean, 3, "X") @ Matrix.Rotation(tilt, 3, "Y")).to_quaternion()
    out["hips"] = Vector((0, 0, 0) if rest else spec["hips"])
    for side, sign in (("L", 1), ("R", -1)):
        hand, upper, fore = bones["Hand." + side], bones["UpperArm." + side], bones["Forearm." + side]
        along = hand.tail_local - hand.head_local
        base = frame(along, (-sign, 0, 0))
        if rest:
            wrist, turned, curl = hand.head_local, Quaternion(), (0, 0, 0)
            pole = upper.tail_local - (upper.head_local + fore.tail_local) / 2
            pole = pole.normalized() * .4 + Vector((0, 1, 0))
        else:
            wrist, pole, points, palm, curl = spec[side]
            turned = (frame(points, palm) @ base.transposed()).to_quaternion()
        out["wrist" + side], out["pole" + side], out["hand" + side], out["curl" + side] = Vector(wrist), Vector(pole).normalized(), turned, Vector([radians(c) for c in curl])
        ankle = bones["Foot." + side].head_local
        x, y, lift, turn, heel = (ankle.x, ankle.y, 0, 0, 0) if rest else spec["foot" + side]
        out["ankle" + side] = Vector((x, y, lift))
        out["foot" + side] = (Matrix.Rotation(radians(turn), 3, "Z") @ Matrix.Rotation(radians(heel), 3, "X")).to_quaternion()
    return out


def blend(a, b, t):
    steps = dict(ankleL=t * 2, footL=t * 2, ankleR=t * 2 - 1, footR=t * 2 - 1)  # one foot, then the other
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
        if k.startswith("ankle"):  # a foot that changes place is lifted there
            out[k].z += min(1, (a[k] - b[k]).length / .15) * .05 * sin(pi * own)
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
    put("Head", at["Head"], carried("Head", "Chest"))
    if "Jaw" in bones:
        put("Jaw", at["Head"], carried("Jaw", "Head"))
    for side in "LR":
        for upper, lower, end, goal, turned, away in (("UpperArm.", "Forearm.", "Hand.", at["wrist" + side], at["hand" + side], -1),
                                                      ("Thigh.", "Shin.", "Foot.", feet[side], at["foot" + side], 1)):
            upper, lower, end = (n + side for n in (upper, lower, end))
            root = carried(upper, "Chest" if away < 0 else "Hips")
            pole = at["pole" + side] if away < 0 else at["foot" + side] @ Vector((.25 if side == "L" else -.25, -1, 0))
            joint, reached, pole = bend(root, goal, bones[upper].length, bones[lower].length, pole)
            for name, start, stop in ((upper, root, joint), (lower, joint, reached)):
                rest = bones[name].tail_local - bones[name].head_local
                back = Vector((0, 1, 0)) if away < 0 else Vector((0, -1, 0))  # where the joint points at rest
                put(name, frame(stop - start, (stop - start).cross(pole)) @ frame(rest, rest.cross(back)).transposed(), start)
            put(end, turned, reached)
        sign = 1 if side == "L" else -1
        axis = Vector((0, 0, -1)).cross(Vector((-sign, 0, 0)))  # fingers down, palm inwards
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
        if name == "Hips":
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
