"""All validation renders, from the saved .blend. Groups are independent and may run at the same time:
blender -b blender/Cubbyte.blend -P blender/render.py -- match|views|poses|close|spin [more groups]"""
import bpy as B, sys, os, tempfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1]);sys.path[:0]=[tempfile.gettempdir()+'/cubtools']
exec(Path('blender/studio.py').read_text())
LABELS='Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead'.split()
groups=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
O=lambda n:'validation/'+n+'.png'
def override(kind):
 mat=B.data.materials.new(kind);mat.use_nodes=True;tree=mat.node_tree;bs=tree.nodes['Principled BSDF'];bs.inputs['Roughness'].default_value=.9
 if kind=='wire':
  n=tree.nodes.new('ShaderNodeWireframe');n.use_pixel_size=True;n.inputs[0].default_value=1.3
  mix=tree.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.58,.76,.91,1);mix.inputs[2].default_value=(.004,.01,.023,1)
  tree.links.new(n.outputs[0],mix.inputs[0]);tree.links.new(mix.outputs[0],bs.inputs[0])
 if kind=='check':
  n=tree.nodes.new('ShaderNodeTexChecker');n.inputs['Scale'].default_value=64
  tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['UV'],n.inputs[0]);tree.links.new(n.outputs[0],bs.inputs[0])
 S.view_layers[0].material_override=mat
def clear():S.view_layers[0].material_override=None
def joint(k,name,end=False):
 def at():
  p=rigs[k].pose.bones[name];return rigs[k].matrix_world@(p.tail if end else p.head)
 return at
if 'match' in groups:
 gpu(96);light('concept');concept(O('comparisons/Concept'))
 light('v10');concept(O('comparisons/Concept-v10-light'))
 light('concept');ortho(O('comparisons/Illustration'),2,e=7,size=1254,span=2.71,spread=.554)
 S.cycles.samples=32;flat(O('comparisons/pass/Clay'),'clay');flat(O('comparisons/pass/Normals'),'normal');flat(O('comparisons/pass/Albedo'),'albedo')
 override('wire');concept(O('comparisons/pass/Wire'));clear()
if 'views' in groups:
 gpu(36);light('v10');ortho(O('a-pose/Front'),e=0)
 for a,t in [(180,'Rear'),(-90,'Left'),(90,'Right'),(40,'ThreeQuarter'),(140,'BackQuarter')]:ortho(O('a-pose/'+t),a=a,e=0 if a%90==0 else 9,spin=True)
 ortho(O('a-pose/Top'),e=89.99);ortho(O('a-pose/Elevated'),a=30,e=45,spin=True);ortho(O('a-pose/Underside'),a=30,e=-50,spin=True)
 for kind,path in [('clay','Clay'),('wire','wireframe/Front'),('check','uv-checker/Front')]:
  override(kind);ortho(O(path),a=16,spin=True,size=1200)
  if kind!='clay':ortho(O(path.replace('Front','Back')),a=153,spin=True,size=960)
 clear()
if 'poses' in groups:
 gpu(36);light('v10')
 for i in range(2,14):ortho(O('articulation/'+LABELS[i]),i,a=30 if i>6 else 0,spin=i>6,size=840,span=3.3 if i==13 else 2.98)
 ortho(O('articulation/RaisedFront'),7);ortho(O('articulation/CrouchSide'),11,a=90,spin=True)
 for expr in ['Blink','Happy','Closed','Angry','Hurt','Open']:
  for r in rigs:r['expression']=['Open','Blink','Happy','Closed','Angry','Hurt'].index(expr);r.update_tag()
  S.frame_set(2)
  ortho(O('articulation/Face'+expr),size=640,span=2.5,target=(0,0,1.2))
if 'close' in groups:
 gpu(40);light('v10')
 for k,b in enumerate(('Older','Younger')):
  s=[1,.76][k];head=(-.711 if not k else .711,0,1.47*s)
  for n,a,e in [('Front',0,0),('Left',-90,0),('Right',90,0),('ObliqueL',-45,8),('ObliqueR',45,8),('Rear',180,0),('Above',20,50),('Below',20,-45)]:ortho(O(f'close/{b}-Head{n}'),a=a,e=e,size=480,span=1.3*s,only=k,target=head)
  for n,f,a,e,z in [('Knuckle',1,8,20,.6),('Palm',8,-12,-67,.6),('Back',0,-76,46,.6),('Side',8,-76,-9,.62),('Wrist',9,60,10,.7),('Tips',8,0,0,.5)]:ortho(O(f'close/{b}-Paw{n}'),f,a=a,e=e,size=480,span=z*s,only=k,target=joint(k,'Hand.R' if n!='Wrist' else 'Hand.L',n!='Wrist'))
  for n,a,e in [('Front',0,8),('Side',-90,4),('Quarter',-40,30),('Sole',0,-80),('Heel',160,12)]:ortho(O(f'close/{b}-Foot{n}'),0,a=a,e=e,size=480,span=.62*s,only=k,target=joint(k,'Foot.R',True))
if 'spin' in groups:
 import imageio_ffmpeg as ff
 gpu(12);light('v10');Path('validation/turntable').mkdir(exist_ok=True)
 v=ff.write_frames('validation/turntable/Spin.mp4',(720,720),fps=24,quality=8);v.send(None);tmp=os.path.join(tempfile.gettempdir(),'cubfid-spin-%s.png'%os.getpid())
 for i in range(120):
  ortho(tmp,a=3*i,e=10,spin=True,size=720)
  with Image.open(tmp) as f:v.send(f.convert('RGB').tobytes())
 v.close();os.remove(tmp)
