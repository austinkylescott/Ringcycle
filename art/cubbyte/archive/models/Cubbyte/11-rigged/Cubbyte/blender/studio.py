"""Shared camera and light set-up, executed inside build.py or on the saved .blend."""
import bpy as B, os, sys, json, tempfile
from math import *
from mathutils import Vector as V
from PIL import Image
S=B.context.scene
if 'rigs' not in globals():rigs=[B.data.objects[n] for n in ('Older','Younger')]
CAM=json.load(open('blender/fit/parts.json'))
def gpu(samples):
 S.render.engine='CYCLES';S.cycles.samples=samples;S.cycles.max_bounces=1;S.cycles.use_denoising=False
 try:
  prefs=B.context.preferences.addons['cycles'].preferences
  for kind in ('OPTIX','CUDA'):
   prefs.compute_device_type=kind;prefs.get_devices()
   if any(d.type==kind for d in prefs.devices):
    for d in prefs.devices:d.use=d.type==kind
    S.cycles.device='GPU';break
 except TypeError:S.cycles.device='CPU'
S.view_settings.view_transform='Standard';S.render.film_transparent=True;S.render.filter_size=.8
S.world=B.data.worlds.new('Studio');S.world.use_nodes=True
RIGS={'v10':dict(world=(.23,.245,.32,1),lights=[((-3,-4,6),310,4),((3,-2,3),70,4),((1,3,4),202,4)]),
      # Directions and balance from fit/light.py: frontal key 51 degrees up, weak top light, low ambient.
      'concept':dict(shadow=False,world=(.2,.205,.23,1),lights=[((-.2,-5,6.9),590,2.6),((0,2.4,7),150,3)])}
lamps=[]
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(kind):
 for o in lamps:B.data.objects.remove(o)
 lamps.clear();r=RIGS[kind];S.world.node_tree.nodes['Background'].inputs[0].default_value=r['world']
 for pos,power,size in r['lights']:
  o=B.data.objects.new('Light',B.data.lights.new('Light','AREA'));S.collection.objects.link(o);o.location=pos;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.use_shadow=r.get('shadow',True);aim(o,(0,0,1));lamps.append(o)
cam=B.data.objects.new('Camera',B.data.cameras.new('Camera'));S.collection.objects.link(cam);S.camera=cam
def shoot(path,size,bg='#243048'):
 S.render.resolution_x=S.render.resolution_y=size;S.render.resolution_percentage=100
 raw=os.path.join(tempfile.gettempdir(),'cubfid-%s.png'%os.getpid());S.render.filepath=raw;B.ops.render.render(write_still=True)
 with Image.open(raw) as src:im=src.convert('RGBA')
 os.remove(raw);out=Image.new('RGB',im.size,bg);out.paste(im,mask=im.getchannel('A'));Path(path).parent.mkdir(parents=True,exist_ok=True)
 tmp=Path(path).with_suffix('.new.png');out.save(tmp);tmp.replace(path);return im
def place(spread=.711,turn=0,only=None):
 for k,r in enumerate(rigs):
  r.location=((-1 if k==0 else 1)*spread,0,0);r.rotation_euler.z=radians(turn)
  for c in r.children:c.hide_render=only is not None and only!=k
def concept(path,size=1254):
 """The solved concept camera: same lens, position and brother placement."""
 S.frame_set(13);place()
 for r in rigs:r.location=(*CAM['parts']['Body.'+r.name][:2],0)
 c=CAM['camera'];cam.data.type='PERSP';cam.data.sensor_width=36;cam.data.lens=c['focal']/1254*36
 cam.location=c['position'];cam.rotation_euler=(radians(90-c['elevation']),0,0);B.context.view_layer.update()
 return shoot(path,size)
def ortho(path,frame=0,a=0,e=5,size=800,span=2.98,spin=False,only=None,target=(0,0,.922),spread=.711):
 """a: azimuth. spin turns the brothers in place instead of orbiting the camera."""
 S.frame_set(1+frame*12);place(spread,a if spin else 0,only);B.context.view_layer.update()
 t=V(target) if not callable(target) else target();x=radians(0 if spin else a);y=radians(e);cam.data.type='ORTHO'
 cam.location=t+V((sin(x)*cos(y),-cos(x)*cos(y),sin(y)))*9;aim(cam,t);cam.data.ortho_scale=span;return shoot(path,size)
def flat(path,kind,frame=None):
 """Data passes from the solved camera: 'normal' (world normals), 'albedo', 'part' (region id) or 'clay'."""
 mats=[(l,l.material) for o in S.objects if o.type=='MESH' for l in o.material_slots];s=S.cycles.samples;vt=S.view_settings.view_transform
 for o,m0 in mats:
  if kind=='clay':
   m=B.data.materials.new('clay');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.42,.42,.44,1);b.inputs['Roughness'].default_value=.9
  else:
   m=B.data.materials.new(kind);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],out.inputs[0])
   if kind=='normal':
    g=nt.nodes.new('ShaderNodeNewGeometry');a=nt.nodes.new('ShaderNodeVectorMath');a.operation='MULTIPLY_ADD';a.inputs[1].default_value=(.5,)*3;a.inputs[2].default_value=(.5,)*3;nt.links.new(g.outputs['Normal'],a.inputs[0]);nt.links.new(a.outputs[0],e.inputs[0])
   elif kind=='albedo':
    t=nt.nodes.new('ShaderNodeTexImage');t.interpolation='Closest';t.image=[n for n in m0.node_tree.nodes if n.type=='TEX_IMAGE'][0].image;nt.links.new(t.outputs[0],e.inputs[0])
  o.material=m
 if kind!='clay':S.cycles.samples=8 if kind=='albedo' else 1
 S.view_settings.view_transform='Raw' if kind=='normal' else 'Standard'
 im=concept(path) if frame is None else None
 for o,m0 in mats:o.material=m0
 S.cycles.samples=s;S.view_settings.view_transform=vt;return im
