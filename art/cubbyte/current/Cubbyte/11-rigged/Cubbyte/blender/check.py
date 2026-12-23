"""Mesh and motion checks on the saved .blend. blender -b blender/Cubbyte.blend -P blender/check.py
Exit status 1 when a hard requirement fails. Contacts between separate solid parts are reported, not failed."""
import bpy as B, bmesh, sys
from math import *
from collections import Counter, defaultdict
from mathutils.bvhtree import BVHTree
LABELS='Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead'.split()
S=B.context.scene;bad=[]
def need(ok,text):
 print('pass' if ok else 'FAIL',text)
 if not ok:bad.append(text)
for name in ('Older','Younger'):
 rig=B.data.objects[name];o=B.data.objects[name+'Skin'];mesh=o.data;faces=[list(f.vertices) for f in mesh.polygons];n=len(faces)
 bm=bmesh.new();bm.from_mesh(mesh);need(all(e.is_manifold for e in bm.edges),f'{name}: closed, every edge shared by two faces');need(min(f.calc_area() for f in bm.faces)>1e-7,f'{name}: no degenerate triangle')
 adj=defaultdict(set)
 for e in mesh.edges:a,b=e.vertices;adj[a].add(b);adj[b].add(a)
 comp={};comps=[]
 for i in range(len(mesh.vertices)):
  if i in comp:continue
  st=[i];part=[]
  while st:
   k=st.pop()
   if k in comp:continue
   comp[k]=len(comps);part.append(k);st.extend(adj[k])
  comps.append(part)

 order=o['parts'].split();tag=[order[d.value] for d in mesh.attributes['part'].data]
 kind=[Counter(tag[f] for f in range(n) if comp[faces[f][0]]==c).most_common(1)[0][0] for c in range(len(comps))]
 def group(c):
  t=Counter()
  for v in comps[c]:
   for g in mesh.vertices[v].groups:t[o.vertex_groups[g.group].name]+=g.weight
  return t.most_common(1)[0][0]
 owner=[group(c) for c in range(len(comps))];count=Counter((k,w) for k,w in zip(kind,owner) if k in('claw','toe'))
 need(count=={('claw','Hand.L'):3,('claw','Hand.R'):3,('toe','Foot.L'):3,('toe','Foot.R'):3},f'{name}: three claws on every hand and foot')
 need(800<=n<=2000,f'{name}: {n} triangles, {len(comps)} solid parts');need(len(rig.data.bones)==18,f'{name}: 18 bones')
 for c in range(len(comps)):
  v=sum((mesh.vertices[a].co.dot(mesh.vertices[b].co.cross(mesh.vertices[d].co)) for a,b,d in (f for f in faces if comp[f[0]]==c)),0.)/6
  if v<=0:bad.append(f'{name} part {c} {kind[c]} inside out');print('FAIL',bad[-1])
 w=[sum(g.weight for g in v.groups) for v in mesh.vertices];need(max(abs(x-1) for x in w)<1e-4,f'{name}: skin weights sum to one')
 # texel density: UV texels per model unit, 5-95 percentile per part
 uv=mesh.uv_layers.active.data;dens=defaultdict(list)
 for f in mesh.polygons:
  p=[uv[i].uv for i in f.loop_indices];a=abs((p[1]-p[0]).cross(p[2]-p[0]))/2*128*128
  if a>0:dens[tag[f.index]].append(sqrt(a/f.area))
 print('texels per unit',{k:[round(sorted(v)[int(len(v)*q)],0) for q in(.05,.5,.95)] for k,v in dens.items() if k in('head','muzzle','limb','fist','foot','ear')})
 base=None;lost=defaultdict(list);cross=defaultdict(list);touch=defaultdict(list);ground={}
 for frame in range(1,S.frame_end+1):
  S.frame_set(frame);ev=o.evaluated_get(B.context.evaluated_depsgraph_get());vs=[v.co.copy() for v in ev.data.vertices]
  pairs=set();inner=Counter()
  for a,b in BVHTree.FromPolygons(vs,faces,all_triangles=True,epsilon=0).overlap(BVHTree.FromPolygons(vs,faces,all_triangles=True,epsilon=0)):
   if b<=a or set(faces[a])&set(faces[b]):continue
   k,l=comp[faces[a][0]],comp[faces[b][0]]
   if k==l:inner[(kind[k],owner[k],tag[a],tag[b])]+=1
   else:pairs.add((min(k,l),max(k,l)))
  if base is None:base=pairs;need(len({c for p in pairs for c in p})==len(comps),f'{name}: every solid part is seated in a neighbour at rest')
  for p in base-pairs:lost[p].append(frame)
  for k,c in inner.items():cross[k].append((frame,c))
  if (frame-1)%12==0:
   for p in pairs-base:touch[(frame-1)//12].append(tuple(sorted((kind[q]+':'+owner[q] for q in p))))
   m=ev.matrix_world;feet=[(m@vs[v]).z for c in range(len(comps)) if kind[c] in('foot','toe') or owner[c].startswith('Foot') for v in comps[c]];ground[LABELS[(frame-1)//12]]=round(min((m@v).z for v in vs),3)
 print('self-crossing inside one skin',{k:f'{len(v)} frames, worst {max(c for _,c in v)} pairs at frame {max(v,key=lambda q:q[1])[0]}, poses {sorted({LABELS[round((f-1)/12)] for f,_ in v})}' for k,v in cross.items()} or 'none')
 hard=[p for p in lost if {kind[p[0]],kind[p[1]]}&{'claw','toe','nose','ear','hair'}]
 need(not hard,f'{name}: claws, nose, ears and hair stay seated through all {S.frame_end} frames'+str([(kind[a],kind[b],owner[a],owner[b],lost[(a,b)][:3]) for a,b in hard]))
 print('other rest contacts that open',{(kind[a]+':'+owner[a],kind[b]+':'+owner[b]):f'{len(f)} frames from {f[0]}' for (a,b),f in lost.items() if (a,b) not in hard} or 'none')
 print('new contacts at key poses',{LABELS[k]:sorted(set(v)) for k,v in touch.items()});print('lowest point',ground)
print('CHECK','FAILED '+str(bad) if bad else 'PASSED');sys.exit(1 if bad else 0)
