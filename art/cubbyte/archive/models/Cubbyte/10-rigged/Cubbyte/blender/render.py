S.render.engine='CYCLES';S.cycles.samples=36;S.cycles.max_bounces=1;S.cycles.use_denoising=False
prefs=B.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
S.cycles.device='GPU'
S.view_settings.view_transform='Standard'
S.world=B.data.worlds.new('Studio');S.world.use_nodes=True
S.world.node_tree.nodes['Background'].inputs[0].default_value=(.23,.245,.32,1)
S.render.film_transparent=True
cam=link('Camera',B.data.cameras.new('Camera'));S.camera=cam;cam.data.type='ORTHO'
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
for pos,power in [((-3,-4,6),310),((3,-2,3),70),((1,3,4),202)]:
 o=link('Light',B.data.lights.new('Light','AREA'));o.location=pos;o.data.energy=power;o.data.shape='DISK';o.data.size=4;aim(o,(0,0,1))
def render(path,i=0,a=0,e=5,size=800,span=2.98,split=False,focus=None):
 S.frame_set(1+i*12)
 for k,r in enumerate(rigs):
  r.location.x=(-1 if k==0 else 1)*(.554 if i in [1,2] else .711)
  for child in r.children:child.hide_render=bool(focus and k!=focus[0])
  r.rotation_euler.z=radians(a) if split else 0
 B.context.view_layer.update()
 t=V((0,0,.922))
 if focus:
  rig=rigs[focus[0]];hand=rig.pose.bones['Hand.'+focus[1]]
  t=rig.matrix_world @ hand.tail
 x=radians(0 if split else a);y=radians(e)
 cam.location=t+V((sin(x)*cos(y),-cos(x)*cos(y),sin(y)))*9;aim(cam,t);cam.data.ortho_scale=span
 S.render.resolution_x=S.render.resolution_y=size;S.render.resolution_percentage=100
 path='validation/'+path+'.png';raw=os.path.join(tempfile.gettempdir(),'cub10-%s-%s.png'%(os.getpid(),Path(path).stem));S.render.filepath=raw
 B.ops.render.render(write_still=True)
 with Image.open(raw) as source:im=source.convert('RGBA')
 os.remove(raw)
 bg=Image.new('RGB',im.size,'#243048');bg.paste(im,mask=im.getchannel('A'));temp=Path(path).with_suffix('.new.png');bg.save(temp);temp.replace(path)
render('comparisons/Concept',1,e=8,size=1254,span=2.55)
render('a-pose/Front',e=0)
for name,i,a,e,side in [('Palm',8,-12,-67,'R'),('Back',0,-76,46,'R'),('Side',8,-76,-9,'R'),('Curl',1,-22,22,'R')]:
 render('articulation/Paw'+name,i,a,e,640,.68,focus=(0,side))
render('articulation/PawJunior',1,24,17,640,.52,focus=(1,'L'))
for i in range(2,13):render('articulation/'+labels[i],i,a=30 if i>6 else 0,split=i>6,size=840)
for a,title in [(180,'Rear'),(-90,'Left'),(90,'Right'),(40,'ThreeQuarter'),(140,'BackQuarter')]:
 render('a-pose/'+title,a=a,e=0 if a%90==0 else 9,split=True)
render('a-pose/Top',e=89.99)
render('comparisons/Illustration',2,e=7,size=1254,span=2.71)
render('articulation/RaisedFront',7)
render('articulation/Overhead',13,span=3.3)
render('articulation/CrouchSide',11,a=90,split=True)
def override(kind):
 mat=B.data.materials.new(kind);mat.use_nodes=True
 tree=mat.node_tree;bs=tree.nodes.get('Principled BSDF')
 if kind=='wire':
  n=tree.nodes.new('ShaderNodeWireframe');n.use_pixel_size=True;n.inputs[0].default_value=1.3
  mix=tree.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.58,.76,.91,1);mix.inputs[2].default_value=(.004,.01,.023,1)
  tree.links.new(n.outputs[0],mix.inputs[0]);tree.links.new(mix.outputs[0],bs.inputs[0])
 if kind=='check':
  n=tree.nodes.new('ShaderNodeTexChecker');n.inputs['Scale'].default_value=32
  tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['UV'],n.inputs[0]);tree.links.new(n.outputs[0],bs.inputs[0])
 S.view_layers[0].material_override=mat
for kind,path in [('clay','Clay'),('wire','wireframe/Front'),('check','uv-checker/Front')]:
 override(kind);render(path,a=16,split=True,size=1200)
 if kind!='clay':render(path.replace('Front','Back'),a=153,split=True,size=960)
S.view_layers[0].material_override=None
for expr in ['Blink','Happy','Closed','Angry','Hurt','Open']:
 for mat in [B.data.materials['Older'],B.data.materials['Younger']]:
  node=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
  node.image=B.data.images.load(os.path.abspath('blender/textures/'+mat.name+('' if expr=='Open' else '-'+expr)+'.png'))
 render('articulation/Face'+expr,size=640)
if '--spin' in sys.argv:
 import imageio_ffmpeg as ff
 S.cycles.samples=12
 video=ff.write_frames('validation/turntable/Spin.mp4',(720,720),fps=24,quality=8)
 video.send(None)
 for i in range(120):
  render('turntable/frame%03d'%i,a=3*i,e=10,split=True,size=720)
  with Image.open('validation/turntable/frame%03d.png'%i) as frame:video.send(frame.tobytes())
 video.close()
 for i in range(120):os.remove('validation/turntable/frame%03d.png'%i)
