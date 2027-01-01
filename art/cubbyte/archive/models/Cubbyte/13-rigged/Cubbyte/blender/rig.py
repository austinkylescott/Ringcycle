"""One skeleton and one joined mesh per body, on the approved model. Each part follows one bone, only the waist is blended here.
It ran once, after Gate 2. pose.py adds the fingers and the clip.

  blender -b Cubbyte.blend --python-exit-code 1 -P rig.py
"""
import bpy
from mathutils import Vector

PLACE = dict(Older=-.90, Younger=.80)  # far enough apart that their hands do not meet
JOINTS = {
    "Older": dict(waist=(0, -.01, .50), belly=(0, -.01, .66), neck=(0, .03, .97), crown=(0, .03, 1.62), shoulder=(.200, .01, .875), elbow=(.348, .035, .70),
                  wrist=(.480, -.02, .50), fingers=(.575, -.055, .27), hip=(.150, 0, .43), knee=(.195, -.022, .215), ankle=(.212, .02, .10), toes=(.230, -.28, .03)),
    "Younger": dict(waist=(0, -.01, .44), belly=(0, -.005, .57), neck=(0, .02, .79), crown=(0, .02, 1.27), shoulder=(.135, .005, .735), elbow=(.258, .026, .595),
                    wrist=(.360, -.014, .44), fingers=(.430, -.04, .26), hip=(.105, 0, .385), knee=(.135, -.018, .20), ankle=(.144, .015, .085), toes=(.158, -.21, .025))}
BONES = [("Hips", "waist", "belly", None), ("Chest", "belly", "neck", "Hips"), ("Head", "neck", "crown", "Chest"),
         ("UpperArm", "shoulder", "elbow", "Chest"), ("Forearm", "elbow", "wrist", "UpperArm"), ("Hand", "wrist", "fingers", "Forearm"),
         ("Thigh", "hip", "knee", "Hips"), ("Shin", "knee", "ankle", "Thigh"), ("Foot", "ankle", "toes", "Shin")]
FOLLOW = dict(Skull="Head", Muzzle="Head", Fang="Head", Nose="Head", Ear="Head", EarBack="Head", Tuft="Head", Torso="Chest", Collar="Chest", Ring="Chest", Tail="Hips",
              UpperArm="UpperArm", Forearm="Forearm", Hand="Hand", Thumb="Hand", Claw="Hand", ClawThumb="Hand", Thigh="Thigh", Shin="Shin", Foot="Foot", Toe="Foot")


def rig(body):
    at = {k: Vector(p) for k, p in JOINTS[body].items()}
    data = bpy.data.armatures.new(body + "Rig")
    skeleton = bpy.data.objects.new(body, data)
    bpy.context.scene.collection.objects.link(skeleton)
    bpy.context.view_layer.objects.active = skeleton
    bpy.ops.object.mode_set(mode="EDIT")
    for name, head, tail, parent in BONES:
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
        o.location = 0, 0, 0
        kind, _, side = o.name[len(body):].partition(".")
        bone = FOLLOW[kind.rstrip("0123456789")]
        bone += "." + side if bone + "." + side in data.bones else ""
        o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1, "REPLACE")
        if kind == "Torso":  # five rings of eight from the neck down, then the lid: the lowest follows the hips, the next one mostly
            hips = o.vertex_groups.new(name="Hips")
            for corners, share in ((range(32, 41), 1), (range(24, 32), .6), (range(16, 24), .15)):
                hips.add(corners, share, "REPLACE")
                o.vertex_groups[bone].add(corners, 1 - share, "REPLACE")
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    main = next(o for o in parts if o.name == body + "Skull")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = main
    bpy.ops.object.join()
    main.name = main.data.name = body + "Body"
    for key in list(main.keys()):
        del main[key]
    main.parent = skeleton
    main.modifiers.new("Rig", "ARMATURE").object = skeleton
    skeleton.location.x = PLACE[body]


for name in PLACE:
    if name in bpy.data.objects:
        raise ValueError("Already rigged")
    rig(name)
bpy.ops.wm.save_mainfile()
