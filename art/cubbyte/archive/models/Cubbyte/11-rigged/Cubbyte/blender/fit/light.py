"""Estimate the concept's key and fill direction from its own shading.
blender -b -P build.py -- --study OUT --normals renders world normals (OUT/normal.png) from the solved camera.
python light.py NORMAL.png MASK.png CONCEPT.png : least squares per material class, robust to shadows and texels."""
import sys, numpy as np, cv2
from scipy.optimize import least_squares
N, M, I = [cv2.imread(p, cv2.IMREAD_UNCHANGED) for p in sys.argv[1:4]]
n = N[..., 2::-1].astype(float)/127.5-1; n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
lin = lambda c: np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
L = lin(I[..., 2::-1]/255.); m = M[..., 2::-1].astype(int)
cls = {'older fur': (43, 43, 216), 'younger fur': (26, 140, 240), 'cream': (236, 199, 159)}
rng = np.random.default_rng(0); X, Y, K = [], [], []
for k, (b, c) in enumerate(cls.items()):
    ok = np.abs(m-c).sum(2) < 60; ok = cv2.erode(ok.astype(np.uint8), np.ones((5, 5))) > 0
    hsv = cv2.cvtColor(I[..., :3], cv2.COLOR_BGR2HSV); med = np.median(hsv[ok], 0); ok &= (np.abs(hsv[..., 0].astype(int)-med[0]) < 9) & (hsv[..., 1] > med[1]*.6)
    ys, xs = np.nonzero(ok); s = rng.choice(len(ys), min(6000, len(ys)), False)
    y = L[ys[s], xs[s]]@[.2126, .7152, .0722]; X.append(n[ys[s], xs[s]]); Y.append(y/np.median(y)); K.append(np.full(len(s), k))
X, Y, K = map(np.concatenate, (X, Y, K))
def model(p):
    key = p[:3]; up = p[3]; amb = p[4]; back = p[5:8]
    return np.maximum(0, X@key)+np.maximum(0, X@back)+amb*(1+up*X[:, 2])
def res(p): f = model(p); s = np.concatenate([[1], p[8:10]])[K]; return np.concatenate([(f*s-Y)*1., .05*p[5:8]])
best = min((least_squares(res, [*s, .3, .4, *b, 1, 1], loss='soft_l1', f_scale=.12) for s in ([-.5, -.5, .8], [.5, -.5, .8], [0, -.8, .5]) for b in ([.3, .3, .1], [.3, -.3, .1])), key=lambda r: r.cost)
p = best.x; u = lambda v: np.round(v/np.linalg.norm(v), 2)
print('key', u(p[:3]), 'strength %.2f' % np.linalg.norm(p[:3]), '| second', u(p[5:8]), '%.2f' % np.linalg.norm(p[5:8]), '| ambient %.2f hemisphere %.2f' % (p[4], p[3]))
f = model(p)*np.concatenate([[1], p[8:10]])[K]
for k, b in enumerate(cls): s = K == k; print(b, 'r %.2f' % np.corrcoef(f[s], Y[s])[0, 1], 'p5-p95 concept', np.percentile(Y[s], [5, 25, 50, 75, 95]).round(2))
