"""Gate 2 review. Run this in the candidate window, then touch.py with Pillow and finish.py in the window."""
from pathlib import Path
from math import pi, sin, cos
import bpy, runpy, bmesh
from mathutils import Vector as V

P = Path(bpy.data.filepath).parents[1]
assert P.name == 'Logibear' and 'candidates' in P.parts
assert not (P/'validation/locks/Shape.json').exists()
repo = next(d for d in P.parents if (d/'project.godot').exists())
tools = lambda name: runpy.run_path(str(repo/f'scripts/character_{name}.py'))
r, paint = tools('rings'), tools('paint')
ring, part, patch = r['ring'], r['part'], r['patch']
art = next((P/'references').glob('*.png'))
tex = P/'blender/textures/Logibear.png'
holes = [(421,254),(810,257),(604,1073),(625,150),(248,350),(976,370)]
scene = bpy.context.scene
if bpy.data.is_dirty and scene.get('draft'):
    raise ValueError('Inspect unsaved changes before rebuilding')
for obj in list(scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for m in list(bpy.data.meshes):
    if not m.users:
        bpy.data.meshes.remove(m)

# Front halves, from the right flank to the left, then across the spine.
def coat(name, rows, front, back, pins, clean, lids):
    rings = [[V((-w*cos(k*pi/5),y-d*sin(k*pi/5),z)) for k in range(10)] for z,y,w,d in rows]
    rear = [[(clean[0]+a,clean[1]+i*3) for a in (0,20)] for i in range(len(rows))]
    o, = part(name,rings,[patch(0,.5,pins,front),patch(.5,1,rear,back)])
    if name=='Torso':
        for f in o.data.polygons[40:50]:
            for i in f.loop_indices:
                v=o.data.vertices[o.data.loops[i].vertex_index].co
                if v.z<.7:
                    if abs(v.x)<.3:v.z=.643;v.x=.13 if v.x>0 else -.13
                    u=56+48*v.x if f.index<45 else 148-35*v.x
                    o.data.uv_layers['Atlas'].data[i].uv.x=u/256
        # Use X under the belly. A fan mapped by longitude pinches every stripe to a point.
        for face in o.data.polygons[-10:]:
            for i in face.loop_indices:
                v=o.data.vertices[o.data.loops[i].vertex_index].co
                u=192+38*v.x
                o.data.uv_layers['Atlas'].data[i].uv=(u/256,1-(126+2.72*v.y)/128)
    for v,z in zip(o.data.vertices[-2:],lids):
        v.co.z=z

coat('Torso',[(2.065,0,.435,.428),(1.855,0,.696,.638),(1.53,0,.865,.809),
              (1.128,0,.988,.956),(.818,0,1.008,.923),(.455,0,.806,.576)],
     (0,0,112,80),(112,0,72,66),
     [[(470,429),(545,412),(626,405),(718,408),(785,425)],
      [(410,512),(485,491),(600,478),(740,477),(825,508)],
      [(406,640),(475,610),(597,590),(737,575),(832,605)],
      [(389,769),(474,731),(595,710),(742,702),(831,743)],
      [(368,913),(467,864),(591,845),(743,837),(833,886)],
      [(325,1004),(460,974),(575,963),(702,980),(836,1008)]],(555,696),(2.127,.688))
coat('Skull',[(2.533,-.241,.197,.207),(2.408,-.266,.373,.36),(2.185,-.293,.489,.448),
              (1.992,-.283,.53,.46),(1.826,-.231,.422,.374)],
     (0,80,88,48),(88,80,32,48),
     [[(569,228),(615,216),(675,223)],[(496,263),(624,244),(734,254)],
      [(451,312),(534,289),(641,280),(735,288),(799,305)],
      [(425,360),(528,349),(637,344),(739,349),(825,356)],
      [(429,398),(535,379),(644,373),(762,381),(829,399)]],(502,315),(2.574,1.78))

def uv(o, f, i, tile, u, v, pin):
    x,y,w,h=tile
    o.data.uv_layers['Atlas'].data[i].uv=((x+.5+u*(w-1))/256,1-(y+.5+v*(h-1))/128)
    o.data.uv_layers['Art'].data[i].uv=(pin[0]/1254,1-pin[1]/1254)

def disc(name,centre,axis,spec,tile,source):
    # A raised bezel, with the pin on the dome following the drawn ellipse.
    n=12 if name=="Muzzle" else 8
    rings=[ring(V(centre)+V(axis)*a,w,h,axis,(0,0,1),n) for a,w,h in spec]
    if name=='Muzzle':
        rings=[[V(centre)+V(axis)*a+V((w*sin((k+.5)*2*pi/n),0,h*cos((k+.5)*2*pi/n))) for k in range(n)] for a,w,h in spec]
        from mathutils.bvhtree import BVHTree
        skull=bpy.data.objects['Skull'].data
        surface=BVHTree.FromPolygons([v.co for v in skull.vertices],[f.vertices[:] for f in skull.polygons])
        for p in rings[0]:
            p.y=surface.ray_cast(V((p.x,-2,p.z)),V((0,1,0)))[0].y+.009
    o,=part(name,rings,r['halves']([[(0,0)]]*len(spec),tile),(False,True))
    o.data.vertices[-1].co+=V(axis)*(.025 if name=="Muzzle" else .031)
    px,py,rx,ry=source
    for f in o.data.polygons:
        for i in f.loop_indices:
            j,k=divmod(o.data.loops[i].vertex_index,n)
            radius=spec[j][1]/spec[0][1] if j<len(spec) else 0
            angle=(k+(.5 if name=='Muzzle' else 0))*2*pi/n
            x,y=sin(angle)*radius,-cos(angle)*radius
            uv(o,f,i,tile,.5+.5*x,.5+.5*y,(px+rx*x,py+ry*y))
disc('Muzzle',(0,-.59,2.047),(0,-1,-.02),[(0,.241,.173),(.201,.169,.121)],(120,80,32,26),(645,337,80,48))
disc('Amber',(-.273,-.683,1.655),(-.32,-.90,.30),[(0,.196,.196),(.066,.143,.143)],(160,66,24,24),(514,516,74,65))
disc('Violet',(.298,-.862,.986),(.34,-.94,-.096),[(0,.209,.209),(.069,.153,.153)],(184,66,24,24),(721,794,80,73))

def weld(o):
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.00001)
    bm.to_mesh(o.data)
    bm.free()

for s,side in [(1,'.L'),(-1,'.R')]:
    axis=V((.27*s,-1,.06)).normalized()
    c=V((.515*s,-.18,2.475))
    spec=[(0,.333),(.096,.31),(.054,.086),(-.097,.299),(0,.333)]
    rows=[ring(c+axis*a,w,w,axis,(0,0,1),8) for a,w in spec]
    for v in rows[2]:v+=V((-.042*s,-.012,-.037))
    ear=(160 if s==1 else 192,92,32,32)
    o,=part('Ear'+side,rows,r['halves']([[(0,0)]]*5,ear),(False,False))
    for f in o.data.polygons:
        wall=f.index//8
        for i in f.loop_indices:
            j,k=divmod(o.data.loops[i].vertex_index,8)
            radius=spec[j][1]/(.31 if wall==1 else .299)
            x,y=sin(k*pi/4)*radius,-cos(k*pi/4)*radius
            if j==2:x,y=x-.135*s,y+.12
            if wall in (0,3):
                uv(o,f,i,(224,108,32,8),k/8,.36 if j in (0,4) else .15,(490+k*6,61+4*(j%2)))
                continue
            tile=ear if wall<2 else (224 if s==1 else 240,92,16,16)
            uv(o,f,i,tile,.5+.5*x,.5+.5*y,((811 if s==1 else 423)+x*112,248+y*112))
    weld(o)
    # Legs flare into the underside of the body.
    leg=[ring((s*x,y,z),w,d,corners=6) for x,y,z,w,d in
         [(.483,0,.773,.365,.429),(.51,-.008,.419,.346,.396),(.51,-.026,.147,.158,.165)]]
    for q in leg:
        centre=sum(q,V())/6
        width=q[1].x-centre.x
        depth=centre.y-q[0].y
        for k,v in enumerate(q):
            v.x=centre.x-width*cos(k*pi/3)/sin(pi/3)
            v.y=centre.y-depth*sin(k*pi/3)
    if s==1:
        # Follow the inside of the stripe at the ankle instead of jutting through it.
        leg[0][0].x=.231
        leg[1][0].x=.282
    pins=([[(737,920),(864,954)],[(715,1000),(894,994)],[(725,1051),(815,1062)]] if s==1 else
          [[(326,917),(476,918)],[(267,969),(445,971)],[(319,1057),(415,1052)]])
    legobj,=part('Leg'+side,leg,[patch(0,.5,pins,(120 if s==1 else 140,106,20,22)),
         patch(.5,1,pins,(224 if s==1 else 240,116,16,12))],(False,False))
    # Use a common lateral scale on all surfaces crossed by the ribbon.
    for face in legobj.data.polygons:
        rear=face.index%6>=3
        for i in face.loop_indices:
            v=legobj.data.vertices[legobj.data.loops[i].vertex_index].co
            if s==1:
                u=120+(v.x-.1)*52
                t=106.5+max(0,.49-v.z)*60
                if rear:
                    u-=8
                    t=66.5+max(0,.49-v.z)*37
            else:
                u=240+(v.x+.51)*40
                if rear:u=232
                t=116.5+max(0,.49-v.z)*31
            legobj.data.uv_layers['Atlas'].data[i].uv=(u/256,1-t/128)
    foot=[ring((s*.51,-.045,z),w,d,corners=8) for z,w,d in [(.212,.196,.217),(0,.232,.269)]]
    o,=part('Foot'+side,foot,r['halves']([[(357,1077),(433,1081)],[(358,1110),(442,1124)]],(208,66,28,14)),(False,True))
    for f in o.data.polygons[8:]:
        for i in f.loop_indices:
            v=o.data.vertices[o.data.loops[i].vertex_index].co
            a,b=(v.x-s*.51)/.232,(v.y+.045)/.269
            uv(o,f,i,(236,66,20,20),.5+.5*a,.5+.5*b,(380+a*76,1164+b*40))

    # The seal is planar, so a centre vertex would only split two extra faces.
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.dissolve_verts(bm,verts=[bm.verts[16]])
    bm.to_mesh(o.data)
    bm.free()

# Shoulder stubs and gauntlets. Radial profile folds inward at the lip.
C=V((.908,-.495,1.838))
axis=V((.365,-.332,-.87)).normalized()
profile=[(0,.156),(.061,.296),(.179,.248),(.849,.487),(1.184,.379),(1.184,.303)]
rows=[ring(C+axis*z,w,w,axis,corners=8) for z,w in profile]
# The cuff and stub share the aperture. Both ends move together at rest.
stub=[ring((.475,-.313,1.891),.127,.126,(.32,-.225,-.07),corners=8),rows[0]]
arms=part('Arm.L',stub,r['halves']([[(503,338),(535,340)],[(503,348),(535,352)]],(208,80,14,10)),(False,False),True)
# Collapse only the two pairs at the buried shoulder end. The cuff stays octagonal.
for arm in arms:
    bm=bmesh.new()
    bm.from_mesh(arm.data)
    bm.verts.ensure_lookup_table()
    for a,b in [(2,3),(6,7)]:
        bm.verts[a].co=bm.verts[b].co=bm.verts[a].co.lerp(bm.verts[b].co,.5)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:8],dist=.00001)
    bm.to_mesh(arm.data)
    bm.free()
rows=[q[-2:]+q[:-2] for q in rows]
pins=[[(864,502),(906,446),(944,446)],[(886,551),(946,479),(1000,482)],
      [(882,642),(986,555),(1082,567)],[(852,740),(988,635),(1164,683)],
      [(891,829),(1024,772),(1178,821)],[(913,868),(1027,824),(1162,853)],[(943,866),(1037,850),(1128,860)]]
back=[[(1020,639),(1060,645)]]*6
pins=pins[:6]
gaunts=part('Gauntlet.L',rows,[patch(0,.5,pins,(184,0,54,66)),patch(.5,1,back,(238,0,18,66))],(False,True),True)
for obj in gaunts:
    sign=1 if obj.name.endswith('.L') else -1
    end=C+axis*.686
    obj.data.vertices[-1].co=V((end.x*sign,end.y,end.z))
    for f in obj.data.polygons:
        for i in f.loop_indices:
            row=obj.data.loops[i].vertex_index//8
            x=obj.data.uv_layers['Atlas'].data[i].uv.x
            obj.data.uv_layers['Atlas'].data[i].uv=(x,1-[.5,5.5,10.5,31.5,44.5,55.5,65.5][row]/128)
# The tips ride above the cuff, bases follow the actual octagonal facets.
for k in (1,2,3):
    normal=(rows[3][2]-C-axis*.849).normalized()
    tangent=(rows[3][4]-C-axis*.849).normalized()
    angle=(k-2)*.601
    radial=normal*cos(angle)+tangent*sin(angle)
    across=tangent*cos(angle)-normal*sin(angle)
    verts=[]
    outline=[(-.066,.617),(-.033,.764),(-.078,.849),(-.062,.929),(.012,.987),(.073,.919),(.065,.849),(.003,.863)]
    for i,(x,t) in enumerate(outline):
        radius=.487-abs(t-.849)*(.108/.335 if t>.849 else .239/.670)
        def support(a):
            return (radius*cos(pi/8)-x*sin(a-angle))/cos(a-angle)
        d=min(support(a*pi/8) for a in (-3,-1,1,3) if abs(a*pi/8-angle)<pi/2)
        verts.append(C+axis*t+radial*(d+(.035 if i==7 else .004))+across*x)
    for sign,suffix in [(1,'.L'),(-1,'.R')]:
        mesh=bpy.data.meshes.new('Drop')
        mesh.from_pydata([(v.x*sign,v.y,v.z) for v in verts],[],[(i,(i+1)%7,7) for i in range(7)])
        if mesh.polygons[0].normal.dot(V((sign*radial.x,radial.y,radial.z)))<0:
            mesh.flip_normals()
        obj=bpy.data.objects.new('Drop'+str(k)+suffix,mesh)
        scene.collection.objects.link(obj)
        mesh.uv_layers.new(name='Atlas')
        mesh.uv_layers.new(name='Art')
        obj.vertex_groups.new(name='Part '+obj.name).add(range(8),1,'REPLACE')
        for f in mesh.polygons:
            f.use_smooth=True
            for i in f.loop_indices:
                x,t=outline[mesh.loops[i].vertex_index]
                a,b=.5+x/.158,(t-.617)/.37
                uv(obj,f,i,(224,80,12,12),a,b,(1009+33*b+x*280,663+103*b))
        mesh.uv_layers.active=mesh.uv_layers['Atlas']
        mesh.uv_layers.active.active_render=True

tail=[ring((0,y,.735),w,w,(0,1,0),(0,0,1),6) for y,w in [(.727,.143),(.912,.159)]]
o,=part('Tail',tail,r['halves']([[(551,685),(572,686)],[(540,724),(563,718)]],(152,80,8,10)),(False,True))
o.data.vertices[-1].co.y+=.077

# Two capped arcs of a triangular rail. The outer ridge is behind the broad front.
mesh=bpy.data.meshes.new('Halo')
verts,faces=[],[]
steps=9
for sign in (1,-1):
    offset=len(verts)
    for k in range(steps+1):
        a=.046+(pi-.092)*k/steps
        for w,h,depth in [(1.38,1.536,1.073),(1.184,1.342,1.046),(1.345,1.503,1.185)]:
            verts.append((sign*w*sin(a),depth-.082,1.615+h*cos(a)))
        j=offset+3*k
        if k:
            for side in range(3):
                l,r=j+side,j+(side+1)%3
                faces.append([l-3,r-3,r,l])
    faces.extend([[offset,offset+1,offset+2],[j+2,j+1,j]])
mesh.from_pydata(verts,[],faces)
bm=bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
bm.to_mesh(mesh)
bm.free()
o=bpy.data.objects.new('Halo',mesh)
scene.collection.objects.link(o)
o.vertex_groups.new(name='Part Halo').add(range(len(verts)),1,'REPLACE')
mesh.uv_layers.new(name='Atlas')
mesh.uv_layers.new(name='Art')
for f in mesh.polygons:
    f.use_smooth=True
    for i in f.loop_indices:
        j=mesh.loops[i].vertex_index%30
        u,v=(j//3)/steps,[0,.61,1][j%3]
        uv(o,f,i,(224,108,32,8),u,v,(490+78*u,52-17*u+39*v))
mesh.uv_layers.active=mesh.uv_layers['Atlas']
mesh.uv_layers.active.active_render=True
bpy.context.view_layer.update()
counts={o.name:sum(len(f.vertices)-2 for f in o.data.polygons) for o in scene.objects}
print(counts,sum(counts.values()))
paint['pins'](P/'validation/Pins.png',art,holes=holes)
paint['bake'](tex,art,holes=holes,colours=124)
for obj in scene.objects:
    obj["draft_uv"]=[a for l in obj.data.uv_layers["Atlas"].data for a in l.uv]
