"""Comparison sheets from finished renders. No retouching: crops are cut from the native canvas and enlarged with
nearest-neighbour sampling. Needs Pillow, numpy, OpenCV. python blender/proofs.py"""
import json, sys, cv2, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT/'blender/fit')]; import measure as M
v = ROOT/'validation'; c = v/'comparisons'; ref = next((ROOT/'references/ps1-concept').glob('*.png')); official = next((ROOT/'references/official-art').glob('*.png'))
V10 = next(p for p in (ROOT.parents[3]/d/'Cubbyte/10-rigged/Cubbyte/validation' for d in ('archive/models', 'current')) if p.is_dir()); new = c/'Concept.png'
font = lambda s: ImageFont.truetype('arial.ttf', s); INK = '#111929'
def sheet(path, files, w, n):
    out = Image.new('RGB', (n*w, ((len(files)+n-1)//n)*(w+46)), INK); d = ImageDraw.Draw(out)
    for i, (label, src) in enumerate(files):
        im = Image.open(src).convert('RGB'); im = im.resize((w, w), Image.Resampling.NEAREST if im.width < w else Image.Resampling.LANCZOS) if im.width != w else im
        x, y = i % n*w, i//n*(w+46); out.paste(im, (x, y+46)); d.text((x+16, y+11), label, font=font(19), fill='white')
    out.save(v/path)
def row(path, box, cols, k, extra=()):
    """one line of equal native-pixel crops, enlarged k times"""
    x0, y0, x1, y1 = box; w, h = (x1-x0)*k, (y1-y0)*k; n = len(cols); out = Image.new('RGB', (n*w+(n-1)*8, h+46), INK); d = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(cols): out.paste(im.crop(box).resize((w, h), Image.Resampling.NEAREST), (i*(w+8), 46)); d.text((i*(w+8)+12, 11), label, font=font(20), fill='white')
    out.save(c/path)
def stack(path, parts):
    ims = [Image.open(c/p) for p in parts]; out = Image.new('RGB', (max(i.width for i in ims), sum(i.height for i in ims)), INK); y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height
    out.save(c/path); [(c/p).unlink() for p in parts]
rgb = lambda p: Image.open(p).convert('RGB'); I = {'Version 10': rgb(V10/'comparisons/Concept.png'), 'PS1 concept': rgb(ref), 'Revised model': rgb(new)}
main = list(I.items())
cls = {k: M.classes(cv2.cvtColor(np.array(i), cv2.COLOR_RGB2BGR)) for k, i in I.items()}
def diff(k, key='shape'):
    a, b = cls['PS1 concept'][key] > 0, cls[k][key] > 0; o = np.full((1254, 1254, 3), (24, 30, 44), np.uint8); o[a & b] = (98, 104, 114); o[a & ~b] = (240, 70, 60); o[~a & b] = (50, 170, 245); return Image.fromarray(o)
def edges(im, im2=None):
    """facet and marking edges, from local luminance and hue steps"""
    a = cv2.bilateralFilter(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR), 9, 28, 9); e = np.max([cv2.Canny(a[..., i], 12, 34) for i in range(3)], 0); return e
wire = rgb(c/'pass/Wire.png'); clay = rgb(c/'pass/Clay.png'); oldclay = rgb(c/'pass/v10-matched-clay.png'); matched = rgb(c/'pass/v10-matched.png')
g = np.array(wire).min(2); hat = cv2.morphologyEx(cv2.GaussianBlur(g, (0, 0), .6), cv2.MORPH_BLACKHAT, np.ones((7, 7))); line = (hat > 26) & (cls['Revised model']['shape'] > 0)   # thin dark lines, not shaded areas
over = np.array(I['PS1 concept']).copy(); over[line] = (over[line]*.25+np.array([255, 225, 60])*.75).astype(np.uint8); over = Image.fromarray(over)
lift = lambda im: Image.fromarray(cv2.cvtColor(cv2.merge([cv2.createCLAHE(3, (6, 6)).apply(q) if i == 0 else q for i, q in enumerate(cv2.split(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2LAB)))]), cv2.COLOR_LAB2RGB))
for b in M.WIN:
    W = M.WIN[b]; pad = lambda w, p=8: (max(0, w[0]-p), max(0, w[1]-p), min(1254, w[2]+p), min(1254, w[3]+p))
    row(f'{b}-1-Full.png', pad(W['body']), main, 1)
    row('a.png', pad(W['head']), [('Version 10: missing red, extra blue', diff('Version 10')), ('PS1 concept', I['PS1 concept']), ('Revised: missing red, extra blue', diff('Revised model'))], 2); (c/'a.png').replace(c/f'{b}-2-Head-silhouette.png')
    row('a.png', pad(W['head']), [('Version 10, local contrast raised', lift(I['Version 10'])), ('PS1 concept, local contrast raised', lift(I['PS1 concept'])), ('Revised, local contrast raised', lift(I['Revised model']))], 2)
    row('b.png', pad(W['head']), [('Version 10 clay, same head pose', oldclay), ('Revised edges over the concept', over), ('Revised clay', clay)], 2); stack(f'{b}-3-Facial-polygons.png', ['a.png', 'b.png'])
    row(f'{b}-4-Muzzle-nose.png', pad(W['muzzle']), main, 3)
    row(f'{b}-5-Eyes.png', pad(W['eyes']), main, 3)
    # version 10 holds its limbs elsewhere on the canvas, so its solved-pose render joins the row
    limb = [main[0], ('Version 10, concept pose', matched), main[1], main[2]]
    for n, key, name in ((6, 'hands', 'Hands-claws'), (7, 'feet', 'Feet-claws')):
        for i, w in enumerate(W[key]): row('ab'[i]+'.png', pad(w, 14), limb, 2)
        stack(f'{b}-{n}-{name}.png', ['a.png', 'b.png'])
sheet('comparisons/Lead.png', [('Version 10', V10/'comparisons/Concept.png'), ('PS1 concept', ref), ('Revised model', new)], 1254, 3)
sheet('comparisons/Triptych.png', [('Official illustration v2', official), ('PS1 concept v2', ref), ('Revised model', new)], 1254, 3)
sheet('comparisons/Direct.png', [('PS1 concept v2', ref), ('Revised model', new)], 1254, 2)
Image.blend(I['PS1 concept'], I['Revised model'], .5).save(c/'Overlay.png'); diff('Version 10').save(c/'Difference-v10.png'); diff('Revised model').save(c/'Difference-revised.png'); over.save(c/'Edges-over-concept.png')
f = [I['PS1 concept'].resize((760, 760), 1), I['Revised model'].resize((760, 760), 1)]; [ImageDraw.Draw(i).text((14, 12), t, font=font(20), fill='white') for i, t in zip(f, ('PS1 concept', 'Revised model'))]
f[0].save(c/'Blink.gif', save_all=True, append_images=f[1:], duration=600, loop=0)
sheet('Atlases.png', [(n, ROOT/'blender/textures'/(n+'.png')) for n in ('Older', 'Younger')], 768, 2)
for folder, out, n in (('articulation', 'Poses', 5), ('a-pose', 'Views', 3)): sheet(out+'.png', [(q.stem, q) for q in sorted((v/folder).glob('*.png'))], 400, n)
for b in M.WIN: sheet(f'Closeups-{b}.png', [(q.stem.split('-')[1], q) for q in sorted((v/'close').glob(b+'-*.png'))], 400, 5)
P = v/'prototypes'
if P.exists():
    names = [('v10-refined', 'A  Version 10 parts, solved pose'), ('recess', 'B  Modelled mouth cavity'), ('ledge', 'C  Raised knuckle ledge'), ('flat', 'D  Flat facets everywhere'), ('smooth', 'E  One smooth group'), ('split', 'F  Muzzle split at the bridge'), ('selected', 'Selected')]
    for tag, box, k in (('Head', (300, 270, 600, 570), 2), ('Paw', (68, 485, 262, 700), 3), ('Head-Younger', (745, 465, 1015, 695), 2), ('Feet', (355, 895, 600, 1080), 3)):
        row(f'Prototype-{tag}.png', box, [('PS1 concept', I['PS1 concept'])]+[(t.split('  ')[0], rgb(P/(n+'.png'))) for n, t in names], k)
