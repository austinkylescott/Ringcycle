"""One skeleton and one joined mesh per body. Each part follows one bone, and only the waist is blended.
Run by build.py after the paint is baked."""
import bpy
from mathutils import Vector

# Joints of the left side and the middle, before the legs were shortened
JOINTS = {
    "Older": dict(waist=(0, 0, .74), belly=(0, 0, .87), neck=(0, .06, 1.44), crown=(0, .06, 1.86), shoulder=(.47, .02, 1.40), elbow=(.645, .0, 1.03),
                  wrist=(.77, -.035, .72), fingers=(.81, -.09, .42), hip=(.17, 0, .67), knee=(.23, -.02, .345), ankle=(.235, .03, .13), toes=(.245, -.27, .03)),
    "Younger": dict(waist=(0, 0, .65), belly=(0, 0, .77), neck=(0, .05, 1.25), crown=(0, .05, 1.66), shoulder=(.355, .02, 1.225), elbow=(.478, .0, .915),
                    wrist=(.56, -.03, .665), fingers=(.595, -.07, .40), hip=(.13, 0, .605), knee=(.18, -.01, .32), ankle=(.185, .025, .115), toes=(.195, -.225, .025),
                    hinge=(0, -.19, 1.29), chin=(0, -.43, 1.12))}
BONES = [("Hips", "waist", "belly", None), ("Chest", "belly", "neck", "Hips"), ("Head", "neck", "crown", "Chest"), ("Jaw", "hinge", "chin", "Head"),
         ("UpperArm", "shoulder", "elbow", "Chest"), ("Forearm", "elbow", "wrist", "UpperArm"), ("Hand", "wrist", "fingers", "Forearm"),
         ("Thigh", "hip", "knee", "Hips"), ("Shin", "knee", "ankle", "Thigh"), ("Foot", "ankle", "toes", "Shin")]
FOLLOW = dict(Head="Head", Nose="Head", Ear="Head", Mane="Head", Tooth="Head", ToothUp="Head", ToothDown="Jaw", Jaw="Jaw", Torso="Chest", Belt="Hips", Rings="Hips",
              Hips="Hips", Tail="Hips", Shoulder="UpperArm", UpperArm="UpperArm", Forearm="Forearm", Cuff="Forearm", Hand="Hand", Thumb="Hand", Claw="Hand",
              ClawThumb="Hand", Thigh="Thigh", Shin="Shin", Foot="Foot", Toe="Foot")
LEGS = {"hip", "knee", "ankle", "toes", "waist"}


def lowered(name, point, drop):
    x, y, z = point
    return Vector((x, y, z - (drop * min(max((z - .17) / .50, 0), 1) if name in LEGS else drop)))


def rig(body, drop):
    at = {k: lowered(k, p, drop) for k, p in JOINTS[body].items()}
    data = bpy.data.armatures.new(body + "Rig")
    skeleton = bpy.data.objects.new(body, data)
    bpy.context.scene.collection.objects.link(skeleton)
    bpy.context.view_layer.objects.active = skeleton
    bpy.ops.object.mode_set(mode="EDIT")
    for name, head, tail, parent in BONES:
        if head not in at:
            continue
        for side, sign in (("", 1),) if at[head].x == 0 else ((".L", 1), (".R", -1)):
            bone = data.edit_bones.new(name + side)
            bone.head, bone.tail = (Vector((p.x * sign, p.y, p.z)) for p in (at[head], at[tail]))
            if parent:
                bone.parent = data.edit_bones.get(parent + side) or data.edit_bones[parent]
    for bone in data.edit_bones:  # the bend of elbows and knees turns around the bone's X
        bone.align_roll(Vector((0, -1, 0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(body)]
    for o in parts:
        kind, _, side = o.name[len(body):].partition(".")
        bone = FOLLOW[kind.rstrip("0123456789")]
        bone += "." + side if bone + "." + side in data.bones else ""
        o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1, "REPLACE")
        if kind == "Torso":  # eight corners a ring: the lowest follows the hips, the next one half
            count = len(o.data.vertices)
            hips = o.vertex_groups.new(name="Hips")
            for corners, share in ((range(count - 8, count), 1), (range(count - 16, count - 8), .5)):
                hips.add(corners, share, "REPLACE")
                o.vertex_groups[bone].add(corners, 1 - share, "REPLACE")
    bpy.ops.object.select_all(action="DESELECT")
    main = next(o for o in parts if o.name == body + "Head")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = main
    bpy.ops.object.join()
    main.name = main.data.name = body + "Body"
    for key in list(main.keys()):
        del main[key]
    main.parent = skeleton
    main.modifiers.new("Rig", "ARMATURE").object = skeleton
    return skeleton
