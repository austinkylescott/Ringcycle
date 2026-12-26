"""Landmark displacement, angles and proportions against the concept, per brother, at 1254 px.
Version 10 points were read from its delivered Concept.png at 2x (+-1 px). Candidate points are its own mesh corners,
projected by the solved camera, before and after the final corner snap. python landmarks_error.py OUT.json"""
import sys, json, numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import landmarks as L, geometry as G
C = G.PARTS_ALL['camera']; e = np.radians(C['elevation']); Rc = np.array([[1, 0, 0], [0, -np.sin(e), -np.cos(e)], [0, np.cos(e), -np.sin(e)]])
def px(w): q = Rc@(np.array(w)-C['position']); return 627+C['focal']*q[:2]/q[2]
def part(k, p, j, c=(0, 0, 0)): T = G.PARTS[k]; return px(np.array(T['R'])@(np.array(p)-c)*[1, .76][j]+T['t'])
V10 = {'Older': dict(ear1=(241, 120), ear2=(294, 127), ear3=(164, 204), farear1=(535, 158), farear2=(581, 164), farear3=(627, 266), hair1=(466, 105), notch=(450, 162), hair2=(494, 155), tuft=(151, 400), noseN=(479, 427), noseF=(529, 432), muzzleTop=(322, 450), muzzleLow=(323, 492), muzzleFar=(573, 461), chin=(440, 560),
  handR1=(144, 639), handR2=(195, 629), handR3=(242, 611), handL1=(550, 806), handL2=(499, 797), handL3=(452, 778), footR1=(110, 1093), footR2=(168, 1099), footR3=(240, 1099), footL1=(598, 1093), footL2=(541, 1099), footL3=(470, 1099)),
 'Younger': dict(ear1=(1099, 420), ear2=(1059, 411), ear3=(1133, 500), farear1=(829, 356), farear2=(866, 365), farear3=(769, 417), hair1=(1026, 351), notch=(929, 412), hair2=(981, 416), tuft=(1094, 628), noseN=(863, 548), noseF=(825, 545), muzzleTop=(957, 605), muzzleLow=(945, 652), muzzleFar=(773, 580), chin=(850, 675),
  handR1=(676, 767), handR2=(715, 776), handR3=(753, 776), handL1=(1123, 767), handL2=(1085, 776), handL3=(1046, 776), footR1=(714, 1089), footR2=(758, 1094), footR3=(812, 1094), footL1=(1084, 1089), footL2=(1041, 1094), footL3=(987, 1094))}
HAIR = {'Older': dict(hair1=(488, 116), notch=(473, 190), hair2=(527, 181)), 'Younger': dict(hair1=(1004, 355), notch=(959, 406), hair2=(1010, 398))}
out = {}
for j, b in enumerate(G.NAMES):
    H = L.HEAD[b]; E = L.EAR[b]; near, far = ('-', '+') if j == 0 else ('+', '-')
    con = dict(ear1=E['n'][0], ear2=E['n'][1], ear3=E['n'][7], farear1=E['f'][0], farear2=E['f'][1], farear3=E['f'][7], tuft=H['Tipn'], noseN=H['Rn'], noseF=H['Rf'], muzzleTop=H['K2n'], muzzleLow=H['K3n'], muzzleFar=H['F2f'], chin=H['Chin'], **HAIR[b])
    if j == 0: con['farear1'], con['farear2'] = con['farear2'], con['farear1']            # same reading order as version 10
    m = G.Mesh(j); G.head(m); V = G.head_points(j); hd = lambda p: part('Head.'+b, p, j, (0, 0, 1.13)); c = (V['R+']+V['R-'])/2; ear = G.PARTS['Ear.'+b]
    tag = np.array([m.v[i] for k, f in enumerate(m.f) if m.tag[k] == 'hair' for i in f]); snap = lambda t: min((hd(p) for p in tag), key=lambda q: np.hypot(*(q-t[:2])))
    now = dict(ear1=hd(ear[near][0]), ear2=hd(ear[near][1]), ear3=hd(ear[near][7]), farear1=hd(ear[far][0]), farear2=hd(ear[far][1]), farear3=hd(ear[far][7]), tuft=hd(V['Tip'+near]), noseN=hd(c+(V['R'+near]-c)*.95), noseF=hd(c+(V['R'+far]-c)*.95), muzzleTop=hd(V['K2'+near]), muzzleLow=hd(V['K3'+near]), muzzleFar=hd(V['F2'+far]), chin=hd(V['Chin']), **{k: snap(v) for k, v in HAIR[b].items()})
    if j == 0: now['farear1'], now['farear2'] = now['farear2'], now['farear1']
    for s in 'RL':
        for i in '123':
            con[f'hand{s}{i}'] = L.HAND[f'{b}.{s}'][f'c{i}tip']; con[f'foot{s}{i}'] = L.FOOT[f'{b}.{s}'][f'c{i}tip']; P = G.PARTS
            now[f'hand{s}{i}'] = part(f'Hand.{b}.{s}', P[f'Hand.{b}.{s}']['v'][f'c{i}tip'], j); now[f'foot{s}{i}'] = part(f'Foot.{b}.{s}', np.array(P[f'Foot.{b}.{s}']['v'][f'c{i}tip'])*[1, 1, 0], j)
    con = {k: np.array(v[:2], float) for k, v in con.items()}; old = {k: np.array(v, float) for k, v in V10[b].items()}
    ang = lambda P, a, c_: float(np.degrees(np.arctan2(*(P[c_]-P[a])[::-1]))); d = lambda P, a, c_: float(np.hypot(*(P[c_]-P[a])))
    A = lambda P: {'nose line tilt': ang(P, 'noseN', 'noseF'), 'jaw line, tuft to chin': ang(P, 'tuft', 'chin'), 'ear top edge': ang(P, 'ear1', 'ear2'), 'muzzle back edge': ang(P, 'muzzleTop', 'muzzleLow')}
    Rr = lambda P: {'nose / muzzle width': d(P, 'noseN', 'noseF')/d(P, 'muzzleTop', 'muzzleFar'), 'muzzle / face width (tuft to far muzzle)': d(P, 'muzzleTop', 'muzzleFar')/d(P, 'tuft', 'muzzleFar'), 'muzzle back height / width': d(P, 'muzzleTop', 'muzzleLow')/d(P, 'muzzleTop', 'muzzleFar'), 'claw row / foot (R)': d(P, 'footR1', 'footR3')/d(P, 'footR1', 'footL1')}
    wrap = lambda x: abs((x+90) % 180-90)
    o = out[b] = dict(points={k: dict(concept=con[k].tolist(), v10=round(float(np.hypot(*(old[k]-con[k]))), 1), revised=round(float(np.hypot(*(now[k]-con[k]))), 1)) for k in con})
    for g, keys in dict(head=[k for k in con if k[:4] not in ('hand', 'foot')], hands=[k for k in con if k[:4] == 'hand'], feet=[k for k in con if k[:4] == 'foot']).items():
        o[g] = {n: round(float(np.mean([o['points'][k][n] for k in keys])), 1) for n in ('v10', 'revised')}
    a = [A(P) for P in (con, old, now)]; r = [Rr(P) for P in (con, old, now)]
    o['angles'] = {k: dict(concept=round(a[0][k], 1), v10=round(a[1][k], 1), revised=round(a[2][k], 1), v10_error=round(wrap(a[1][k]-a[0][k]), 1), revised_error=round(wrap(a[2][k]-a[0][k]), 1)) for k in a[0]}
    o['ratios'] = {k: [round(x[k], 3) for x in r] for k in r[0]}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
for b, o in out.items(): print(b, {k: o[k] for k in ('head', 'hands', 'feet')}); print(o['angles']); print(o['ratios']); print({k: (v['v10'], v['revised']) for k, v in o['points'].items()})
