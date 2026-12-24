"""Run with blender -b --factory-startup --python-exit-code 1 -P scripts/test_character_views.py."""
from pathlib import Path
import runpy

import bpy

views = runpy.run_path(str(Path(__file__).with_name("character_views.py")))


def shown(tone):
    """How bright a cube with a plain texture of this tone looks from the front."""
    cube = bpy.data.objects["Cube"]
    image = bpy.data.images.new("Paint", 4, 4)
    image.pixels.foreach_set([tone, tone, tone, 1] * 16)
    paint = bpy.data.materials.new("Paint")
    paint.use_nodes = True
    node = paint.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    paint.node_tree.nodes.active = node
    cube.data.materials.clear()
    cube.data.materials.append(paint)
    with views["Stage"](["Cube"], "texture") as stage:
        stage.orbit(0, 3)
        return float(views["flat"](stage.shoot(64, 64))[32, 32].mean())


white, grey = shown(1), shown(.55)
print(f"white shows as {white:.2f}, grey as {grey:.2f}")
assert white > .8, "White paint must look white"
assert .4 < grey < .7, "Mid grey paint must stay mid grey"
print("PASSED")
