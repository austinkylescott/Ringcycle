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
assert 'Guardian' not in O
for key in ('Shape','Paint'):lock['verify'](L/(key+'.json'))
rig=O.new('Guardian',bpy.data.armatures.new('Guardian'))
S.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
bones=rig.data.edit_bones
def bone(n,p,t,parent=None):
    b=bones.new(n)
    b.head=p
    b.tail=t
    if parent:b.parent=bones[parent]
bone('Root',(0,0,0),(0,0,.35))
bone('Body',(0,0,.75),(0,0,1.83),'Root')
bone('Head',(0,-.25,1.94),(0,-.25,2.52),'Body')
bone('Ring',(0,1,1.615),(0,1,2.2),'Body')
for s,k in [(1,'.L'),(-1,'.R')]:
    wrist=(.908*s,-.495,1.838)
    bone('Arm'+k,(.475*s,-.313,1.891),wrist,'Body')
    bone('Gauntlet'+k,wrist,(1.34*s,-.888,.81),'Arm'+k)
    bone('Leg'+k,(.483*s,0,.773),(.51*s,-.026,.147),'Body')
    bone('Foot'+k,(.51*s,-.026,.147),(.51*s,-.27,.147),'Leg'+k)
bpy.ops.object.mode_set(mode='OBJECT')
for o in S.objects:
    if o.type!='MESH':continue
    n=o.name.removesuffix('Mesh')
    k=n[-2:]
    group='Body'
    if n in ('Skull','Muzzle','Ear.L','Ear.R'):group='Head'
    elif n=='Halo':group='Ring'
    elif n.startswith(('Arm','Foot','Leg','Gauntlet')):group=n
    elif n.startswith('Drop'):group='Gauntlet'+k
    for v in o.data.vertices:
        name=group
        if n.startswith('Arm') and abs(v.co.x)>.69:name='Gauntlet'+k
        if n.startswith('Leg'):
            if v.co.z>.6:name='Body'
            if v.co.z<.25:name='Foot'+k
        (o.vertex_groups.get(name) or o.vertex_groups.new(name=name)).add([v.index],1,'REPLACE')
    o.parent=rig
    o.modifiers.new('Guardian','ARMATURE').object=rig
for key in ('Shape','Paint'):lock['verify'](L/(key+'.json'))
bpy.ops.wm.save_mainfile()
