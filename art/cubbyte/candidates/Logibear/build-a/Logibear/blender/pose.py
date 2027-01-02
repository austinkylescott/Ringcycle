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
from math import radians,sin,cos,pi
import json
for key in ('Shape','Paint'):lock['verify'](L/(key+'.json'))
prior=json.loads((L/'Pose.json').read_text())['poses']
rig=O['Guardian']
B=rig.data.bones
T=Matrix.Translation
def rot(a,b,c):
    return Matrix.Rotation(radians(c),4,'Z')@Matrix.Rotation(radians(a),4,'X')@Matrix.Rotation(radians(b),4,'Y')
def around(p,r):return T(p)@r@T(-Vector(p))
def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
def mix(a,b,t):return Vector(a).lerp(Vector(b),t)
rest=(.908,-.495,1.838,.365,-.332,-.87)
hang=(.89,-.59,1.80,.29,-.525,-.84)
guard=(.765,-.81,1.815,-.335,-.91,-.32)
up=(.958,-.55,1.94,.37,-.34,.905)
reach=(.847,-.712,1.823,-.108,-1,.025)
# Body shift, pitch/roll/yaw, head angles, two cuff origins and directions, foot offsets, halo lift and bank.
poses={
'Rest':((0,0,0),(0,0,0),(0,0,0),rest,rest,(0,0),(0,0),(0,0)),
'Illustration':((0,-.015,-.015),(-2,0,0),(-7,0,0),hang,hang,(.045,0),(.045,0),(.045,3)),
'Guard':((0,.03,-.07),(3,0,0),(-11,0,0),guard,guard,(.045,0),(.045,0),(-.01,-5)),
'Stride':((.145,-.164,-.061),(6,6,15),(-13,-4,-13),(1.093,-.332,1.84,.466,.363,-.75),(.811,-.762,1.81,-.03,-.94,-.37),(.067,-.387),(.075,.16),(.09,-13)),
'Crouch':((0,.015,-.127),(19,0,0),(-31,0,0),(1.134,-.805,1.725,0,-sin(radians(19)),-cos(radians(19))),(1.134,-.805,1.725,0,-sin(radians(19)),-cos(radians(19))),(.19,0),(.19,0),(.12,5)),
'ReachUp':((-.055,-.02,-.012),(-3,-3,5),(-19,-5,19),up,hang,(.045,0),(.045,0),(.067,-9)),
'ReachForward':((.045,-.055,-.055),(5,2,-7),(-12,0,7),reach,hang,(.045,0),(.045,0),(.045,8)),
'HeadTurn':((-.035,0,-.02),(0,-1,-5),(-7,-9,-32),hang,rest,(.045,0),(.045,0),(.015,5))}
step=24
keys=list(poses.values())+[poses['Rest']]
S.frame_start=0
S.frame_end=step*len(poses)
S.render.fps=24
S.timeline_markers.clear()
for i,n in enumerate(poses):S.timeline_markers.new(n,frame=i*step)
rig.animation_data_clear()
if 'GuardianPoses' in bpy.data.actions:bpy.data.actions.remove(bpy.data.actions['GuardianPoses'])
action=bpy.data.actions.new('GuardianPoses')
rig.animation_data_create().action=action
rig.animation_data.action_slot=action.slots.new('OBJECT',rig.name)
for f in range(S.frame_end+1):
    i=min(f//step,len(poses)-1)
    t=f/step-i
    a,b=keys[i:i+2]
    def blend(j,lag=0):return mix(a[j],b[j],ease((t-lag)/(1-lag)))
    brace=ease((t-.02)/.76) if i==3 else 1-ease(t) if i==4 else 0
    stride=ease(t) if i==2 else 1-brace if i==3 else 0
    if i==3:
        def blend(j,lag=0):return mix(a[j],b[j],ease((t-lag)/(.76 if j!=7 else .81)))
    body=T(blend(0))@around(B['Body'].head_local,rot(*blend(1)))
    head=blend(2,.06)
    lift,bank=blend(7,.19)
    trans={'Root':Matrix.Identity(4),'Body':body,
           'Head':body@T((0,0,-.00125*abs(head.x)))@around(B['Head'].head_local,rot(*head)),
           'Ring':body@T((0,.032*abs(bank)/9,lift))@around(B['Ring'].head_local,rot(.24*bank,bank,0))}
    # The halo trails the shift and rocks back independently of the forward lean.
    centre=B['Ring'].head_local
    trail=(1-ease(t)) if i==3 else stride
    trans['Ring']=T((-.29*trail,.54*brace,.02*brace))@around(trans['Ring']@centre,rot(-33*brace,0,-10*trail))@trans['Ring']
    for j,(s,k) in enumerate([(1,'.L'),(-1,'.R')]):
        r=ease((t-.116)/.884)
        if i==3:r=ease((t-.15)/.73)
        if i==4:r=ease(t)
        u,v=a[3+j],b[3+j]
        x,y,z=mix(u[:3],v[:3],r)
        d=Vector((s*u[3],*u[4:])).normalized()
        end=Vector((s*v[3],*v[4:])).normalized()
        axis=d.rotation_difference(end)
        d=Quaternion().slerp(axis,r)@d
        arc=sin(pi*r)**2
        wrist=Vector((s*x,y,z))
        if i in (2,3) and j==0:wrist.x+=.102*arc
        if i in (1,2,4,5):wrist+=Vector((.032*s,-.035,0))*arc
        src=B['Gauntlet'+k].head_local
        root=B['Arm'+k].head_local
        turn=(src-root).rotation_difference(wrist-root)
        # Carry the hidden shoulder attachment with the sweep of the cuff.
        follow=(wrist-src)*.34
        trans['Arm'+k]=body@T(follow)@around(root,turn.to_matrix().to_4x4())
        q=Vector((.365*s,-.332,-.87)).normalized().rotation_difference(d)
        trans['Gauntlet'+k]=body@T(wrist)@q.to_matrix().to_4x4()@T(-src)
        if i in (3,4):
            # Resolve the actual octagonal rim against the floor, then hold the contact.
            M=trans['Gauntlet'+k]
            height=min((M@v.co).z for v in O['Gauntlet'+k+'Mesh'].data.vertices)
            plant=r if i==3 else 1-r
            M.translation.z+=max(.000002-height,(.000002-height)*plant)
        h=ease(2*t-j)
        diff=Vector(a[5+j])-Vector(b[5+j])
        x,y=mix(a[5+j],b[5+j],h)
        foot=Vector((s*x,y,min(.026 if i in (3,4) else .078,.7*diff.length)*sin(pi*h)))
        trans['Foot'+k]=T(foot)
        pivot=B['Leg'+k].head_local
        knee=Vector((s*.51,0,.419))
        trans['Leg'+k]=T((body@knee-knee)*.63+foot*.37+Vector((-.054*s,-.052,.018))*brace)
    for bone in B:
        p=rig.pose.bones[bone.name]
        parent=trans[bone.parent.name] if bone.parent else Matrix.Identity(4)
        loc,q,_=((parent@bone.matrix_local).inverted()@trans[bone.name]@bone.matrix_local).decompose()
        if p.rotation_quaternion.dot(q)<0:q.negate()
        p.rotation_mode='QUATERNION'
        p.location=loc
        p.rotation_quaternion=q
        for path in ['location','rotation_quaternion']:p.keyframe_insert(path,frame=f)
for curve in action.layers[0].strips[0].channelbag(rig.animation_data.action_slot).fcurves:
    for pt in curve.keyframe_points:pt.interpolation='LINEAR'
S.frame_set(0)
now=lock['bones'](prior)
for name in prior:
    if name not in ('Stride','Crouch'):assert now[name]==prior[name],name
print('Ready',S.frame_end)
