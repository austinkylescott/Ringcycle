"""Write godot/Orphanode.glb and the four face textures from the saved .blend. Does not save the .blend.
blender -b blender/Orphanode.blend --python-exit-code 1 -P blender/export.py"""
import shutil
from pathlib import Path
import bpy

ROOT = Path(bpy.data.filepath).resolve().parents[1]
KEEP = {"Rig", "Body", "Hand.L", "Hand.R", "Hood", "Collar", "Cape", "Clasp", "Scythe"}
bpy.context.scene.frame_set(1)
for o in list(bpy.data.objects):
    if o.name not in KEEP:                           # reference drawings and cameras
        bpy.data.objects.remove(o)
for o in bpy.data.objects:
    for g in [g for g in o.vertex_groups if g.name.startswith("Part ")]:
        o.vertex_groups.remove(g)
    for key in [k for k in o.keys() if k in ("mark", "charts", "nose_short")]:
        del o[key]
tree = bpy.data.materials["Body"].node_tree          # the expression switch is for Blender only
shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
tree.links.new(tree.nodes["Atlas"].outputs["Color"], shader.inputs["Base Color"])
(ROOT / "godot/faces").mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(ROOT / "godot/Orphanode.glb"), export_animation_mode="ACTIONS", export_force_sampling=True, export_anim_slide_to_zero=True, export_yup=True)
for face in ("", "Blink", "Angry", "Hurt"):
    shutil.copyfile(ROOT / f"blender/textures/Body{face}.png", ROOT / f"godot/faces/{face or 'Base'}.png")
