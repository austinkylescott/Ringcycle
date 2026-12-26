"""Put the bear's joints where Logibear's are. Drops the hand bones, adds a shoulder that carries the arm's stub, and one bone for the ring. Run in the live window."""
import bpy

SHOULDER, MOUTH = (.415, .02, 1.115), (1.043, .02, .588)
JOINTS = {
    "Pelvis": ((0, 0, .44), (0, 0, .60)), "Spine": ((0, 0, .60), (0, 0, .82)), "Chest": ((0, 0, .82), (0, .02, 1.08)),
    "UpperArm.L": (SHOULDER, MOUTH),
    "Thigh.L": ((.30, .02, .46), (.325, .02, .31)), "Shin.L": ((.325, .02, .31), (.325, .02, .17)), "Foot.L": ((.325, .02, .17), (.325, -.16, .03)),
}
GONE = ("Fingers", "Hand", "Forearm")

rig = bpy.data.objects["Rig"]
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
bones = rig.data.edit_bones
for b in [b for b in bones if b.name.split(".")[0] in GONE]:
    bones.remove(b)
for b in bones:
    b.use_connect = False
for name, ends in JOINTS.items():
    for side in ("", ".R") if name.endswith(".L") else ("",):
        b = bones[name.replace(".L", side) if side else name]
        b.head, b.tail = (((-x if side else x), y, z) for x, y, z in ends)
for side, sign in ((".L", 1), (".R", -1)):
    b = bones.get("Shoulder" + side) or bones.new("Shoulder" + side)
    b.head, b.tail, b.parent, b.use_deform = (sign * .20, .02, 1.115), (sign * SHOULDER[0], *SHOULDER[1:]), bones["Chest"], True
    bones["UpperArm" + side].parent = b
ring = bones.get("Ring") or bones.new("Ring")
ring.head, ring.tail, ring.parent, ring.use_deform = (0, .69, 1.045), (0, .69, 1.345), bones["Root"], True
bpy.ops.object.mode_set(mode="OBJECT")
for o in bpy.data.objects:
    for g in [g for g in o.vertex_groups if g.name.split(".")[0] in GONE]:
        o.vertex_groups.remove(g)
