"""Orphanode painted draft. Run with Blender -b --factory-startup -P build.py."""
from pathlib import Path
import runpy, subprocess, sys
from math import pi, sin, cos
import bpy, bmesh
from mathutils import Vector as V, Matrix
import numpy as np

D=Path(__file__).resolve().parent
P=D.parent
OUT=P/'validation'
ART=next((P/'references').glob('*.png'))
assert not (OUT/'locks/Shape.json').exists()
S=next(p for p in P.parents if (p/'project.godot').exists())/'scripts'
R=runpy.run_path(str(S/'character_rings.py'))
B=runpy.run_path(str(S/'character_paint.py'))
views=B['views']
part,ring,halves=map(R.get,['part','ring','halves'])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
openends=(False,False)
UP=(0,0,1)
def grid(name,rows,tile,pins):
    w=len(rows[0])
    h=len(rows)
    m=bpy.data.meshes.new(name)
    m.from_pydata(sum(rows,[]),[],[(i,i+w,i+w+1,i+1) for i in range(w*(h-1)) if i%w!=w-1])
    a=m.uv_layers.new(name='Atlas')
    b=m.uv_layers.new(name='Art')
    x,y,dx,dy=tile
    for f in m.polygons:
        f.use_smooth=True
        for i,j in zip(f.loop_indices,f.vertices):
            v,u=divmod(j,w)
            a.data[i].uv=((x+.5+(dx-1)*u/(w-1))/256,1-(y+.5+(dy-1)*v/(h-1))/128)
            px,py=R['between'](pins[v],u/(w-1))
            b.data[i].uv=(px/1254,1-py/1254)
    a.active_render=True
    o=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(o)
    o.vertex_groups.new(name='Part '+name).add(range(len(m.vertices)),1,'REPLACE')
    return o

def dome(o,start,tile,project,pin):
    x,y,w,h=tile
    m=o.data
    for f in list(m.polygons)[start:]:
        for i,j in zip(f.loop_indices,f.vertices):
            u,v=project(m.vertices[j].co)
            m.uv_layers['Atlas'].data[i].uv=((x+.5+(w-1)*u)/256,1-(y+.5+(h-1)*v)/128)
            px,py=pin(u,v)
            m.uv_layers['Art'].data[i].uv=px/1254,1-py/1254

def pair(row):
    return [V((-x,y,z)) for x,y,z in row[:0:-1]]+list(map(V,row))
def loop(row):
    return list(map(V,row))+[V((-x,y,z)) for x,y,z in row[-2:0:-1]]
# Forehead, brow plane and cheeks. The outer columns disappear into the cowl.
face=[pair([(0,y,z),(w*.39,y+6,z),(w*.76,y+29,z),(w,y+95,z)]) for w,y,z in
      [(148,-164,994),(190,-199,933),(196,-199,860),(169,-167,780),(99,-108,726)]]
head=grid('HeadMesh',face,(0,0,64,28),[[(675,y),(470,y),(675,y)] for y in (435,494,559,598,625)])
# Lower two rows use permanent fur below the animated strip
for f in list(head.data.polygons)[12:]:
    for i in f.loop_indices:
        uv=head.data.uv_layers['Atlas'].data[i].uv
        uv.y-=46/128
hood=[loop(row) for row in [
 [(0,-166,939),(109,-116,957),(171,-40,882),(133,-26,798),(69,-26,761),(0,-68,741)],
 [(0,-206,954),(130,-194,968),(228,-123,865),(184,-105,763),(94,-97,715),(0,-103,702)],
 [(0,-195,1047),(145,-163,1013),(267,-84,869),(221,-66,757),(107,-62,701),(0,-70,690)],
 [(0,83,1174),(150,88,1034),(257,106,872),(210,115,775),(119,122,727),(0,129,708)],
 [(0,155,1140),(105,170,1008),(174,192,879),(140,193,792),(88,178,762),(0,174,749)]]]
hoodpins=[[(451,447),(601,444),(701,522),(626,602),(592,632),(543,653)],
 [(469,445),(601,427),(736,521),(652,593),(596,632),(549,660)],
 [(544,352),(634,385),(779,505),(693,578),(637,612),(586,648)],
 [(586,239),(592,291),(794,489),(743,551),(690,589),(636,622)],
 [(606,242),(610,300),(807,503),(764,552),(698,586),(644,625)]]
hoodobj=part('Hood',hood,halves(hoodpins,(80,28,48,48)),(True,True))[0]
hoodobj.data.vertices[-2].co.y=0
hoodobj.data.vertices[-1].co.y=229
# A continuous projection across the rear cap prevents pinwheel shading.
for f in list(hoodobj.data.polygons)[30:40]+list(hoodobj.data.polygons)[50:]:
    for i,j in zip(f.loop_indices,f.vertices):
        v=hoodobj.data.vertices[j].co
        hoodobj.data.uv_layers['Atlas'].data[i].uv=((57+v.x*.085)/256,1-(103.5+(1174-v.z)*.05)/128)
for f in list(head.data.polygons)[:12]:
    for i in f.loop_indices:
        uv=head.data.uv_layers['Atlas'].data[i].uv
        uv.y=1-(2*(1-uv.y)-.5/128)
# Round button ears, rim tilted out
for side,label in [(1,'L'),(-1,'R')]:
    way=V((side*.36,-1,.09)).normalized()
    c=V((side*179,-48,1033))
    ear=part('Ear.'+label,[ring(c+way*d,r,r,way,UP,10) for d,r in [(-61,63),(0,82)]],
             halves([[(672,308),(736,339),(724,401)],[(671,289),(752,351),(726,416)]],(56,52,23,8)))[0]

    ear.data.vertices[-1].co+=way*12
    dome(ear,20,(56,28,24,24),lambda p:(.5+(p-c).dot(V((1,side*.36,0)).normalized())/164,.5-(p.z-c.z)/164),
         lambda u,v:(600+154*u,285+154*v))
    # Remove the centre fan of the back cap where the ear nests into the hood.
    bm=bmesh.new()
    bm.from_mesh(ear.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.dissolve_verts(bm,verts=[bm.verts[20]])
    bm.to_mesh(ear.data)
    bm.free()
# Rounded lower jaw. Project the front on its own tile.
muzzle=part('Muzzle',[ring((0,y,z),w,h,(0,-1,0),UP,10) for y,z,w,h in
 [(-128,807,99,61),(-199,799,123,72),(-239,801,92,54)]],halves([
 [(455,548),(543,572),(586,611),(563,639),(493,644),(456,649)],
 [(441,540),(516,563),(586,599),(577,636),(502,646),(450,651)],
 [(431,542),(496,560),(522,584),(504,619),(469,639),(435,645)]],(0,76,35,14)),(False,True))[0]
for j,v in enumerate(muzzle.data.vertices):
    if j>=10:
        height=(v.co.z-801)/70
        v.co.y+=max(0,-height)*34+max(0,height)**2*12
muzzle.data.vertices[-1].co.y-=14
muzzle.data.vertices[-1].co.z+=11
dome(muzzle,20,(0,28,56,32),lambda p:(.5+p.x/246,.5-(p.z-799)/146),lambda u,v:(364+222*u,539+113*v))
def spike(name,a,b,r,mirror=False):
    return R['claw'](name,a,b,r,[(1100,513),(1117,559),(1202,536)],(36,76,16,18),mirror)
tusk=spike('Tusk.L',(55,-233,779),(60,-247,809),19)[0]
for v in tusk.data.vertices:
    if v.co.z<800:
        v.co.x=55+(v.co.x-55)*1.07
        v.co.y=-232+(v.co.y+233)*.56
        v.co.z=774-(v.co.x-55)*.06
# Torso, arms, legs
def limb(name,spec,pins,tile,n=6,close=openends,mirror=True,front=(0,-1,0)):
    axis=V(spec[-1][:3])-V(spec[0][:3])
    return part(name,[ring(t[:3],t[3],t[4],axis,front,n) for t in spec],halves(pins,tile),close,mirror)
limb('Torso',[(0,0,745,72,61),(0,-8,626,67,65),(0,-40,548,102,109),(0,-33,460,99,95),(0,-9,412,49,50)],
 [[(551,745),(612,763)],[(553,776),(608,768),(647,781)],[(561,826),(631,805),(670,816)],[(571,872),(616,858),(642,846)],[(571,892),(606,881)]],(128,52,30,38),8,(False,True),False)
limb('TailMesh',[(0,54,454,30,30),(0,108,447,49,48),(0,144,449,30,28)], [[(299,y),(350,y)] for y in (901,912,936)],(158,52,12,13),5,(False,True),False,UP)
for name,spec,tile,pins in [
 ('UpperArm',[(72,0,688,51,47),(169,-6,617,47,46),(233,-23,562,39,39)],(170,52,16,24),[[(831,600),(852,659)],[(872,586),(898,654)],[(910,575),(928,646)]]),
 ('Forearm',[(192,-14,592,40,40),(266,-43,540,53,51),(381,-92,476,48,47)],(186,52,19,24),[[(821,613),(847,667)],[(884,588),(901,659)],[(931,571),(943,637)]]),
 ('Thigh',[(52,0,467,57,53),(103,-12,385,56,52),(135,-22,305,45,46)],(205,52,18,26),[[(662,844),(636,892)],[(707,866),(675,919)],[(755,916),(732,945)]]),
 ('Knee',[(123,-21,359,45,45),(137,-32,304,71,68),(143,-14,261,49,48)],(223,52,18,24),[[(295,890),(350,898)],[(282,913),(351,940)],[(277,940),(334,967)]]),
 ('Shin',[(136,-16,307,47,45),(151,4,209,42,40),(165,0,111,55,48)],(241,52,15,24),[[(297,990),(331,983)],[(288,1007),(343,1000)],[(280,1040),(343,1031)]])]:
    limb(name+'.L',spec,pins,tile,5)
feet=limb('Foot.L',[(150,86,72,62,60),(165,-30,73,117,73),(185,-177,56,104,46)],
 [[(309,1027),(364,1045),(393,1086)],[(281,1056),(363,1069),(382,1127)],[(242,1097),(315,1101),(346,1152)]],(53,76,26,27),6,(True,True),True,UP)
for o in feet:
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.dissolve_verts(bm,verts=[bm.verts[18],bm.verts[19]])
    bm.to_mesh(o.data)
    bm.free()
    for v in o.data.vertices:
        if v.co.z<46:v.co.z=1
for i in range(-1,2):
    spike('Toe%d.L'%(i+1),(185+i*59,-161,57),(199+i*79,-269+abs(i)*16,7),36,True)

# The weapon hand wraps across the pole. Both mitts have three finger claws and a thumb claw.
shaft=V((-.24,0,.971)).normalized()
right=V((shaft.z,0,-shaft.x))
grip=V((-472,-176,483))
forward=V((0,-1,0))
for label in ('L','R'):
    if label=='L':
        down=V((.78,-.35,-.52)).normalized()
        across=down.cross(forward).normalized()
        out=across.cross(down)
        def at(a,d,t):
            return V((316,-61,511))+across*a+down*d+out*t
    else:
        def at(a,d,t):
            return grip+shaft*a+right*(d-101)+forward*(43+t)
    def box(a,d,t):
        return [at(-a,d,t),at(a,d,t),at(a,d,-t),at(-a,d,-t)]
    rows=[box(36,-4,32),box(78,51,42),box(84,141,33)]
    if label=='R':
        rows=[[grip+shaft*a+forward*f+right*x for a,f,x in row] for row in [
          [(-31,-91,110),(31,-91,110),(31,-40,96),(-31,-40,96)],
          [(-82,-65,-99),(82,-65,-99),(82,-21,-31),(-82,-21,-31)],
          [(-82,89,-33),(82,89,-33),(82,24,18),(-82,24,18)]]]
    part('Hand.'+label,rows,[R['patch'](0,.25,[[(951,561),(967,645)],[(981,550),(1014,649)],[(1000,550),(1022,629)]],(0,90,34,35)),
        R['patch'](.25,1,[[(930,575),(946,634)],[(973,558),(1000,646)],[(997,565),(1010,621)]],(80,76,16,22))],(True,True))
    # Wrap the painted finger separation across the squared fingertips.
    hand=bpy.data.objects['Hand.'+label]
    for f in list(hand.data.polygons)[12:]:
        for k,j in zip(f.loop_indices,f.vertices):
            u,v={8:(0,0),9:(1,0),10:(1,1),11:(0,1),13:(.5,.5)}[j]
            hand.data.uv_layers['Atlas'].data[k].uv=((205.5+u*33)/256,1-(79.5+v*10)/128)
    for i in range(-1,2):
        a,b=(at(i*54,124,19),at(i*88,224-abs(i)*10,-19)) if label=='L' else (at(i*54,71,13),at(i*54,200,26))
        spike('Claw%d.'%(i+1)+label,a,b,31)
    a,b,c=(at(55,49,1),at(111,95,0),at(177,157,-26)) if label=='L' else (grip+right*49-forward*46+shaft*30,grip+right*68+forward*8+shaft*69,grip+right*33+forward*68+shaft*92)
    limb('Thumb.'+label,[(*a,38,35),(*b,32,30)],[[(970,566),(994,598)],[(981,546),(1005,576)]],(96,76,12,16),4,(False,True),False,UP)
    spike('ClawThumb.'+label,b.lerp(a,.16),c,27)
    pivot=grip if label=='R' else V((319,-62,510))
    for o in B['pinned']():
        if o.name.endswith('.'+label) and o.name.startswith(('Hand','Thumb','Claw')):
            for vertex in o.data.vertices:
                vertex.co=pivot+(vertex.co-pivot)*1.30
# Cape, each panel runs from shoulder to the torn edge
cut=[]
def cloth(name,rows,tile,pins):
    cut.append(name)
    return grid(name,rows,tile,pins)
cape=[pair([(0,115,732),(104,87,742),(170,0,728),(157,-86,730),(0,-132,714)]),
 pair([(0,160,599),(146,118,610),(203,35,584),(201,-77,582),(0,-142,626)]),
 pair([(0,246,419),(114,208,415),(203,164,433),(265,117,442)]),
 pair([(0,318,193),(123,300,157),(243,268,175),(345,210,213)])]
for side in (-1,1):
    rows=[row[len(row)//2:] if side>0 else row[:len(row)//2+1][::-1] for row in cape]
    if side==1:
        rows[-1][-1]=V((429,212,153))
    mantle=cloth('Mantle'+str(side),rows[:2],(80,103,48,25),[[(766,572),(651,615),(572,685)],[(795,598),(700,684),(579,702)]])
    # Give the front drape most of the width of the tile.
    for i in mantle.data.loops:
        mantle.data.uv_layers['Atlas'].data[i.index].uv.x=(80.5+[0,5,10,18,47][i.vertex_index%5])/256
    cloth('Hem'+str(side),[rows[1][:4],*rows[2:]],(128,90,76,38),[[(686,702),(813,691),(906,704),(1054,734)],[(690,770),(810,747),(920,763),(1056,758)],[(694,825),(813,863),(934,914),(1056,857)]])
for i,(x,y,z,w) in enumerate([(400,200,195,39),(437,202,162,29),(478,203,177,21),(472,204,128,15)]):
    cloth('Pixel%d'%i,[[(x,y,z),(x+w,y,z)],[(x,y,z-w),(x+w,y,z-w)]],(204,90,4,4),[[(1113,770),(1135,770)],[(1113,787),(1135,787)]])
cloth('Clasp',[[(-66,-132.6,712),(66,-132.6,712)],[(-66,-142.6,622),(66,-142.6,622)]],(208,90,45,32),[[(472,659),(604,659)],[(472,753),(604,753)]])
# Scythe, socket and swept blade
def pole(name,d1,d2,r,tile,pins):
    obj=part(name,[ring(grip+shaft*d,r,r,shaft,right,4 if name=="Shaft" else 6) for d in (d1,d2)],halves(pins,tile),(True,name!="Shaft"))[0]
    return obj
pole('Shaft',-431,525,26,(222,28,12,24),[[(423,835),(455,819)],[(583,1115),(618,1098)]])
pole('Socket',504,686,47,(234,28,22,24),[[(166,351),(118,371),(93,397)],[(88,218),(50,237),(34,277)]])
bladepins=[[(77,209),(155,334)],[(123,150),(202,277)],[(226,92),(305,199)],[(354,49),(422,153)],[(494,43),(530,134)],[(623,72),(639,133)],[(727,121),(730,151)],[(791,181),(791,182)]]
blade=[]
for (a,b) in bladepins:
    def bladepoint(p,off):
        x,y=p
        return V((grip.x+shaft.x*615+x-111,grip.y+off,grip.z+shaft.z*615+289-y))
    blade.append([bladepoint(a,-10),bladepoint(b,0),bladepoint(a,10)])
part('Blade',blade,[R['patch'](0,1/3,bladepins,(128,28,94,24)),R['patch'](2/3,1/3,bladepins,(128,28,94,24)),R['patch'](2/3,1,[[a,a] for a,b in bladepins],(158,66,11,15))],(False,True))
# Flatten the redundant centre vertices of planar end caps.
for name,indices in [('Socket',[12,13]),('Shaft',[8]),('Thumb.L',[8]),('Thumb.R',[8])]:
    obj=bpy.data.objects[name]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.dissolve_verts(bm,verts=[bm.verts[j] for j in indices])
    bm.to_mesh(obj.data)
    bm.free()

# The zigzag follows the lip, its underside and then the brow.
def badge(name,points,tris):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],tris)
    atlas=mesh.uv_layers.new(name='Atlas')
    art=mesh.uv_layers.new(name='Art')
    for f in mesh.polygons:
        if f.normal.y>0:f.flip()
        f.use_smooth=True
        for i,j in zip(f.loop_indices,f.vertices):
            x,y,z=points[j]
            atlas.data[i].uv=(117/256,1-88/128)
            art.data[i].uv=((x+475)/1254,1-(1389-z)/1254)
    atlas.active_render=True
    o=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(o)
    o.vertex_groups.new(name='Part '+name).add(range(len(points)),1,'REPLACE')
    return o
badge('Bolt',[(61,-183,1038),(-12,-205,1007),(-54,-205,960),(-18,-211,966),
              (-39,-199,891),(57,-194,991),(4,-209,982),(25,-213,955),
              (-21,-213,956),(-22,-202,949),(19,-202,949)],
      [(0,1,6),(1,2,3),(1,3,6),(6,3,5),(3,7,5),(3,8,7),(8,9,7),(9,10,7),(9,4,10)])
# Set scale in metres and report the budget
for o in B['pinned']():
    o.data.transform(Matrix.Scale(.002,4))
    o.data.update()
print('TRIS',sum(len(f.vertices)-2 for o in B['pinned']() for f in o.data.polygons))
B['pins'](OUT/'Pins.png',ART)
if 'pins' in sys.argv:sys.exit()

tex=D/'textures/Orphanode.png'
subprocess.run(['uv','run','--no-project','--with','pillow','python',str(D/'touch.py')],check=True)
# Keep the illustration's light and shade on the fur, while softening the black ink at the seams.
base=D/'textures/Base.png'
B['bake'](base,ART,cut=cut,colours=96,ink=0)
raw=views['load'](base)
touch=views['load'](D/'textures/Touch.png')
for x,y,w,h,amount in [(80,40,48,12,.29),(36,76,16,18,.44)]:
    region=np.s_[y:y+h,x:x+w,:3]
    touch[region]=(1-amount)*touch[region]+amount*np.clip(raw[region],.18,.99)
views['save'](D/'textures/Touch.png',touch)
B['bake'](tex,ART,touch=D/'textures/Touch.png',cut=cut,colours=96,ink=0)
base.unlink()
a=views['load'](tex)
a[:,:,:3]=a[:,:,:3].mean(2,keepdims=True)
# Two broad semicircular bites per half, plus the tips at the centre and sides.
for u in range(76):
    start,end=(0,35) if u<35 else (35,75)
    t=(u-start)/(end-start)
    depth=(11 if u<35 else 9)*(4*t*(1-t))**.92
    edge=round(127-depth+1*sin(u*.48))
    a[109:128,128+u,3]=np.arange(109,128)<edge
    for j in range(109,128):
        a[j,128+u,:3]=a[108,128+u,:3]*(1-.008*(j-108))
y,x=np.mgrid[:32,:45]
a[90:122,208:253,3]=((np.hypot(x-13,y-18)<13)|(np.hypot(x-31,y-13)<13))
a[:,:,:3]=np.round(a[:,:,:3]*88)/88
views['save'](tex,a)
B['material']('Orphanode',tex)
B['material']('Cloth',tex,cut,True)
eyes=bpy.data.materials['Orphanode'].copy()
eyes.name='Eyes'
head.data.materials.append(eyes)
for f in list(head.data.polygons)[:12]:f.material_index=1
for n in ['Blade','Shaft','Socket']:bpy.data.objects[n].select_set(True)
bpy.context.view_layer.objects.active=bpy.data.objects['Shaft']
bpy.ops.object.join()
bpy.context.object.name='ScytheMesh'
bpy.ops.object.select_all(action='DESELECT')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        s=area.spaces.active
        s.overlay.show_overlays=False
        s.shading.type='SOLID'
        s.shading.color_type='TEXTURE'
        s.shading.light='FLAT'
        s.region_3d.view_location=(0,0,1.33)
        s.region_3d.view_distance=4.4
        s.region_3d.view_rotation=V((.27,-1,.09)).to_track_quat('Z','Y')
        s.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Orphanode.blend'))
B['export'](P/'godot/Orphanode.glb')
