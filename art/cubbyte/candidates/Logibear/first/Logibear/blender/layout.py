"""Where every colour and marking lies, as functions of a place on the resting body. Metres, x to its left, z up.

The front and the back share one plan, seen straight through the body. So the band and the borders meet on the flanks
and cross the seams of the pattern without a step. Lines, gems and eyes exist only in front.
"""
import numpy as np

# Each paint is a ramp: highlight, lit, half shade, shade. The baked shade darkens it further.
RAMPS = dict(
    pale=("#f8ecf3", "#ecdeea", "#d8c6dc", "#b8a4c4"),
    dark=("#6e4fa2", "#54407a", "#423163", "#32254c"),
    gold=("#ffd348", "#fbb12a", "#e58e1a", "#b7640f"),
    edge=("#9a5a12", "#8a4f0c", "#7a4408", "#6a3a06"),
    line=("#8a4c0e", "#7a4408", "#6b3a06", "#5c3105"),
    nose=("#a5502a", "#8a4020", "#6e3118", "#542411"),
    mouth=("#6a3216",) * 4,
    rim=("#1a1220",) * 4,
    eye=("#ffe92e", "#fcdc14", "#f3bd0a", "#e8a008"),
    glow=("#fffbc0",) * 4,
    ring=("#ffdc5c", "#f4a51e", "#c06c10", "#7e420a"),
    lip=("#ffe066", "#ffd048", "#f6b02c", "#d8861c"),
    drop=("#ffc83e", "#fbae26", "#e08a1a", "#b0600f"),
    tip=("#c87a18", "#b86a12", "#9c560e", "#7c420a"),
    glint=("#ffdf72",) * 4,
    stub=("#4a3a6c", "#3a2c58", "#2c2145", "#221936"),
    sole=("#5a3010",) * 4,
    red=("#dc4a24",) * 4,
    maze=("#7a1c0e",) * 4,
    amber=("#ffb238", "#f89a22", "#e87416", "#c4500e"),
    lavender=("#b09af0", "#9d80e6", "#8462d2", "#6a48b8"),
    shine=("#fff6e6",) * 4,
    lampA=("#ffd24a",) * 4,
    lampL=("#dccfff",) * 4,
    hole=("#7a4a16", "#613809", "#4a2806", "#351c04"),
)


def spline(points, n=20):
    """Smooth curve through (x, z, width)."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
           for a, b, c, d in zip(p, p[1:], p[2:], p[3:])]
    return np.vstack(out + [p[-2:-1]])


BAND = spline([(-.03, 1.75, .07), (-.02, 1.67, .07), (.085, 1.57, .075), (.085, 1.48, .07), (.0, 1.40, .065), (-.01, 1.30, .07),
               (.05, 1.19, .07), (.185, 1.09, .075), (.17, .96, .08), (.0, .86, .09), (-.17, .75, .12), (-.245, .62, .10),
               (-.17, .47, .08), (-.02, .35, .075), (.10, .25, .07), (.15, .17, .07), (.16, .05, .07)])
FLANK = spline([(-.17, .78, .10), (-.32, .67, .09), (-.47, .60, .08), (-.70, .55, .08)])
HIP = spline([(-.1, .41, 0), (.08, .415, 0), (.26, .47, 0), (.44, .55, 0), (.75, .66, 0)])
_split = np.argmin(np.abs(BAND[:, :2] - (-.17, .76)).sum(1))
DARK_ABOVE = np.vstack([[(-1, 2), (-.03, 2)], BAND[:_split, :2], FLANK[:, :2], [(-1, .55)]])
DARK_BELOW = np.vstack([HIP[:, :2], [(1, .6), (1, 0), (.16, 0)], BAND[BAND[:, 1] < .41][::-1, :2]])

LINES = [  # circuit lines and the small rings on them
    [(-.341, 1.375), (-.275, 1.375), (-.305, 1.29), (-.245, 1.29), (-.262, 1.17), (-.11, 1.17), (-.10, 1.125), (.01, 1.125), (.045, 1.075), (.045, .90)],
    [(.341, 1.375), (.275, 1.375), (.262, 1.30), (.315, 1.30), (.282, 1.19)],
    [(-.02, .73), (.13, .79), (.13, .875), (.265, .875), (.265, .785), (.38, .74), (.58, .68)],
    [(-.25, .66), (-.31, .52), (-.29, .455), (-.335, .44), (-.335, .17)],
    [(.47, .42), (.34, .42), (.34, .375), (.265, .375), (.265, .17)],
]
RINGS = [(.045, 1.035, .040, "dark"), (-.03, .725, .045, "pale"), (-.335, .41, .045, "pale")]
MOOD = [""]  # "", Blink, Angry or Hurt. A list, so that paint.py can switch it
SHUT = [(.066, 1.434), (.120, 1.419), (.200, 1.421), (.272, 1.441)]  # Blink
WINCE = [(.262, 1.482), (.092, 1.436), (.262, 1.396)]  # Hurt
GLARE = [(.070, 1.408), (.115, 1.430), (.205, 1.472), (.270, 1.492), (.222, 1.430), (.140, 1.400)]  # Angry
EYE = [(.070, 1.418), (.115, 1.452), (.200, 1.460), (.268, 1.447), (.205, 1.418), (.120, 1.405)]


def inside(poly, p):
    poly, hit = np.asarray(poly, float), np.zeros(len(p), bool)
    x, z = p[:, 0], p[:, 1]
    for (ax, az), (bx, bz) in zip(poly, np.roll(poly, -1, 0)):
        if az != bz:
            hit ^= ((az > z) != (bz > z)) & (x < (bx - ax) * (z - az) / (bz - az) + ax)
    return hit


def beyond(path, p):
    """Distance outside a stroke. The third number of each point is the stroke's width there."""
    path, best = np.asarray(path, float), np.full(len(p), 9.)
    for a, b in zip(path, path[1:]):
        way = b[:2] - a[:2]
        t = np.clip(((p - a[:2]) @ way) / max(way @ way, 1e-12), 0, 1)
        best = np.minimum(best, np.hypot(*(p - a[:2] - t[:, None] * way).T) - (a[2] + (b[2] - a[2]) * t) / 2)
    return best


def outline(path, width, longer=0):
    """The outline of a stroke with sharp corners and square ends, as circuit lines have."""
    path = np.asarray(path, float)
    way = np.diff(path, axis=0)
    way /= np.hypot(*way.T)[:, None]
    path[0] -= way[0] * longer
    path[-1] += way[-1] * longer
    side = np.column_stack([-way[:, 1], way[:, 0]])
    before, after = np.vstack([side[:1], side]), np.vstack([side, side[-1:]])
    corner = (before + after) / np.maximum(1 + (before * after).sum(1), .35)[:, None] * width / 2
    return np.vstack([path + corner, (path - corner)[::-1]])


def put(out, where, paint):
    out[where] = paint


def stroke(out, path, p, width=None, edge=.006, paint="gold"):
    path, width = [q[:2] for q in path], width or path[0][2]
    put(out, inside(outline(path, width + 2 * edge, edge), p), "edge")
    put(out, inside(outline(path, width), p), paint)


def body(p, front, under, head=False):
    """Paint names for places (x, z). Under the hips the lines run straight to the legs, or they would smear."""
    out = np.full(len(p), "pale", "U8")
    put(out, inside(DARK_ABOVE, p) | inside(DARK_BELOW, p), "dark")
    if front.any():
        q, part = np.where(under[:, None], p * (1, 0) + (0, .30), p)[front], out[front]
        for path in LINES:
            stroke(part, path, q, .026)
        for x, z, r, fill in RINGS:
            far = np.hypot(q[:, 0] - x, q[:, 1] - z)
            put(part, far < r + .007, "edge")
            put(part, far < r, "gold")
            put(part, far < r * .5 + .004, "edge")
            put(part, far < r * .5, fill)
        out[front] = part
    for path in (BAND, FLANK):
        put(out, beyond(path, p) < .008, "edge")
    for path in (BAND, FLANK):
        put(out, beyond(path, p) < 0, "gold")
    if head and front.any():
        q, part = p[front], out[front]
        eyes(part, q)
        out[front] = part
    return out


def eyes(out, p):
    q, mood = np.column_stack([np.abs(p[:, 0]), p[:, 1]]), MOOD[0]
    if mood in ("Blink", "Hurt"):
        put(out, beyond([(*b, .019) for b in (SHUT if mood == "Blink" else WINCE)], q) < 0, "rim")
        return
    if mood == "Angry":
        lid = [(.052, 1.408), (.110, 1.440), (.200, 1.486), (.288, 1.512), (.232, 1.428), (.140, 1.392)]
        put(out, inside(lid, q), "rim")
        put(out, inside(GLARE, q), "eye")
        put(out, inside([(.130, 1.425), (.195, 1.455), (.198, 1.438), (.140, 1.413)], q), "glow")
        return
    ring = [(x + (x - .165) * .09, z + (z - 1.432) * .48) for x, z in EYE]
    put(out, inside(ring, q), "rim")
    put(out, inside(EYE, q), "eye")
    put(out, inside([(.125, 1.441), (.183, 1.446), (.183, 1.429), (.125, 1.426)], q), "glow")


def muzzle(p):
    out = np.full(len(p), "pale", "U8")
    wide, low = dict(Angry=(.095, 1.243), Hurt=(.050, 1.262)).get(MOOD[0], (.066, 1.258))
    for path in ([(0, 1.36), (0, 1.290)], [(0, 1.293), (wide, low)], [(0, 1.293), (-wide, low)]):
        put(out, beyond([(*q, .013) for q in path], p) < 0, "mouth")
    return out


def ear(p, front, fill):
    """Places on the ear's own plane, x outwards."""
    out = np.full(len(p), fill, "U8")
    far = np.abs(np.stack([p[:, 0], p[:, 1], (p[:, 0] + p[:, 1]) / 2 ** .5, (p[:, 0] - p[:, 1]) / 2 ** .5])).max(0)  # eight sides
    flat = np.cos(np.pi / 8)
    if front:
        at = lambda r, turn: (r * np.sin(np.radians(turn)), r * np.cos(np.radians(turn)), .024)
        put(out, far < .116 * flat, "edge")
        put(out, far < .110 * flat, "gold")
        stroke(out, [at(.10, 0), at(.24, 0)], p)
        stroke(out, [at(.108, 14), at(.146, 34), at(.128, 48), at(.156, 62), at(.156, 98), at(.24, 98)], p)
    rim = .178 if front else .170
    put(out, far > (rim - .006) * flat, "edge")
    put(out, far > rim * flat, "gold")
    return out


TEARS = np.array((-36, 0, 36))
BELT = [(0, .345), (20, .345), (27, .41), (41, .41), (55, .345), (125, .345), (135, .41), (180, .41)]


def gauntlet(turn, down):
    """Places on the outside: degrees from the front, metres from the shoulder. Both sides of the front are alike."""
    out = np.full(len(turn), "gold", "U8")
    round_ = .22 * np.pi / 180  # metres per degree at the belt
    p = np.column_stack([np.abs(turn) * round_, down])
    lines = [[(a * round_, t) for a, t in BELT], [(0, .08), (0, .175)], [(0, .265), (0, .345)]]
    for path in lines:
        put(out, inside(outline(path, .017, .01), p), "line")
    far = np.hypot(p[:, 0], p[:, 1] - .22)
    put(out, far < .050, "line")
    put(out, far < .035, "gold")
    put(out, far < .016, "line")
    for at in TEARS:  # a dark edge round each teardrop, so that it does not read as a finger
        q = np.column_stack([(turn - at) * .27 * np.pi / 180, down])
        put(out, inside([(0, .37), (.064, .54), (.082, .645), (0, .74), (-.082, .645), (-.064, .54)], q), "line")
    put(out, down > .752, "line")  # a bright rim, or the closed end reads as a fist from above
    put(out, down > .765, "lip")
    return out


def drop(turn, down):
    out = np.where(down > .655, "tip", "drop").astype("U8")
    across = np.abs((turn[:, None] - TEARS + 18) % 36 - 18).min(1) * .3 * np.pi / 180
    put(out, (across < .020) & (down > .575) & (down < .632), "glint")
    return out


SEAL = [[(0, 1), (0, 0)], [(-.86, 0), (.86, 0)], [(-.86, 0), (-.86, .74), (-.22, .74)], [(.86, 0), (.86, .74), (.22, .74)],
        [(-.66, .37), (0, .37)], [(.66, .37), (0, .37)], [(-.66, -.86), (-.66, -.37), (.66, -.37), (.66, -.86)], [(-.34, -.66), (.34, -.66)]]


def sole(p):
    """Seen from below, front up: x and y from the middle of the foot, in metres."""
    out = np.full(len(p), "sole", "U8")
    q = np.abs(p) / np.array([.155 * 1.06, .183])
    put(out, np.maximum(np.maximum(q[:, 0], q[:, 1]), (q[:, 0] + q[:, 1]) / 2 ** .5) > .87 * np.cos(np.pi / 8), "gold")
    side = np.abs(p).max(1)
    put(out, side < .084, "hole")
    put(out, side < .073, "red")
    for path in SEAL:
        put(out, inside(outline(np.array(path) * .066, .0105, .003), p), "maze")
    return out


def gem(p, name):
    """Places on the gem's own plane, metres from its middle, x to the character's left."""
    far = np.hypot(p[:, 0], p[:, 1])
    out = np.full(len(p), "gold", "U8")
    put(out, far < .088, "edge")
    put(out, far < .080, name)
    put(out, (np.hypot(p[:, 0], p[:, 1] - .018) > .075) & (far < .076) & (p[:, 1] < 0), "lampA" if name == "amber" else "lampL")
    put(out, (np.abs(p[:, 0] + .024) < .014) & (np.abs(p[:, 1] - .026) < .014), "shine")
    return out
