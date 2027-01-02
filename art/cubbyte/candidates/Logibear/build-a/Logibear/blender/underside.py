from pathlib import Path
import bpy,runpy,numpy as np
from mathutils import Vector
P=Path(bpy.data.filepath).parents[1]
repo=next(d for d in P.parents if (d/'project.godot').exists())
v=runpy.run_path(str(repo/'scripts/character_views.py'))
def shot(turn,rise,span,size,centre):
    with v['Stage'](None,'texture',None) as scene:
        scene.centre=Vector(centre)
        scene.orbit(turn,rise,span)
        return v['flat'](scene.shoot(size,size))
v['save'](P/'validation/Underside.png',np.hstack([shot(t,rise,2.2,500,(0,0,.42)) for t,rise in [(0,-50),(180,-40),(0,-90)]]))
print('flat faces:',sum(not f.use_smooth for o in bpy.context.scene.objects if o.type=="MESH" for f in o.data.polygons))
