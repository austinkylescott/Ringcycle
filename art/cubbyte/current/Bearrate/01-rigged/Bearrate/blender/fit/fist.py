"""Search the turn of each raised palm. The solved claw and knuckle rows give its axes, the traced fist outline its last correction.
Printed rotations and origins were copied into geometry.py as FISTS. Needs scipy and Pillow. It starts from the pose already stored there."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.dont_write_bytecode = True
import numpy as np, geometry as G
from PIL import Image,ImageDraw
from scipy.spatial import ConvexHull
from scipy.optimize import minimize
np.set_printoptions(precision=3,suppress=True)
from geometry import unit
for j in (0,1):
  s="RL"[j]; g=1 if s=="L" else -1; b=G.Body(j); W=lambda seg:G.matrix(*b.pose[f"{seg}.{s}"])
  ap=lambda M,v:(M@np.append(v,1))[:3]
  Kr=np.array([ap(W("Knuck"),b.at["Knuck."+s][c+"k"]) for c in "abc"]); R=np.array([ap(W("Digits"),b.at["Digits."+s][c+"r"]) for c in "abc"])
  T=np.array([ap(W("Digits"),b.at["Digits."+s][f"t{i}"]) for i in (1,2,3)])
  P=b.at["Palm."+s]; r0,o0=b.pose["Palm."+s]
  names=[c+n for n in "01" for c in "abcdef"]; L=np.array([P[n] for n in names]); L[:6]*=[.9,.9,1]
  y=unit((Kr[2]-Kr[0])+(R[2]-R[0])); wrist=o0
  z=wrist-Kr.mean(0); z=unit(z-y*(z@y)); x=np.cross(y,z); r1=np.stack([x,y,z],1)
  eye=unit(G.EYE-wrist); print(b.name,"viewer in old palm",r0.T@eye,"new",r1.T@eye,"KR in new",r1.T@(R.mean(0)-Kr.mean(0)),"wrist->K",r1.T@(Kr.mean(0)-wrist),"g",g, "turn",np.degrees(np.arccos((np.trace(r0.T@r1)-1)/2)))
  poly=np.array(G.FIST[j],float); lo=poly.min(0)-25; size=(poly.max(0)+25-lo).astype(int)
  def mask(*h):
    im=Image.new("1",tuple(size)); d=ImageDraw.Draw(im)
    for q in h: q=q-lo; d.polygon([tuple(map(float,v)) for v in q[ConvexHull(q).vertices]],fill=1)
    return np.array(im)
  want=mask(poly); fb=G.project(np.vstack([Kr,R]))
  def pose(p): 
    r=G.rotation(p[:3])@r1; return r,wrist+p[3:]
  def cost(p,show=0):
    r,o=pose(p); m=mask(G.project(L@r.T+o),fb); i=(m&want).sum()/(m|want).sum()
    ends=(L[6:9]@r.T+o)-Kr
    c=(1-i)*10+ .3*(p[:3]@p[:3])+ 20*(p[3:]@p[3:])+ 3*np.mean(np.sum(ends**2,1))
    return (i,c) if show else c
  best=min((minimize(cost,np.r_[w,0,0,0],method="Nelder-Mead",options=dict(maxiter=1500,initial_simplex=np.r_[w,0,0,0]+np.vstack([np.zeros(6),np.diag([.3,.3,.3,.05,.05,.05])]))) for w in ([0,0,0],[.2,0,0],[0,-.2,.2])),key=lambda q:q.fun)
  r,o=pose(best.x); print(" iou",cost(best.x,1),best.x); print(" viewer",r.T@eye,"KR",r.T@(R.mean(0)-Kr.mean(0)))
  print(" rot",repr(r.round(4).tolist()),"org",o.round(4).tolist())
  I=np.linalg.inv(G.matrix(r,o))
  for n,q in (("K",Kr),("R",R),("T",T)): print("  ",n,np.array([ap(I,v)*[g,1,1]/b.k for v in q]).tolist().__repr__() if 0 else np.array([ap(I,v)*[g,1,1]/b.k for v in q]))
