"""How much can the hands and feet share one mesh? python share_test.py Hand|Foot all|brother|side|each
all: one mesh for both brothers, mirrored. brother: one per brother (selected). each: four separate meshes (underdetermined)."""
import sys,json,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent;part,groups=sys.argv[1:3];sys.argv=['s','o'];sys.path.insert(0,str(here))
import solve as S
from scipy.optimize import least_squares
fit=json.load(open(here/'fit.json'))
D={'Hand':S.HAND,'Foot':S.FOOT}[part]; T={'Hand':S.HAND_T,'Foot':S.FOOT_T}[part]; names=list(T); T=np.array(list(T.values()),float)
cam=S.camera(np.array([fit['focal']/200,fit['elevation'],fit['height']]+[0]*5))
gs={'all':[list(D)],'brother':[[k for k in D if k[0]==c] for c in 'OY'],'each':[[k] for k in D],'side':[[k for k in D if k[-1]==c] for c in 'LR']}[groups]
tot=[]
for g in gs:
    def unpack(x):
        V=T+x[:T.size].reshape(-1,3); return V,x[T.size:].reshape(len(g),6)
    def pred(V,q,k):
        L=D[k];idx=[names.index(n) for n in L];m=np.array([-1 if k[-1]=='R' else 1,1,1]);R0=np.array(fit['parts'][f'{part}.{k}']['R']);t0=np.array(fit['parts'][f'{part}.{k}']['t'])
        R=S.rodrigues(q[:3])@R0
        if part=='Foot': R=S.euler(0,0,np.degrees(q[2]))@R0; q=q*[1,1,1,1,1,0]
        o=np.array([l[:2] for l in L.values()],float);w=np.array([l[2] if len(l)>2 else 1 for l in L.values()])
        return S.project(V[idx]*m@R.T*S.SC[k.split('.')[0]]+t0+q[3:],cam)-o,w
    def res(x):
        V,Q=unpack(x);r=[x[:T.size]/.07]
        for k,q in zip(g,Q):
            e,w=pred(V,q,k);r.append((e*w[:,None]/1.5).ravel());r.append(q[:3]/.5);r.append(q[3:]/.1)
        I=names.index
        for kk in (('to','ti','so','si') if part=='Hand' else ('to','ti','bi')):
            d=[V[I(f'c{c}{kk}')]-V[I(f'c{c}tip')] for c in (1,2,3)];r+=[(d[0]-d[1])/.02,(d[2]-d[1])/.02]
        if part=='Hand': r.append(V[[I(f'p{i}') for i in range(8)],1]/.03)
        else: r.append(np.array([V[I(k)][2] for k in ('HBi','c1tip','c2tip','c3tip','c1bi','c2bi','c3bi')])/.004)
        return np.concatenate([a.ravel() for a in r])
    s=least_squares(res,np.zeros(T.size+6*len(g)),x_scale='jac',max_nfev=40);V,Q=unpack(s.x)
    for k,q in zip(g,Q):
        e,w=pred(V,q,k);d=np.hypot(*e.T)[w>=.7];tot+=list(d);print(part,groups,k,'rms %.2f max %.1f'%(np.sqrt((d**2).mean()),d.max()),'template shift %.3f'%np.sqrt(((V-T)**2).sum(1).mean()))
print(part,groups,'TOTAL %.2f'%np.sqrt(np.mean(np.square(tot))))
