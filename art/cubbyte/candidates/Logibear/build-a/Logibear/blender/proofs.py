import bpy,runpy,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
P=Path(bpy.data.filepath).parents[1]
assert P.name=='Logibear'
repo=next(d for d in P.parents if (d/'project.godot').exists())
tool=lambda n:runpy.run_path(str(repo/'scripts'/('character_'+n+'.py')))
lock=tool('lock')
L=P/'validation/locks'
S=bpy.context.scene
O=bpy.data.objects
assert hashlib.sha256((P/'blender/textures/Logibear.png').read_bytes()).hexdigest()=='411dae79c586e98604ec62596be30ca6bef5b6cf07ead3b0bb81da604bc62436'
import numpy as np
v=tool('views')
out=P/'validation'
lock['verify'](L)
S.frame_set(0)
art=next((P/'references').glob('*.png'))
tool('paint')['pins'](out/'Pins.png',art,holes=[(421,254),(810,257),(604,1073),(625,150),(248,350),(976,370)])
def shot(frame,turn,rise,span,size,centre,eye=0):
    with v['Stage'](None,'texture',frame) as scene:
        # Shift the temporary proof copy only.
        if eye:
            m=next(o.data for o in scene.made if len(o.data.materials)==2)
            for f in m.polygons:
                if f.material_index==1:
                    for i in f.loop_indices:m.uv_layers['Atlas'].data[i].uv.x+=eye/4
            m.update()
        scene.centre=Vector(centre)
        scene.orbit(turn,rise,span)
        return v['flat'](scene.shoot(size,size))
art=v['flat'](v['load'](art))
v['save'](out/'Illustration.png',np.hstack([v['fit'](art,850,850),shot(24,-3,-11,3.57,850,(0,0,1.39))]))
v['save'](out/'Faces.png',np.vstack([np.hstack([shot(0,t,2,1.78,400,(0,-.29,2.30),eye) for t in (0,90,-45)]) for eye in range(4)]))
v['save'](out/'LevelHead.png',shot(0,0,35,1.85,480,(0,-.29,2.30)))
v['sheet'](str(out/'Views.png'),look='texture',frame=0)
atlas=v['flat'](v['load'](P/'blender/textures/Logibear.png'))
v['save'](out/'EyeFrames.png',np.repeat(np.repeat(atlas[112:128],8,0),8,1))
for script in ['sheet','underside']:runpy.run_path(str(P/'blender'/(script+'.py')))
lock['verify'](L)
S.frame_set(24)