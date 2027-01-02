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
from mathutils.bvhtree import BVHTree
import numpy as np
groups={'Head':['Skull','Muzzle','Ear.L','Ear.R'],'Torso':['Torso','Amber','Violet','Tail'],'Ring':['Halo'],'Skull':['Skull','Muzzle'],'Ears':['Ear.L','Ear.R']}
for k in ('.L','.R'):
    groups['G'+k]=['Gauntlet'+k+'Mesh']+['Drop'+str(i)+k for i in [1,2,3]]
    groups['Leg'+k]=['Leg'+k+'Mesh','Foot'+k+'Mesh']
    groups['Arm'+k]=['Arm'+k+'Mesh']
pairs=[(g,n) for g in ['G.L','G.R'] for n in ['Head','Torso','Leg.L','Leg.R','Ring']]+[('G.L','G.R'),('Ring','Torso'),('Ring','Skull'),('Ring','Ears'),('Leg.L','Leg.R')]
best={p:(10,0) for p in pairs}
hits={p:[] for p in pairs}
bad=[]
previous={}
slide=0
heights=[]
torso_low=[]
seam=[]
def group(names):
    pts=[];faces=[]
    for n in names:
        off=len(pts)
        pts.extend(points[n])
        faces.extend([[i+off for i in f] for f in tri[n]])
    edges=np.array(list({tuple(sorted((a,b))) for face in faces for a,b in zip(face,face[1:]+face[:1])}))
    v=np.array(pts)
    e=v[edges]
    return BVHTree.FromPolygons(pts,faces,all_triangles=True),pts,e,e.min(1),e.max(1)
def dot(a,b):return np.einsum('ij,ij->i',a,b)
def gap(A,B,cap):
    a,p,u,lo,hi=A
    b,q,v,low,high=B
    if a.overlap(b):return 0
    if fast or cap==0:return 1
    cap=min(cap,min(b.find_nearest(x)[3] for x in p),min(a.find_nearest(x)[3] for x in q))
    # Interior minima on skew edges. Endpoints already covered by nearest triangles.
    m=np.ones((len(u),len(v)),bool)
    for i in range(3):
        m&=(lo[:,None,i]<high[None,:,i]+cap)&(low[None,:,i]<hi[:,None,i]+cap)
    x,y=np.nonzero(m)
    if not len(x):return cap
    h=u[x,1]-u[x,0];k=v[y,1]-v[y,0];w=u[x,0]-v[y,0]
    aa,bb,cc,dd,ee=dot(h,h),dot(h,k),dot(k,k),dot(h,w),dot(k,w)
    det=aa*cc-bb*bb
    t=bb*ee-cc*dd;r=aa*ee-bb*dd
    use=(t>0)&(r>0)&(t<det)&(r<det)
    if not use.any():return cap
    d=w[use]+(h[use]*t[use,None]-k[use]*r[use,None])/det[use,None]
    return min(cap,float(np.sqrt(dot(d,d).min())))
fast=globals().get('quick',False)
# Sample both atlas colours where each left leg triangle crosses the torso.
from mathutils.geometry import intersect_ray_tri,barycentric_transform
img=tool('views')['atlas'](O['Torso'].data.materials[0])
pixels=np.array(img.pixels[:]).reshape(128,256,4)
def colour(n,i,p):
    coords=[points[n][j] for j in tri[n][i]]
    m=O[n].data
    u,v,_=barycentric_transform(p,*coords,*[m.uv_layers['Atlas'].data[j].uv.to_3d() for j in m.loop_triangles[i].loops])
    r,g,b,_=pixels[int(v*128),int(u*256)]
    return r>.5 and r>b*1.7 and g>b*1.4
def contact(k):
    a,b='Torso','Leg'+k+'Mesh'
    overlap=group([a])[0].overlap(group([b])[0])
    if not overlap:bad.append(('seam gap',k,f))
    if k=='.R':return
    body=O["Guardian"].pose.bones["Body"]
    rest=body.bone.matrix_local@body.matrix.inverted()
    count=0
    for i,j in overlap:
        A=[points[a][q] for q in tri[a][i]]
        B=[points[b][q] for q in tri[b][j]]
        ends=[]
        for x,y in ((A,B),(B,A)):
            for start,end in zip(x,x[1:]+x[:1]):
                p=intersect_ray_tri(*y,end-start,start)
                if p and (end-p).dot(end-start)>=-1e-6:ends.append(p)
        if len(ends)>=2:
            for h in range(17):
                p=ends[0].lerp(ends[-1],h/16)
                if (rest@p).x<.41 and colour(a,i,p) and colour(b,j,p):count+=1
    seam.append(count)
tri={}
for o in S.objects:
    if o.type=='MESH':
        o.data.calc_loop_triangles()
        tri[o.name]=[list(t.vertices) for t in o.data.loop_triangles]
for f in range(S.frame_end+1):
    S.frame_set(f)
    deps=bpy.context.evaluated_depsgraph_get()
    points={n:[o.matrix_world@v.co for v in o.data.vertices] for n in tri for o in [O[n].evaluated_get(deps)]}
    g={n:group(names) for n,names in groups.items()}
    for pair in pairs:
        dist=gap(g[pair[0]],g[pair[1]],best[pair][0])
        if dist==0:hits[pair].append(f)
        best[pair]=min(best[pair],(dist,f))
    low=[]
    for k in ['.L','.R']:
        if group(['Torso'])[0].overlap(group(['Foot'+k+'Mesh'])[0]):bad.append(('cuff',k,f))
        if 94<=f<=96 and max(abs(v.z) for v in points['Gauntlet'+k+'Mesh'][32:48])>.00001:bad.append(('uneven rim',k,f))
    heights.append([min(v.z for v in g['G'+k][1]) for k in ('.L','.R')])
    torso_low.append(min(v.z for v in points['Torso']))
    if min(p.z for p in points['Halo'])<0:bad.append(('ring ground',f))
    for k in ['.L','.R']:
        contact(k)
        key='Arm'+k+'Mesh'
        tree=g['Arm'+k][0]
        if any(set(tri[key][i]).isdisjoint(tri[key][j]) for i,j in tree.overlap(tree)):
            bad.append(('stub self',k,f))
        if heights[-1][k=='.R']<-.00001:bad.append(('gauntlet ground',k,f))
        for name in ('Arm','Leg'):
            if not g[name+k][0].overlap(g['Torso'][0]):bad.append((name,k,f))
        foot=np.array(points['Foot'+k+'Mesh'])
        height=foot[:,2].min()
        low.append(height)
        # Only the scheduled step intervals may lift a sole from the floor.
        offset=0 if k=='.L' else 12
        steps={0:.0315,48:.078,72:.026,96:.026,168:.0315}
        expected=0
        for start,amount in steps.items():
            t=(f-start-offset)/12
            if 0<t<1:expected=amount*np.sin(np.pi*t*t*(3-2*t))
        if abs(height-expected)>.00001:bad.append(('unexpected lift',k,f))
        if k in previous and max(height,previous[k][:,2].min())<.0001:
            slide=max(slide,np.max(np.abs(foot-previous[k])))
        previous[k]=foot
        if not set(tuple(round(q,4) for q in v) for v in points['Gauntlet'+k+'Mesh'][:8])<=set(tuple(round(q,4) for q in v) for v in points['Arm'+k+'Mesh']):
            if max(min((v-w).length for w in points['Arm'+k+'Mesh']) for v in points['Gauntlet'+k+'Mesh'][:8])>.0001:bad.append(('wrist',k,f))
    if abs(min(low))>.00001:bad.append(('ground',f))
S.frame_set(24)
for key in ('Shape','Paint'):lock['verify'](L/(key+'.json'))
print('No shared gold on seam',[i for i,n in enumerate(seam) if not n])
print('lowest torso',min(torso_low))
for a,b in [(0,47),(48,71),(72,83),(84,93),(94,96),(97,108),(109,120),(121,192)]:
    print(a,b,np.round(np.min(heights[a:b+1],axis=0),6))
print('floor contact',[i for i,h in enumerate(heights) if min(h)<.00001])
for p,(d,f) in best.items():
    if not fast or hits[p]:print(*p,round(d,6),f,'hits',hits[p])
print('ground slide',slide,'joint/ground errors',len(bad),bad[:10])
assert min(seam)>0 and not any(hits.values()) and not bad and slide<.00001
