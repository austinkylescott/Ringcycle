"""Paint one 128 x 128 atlas per body from the outlines in markings.py. Needs only numpy.

Each texel knows its point on the surface. That point is carried through the solved pose into the concept camera and tested
against the outlines, so every marking lies where the concept shows it while the atlas stays original flat colour.
Hidden faces get the mirrored outline or a rule written here."""
import struct, zlib
from pathlib import Path
import numpy as np
import geometry as G, markings as K

SIZE = 128
COLOUR = dict(red=(194, 32, 40), cream=(228, 198, 154), white=(246, 240, 236), ink=(42, 36, 37), trim=(92, 84, 88), steel=(200, 189, 177), green=(112, 194, 50), shade=(62, 128, 34), claw=(240, 219, 172),
              gum=(112, 26, 34), tongue=(244, 78, 90), tooth=(240, 236, 230), gloss=(62, 56, 62), lid=(150, 24, 31), pad=(120, 21, 28))
# chart -> texels per unit of body height
DENSITY = dict(forehead=92, faceL=60, faceR=60, eyeL=104, eyeR=104, cheekL=100, cheekR=100, snout=80, bridge=90, earL=52, earR=52, nose=48, chest=60, belt=100, cuffL=60, cuffR=60, glyph=64)
CELLS = ["pad", "claw", "gum", "tongue", "tooth", "ink"]           # flat 6 x 6 patches
FUR = 26                                                    # shared fur tile, texels


def inside(points, outline):
    x, y = points[..., 0], points[..., 1]
    if outline[0] == "ellipse":
        _, cx, cy, rx, ry = outline                         # a little square, like a ring drawn in few texels
        return np.abs((x - cx) / rx) ** 2.4 + np.abs((y - cy) / ry) ** 2.4 <= 1
    hit = np.zeros(x.shape, bool); p = np.array(outline, float)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, 1, 0)):
        if ay != by:
            hit ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return hit


def stamp(names, points, entries):
    """names: array of colour names per sample. Later entries win."""
    for e in entries:
        if e[0] == "rings":
            _, a, b, middle = e
            arc = lambda r, t=0: inside(points, ("ellipse", *r[0][1][1:3], r[0][1][3] + t, r[0][1][4] + t)) & ~inside(points, ("ellipse", *r[1][1][1:3], r[1][1][3] - t, r[1][1][4] - t))
            names[arc(a) | arc(b)] = "steel"
            top = points[..., 1] < middle                   # the ring that passes under stops short on both sides of the crossing
            names[top & arc(a) & ~arc(b) & arc(b, 6) & (points[..., 0] < b[0][1][1])] = "ink"
            names[~top & arc(b) & ~arc(a) & arc(a, 6) & (points[..., 0] > a[0][1][1])] = "ink"
        else:
            names[inside(points, e[1])] = e[0]


def chart_of(b, i):
    c, seg = b.chart[i], b.seg[b.f[i][0]]
    if c in ("cuff", "trim") and b.tag[i] == "cuff":
        return "cuff" + seg[-1] if c == "cuff" else "ink"
    if c == "trim":
        return "ink"
    return c


def layout(b):
    """Flatten each chart: strips are unrolled, the rest are seen along their mean normal."""
    charts = {}
    for i in range(len(b.f)):
        charts.setdefault(chart_of(b, i), []).append(i)
    flat = {}
    for name, faces in charts.items():
        if name in DENSITY:
            P = {v: np.array(b.v[v]) for i in faces for v in b.f[i]}; d = DENSITY[name] / b.k ** .5
            if name.startswith(("belt", "cuff")):
                x, out = 0, {}
                order = sorted(faces)
                if name == "belt":                          # front plate in the middle, its neighbours beside it
                    order = order[4:] + order[:4]
                for i in order:
                    f = b.f[i]; half = len({b.seg[v] for v in f})
                    low = sorted(range(4), key=lambda n: P[f[n]][2])[:2]; up = [n for n in range(4) if n not in low]
                    centre = np.mean([P[v] for v in P], 0); a, c = low
                    if np.cross(P[f[a]] - centre, P[f[c]] - centre)[2] < 0:
                        a, c = c, a
                    # pair each lower corner with the upper one beside it
                    n = f.index(f[a]); ua = next(u for u in up if (u - a) % 4 in (1, 3) and u != c); uc = next(u for u in up if u != ua)
                    w = (np.linalg.norm(P[f[c]] - P[f[a]]) + np.linalg.norm(P[f[uc]] - P[f[ua]])) / 2 * d; h = max(np.linalg.norm(P[f[ua]] - P[f[a]]), np.linalg.norm(P[f[uc]] - P[f[c]])) * d
                    if name == "belt":                      # the buckle needs three texels per ring, the back only studs
                        w *= 1 if P[f[a]][1] + P[f[c]][1] < -.2 * b.k else .5
                    uv = [None] * 4; uv[a], uv[c], uv[ua], uv[uc] = (x, h), (x + w, h), (x, 0), (x + w, 0); out[i] = np.array(uv); x += w
                top = max(u[:, 1].max() for u in out.values())
                flat[name] = {i: u * [1, top / max(u[:, 1].max(), 1e-6)] for i, u in out.items()}
            else:
                n = sum(np.cross(P[b.f[i][1]] - P[b.f[i][0]], P[b.f[i][2]] - P[b.f[i][0]]) for i in faces); n = n / np.linalg.norm(n)
                seg = b.seg[b.f[faces[0]][0]]; right = b.pose[seg][0].T @ G.VIEW[0]     # texel rows follow the concept's own screen rows
                if name[:-1] in ("face", "eye", "cheek"):
                    look = b.pose[seg][0].T @ -G.VIEW[2]; flip = [-1, 1, 1] if name[-1] != G.NEAR[b.j] else [1, 1, 1]
                    right = right * flip; n = n + look * flip; n /= np.linalg.norm(n)
                if name in ("forehead", "snout"):           # steep to the concept camera: lay the chart square to it, so texels read as squares there
                    n = b.pose[seg][0].T @ -G.VIEW[2]
                elif name in ("bridge", "chest", "glyph"):  # half way, so the sides that camera never sees keep usable texels
                    n = n + b.pose[seg][0].T @ -G.VIEW[2]; n /= np.linalg.norm(n)
                if name[:-1] == "eye":                      # rows and columns lie between level from the front and level in the concept, nearer the concept
                    n = sum(np.cross(P[b.f[i][1]] - P[b.f[i][0]], P[b.f[i][2]] - P[b.f[i][0]]) for i in faces); n /= np.linalg.norm(n)
                    V = b.pose[seg][0].T @ G.VIEW.T * (np.array([[-1], [1], [1]]) if name[-1] != G.NEAR[b.j] else 1); side = np.sign(V[0, 0])
                    on = lambda a, ray: (a - ray * (a @ n) / (ray @ n)) / np.linalg.norm(a - ray * (a @ n) / (ray @ n))      # slide along the sight line onto the plate
                    front = np.array([0, 1., 0]); across = on(np.array([1., 0, 0]), front) + 2 * on(V[:, 0] * side, V[:, 2]); climb = on(np.array([0, 0, 1.]), front) + 2 * on(-V[:, 1], V[:, 2])
                    M = np.linalg.pinv(np.stack([across / np.linalg.norm(across), climb / np.linalg.norm(climb)], 1))
                    flat[name] = {i: np.array([M @ P[v] * [d, -d] for v in b.f[i]]) for i in faces}; continue
                right = right - n * (right @ n); right /= np.linalg.norm(right); up = np.cross(n, right)
                flat[name] = {i: np.array([[P[v] @ right * d, -P[v] @ up * d] for v in b.f[i]]) for i in faces}
    return charts, flat


def pack(sizes):
    """Shelf packing. sizes: name -> (w, h). Returns name -> corner, or None if it does not fit."""
    at, x, y, shelf = {}, 0, 0, 0
    for name, (w, h) in sorted(sizes.items(), key=lambda s: -s[1][1]):
        if x + w > SIZE:
            x, y, shelf = 0, y + shelf, 0
        if y + h > SIZE or w > SIZE:
            return None
        at[name] = (x, y); x += w; shelf = max(shelf, h)
    return at


def surface(b, uv, faces, grid):
    """For each sample in the atlas: face and local point, taking the nearest face for samples just outside."""
    best = np.full(grid.shape[:-1], -1e9); face = np.full(grid.shape[:-1], -1); point = np.zeros(grid.shape[:-1] + (3,))
    for i in faces:
        f = b.f[i]
        for t in ((0, k, k + 1) for k in range(1, len(f) - 1)):
            q = np.array([uv[i][n] for n in t]); P = np.array([b.v[f[n]] for n in t]); a, c = q[1] - q[0], q[2] - q[0]; det = a[0] * c[1] - a[1] * c[0]
            if abs(det) < 1e-6:
                continue
            d = grid - q[0]; u = (d[..., 0] * c[1] - d[..., 1] * c[0]) / det; v = (a[0] * d[..., 1] - a[1] * d[..., 0]) / det
            score = np.minimum(np.minimum(u, v), 1 - u - v) * abs(det) ** .5; hit = score > best
            best[hit], face[hit] = score[hit], i; point[hit] = (P[0] + u[..., None] * (P[1] - P[0]) + v[..., None] * (P[2] - P[0]))[hit]
    return face, point


def png(path, rgb):
    h, w, _ = rgb.shape; raw = b"".join(b"\0" + rgb[y].tobytes() for y in range(h))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def rules(b, chart, face, local, names, expression):
    """Colour names for samples of one chart."""
    seg = b.seg[b.f[face.flat[0]][0]]; r, o = b.pose[seg]
    pixels = lambda p: G.project(p @ r.T + o)

    def spread(px):
        """Plates the concept sees edge on would smear a marking when seen from the front. There, go halfway to the flat chart."""
        turnaway = np.zeros(face.shape)
        for i in np.unique(face):
            P = np.array([b.v[v] for v in b.f[i]]) @ r.T + o; n = np.cross(P[1] - P[0], P[2] - P[0]); ray = G.EYE - P.mean(0)
            turnaway[face == i] = np.clip(1.6 - 2.4 * n @ ray / np.linalg.norm(n) / np.linalg.norm(ray), 0, .6)
        h, w = face.shape; y, x = np.mgrid[:h, :w]; M = np.stack([x.ravel(), y.ravel(), np.ones(h * w)], 1); good = (turnaway == 0).ravel()
        if good.sum() < 50:
            return px
        fit = np.linalg.lstsq(M[good], px.reshape(-1, 2)[good], rcond=None)[0]
        return px + turnaway[..., None] * ((M @ fit).reshape(h, w, 2) - px)
    j, k = b.j, b.k
    if chart[:-1] in ("face", "eye", "cheek") or chart in ("bridge", "snout"):
        near = G.NEAR[j]; sign = 1 if near == "L" else -1
        here = local * [1, 1, 1]; far = local[..., 0] * sign < 0
        seen = local.copy(); seen[..., 0] = np.abs(local[..., 0]) * sign
        px = pixels(seen); entries = K.FACE_SEEN[j]
        stamp(names, px, entries); one = names.copy(); stamp(one, px, K.FACE_ONE_SIDE[j]); stamp_far = names.copy(); stamp(stamp_far, px, K.FACE_FAR[j]); names[far] = stamp_far[far]; names[~far] = one[~far]
    elif chart == "forehead":
        stamp(names, pixels(local), K.FOREHEAD[j])
    elif chart in ("earL", "earR"):
        stamp(names, pixels(local), K.EARS[j][chart])
    elif chart == "chest":
        stamp(names, spread(pixels(local)), K.CHEST[j])
    elif chart == "glyph":
        middle, wider = np.array([575., 535.]), (1.28, 1.)[j]     # the older's grows with the ball-shaped deltoid, as in the illustration
        stamp(names, middle + (pixels(local) - middle) / wider, K.GLYPH[j])
    elif chart == "nose":
        names[:] = "ink"
    elif chart.startswith(("belt", "cuff")):
        names[:] = "ink"; belt = chart == "belt"
        entries = K.BELT[j] if belt else K.CUFF[j][chart[-1]]; px = spread(pixels(local)) if belt else pixels(local)
        for i in np.unique(face):
            mine = face == i; P = np.array([b.v[v] for v in b.f[i]]); world = P @ r.T + o
            n = np.cross(world[1] - world[0], world[2] - world[0]); seen = n @ (G.EYE - world.mean(0)) > .12 * np.linalg.norm(n) * np.linalg.norm(G.EYE - world.mean(0))
            if seen:
                part = names[mine]; stamp(part, px[mine], entries); names[mine] = part
            else:                                           # unseen side: one stud in the middle of the plate
                names[mine & (np.linalg.norm(local - P.mean(0), axis=-1) < .027 * k)] = "steel"


def eye(names, local, b, side, expression):
    """Set the eye's texel grid into the mask. names and local hold 4 x 4 samples per texel."""
    j = b.j; art = K.EYES[j][expression]; h, w = names.shape[0] // 4, names.shape[1] // 4; sign = 1 if side == "L" else -1
    x, z = np.array(K.EYE_AT[j]) * b.k; middle = local[1::4, 1::4]
    row, col = np.unravel_index(np.argmin((middle[..., 0] * sign - x) ** 2 + (middle[..., 2] - z) ** 2), (h, w))
    for r, line in enumerate(art):
        for c, mark in enumerate(line):
            y, q = row + r - len(art) // 2, col + sign * (c - len(line) // 2)
            if mark != "." and 0 <= y < h and 0 <= q < w:
                names[y * 4:y * 4 + 4, q * 4:q * 4 + 4] = dict(k="ink", d="shade", g="green", w="white", r="lid")[mark]


def write(b, folder):
    charts, flat = layout(b); folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    scale = 1.
    while True:
        boxes = {n: (np.floor(np.min([u.min(0) for u in f.values()], 0) * scale), np.ceil(np.max([u.max(0) for u in f.values()], 0) * scale)) for n, f in flat.items()}
        sizes = {n: tuple((hi - lo + 2).astype(int)) for n, (lo, hi) in boxes.items()} | {c: (6, 6) for c in CELLS} | {"fur": (FUR, FUR)}
        at = pack(sizes)
        if at:
            break
        scale *= .98
    b.uv = [None] * len(b.f)
    for n, faces in flat.items():
        for i, u in faces.items():
            b.uv[i] = u * scale - boxes[n][0] + 1 + at[n]
    density = 52
    for n, faces in charts.items():
        if n in CELLS:
            for i in faces:
                m = len(b.f[i]); b.uv[i] = np.array([[at[n][0] + 3 + 1.8 * np.cos(2 * np.pi * q / m), at[n][1] + 3 + 1.8 * np.sin(2 * np.pi * q / m)] for q in range(m)])
        elif n == "fur":
            for i in faces:
                P = np.array([b.v[v] for v in b.f[i]]); nn = np.cross(P[1] - P[0], P[2] - P[0]); nn /= max(np.linalg.norm(nn), 1e-9)
                up = np.array([0, 0, 1.]) if abs(nn[2]) < .85 else np.array([0, 1., 0]); right = np.cross(up, nn); right /= np.linalg.norm(right); up = np.cross(nn, right)
                u = np.stack([P @ right, -P @ up], 1) * density; u -= u.min(0); span = max(u.max(), 1e-6); u *= min(1, (FUR - 2) / span); b.uv[i] = u + at["fur"] + 1
    step = (np.arange(4) + .5) / 4
    out = {}; noise = np.random.RandomState(7 + b.j).uniform(-1, 1, (SIZE, SIZE))
    for expression in ("Base", "Blink", "Angry", "Hurt"):
        image = np.full((SIZE, SIZE, 3), COLOUR["red"], float)
        for n, (w, h) in sizes.items():
            x0, y0 = at[n]
            if n in CELLS:
                image[y0:y0 + h, x0:x0 + w] = COLOUR[n]; continue
            if n == "fur":
                continue
            gx, gy = np.meshgrid((np.arange(w)[:, None] + step).ravel(), (np.arange(h)[:, None] + step).ravel()); grid = np.stack([gx + x0, gy + y0], -1)
            face, local = surface(b, b.uv, list(flat[n]), grid); names = np.full(face.shape, "red", dtype="<U8")
            rules(b, n, face, local, names, expression)
            if n == "belt" or n.startswith("cuff"):         # worn light edge, one texel, at the top like the concept
                row = (gy < 2) & (names == "ink"); names[row] = "trim"
            if n == "nose":
                up = np.array([np.cross(*(np.array(b.v[b.f[i][q]]) - b.v[b.f[i][0]] for q in (1, 2)))[2] > .5 * np.linalg.norm(np.cross(*(np.array(b.v[b.f[i][q]]) - b.v[b.f[i][0]] for q in (1, 2)))) for i in range(len(b.f))]); names[up[face]] = "gloss"
            if n[:-1] in ("eye", "cheek"):                  # an eye is a few texels across: averaged ones turn its pupil grey
                names = names[1::4, 1::4].repeat(4, 0).repeat(4, 1)
            if n[:-1] == "eye":
                eye(names, local, b, n[-1], expression)
            blocks = names.reshape(h, 4, w, 4).transpose(0, 2, 1, 3).reshape(h, w, 16)
            for y in range(h):
                for x in range(w):
                    image[y0 + y, x0 + x] = np.mean([COLOUR[str(c)] for c in blocks[y, x]], 0)    # edge texels take the tone between, like the concept
        image = np.clip(image * (1 + .05 * noise[..., None]), 0, 255).round().astype(np.uint8)
        name = b.name + ("" if expression == "Base" else expression) + ".png"; png(folder / name, image); out[expression] = str(folder / name)
    print(b.name, "atlas scale", round(scale, 2), "texels per unit on the eyes", round(DENSITY["eyeL"] * scale))
    return out


if __name__ == "__main__":
    for j in (0, 1):
        write(G.build(j), Path(__file__).parent / "textures")
