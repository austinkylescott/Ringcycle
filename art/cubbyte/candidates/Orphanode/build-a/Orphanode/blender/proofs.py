from pathlib import Path
import bpy,runpy,numpy as np
from mathutils import Vector
P=Path(bpy.data.filepath).parents[1]
out=P/'validation'
v=runpy.run_path(str(next(p for p in P.parents if (p/'project.godot').exists())/'scripts/character_views.py'))
with v['Stage'](None,'texture') as s:
    def shot(a,e,span,size,z,x=0,y=0):
        s.centre=Vector((x,y,z))
        s.orbit(a,e,span)
        return v['flat'](s.shoot(size,size))
    v['save'](out/'Match.png',np.hstack([v['fit'](v['flat'](v['load'](next((P/'references').glob('*.png')))),800,800),shot(25,6,2.93,800,1.32,-.09)]))
    for o in s.made:
        if any(m.name.startswith('Part Shaft') for m in o.vertex_groups):o.hide_render=True
    v['save'](out/'Faces.png',np.hstack([shot(a,3,1.15,480,1.84,y=-.04) for a in (0,38,90)]))
v['sheet'](out/'Views.png',look='texture',size=420)
