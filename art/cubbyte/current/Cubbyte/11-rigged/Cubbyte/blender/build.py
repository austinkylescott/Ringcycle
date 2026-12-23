"""Cubbyte / PS1 fidelity candidate. Rebuilds the .blend, GLB and textures from geometry.py, paint.py
and the solved concept data in fit/. Blender 5.3: blender -b -P blender/build.py [-- --study OUT [--quick]]
Then run render.py, check.py and proofs.py."""
import bpy as B, bmesh, os, sys, tempfile, json
from math import *
from mathutils import Vector as V, Quaternion as Q, Matrix
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
sys.path[:0]=[tempfile.gettempdir()+'/cubtools',os.path.abspath('blender')]
sys.dont_write_bytecode=True
import geometry as G, paint
B.ops.wm.read_factory_settings(use_empty=True)
S=B.context.scene
def link(name,data=None,parent=None):
 o=B.data.objects.new(name,data);S.collection.objects.link(o);o.parent=parent;return o
root=link('Cubbyte')
CREASE=dict(head=80,muzzle=180,nose=50,ear=45,hair=20,limb=34,fist=180,foot=58,claw=180,toe=62,body=40,metal=40,mouth=30,fang=30)
for q in os.environ.get('CUB_CREASE','').split():      # prototype switch, e.g. all=0 (flat), all=180 (smooth), fist=30
 if q.startswith('all='):CREASE=dict.fromkeys(CREASE,float(q[4:]))
 else:CREASE[q.split('=')[0]]=float(q.split('=')[1])
def material():
 for expr in ['Open','Blink','Happy','Closed','Angry','Hurt']:
  path=os.path.abspath('blender/textures/'+name+('' if expr=='Open' else '-'+expr)+'.png')
  if '--study' not in sys.argv or expr=='Open':paint.atlas(j,expr).save(path)
 mat=B.data.materials.new(name);mat.use_nodes=True
 nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.86
 tex=nt.nodes.new('ShaderNodeTexImage');tex.location=(-450,260);tex.image=B.data.images.load(os.path.abspath('blender/textures/'+name+'.png'));tex.interpolation='Closest'
 nt.links.new(tex.outputs[0],bs.inputs['Base Color']);gl=mat.copy();gl.name=name+'Gloss'      # same atlas; only the nose is polished
 [n for n in gl.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Roughness'].default_value=.34;return mat,gl
def shading(mesh,tags):
 """Gouraud within a plane group, a hard edge where neighbouring faces turn more than CREASE degrees."""
 at=[[] for v in mesh.vertices]
 for f in mesh.polygons:
  f.use_smooth=True
  for v in f.vertices:at[v].append(f.index)
 normals=[]
 for f in mesh.polygons:
  c=cos(radians(CREASE[tags[f.index]]))
  for v in f.vertices:
   n=V()
   for k in at[v]:
    g=mesh.polygons[k]
    if tags[k]==tags[f.index] and g.normal.dot(f.normal)>=c:n+=g.normal*g.area
   normals.append(n.normalized() if n.length else f.normal)
 mesh.normals_split_custom_set(normals)
def bone(n,a,b,p=None):
 e=rig.data.edit_bones.new(n);e.head=a;e.tail=b
 if p:e.parent=rig.data.edit_bones[p]
def pose(frame):
 def rot(n,q):
  pb=rig.pose.bones[n];r=pb.bone.matrix_local.to_quaternion();pb.rotation_quaternion=r.inverted()@q@r
 def R(x=0,y=0,z=0):return Q((0,0,1),radians(z))@Q((0,1,0),radians(y))@Q((1,0,0),radians(x))
 for pb in rig.pose.bones:pb.rotation_quaternion=Q();pb.scale=(1,1,1);pb.location=(0,0,0)
 def shift(z):rig.pose.bones['Root'].location=(0,z,0)
 if frame in [1,2]:
  if j and frame==1:
   rot('Head',R(-11,6,-32))
   rig.pose.bones['Neck'].location=(.032,-.012,0)
  else:
   rot('Head',R(-12 if j else -2,11 if j else 12,-30 if j else 31))
  rot('Chest',R(3,(-6 if j else 5) if frame==2 else 0,0))
  if frame==2:shift(.055 if not j else .02)
 if 3<=frame<=6:rot('Head',[R(z=52),R(z=-52),R(-24),R(21)][frame-3])
 for s in [-1,1]:
  suf='.L' if s>0 else '.R'
  def arm(u,v,twist=0):
   q=V((s,0,-.71)).rotation_difference(V(u))
   r=V((s,0,-.71)).rotation_difference(V(v))
   rot('UpperArm'+suf,q);rot('Forearm'+suf,q.inverted()@r)
   palm_rotation=R(0,-s*degrees(atan(.71)),-s*90)
   roll=(14 if not j else -6) if frame in (1,2) else 0
   pitch=-8 if frame==1 and (j or s<0) else 0
   rot('Hand'+suf,r.inverted()@R(pitch,s*roll,-s*twist)@palm_rotation)
  if frame in [1,2]:
   high=j or s<0
   if j and frame==1:
    arm((s,-.32,-.35),(s*1.08,-1,.92),-3)
   else:
    arm((s*.88,-.465,-.014 if high else -.84),(s*(.68 if j else .49),-1,1.34 if high else -.15),5 if j else 10)
   rot('Foot'+suf,R(z=19*s))
   if frame==2:
    rot('Foot'+suf,R(20 if s<0 else 0,z=12*s))
    rot('Thigh'+suf,R(-59 if s<0 else 24));rot('Shin'+suf,R(25 if s<0 else 30))
  if frame in [7,13]:
   arm((s*.99,-.21,.61),(s*.25,-.09,1))
   pb=rig.pose.bones['UpperArm'+suf]
   pb.location=pb.bone.matrix_local.to_quaternion().inverted()@V((.065*s,-.044,.087))
   rot('Hand'+suf,Q())
   # Optional exaggerated overhead stress pose after the normal range.
   if frame==13:
    q_arm=V((s,0,-.71)).rotation_difference(V((s*.99,-.21,.61)))
    q_fore=V((s,0,-.71)).rotation_difference(V((s*.25,-.09,1)))
    for part,dx,dz in [('Forearm',.125,.135),('Hand',.03,.295)]:
     joint=rig.pose.bones[part+suf]
     parent_q=q_arm if part=='Forearm' else q_fore
     joint.location=joint.bone.matrix_local.to_quaternion().inverted()@parent_q.inverted()@V((dx*s,0,dz))
  if frame==8:arm((s*.32,-1,0),(s*.14,-1,.05))
  if frame==9:arm((s*.62,-.13,-1),(s*.5,-1,.71))
  if frame==10:
   rot('Thigh'+suf,R(s*33));rot('Shin'+suf,R(22));rot('UpperArm'+suf,R(-s*42));shift(-.047)
  if frame in (11,12):
   k=frame==11;shift(-.119 if k else -.031)
   rot('Thigh'+suf,R(-56 if k else -32));rot('Shin'+suf,R(92 if k else 52));rot('Foot'+suf,R(-36 if k else -20))
   rot('Chest',R(13));rot('Head',R(-12));arm((s*.78,-.54,-.65),(s*.34,-1,.24 if k else .72))
 if frame==1:solved()
 for pb in rig.pose.bones:
  for prop in ['rotation_quaternion','location','scale']:pb.keyframe_insert(prop,frame=frame*12+1)
def solved():
 """Key the concept pose from fit/parts.json: every listed part takes its solved world transform."""
 s=[1,.76][j];P=G.PARTS;bx,by,yaw,dz,lean,roll=P['Body.'+name]
 world=Matrix.Translation((bx,by,0))@Matrix.Scale(s,4);inv=world.inverted()
 pb=rig.pose.bones;arm=lambda n:rig.data.bones[n].matrix_local
 def put(n,M):pb[n].matrix=M;B.context.view_layer.update()
 def mat(R,t,scale=1):
  M=Matrix([list(r) for r in R]).to_4x4()*1;M=M@Matrix.Scale(scale,4);M.translation=V(t);return M
 yawm=Matrix.Rotation(radians(yaw*10),4,'Z');put('Root',Matrix.Translation((0,0,dz/s))@yawm@arm('Root'))
 l=Matrix.Translation((0,0,.68))@(Matrix.Rotation(radians(roll*10),4,'Y')@Matrix.Rotation(radians(lean*10),4,'X'))@Matrix.Translation((0,0,-.68))
 put('Spine',pb['Pelvis'].matrix@arm('Pelvis').inverted()@l@arm('Spine'))
 H=P['Head.'+name];put('Head',inv@mat(H['R'],H['t'],s)@Matrix.Translation((0,0,-1.13))@arm('Head'))
 def aim(n,a,b):
  rest=arm(n);d=rest.to_quaternion()@V((0,1,0));q=d.rotation_difference(b-a);M=(q.to_matrix()@rest.to_3x3()).to_4x4();M.translation=a;put(n,M)
 for g in (1,-1):
  suf='.L' if g>0 else '.R';k=name+suf
  T=P['Hand.'+k];R0,o=G.hand_frame(g);rest=mat(R0,o);M=inv@mat(T['R'],T['t'],s)@rest.inverted()
  chest=pb['Chest'].matrix@arm('Chest').inverted()
  a=chest@V((g*G.SHOULDER[0],0,G.SHOULDER[2]));w=M@V((g*G.WRIST[0],0,G.WRIST[2]))+V(WRISTSLIDE[k])
  l1,l2=(rig.data.bones[n+suf].length for n in('UpperArm','Forearm'));d=w-a;L=d.length
  if L<l1+l2:
   x=(l1*l1-l2*l2+L*L)/(2*L);h=sqrt(max(0,l1*l1-x*x));u=d/L;p=V(ELBOWPOLE[k]);p=(p-u*p.dot(u)).normalized();e=a+u*x+p*h
  else:e=a+d*(l1/(l1+l2))
  aim('UpperArm'+suf,a,e);aim('Forearm'+suf,e,w);put('Hand'+suf,M@arm('Hand'+suf))
  T=P['Shin.'+k];o=Matrix.Translation((g*G.ANKLE_X,0,0));Ms=inv@mat(T['R'],T['t'],s)@o.inverted()
  T=P['Foot.'+k];Mf=inv@mat(T['R'],T['t'],s)@o.inverted()
  hip=pb['Pelvis'].matrix@arm('Pelvis').inverted()@V((g*G.HIP[0],0,G.HIP[2]))
  aim('Thigh'+suf,hip,Ms@V((g*G.KNEE[0],G.KNEE[1],G.KNEE[2])));put('Shin'+suf,Ms@arm('Shin'+suf));put('Foot'+suf,Mf@arm('Foot'+suf))
WRISTSLIDE={'Older.L':(.02,0,0),'Older.R':(.02,0,0),'Younger.L':(-.02,0,-.11),'Younger.R':(.02,0,-.11)}
ELBOWPOLE={'Older.L':(.32,.6,.05),'Older.R':(-.2,.8,-.3),'Younger.L':(.2,.7,-.6),'Younger.R':(-.2,.7,-.6)}
rigs=[]
for j,name in enumerate(G.NAMES):
 rig=link(name,B.data.armatures.new(name),root);rigs.append(rig)
 rig.location.x=.711 if j else -.711;rig.scale=(.76,)*3 if j else (1,)*3
 B.context.view_layer.objects.active=rig;B.ops.object.mode_set(mode='EDIT')
 for n,z,e,p in [('Root',0,.3,None),('Pelvis',.59,.68,'Root'),('Spine',.68,.83,'Pelvis'),('Chest',.83,1.045,'Spine'),('Neck',1.045,1.16,'Chest'),('Head',1.16,1.72,'Neck')]:bone(n,(0,0,z),(0,0,e),p)
 for s in (1,-1):
  suf='.L' if s>0 else '.R';at=lambda p:(p[0]*s,p[1],p[2])
  for names,pts,parent in [(('UpperArm','Forearm','Hand'),[G.SHOULDER,G.ELBOW,G.WRIST,(.646,0,.63)],'Chest'),(('Thigh','Shin','Foot'),[G.HIP,G.KNEE,G.ANKLE,(.244,-.255,.1)],'Pelvis')]:
   for i,n in enumerate(names):bone(n+suf,at(pts[i]),at(pts[i+1]),parent);parent=n+suf
 B.ops.object.mode_set(mode='OBJECT')
 m=G.build(j);tris=G.triangles(m)
 mesh=B.data.meshes.new(name);mesh.from_pydata([tuple(v) for v in m.v],[],[[m.f[k][i] for i in t] for k,t in tris])
 obj=link(name+'Skin',mesh,rig);obj['parts']=' '.join(CREASE);[mesh.materials.append(q) for q in material()];layer=mesh.uv_layers.new()
 for f,(k,t) in zip(mesh.polygons,tris):
  for idx,i in zip(f.loop_indices,t):x,y=m.uv[k][i];layer.data[idx].uv=(x/128,1-y/128)
 tags=mesh.attributes.new('part','INT','FACE');order=list(CREASE)
 for f,(k,t) in zip(mesh.polygons,tris):tags.data[f.index].value=order.index(m.tag[k]);f.material_index=int(m.tag[k]=='nose')
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 print(name,len(bm.faces),'triangles, open edges',sum(not e.is_manifold for e in bm.edges))
 for e in bm.edges:
  for v in e.verts:
   if len({tuple(l[bm.loops.layers.uv.active].uv) for l in v.link_loops if e in l.face.edges})>1:e.seam=True
 bm.to_mesh(mesh);bm.free();mesh.update()
 shading(mesh,[order[d.value] for d in mesh.attributes['part'].data])
 for b in rig.data.bones:obj.vertex_groups.new(name=b.name)
 for i,w in enumerate(m.w):
  for n,a in w.items():obj.vertex_groups[n].add([i],a,'REPLACE')
 obj.modifiers.new('Skin','ARMATURE').object=rig
 for f in range(14):pose(f)
 for i in (2,10,11,12):      # stand the lowest vertex on the floor
  S.frame_set(i*12+1);e=obj.evaluated_get(B.context.evaluated_depsgraph_get());low=min((e.matrix_world@v.co).z for v in e.data.vertices)
  rb=rig.pose.bones['Root'];rb.location.y-=low/rig.scale.x;rb.keyframe_insert('location',frame=i*12+1)
 rig.animation_data.action.name=name+'Poses'
S.frame_start=1;S.frame_end=157;S.frame_set(1)
labels='Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead'.split()
for i,n in enumerate(labels):S.timeline_markers.new(n,frame=1+12*i)
if '--study' in sys.argv:
 exec(Path('blender/study.py').read_text());sys.exit()
B.context.preferences.filepaths.save_version=0
for img in B.data.images:
 if img.source=='FILE':img.pack()
for screen in B.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='TEXTURE'
   sp.region_3d.view_location=(0,0,.95);sp.region_3d.view_distance=3.8;sp.region_3d.view_rotation=Q((1,0,0),radians(83));sp.region_3d.view_perspective='ORTHO'
B.ops.export_scene.gltf(filepath=os.path.abspath('godot/Cubbyte.glb'),export_animation_mode='SCENE',export_force_sampling=True,export_yup=True)
import shutil;os.makedirs('godot/faces',exist_ok=True)
for n in G.NAMES:
 for e in 'Open Blink Happy Closed Angry Hurt'.split():shutil.copyfile(f'blender/textures/{n}'+('' if e=='Open' else '-'+e)+'.png',f'godot/faces/{n}-{e}.png')
# Expression control: rig["expression"] 0-5 selects the packed face atlas. Added after export so the GLB keeps one plain texture.
for name in G.NAMES:
 rig=B.data.objects[name];rig['expression']=0;rig.id_properties_ui('expression').update(min=0,max=5,description='0 Open, 1 Blink, 2 Happy, 3 Closed, 4 Angry, 5 Hurt')
 for key in (name,name+'Gloss'):
  nt=B.data.materials[key].node_tree;base=next(n for n in nt.nodes if n.type=='TEX_IMAGE');last=base.outputs[0]
  for i,expr in enumerate(['Blink','Happy','Closed','Angry','Hurt'],1):
   t=nt.nodes.new('ShaderNodeTexImage');t.interpolation='Closest';t.image=B.data.images.load(os.path.abspath('blender/textures/'+name+'-'+expr+'.png'),check_existing=True);t.image.pack();t.location=(-450,260-i*280)
   mix=nt.nodes.new('ShaderNodeMixRGB');mix.location=(-160,260-i*200);nt.links.new(last,mix.inputs[1]);nt.links.new(t.outputs[0],mix.inputs[2]);last=mix.outputs[0]
   d=mix.inputs[0].driver_add('default_value').driver;d.type='SCRIPTED';v=d.variables.new();v.name='e';v.targets[0].id=rig;v.targets[0].data_path='["expression"]';d.expression='e == %d'%i
  nt.links.new(last,next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'])
B.ops.wm.save_as_mainfile(filepath=os.path.abspath('blender/Cubbyte.blend'),relative_remap=True,compress=True)
