"""Paints the head tiles of the atlas. Shapes are traced in the enlarged crops of likeness/landmarks.py and thrown onto the head through the fixed
camera of the art, so they land where the art has them. What the drawing hides or squeezes comes from the near side, mirrored.
Fur and cream are the drawing's own shading with ink, markings and hatching taken out. Plain Python with numpy, scipy, Pillow and OpenCV."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "likeness")]
import landmarks
from measure import ART, camera

TILES = {k: tuple(v) for k, v in json.loads((HERE / "textures/tiles.json").read_text()).items()}
F = 4  # samples across one texel
BLACK, INK, THROAT = (8, 9, 14), (14, 16, 40), (78, 18, 24)
TONE = dict(Older=dict(base=(24, 74, 246), dark=(12, 42, 170), deep=(6, 18, 84), light=(84, 126, 255)), Younger=dict(base=(48, 152, 252), dark=(22, 98, 200), deep=(8, 44, 112), light=(110, 194, 255)))

TRACE = dict(
    Older=dict(
        cream=[(1500, 868), (1100, 868), (1010, 865), (890, 882), (800, 850), (700, 825), (620, 850), (560, 900), (520, 970), (497, 1060), (505, 1140), (535, 1210), (590, 1270), (700, 1340), (830, 1390), (960, 1412), (1500, 1412)],
        lid=[(575, 560), (640, 552), (705, 543), (790, 555), (880, 590), (950, 650), (1000, 720), (1025, 800), (1020, 858), (890, 882), (740, 806), (600, 762), (625, 735), (598, 700), (620, 660), (592, 620), (618, 590)],
        opening=[(704, 735), (715, 690), (745, 645), (800, 617), (860, 640), (912, 683), (950, 740), (968, 800), (965, 850), (890, 866), (800, 830), (722, 795)],
        iris=(908, 775, 62, 90, 6), pupil=(948, 800, 46, 62, 8), shine=(922, 745, 34, 40, 0), iris_tones=((10, 50, 150), (30, 140, 236), (70, 205, 255)), far=dict(iris=(778, 772, 80, 94, 0), pupil=(738, 800, 46, 60, 0), shine=(776, 736, 30, 32, 0)),
        anchor=(1000, 872), angry=((700, 665), (970, 800)), half=((700, 735), (970, 790)), shut=[(700, 745), (760, 800), (850, 835), (965, 835)],
        mouth=[(695, 975), (735, 1025), (790, 1064), (885, 1112), (980, 1142), (1080, 1158), (1165, 1162), (1192, 1196), (1130, 1262), (1050, 1314), (960, 1332), (880, 1315), (800, 1250), (745, 1170), (715, 1080)],
        tongue=[(800, 1250), (835, 1190), (890, 1145), (960, 1158), (1020, 1210), (1046, 1290), (1040, 1318), (960, 1332), (880, 1315)], fang=[(783, 1066), (888, 1114), (775, 1234)],
        creases=[[(655, 985), (670, 955), (692, 945), (735, 938)], [(685, 945), (692, 965), (700, 985), (712, 1000)], [(1165, 1160), (1200, 1194), (1245, 1202), (1287, 1178)], [(1212, 1080), (1195, 1120), (1168, 1158)]],
        nose=[(1120, 960), (1150, 930), (1230, 922), (1300, 950), (1335, 1000), (1320, 1045), (1270, 1072), (1212, 1082), (1170, 1040), (1130, 990)], nose_shine=(1205, 950, 42, 14),
        white=[[(822, 305), (900, 330), (1000, 385), (1095, 480), (1075, 482), (1140, 575), (1165, 610), (1150, 614), (1175, 690), (1185, 775), (1140, 715), (1085, 635), (1082, 608), (1040, 565), (1052, 558), (975, 472), (995, 470), (930, 400)],
               [(1032, 330), (1110, 370), (1190, 430), (1255, 500), (1238, 508), (1285, 560), (1303, 640), (1290, 640), (1307, 700), (1303, 778), (1270, 700), (1240, 642), (1195, 580), (1212, 572), (1150, 486), (1168, 486), (1110, 410)]],
        sign=[(295, 965), (368, 975), (398, 850), (548, 868), (520, 915), (425, 900), (402, 1022), (292, 1005)], ring=(250, 980, 48, 21)),
    Younger=dict(
        cream=[(-200, 628), (420, 628), (500, 635), (580, 655), (660, 692), (740, 745), (800, 800), (845, 865), (868, 930), (862, 1000), (845, 1065), (800, 1130), (740, 1180), (670, 1213), (600, 1227), (-200, 1240)],
        lid=[(655, 690), (690, 620), (740, 560), (800, 522), (880, 510), (960, 530), (1010, 570), (1062, 635), (1038, 650), (1056, 690), (1036, 705), (1046, 745), (1020, 765), (1015, 806), (900, 798), (780, 766)],
        opening=[(880, 553), (930, 565), (965, 610), (982, 680), (965, 745), (925, 792), (860, 785), (780, 757), (712, 718), (715, 665), (745, 610), (800, 562)],
        iris=(802, 652, 84, 106, 18), pupil=(776, 640, 52, 64, 18), shine=(810, 603, 39, 39, 0), iris_tones=((8, 78, 40), (20, 156, 62), (88, 240, 112)), far=dict(iris=(832, 648, 84, 106, 18), pupil=(806, 636, 52, 64, 18), shine=(840, 599, 39, 39, 0)),
        anchor=(700, 760), angry=((985, 590), (710, 690)), half=((985, 665), (710, 670)), shut=[(985, 745), (945, 665), (870, 630), (790, 650), (712, 725)],
        mouth=[(637, 850), (570, 882), (500, 889), (420, 874), (360, 848), (312, 858), (338, 925), (385, 995), (420, 1062), (475, 1097), (540, 1076), (590, 1012), (620, 930)],
        tongue=[(412, 1040), (425, 980), (470, 940), (535, 925), (606, 935), (590, 1012), (540, 1076), (475, 1097), (425, 1066)], fang=[(535, 890), (604, 878), (570, 962)],
        creases=[[(620, 822), (648, 836), (660, 850), (667, 878)], [(280, 812), (290, 842), (322, 861), (362, 838)], [(362, 760), (362, 838)]],
        nose=[(307, 680), (330, 655), (390, 643), (450, 655), (488, 690), (470, 730), (420, 752), (362, 764), (330, 730)], nose_shine=(385, 660, 36, 12),
        white=[[(520, 540), (600, 490), (760, 397), (1000, 262), (1040, 60), (640, 60), (545, 320), (692, 283), (600, 388), (545, 470)]],
        sign=[(870, 872), (1042, 905), (1022, 1012), (1095, 1035), (1085, 1072), (970, 1050), (990, 942), (885, 925)], ring=(1137, 1060, 52, 23)))


def within(x, y, points):
    out = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        if ay != by:
            out ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return out


def near(x, y, points, closed=True):
    best, at, done = np.full(x.shape, 1e9), np.zeros(x.shape), 0
    pairs = list(zip(points, points[1:] + points[:1] if closed else points[1:]))
    total = sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in pairs)
    for (ax, ay), (bx, by) in pairs:
        long = np.hypot(bx - ax, by - ay)
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max(long ** 2, 1e-9), 0, 1)
        gap = np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))
        at = np.where(gap < best, (done + t * long) / total, at)
        best, done = np.minimum(best, gap), done + long
    return best, at


def oval(x, y, e, grow=1.):
    cx, cy, rx, ry, tilt = e
    a = np.radians(tilt)
    u, v = x - cx, y - cy
    u, v = u * np.cos(a) + v * np.sin(a), v * np.cos(a) - u * np.sin(a)
    return np.hypot(u / (rx * grow), v / (ry * grow))


def scaled(points, about, by):
    return [(about[0] + (x - about[0]) * by, about[1] + (y - about[1]) * by) for x, y in points]


def clean(body):
    """The crop of the art twice: only fur, only cream. Everything else is filled in from around, then softened."""
    (x0, y0), k = landmarks.CROP[body]
    art = np.asarray(Image.open(ART).convert("RGB"))
    span = (560, 490) if body == "Older" else (480, 380)
    crop = art[y0:y0 + span[1], x0:x0 + span[0]].astype(int)
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    fur = (b > 150) & (b - r > 75) & (b - g > (20 if body == "Younger" else 60))
    shape = Image.new("1", span)
    t = TRACE[body]
    pen = ImageDraw.Draw(shape)
    for p in (t["lid"], [(tx + dx, ty + dy) for tx, ty in t["sign"] for dx, dy in ((0, 0),)], *t["white"]):
        pen.polygon([(x / k, y / k) for x, y in p], fill=1)
    fur &= ~cv2.dilate(np.asarray(shape).astype(np.uint8), np.ones((7, 7))).astype(bool)
    cream = (r > 185) & (r - b > 8) & (r - b < 75) & (r - g < 40)
    cream &= ~cv2.dilate((~cream).astype(np.uint8) & (r < 120).astype(np.uint8), np.ones((5, 5))).astype(bool)
    out = []
    for keep, blur in ((fur, 5), (cream, 5)):
        keep = cv2.erode(keep.astype(np.uint8), np.ones((3, 3)))
        weight = keep.astype(np.float32)
        filled = crop.astype(np.float32) * weight[..., None]
        total, have = np.zeros_like(filled), np.zeros_like(weight)
        for s in (blur, blur * 3, blur * 9, blur * 27):  # the nearest kept colours first
            w = cv2.GaussianBlur(weight, (0, 0), s)
            c = cv2.GaussianBlur(filled, (0, 0), s)
            new = (1 - have) * np.clip(w * 4, 0, 1)
            total += c / np.maximum(w, 1e-6)[..., None] * new[..., None]
            have += new
        out.append(total / np.maximum(have, 1e-6)[..., None])
    return out


class Painter:
    def __init__(self, body, m, atlas):
        self.body, self.m, self.t, self.tone = body, m, TRACE[body], TONE[body]
        self.solid = np.asarray(atlas.convert("RGBA"))[..., 3]  # the ring of the collar is cut out by the texture
        self.atlas = np.asarray(atlas.convert("RGB")).astype(float)
        high, wide = self.atlas.shape[:2]
        self.paint = np.repeat(np.repeat(self.atlas, F, 0), F, 1)
        self.spot, self.part = np.full((high * F, wide * F, 3), np.nan), np.full((high * F, wide * F), "", object)
        best = np.full((high * F, wide * F), 1e9)
        for uv, co, part in zip(m["uv"], m["points"], m["part"]):
            p = uv * (wide * F, high * F)
            low, top = np.floor(p.min(0)).astype(int) - 3, np.ceil(p.max(0)).astype(int) + 4
            low, top = low.clip(0), np.minimum(top, (wide * F, high * F))
            x, y = np.meshgrid(np.arange(low[0], top[0]) + .5, np.arange(low[1], top[1]) + .5)
            (ax, ay), (bx, by), (cx, cy) = p
            area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(area) < 1e-6:
                continue
            v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
            w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
            long = max(np.linalg.norm(p[j] - p[j - 1]) for j in range(3))
            out = np.maximum.reduce([-v, -w, v + w - 1, np.zeros_like(v)]) * abs(area) / long  # samples outside the triangle
            rows, cols = np.nonzero((out < F * .8) & (out < best[low[1]:top[1], low[0]:top[0]]))
            r, c = rows + low[1], cols + low[0]
            best[r, c] = out[rows, cols]
            v, w = v[rows, cols][:, None], w[rows, cols][:, None]
            self.spot[r, c] = co[0] * (1 - v - w) + co[1] * v + co[2] * w
            self.part[r, c] = part
        self.have = np.isfinite(self.spot[..., 0])
        self.view = camera(body)
        (self.x0, self.y0), self.k = landmarks.CROP[body]
        self.near = -1 if body == "Older" else 1  # the side of the face the art shows
        safe = np.nan_to_num(self.spot)
        self.direct = self.project(safe)
        nearer = safe * (1, 1, 1)
        nearer[..., 0] = np.abs(nearer[..., 0]) * self.near
        self.fold = self.project(nearer)
        self.x, self.y, self.z = (self.spot[..., i] for i in range(3))

    def project(self, points):
        p = self.view.project(points)
        return (p[..., 0] - self.x0) * self.k, (p[..., 1] - self.y0) * self.k

    def of(self, *parts):
        return self.have & np.isin(self.part, parts)

    def lay(self, mask, colour, strength=1.):
        s = (strength[mask] if isinstance(strength, np.ndarray) else np.full(mask.sum(), strength))[:, None]
        self.paint[mask] = self.paint[mask] * (1 - s) + np.array(colour, float) * s

    def sample(self, mask, picture, seen):
        x, y = seen[0] / self.k, seen[1] / self.k
        high, wide = picture.shape[:2]
        c = picture[y.astype(int).clip(0, high - 1), x.astype(int).clip(0, wide - 1)]
        self.paint[mask] = c[mask]

    def done(self):
        high, wide = self.atlas.shape[:2]
        small = self.paint.reshape(high, F, wide, F, 3).mean((1, 3))
        hit = self.have.reshape(high, F, wide, F).any((1, 3))
        rgb = np.where(hit[..., None], small, self.atlas).round().clip(0, 255).astype(np.uint8)
        return Image.fromarray(np.dstack([rgb, self.solid]))


def eye(p, mask, seen, look=None, grow=1., frame=""):
    """look: iris, pupil and shine of a mirrored eye, placed so that it looks the same way as the other."""
    t, (x, y) = {**p.t, **(look or {})}, seen
    a = t["anchor"]
    lid, opening = scaled(t["lid"], a, grow), scaled(t["opening"], a, grow)
    place = lambda e: (a[0] + (e[0] - a[0]) * grow, a[1] + (e[1] - a[1]) * grow, e[2] * grow, e[3] * grow, e[4])
    p.lay(mask & within(x, y, lid), BLACK)
    hole = mask & within(x, y, opening)
    at = lambda q: (a[0] + (q[0] - a[0]) * grow, a[1] + (q[1] - a[1]) * grow)
    if frame == "Closed":
        shut = mask & within(x, y, scaled(opening, np.mean(opening, 0), 1.12))  # a lid of plain fur, shaded from above
        p.lay(shut, p.tone["base"])
        high, low = min(q[1] for q in opening), max(q[1] for q in opening)
        p.lay(shut, p.tone["light"], np.clip((y - high) / (low - high) * 1.2 - .45, 0, .6))
        line = [at(q) for q in t["shut"]]
        p.lay(mask & (near(x, y, line, False)[0] < 21 * grow), BLACK)
        return
    if frame:  # a lid comes down to a line. Above it the eye is black, with a tone of fur along its edge
        (x0, y0), (x1, y1) = (at(q) for q in t[frame.lower()])
        above = y < y0 + (x - x0) * (y1 - y0) / (x1 - x0)
        hole &= ~above
    p.lay(hole, (252, 251, 250))
    iris, (_, top, _, tall, _) = oval(x, y, place(t["iris"])), place(t["iris"])
    dark, mid, bright = t["iris_tones"]
    p.lay(hole & (iris < 1), mid)
    p.lay(hole & (iris < 1) & (y < top - tall * .25), dark)
    p.lay(hole & (iris < 1) & (y > top + tall * .35), bright)
    p.lay(hole & (iris < 1.06) & (iris > .90), BLACK)
    p.lay(hole & (oval(x, y, place(t["pupil"])) < 1) & (iris < 1), BLACK)
    p.lay(hole & (oval(x, y, place(t["shine"])) < 1), (255, 255, 255))


def head(body, m, atlas, eyes=1., mouth=1., mouth_paint=True):
    """eyes, mouth: how much larger than drawn. mouth_paint=False leaves the opening to the mesh, its inside is painted either way."""
    p = Painter(body, m, atlas)
    t, tone = p.t, p.tone
    fur, cream = clean(body)
    skin = p.of("Skull", "SkullEye", "SkullBack")
    p.sample(skin, fur, p.fold)
    rim = np.clip((p.y - (-.06 if body == "Older" else -.04)) / .22, 0, 1)
    p.lay(p.of("SkullBack"), tone["base"], .75)
    low, tall = (.96, .36) if body == "Older" else (.78, .27)
    p.lay(skin, tone["dark"], np.nan_to_num(np.clip(1 - (p.z - low) / tall, 0, 1)) * np.nan_to_num(rim) * .9)
    # Ink along the jaw and under the fur points, in teeth as in the drawing
    jaw = (abs(p.x) * 24 / (1 if body == "Older" else .76)) % 1
    reach = (.008 + .045 * abs(jaw - .5) * 2) * (1 if body == "Older" else .78)
    edge = np.interp(np.abs(np.nan_to_num(p.x)), *((0, .27, .43, .516), (.965, .995, 1.07, 1.174)) if body == "Older" else ((0, .175, .30, .374), (.785, .80, .848, .915)))
    p.lay(p.of("Skull", "SkullBack") & (p.z < edge + reach) & (p.y > (-.20 if body == "Older" else -.13)), tone["deep"])
    x, y = p.direct
    on = p.of("Skull") & (p.x * p.near > .1)
    ring = np.hypot(x - t["ring"][0], y - t["ring"][1])
    p.lay(on & ((near(x, y, t["sign"])[0] < 9) | (ring < t["ring"][2] + 9)), INK)
    p.lay(on & (within(x, y, t["sign"]) | (ring < t["ring"][2])), (255, 234, 24))
    p.lay(on & (ring < t["ring"][3] + 6), INK)
    p.lay(on & (ring < t["ring"][3] - 3), tone["base"])
    # Eyes. The far one is the near one mirrored, with its iris moved across. Each frame is painted on the first tile and copied to its own
    face, bare = p.of("Skull", "SkullEye"), p.paint.copy()
    strips = []
    for frame in ("Closed", "Half", "Angry", ""):
        p.paint = bare.copy()
        eye(p, face & (p.x * p.near > 0), p.fold, grow=eyes, frame=frame)
        eye(p, face & (p.x * p.near < 0), p.fold, look=None if frame == "Angry" else t["far"], grow=eyes, frame=frame)
        for shape in t["white"]:
            x, y = p.direct
            on = p.of("Skull", "SkullEye") & (p.z > (1.30 if body == "Older" else 1.06)) & (p.y < .1)
            p.lay(on & (near(x, y, shape)[0] < 9), tone["deep"])
            p.lay(on & within(x, y, shape), (252, 251, 248))
        for side in ("", "R"):
            x, y, w, h = (v * F for v in TILES["Eyes" + side])
            strips.append((TILES["Eyes" + frame + side], p.paint[y:y + h, x:x + w].copy()))
    for (x, y, w, h), tile in strips:
        p.paint[y * F:(y + h) * F, x * F:(x + w) * F] = tile
        p.have[y * F:(y + h) * F, x * F:(x + w) * F] |= x > 0
    snout(p, fur, cream, mouth, mouth_paint)
    nose(p)
    ears(p)
    tufts(p)
    paws(p)
    return p


def centre_of_mouth(t):
    """Where the mouth grows from, a little above its middle, so that it grows into the chin and the cheek rather than the nose."""
    low, high = min(q[1] for q in t["mouth"]), max(q[1] for q in t["mouth"])
    return np.mean(t["mouth"], 0)[0], low + .35 * (high - low)


def snout(p, fur, cream, mouth, mouth_paint):
    t, tone = p.t, p.tone
    on = p.of("Muzzle", "Mouth")
    p.sample(on, cream, p.fold)
    x, y = p.fold
    gap, _ = near(x, y, t["cream"])
    outside = ~within(x, y, t["cream"])
    teeth = 7 + 9 * np.abs((np.nan_to_num(np.arctan2(p.x, p.z - p.middle)) * 9 / np.pi * 2) % 1 - .5)
    p.sample(on & outside, fur, p.fold)
    p.lay(on & outside & (p.z < p.middle), tone["dark"], .8)
    p.lay(on & (p.z < p.middle) & (gap < np.where(outside, 9, teeth)), tone["deep"])
    p.lay(on & (p.z >= p.middle) & (gap < 6), tone["dark"])
    x, y = p.direct
    about = centre_of_mouth(t)
    big = lambda pts: scaled(pts, about, mouth)
    if mouth_paint:
        hole = on & within(x, y, big(t["mouth"]))
        p.lay(on & (near(x, y, big(t["mouth"]))[0] < 9), BLACK)
    else:
        hole = p.of("Mouth")
    p.lay(hole, THROAT)
    p.lay(hole & (near(x, y, big(t["tongue"]))[0] < 8), BLACK, .8)
    tongue = hole & within(x, y, big(t["tongue"]))
    p.lay(tongue, (226, 84, 90))
    c = np.mean(big(t["tongue"]), 0)
    p.lay(tongue, (252, 134, 134), np.clip(1.1 - np.hypot((x - c[0]) / 90, (y - c[1] + 10) / 60), 0, 1))
    for line in t["creases"]:
        gap, along = near(x, y, big(line), False)
        p.lay(on & (gap < 10 * np.clip(np.minimum(along, 1 - along) * 5 + .5, 0, 1)), BLACK)
    if mouth_paint and not p.of("Fang").any():
        f = big(t["fang"])
        p.lay(on & (near(x, y, f)[0] < 6), BLACK)
        p.lay(on & within(x, y, f), (255, 253, 248))


def nose(p):
    on = p.of("Nose")
    p.lay(on, BLACK)
    x, y = p.direct
    cx, cy, rx, ry = p.t["nose_shine"]
    d = np.hypot((x - cx) / rx, (y - cy) / ry)
    p.lay(on & (d < 1.1), (58, 60, 70))
    p.lay(on & (d < .6), (190, 192, 202))


def ears(p):
    for side in ("L", "R"):
        on = p.of("Ear." + side)
        p.lay(on, p.tone["base"])
        p.lay(on, p.tone["light"], np.nan_to_num(np.clip((p.z - p.ear[2]) / p.ear[3], 0, 1)) * .8)
        p.lay(on, p.tone["dark"], np.nan_to_num(np.clip((p.ear[2] - p.z) / p.ear[3], 0, 1)) * .9)
        p.lay(p.of("EarHole." + side), BLACK)
        p.lay(p.of("EarBack." + side), p.tone["base"])
        p.lay(p.of("EarBack." + side), p.tone["dark"], .25)


def tufts(p):
    for i in (0, 1):
        on = p.of(f"Tuft{i}")
        if p.body == "Younger" and i == 0:
            p.lay(on, (252, 251, 248))
            continue
        p.lay(on, p.tone["base"])
        t = np.nan_to_num((p.z - np.nanmin(p.z[on])) / max(np.ptp(p.z[on]), 1e-6))
        side = np.nan_to_num((p.x - p.tips[i]) / .10)
        p.lay(on, p.tone["light"], np.clip(-side * .9 - .1, 0, 1) * .8)
        p.lay(on, p.tone["deep"], np.clip(side + t * .8 - .35, 0, 1))


def paws(p):
    """The back of the paw as the art has it: one round shape, a light on each finger, and short creases that open towards the claws."""
    tx, ty, tw, th = (v * F for v in TILES["Hand"])
    v, u = np.mgrid[0:th, 0:tw]
    u, v = (u + .5) / tw, (v + .5) / th  # across the fingers, and from the wrist to the claws
    on = np.zeros_like(p.have)
    on[ty:ty + th, tx:tx + tw] = True
    p.have |= on

    def lay(mask, colour, strength=1.):
        full = np.zeros(p.have.shape)
        full[ty:ty + th, tx:tx + tw] = mask * strength
        p.lay(on, p.tone[colour], full)
    lay(np.ones_like(u), "base")
    lay(np.exp(-((u - .5) / .34) ** 2 - ((v - .42) / .20) ** 2), "light", .8)
    for finger in (1 / 6, 1 / 2, 5 / 6):
        lay(np.exp(-((u - finger) / .065) ** 2 - ((v - .78) / .10) ** 2), "light", .9)
    lay(np.clip((np.abs(u - .5) - .40) / .10, 0, 1) * np.clip(v * 3, 0, 1), "dark", .8)
    for gap in (1 / 3, 2 / 3):
        lay(np.abs(u - gap) < .006 + .050 * np.clip((v - .66) / .30, 0, 1) ** 1.3, "deep", (v > .66) * 1.)
    lay(v > .955 - .05 * np.abs(u * 15 % 1 - .5), "deep")


def prepare(body, spec, m):
    """What the painter must know of the shape."""
    Painter.ear = (*spec["ear"]["centre"], spec["ear"]["radius"])
    Painter.middle = spec["muzzle"]["apex"][2]
    Painter.tips = [(a[0][0] + b[0][0]) / 2 + .02 for a, b, _ in spec["hair"]]


def layout(body, spec, m, tiles=TILES):
    """Atlas places (0 to 1, from the top left) for every corner of the head."""
    points, parts = m["points"], m["part"]
    uv = np.zeros((len(parts), 3, 2))
    root = np.array(spec["root"], float)
    mid = np.array((0, root[:, 2].mean()))
    front, back = root[:, 1].min(), spec["rim"][0][1]

    def put(mask, x, z, tile, box=None):
        """x and z, each corner, into a tile. box: the place in the front view that fills it."""
        tx, ty, tw, th = tiles[tile]
        x0, x1, z0, z1 = box or (x[mask].min(), x[mask].max(), z[mask].min(), z[mask].max())
        uv[mask, :, 0] = (tx + .5 + (x[mask] - x0) / (x1 - x0) * (tw - 1)) / 256
        uv[mask, :, 1] = (ty + .5 + (z1 - z[mask]) / (z1 - z0) * (th - 1)) / 128
    x, y, z = (points[..., i] for i in range(3))
    grow = 1 + .30 * np.clip((y - front) / (back - front), 0, 1.2)  # the steep sides get a little more room than seen from the front
    sx, sz = (x - mid[0]) * grow, (z - mid[1]) * grow
    skull, panel = parts == "Skull", parts == "SkullEye"
    put(skull, sx, sz, "Face", (sx[skull | panel].min(), sx[skull | panel].max(), sz[skull | panel].min(), sz[skull | panel].max()))
    for side, tile in ((1, "Eyes"), (-1, "EyesR")):
        on = panel & (x.mean(1) * side > 0)
        put(on, x, z, tile)
    rear = parts == "SkullBack"
    put(rear, abs(x), z, "Skull")
    dome = np.isin(parts, ("Muzzle", "Mouth"))
    apex = np.array(spec["muzzle"]["apex"], float)
    flat = __import__("head").mirrored(spec["root"])[:, [0, 2]]
    share = __import__("head").share
    s = np.array([[min(share(a, b, flat, apex[[0, 2]]), 1) for a, b in zip(u, v)] for u, v in zip(x, z)])
    k = np.where(s > 1e-6, (.55 * s + .45 * np.arcsin(s) * 2 / np.pi) / np.maximum(s, 1e-6), 1)
    put(dome, apex[0] + (x - apex[0]) * k, apex[2] + (z - apex[2]) * k, "Muzzle")
    put(parts == "Nose", x, z, "Nose")
    for name, tile in (("Ear", "Ear"), ("EarHole", "Ear"), ("EarBack", "EarBack")):
        cx, _, cz = spec["ear"]["centre"]
        r = spec["ear"]["radius"]
        put(np.isin(parts, (name + ".L", name + ".R")), abs(x), z, tile, (cx - r, cx + r, cz - r, cz + r))
    put(parts == "Tuft0", x, z, "Tuft")
    put(parts == "Tuft1", x, z, "Cheek")
    tx, ty, tw, th = tiles["Toe"]
    on = parts == "Fang"
    top, low = (z[on].max(), z[on].min()) if on.any() else (1, 0)
    uv[on, :, 0] = (tx + .5 + np.tile((.2, .5, .6), (on.sum(), 1)) * (tw - 1)) / 256
    uv[on, :, 1] = (ty + .5 + (.25 + .7 * (top - z[on]) / (top - low)) * (th - 1)) / 128
    m["uv"] = uv
    m["material"] = np.array([body + "Eyes" if p == "SkullEye" else body for p in parts])
    near = np.where(np.isin(parts, ("Skull", "SkullEye", "SkullBack", "Ear.L", "Ear.R", "EarHole.L", "EarHole.R", "EarBack.L", "EarBack.R"))[:, None, None], 1, 0)
    side = -1 if body == "Older" else 1
    seen = points * 1
    seen[..., 0] = np.where(near[..., 0] == 1, np.abs(points[..., 0]) * side, points[..., 0])
    m["pins"] = camera(body).project(seen)[..., :2] / 1254  # where the art shows this corner: fur on the near side, the muzzle where it is
    return m
