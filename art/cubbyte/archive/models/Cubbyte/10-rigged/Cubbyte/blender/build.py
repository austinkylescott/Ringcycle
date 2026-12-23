import bpy as B, bmesh, os,sys,tempfile,random
from math import *
from mathutils import Vector as V, Quaternion as Q
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0,tempfile.gettempdir()+'/cubtools')
from PIL import Image,ImageDraw
B.ops.wm.read_factory_settings(use_empty=True)
S=B.context.scene
def link(name,data=None,parent=None):
 o=B.data.objects.new(name,data);S.collection.objects.link(o);o.parent=parent;return o
root=link('Cubbyte')
def atlas(expression='Open'):
 im=Image.new('RGB',(256,256),'#18a1fa' if j else '#2929d9')
 d=ImageDraw.Draw(im)
 def poly(c,*p):d.polygon([(round(x*2),round(y*2)) for x,y in p],c)
 def oval(c,x,y,w,h):d.ellipse(tuple(round(i*2) for i in (x-w,y-h,x+w,y+h)),c)
 k='#12101b';w='#fff9ff';g='#ffda06'
 if not j:poly(w,(4,25),(4,16),(5,9),(8,4),(8,12),(6,21))
 def paint_eye(far):
  nonlocal d
  sclera='#e4dbe8'
  if j:
   poly(k,(9,33),(9,27),(10.5,23),(14,20),(17,19),(21,19),(25,21),(27,25),(27,32),(25,33),(11,33))
   poly(sclera,(11,32),(11,26),(14,22),(18,21),(21,22.5),(23.5,26),(23,31.5),(21,32))
   x=16.65 if far else 12.85
   iris=Image.new('RGBA',im.size)
   d=ImageDraw.Draw(iris)
   oval(k,x,27,4.15,5.95)
   oval('#064626',x,27.15,3.15,4.8)
   oval('#088f24',x,28.8,2.7,3.2)
   oval('#20d83b',x,30.1,1.8,1.1)
   oval('#060c0a',x+(.55 if far else -.55),26.55,1.9,3.1)
   u=x+(.8 if far else -.8)
   d.rectangle((round(u*2)-2,47,round(u*2)+2,51),w)
   # Tilt each iris within the lid while keeping its outline intact.
   for y in range(41,68):
    delta=round((54-y)*(-.08 if far else .135))
    row=iris.crop((16,y,46,y+1))
    im.paste(row,(16+delta,y),row)
   d=ImageDraw.Draw(im)
  else:
   poly(k,(9,31),(10,26),(15,21),(23,19),(28,20),(30,23),(28,28),(25,32),(21,34),(10,34))
   oval(sclera,16.8,28.3,5.8,5.45)
   x=18.4 if far else 12.45
   oval(k,x,29.2,4.05,5.5)
   oval('#002979',x,30,3.4,4)
   oval('#008aff',x,30.45,2.9,2.4)
   oval('#080715',x+(.65 if far else -.65),28.65,1.9,2.9)
   u=x+(.8 if far else -.8)
   d.rectangle((round(u*2)-2,52,round(u*2)+2,55),w)
 blank=im.copy()
 paint_eye(False)
 poly(g,(23,36),(30,36),(30,41),(36,41),(36,43),(27,43),(27,38),(23,38))
 oval(g,37,42,3.3,3.3);oval(im.getpixel((0,0)),37,42,1.6,1.6)
 if expression in ('Blink','Happy','Hurt'):
  d.rectangle((17,35,63,69),im.getpixel((0,0)))
  y=55 if expression=='Happy' else 62
  d.line([(19,58),(35,y),(53,53 if expression=='Hurt' else 59)],k,6)
 if expression=='Angry':
  poly(k,(8,27),(27,17),(27,21),(8,31))
 cream='#ffe0bc'
 d.rectangle((172,0,255,84),cream)
 poly('#460f1a',(96,18 if j else 16),(101,18.5 if j else 18),(107,19),(112,18 if j else 19),(118,16 if j else 19),(115,26),(111,32),(107,33),(102,32),(99,27))
 # Pixel bands separate the tongue from the mouth interior.
 oval('#a12b3c',107,28.5,5.45,4.25)
 oval('#ce374a',107,29.25,5.25,3.75)
 oval('#e34556',107,30.25,4.55,2.75)
 x=113 if j else 100.5
 poly('#c5b9ce',(x-2,18.5),(x+2,18.5),(x,27.5));poly(w,(x-1,19),(x+2,19),(x,26))
 if expression in ('Closed','Blink','Angry','Hurt'):
  d.rectangle((174,2,254,83),cream)
  d.line([(194,44),(205,48 if expression=='Closed' else 41),(222,48 if expression=='Closed' else 41),(233,44)],k,3)
 poly(w,(4,66),(17,80),(30,66),(26,80),(17,90),(8,80))
 for i,c in enumerate([k,'#35313c','#928d9d',w,'#ffdbad','#242331']):
  d.rectangle((176+i%3*26,94+i//3*24,199+i%3*26,115+i//3*24),c)
 # Duplicate the facial band to allow paired gaze across the curved skull.
 near=im.copy()
 if expression not in ('Blink','Happy','Hurt'):
  im.paste(blank.crop((15,32,63,70)),(15,32))
  paint_eye(True)
  if expression=='Angry':poly(k,(8,27),(27,17),(27,21),(8,31))
 if j and expression not in ('Blink','Happy','Hurt'):
  for side in (near,im):
   band=side.crop((16,35,58,68))
   side.paste(blank.crop((16,35,58,69)),(16,35))
   side.paste(band,(16,36))
 near.paste(im.crop((0,0,88,96)),(166,150))
 im=near
 rng=random.Random(91)
 for a in range(0,256,2):
  for b in range(0,256,2):
   n=rng.randrange(-5,6)
   for u in range(a,a+2):
    for v in range(b,b+2):im.putpixel((u,v),tuple(max(0,min(255,t+n)) for t in im.getpixel((u,v))))
 def save_atlas(path):
  temp=Path(path).with_suffix('.new.png')
  im.save(temp)
  temp.replace(path)
 if expression!='Open':
  save_atlas('blender/textures/'+name+'-'+expression+'.png');return
 path=os.path.abspath('blender/textures/'+name+'.png');save_atlas(path)
 mat=B.data.materials.new(name);mat.use_nodes=True
 nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.86
 tex=nt.nodes.new('ShaderNodeTexImage');tex.location=(-450,260);tex.image=B.data.images.load(path);tex.interpolation='Closest'
 nt.links.new(tex.outputs[0],bs.inputs['Base Color']);return mat
def bone(n,a,b,p=None):
 e=rig.data.edit_bones.new(n);e.head=a;e.tail=b
 if p:e.parent=rig.data.edit_bones[p]
def vert(p,b):
 vs.append(tuple(p));weights.append({b:1} if isinstance(b,str) else b);return len(vs)-1
def face(ids,c):
 fs.append(ids)
 if type(c)==int:
  x,y=(94+c%3*13,52+c//3*12) if c>=0 else (61,93)
  r=4 if c>=0 else 16
  c=[(x+r*sin(t*tau/len(ids)),y+r*cos(t*tau/len(ids))) for t in range(len(ids))]
 uv.append(c)
def loft(rows,n,b,c=-1,axis=(0,0,1),phase=0,cap=True):
 q=V(axis).to_track_quat('Z','Y') if tuple(axis)!=(0,0,1) else Q()
 rings=[]
 for row in rows:
  x,y,z,a,h,*rest=row
  rings.append([vert(V((x,y,z))+q@V((a*sin(i*tau/n+phase),-h*cos(i*tau/n+phase),0)),rest[0] if rest else b) for i in range(n)])
 for l,(r,t) in enumerate(zip(rings,rings[1:])):
  for i in range(n):
   ids=[r[i-1],r[i],t[i],t[i-1]]
   if callable(c):color=[c(k%n,m,vs[v]) for v,k,m in zip(ids,[i-1,i,i,i-1],[l,l,l+1,l+1])]
   else:color=c[l] if isinstance(c,list) else c
   if b=='Torso' and 4<=i<=9:
    color=[(43+4*k,68+5*m) for k,m in [(i-4,l),(i-3,l),(i-3,l+1),(i-4,l+1)]]
   if isinstance(color,int):
    u,v,w,h=(42,67,39,40) if color<0 else (89+color%3*13,48+color//3*12,9,8)
    color=[(u+w*k/n,v+h*m/(len(rows)-1)) for k,m in [((i-1)%n,l),((i-1)%n+1,l),((i-1)%n+1,l+1),((i-1)%n,l+1)]]
   face(ids,color)
 if cap:
  for r,l in [(rings[0],0),(rings[-1],-1)]:
   face(r,[c(i,l,vs[v]) for i,v in enumerate(r)] if callable(c) and n==12 and len(rows)==4 else (c[l] if isinstance(c,list) else -1 if callable(c) else c))
 return rings
def spike(a,t,r,b,c=-1,n=6):
 axis=V(t)-V(a);q=axis.to_track_quat('Z','Y')
 ring=[vert(V(a)+q@V((r*sin(i*tau/n),r*cos(i*tau/n),0)),b) for i in range(n)]
 tip=vert(t,b);face(ring,c)
 for i in range(n):face([ring[i-1],ring[i],tip],c)
def head():
 h='Head'
 # Keep the original eye band. Two jaw loops support the side locks.
 skull=loft([(0,y,z,x,d) for z,x,d,y in [
  (1.09,.15,.14,0),(1.17,.315,.26,0),(1.255,.399,.325,0),
  (1.365,.421,.355,0),(1.47,.412,.36,0),(1.61,.386,.337,.008),
  (1.76,.265,.25,.025),(1.844,.128,.132,.03)]],16,h,
  lambda i,l,p:(2+min(i,16-i)*tau/16*26-(1.6 if i in (4,12) and l in (2,3) else 0),2+70*(1.86-p[2])))
 for indices,coords in zip(fs,uv):
  if len(indices)==4 and max(x for x,y in coords)<44 and max(y for x,y in coords)<46 and sum(vs[v][0] for v in indices)*(-1 if j else 1)>0:
   coords[:]=[(x+83,y+75) for x,y in coords]
 for s in (-1,1):
  # Replace a side panel with a swept wedge, sharing its entire boundary.
  border=[skull[l][s*i] for l,i in [(2,4),(2,5),(3,5),(3,4)]]
  panel=next(i for i,f in enumerate(fs) if set(f)==set(border))
  fs.pop(panel);uv.pop(panel)
  tip=vert((s*(.50 if j else .48),.075,1.33),h)
  for k in range(4):face([border[k-1],border[k],tip],-1)
  for l in (2,3):
   v=skull[l][4*s];x,y,z=vs[v];vs[v]=(x,-.028,z)
 # Horizontal muzzle sections: height, half-width, front and side depth.
 # The lip follows the cheek arc. Taper toward a receding chin.
 off=.009*j
 sections=[
  (1.106-.012*j,.064,.335+.048*j,.284),
  (1.149-.008*j,.195,.415+.006*j,.294),
  (1.201,.264,.481-.029*j,.301),
  (1.292,.291,.522-.044*j,.306),
  (1.354,.286,.529-.026*j,.313),
  (1.411,.239,.498-.014*j,.311),
  (1.444,.162,.399,.293)]
 rings=[]
 for row,(z,w,front,side) in enumerate(sections):
  ring=[]
  for k in range(-4,10):
   if k<=4:
    u=abs(k)
    x=w*(-1 if k<0 else 1)*[0,.29,.57,.84,1][u]
    y=front-(front-side)*[0,.053,.212,.54,1][u]
    rise=[.015,.012,.011,.0,-.015,-.019,-.021][row]*(u/4)**2
    if row in (5,6) and u in (1,2):rise-=.005
    if row==6 and u==0:rise+=.001
   else:
    x=w*cos((k-4)*pi/6);y=side-.137*sin((k-4)*pi/6);rise=(.033,.005,0,0,0,0,0)[row]
   ring.append(vert((x,-y+off,z+rise),h))
  rings.append(ring)
 def lip_uv(i,l):
  u=[0,6.2,12.65,16,19][abs(i-4)]
  return (107+copysign(u,i-4),21-(sections[l][0]-(1.282+.001*j))*90)
 for l,(a,b) in enumerate(zip(rings,rings[1:])):
  for i in range(14):
   ids=[a[i-1],a[i],b[i],b[i-1]]
   if 1<=i<=8:
    tex=[lip_uv(m,n) for m,n in [(i-1,l),(i,l),(i,l+1),(i-1,l+1)]]
   else:tex=[(87.5,3),(92,3),(92,13),(87.5,13)]
   face(ids,tex)
 for ring in (rings[0],rings[-1]):
  face(ring,[(91+3*sin(i*tau/14),8+4*cos(i*tau/14)) for i in range(14)])
 muzzle_ids.update(i for ring in rings for i in ring)
 # Nose sections follow the upper muzzle slope.
 nose=loft([(0,-depth+off,z,w,r) for depth,z,w,r in [
  (.454,1.38,.055,.036),(.504,1.38,.063,.033),
  (.517,1.38,.056,.029),(.523,1.38,.031,.018)]],8,h,0,(0,-1,0),phase=pi/8)
 for ring in nose:
  for v in ring:
   nose_ids.add(v)
   x,y,z=vs[v]
   dz=z-1.38
   if abs(x)<.028:x*=1.77
   if abs(dz)<.015:dz*=1.58
   vs[v]=(x*(1+(2.45-1.2*j)*dz)*(1-.043*j),y+(.44-.18*j)*dz-.02+.029*j,1.37+.031*j+dz)
 for s in (-1,1):
  x=(.367 if j else .351)*s;z=1.69 if j else 1.731
  ear=loft([(x,y,z,r,r*1.036) for y,r in [
   (.143,.086),(.08,.163),(.007,.194),(-.058,.176),(-.108,.114),(-.081,.095)]],
   10,h,[-1,-1,-1,-1,5],(0,-1,0),phase=pi/10)
  for ring in ear:
   for v in ring:
    a,b,c=vs[v];vs[v]=(a,b+.085*s*(a-x),c)
 if j:
  # Bent, thick lightning bolt. The two re-entrant corners are real edges.
  outline=[(-.087,-.36,1.561),(-.016,-.265,1.755),(-.123,-.257,1.759),
           (.016,-.081,1.967),(.189,-.027,2.021),(.031,-.209,1.813),(.18,-.186,1.839)]
  outer=[vert(p,h) for p in outline]
  inner=[vert((x,y+d,z-d),h) for (x,y,z),d in zip(outline,[.024,.036,.054,.026,.006,.036,.007])]
  for k in range(7):face([outer[k-1],outer[k],inner[k],inner[k-1]],3)
  for ring in (outer,inner):
   for tri in [(0,1,6),(1,2,5),(2,3,5),(3,4,5),(1,5,6)]:
    face([ring[i] for i in tri],3)
 else:
  spike((-.071,.01,1.782),(.185,.119,2.006),.135,h)
  spike((.058,.042,1.77),(.274,.122,1.912),.111,h)
def body():
 loft([(0,0,z,r,r*.88,b) for z,r,b in [(.48,.135,'Pelvis'),(.574,.207,'Pelvis'),(.719,.25,'Spine'),(.861,.215,'Chest'),(.985,.194,'Chest'),(1.058,.137,'Chest'),(1.203,.133,'Neck')]],12,'Torso',lambda i,l,p:(17+((i+6)%12-6)*4.8,65+(1.064-p[2])*57) if i<=3 or i>=9 else (35+2*(i-4),66+l*5))
 loft([(0,0,z,r,r) for z,r in [(1.008,.184),(1.026,.21),(1.134,.21),(1.148,.19)]],16,'Chest',0)
 for i in range(10):
  a=(i+.5)*tau/10;x=sin(a);y=-cos(a)
  loft([(r*x,r*y,1.078,t,t) for r,t in [(.199,.027),(.218,.027),(.228,.019)]],6,'Chest',2,(x,y,0))
 loft([(0,-.226,.997,.025,.046),(0,-.226,1.093,.025,.046)],8,'Chest',2)
 rr=[]
 for i in range(12):
  t=i*tau/12
  rr.append([vert((sin(t)*(.084+.026*cos(a)),-.244+.026*sin(a),.958+cos(t)*(.084+.026*cos(a))),'Chest') for a in [k*tau/6 for k in range(6)]])
 for i,r in enumerate(rr):
  for k in range(6):face([r[k-1],r[k],rr[i-1][k],rr[i-1][k-1]],2)

def limb(s):
 suf='.L' if s>0 else '.R'
 a,f,p,t,l,b=[i+suf for i in ('UpperArm','Forearm','Hand','Thigh','Shin','Foot')]
 shoulder=(.153*s,0,.979);elbow=(.342*s,0,.845);wrist=(.482*s,0,.746)
 hip=(.125*s,0,.592);knee=(.226*s,-.042,.451);ankle=(.244*s,0,.219)
 for names,pts,parent in [([a,f,p],[shoulder,elbow,wrist,(.646*s,0,.63)],'Chest'),([t,l,b],[hip,knee,ankle,(.244*s,-.255,.1)],'Pelvis')]:
  for i,n in enumerate(names):bone(n,pts[i],pts[i+1],parent);parent=n
 # Use the wrist-to-finger axis for the palm and the distal claw sockets.
 arm_rings=loft([(s*x,0,z,r,r,w) for x,z,r,w in [
  (.087,1.024,.064,'Chest'),(.17,.967,.096,{a:.8,'Chest':.2}),
  (.278,.89,.094,{a:.8,f:.2}),(.342,.845,.102,{a:.5,f:.5}),
  (.41,.795,.106,{a:.17,f:.68,p:.15}),(.482,.746,.104,{f:.55,p:.45})]],
  8,None,axis=(s,0,-.71),cap=False)
 face(arm_rings[0],-1)
 along=V((s,0,-.71)).normalized()
 back=V((-along.z*s,0,abs(along.x)))
 across=V((0,1,0))
 paw_start=len(fs)
 def digit(x,y,z,weight=p):
  return vert(V(wrist)+along*x+across*y+back*z,weight)
 def join(r,t,color=-1):
  for n in range(len(r)):face([r[n-1],r[n],t[n],t[n-1]],color)
 # Order the forearm rim by angle, starting at the lower outside corner.
 def angle(i):
  v=V(vs[i])-V(wrist)
  return (atan2(v.dot(back),v.dot(across))+pi*.875)%tau
 rim=sorted(arm_rings[-1],key=angle)
 palm=[digit(.089,.174*cos(t),.145*sin(t)+.006,{f:.1,p:.9}) for t in [(i-3.5)*pi/4 for i in range(8)]]
 join(rim,palm)
 pads=[]
 for z in [-1,1]:
  pads.append([digit(.153-.019*abs(i)/1.5,i*.11,.01+z*(.113 if abs(i)<1 else .052)) for i in (-1.5,-.5,.5,1.5)])
 join(palm,pads[0]+pads[1][::-1])
 for k in range(3):
  spread=k-1
  offset=.014*abs(spread)
  root=[pads[0][k],pads[0][k+1],pads[1][k+1],pads[1][k]]
  # The three adjacent openings share the web between digits.
  def section(dist,z,width,depth,bend,fan):
   return [digit(dist-offset+depth*sin(t)*sin(bend),spread*fan+width*cos(t),
                 z+depth*sin(t)*cos(bend)) for t in [(i-2.5)*pi/3 for i in range(6)]]
  knuckle=section(.208,.008,.060,.094,.245,.108)
  for ids in [(0,0,1),(1,1,2),(2,3,4),(3,4,5)]:
   i,m,n=ids;face([root[i],knuckle[m],knuckle[n]],-1)
  face([root[0],root[1],knuckle[1]],-1)
  face([root[1],root[2],knuckle[3],knuckle[2]],-1)
  face([root[2],root[3],knuckle[4]],-1)
  face([root[3],root[0],knuckle[0],knuckle[5]],-1)
  socket=section(.24,-.014,.054,.059,.58,.107)
  join(knuckle,socket)
  nail=section(.28,-.056,.044,.04,.85,.106)
  join(socket,nail,4)
  tip=digit(.327-offset,spread*.104,-.136+.008*abs(spread))
  for i in range(6):face([nail[i-1],nail[i],tip],4)
 # Box map dorsal, palmar and edge facets onto the plain fur tile.
 for idx in range(paw_start,len(fs)):
  if uv[idx][0][0]>85:continue  # preserve ivory
  local=[V(((V(vs[v])-V(wrist)).dot(along),vs[v][1],(V(vs[v])-V(wrist)).dot(back))) for v in fs[idx]]
  normal=(local[1]-local[0]).cross(local[2]-local[0])
  drop=max(range(3),key=lambda a:abs(normal[a]))
  u,v=[i for i in range(3) if i!=drop]
  uv[idx]=[(61+65*q[u],88+65*q[v]) for q in local]
 loft([(s*x,y,z,r,r*.92,w) for x,y,z,r,w in [(.112,0,.67,.087,{'Pelvis':.36,t:.64}),(.157,-.014,.56,.132,{t:.78,l:.22}),(.226,-.042,.451,.159,{t:.5,l:.5}),(.232,-.03,.363,.139,{t:.23,l:.77}),(.244,0,.22,.101,l),(.244,0,.147,.092,b)]],8,None,phase=pi/8)
 loft([(s*.244,y,z,r,d) for y,z,r,d in [(-.066,.012,.193,.224),(-.075,.119,.186,.218),(-.054,.19,.168,.184),(0,.252,.109,.116)]],8,b,phase=pi/8)
 for i in [-1,0,1]:
  x=s*.244+i*.105
  spike((x,-.239+.036*abs(i),.07),(x+i*.034,-.419+.046*abs(i),.006),.071,b,4,7)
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
 for pb in rig.pose.bones:
  for prop in ['rotation_quaternion','location','scale']:pb.keyframe_insert(prop,frame=frame*12+1)
rigs=[]
for j,name in enumerate(['Older','Younger']):
 vs=[];fs=[];weights=[];uv=[]
 rig=link(name,B.data.armatures.new(name),root);rigs.append(rig)
 rig.location.x=.711 if j else -.711;rig.scale=(.76,)*3 if j else (1,)*3
 B.context.view_layer.objects.active=rig;B.ops.object.mode_set(mode='EDIT')
 for n,z,e,p in [('Root',0,.3,None),('Pelvis', .59,.68,'Root'),('Spine',.68,.83,'Pelvis'),('Chest',.83,1.045,'Spine'),('Neck',1.045,1.16,'Chest'),('Head',1.16,1.72,'Neck')]:bone(n,(0,0,z),(0,0,e),p)
 muzzle_ids=set();nose_ids=set()
 head();body();limb(1);limb(-1)
 B.ops.object.mode_set(mode='OBJECT')
 mesh=B.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
 obj=link(name+'Skin',mesh,rig);mesh.materials.append(atlas())
 for expr in ['Blink','Happy','Closed','Angry','Hurt']:atlas(expr)
 layer=mesh.uv_layers.new()
 for f,coords in zip(mesh.polygons,uv):
  for idx,(x,y) in zip(f.loop_indices,coords):layer.data[idx].uv=(x/128,1-y/128)
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces))
 print(name,len(bm.faces),'open',sum(not e.is_manifold for e in bm.edges))
 data=bm.loops.layers.uv.active
 for edge in bm.edges:
  for v in edge.verts:
   samples={tuple(loop[data].uv) for loop in v.link_loops if edge in loop.face.edges}
   if len(samples)>1:edge.seam=True
 bm.to_mesh(mesh);bm.free();mesh.update()
 # Blend face and vertex normals on cream and nose surfaces only.
 normals=[]
 for f in mesh.polygons:
  for idx in f.vertices:
   amount=.53 if idx in muzzle_ids else .83 if idx in nose_ids else 0
   normals.append(f.normal.lerp(mesh.vertices[idx].normal,amount).normalized())
  if f.vertices[0] in muzzle_ids or f.vertices[0] in nose_ids:f.use_smooth=True
 mesh.normals_split_custom_set(normals)
 for b in rig.data.bones:obj.vertex_groups.new(name=b.name)
 for i,w in enumerate(weights):
  for n,a in w.items():obj.vertex_groups[n].add([i],a,'REPLACE')
 obj.modifiers.new('Skin','ARMATURE').object=rig
 for f in range(14):pose(f)
 rig.animation_data.action.name=name+'Poses'
S.frame_start=1;S.frame_end=157;S.frame_set(1)
labels='Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead'.split()
for i,n in enumerate(labels):S.timeline_markers.new(n,frame=1+12*i)
if '--check' in sys.argv:
 exec(Path('blender/check.py').read_text(encoding='utf-8-sig'))
 sys.exit()
if '--study' in sys.argv:
 exec(Path('blender/render.py').read_text(encoding='utf-8-sig').split('for i in range(2,13)')[0])
 render('a-pose/Left',a=-90,e=0,split=True)
 sys.exit()
B.context.preferences.filepaths.save_version=0
for img in B.data.images:
 if img.source=='FILE':img.pack()
for screen in B.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='TEXTURE'
   sp.region_3d.view_location=(0,0,.95);sp.region_3d.view_distance=3.8;sp.region_3d.view_rotation=Q((1,0,0),radians(83));sp.region_3d.view_perspective='ORTHO'
B.ops.wm.save_as_mainfile(filepath=os.path.abspath('blender/Cubbyte.blend'),relative_remap=True,compress=True)
B.ops.export_scene.gltf(filepath=os.path.abspath('godot/Cubbyte.glb'),export_animation_mode='SCENE',export_force_sampling=True,export_yup=True)
exec(Path('blender/render.py').read_text(encoding='utf-8-sig'))
