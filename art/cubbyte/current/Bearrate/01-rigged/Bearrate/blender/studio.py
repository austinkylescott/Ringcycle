"""Cameras, lights and passes shared by the renders. Import from a script run on the saved .blend."""
import json, os, sys
from math import atan, cos, degrees, radians, sin
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
FIT = json.loads((ROOT / "blender/fit/fit.json").read_text())["camera"]
LABELS = "Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead".split()
scene = bpy.context.scene
rigs = [bpy.data.objects[n] for n in ("Older", "Younger")]
STAND = [r.location.x for r in rigs]
# light name -> world colour and suns: (direction to the light, strength, casts shadow)
LIGHTS = {"concept": dict(world=(.17, .17, .17), suns=[((-.35, -.25, .9), 2.1, True), ((0, -.95, .3), 1.4, True)]),
          "inspect": dict(world=(.34, .35, .40), suns=[((-.5, -.7, .8), 2.3, True), ((.8, -.3, .4), .7, False), ((.2, .9, .6), 1.1, False)])}


def gpu(samples):
    scene.render.engine = "CYCLES"; scene.cycles.samples = samples; scene.cycles.max_bounces = 1; scene.cycles.use_denoising = False
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind; prefs.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return


scene.view_settings.view_transform = "Standard"; scene.render.film_transparent = True; scene.render.filter_size = .8
scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGBA"
scene.world = bpy.data.worlds.new("Studio"); scene.world.use_nodes = True
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); scene.collection.objects.link(cam); scene.camera = cam
lamps = []


def light(kind):
    for o in lamps:
        bpy.data.objects.remove(o)
    lamps.clear(); r = LIGHTS[kind]
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*r["world"], 1)
    for way, power, shadow in r["suns"]:
        o = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); scene.collection.objects.link(o)
        o.data.energy = power; o.data.angle = radians(4); o.data.use_shadow = shadow
        o.rotation_euler = Vector(way).to_track_quat("Z", "Y").to_euler(); lamps.append(o)


def shoot(path, size):
    scene.render.resolution_x = scene.render.resolution_y = size; scene.render.resolution_percentage = 100
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)


def solo(only=None):
    for i, r in enumerate(rigs):
        for c in r.children:
            c.hide_render = only is not None and only != i


def concept(path, frame=1, size=1254):
    """The solved concept camera."""
    scene.frame_set(1 + 12 * frame); solo()
    for r, x in zip(rigs, STAND):
        r.location.x, r.rotation_euler.z = x, 0
    cam.data.type = "PERSP"; cam.data.sensor_width = 36; cam.data.lens = FIT["focal"] / 1254 * 36; cam.data.clip_end = 100
    right, down, ahead = (Vector(v) for v in FIT["view"])
    m = Matrix((right, -down, -ahead)).transposed().to_4x4(); m.translation = FIT["position"]; cam.matrix_world = m
    bpy.context.view_layer.update(); shoot(path, size)


def ortho(path, frame=0, a=0, e=5, size=700, span=2.7, only=None, target=(0, 0, .85), spread=.62):
    """a: turn both bodies in place by this azimuth, so neither hides the other."""
    scene.frame_set(1 + 12 * frame); solo(only)
    for i, r in enumerate(rigs):
        r.location.x = (0 if only is not None else (-spread, spread)[i]); r.rotation_euler.z = radians(-a)
    bpy.context.view_layer.update()
    t = Vector(target() if callable(target) else target); y = radians(e)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = span; cam.data.clip_end = 100
    cam.location = t + Vector((0, -cos(y), sin(y))) * 9; cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    shoot(path, size)


def override(kind):
    m = bpy.data.materials.new(kind); m.use_nodes = True; tree = m.node_tree; bs = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Roughness"].default_value = .9; bs.inputs["Base Color"].default_value = (.42, .42, .44, 1)
    if kind == "wire":
        n = tree.nodes.new("ShaderNodeWireframe"); n.use_pixel_size = True; n.inputs[0].default_value = 1.3
        mix = tree.nodes.new("ShaderNodeMixRGB"); mix.inputs[1].default_value = (.58, .76, .91, 1); mix.inputs[2].default_value = (.004, .01, .023, 1)
        tree.links.new(n.outputs[0], mix.inputs[0]); tree.links.new(mix.outputs[0], bs.inputs[0])
    if kind == "checker":
        n = tree.nodes.new("ShaderNodeTexChecker"); n.inputs["Scale"].default_value = 64
        tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["UV"], n.inputs[0]); tree.links.new(n.outputs[0], bs.inputs[0])
    if kind == "normal":
        out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"); g = tree.nodes.new("ShaderNodeNewGeometry"); e = tree.nodes.new("ShaderNodeEmission")
        v = tree.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = v.inputs[2].default_value = (.5,) * 3
        tree.links.new(g.outputs["Normal"], v.inputs[0]); tree.links.new(v.outputs[0], e.inputs[0]); tree.links.new(e.outputs[0], out.inputs[0])
    scene.view_layers[0].material_override = m


def clear():
    scene.view_layers[0].material_override = None


def albedo(path):
    """The atlas with no light, from the solved camera."""
    swap = []
    for m in {s.material for r in rigs for c in r.children for s in c.material_slots}:
        tree = m.node_tree; out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket
        bs = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"); e = tree.nodes.new("ShaderNodeEmission")
        tree.links.new(bs.inputs["Base Color"].links[0].from_socket, e.inputs[0]); tree.links.new(e.outputs[0], out.inputs[0]); swap.append((tree, out, old, e))
    concept(path)
    for tree, out, old, e in swap:
        tree.links.new(old, out.inputs[0]); tree.nodes.remove(e)
