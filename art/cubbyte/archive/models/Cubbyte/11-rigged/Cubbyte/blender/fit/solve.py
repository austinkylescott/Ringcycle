"""Joint reconstruction of camera, part poses and low-poly vertices from the traced concept.

Unknowns: one shared camera (focal length, elevation, height), a pose per visible part,
one shared fist / foot / shin mesh seen in four poses, one bilaterally symmetric head per
brother. Weak template priors cover depth that a single picture cannot determine.
Run: python solve.py OUT.json [ortho]      (numpy, scipy)
"""
import sys, json
import numpy as np
from pathlib import Path
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).parent))
from landmarks import *
S0 = 491.8                      # px per unit at the world origin, the version 10 framing
C0 = np.array([627., 627.])
SC = {'Older': 1., 'Younger': .76}
rad = np.radians

def rodrigues(r):
    t = np.linalg.norm(r)
    if t < 1e-9: return np.eye(3)
    k = r/t; K = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def euler(x, y, z):             # degrees; Rz Ry Rx
    x, y, z = rad([x,y,z])
    X = np.array([[1,0,0],[0,np.cos(x),-np.sin(x)],[0,np.sin(x),np.cos(x)]])
    Y = np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
    Z = np.array([[np.cos(z),-np.sin(z),0],[np.sin(z),np.cos(z),0],[0,0,1]])
    return Z@Y@X

# ---------------------------------------------------------------- templates (left side, -y forward, z up)
HEAD_T = dict(A=(.2,-.08,1.79),C=(.44,.02,1.56),B=(.32,-.18,1.55),D=(.42,.02,1.33),Tip=(.50,.07,1.31),E=(.33,.03,1.16),
  F=(.2,-.03,1.09),T=(.06,-.36,1.41),R=(.055,-.47,1.40),S1=(.2,-.41,1.41),F2=(.23,-.44,1.31),F2b=(.2,-.42,1.22),F3=(.15,-.38,1.16),
  K2=(.29,-.27,1.31),K3=(.25,-.26,1.19),Chin=(0,-.33,1.10),P0=(0,-.17,1.80),Eye=(.2,-.285,1.47),N=(.07,-.335,1.395),Nc=(0,-.345,1.40),Bc=(0,-.30,1.56),S0=(.215,-.28,1.36))
# a facing view cannot separate depth from yaw for unpaired corners, so depth is held tighter
SIGH=np.array([[.06,.028,.06]]*len(HEAD_T))
for k in ('T','R','S1','F2','F2b','F3'): SIGH[list(HEAD_T).index(k)]=.06   # free muzzle, firm skull
xz = np.array([(0,83),(66,71),(89,-24),(53,-79),(-19,-81),(-74,-55),(-89,-12),(-48,37)])/492
HAND_T = {f'p{i}':(x,0,z) for i,(x,z) in enumerate(xz)}
HAND_T.update(k0=(.11,-.12,.02),k3=(-.09,-.12,.06))
for c,x in ((1,.105),(2,.0),(3,-.105)):
    HAND_T.update({f'c{c}to':(x+.035,-.17,-.01),f'c{c}ti':(x-.035,-.17,-.01),f'c{c}so':(x+.05,-.16,-.06),f'c{c}si':(x-.05,-.16,-.06),f'c{c}tip':(x,-.26,-.16)})
FOOT_T = dict(RO=(.17,-.16,.17),R1=(.08,-.2,.19),R2=(-.06,-.2,.19),RI=(-.16,-.16,.16),HBi=(-.17,.12,0),HTi=(-.15,.1,.2),AO=(.1,0,.3),AI=(-.1,0,.3))
for c,x in ((1,.115),(2,.0),(3,-.115)):
    FOOT_T.update({f'c{c}to':(x+.045,-.2,.13),f'c{c}ti':(x-.045,-.2,.13),f'c{c}tip':(x+.01,-.37,0),f'c{c}bi':(x-.055,-.2,0)})
SHIN_T = dict(k0=(.15,.0,.45),k1=(.08,-.13,.45),k2=(-.07,-.13,.45),k3=(-.15,0,.45),a0=(.1,0,.25),a1=(.05,-.09,.25),a2=(-.05,-.09,.25),a3=(-.1,0,.25))
BODY_T = dict(collarTopL=(-.205,0,1.134),collarTopR=(.205,0,1.134),collarBotL=(-.21,0,1.026),collarBotR=(.21,0,1.026),base=(0,-.09,.48),bibTip=(0,-.225,.655),ring=(0,-.25,.958))

# ---------------------------------------------------------------- parameter bookkeeping
class P:
    def __init__(s): s.x=[]; s.at={}
    def add(s,n,v): v=np.atleast_1d(np.asarray(v,float)); s.at[n]=(len(s.x),len(s.x)+v.size); s.x+=list(v.ravel())
    def get(s,x,n): a,b=s.at[n]; return x[a:b]
p = P()
ORTHO = 'ortho' in sys.argv
p.add('cam',[7. if not ORTHO else 7., 8., .95])         # log-ish focal (f = 200*v), elevation deg, target height
mesh = {}
for n,T in (('Hand',HAND_T),('Foot',FOOT_T),('Shin',SHIN_T)):
    mesh[n]=(list(T),np.array(list(T.values()),float)); p.add('v'+n,np.zeros((len(T),3)))
for b in HEAD:
    mesh['Head'+b]=(list(HEAD_T),np.array(list(HEAD_T.values()),float)); p.add('vHead'+b,np.zeros((len(HEAD_T),3)))
HEAD0={'Older':euler(8,14,38),'Younger':euler(-6,10,-28)}
for b in HEAD: p.add('rHead'+b,[0,0,0]); p.add('tHead'+b,[0,0,0])
for b in BODY: p.add('body'+b,[-.55 if b=='Older' else .56,0,0 if b=='Older' else 0,0])   # x y yaw(deg/10) dz
HAND0={'Older.L':euler(10,8,8),'Older.R':euler(0,-14,14),'Younger.L':euler(0,0,8),'Younger.R':euler(0,0,-6)}
HPOS={'Older.L':(-.2,-.45,.72),'Older.R':(-.95,-.45,1.07),'Younger.L':(.94,-.3,.72),'Younger.R':(.21,-.3,.78)}
FPOS={'Older.L':(-.33,.05,20),'Older.R':(-.82,-.05,-25),'Younger.L':(.79,-.02,22),'Younger.R':(.32,0,-28)}
for k in HAND: p.add('rHand'+k,[0,0,0]); p.add('tHand'+k,HPOS[k])
for k in FOOT: p.add('pFoot'+k,[FPOS[k][0],FPOS[k][1],FPOS[k][2]/10])
for k in SHIN: p.add('rShin'+k,[0,0,0]); p.add('tShin'+k,[FPOS[k][0],FPOS[k][1],0])

def camera(x):
    fv,e,h=p.get(x,'cam'); f=fv*200 if not ORTHO else 1e5
    L=f/S0; e=rad(e)
    fwd=np.array([0,np.cos(e),-np.sin(e)]); up=np.array([0,np.sin(e),np.cos(e)])
    return f,np.array([0,0,h])-fwd*L,np.array([[1,0,0],-up,fwd])
def project(X,cam):
    f,c,R=cam; q=(X-c)@R.T
    return C0+f*q[:,:2]/q[:,2:3]
def verts(x,n): names,T=mesh[n]; return T+p.get(x,'v'+n).reshape(-1,3)

def world(x,part,key):
    b=key.split('.')[0]; s=SC[b]; m=-1 if key.endswith('.R') else 1; M=np.array([m,1,1])
    if part=='Head':
        V=verts(x,'Head'+b); bx,by,yaw,dz=p.get(x,'body'+b); piv=np.array([0,0,1.13])
        R=rodrigues(p.get(x,'rHead'+b))@HEAD0[b]
        t=np.array([bx,by,dz])+s*piv+p.get(x,'tHead'+b)
        return V, lambda W:(W-piv)@R.T*s+t
    if part=='Hand':
        R=rodrigues(p.get(x,'rHand'+key))@HAND0[key]; t=p.get(x,'tHand'+key)
    if part=='Foot':
        X,Y,yaw=p.get(x,'pFoot'+key); R=euler(0,0,yaw*10); t=np.array([X,Y,0])
    if part=='Shin':
        R=rodrigues(p.get(x,'rShin'+key)); t=p.get(x,'tShin'+key)
    return verts(x,part)*M, lambda W:W@R.T*s+t

def observe(x):
    """yield (label, predicted, observed, weight)"""
    cam=camera(x)
    for b,L in HEAD.items():
        V,f=world(x,'Head',b); names=mesh['Head'+b][0]; near=-1 if b=='Older' else 1
        W=[];O=[];w=[];lab=[]
        for k,o in L.items():
            if k in ('Chin','P0','Bc','Nc'): v,sg=k,1
            else: v,sg=k[:-1],(near if k[-1]=='n' else -near)
            W.append(V[names.index(v)]*np.array([sg,1,1])); O.append(o[:2]); w.append(o[2] if len(o)>2 else 1); lab.append(b+'.'+k)
        yield lab,project(f(np.array(W)),cam),np.array(O,float),np.array(w)
    for part,D in (('Hand',HAND),('Foot',FOOT),('Shin',SHIN)):
        names=mesh[part][0]
        for key,L in D.items():
            V,f=world(x,part,key); idx=[names.index(k) for k in L]
            yield [part+key+'.'+k for k in L],project(f(V[idx]),cam),np.array([o[:2] for o in L.values()],float),np.array([o[2] if len(o)>2 else 1 for o in L.values()])
    for b,L in BODY.items():
        bx,by,yaw,dz=p.get(x,'body'+b); R=euler(0,0,yaw*10)
        W=np.array([BODY_T[k] for k in L])@R.T*SC[b]+[bx,by,dz]
        yield ['Body'+b+'.'+k for k in L],project(W,cam),np.array(list(L.values()),float),np.full(len(L),.3)

def residual(x):
    r=[]
    for lab,a,o,w in observe(x): r.append(((a-o)*w[:,None]/1.5).ravel())
    r.append([(p.get(x,'cam')[0]-7)/8,(p.get(x,'cam')[1]-8)/8,(p.get(x,'cam')[2]-.93)/.1])
    for n,sig in (('Hand',.07),('Foot',.07),('Shin',.06),('HeadOlder',0),('HeadYounger',0)):
        r.append(p.get(x,'v'+n)/(sig or SIGH.ravel()))
    # brothers share the skull unless the pixels say otherwise
    r.append((p.get(x,'vHeadOlder')-p.get(x,'vHeadYounger'))/.05)
    for part in ('Hand','Foot'):
        V=verts(x,part); I=mesh[part][0].index
        keys=('to','ti','so','si') if part=='Hand' else ('to','ti','bi')
        for k in keys:
            d=[V[I(f'c{c}{k}')]-V[I(f'c{c}tip')] for c in (1,2,3)]
            r.append((d[0]-d[1])/.02); r.append((d[2]-d[1])/.02)
        if part=='Hand': r.append(V[[I(f'p{i}') for i in range(8)],1]/.03)
        else:
            r.append(np.array([V[I(k)][2] for k in ('HBi','c1tip','c2tip','c3tip','c1bi','c2bi','c3bi')])/.004)
            r.append([(V[I('RO')][1]-V[I('RI')][1])/.02,(V[I('R1')][1]-V[I('R2')][1])/.02,(V[I('RO')][2]-V[I('RI')][2])/.02])
    V=verts(x,'Shin'); r.append((V[:4,2]-V[:4,2].mean())/.02); r.append((V[4:,2]-V[4:,2].mean())/.02)
    V=mesh['HeadOlder'][0]
    for b in HEAD:
        i=[V.index(k) for k in ('Chin','P0','Bc','Nc')]; r.append(verts(x,'Head'+b)[i,0]/.0005)
        U=verts(x,'Head'+b); r.append((U[V.index('Nc')]-U[V.index('N')])[1:]/.004)
        r.append(p.get(x,'rHead'+b)/.6); r.append(p.get(x,'tHead'+b)/.12)
    for b in BODY: r.append(p.get(x,'body'+b)[1:]/np.array([.15,1.5,.05]))
    for k in HAND: r.append(p.get(x,'rHand'+k)/.5); r.append((p.get(x,'tHand'+k)-HPOS[k])/.15)
    for k in SHIN:
        r.append(p.get(x,'rShin'+k)/.35)
        X,Y,yaw=p.get(x,'pFoot'+k); r.append((p.get(x,'tShin'+k)-[X,Y,0])/.05)
    return np.concatenate([np.ravel(a) for a in r])

def solve():
    return least_squares(residual,np.array(p.x),method='trf',loss='soft_l1',x_scale='jac',max_nfev=60)
if __name__=='__main__':
    s=solve(); x=s.x; cam=camera(x)
    out=dict(focal=cam[0],elevation=p.get(x,'cam')[1],height=p.get(x,'cam')[2],cost=s.cost,parts={},error={})
    for b in HEAD:
        V,f=world(x,'Head',b); out['parts']['Head.'+b]=dict(local={n:v.tolist() for n,v in zip(mesh['Head'+b][0],V)},R=(rodrigues(p.get(x,'rHead'+b))@HEAD0[b]).tolist(),pivot=f(np.array([[0,0,1.13]]))[0].tolist())
    for part,D in (('Hand',HAND),('Foot',FOOT),('Shin',SHIN)):
        out['parts'][part]={n:v.tolist() for n,v in zip(mesh[part][0],verts(x,part))}
        for k in D:
            _,f=world(x,part,k); o=f(np.zeros((1,3)))[0]; A=(f(np.eye(3))-o).T/SC[k.split('.')[0]]
            out['parts'][part+'.'+k]=dict(R=A.tolist(),t=o.tolist())
    for b in BODY: out['parts']['Body.'+b]=p.get(x,'body'+b).tolist()
    tot=[]
    for lab,a,o,w in observe(x):
        e=np.linalg.norm(a-o,axis=1); g=lab[0].split('.')[0] if not lab[0].startswith(('Hand','Foot','Shin')) else '.'.join(lab[0].split('.')[:2])
        out['error'][g]=dict(rms=float(np.sqrt((e[w>=.7]**2).mean())) if (w>=.7).any() else None,each={l.split('.')[-1]:[round(float(c),1) for c in (*d,q)] for l,d,q in zip(lab,a-o,e)}); 
        if not g.startswith('Body'): tot+=list(e[w>=.7])
    out['rms']=float(np.sqrt(np.mean(np.square(tot))))
    json.dump(out,open(sys.argv[1],'w'),indent=1)
    print('f %.0f px  fov %.1f  elev %.1f  h %.3f  cost %.1f  crisp-corner rms %.2f px  nfev %d'%(cam[0],2*np.degrees(np.arctan(627/cam[0])),out['elevation'],out['height'],s.cost,out['rms'],s.nfev))
    for g,e in out['error'].items(): print(g,e['rms'] and round(e['rms'],2),{k:v for k,v in e['each'].items() if v[2]>5})
