"""Draw solved edges on the concept. python overlay.py PARTS.json OUT.png"""
import sys,json,cv2,numpy as np
from pathlib import Path
pj,o=sys.argv[1:3];D=json.load(open(pj));C=D['camera'];P=D['parts']
f,e=C['focal'],np.radians(C['elevation']);c=np.array(C['position'])
R=np.array([[1,0,0],[0,-np.sin(e),-np.cos(e)],[0,np.cos(e),-np.sin(e)]])
def pr(X): q=(np.atleast_2d(X)-c)@R.T; return 627+f*q[:,:2]/q[:,2:]
Z=2
im=cv2.imread(str(next((Path(__file__).parents[2]/'references/ps1-concept').glob('*.png'))));im=cv2.resize(im,None,fx=Z,fy=Z,interpolation=cv2.INTER_NEAREST);im=(im*.75).astype(np.uint8)
def line(a,b,col): cv2.line(im,*[tuple(int(round(v)) for v in (p+.5)*Z*8) for p in (a,b)],col,2,cv2.LINE_AA,3)
def draw(W,E,col):
    for a,b in E: line(W[a],W[b],col)
HE='P0-A A-C A-B C-B P0-B C-D B-K2 D-Tip D-E Tip-E K2-K3 E-F K3-F T-R R-S1 T-S1 S1-F2 F2-F2b F2b-F3 F3-Chin K2-F2 K2-S1 K3-F3 K3-Chin B-Eye Eye-N Eye-S0 Eye-K2 Bc-N Bc-B P0-Bc'.split()
for k,v in P.items():
    b=k.split('.')[1] if '.' in k else '';s=.76 if 'Younger' in k else 1
    if k.startswith('Head'):
        Rh,t=np.array(v['R']),np.array(v['t']);X=lambda V:pr((np.array(V)-[0,0,1.13])@Rh.T*s+t)
        W={n:X(u)[0] for n,u in v['v'].items()}
        for sg in '+-':
            g=lambda n:n if n in W else n+sg
            draw(W,[(g(a),g(d)) for a,d in (q.split('-') for q in HE)],(90,255,120) if sg=='-' else (80,200,255))
        draw(W,[('R+','R-'),('T+','T-')],(255,255,255))
        for q in P['Ear.'+b].values():
            U=X(q);[line(U[i-1],U[i],(255,120,255)) for i in range(8)]
        U=X(list(P['Hair.'+b].values()))
        for u in U: cv2.circle(im,tuple(int(x*Z) for x in u),4,(0,0,255),-1)
    if k.count('.')==2:
        Rh,t=np.array(v['R']),np.array(v['t']);W={n:pr(np.array(u)@Rh.T*s+t)[0] for n,u in v['v'].items()}
        if k[0]=='H': E=[(f'p{i}',f'p{(i+1)%8}') for i in range(8)]+[('k0','k3')]+[(f'c{c}{a}',f'c{c}{d}') for c in '123' for a,d in ('to ti','ti si','to so','to tip','ti tip','so tip','si tip') for a,d in [(a,d)]] if 0 else [(f'p{i}',f'p{(i+1)%8}') for i in range(8)]+[('k0','k3')]+[(f'c{c}{q.split()[0]}',f'c{c}{q.split()[1]}') for c in '123' for q in ('to ti','ti si','to so','to tip','ti tip','so tip','si tip')]
        elif k[0]=='F': E=[('RO','R1'),('R1','R2'),('R2','RI'),('RI','HTi'),('HTi','HBi'),('RI','c3bi'),('HBi','c3bi'),('AO','RO'),('AI','HTi')]+[(f'c{c}{q.split()[0]}',f'c{c}{q.split()[1]}') for c in '123' for q in ('to ti','to tip','ti tip','bi tip','ti bi')]
        else: E=[('k0','k1'),('k1','k2'),('k2','k3'),('a0','a1'),('a1','a2'),('a2','a3'),('k0','a0'),('k1','a1'),('k2','a2'),('k3','a3')]
        draw(W,E,(90,255,120))
# traced corners: filled = crisp (weight 1), ring = partly hidden or blurred
sys.path.insert(0,str(Path(__file__).parent));import landmarks as L
def dot(n,p):
    q=(int(p[0]*Z),int(p[1]*Z));w=p[2] if len(p)>2 else 1
    cv2.circle(im,q,4,(40,40,255) if w==1 else (0,190,255),-1 if w==1 else 2,cv2.LINE_AA);cv2.putText(im,n,(q[0]+6,q[1]-5),0,.42,(0,0,0),3,cv2.LINE_AA);cv2.putText(im,n,(q[0]+6,q[1]-5),0,.42,(255,255,255),1,cv2.LINE_AA)
for T in (L.HEAD,L.HAND,L.FOOT):
    for v in T.values(): [dot(n,p) for n,p in v.items()]
for v in L.EAR.values(): [dot(f'{s}{i}',p) for s in v for i,p in enumerate(v[s]) if p]
cv2.imwrite(o,im)
if '--crops' in sys.argv:
    d=Path(o).parent
    for n,(x0,y0,x1,y1) in dict(OlderHead=(140,100,660,580),YoungerHead=(730,340,1170,700),OlderHands=(60,480,640,850),YoungerHands=(640,635,1190,840),OlderFeet=(90,890,620,1115),YoungerFeet=(680,930,1110,1115)).items(): cv2.imwrite(str(d/f'Study-{n}.png'),im[y0*Z:y1*Z,x0*Z:x1*Z])
