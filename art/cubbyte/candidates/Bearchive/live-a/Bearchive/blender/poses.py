"""Key poses for both bears, one every 12 frames, on one shared timeline. Runs inside Blender on the open Bearchive.blend.

Each rig has its own action. Directions are in the world: the bears face -Y and their left is +X.
An arm is (upper arm, forearm, hand, palm): the way each part points, and the way the palm faces. `hand` and `palm` may be None."""
import bpy
from math import radians
from mathutils import Matrix, Vector as V

STEP = 12
scene = bpy.context.scene
CARRY_BOW = ((-.62, -.10, -.62), (-.60, -.66, .44), (-.80, -.60, 0), (.60, -.80, 0))
AT_BELT = ((.62, -.16, -.76), (-.42, -.90, .10), (-.68, -.52, -.52), (-.40, .80, -.45))
OVER_BAG = ((-.66, -.10, -.66), (.12, -.95, .40), (.16, -.90, -.40), (0, .46, -.88))
FLASK_UP = ((.75, -.12, -.62), (.42, -.42, .80), (.60, -.80, .10), (.08, 0, 1))
FLASK_LOW = ((.62, -.05, -.76), (.40, -.80, .40), (.55, -.83, .05), (.05, 0, 1))
BAG_CLEAR = ((-.85, .10, -.55), (-.80, .10, -.60), (-.80, .10, -.60), None)
BOW_ROUND = ((-.73, -.02, -.35), (-.91, -.72, -.28), (-1.35, -.42, .12), (.52, -.83, -.54))
BAG_ROUND = ((-.90, -.15, -.40), (-.55, -.80, .15), (-.40, -.95, 0), (.10, .10, -1))
BELT_ROUND = ((.60, -.15, -.80), (.05, -.80, -.45), (-.20, -.75, -.50), (-.60, .30, -.60))
LEVEL = ((-.80, -.60, 0), (.60, -.80, 0))              # hand and palm that hold the bow upright
AHEAD = ((-.25, -.97, 0), (.97, -.25, 0))              # the same, reaching forward
TRAY = ((.60, -.80, .10), (.05, 0, 1))                 # hand and palm that keep the flask upright
READY = dict(right=BAG_CLEAR, left=FLASK_LOW)
LOW, WIDE = ((.50, -.80, -.33), (.10, .55, -.83)), ((.50, -.45, -.74), (.12, .22, -.97))
LOWER, EASY = ((.55, -.30, -.78), (.10, .30, -.95)), ((.40, -.18, -.90), (.10, .10, -.99))   # the satchel hangs in front of the herbalist's thigh
STEPS = dict(L=((.16, -.36, -.92), (.02, -.03, -1), 0), R=((-.20, .30, -.90), (-.05, .84, -.55), 12))
BLOWN = dict(CapeTop=(0, .62, -.78), CapeLow=(0, .70, -.70))
DRAPED = dict(CapeTop=(0, .50, -.85), CapeLow=(0, .55, -.80))


def looking(archer, herbalist):
    """Pitch and yaw. The strap and the quiver stop the archer's head earlier."""
    return dict(Archer=dict(head=archer), Herbalist=dict(READY, head=herbalist))


POSES = {
    "Rest": dict(Archer={}, Herbalist=READY),
    "Concept": dict(Archer=dict(root=(.57, .13, -18), head=(0, -21), right=CARRY_BOW, left=AT_BELT, via=dict(R=BOW_ROUND, L=BELT_ROUND)),
                    Herbalist=dict(root=(-.54, -.16, 18), head=(-2, 4), right=OVER_BAG, left=FLASK_UP, via=dict(R=BAG_ROUND))),
    "Illustration": dict(Archer=dict(root=(.57, .13, -18), chest=(-4, 0, 0), head=(-4, -28), right=CARRY_BOW, left=AT_BELT),
                         Herbalist=dict(root=(-.54, -.16, 18), chest=(-3, 0, 0), head=(-6, 6), right=OVER_BAG, left=FLASK_UP)),
    "Left": looking((-6, 30), (0, 38)),
    "Right": looking((0, -40), (0, -40)),
    "Up": looking((-10, 0), (-22, 0)),
    "Down": looking((4, 0), (5, 0)),
    "Raise": dict(Archer=dict(head=(-6, 0), right=((-.80, -.15, .50), (-.62, -.68, .42), *LEVEL), left=((.85, -.15, .45), (.60, -.30, .75), (.30, -.30, .90), None)),
                  Herbalist=dict(head=(-6, 0), right=((-.85, -.15, .45), (-.60, -.30, .75), (-.30, -.30, .90), None), left=((.90, -.20, .30), (.50, -.40, .78), *TRAY))),
    "Reach": dict(Archer=dict(right=((-.45, -.85, -.20), (-.05, -1, .05), *AHEAD), left=((.40, -.90, 0), (.20, -1, .10), (.15, -1, 0), None)),
                  Herbalist=dict(right=((-.40, -.90, 0), (-.20, -1, .10), (-.15, -1, 0), None), left=((.45, -.85, -.15), (.30, -.92, .25), (.25, -.97, .05), (0, 0, 1)))),
    "Flex": dict(Archer=dict(right=((-.90, -.20, -.30), (-.58, -.70, .40), *LEVEL), left=((.90, -.20, -.30), (.45, -.55, .70), (.20, -.50, .85), None)),
                 Herbalist=dict(right=((-.90, -.20, -.30), (-.45, -.55, .70), (-.20, -.50, .85), None), left=((.90, -.20, -.30), (.42, -.42, .80), *TRAY))),
    "Stride": dict(Archer=dict(chest=(4, 0, 6), right=CARRY_BOW, left=((.60, .45, -.65), (.60, 0, -.80), None, None), legs=STEPS),
                   Herbalist=dict(READY, chest=(4, 0, 6), legs=STEPS, cape=BLOWN)),
    "Crouch": dict(Archer=dict(chest=(18, 0, 0), head=(12, 0), right=((-.75, -.55, .10), (-.60, -.68, .42), *LEVEL), left=((.70, -.55, -.40), (.50, -.80, -.30), None, None), squat=LOW),
                   Herbalist=dict(chest=(18, 0, 0), head=(-14, 0), right=((-.75, -.50, -.20), (-.60, -.78, .15), None, None), left=((.70, -.50, -.45), (.42, -.60, .68), *TRAY), squat=LOWER, cape=DRAPED)),
    "Guard": dict(Archer=dict(chest=(8, 0, 0), head=(4, 0), right=((-.70, -.60, -.25), (-.55, -.75, .38), *LEVEL), left=((.65, -.60, -.40), (.25, -.85, .45), (0, -.80, .60), None), squat=WIDE),
                  Herbalist=dict(chest=(8, 0, 0), head=(-6, 0), right=((-.65, -.60, -.35), (-.25, -.85, .45), (0, -.80, .60), None), left=((.80, -.30, -.50), (.55, -.50, .66), *TRAY), squat=EASY)),
    "Overhead": dict(Archer=dict(chest=(-5, 0, 0), head=(-4, 0), right=((-.70, -.40, .58), (-.55, -.70, .44), *LEVEL), left=((.60, -.65, .10), (.50, -.80, .25), None, None), squat=WIDE),
                     Herbalist=dict(chest=(-5, 0, 0), head=(-4, 0), right=((-.60, -.65, .10), (-.50, -.80, .25), None, None), left=((.75, -.35, .55), (.45, -.35, .82), *TRAY), squat=EASY)),
}
for k, p in enumerate(POSES.values()):
    if k > 2:                                          # room between them for spread arms
        p["Archer"]["root"], p["Herbalist"]["root"] = (-.25, 0, 0), (.25, 0, 0)
POSES["Left"]["Archer"]["via"] = dict(R=BOW_ROUND, L=BELT_ROUND)       # back out of the illustration's pose the way it went in
POSES["Left"]["Herbalist"]["via"] = dict(R=BAG_ROUND)
POSES["Raise"]["Archer"]["via"] = dict(R=BOW_ROUND)
POSES["Crouch"]["Herbalist"]["via"] = dict(R=((-.98, .15, -.15), (-.97, -.10, .05), (-.97, -.10, .05), None))


class Poser:
    def __init__(self, rig):
        self.rig, self.bones = rig, rig.pose.bones
        self.body = bpy.data.objects[rig.name + "Body"]

    def update(self):
        bpy.context.view_layer.update()

    def rest(self, name):
        return self.rig.data.bones[name].matrix_local.to_3x3()

    def turn(self, name, delta):
        """Give a bone the rotation `delta` away from its rest direction, keeping its joint."""
        pb = self.bones[name]
        m = (delta @ self.rest(name)).to_4x4()
        m.translation = pb.matrix.translation
        pb.matrix = m
        self.update()

    def direction(self, name):
        return self.rest(name) @ V((0, 1, 0))

    def swing(self, name, to):
        return self.direction(name).rotation_difference(V(to)).to_matrix()

    def framed(self, name, side, along, palm):
        """Rotation that points the bone along `along` with the palm towards `palm`."""
        def axes(a, b):
            x = V(a).normalized()
            y = (V(b) - x * V(b).dot(x)).normalized()
            return Matrix((x, y, x.cross(y))).transposed()
        rest = V((-.7071 if side == "L" else .7071, 0, -.7071))
        return axes(along, palm) @ axes(self.direction(name), rest).transposed()

    def arm(self, side, upper, fore, hand, palm):
        self.turn("UpperArm." + side, self.swing("UpperArm." + side, upper))
        first = self.swing("Forearm." + side, fore)
        if palm:                                          # half of the twist sits in the forearm
            goal = self.framed("Forearm." + side, side, fore, palm)
            first = first.to_quaternion().slerp(goal.to_quaternion(), .5).to_matrix()
        self.turn("Forearm." + side, first)
        self.turn("Hand." + side, self.framed("Hand." + side, side, hand or fore, palm) if palm else self.swing("Hand." + side, hand or fore))

    def via(self, p, at):
        """Send an arm round an obstacle: a key for that arm alone, between two poses."""
        scene.frame_set(at)
        spin = self.bones["Root"].matrix.to_3x3() @ self.rest("Root").transposed()
        for side, way in p.items():
            self.arm(side, *[None if v is None else spin @ V(v) for v in way])
            for part in ("UpperArm.", "Forearm.", "Hand."):
                self.bones[part + side].keyframe_insert("rotation_quaternion", frame=at)

    def lowest(self):
        e = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = e.to_mesh()
        low = min((e.matrix_world @ v.co).z for v in mesh.vertices)
        e.to_mesh_clear()
        return low

    def pose(self, p, at):
        for pb in self.bones:
            pb.rotation_mode, pb.matrix_basis = "QUATERNION", Matrix()
        self.update()
        spin = Matrix.Rotation(radians(p.get("root", (0, 0, 0))[2]), 3, "Z")
        if "chest" in p:
            x, y, z = (radians(a) for a in p["chest"])
            self.turn("Spine", Matrix.Rotation(z / 2, 3, "Z") @ Matrix.Rotation(y / 2, 3, "Y") @ Matrix.Rotation(x / 2, 3, "X"))
            self.turn("Chest", Matrix.Rotation(z, 3, "Z") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X"))
        pitch, yaw = p.get("head", (0, 0))
        self.turn("Head", Matrix.Rotation(radians(yaw), 3, "Z") @ Matrix.Rotation(radians(pitch), 3, "X"))
        for side, key in (("R", "right"), ("L", "left")):
            if key in p:                                  # written for the world, applied before the bear turns
                self.arm(side, *[None if v is None else spin.transposed() @ V(v) for v in p[key]])
        for side, s in (("L", 1), ("R", -1)):
            if "legs" in p:
                thigh, shin, toe = p["legs"][side]
            elif "squat" in p:
                thigh, shin = (V((v[0] * s, v[1], v[2])) for v in p["squat"])
                toe = 0
            else:
                continue
            self.turn("Thigh." + side, self.swing("Thigh." + side, thigh))
            self.turn("Shin." + side, self.swing("Shin." + side, shin))
            self.turn("Foot." + side, Matrix.Rotation(radians(toe), 3, "X"))
        for part, way in p.get("cape", {}).items():
            for sfx, sway in (("", 0), (".L", .16), (".R", -.16)):
                self.turn(part + sfx, self.swing(part + sfx, (way[0] + sway, way[1], way[2])))
        x, y, z = p.get("root", (0, 0, 0))
        self.bones["Pelvis"].matrix = Matrix.Translation((0, 0, -self.lowest())) @ self.bones["Pelvis"].matrix
        self.bones["Root"].matrix = Matrix.Translation((x, y, 0)) @ spin.to_4x4() @ self.rig.data.bones["Root"].matrix_local
        self.update()
        for pb in self.bones:
            for path in ("location", "rotation_quaternion", "scale"):
                pb.keyframe_insert(path, frame=at)


def run():
    scene.timeline_markers.clear()
    for old in [x for x in bpy.data.actions if x.name.split(".")[0] in ("Archer", "Herbalist")]:
        bpy.data.actions.remove(old)
    scene.frame_start, scene.frame_end = 1, 1 + STEP * (len(POSES) - 1)
    for name in ("Archer", "Herbalist"):
        rig = bpy.data.objects[name]
        rig.animation_data_clear()
        poser = Poser(rig)
        for i, p in enumerate(POSES.values()):
            scene.frame_set(1 + i * STEP)
            poser.pose(p[name], 1 + i * STEP)
        for i, p in enumerate(POSES.values()):
            if "via" in p[name]:
                poser.via(p[name]["via"], 1 + i * STEP - STEP // 2)
        rig.animation_data.action.name = name
    for i, label in enumerate(POSES):
        scene.timeline_markers.new(label, frame=1 + i * STEP)
    scene.frame_set(1 + STEP)


run()
