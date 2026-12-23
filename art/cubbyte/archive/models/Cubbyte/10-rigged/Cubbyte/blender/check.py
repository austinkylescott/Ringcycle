import bpy as B
from mathutils.bvhtree import BVHTree
for o in B.data.objects:
 if o.type!='MESH':continue
 mesh=o.data
 adj=[set() for v in mesh.vertices]
 for e in mesh.edges:
  a,b=e.vertices;adj[a].add(b);adj[b].add(a)
 ids={}
 components=[]
 for i in range(len(adj)):
  if i in ids:continue
  stack=[i];part=[]
  while stack:
   k=stack.pop()
   if k in ids:continue
   ids[k]=len(components);part.append(k);stack.extend(adj[k])
  components.append(part)
 faces=[list(f.vertices) for f in mesh.polygons]
 print(o.name,[len(c) for c in components])
 # Each hand claw is one connected patch of ivory triangles on the arm.
 for part in (c for c in components if len(c)==121):
  nail=set()
  for poly in mesh.polygons:
   if poly.vertices[0] in part and all(.78<mesh.uv_layers.active.data[i].uv.x<.88 and .46<mesh.uv_layers.active.data[i].uv.y<.55 for i in poly.loop_indices):
    nail.update(poly.vertices)
  sizes=[]
  while nail:
   group={nail.pop()}
   while True:
    more=set().union(*(adj[i] for i in group)) & nail
    if not more:break
    group.update(more);nail.difference_update(more)
   sizes.append(len(group))
  print('claws',sizes)
  assert sizes==[13,13,13]
 for frame in range(1,158):
  B.context.scene.frame_set(frame)
  vs=[v.co.copy() for v in o.evaluated_get(B.context.evaluated_depsgraph_get()).data.vertices]
  tree=BVHTree.FromPolygons(vs,faces,all_triangles=True)
  contacts=[set() for _ in components];cross=set()
  for a,b in tree.overlap(tree):
   if b<=a or set(faces[a])&set(faces[b]):continue
   k,l=ids[faces[a][0]],ids[faces[b][0]]
   if k==l:cross.add((k,*sorted(set((v-min(components[k]))//8 for v in faces[a]+faces[b]))))
   else:contacts[k].add(l);contacts[l].add(k)
  if frame==1:
   required=[(k,l) for k,neighbors in enumerate(contacts) for l in neighbors if k<l and (len(components[k])==32 and len(components[l])==8 or len(components[k])==84 and len(components[l]) in (121,48) or len(components[k])==48 and len(components[l])==32)]
   # All cranial attachments are rigid. Check them against their parent surface.
   required=sorted(set(required+[(0,1),(1,2),(0,3),(0,4),(0,5)]+([(0,6)] if o.name=='OlderSkin' else [])))
   print('connected',all(contacts),len(required))
  for k,l in required:
   if l not in contacts[k]:print(frame,'lost contact',k,l)
  if cross or not all(contacts):print(frame,'internal',sorted(cross),'isolated',[i for i,c in enumerate(contacts) if not c])
