"""Cubbyte geometry as plain vertex / face / UV / weight lists (numpy only, no bpy).

Head, fists, feet and shins come from blender/fit/parts.json, the solved concept corners.
Named dictionaries keep every corner addressable. Torso, collar and ring are version 10.
Model space: x = character left, -y = front, z = up, older brother = 1 unit scale.
UVs are in texels of a 128 x 128 atlas, y down.
"""
import json
from pathlib import Path
import numpy as np
from math import sin, cos, pi, tau, sqrt
HERE = Path(__file__).resolve().parent
PARTS_ALL = json.loads((HERE/'fit/parts.json').read_text()); PARTS = PARTS_ALL['parts']
NAMES = ['Older', 'Younger']
DENS = [81., 66.]                 # face texels per unit: about 6 px per texel in the concept
LIMB = [41., 34.]                 # fur texels per unit: about 12 px per texel
CX = [54, 54]                     # atlas u of the face midline; one continuous wrap across both halves
MUZ = (32, 78)                    # atlas centre of the muzzle island
FUR = (98, 66, 30, 32)            # x y w h
EAR = (71, 108, 20, 20); EARD = [80., 68.]
CLAW = (117, 99, 10, 14)
SWATCH = {'white': (110, 2), 'collar': (110, 15), 'metal': (110, 28), 'nose': (110, 41), 'fur': (110, 54)}   # 16 x 11 each
import os
OPT = dict(mouth=os.environ.get('CUB_MOUTH', 'paint'))

def unit(v): v = np.asarray(v, float); return v/np.linalg.norm(v)

class Mesh:
    def __init__(s, j):
        s.j = j; s.name = NAMES[j]; s.v = []; s.w = []; s.f = []; s.uv = []; s.tag = []; s.part = 'body'; s.crease = []
    def add(s, p, w): s.v.append(np.array(p, float)); s.w.append({w: 1.} if isinstance(w, str) else w); return len(s.v)-1
    def face(s, ids, uv, crease=None):
        s.f.append(list(ids)); s.uv.append([tuple(map(float, c)) for c in uv]); s.tag.append(s.part); s.crease.append(crease)
    def fur(s, ids, local=None, off=(0, 0)):
        """planar map onto the fur tile along the dominant axis of the face"""
        P = np.array([s.v[i] for i in ids]) if local is None else np.array(local)
        n = np.cross(P[1]-P[0], P[2]-P[0]); a = int(np.argmax(abs(n))); u, v = [k for k in range(3) if k != a]
        q = P[:, [u, v]]*LIMB[s.j]*(1, -1); c = (q.max(0)+q.min(0))/2
        m = np.array([FUR[2], FUR[3]])/2-1; span = np.maximum((q.max(0)-q.min(0))/2, 1e-6); q = (q-c)*np.minimum(1, m/span)
        # stable pseudo-random placement so neighbouring faces do not repeat the same patch
        room = np.maximum(m-(q.max(0)-q.min(0))/2, 0); h = np.array([(len(s.f)*7) % 11/10., (len(s.f)*5) % 7/6.])*2-1
        q = q+np.round(room*h)+[FUR[0]+FUR[2]/2, FUR[1]+FUR[3]/2]
        s.face(ids, q)
    def swatch(s, ids, key):
        x, y = SWATCH[key]; n = len(ids); s.face(ids, [(x+8+5*sin(i*tau/n+.6), y+5.5+4*cos(i*tau/n+.6)) for i in range(n)])

# ------------------------------------------------------------------ version 10 torso, collar and ring
def frame(axis):
    z = unit(axis)
    if abs(z[2]) > .9999: return np.eye(3)
    y = unit(np.array([0, 0, 1.])-z*z[2]); return np.stack([np.cross(y, z), y, z], 1)
def loft(m, rows, n, w, paint, axis=(0, 0, 1), cap=True, phase=0):
    q = frame(axis); rings = []
    for x, y, z, a, h, *rest in rows:
        rings.append([m.add(np.array([x, y, z])+q@np.array([a*sin(i*tau/n+phase), -h*cos(i*tau/n+phase), 0]), rest[0] if rest else w) for i in range(n)])
    for l, (r, t) in enumerate(zip(rings, rings[1:])):
        for i in range(n): paint([r[i-1], r[i], t[i], t[i-1]], i, l)
    if cap:
        for r in (rings[0], rings[-1]): paint(r, None, None)
    return rings
def torso(m):
    m.part = 'body'
    def paint(ids, i, l):
        if i is not None and (i <= 3 or i >= 10):
            m.face(ids, [(82+((k+6) % 12-6)*4.8, 74+(1.064-m.v[v][2])*57) for v, k in zip(ids, (i-1, i, i, i-1))])
        else: m.fur(ids)
    loft(m, [(0, 0, z, r, r*.88, b) for z, r, b in [(.48, .135, 'Pelvis'), (.574, .207, 'Pelvis'), (.719, .25, 'Spine'), (.861, .215, 'Chest'), (.985, .194, 'Chest'), (1.058, .137, 'Chest'), (1.203, .133, 'Neck')]], 12, 'Torso', paint)
    m.part = 'metal'
    sw = lambda key: lambda ids, i, l: m.swatch(ids, key)
    loft(m, [(0, 0, z, r, r) for z, r in [(1.008, .184), (1.026, .21), (1.134, .21), (1.148, .19)]], 16, 'Chest', sw('collar'))
    for i in range(10):
        a = (i+.5)*tau/10; x = sin(a); y = -cos(a)
        loft(m, [(r*x, r*y, 1.078, t, t) for r, t in [(.199, .027), (.218, .027), (.228, .019)]], 6, 'Chest', sw('metal'), (x, y, 0))
    loft(m, [(0, -.226, .997, .025, .046), (0, -.226, 1.093, .025, .046)], 8, 'Chest', sw('metal'))
    rr = []
    for i in range(12):
        t = i*tau/12
        rr.append([m.add((sin(t)*(.084+.026*cos(a)), -.244+.026*sin(a), .958+cos(t)*(.084+.026*cos(a))), 'Chest') for a in [k*tau/6 for k in range(6)]])
    for i, r in enumerate(rr):
        for k in range(6): m.swatch([r[k-1], r[k], rr[i-1][k], rr[i-1][k-1]], 'metal')

# ------------------------------------------------------------------ head
def head_points(j):
    b = NAMES[j]; V = {k: np.array(v, float) for k, v in PARTS['Head.'+b]['v'].items()}
    S = {k: np.array(v, float) for k, v in PARTS['Head.'+b]['sym'].items()}
    V['P0'][0] = V['Chin'][0] = 0
    V.pop('Nc'); V['Bc'][0] = 0
    V['P1'] = np.array([0, .04, 1.845])
    V['Q2'] = np.array([0, min(S['R'][1], S['F2'][1])+.012, 1.315])
    V['Q3'] = np.array([0, S['F3'][1]-.035, 1.165])
    V.update(Pk=np.array([0, .22, 1.765]), Ck=np.array([0, .33, 1.58]), Dk=np.array([0, .335, 1.34]), Ek=np.array([0, .235, 1.135]))
    for s in '+-':
        g = 1 if s == '+' else -1; at = lambda x, y, z: np.array([g*x, y, z])
        V['A2'+s] = at(.145, .125, 1.785); V['C2'+s] = at(.25, .19, 1.58); V['D2'+s] = at(.26, .195, 1.34); V['E2'+s] = at(.18, .14, 1.15)
        V['G'+s] = (V['D'+s]*.5+V['E'+s]*.5)+at(.02, -.085 if j == 0 else -.05, -.0) if j == 0 else V['D'+s]*.72+V['E'+s]*.28+at(.012, -.05, 0)
        V['H'+s] = V['D'+s]*.6+V['E'+s]*.4+at(.0, .075, 0)
    return V

def head_uv(V, j):
    """Continuous low-distortion map per half: arc length around, height down."""
    d = DENS[j]; U = {}
    zb = V['Bc'][2]
    def row(z): return (V['P0'][2]-zb)*1.25+(zb-z) if z <= zb else (V['P0'][2]-z)*1.25
    for s in '+-':
        q = lambda k: V[k+s]; xy = lambda a, c: float(np.hypot(*(a-c)[:2]))
        n = np.cross(q('C')-q('K2'), q('D')-q('B')); h = unit([-n[1], n[0], 0]); h = h if h[1] > 0 else -h
        u = {k: abs(q(k)[0])*1.04 for k in ('Eye', 'N', 'S0', 'S1')}
        u['K2'] = u['S0']+xy(q('K2'), q('S0')); side = lambda p: u['K2']+float((p-q('K2'))@h)
        u['B'] = (u['Eye']+xy(q('B'), q('Eye'))+side(q('B')))/2; u['A'] = abs(q('A')[0])*1.25
        for n_, p in V.items():
            if n_[-1] != s: continue
            U[n_] = (min(u.get(n_[:-1], side(p))*d, 53.4), 1.5+row(p[2])*d)
    for n_, p in V.items():
        if n_[-1] not in '+-': U[n_] = (0, 1.5+row(p[2])*d)
    return U
def muzzle_uv(V, j):
    d = DENS[j]; U = {}
    zr = (V['R+'][2]+V['R-'][2])/2
    mid = sorted([((V['R+'][2]+V['R-'][2])/2, (V['R+'][1]+V['R-'][1])/2)]+[(V[k][2], V[k][1]) for k in ('Q2', 'Q3', 'Chin')])
    keel = lambda z: np.interp(z, [a for a, _ in mid], [b for _, b in mid])
    for n, p in V.items():
        b = n.rstrip('+-'); s = n[-1] if n[-1] in '+-' else None; g = -1 if s == '-' else 1
        x = abs(p[0])*1.08
        if b in ('F2', 'F2b', 'F3'): x = np.hypot(p[0], max(0, p[1]-keel(p[2])))*1.04
        if b in ('K2', 'K3'): q = V[('F2' if b == 'K2' else 'F2b')+s]; x = np.hypot(q[0], max(0, q[1]-keel(q[2])))*1.04+np.linalg.norm((p-q)[:2])
        v = (zr-p[2])*1.04
        if b in ('T', 'N', 'S0'): v = -np.linalg.norm((p-V['R'+s])[1:])
        U[n] = (MUZ[0]+g*x*d, MUZ[1]+v*d)
    U['Chin'] = (MUZ[0], U['Q3'][1]+float(np.linalg.norm(V['Chin']-V['Q3']))*d*.8)
    return U

def head(m):
    j = m.j; b = m.name; V = head_points(j); h = 'Head'; m.part = 'head'
    U, W = head_uv(V, j), muzzle_uv(V, j)
    I = {n: m.add(p, h) for n, p in V.items()}
    half = {'-': 0, '+': 1}
    def F(*n, side):
        s = side; N = [k if k in V else k+s for k in n]; g = 1 if s == '+' else -1
        m.face([I[k] for k in N], [(CX[half[s]]+(g*(U[k][0])+0), U[k][1]) for k in N])
    def M(*N): m.face([I[k] for k in N], [W[k] for k in N])
    for s in '+-':
        f = lambda *n: F(*n, side=s)
        fur = lambda *n: m.fur([I[k if k in V else k+s] for k in n])
        f('P0', 'A', 'B'); f('P0', 'B', 'Bc'); f('A', 'C', 'B')
        f('Bc', 'B', 'Eye'); f('Bc', 'Eye', 'N'); f('N', 'Eye', 'S0'); f('Eye', 'B', 'K2'); f('Eye', 'K2', 'S0'); f('S0', 'K2', 'S1')
        f('B', 'C', 'D', 'K2'); f('K2', 'D', 'G'); f('K2', 'G', 'K3'); f('G', 'E', 'K3'); f('D', 'Tip', 'G'); f('G', 'Tip', 'E')
        fur('P0', 'A', 'P1'); fur('P1', 'A', 'A2'); fur('P1', 'A2', 'Pk'); fur('A', 'A2', 'C2', 'C'); fur('A2', 'Pk', 'Ck', 'C2')
        fur('D', 'H', 'Tip'); fur('H', 'E', 'Tip'); fur('C', 'C2', 'D2', 'D'); fur('D', 'D2', 'H'); fur('D2', 'E2', 'H'); fur('E2', 'E', 'H')
        fur('C2', 'Ck', 'Dk', 'D2'); fur('D2', 'Dk', 'Ek', 'E2')
        fur('K3', 'E', 'F'); fur('F', 'E', 'E2'); fur('F', 'E2', 'Ek'); fur('K3', 'F', 'Chin')
    m.face([I[k] for k in ('Bc', 'N+', 'N-')], [(CX[1]+(1 if k == 'N+' else -1 if k == 'N-' else 0)*U[k][0], U[k][1]) for k in ('Bc', 'N+', 'N-')])
    m.fur([I['F+'], I['F-'], I['Ek']]); m.fur([I['Chin'], I['F+'], I['F-']])
    m.part = 'muzzle'
    # The bridge stands proud of the face: a short shelf runs back from its ridge to the eye plane.
    M('T+', 'T-', 'R-', 'R+'); M('N+', 'N-', 'T-', 'T+')
    for s in '+-':
        k = lambda *n: M(*[q if q in V else q+s for q in n])
        k('N', 'S0', 'S1', 'T'); k('T', 'S1', 'R'); k('R', 'S1', 'F2'); k('S1', 'K2', 'F2'); k('F2', 'K2', 'K3', 'F2b'); k('F2b', 'K3', 'F3'); k('F3', 'K3', 'Chin')
    front(m, V, I, W)
    nose(m, V); ears(m); hair(m, V)

MOUTH = json.loads((HERE/'fit/marks.json').read_text()) if (HERE/'fit/marks.json').exists() else {}
def front(m, V, I, W):
    """Lip plane. The opening is modelled: a shallow cavity with its own floor and a solid fang."""
    loop = ['R-', 'R+', 'F2+', 'F2b+', 'F3+', 'Chin', 'F3-', 'F2b-', 'F2-']
    marks = MOUTH.get(m.name, {})
    if OPT['mouth'] == 'paint' or 'mouth' not in marks:
        for t in [('R+', 'R-', 'Q2')]: m.face([I[k] for k in t], [W[k] for k in t])
        for s in '+-':
            for t in [('R', 'F2', 'Q2'), ('Q2', 'F2', 'F2b'), ('Q2', 'F2b', 'Q3'), ('F2b', 'F3', 'Q3'), ('F3', 'Chin', 'Q3')]:
                t = [k if k in V else k+s for k in t]; m.face([I[k] for k in t], [W[k] for k in t])
        return
    lip = [np.array(p) for p in marks['mouth']]            # local 3D points on the lip plane, clockwise from the near top corner
    ids = [m.add(p, 'Head') for p in lip]
    d = DENS[m.j]; zr = (V['R+'][2]+V['R-'][2])/2
    uvl = [(MUZ[0]+p[0]*1.08*d, MUZ[1]+(zr-p[2])*1.04*d) for p in lip]
    c = np.mean(lip, 0)[[0, 2]]
    ang = lambda p: np.arctan2(p[0]-c[0], p[2]-c[1])
    outer = [(ang(V[k]), I[k], W[k]) for k in loop]; inner = [(ang(p), i, u) for p, i, u in zip(lip, ids, uvl)]
    zipper(m, outer, inner)
    # cavity
    m.part = 'mouth'
    depth = np.array([0, .075, -.004])
    back = [m.add(c3+(p-c3)*.82+depth, 'Head') for c3 in [np.mean(lip, 0)] for p in lip]
    shift = lambda u, k=.82: (MUZ[0]+(u[0]-MUZ[0]), u[1])
    n = len(ids)
    for i in range(n): m.face([ids[i-1], ids[i], back[i], back[i-1]], [uvl[i-1], uvl[i], inset(uvl, i), inset(uvl, i-1)])
    m.face(back, [inset(uvl, i) for i in range(n)])
    if 'fang' in marks:
        a, b, t = [np.array(p) for p in marks['fang']]; m.part = 'fang'
        r = (b-a)/2; mid = (a+b)/2+[0, .012, .012]; dp = np.array([0, .02, 0])
        ring = [m.add(p, 'Head') for p in (a+[0, .012, .012], mid-dp*1.1, b+[0, .012, .012], mid+dp)]; tip = m.add(t-[0, .006, 0], 'Head')
        m.swatch(ring, 'white')
        for i in range(4): m.swatch([ring[i-1], ring[i], tip], 'white')
def inset(uvl, i, k=.86):
    c = np.mean(uvl, 0); return tuple(c+(np.array(uvl[i])-c)*k)
def zipper(m, A, B, paint=None):
    """triangulate between two closed loops [(angle, vertex, uv)] sorted by angle"""
    A = sorted(A, key=lambda a: a[0]); B = sorted(B, key=lambda a: a[0])
    i = j = 0; na, nb = len(A), len(B)
    ga = lambda i: A[i % na][0]+tau*(i//na); gb = lambda j: B[j % nb][0]+tau*(j//nb)
    j = min(range(nb), key=lambda q: abs((gb(q)-ga(0)+pi) % tau-pi)); j0 = j; off = round((gb(j)-ga(0))/tau)*tau
    while i < na or j < j0+nb:
        a, b = A[i % na], B[j % nb]
        if j >= j0+nb or (i < na and (ga(i+1)+ga(i))/2 <= (gb(j+1)+gb(j))/2-off): t = (a, A[(i+1) % na], b); i += 1
        else: t = (a, B[(j+1) % nb], b); j += 1
        if paint: paint([q[1] for q in t])
        else: m.face([q[1] for q in t], [q[2] for q in t])

def caster(m, tags=('head', 'muzzle')):
    """Ray from the solved concept camera through a point or a concept pixel to the solved head.
    Returns cast(target) -> (distance, uv, local point, how far inside a triangle)."""
    C = PARTS_ALL['camera']; H = PARTS['Head.'+m.name]; Rh = np.array(H['R']); k = [1, .76][m.j]; e = np.radians(C['elevation'])
    R = np.array([[1, 0, 0], [0, -np.sin(e), -np.cos(e)], [0, np.cos(e), -np.sin(e)]])
    org = (np.array(C['position'])-H['t'])@Rh/k+[0, 0, 1.13]
    tri = [(f, q) for f, q in triangles(m) if m.tag[f] in tags and not (m.tag[f] == 'head' and min(u for u, _ in m.uv[f]) > 97)]
    def cast(p):
        d = unit(np.array(p)-org) if len(p) == 3 else (R.T@np.array([(p[0]-627)/C['focal'], (p[1]-627)/C['focal'], 1]))@Rh
        best = near = None
        for f, q in tri:
            a, b, c = [m.v[m.f[f][i]] for i in q]; M = np.stack([b-a, c-a, -d], 1)
            if abs(np.linalg.det(M)) < 1e-12: continue
            u, v, w = np.linalg.solve(M, org-a); inside = min(u, v, 1-u-v)
            if w <= 0: continue
            t = np.array([m.uv[f][i] for i in q]); r = (w, t[0]+u*(t[1]-t[0])+v*(t[2]-t[0]), org+w*d, inside)
            if inside >= -1e-9 and (best is None or w < best[0]): best = r
            if near is None or inside > near[3]: near = r
        return best or near
    cast.origin = org; return cast

def nose(m, V):
    m.part = 'nose'
    a, b = V['R-'], V['R+']; mid = (a+b)/2; x = (b-a)/2
    down = unit([0, V['Q2'][1]-mid[1]+.0, V['Q2'][2]-mid[2]]); out = unit([0, -1, .12]); h = .066
    outline = [mid-x*.95, mid+x*.95, mid+x*.88+down*h*.62, mid+x*.55+down*h, mid-x*.55+down*h, mid-x*.88+down*h*.62]
    back = [m.add(p-out*.03, 'Head') for p in outline]; rim = [m.add(p+out*.006, 'Head') for p in outline]
    c = np.mean(outline, 0); face = [m.add(c+(p-c)*[.8, .8, .74]+out*.024+[0, 0, .006], 'Head') for p in outline]
    for r, t in ((back, rim), (rim, face)):
        for i in range(6): m.swatch([r[i-1], r[i], t[i], t[i-1]], 'nose')
    m.swatch(face, 'nose'); m.swatch(back, 'nose')

EARSHIFT = {'Older': {'+': (.035, -.03)}, 'Younger': {'+': (.022, 0)}}
def ears(m):
    d = EARD[m.j]; e = EAR
    for s in '+-':
        m.part = 'ear'; g = 1 if s == '+' else -1
        R = np.array(PARTS['Ear.'+m.name][s]); c = R.mean(0)
        n = unit(np.cross(R[0]-R[3], R[2]-R[6])); n = n if n[1] < 0 else -n
        rows = [c+(R-c)*.72+np.array([0, .085, 0]), R, c+(R-c)*.76+n*.042]
        rings = [[m.add(p, 'Head') for p in r] for r in rows]
        def uv(p):
            q = p-c-np.array([*EARSHIFT[m.name].get(s, (0, 0)), 0])[[0, 2, 1]]; return (e[0]+e[2]/2+g*q[0]*d, e[1]+e[3]/2-q[2]*d)
        for i in range(8): m.fur([rings[0][i-1], rings[0][i], rings[1][i], rings[1][i-1]])
        for i in range(8): m.fur([rings[1][i-1], rings[1][i], rings[2][i], rings[2][i-1]])
        hub = m.add(c+n*.012, 'Head')
        for i in range(8): m.face([rings[2][i-1], rings[2][i], hub], [uv(rows[2][i-1]), uv(rows[2][i]), uv(c)])
        m.fur(rings[0])

BLADE = .85
def hair(m, V):
    H = {k: np.array(v) for k, v in PARTS['Hair.'+m.name].items()}; m.part = 'hair'
    cast = caster(m, ('head',)); seat = lambda p, lift=.004: (lambda r: r[2] if r[3] >= 0 else p)(cast(p))+np.array([0, -lift, lift])
    if m.j == 0:
        # one jagged crest: lit upper sheet, a folded lower band, a solid back
        H['bl'] = H['bl']+[.03, 0, .012]
        for k in ('bl', 'br', 'front'): H[k] = seat(H[k])
        H['mid'] = V['P0']+[0, -.004, .012]      # the crest springs from the crown edge A-P0-A
        up = [H['bl'], H['tip1'], H['notch'], H['tip2'], H['br'], H['mid']]
        fr = [m.add(p, 'Head') for p in up]
        root = m.add(V['P0']+[0, .002, -.012], 'Head')          # the fold stands upright, one thin band high
        bk = [m.add(p+q, 'Head') for p, q in zip(up, [np.array([.03, .16, -.03]), np.array([0, .012, 0]), np.array([0, .085, .0]), np.array([0, .012, 0]), np.array([-.01, .15, -.03])])]
        for t in [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5)]: m.fur([fr[i] for i in t])
        m.fur([fr[0], fr[5], root]); m.fur([fr[5], fr[4], root])
        for t in [(0, 1, 2), (0, 2, 4), (2, 3, 4)]: m.fur([bk[i] for i in t])
        for i in range(4): m.fur([fr[i], fr[i+1], bk[i+1], bk[i]])
        m.fur([bk[0], fr[0], root]); m.fur([fr[4], bk[4], root]); m.fur([bk[4], bk[0], root])
    else:
        # lightning bolt slab. Its lower point continues as a painted mark on the forehead.
        order = ['out1', 'tl', 'tip1', 'notch', 'tip2', 'br', 'in1']
        thick = dict(out1=.05, tl=.045, tip1=.012, notch=.05, tip2=.012, br=.05, in1=.05)
        # The blade is one plane: it leaves the forehead at the painted tip and leans back less than the skull does.
        o = seat(H['in1'], .004); a, b, c = V['P0'], V['B+'], V['B-']; nf = unit(np.cross(c-a, b-a)); nf = nf if nf[1] < 0 else -nf
        n = unit(nf*BLADE+unit([0, -1, .12])*(1-BLADE)); eye = cast.origin
        for k in order: d = H[k]-eye; H[k] = eye+d*((o-eye)@n)/(d@n)
        x, y = SWATCH['white']; A = np.array([H[k] for k in order]); lo = A.min(0); sp = A.max(0)-lo
        flat = lambda ids: m.face(ids, [(x+.5+14*(m.v[i][0]-lo[0])/sp[0], y+.5+9*(1-(m.v[i][2]-lo[2])/sp[2])) for i in ids])
        fr = [m.add(H[k], 'Head') for k in order]; bk = [m.add(H[k]+unit(H[k]-eye)*thick[k]+[0, 0, -.004], 'Head') for k in order]
        for r in (fr, bk):
            for t in [(0, 1, 3), (1, 2, 3), (0, 3, 6), (3, 4, 6), (4, 5, 6)]: flat([r[i] for i in t])
        for i in range(7): m.swatch([fr[i-1], fr[i], bk[i], bk[i-1]], 'white')

# ------------------------------------------------------------------ limbs
SHOULDER = (.153, 0, .979); ELBOW = (.342, 0, .845); WRIST = (.482, 0, .746); PALM = .125
HIP = (.125, 0, .592); KNEE = (.232, -.03, .448); ANKLE = (.244, 0, .235); ANKLE_X = .244
def hand_frame(s):
    along = unit([s, 0, -.71]); back = np.array([-along[2]*s, 0, abs(along[0])]); ex = np.array([0, s, 0.])
    return np.stack([ex, -along, back], 1), np.array([s*WRIST[0], 0, WRIST[2]])+along*PALM
def arm(m, s):
    m.part = 'limb'; suf = '.L' if s > 0 else '.R'; a, f, p = [n+suf for n in ('UpperArm', 'Forearm', 'Hand')]
    ax = unit([s, 0, -.71]); q = np.stack([[0, 1, 0], np.cross(ax, [0, 1, 0]), ax], 1); n = 6; rings = []
    for x, z, r, w in [(.087, 1.024, .066, 'Chest'), (.17, .967, .1, {a: .8, 'Chest': .2}), (.342, .845, .118, {a: .5, f: .5}), (.42, .79, .1, {f: .75, p: .25})]:
        rings.append([m.add(np.array([s*x, 0, z])+q@np.array([r*cos(k*tau/n+pi/6), r*sin(k*tau/n+pi/6), 0]), w) for k in range(n)])
    for r, t in zip(rings, rings[1:]):
        for i in range(n): m.fur([r[i-1], r[i], t[i], t[i-1]])
    m.fur(rings[0]); return rings[-1]
KNUCKLE = float(os.environ.get('CUB_KNUCKLE', .006))   # how far the knuckle ridge sits behind the claw bases
def fist(m, s, rim):
    suf = '.L' if s > 0 else '.R'; bone = 'Hand'+suf; m.part = 'fist'
    P = {k: np.array(v) for k, v in PARTS[f'Hand.{m.name}{suf}']['v'].items()}; g = s
    R, o = hand_frame(s); put = lambda q, w=bone: m.add(R@q+o, w)
    # Outline corners next to a claw stay behind its base; they slide along the solved view ray, which keeps the traced outline.
    T = PARTS[f'Hand.{m.name}{suf}']; Rh = np.array(T['R']); eye = (np.array(PARTS_ALL['camera']['position'])-T['t'])@Rh/[1, .76][m.j]
    corners = [P[f'c{i}{k}'] for i in (1, 2, 3) for k in ('to', 'ti', 'so', 'si')]
    def behind(p):
        y = max([p[1]]+[q[1]+.035 for q in corners if np.hypot(*(p-q)[[0, 2]]) < .11]); d = p-eye
        return p+d*min(max(0, (y-p[1])/d[1]), .03) if abs(d[1]) > 1e-6 else p
    def slide(p, y): d = p-eye; return p+d*max(0, (y-p[1])/d[1]) if abs(d[1]) > 1e-6 else p
    ring = [behind(P[f'p{i}']) for i in range(8)]; c = np.mean(ring, 0)
    ring = [slide(p, .0) if p[2] < -.1 else p for p in ring]          # palm heel tucks under, it never leads the claws
    k0, k3 = P['k0'], P['k3']
    top = (P['p0']+P['p1'])/2
    k1 = k0*.66+k3*.34+[0, -.03, .012]; k2 = k0*.33+k3*.67+[0, -.03, .012]
    nail = {i: (P[f'c{i}to'], P[f'c{i}ti']) for i in (1, 2, 3)}
    up = np.array([0, .02, .014])
    n0 = nail[1][0]+[g*.022, .035, 0]; n1 = (nail[1][1]+nail[2][0])/2+up; n2 = (nail[2][1]+nail[3][0])/2+up; n3 = nail[3][1]+[-g*.022, .035, 0]
    lo = lambda i: (P[f'c{i}so']+P[f'c{i}si'])/2
    # The back of the fist rolls over the knuckle row into the claw face without an overhang.
    lip = lambda k, n: np.array([k[0], max(k[1], n[1]+KNUCKLE), k[2]])
    k0, k1, k2, k3 = lip(k0, n0), lip(k1, n1), lip(k2, n2), lip(k3, n3)
    near = lambda k: min(ring, key=lambda p: np.hypot(*(p-k)[[0, 2]]))
    k0 = np.array([k0[0], min(k0[1], (near(k0)[1]+k1[1])/2-.012), k0[2]]); k3 = np.array([k3[0], min(k3[1], (near(k3)[1]+k2[1])/2-.012), k3[2]])
    q0 = P['c1so']+[g*.012, .045, -.035]; q1 = (lo(1)+lo(2))/2+[0, .04, -.06]; q2 = (lo(2)+lo(3))/2+[0, .04, -.06]; q3 = P['c3si']+[-g*.012, .045, -.035]
    # keep the plate inside the outline ring so the ring stays the silhouette
    def inside(p, k=.9):
        d = (p-c)[[0, 2]]; rr = [(r-c)[[0, 2]] for r in ring]; lim = 9
        for a, b in zip(rr, rr[1:]+rr[:1]):
            M = np.array([d, a-b]).T
            if abs(np.linalg.det(M)) > 1e-9:
                t, u = np.linalg.solve(M, a)
                if t > 0 and -1e-6 <= u <= 1+1e-6: lim = min(lim, t)
        return p if lim > 1/k else np.array([c[0]+d[0]*lim*k, p[1], c[2]+d[1]*lim*k])
    plate = [inside(p) for p in (k0, k1, k2, k3, n3, q3, q2, q1, q0, n0, n1, n2)]
    ids = [put(p) for p in plate]; K0, K1, K2, K3, N3, Q3, Q2, Q1, Q0, N0, N1, N2 = ids
    outer = [put(p) for p in ring]; mc = np.mean(plate, 0)*.5+c*.5
    # The spread knuckles fan the root ring outward from the wrist.
    back = [put(c+(p-c)*[.8, 1, .8]+[0, .07, 0]) for p in ring]
    ang = lambda p: np.arctan2(p[2]-mc[2], (p[0]-mc[0])*g)
    paint = lambda t: m.fur(t)
    inner = [(ang(p), i, None) for p, i in zip(plate[:10], ids[:10])]
    zipper(m, [(ang(p), i, None) for p, i in zip(ring, outer)], inner, paint)
    for t in [(K0, K1, N1, N0), (K1, K2, N2, N1), (K2, K3, N3, N2), (N0, N1, Q1, Q0), (N1, N2, Q2, Q1), (N2, N3, Q3, Q2)]: m.fur(list(t))
    for i in range(8): m.fur([outer[i-1], outer[i], back[i], back[i-1]])
    loc = lambda i: R.T@(m.v[i]-o)
    cb = np.mean([loc(i) for i in rim], 0); a2 = lambda p, k: np.arctan2(p[2]-k[2], (p[0]-k[0])*g)
    bk = [loc(i) for i in back]; cbk = np.mean(bk, 0)
    zipper(m, [(a2(p, cbk), i, None) for p, i in zip(bk, back)], [(a2(loc(i), cb), i, None) for i in rim], paint)
    m.part = 'claw'
    for i in (1, 2, 3):
        to, ti, so, si, tip = [P[f'c{i}{k}'] for k in ('to', 'ti', 'so', 'si', 'tip')]
        mid = (so+si)/2; lo_, li = 2*mid-ti+[0, .035, .01], 2*mid-to+[0, .035, .01]
        base = [to, ti, si, li, lo_, so]; cc = np.mean(base, 0); root = [cc+(p-cc)*.62+[0, .055, -.004] for p in base]
        claw(m, [put(p) for p in root], [put(p) for p in base], put(tip))
def claw(m, root, base, tip):
    x, y, w, h = CLAW; n = len(base)
    for i in range(n):
        a, b = (x+w*k/n*.98+.1 for k in (i, i+1))
        m.face([root[i-1], root[i], base[i], base[i-1]], [(a, y-.6), (b, y-.6), (b, y+.6), (a, y+.6)])
        m.face([base[i-1], base[i], tip], [(a, y+.6), (b, y+.6), ((a+b)/2, y+h-.6)])
    m.face(root, [(x+5+2*sin(k*tau/n), y+.8+.5*cos(k*tau/n)) for k in range(n)])
def leg(m, s):
    m.part = 'limb'; suf = '.L' if s > 0 else '.R'; t, l, b = [n+suf for n in ('Thigh', 'Shin', 'Foot')]
    P = {k: np.array(v) for k, v in PARTS[f'Shin.{m.name}{suf}']['v'].items()}; o = np.array([s*ANKLE_X, 0, 0]); g = s
    knee = [P['k0'], P['k1'], P['k2'], P['k3'], P['k3']*[.6, 0, 1]+[0, .085, 0], P['k0']*[.6, 0, 1]+[0, .095, 0]]
    ank = [P['a0'], P['a1'], P['a2'], P['a3'], P['a3']*[.7, 0, 1]+[0, .075, 0], P['a0']*[.7, 0, 1]+[0, .075, 0]]
    ca = np.mean(ank, 0); deep = [ca+(p-ca)*.7-[0, 0, .05] for p in ank]
    hip = []; thigh = []
    for k in range(6):
        a = [.15, pi*.36, pi*.64, pi-.15, pi*1.32, pi*1.68][k]
        hip.append(np.array([s*HIP[0]+g*.095*cos(a), -.1*sin(a), .665])); thigh.append(np.array([s*.165+g*.128*cos(a), -.02-.13*sin(a), .565]))
    rings = [[m.add(p, {'Pelvis': .36, t: .64}) for p in hip], [m.add(p+o, {t: .3, l: .7}) for p in knee], [m.add(p+o, l) for p in ank], [m.add(p+o, {l: .6, b: .4}) for p in deep]]
    for r, q in zip(rings, rings[1:]):
        for i in range(6): m.fur([r[i-1], r[i], q[i], q[i-1]])
    m.fur(rings[0]); m.fur(rings[-1])
def foot(m, s):
    suf = '.L' if s > 0 else '.R'; b = 'Foot'+suf; m.part = 'foot'
    P = {k: np.array(v) for k, v in PARTS[f'Foot.{m.name}{suf}']['v'].items()}; o = np.array([s*ANKLE_X, 0, 0]); g = s
    # ankle ring of the shin carried into the foot's own frame through the solved concept pose
    sh, ft = PARTS[f'Shin.{m.name}{suf}'], PARTS[f'Foot.{m.name}{suf}']; k_ = [1, .76][m.j]
    A = {k: np.array(ft['R']).T@(np.array(sh['R'])@np.array(v)*k_+np.array(sh['t'])-np.array(ft['t']))/k_ for k, v in sh['v'].items()}
    at = lambda x, y, z: np.array([g*x, y, z])
    F = {k: P[k] for k in ('RO', 'R1', 'R2', 'RI', 'HTi', 'AO', 'AI')}
    F['HBi'] = P['HBi']*[1, 1, 0]; F['BI'] = P['c3bi']*[1, 1, 0]+at(-.004, .004, 0)
    F['HTo'] = P['HTi']*[-1, 1, 1]+at(.012, -.02, 0); F['HBo'] = P['HBi']*[-1, 1, 0]+at(-.01, 0, 0)
    F['BO'] = np.array([P['c1to'][0]+g*.012, P['c1bi'][1]+.01, 0]); F['b1'] = np.array([(P['c1ti'][0]+P['c2to'][0])/2, (P['c1bi'][1]+P['c2bi'][1])/2, 0]); F['b2'] = np.array([(P['c2ti'][0]+P['c3to'][0])/2, (P['c2bi'][1]+P['c3bi'][1])/2, 0])
    zt = min(P['AO'][2], P['AI'][2], A['a1'][2], A['a2'][2])-.012
    F['F1'], F['F2'] = [(A[a]*(1-k)+A[b]*k)*[1.03, 1.03, 1] for a, b, k in (('a1', 'a2', .3), ('a2', 'a1', .3))]
    F['Zi'] = np.array([P['AI'][0]*.75, max(P['AI'][1]+.08, .06), zt]); F['Zo'] = np.array([P['AO'][0]*.75, max(P['AO'][1]+.09, .06), zt])
    I = {k: m.add(p+o, b) for k, p in F.items()}
    for q in ['AO RO R1 F1', 'F1 R1 R2 F2', 'F2 R2 RI AI', 'AI RI HTi', 'AI HTi Zi', 'AO HTo RO', 'AO Zo HTo', 'Zi HTi HTo Zo', 'RI HTi HBi BI', 'RO HTo HBo BO', 'HTi HTo HBo HBi',
              'RO R1 b1 BO', 'R1 R2 b2 b1', 'R2 RI BI b2', 'BO b1 b2 BI HBi HBo', 'AO F1 F2 AI Zi Zo']: m.fur([I[k] for k in q.split()])
    m.part = 'toe'
    for i in (1, 2, 3):
        to, ti, bi, tip = [P[f'c{i}{k}'] for k in ('to', 'ti', 'bi', 'tip')]; bi = bi*[1, 1, 0]; tip = tip*[1, 1, 0]+[0, 0, .001]
        bo = np.array([to[0]+(ti[0]-bi[0])*.8, bi[1], 0]); base = [to, ti, bi, bo]
        cc = np.mean(base, 0); root = [cc+(p-cc)*[.62, 1, .7]+[0, .04, 0] for p in base]
        claw(m, [m.add(p+o, b) for p in root], [m.add(p+o, b) for p in base], m.add(tip+o, b))

def build(j):
    m = Mesh(j); head(m); torso(m)
    for s in (1, -1): fist(m, s, arm(m, s)); leg(m, s); foot(m, s)
    return m
def triangles(m):
    """fan-free quad split along the shorter diagonal, polygons by fan"""
    out = []
    for k, f in enumerate(m.f):
        n = len(f)
        if n == 4:
            d = [np.linalg.norm(m.v[f[a]]-m.v[f[a+2]]) for a in (0, 1)]
            tri = [(0, 1, 2), (0, 2, 3)] if d[0] <= d[1] else [(0, 1, 3), (1, 2, 3)]
        else: tri = [(0, i, i+1) for i in range(1, n-1)]
        out += [(k, t) for t in tri]
    return out
if __name__ == '__main__':
    for j in (0, 1):
        m = build(j); T = triangles(m); from collections import Counter
        E = Counter(tuple(sorted((m.f[k][t[a]], m.f[k][t[(a+1) % 3]]))) for k, t in T for a in range(3))
        print(m.name, len(T), 'triangles', len(m.v), 'verts, open edges', sum(v != 2 for v in E.values()), Counter(m.tag[k] for k, _ in T))
