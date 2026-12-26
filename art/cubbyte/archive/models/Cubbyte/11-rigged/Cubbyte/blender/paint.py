"""Original 128 x 128 albedo atlases, one per brother and expression. No light or shadow is painted.
Outlines come from fit/marks.json. Texels take full or half coverage, as in the concept."""
import json, random, sys
from math import cos, sin, pi
from pathlib import Path
from PIL import Image, ImageDraw
import geometry as G
K = 8
PAL = [dict(fur='#2020ce', cream='#ecc7a5', iris='#0a2f86', blue='#0a57c4', bright='#0c88f2'),
       dict(fur='#0c86e2', cream='#eec9a6', iris='#0b3d1c', blue='#0c7a24', bright='#2fd23c')]
INK, WHITE, SCLERA, GOLD = '#070608', '#dfd6de', '#d6cdd8', '#ecc600'
SLIM = .78
def rgb(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
def atlas(j, expression='Open'):
    p = PAL[j]; M = G.MOUTH[G.NAMES[j]]['uv']; im = Image.new('RGB', (128, 128), p['fur'])
    def fill(c, *polys, mask=None, hard=False):
        big = Image.new('L', (128*K, 128*K)); d = ImageDraw.Draw(big)
        for q in polys: d.polygon([(x*K, y*K) for x, y in q], 255)
        a = big.resize((128, 128), Image.Resampling.BOX).point(lambda v: (255 if v > 127 else 0) if hard else round(v/255*4)*255//4)
        if mask is not None: a = Image.composite(a, Image.new('L', a.size), mask)
        im.paste(Image.new('RGB', im.size, c), (0, 0), a); return a
    box = lambda x, y, w, h: [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]
    mir = lambda q: [(2*G.CX[0]-x, y) for x, y in q]
    move = lambda q, dx, dy=0: [(x+dx, y+dy) for x, y in q]
    # stripes / bolt tip, circuits on both cheeks, cream that wraps onto the cheek
    if j == 0:
        for s in ('stripe1', 'stripe2'):
            q = [(x if x < G.CX[0] else G.CX[0]+(x-G.CX[0])*.6, y) for x, y in M[s]]; n = len(q)
            # a texel's half coverage reads as extra width once it is lit, so each side gives up a little
            c = [((q[i][0]+q[(n-1-i+1)%n][0])/2, (q[i][1]+q[(n-1-i+1)%n][1])/2) for i in range(n)]
            fill(WHITE, [(cx+(x-cx)*SLIM, cy+(y-cy)*SLIM) for (x, y), (cx, cy) in zip(q, c)])
    else: fill('#d6d0de', M['bolt'])
    for f in (lambda q: q, mir):
        fill(GOLD, f(M['circuit']), hard=True); fill(GOLD, f(M['ring']), hard=True); fill(p['fur'], f(M['hole']), hard=True)
    # Eyes. The traced far eye is the near one mirrored to within two texels, so one lid drawing
    # serves both. Sclera and iris are refitted to the extents traced on the far eye: the gaze differs.
    box4 = lambda q: (min(x for x, _ in q), min(y for _, y in q), max(x for x, _ in q), max(y for _, y in q))
    def refit(q, a, b): return [(b[0]+(x-a[0])/(a[2]-a[0])*(b[2]-b[0]), b[1]+(y-a[1])/(a[3]-a[1])*(b[3]-b[1])) for x, y in q]
    cx = lambda q: (box4(q)[0]+box4(q)[2])/2
    drop = box4(M['scleraF'])[3]-box4(M['sclera'])[3]
    for far in (0, 1):
        lid = move(mir(M['lid']), 0, drop) if far else M['lid']
        if expression in ('Blink', 'Happy', 'Hurt'):
            x0, _, x1, y1 = box4(lid); y = y1-7; m = (x0+x1)/2
            up = {'Blink': 1.5, 'Happy': -5, 'Hurt': 1}[expression]
            inner = 1 if G.CX[0] > m else -1; tilt = 2.5*inner if expression == 'Hurt' else 0
            top = [(x0, y-2.4+tilt*-1), (m, y+up-1.2), (x1, y-2.4+tilt)]
            fill(INK, top+[(x, v+2.4) for x, v in top[::-1]]); continue
        art = lambda k: refit(M[k], box4(M['iris']), box4(M['irisF'])) if far else M[k]
        sc = refit(M['sclera'], box4(M['sclera']), box4(M['scleraF'])) if far else M['sclera']
        fill(INK, lid); big = Image.new('L', (128*K, 128*K)); ImageDraw.Draw(big).polygon([(x*K, y*K) for x, y in lid], 255)
        lidmask = big.resize((128, 128), Image.Resampling.BOX).point(lambda v: 255 if v > 127 else 0)
        fill(SCLERA, sc, mask=lidmask); fill(INK, art('iris'), mask=lidmask); fill(p['iris'], art('blue'), mask=lidmask)
        x0, y0, x1, y1 = box4(art('blue')); low = lambda k: [(x, max(y, y0+(y1-y0)*k)) for x, y in art('blue')]
        fill(p['blue'], low(.4), mask=lidmask); fill(p['bright'], art('bright'), mask=lidmask)
        snap = lambda q: (lambda b: box(round(b[0]), round(b[1]), max(2, round(b[2]-b[0]-.3)), max(2, round(b[3]-b[1]))))(box4(q))      # whole texels
        fill(INK, snap(art('pupil')), mask=lidmask, hard=True); fill('#f6f3fb', snap(art('shine')), mask=lidmask, hard=True)
        if expression == 'Angry':
            ys = min(y for _, y in lid); xs = [x for x, _ in lid]; inner = max(xs) if G.CX[0] > cx(lid) else min(xs); outer = min(xs) if inner == max(xs) else max(xs)
            fill(p['fur'], [(outer, ys-3), (inner, ys-3), (inner, ys+(max(y for _, y in lid)-ys)*.42), (outer, ys+.5)]); fill(INK, [(outer, ys), (inner, ys+(max(y for _, y in lid)-ys)*.36), (inner, ys+(max(y for _, y in lid)-ys)*.36+3), (outer, ys+3)])
    for f in (lambda q: q, mir): fill(p['cream'], f(M['cream']))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 66, 65, 110), p['cream'])
    if expression in ('Open', 'Happy'):
        fill('#8c1a29', M['mouth']); fill('#4c0c16', M['throat']); fill('#e03c50', M['tongue']); fill('#fa6c7c', M['tonguelight'])
        if G.OPT['mouth'] == 'paint':
            q = M['fang']; fill('#aba5b8', q); a, b, t = q; mid = lambda u, v, k: (u[0]+(v[0]-u[0])*k, u[1]+(v[1]-u[1])*k); fill('#e9e6f2', [mid(a, b, .18), mid(a, b, .68), t])
    else:
        c, y = G.MUZ[0], sum(v for _, v in M['mouth'][:4])/4+2; w = 9; b = 2.4 if expression == 'Closed' else -1.6
        top = [(c-w, y-b*.5), (c-w*.5, y+b*.6), (c, y+b*.35), (c+w*.5, y+b*.6), (c+w, y-b*.5)]; fill('#3b1a1c', top+[(x, v+1.5) for x, v in top[::-1]])
    # chest crescent
    fill(WHITE, [(70.5, 75), (82, 88), (93.5, 75), (88.5, 89), (82, [99, 98][j]), (75.5, 89)])
    for key, c in dict(white='#e6e0ea', collar='#29272c', metal='#96949e', nose='#1b191d', fur=p['fur']).items():
        x, y = G.SWATCH[key]; d.rectangle((x-1, y-1, x+16, y+11), c)
    x, y, w, h = G.EAR; d.rectangle((x-1, y-1, x+w, y+h), p['fur']); r = [8.1, 6.9][j]; ox = EAROFF[j]
    fill('#0c0b0c', [(x+w/2+ox[0]+r*c, y+h/2+ox[1]+r*1.02*s) for c, s in [(cos(a*pi/8), sin(a*pi/8)) for a in range(16)]])
    x, y, w, h = G.CLAW; d.rectangle((x-1, y-1, x+w, y+h), '#f2cfa6'); d.rectangle((x-1, y-1, x+w, y+1), '#e6bf98')
    # fur, cream and keratin variation: 2 x 2 blocks plus a faint per-texel grain
    rng = random.Random(91); px = im.load()
    for a in range(0, 128, 2):
        for b in range(0, 128, 2):
            block = rng.choice((-4, -2, -1, 0, 0, 0, 1, 2, 4, 6)) if a < 108 or b > 66 else rng.randrange(-4, 5)
            for u in range(a, a+2):
                for v in range(b, b+2):
                    t = px[u, v]; ink = max(t) < 70; n = (block*(.35 if a >= 116 and b >= 98 else .8) if not ink else block*.2)
                    px[u, v] = tuple(max(0, min(255, round(q*(1+n/100)+(n*.35)))) for q in t)
    return im
EAROFF = [(-.4, 1.2), (-.4, 1.2)]
if __name__ == '__main__':
    out = Path(sys.argv[1]); [atlas(j, e).resize((768, 768), 0).save(out/f'{G.NAMES[j]}-{e}.png') for j in (0, 1) for e in ('Open', 'Closed', 'Angry')]
