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
paint=tool('paint')
for key in ('Shape','Paint','Pose'):
    if (L/(key+'.json')).exists():lock['verify'](L/(key+'.json'))
S.frame_set(0)
glb=P/'godot/Logibear.glb'
paint['export'](glb)
# Blender exports a texture record per material even when both use the same sampler and image.
import struct,json
data=glb.read_bytes()
length=struct.unpack_from('<I',data,12)[0]
doc=json.loads(data[20:20+length])
assert len(doc['images'])==1 and all(t==doc['textures'][0] for t in doc['textures'])
if len(doc['textures'])>1:
    doc['textures']=doc['textures'][:1]
    for material in doc['materials']:
        material['pbrMetallicRoughness']['baseColorTexture']['index']=0
    encoded=json.dumps(doc,separators=(',',':')).encode()
    encoded+=b' '*(-len(encoded)%4)
    binary=data[20+length:]
    glb.write_bytes(data[:8]+struct.pack('<II',20+len(encoded)+len(binary),len(encoded))+b'JSON'+encoded+binary)

print('clips',[(a['name'],len(a['channels'])) for a in doc['animations']])
for key in ('Shape','Paint','Pose'):
    if (L/(key+'.json')).exists():lock['verify'](L/(key+'.json'))
S.frame_set(24)
bpy.ops.wm.save_mainfile()