"""Write godot/Bearchive.glb and the face textures from the saved .blend. Does not save the .blend.
blender -b blender/Bearchive.blend --python-exit-code 1 -P blender/export.py"""
import shutil
from pathlib import Path
import bpy

ROOT = Path(bpy.data.filepath).resolve().parents[1]
RIGS = {"Archer": ("Bow", "Grip.R"), "Herbalist": ("Flask", "Grip.L")}       # each rig, the thing its hand can let go of, and the bone that holds it
scene = bpy.context.scene
scene.frame_set(1)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT") or o.type == "EMPTY" and o.name != "Bearchive":
        bpy.data.objects.remove(o)
for who, (prop, grip) in RIGS.items():
    rig, o = bpy.data.objects[who], bpy.data.objects[prop]
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    place = o.matrix_world.copy()
    o.modifiers.clear()
    o.vertex_groups.clear()
    o.parent, o.parent_type, o.parent_bone = rig, "BONE", grip      # hangs on its bone as an object of its own
    bpy.context.view_layer.update()
    o.matrix_world = place
    rig.data.pose_position = "POSE"
for o in bpy.data.objects:
    for g in [g for g in o.vertex_groups if g.name.startswith("Part ")]:
        o.vertex_groups.remove(g)
for who in RIGS:
    tree = bpy.data.materials[who + "Body"].node_tree               # the expression switch is for Blender only
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tree.links.new(tree.nodes["Atlas"].outputs["Color"], shader.inputs["Base Color"])
(ROOT / "godot/faces").mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(ROOT / "godot/Bearchive.glb"), export_animation_mode="ACTIONS", export_force_sampling=True, export_anim_slide_to_zero=True, export_yup=True)
for who in RIGS:
    for face in ("", "Blink", "Angry", "Hurt"):
        source = ROOT / f"blender/textures/{who}Body{face}.png"
        if source.exists():
            shutil.copyfile(source, ROOT / f"godot/faces/{who}{face or 'Base'}.png")
