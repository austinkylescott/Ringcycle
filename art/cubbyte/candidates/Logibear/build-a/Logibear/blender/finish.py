from mathutils import Vector
from pathlib import Path
import bpy,runpy
P=Path(bpy.data.filepath).parents[1]
repo=next(d for d in P.parents if (d/'project.godot').exists())
lock=runpy.run_path(str(repo/'scripts/character_lock.py'))
approved=P/'validation/locks/EyesArch.json'
assert P.name=='Logibear' and not (P/'validation/locks/Shape.json').exists()
paint=runpy.run_path(str(repo/'scripts/character_paint.py'))
tex=P/'blender/textures/Logibear.png'
art=next((P/'references').glob('*.png'))
if not approved.exists():lock['lock'](approved,parts=['all'])
lock['verify'](approved)
tiles=runpy.run_path(str(P/'blender/layout.py'))['tiles']
for o in bpy.context.scene.objects:
    if o.type!='MESH':continue
    m=o.data
    layer=m.uv_layers['Atlas'].data
    layer.foreach_set('uv',list(o['draft_uv']))
    for f in m.polygons:
        pts=[(layer[i].uv.x*256,(1-layer[i].uv.y)*128) for i in f.loop_indices]
        u=sum(q[0] for q in pts)/len(pts)
        v=sum(q[1] for q in pts)/len(pts)
        for (x,y,w,h),(a,b,c,d) in tiles:
            if x<=u<x+w and y<=v<y+h:
                for i,(s,t) in zip(f.loop_indices,pts):
                    U=a+min(c-.5,max(.5,(s-x)*c/w))
                    V=b+min(d-.5,max(.5,(t-y)*d/h))
                    if x==0 and w==88:
                        U=min(79.5,max(.5,s-4))
                    if o.name=='Skull' and x==17:
                        # Ease the outer corner toward level as the game camera looks down.
                        V=max(b+.45,V-.52*max(0,(abs(U-32)-10)/22))
                    if o.name=='Tail':
                        pt=m.vertices[m.loops[i].vertex_index].co
                        U,V=156+pt.x*22,103-(pt.z-.735)*28
                    if o.name=='Skull' and x==88 and f.index<40:
                        pt=m.vertices[m.loops[i].vertex_index].co
                        U=max(238.5,min(255.5,247-pt.x*38))
                    if o.name=='Skull' and 40<=f.index<50:
                        pt=m.vertices[m.loops[i].vertex_index].co
                        U,V=40+pt.x*91,80.5
                    layer[i].uv=(U/256,1-V/128)
                break
paint['pins'](P/'validation/Pins.png',art,holes=[(421,254),(810,257),(604,1073),(625,150),(248,350),(976,370)])
paint['bake'](tex,art,touch=tex.with_name('Touch.png'),colours=126,holes=[(421,254),(810,257),(604,1073),(625,150),(248,350),(976,370)])
m=paint['material']('Logibear',tex)
m.use_backface_culling=False
skull=bpy.data.objects['Skull'].data
eyes=bpy.data.materials.get('Eyes') or m.copy()
eyes.name='Eyes'
skull.materials.append(eyes)
for f in skull.polygons:
    f.material_index=int(f.index in (11,12,13,21,22,23))
bpy.context.view_layer.update()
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
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.shading.type='SOLID'
        space.shading.color_type='TEXTURE'
        space.shading.show_specular_highlight=False
        space.overlay.show_overlays=False
        view=space.region_3d
        view.view_perspective='ORTHO'
        view.view_rotation=Vector((-.22,1,-.09)).to_track_quat('-Z','Y')
        view.view_location=(0,0,1.51)
        view.view_distance=4.5
bpy.context.scene['draft']=True
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()