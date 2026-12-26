"""Second stage. Camera fixed from solve.py. One fist, foot and shin per brother with mirrored
left/right, ears as planar octagons, hair outlines dropped on a leaning plane, torso seat.
Remaining image residual is removed by an in-plane shift of the individual corner, capped at
CAP units, so left/right irregularity in the concept survives without distorting depth.
Run: python refine.py FIT.json OUT.json"""
import sys, json
import numpy as np
from pathlib import Path
from scipy.optimize import least_squares
fitp,outp=sys.argv[1:3]; sys.argv=['refine','x']
sys.path.insert(0,str(Path(__file__).parent))
import solve as S
from landmarks import *
CAP=.03
REACH={'Older.L':-.02,'Older.R':-.12,'Younger.L':-.08,'Younger.R':-.08}
fit=json.load(open(fitp)); cam=S.camera(np.array([fit['focal']/200,fit['elevation'],fit['height']]))
f,cc,Rc=cam; proj=lambda X:S.project(np.atleast_2d(X),cam)
out=dict(camera=dict(focal=f,elevation=fit['elevation'],height=fit['height'],position=cc.tolist()),parts={},snap={})
def ob(L): return np.array([l[:2] for l in L.values()],float),np.array([l[2] if len(l)>2 else 1. for l in L.values()])
def snap(W,o,scale,R,tag,cap=CAP):
    """world shift parallel to the image plane, returned in local units"""
    q=(W-cc)@Rc.T; e=(o-proj(W))[0]; d=np.array([e[0],e[1],0])*q[2]/f
    dl=R.T@(Rc.T@d)/scale; n=np.linalg.norm(dl)
    if n>cap: dl*=cap/n
    out['snap'][tag]=[round(float(np.hypot(*e)),1),round(float(min(n,cap)),4)]
    return dl
for part,D,T in (('Hand',HAND,S.HAND_T),('Foot',FOOT,S.FOOT_T),('Shin',SHIN,S.SHIN_T)):
    names=list(T); T0=np.array(list(T.values()),float); I=names.index
    for b,s in S.SC.items():
        g=[k for k in D if k.startswith(b)]
        init=[(np.array(fit['parts'][f'{part}.{k}']['R']),np.array(fit['parts'][f'{part}.{k}']['t'])) for k in g]
        M=[np.array([-1 if k[-1]=='R' else 1,1,1]) for k in g]
        # Depth a single view cannot see: hands stay within arm reach, shins stand on their ankles.
        if part=='Hand': init=[(R,np.array([t[0],REACH[k],t[2]])) for k,(R,t) in zip(g,init)]
        if part=='Shin': init=[(np.array(out['parts']['Foot.'+k]['R']),np.array(out['parts']['Foot.'+k]['t'])) for k in g]
        SY=np.array([.07,.03,.07]) if part=='Hand' else .07
        ST=np.array([.1,.03,.1]) if part=='Hand' else .04 if part=='Shin' else .1
        def pose(q,i):
            R0,t0=init[i]
            if part=='Foot': return S.euler(0,0,np.degrees(q[2]))@R0,t0+np.array([q[3],q[4],0])
            return S.rodrigues(q[:3])@R0,t0+q[3:]
        def res(x):
            V=T0+x[:T0.size].reshape(-1,3);Q=x[T0.size:].reshape(-1,6);r=[(V-T0)/SY]
            for i,k in enumerate(g):
                R,t=pose(Q[i],i);o,w=ob(D[k]);idx=[I(n) for n in D[k]]
                r+=[(proj(V[idx]*M[i]@R.T*s+t)-o)*w[:,None]/1.5,Q[i][:3]/.5,Q[i][3:]/ST]
            if part!='Shin':
                ks=('to','ti','so','si') if part=='Hand' else ('to','ti','bi')
                for kk in ks:
                    d=[V[I(f'c{c}{kk}')]-V[I(f'c{c}tip')] for c in (1,2,3)];r+=[(d[0]-d[1])/.02,(d[2]-d[1])/.02]
            if part=='Hand':
                r+=[V[[I(f'p{i}') for i in range(8)],1]/.03]
                r+=[(V[I('c1tip')]-V[I('c2tip')])[1:]/.03,(V[I('c3tip')]-V[I('c2tip')])[1:]/.03]
            if part=='Foot':
                r+=[np.array([V[I(k)][2] for k in ('HBi','c1tip','c2tip','c3tip','c1bi','c2bi','c3bi')])/.004,
                    np.array([(V[I('RO')]-V[I('RI')])[1],(V[I('RO')]-V[I('RI')])[2],(V[I('R1')]-V[I('R2')])[1],(V[I('AO')]-V[I('AI')])[2]])/.02]
            if part=='Shin': r+=[(V[:4,2]-V[:4,2].mean())/.02,(V[4:,2]-V[4:,2].mean())/.02]
            return np.concatenate([a.ravel() for a in r])
        sol=least_squares(res,np.zeros(T0.size+6*len(g)),x_scale='jac',max_nfev=40).x
        V=T0+sol[:T0.size].reshape(-1,3);Q=sol[T0.size:].reshape(-1,6)
        for i,k in enumerate(g):
            R,t=pose(Q[i],i);o,w=ob(D[k]);Vm=(V*M[i]).copy()
            e=np.hypot(*(proj(Vm[[I(n) for n in D[k]]]@R.T*s+t)-o).T)
            print(part,k,'rms before snap %.2f'%np.sqrt((e[w>=.7]**2).mean()))
            for n,oo,ww in zip(D[k],o,w):
                if ww<.4: continue
                W=Vm[I(n)]@R.T*s+t
                if part=='Foot' and (n[2:] in('tip','bi') or n=='HBi'):   # stay on the ground plane
                    ray=Rc.T@np.array([*(oo-S.C0)/f,1]);W2=cc+ray*(-cc[2]/ray[2]);dl=R.T@(W2-W)/s
                    dl*=min(1,.045/max(np.linalg.norm(dl),1e-9));out['snap'][f'Foot.{k}.{n}']=[round(float(np.hypot(*(proj(W)[0]-oo))),1),round(float(np.linalg.norm(dl)),4)]
                else: dl=snap(W,oo,s,R,f'{part}.{k}.{n}')
                Vm[I(n)]+=dl
            out['parts'][f'{part}.{k}']=dict(R=R.tolist(),t=t.tolist(),v={n:v.tolist() for n,v in zip(names,Vm)})
        out['parts'][f'{part}.{b}']={n:v.tolist() for n,v in zip(names,V)}
# heads
PIV=np.array([0,0,1.13])
for b,s in S.SC.items():
    H=fit['parts']['Head.'+b];R=np.array(H['R']);t=np.array(H['pivot']);near=-1 if b=='Older' else 1
    X=lambda v:(np.asarray(v,float)-PIV)@R.T*s+t
    both={}
    for n,v in H['local'].items():
        if abs(v[0])<1e-3: both[n]=np.array([0,v[1],v[2]])
        else: both[n+'+'],both[n+'-']=np.array(v),np.array(v)*[-1,1,1]
    for k,o in HEAD[b].items():
        w=o[2] if len(o)>2 else 1
        if w<.45: continue
        n=k if k in('Chin','P0','Bc','Nc') else k[:-1]+('+' if (near if k[-1]=='n' else -near)>0 else '-')
        d=snap(X(both[n]),np.array(o[:2],float),s,R,f'Head.{b}.{k}')
        both[n]=both[n]+d
    # ears
    th=np.radians([67,112,157,202,247,292,337,22])
    E0=np.array([[.41+.19*np.cos(a),.12,1.75+.19*np.sin(a)] for a in th])
    def ear(x):
        c=x[:3];n=S.rodrigues(x[3:6]);r=x[6:22].reshape(8,2)
        P=np.stack([E0[:,0]-.41+r[:,0],np.zeros(8),E0[:,2]-1.75+r[:,1]],1)
        return P@n.T+[.41,.12,1.75]+c
    def res(x):
        V=ear(x);r=[x[:3]/.05,x[3:6]/.35,x[6:22]/.03]
        for side,m in (('n',near),('f',-near)):
            for i,o in enumerate(EAR[b][side]):
                if o: r.append((proj(X(V[i]*[m,1,1]))[0]-o[:2])/2*(o[2] if len(o)>2 else 1))
        return np.concatenate([np.ravel(a) for a in r])
    x=least_squares(res,np.zeros(22),x_scale='jac',max_nfev=60).x;V=ear(x);e=[]
    ears={}
    for side,m in (('n',near),('f',-near)):
        U=V*[m,1,1]
        for i,o in enumerate(EAR[b][side]):
            if o and len(o)==2:
                e.append(np.hypot(*(proj(X(U[i]))[0]-o)));U[i]+=snap(X(U[i]),np.array(o,float),s,R,f'Ear.{b}.{side}{i}')
        ears['+' if m>0 else '-']=U.tolist()
    print('Ear',b,'rms %.2f'%np.sqrt(np.mean(np.square(e))),'tilt',np.round(np.degrees(x[3:6]),1))
    out['parts']['Ear.'+b]=ears
    HAIR={'Older':(dict(bl=(341,197),tip1=(488,116),notch=(473,190),tip2=(527,181),br=(503,236),mid=(445,197),front=(446,214)),(-.12,.5)),
          'Younger':(dict(tl=(933,363),tip1=(1004,355),notch=(959,406),tip2=(1010,398),br=(975,433),in1=(903,428),out1=(877,428),low=(872,497)),(-.2,.6))}[b]
    hair={}
    for n,o in HAIR[0].items():     # ray meets y = y0 + lean*(z-1.80) in head space
        y0,lean=HAIR[1];org=(cc-t)@R/s+PIV;d=(Rc.T@np.array([*(np.array(o)-S.C0)/f,1]))@R
        k=(y0+lean*(org[2]-1.8)-org[1])/(d[1]-lean*d[2]);hair[n]=(org+k*d).tolist()
    out['parts']['Hair.'+b]=hair
    out['parts']['Head.'+b]=dict(R=R.tolist(),t=t.tolist(),v={n:v.tolist() for n,v in both.items()},sym=H['local'])
# torso seat: rigid version 10 torso, root yaw and position plus a lean at the spine
for b,s in S.SC.items():
    L=BODY[b];o=np.array(list(L.values()),float);V=np.array([S.BODY_T[k] for k in L])
    def place(x):
        Rz=S.euler(0,0,x[2]*10);Rl=S.euler(x[4]*10,x[5]*10,0);sp=np.array([0,0,.68])
        U=np.where((V[:,2]<.6)[:,None],V,(V-sp)@Rl.T+sp);return U@Rz.T*s+[x[0],x[1],x[3]]
    x0=fit['parts']['Body.'+b]
    x=least_squares(lambda x:np.concatenate([((proj(place(x))-o)/2).ravel(),(x[1:]-[0,0,0,0,0])/[.1,1.5,.05,1,1]]),[*x0,0,0],x_scale='jac').x
    e=np.hypot(*(proj(place(x))-o).T);print('Body',b,np.round(x,3),dict(zip(L,np.round(e,1))))
    out['parts']['Body.'+b]=x.tolist()
json.dump(out,open(outp,'w'),indent=1)
big={k:v for k,v in out['snap'].items() if v[1]>=CAP*.8};print(len(out['snap']),'corners, median shift %.4f'%np.median([v[1] for v in out['snap'].values()]),'largest',big)
