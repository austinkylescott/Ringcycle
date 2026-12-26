"""Measure renders against the PS1 concept on the native 1254 px canvas.
python measure.py OUT.json NAME=render.png ... [--sheet DIR]
Regions are fixed windows traced on the concept, so a displaced part costs overlap. 'aligned' repeats the overlap
after the best 2D similarity (shift, turn, scale) per region: what remains there is shape, not pose or camera."""
import sys, json, cv2, numpy as np
from pathlib import Path
from scipy.optimize import minimize
HERE = Path(__file__).resolve().parent; REF = next((HERE.parents[1]/'references/ps1-concept').glob('*.png'))
WIN = {'Older': dict(body=(55, 100, 652, 1112), head=(150, 105, 650, 562), muzzle=(305, 385, 590, 566), eyes=(310, 283, 600, 452), hands=[(68, 485, 262, 700), (425, 635, 622, 840)], feet=[(100, 920, 340, 1110), (355, 895, 600, 1080)]),
       'Younger': dict(body=(652, 340, 1180, 1112), head=(735, 345, 1160, 695), muzzle=(750, 525, 966, 685), eyes=(778, 468, 1012, 596), hands=[(650, 645, 806, 802), (1000, 675, 1180, 826)], feet=[(685, 955, 865, 1090), (925, 965, 1100, 1110)])}
def load(p): im = cv2.imread(str(p)); assert im is not None and im.shape[:2] == (1254, 1254), p; return im
def classes(im):
    """Foreground and colour classes, one rule for the concept and every render."""
    I = im.astype(int); bg = np.median(np.concatenate([I[:, :40], I[:, -40:]], 1), 1)[:, None]; d = np.abs(I-bg).max(2)
    h, s, v = cv2.split(cv2.cvtColor(cv2.GaussianBlur(im, (3, 3), 0), cv2.COLOR_BGR2HSV)); y = np.arange(1254)[:, None]
    fg = d > 16; fg &= ~((y > 1010) & (I.max(2) < 64))              # the concept's painted floor shadow
    fg = cv2.morphologyEx(cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))), cv2.MORPH_CLOSE, np.ones((5, 5)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(1-fg)            # dark ink inside the body is not background
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 600 or (st[i, cv2.CC_STAT_TOP] < 560 and st[i, cv2.CC_STAT_AREA] < 20000 and st[i, 0] > 0): fg[lab == i] = 1
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 4000: fg[lab == i] = 0
    cream = (h >= 5) & (h <= 24) & (s > 38) & (s < 175) & (v > 70); white = (s < 45) & (v > 130); ink = (v < 74) & (s < 120)
    red = ((h > 165) | (h < 5)) & (s > 90) & (v > 40)
    f = fg > 0; m = lambda a: cv2.morphologyEx((a & f).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
    return dict(shape=fg, cream=m(cream), white=m(white), ink=m(ink), red=m(red), lum=cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), 2.5).astype(float), blue=m((h > 95) & (h < 130) & (s > 120)))
def win(a, w): x0, y0, x1, y1 = w; return a[y0:y1, x0:x1]
def iou(a, b): a, b = a > 0, b > 0; return float((a & b).sum()/max(1, (a | b).sum()))
def contour(a, b):
    """symmetric contour distance: mean and 95th percentile, px"""
    e = [cv2.morphologyEx(np.pad(q, 0), cv2.MORPH_GRADIENT, np.ones((3, 3)))[2:-2, 2:-2] > 0 for q in (a, b)]
    if not e[0].any() or not e[1].any(): return None, None
    D = [cv2.distanceTransform((~q).astype(np.uint8), cv2.DIST_L2, 5) for q in e]; v = np.concatenate([D[1][e[0]], D[0][e[1]]]); return float(v.mean()), float(np.percentile(v, 95))
def align(a, b, w):
    """best similarity of render mask b onto concept mask a inside window w"""
    x0, y0, x1, y1 = w; c = ((x0+x1)/2, (y0+y1)/2); A = win(a, w).astype(np.float32)
    pad = 80; B = b[max(0, y0-pad):y1+pad, max(0, x0-pad):x1+pad].astype(np.float32); ox, oy = max(0, x0-pad), max(0, y0-pad)
    A = cv2.GaussianBlur(A, (0, 0), 1.5); B = cv2.GaussianBlur(B, (0, 0), 1.5)
    def warp(p):
        M = cv2.getRotationMatrix2D(c, p[2]*3, float(np.exp(p[3]*.05))); M[:, 2] += [p[0]*8, p[1]*8]; M = M@np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1]]); M[:, 2] -= [x0, y0]
        return cv2.warpAffine(B, M, (x1-x0, y1-y0))
    f = lambda p: float(np.abs(warp(p)-A).mean()); best = min((minimize(f, s, method='Nelder-Mead', options=dict(maxiter=180, xatol=.02, fatol=1e-5)) for s in ([0, 0, 0, 0], [2, 1, 0, 1])), key=lambda r: r.fun)
    p = best.x; return iou(warp(p) > .5, win(a, w)), [round(p[0]*8, 1), round(p[1]*8, 1), round(p[2]*3, 1), round(float(np.exp(p[3]*.05)), 3)]
def score(C, R):
    out = {}
    for b, W in WIN.items():
        o = out[b] = {}
        for r, ws in W.items():
            ws = ws if isinstance(ws, list) else [ws]; q = {}
            q['iou'] = np.mean([iou(win(C['shape'], w), win(R['shape'], w)) for w in ws])
            cd = [contour(win(C['shape'], w), win(R['shape'], w)) for w in ws]; cd = [c for c in cd if c[0] is not None]
            if cd: q['contour_mean'], q['contour_p95'] = np.mean(cd, 0)
            if r in ('head', 'hands', 'feet'):
                al = [align(C['shape'], R['shape'], w) for w in ws]; q['aligned_iou'] = np.mean([a for a, _ in al]); q['aligned_by'] = [m for _, m in al]
            for k in dict(muzzle=['cream', 'red', 'ink'], eyes=['white', 'ink'], hands=['cream'], feet=['cream'], head=['cream', 'white', 'ink']).get(r, []): q['iou_'+k] = np.mean([iou(win(C[k], w), win(R[k], w)) for w in ws])
            q['cream_ratio'] = float(np.mean([win(R['cream'], w).sum()/max(1, win(C['cream'], w).sum()) for w in ws])) if r in ('muzzle', 'hands', 'feet') else None
            cc = [[], []]
            for w in ws:
                for k in ('blue', 'cream'):
                    ok = (win(C[k], w) > 0) & (win(R[k], w) > 0)
                    if ok.sum() > 300: L, M = win(C['lum'], w)[ok], win(R['lum'], w)[ok]; cc[0].append((L-L.mean())); cc[1].append((M-M.mean()))
            if cc[0]: q['shading_r'] = float(np.corrcoef(np.concatenate(cc[0]), np.concatenate(cc[1]))[0, 1])
            o[r] = {k: (round(float(v), 3) if isinstance(v, (float, np.floating)) else v) for k, v in q.items() if v is not None}
    return out
if __name__ == '__main__':
    C = classes(load(REF)); res = {}
    for a in sys.argv[2:]: n, p = a.split('=', 1); res[n] = score(C, classes(load(p)))
    Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
    keys = ['iou', 'aligned_iou', 'contour_mean', 'contour_p95', 'iou_cream', 'iou_red', 'iou_white', 'iou_ink', 'shading_r']
    for b in WIN:
        for r in WIN[b]: print(f'{b} {r}'); [print('   %-16s' % n, ' '.join(f'{k}={res[n][b][r][k]:.3f}' for k in keys if k in res[n][b][r])) for n in res]
