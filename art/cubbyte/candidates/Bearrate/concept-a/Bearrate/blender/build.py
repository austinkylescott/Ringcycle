"""Rebuild the .blend, GLB and atlases from geometry.py, poses.py and paint.py. Blender 5.3:
blender -b -P blender/build.py            full build
blender -b -P blender/build.py -- grey    flat grey, no textures, no export"""
import sys, os, shutil
from math import cos, radians
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender")); sys.dont_write_bytecode = True
import geometry as G, poses as P
FACES = ("", "Blink", "Angry", "Hurt")
GREY = "grey" in sys.argv
if not GREY:
    import paint
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
STEP = 12                                                   # frames between key poses
CREASE = dict(head=50, nose=30, ear=40, body=48, belt=38, spike=25, limb=18, cuff=30, paw=36, claw=75, foot=20, toe=75, tooth=20, tongue=60, tail=40)   # degrees kept smooth


def link(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data); scene.collection.objects.link(o); o.parent = parent
    return o


def material(name, picture, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    node = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in node.inputs:
        node.inputs["Specular IOR Level"].default_value = .25
    if picture:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.interpolation = "Closest"; t.location = (-420, 260)
        t.image = bpy.data.images.load(str(picture), check_existing=True); m.node_tree.links.new(t.outputs[0], node.inputs["Base Color"])
    else:
        node.inputs["Base Color"].default_value = (.42, .42, .44, 1)
    return m


def normals(mesh, tags):
    """Smooth inside a plane group, hard where neighbours turn more than CREASE degrees."""
    at = [[] for _ in mesh.vertices]
    for f in mesh.polygons:
        f.use_smooth = True
        for v in f.vertices:
            at[v].append(f.index)
    out = []
    for f in mesh.polygons:
        limit = cos(radians(CREASE[tags[f.index]]))
        for v in f.vertices:
            n = sum((mesh.polygons[k].normal * mesh.polygons[k].area for k in at[v] if mesh.polygons[k].normal.dot(f.normal) >= limit), Vector())
            out.append(n.normalized() if n.length else f.normal)
    mesh.normals_split_custom_set(out)


root = link("Bearrate")
for j, name in enumerate(G.NAMES):
    b = G.build(j); rest = {n: m for n, m in b.rest.items()}
    rig = link(name, bpy.data.armatures.new(name), root); rig.location.x = P.STAND[j]
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    k = b.k; seg_of = {}
    trunk = {"Root": (0, .25), "Pelvis": (.66, .78), "Spine": (.78, .95), "Chest": (.95, 1.25), "Neck": (1.25, 1.42)}
    for bone, parent, seg in G.BONES:
        e = rig.data.edit_bones.new(bone); seg_of[bone] = seg
        if bone in trunk:
            y = {"Neck": -.02}.get(bone, 0) * k
            e.head, e.tail = (0, y, trunk[bone][0] * k), (0, y, trunk[bone][1] * k)
        else:
            m = rest[seg]; long = {"Head": -.3, "UpperArm": .2, "Forearm": .38, "Hand": .1, "Knuckles": .07, "Fingers": .16, "Thigh": .29, "Shin": .26, "Foot": .15, "Tail": .16}[bone.split(".")[0]] * k
            e.head = m[:3, 3]; e.tail = m[:3, 3] - m[:3, 2] * long; e.align_roll(Vector(-m[:3, 1]))
        if parent:
            e.parent = rig.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")

    where = [(rest[s] @ np.append(v, 1))[:3] for s, v in zip(b.seg, b.v)]
    tris = b.triangles()
    mesh = bpy.data.meshes.new(name); mesh.from_pydata([tuple(v) for v in where], [], [[b.f[i][t] for t in tri] for i, tri in tris]); mesh.update()
    skin = link(name + "Skin", mesh, rig)
    tags = [b.tag[i] for i, _ in tris]; order = list(CREASE)
    if GREY:
        mesh.materials.append(material(name, None, .9))
    else:
        files = paint.write(b, ROOT / "blender/textures")
        for title, rough in (("", .85), ("Gloss", .55)):
            mesh.materials.append(material(name + title, files["Base"], rough))
        layer = mesh.uv_layers.new(name="UVMap")
        for f, (i, tri) in zip(mesh.polygons, tris):
            f.material_index = int(b.tag[i] == "nose")
            for loop, t in zip(f.loop_indices, tri):
                u, v = b.uv[i][t]; layer.data[loop].uv = (u / paint.SIZE, 1 - v / paint.SIZE)
    part = mesh.attributes.new("part", "INT", "FACE")
    for f, tag in zip(mesh.polygons, tags):
        part.data[f.index].value = order.index(tag)
    skin["parts"] = " ".join(order)
    normals(mesh, tags)
    groups = {bone: skin.vertex_groups.new(name=bone) for bone, *_ in G.BONES}
    for i, w in enumerate(b.w):
        for bone, share in w.items():
            groups[bone].add([i], share, "REPLACE")
    skin.modifiers.new("Skin", "ARMATURE").object = rig

    keys = P.frames(b)
    restinv = {s: np.linalg.inv(m) for s, m in rest.items()}
    bones = {bone: np.array(rig.data.bones[bone].matrix_local) for bone, *_ in G.BONES}
    for i, label in enumerate(P.LABELS):
        now = keys[label]; frame = 1 + i * STEP; world = {}
        pelvis, chest = now["Torso"] @ restinv["Torso"], now["Chest"] @ restinv["Torso"]
        for bone, parent, seg in G.BONES:
            if bone == "Root":
                move = np.eye(4); move[:3, 3] = [pelvis[0, 3] if label in ("Concept", "Illustration") else 0, pelvis[1, 3] if label in ("Concept", "Illustration") else 0, 0]
            elif bone == "Pelvis":
                move = pelvis
            elif bone == "Spine":                           # halfway between hips and ribs
                half = Matrix((np.linalg.inv(pelvis) @ chest).tolist())
                loc, q, _ = half.decompose(); pivot = Vector((0, 0, .78 * k)); r = Matrix.Identity(4).to_quaternion().slerp(q, .5).to_matrix().to_4x4()
                goal = (half @ pivot).lerp(pivot, .5)
                move = pelvis @ np.array(Matrix.Translation(goal) @ r @ Matrix.Translation(-pivot))
            elif bone in ("Chest", "Neck"):
                move = chest
            else:
                move = now[seg] @ restinv[seg]
            world[bone] = move @ bones[bone]
            pb = rig.pose.bones[bone]
            base = np.linalg.inv(bones[bone]) @ (bones[parent] @ np.linalg.inv(world[parent]) if parent else np.eye(4)) @ world[bone]
            loc, q, _ = Matrix(base.tolist()).decompose()
            pb.rotation_mode = "QUATERNION"
            if i and pb.rotation_quaternion.dot(q) < 0:
                q.negate()
            pb.location, pb.rotation_quaternion = loc, q
            pb.keyframe_insert("location", frame=frame); pb.keyframe_insert("rotation_quaternion", frame=frame)
    rig.animation_data.action.name = name + "Poses"
    print(name, len(mesh.polygons), "triangles")
scene.frame_start, scene.frame_end = 1, 1 + STEP * (len(P.LABELS) - 1); scene.frame_set(1)
for i, n in enumerate(P.LABELS):
    scene.timeline_markers.new(n, frame=1 + i * STEP)
bpy.context.preferences.filepaths.save_version = 0
if not GREY:
    bpy.ops.export_scene.gltf(filepath=str(ROOT / "godot/Bearrate.glb"), export_animation_mode="SCENE", export_force_sampling=True, export_yup=True)
    (ROOT / "godot/faces").mkdir(exist_ok=True)
    for name in G.NAMES:                                    # after the export: the .blend picks its face with the rig property "expression", 0 to 3
        rig = bpy.data.objects[name]; rig["expression"] = 0; rig.id_properties_ui("expression").update(min=0, max=3, description="Base, Blink, Angry, Hurt")
        for face in FACES:
            shutil.copyfile(ROOT / f"blender/textures/{name}{face}.png", ROOT / f"godot/faces/{name}{face or 'Base'}.png")
        for m in (bpy.data.materials[name], bpy.data.materials[name + "Gloss"]):
            tree = m.node_tree; base = next(n for n in tree.nodes if n.type == "TEX_IMAGE"); target = base.outputs[0].links[0].to_socket; last = base.outputs[0]
            for i, face in enumerate(FACES[1:], 1):
                picture = tree.nodes.new("ShaderNodeTexImage"); picture.interpolation = "Closest"; picture.image = bpy.data.images.load(str(ROOT / f"blender/textures/{name}{face}.png"), check_existing=True); picture.location = (-420, 260 - 280 * i)
                mix = tree.nodes.new("ShaderNodeMixRGB"); mix.location = (-200 + 40 * i, 200); tree.links.new(last, mix.inputs[1]); tree.links.new(picture.outputs[0], mix.inputs[2]); last = mix.outputs[0]
                d = mix.inputs[0].driver_add("default_value").driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "face"; v.targets[0].id = rig; v.targets[0].data_path = '["expression"]'; d.expression = f"face == {i}"
            tree.links.new(last, target)
for img in bpy.data.images:
    if img.source == "FILE":
        img.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(Path(os.environ["GREYBLEND"]) if GREY else ROOT / "blender/Bearrate.blend"), relative_remap=True, compress=True)
