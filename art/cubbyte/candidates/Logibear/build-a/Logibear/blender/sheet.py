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
marks=sorted(m.frame for m in S.timeline_markers)
def shot(f,t=15,r=7,size=400,span=4.8):
    with v['Stage'](None,'texture',f) as scene:
        scene.centre=Vector((.08,-.24,1.56))
        scene.orbit(t,r,span)
        return v['flat'](scene.shoot(size,size))
def grid(frames,turn):
    return np.vstack([np.hstack([shot(f,turn) for f in frames[i:i+4]]) for i in (0,4)])
v['save'](P/'validation/Poses.png',grid(marks,12))
import tempfile
v['save'](Path(tempfile.gettempdir())/'LogibearBetween.png',grid([f+12 for f in marks],-32))
S.frame_set(0)