"""Write godot/Orphanode.glb and its face textures from the saved .blend. Does not save the .blend.
blender -b blender/Orphanode.blend --python-exit-code 1 -P blender/export.py"""
import shutil
from pathlib import Path

import bpy

ROOT = Path(bpy.data.filepath).resolve().parents[1]
KEEP = {"Rig", "Body", "Head", "Hand.L", "Hand.R", "Hood", "Collar", "Cape", "Clasp", "Scythe"}
bpy.context.scene.frame_set(1)
for o in list(bpy.data.objects):
    if o.name not in KEEP:  # reference drawings and cameras
        bpy.data.objects.remove(o)
for o in bpy.data.objects:
    for g in [g for g in o.vertex_groups if g.name.startswith("Part ")]:
        o.vertex_groups.remove(g)
    for key in list(o.keys()):
        del o[key]
    if o.type == "MESH":  # the baked shade travels as the active vertex colour
        o.data.color_attributes.active_color = o.data.color_attributes["Shade"]
        o.data.color_attributes.render_color_index = o.data.color_attributes.active_color_index
bones = {b.name for b in bpy.data.objects["Rig"].data.bones}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name in bones:  # Godot renames a bone that shares its name with a mesh
        stem, dot, side = o.name.partition(".")
        o.name = f"{stem}Mesh{dot}{side}"
bpy.data.objects["Rig"].animation_data.action.name = "Poses"
bpy.ops.export_scene.gltf(filepath=str(ROOT / "godot/Orphanode.glb"), export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_anim_slide_to_zero=True, export_yup=True, export_vertex_color="ACTIVE")
(ROOT / "godot/faces").mkdir(exist_ok=True)
for face in ("", "Blink", "Angry", "Hurt"):
    texture = ROOT / f"blender/textures/Orphanode{face}.png"
    if texture.exists():
        shutil.copyfile(texture, ROOT / f"godot/faces/{face or 'Base'}.png")
