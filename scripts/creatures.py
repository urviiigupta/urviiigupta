"""The cast and scenery: original pixel art, built up from hand-placed shapes."""
import math
import random

from PIL import Image, ImageDraw

from pixel import Layer, paths

OUT = "#140a14"
INK, GOLD = "#060914", "#b8924e"


def blank(w, h):
    im = Image.new("1", (w, h), 0)
    return im, ImageDraw.Draw(im)


def bezier(p0, p1, p2, p3, n=48):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append(tuple(u ** 3 * p0[k] + 3 * u * u * t * p1[k] + 3 * u * t * t * p2[k] + t ** 3 * p3[k]
                         for k in (0, 1)))
    return out


def tube(draw, curve, r0, r1):
    for i, (x, y) in enumerate(curve):
        r = r0 + (r1 - r0) * i / (len(curve) - 1)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=1)


def paint(layer, mask, base, light=None, dark=None, outline=OUT, scale=None):
    """Colours a 1-bit mask: lit from above, shaded below, with a 1px outline."""
    m = mask.load()

    def inside(x, y):
        return 0 <= x < layer.w and 0 <= y < layer.h and m[x, y]

    for y in range(layer.h):
        for x in range(layer.w):
            if inside(x, y):
                c = base
                if light and (not inside(x, y - 1) or (not inside(x, y - 2) and (x + y) % 2)):
                    c = light
                elif dark and (not inside(x, y + 1) or not inside(x, y + 2) or (not inside(x, y + 4) and (x + y) % 2)):
                    c = dark
                elif scale and y % 3 == 0 and (x + y // 3 * 2) % 4 == 0:
                    c = scale
                layer.dot(x, y, c)
            elif outline and (inside(x - 1, y) or inside(x + 1, y) or inside(x, y - 1) or inside(x, y + 1)):
                layer.dot(x, y, outline)


def shape(layer, points, base, light=None, dark=None, outline=OUT):
    mask, d = blank(layer.w, layer.h)
    d.polygon(points, fill=1)
    paint(layer, mask, base, light, dark, outline)


# ---------------------------------------------------------------- the ember drake
DW, DH = 118, 88
BASE, LIGHT, DARK, SCALE = "#8a2b33", "#d4663f", "#521a2c", "#6e2130"
BONE, BONE_DARK = "#f0e3c4", "#a8917a"
NEAR = dict(skin="#a9403a", lit="#d4663f", fold="#7a2b36", arm="#6e2130", edge="#e58a4c", claw=BONE)
FAR = dict(skin="#54203a", lit="#6b293e", fold="#3b1530", arm="#38132a", edge="#63263a", claw=BONE_DARK)
WINGS = {
    "up":   ((70, 28), (66, 11), (89, 4), (101, 17), (96, 32)),
    "mid":  ((77, 30), (85, 16), (113, 11), (111, 30), (99, 43)),
    "down": ((76, 36), (95, 36), (116, 58), (103, 67), (89, 65)),
}


def wing(layer, pose, colours, dx=0, dy=0):
    s, e, w, t1, t2, t3, hip = [(x + dx, y + dy) for x, y in ((58, 41),) + WINGS[pose] + ((74, 47),)]

    def scallop(a, b):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        cx, cy = mx + (w[0] - mx) * .45, my + (w[1] - my) * .45
        return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * cx + t * t * b[0],
                 (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * cy + t * t * b[1]) for t in (.25, .5, .75)]

    shape(layer, [s, e, w, t1] + scallop(t1, t2) + [t2] + scallop(t2, t3) + [t3] + scallop(t3, hip) + [hip],
          colours["skin"], colours["lit"])
    for tip, nxt in ((t1, t2), (t2, t3), (t3, hip)):
        layer.poly([w, tip] + scallop(tip, nxt)[:2], colours["fold"])
    layer.line([s, e], colours["arm"], 4)
    layer.line([e, w], colours["arm"], 3)
    for tip in (t1, t2, t3):
        layer.line([w, tip], colours["arm"], 1)
    layer.line([(s[0], s[1] - 2), (e[0], e[1] - 2), (w[0], w[1] - 2), t1], colours["edge"], 1)
    layer.poly([(w[0] - 1, w[1] - 2), (w[0] - 5, w[1] - 7), (w[0] + 2, w[1] - 3)], colours["claw"])


def spikes(layer, curve, ts, r0, r1, size, colour, prefer=(1, -1), lean=-1):
    n = len(curve) - 1
    for t in ts:
        i = int(t * n)
        x, y = curve[i]
        (ax, ay), (bx, by) = curve[max(0, i - 1)], curve[min(n, i + 1)]
        d = math.hypot(bx - ax, by - ay) or 1
        tx, ty = (bx - ax) / d, (by - ay) / d
        nx, ny = ty, -tx
        if nx * prefer[0] + ny * prefer[1] < 0:
            nx, ny = -nx, -ny
        r = r0 + (r1 - r0) * t
        shape(layer, [(x + nx * (r - 2) - tx * 2.4, y + ny * (r - 2) - ty * 2.4),
                      (x + nx * (r - 2) + tx * 2.4, y + ny * (r - 2) + ty * 2.4),
                      (x + nx * (r + size) + lean * tx * 2.6, y + ny * (r + size) + lean * ty * 2.6)], colour, "#f0a060")


def plates(layer, curve, r0, r1, body):
    """Pale belly scales that follow the curve, clipped to the body."""
    mask, d = blank(layer.w, layer.h)
    tube(d, curve, r0, r1)
    m, b = mask.load(), body.load()
    on = [(x, y) for y in range(layer.h) for x in range(layer.w) if m[x, y] and b[x, y]]
    for x, y in on:
        layer.dot(x, y, "#ffd08a" if (x, y - 1) not in on else "#e6a35c")
    for i in range(3, len(curve) - 1, 5):
        (ax, ay), (bx, by) = curve[i - 1], curve[i + 1]
        d_ = math.hypot(bx - ax, by - ay) or 1
        nx, ny = (by - ay) / d_, -(bx - ax) / d_
        r = r0 + (r1 - r0) * i / (len(curve) - 1) + 1
        x, y = curve[i]
        for k in range(int(-r * 2), int(r * 2) + 1):
            p = (round(x + nx * k / 2), round(y + ny * k / 2))
            if p in on:
                layer.dot(p[0], p[1], "#a9653c")


def drake_body():
    g = Layer(DW, DH)

    mask, d = blank(DW, DH)
    tube(d, bezier((68, 52), (64, 58), (60, 62), (65, 71)), 4.5, 1.5)
    tube(d, bezier((50, 52), (44, 60), (42, 62), (36, 61)), 3, 1.2)
    paint(g, mask, "#4a1a2e", None, None)
    for x, y in ((63, 73), (65, 74), (68, 73), (35, 63), (38, 63)):
        g.dot(x, y, BONE_DARK)

    neck = bezier((57, 45), (39, 46), (47, 23), (31, 22))
    back = bezier((53, 46), (62, 42), (72, 44), (79, 52))
    tail = bezier((76, 52), (99, 52), (113, 70), (98, 78))
    spikes(g, neck, (.18, .34, .5, .66, .8), 8.5, 4, 6, "#c9593c")
    spikes(g, back, (.45, .68, .9), 10, 8, 5.5, "#c9593c", (0, -1), 1)
    spikes(g, tail, (.2, .36, .52), 7.5, 4.5, 3.5, "#c9593c", (.4, -1), 1)

    # forked crescent at the tail tip
    shape(g, [(100, 76), (90, 69), (86, 70), (92, 77), (84, 84), (90, 85), (100, 80)], "#c4573b", "#f0a060")
    mask, d = blank(DW, DH)
    tube(d, tail, 7.5, 1.6)
    paint(g, mask, BASE, LIGHT, DARK, scale=SCALE)

    body, d = blank(DW, DH)
    tube(d, back, 10.5, 8.5)
    tube(d, neck, 8.5, 4.2)
    paint(g, body, BASE, LIGHT, DARK, scale=SCALE)
    plates(g, bezier((55, 51), (37, 50), (44, 30), (30, 26)), 4.2, 1.8, body)
    plates(g, bezier((50, 53), (58, 59), (70, 60), (81, 56)), 4.2, 2.2, body)

    # head: horns first so the skull covers their roots
    shape(g, [(34, 19), (43, 18), (51, 20), (41, 23), (35, 23)], BONE_DARK, "#d8c8a6", "#776455")
    shape(g, [(30, 16), (40, 9), (53, 7), (44, 13), (36, 20)], BONE, "#ffffff", BONE_DARK)
    g.poly([(13, 24), (29, 24), (33, 27), (18, 31)], "#3a0a16")
    g.line([(19, 29), (27, 26)], "#d8434a", 2)
    shape(g, [(34, 25), (29, 29), (21, 32), (15, 32), (16, 30), (25, 28), (30, 24)], BASE, None, DARK)
    shape(g, [(36, 18), (30, 14), (24, 16), (17, 18), (11, 19), (9, 22), (11, 25), (19, 25), (28, 26), (35, 27),
              (38, 23)], BASE, LIGHT, DARK)
    shape(g, [(29, 29), (33, 34), (34, 27)], BONE_DARK, "#d8c8a6", "#776455")
    for x, y in ((12, 26), (13, 26), (13, 27), (17, 26), (21, 26), (21, 27), (25, 26), (18, 29), (22, 28), (26, 27)):
        g.dot(x, y, "#fff6de")
    g.line([(21, 18), (24, 17), (28, 17)], OUT)
    for x, y, c in ((23, 19, "#fff27a"), (24, 19, "#fff27a"), (25, 19, "#ff9b2f"), (24, 20, "#ff9b2f"),
                    (12, 21, OUT), (13, 21, OUT)):
        g.dot(x, y, c)

    # near legs
    for curves, radii in (((bezier((75, 53), (80, 58), (76, 60), (71, 61)), bezier((71, 61), (74, 66), (78, 68), (76, 70)),
                            bezier((76, 70), (74, 71), (72, 71), (69, 71))), ((6, 3.6), (3, 2.2), (2.4, 1.6))),
                          ((bezier((57, 52), (56, 56), (54, 59), (51, 60)), bezier((51, 60), (48, 62), (46, 62), (44, 62))),
                           ((3.8, 2.6), (2.4, 1.6)))):
        mask, d = blank(DW, DH)
        for curve, (r0, r1) in zip(curves, radii):
            tube(d, curve, r0, r1)
        paint(g, mask, BASE, LIGHT, DARK)
    for x, y in ((67, 72), (68, 73), (70, 73), (71, 74), (73, 73), (42, 63), (43, 64), (45, 64), (46, 65)):
        g.dot(x, y, BONE)

    return g


def drake_wing(pose, near=True):
    g = Layer(DW, DH)
    if near:
        wing(g, pose, NEAR)
    else:
        wing(g, pose, FAR, -14, -3)
    return g


def fire(length, seed, size=84):
    """A breath that leaves the top-right corner and rolls down to the left."""
    g = Layer(size, size)
    rnd = random.Random(seed)
    ox, oy, dx, dy = size - 4, 4, -.66, .75
    puffs = []
    s = 0.0
    while s < 82 * length:
        wobble = rnd.uniform(-1.4, 1.4) * (s / 30)
        puffs.append((ox + dx * s - dy * wobble, oy + dy * s + dx * wobble, 1.2 + s * .12 + rnd.uniform(-.6, .8), s))
        s += 2.2
    for scale, colour, reach in ((1.0, "#8e2430", 1.0), (.82, "#e0481f", .92), (.6, "#ff8c2a", .8),
                                 (.42, "#ffc94a", .62), (.24, "#fff6c8", .42)):
        for x, y, r, s in puffs:
            if s <= 82 * length * reach:
                g.ellipse(round(x - r * scale), round(y - r * scale), round(x + r * scale), round(y + r * scale), colour)
    for _ in range(int(34 * length)):
        s = rnd.uniform(20, 84 * length)
        side = rnd.choice((-1, 1)) * (s * .2 + rnd.uniform(0, 4))
        g.dot(ox + dx * s - dy * side, oy + dy * s + dx * side, rnd.choice(("#ffc94a", "#ff8c2a", "#fff6c8")))
    return g


# ---------------------------------------------------------------- frost revenants
ICE, ICE_MID, ICE_DARK = "#e3fbff", "#8fd8f2", "#4a8fc0"


def revenant(step):
    """A hooded thing of the deep cold, with ice growing out of its back. Faces right."""
    g = Layer(36, 44)
    for points, colour in (([(10, 20), (1, 10), (13, 15)], ICE_DARK), ([(10, 17), (8, 2), (15, 14)], ICE_MID),
                           ([(10, 24), (0, 20), (11, 19)], ICE_DARK), ([(12, 14), (15, 7), (16, 14)], ICE)):
        shape(g, points, colour, ICE, None, "#0a1a30")
    legs = ((13, 33, 10, 41), (19, 33, 23, 41)) if step == 0 else ((15, 33, 15, 41), (18, 33, 17, 41))
    for x0, y0, x1, y1 in legs:
        g.line([(x0, y0), (x1, y1)], "#05070f", 4)
        g.line([(x0, y0), (x1, y1)], "#9aabc9", 2)
        g.rect(x1, y1, 3, 2, "#cfdbee")
    hem = step * 1
    shape(g, [(11, 15), (22, 15), (25, 24), (27 - hem, 35), (23, 33), (21, 37 - hem), (18, 33), (15, 38 - hem * 2),
              (12, 34), (8 + hem, 36), (9, 25)], "#202c4c", "#45598a", "#121a30", "#05070f")
    g.line([(14, 20), (13, 32)], "#141d36")
    g.line([(20, 21), (22, 31)], "#141d36")
    shape(g, [(11, 9), (14, 5), (19, 3), (24, 6), (26, 11), (23, 17), (14, 18), (10, 13)], "#2a395f", "#5a70a3",
          "#1a2443", "#05070f")
    for x, y, n in ((10, 34, 3), (14, 35, 2), (19, 34, 3), (24, 33, 2), (12, 7, 2)):
        g.line([(x, y), (x, y + n)], ICE_MID)
    for x, y in ((12, 17), (14, 16), (13, 20), (23, 18), (15, 6), (17, 4), (20, 4), (12, 23), (22, 29)):
        g.dot(x, y, "#b9d6f2")
    g.poly([(17, 7), (23, 8), (24, 13), (22, 17), (18, 16), (16, 11)], "#93b8dc")
    g.line([(17, 9), (23, 9)], "#3f5f8c")
    g.line([(16, 9), (15, 19)], "#dcecff")
    g.line([(24, 9), (25, 17)], "#dcecff")
    for x, y, c in ((18, 10, "#8ffcff"), (19, 10, "#8ffcff"), (22, 10, "#8ffcff"), (23, 10, "#8ffcff"),
                    (18, 13, "#5a7eae"), (23, 13, "#5a7eae"), (21, 12, "#6a8dba"), (20, 15, "#1a2443"),
                    (21, 15, "#1a2443"), (19, 7, "#cfe6fb"), (20, 7, "#cfe6fb")):
        g.dot(x, y, c)
    g.line([(20, 19), (28, 24)], "#05070f", 5)
    g.line([(20, 19), (28, 24)], "#2a395f", 3)
    g.line([(30, 8), (29, 42)], "#05070f", 3)
    g.line([(30, 8), (29, 42)], "#7f94c0", 1)
    shape(g, [(30, 0), (33, 6), (31, 12), (29, 12), (27, 6)], ICE_MID, ICE, ICE_DARK, "#0a1a30")
    g.line([(30, 2), (30, 10)], ICE)
    for x, y in ((28, 23), (29, 23), (29, 24), (30, 24), (28, 25)):
        g.dot(x, y, "#e2ebf8")
    return g


def revenant_glow():
    g = Layer(36, 44)
    for x, y in ((17, 10), (20, 10), (21, 10), (24, 10), (18, 11), (19, 11), (22, 11), (23, 11)):
        g.dot(x, y, "#1f9fc4")
    for x in (18, 19, 22, 23):
        g.dot(x, 10, "#d8ffff")
    return g


FAR_WALKER = ("....XXX.....", "...XXXXX....", "...XeXeX..i.", "...XXXXX..i.", "..iXXXXX..s.", "..XXXXXXXXs.",
              "..XXXXXXX.s.", ".XXXXXXXX.s.", ".XXXXXXXX.s.", ".X.XXX.XX.s.")
FAR_LEGS = (("..XX...XX.s.", ".XX.....XXs."), ("...XX.XX..s.", "...XX.XX..s."))


def far_revenant(step):
    """The rest of the host, small in the distance."""
    g = Layer(12, 12)
    rows = FAR_WALKER + FAR_LEGS[step]
    g.sprite(0, 0, rows, {"X": "#0c1126", "e": "#8ffcff", "i": "#b4e4fb", "s": "#8ba1cf"})
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "X" and (y == 0 or rows[y - 1][x] == "."):
                g.dot(x, y, "#7f9bd3")
    return g


WALKER = ("....XXXX......", "...XXXXXX.....", "...XffffX...i.", "...XefefX..iii", "...XffffX...i.", "..XXXffXXX..s.",
          ".iXXXXXXXXXXs.", "i.XXXXXXXX..s.", "..XXXXXXXX..s.", "..XXXXXXXXX.s.", ".XXXXXXXXXX.s.",
          ".XXXXXXXXXX.s.", ".X.XXXXXX.X.s.")
LEGS = (("..XX....XX..s.", "..XX....XX..s.", ".XXX....XXX.s."), ("....XX.XX...s.", "....XX.XX...s.", "...XXX.XXX..s."))


def walker(step):
    g = Layer(14, 16)
    rows = WALKER + LEGS[step]
    g.sprite(0, 0, rows, {"X": "#1b2648", "f": "#a8cbea", "e": "#8ffcff", "i": "#d6f4ff", "s": "#93a8d6"})
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "X" and (y == 0 or rows[y - 1][x] == "." or x == 0 or row[x - 1] == "."):
                g.dot(x, y, "#6f8fce")
    return g


def recolour(layer, mapping):
    out = Layer(layer.w, layer.h)
    px = layer.im.load()
    for y in range(layer.h):
        for x in range(layer.w):
            r, g, b, a = px[x, y]
            if a:
                c = "#%02x%02x%02x" % (r, g, b)
                out.dot(x, y, mapping.get(c, c))
    return out


# ---------------------------------------------------------------- wolf and ravens
WOLF = (
    "..................XX......",
    ".................XXX...X..",
    "................XXX...XX..",
    "..........X....XXXX..XX...",
    "..........XX..XXXXXXXX....",
    "...........XXXXXXXXXX.....",
    "...........XXXXXXXXX......",
    "..........XXXXXXXXX.......",
    ".........XXXXXXXXXX.......",
    ".........XXXXXXXXXXX......",
    "........XXXXXXXXXXXX......",
    "........XXXXXXXXXXXXX.....",
    ".......XXXXXXXXXXXX.......",
    ".......XXXXXXXXXXXXX......",
    "......XXXXXXXXXXXXX.......",
    "......XXXXXXXXXXXX........",
    ".....XXXXXXXXXXXXX........",
    ".....XXXXXXXXXXXXX........",
    "....XXXXXXXXXXXXXX........",
    "....XXXXXXXXXXXXXX........",
    "...XXXXXXXXXX.XXXX........",
    "...XXXXXXXXX..XXXX........",
    "...XXXXXXXXX..XX.XX.......",
    "...XXXXXXXXX..XX.XX.......",
    "....XXXXXXXX..XX.XX.......",
    ".X...XXXXXXXX.XX.XX.......",
    "XXX..XXXXXXXXXXX.XXX......",
    ".XXXXXXXXXXXXXXXXXXXX.....",
    "..XXXXXXXXXX..............",
)


def wolf():
    """A howling silhouette with a moonlit rim."""
    g = Layer(28, 31)
    on = {(x + 1, y + 1) for y, row in enumerate(WOLF) for x, ch in enumerate(row) if ch == "X"}
    for x, y in on:
        rim = (x - 1, y) not in on or (x, y - 1) not in on
        g.dot(x, y, "#a9bde2" if rim else "#151d36" if y > 16 or (x + y) % 2 else "#1c2644")
    g.dot(18, 8, "#cfe0ff")
    return g


RAVENS = {
    "up": ("........XX......", ".......XXXX.....", ".......XXXXX....", "........XXXX....", "...XX...XXXXX...",
           "..XXXX.XXXXX....", "XXXoXXXXXXXXXX..", "..XXXXXXXXXXXXXX", ".....XXXXXXXXX..", ".......XXXX.....",
           "................", "................", "................"),
    "mid": ("................", "................", "................", "................", "...XX....XXXXXX.",
            "..XXXX..XXXXXX..", "XXXoXXXXXXXXX...", "..XXXXXXXXXXXXXX", ".....XXXXXXX.XXX", ".......XXXX.....",
            "................", "................", "................"),
    "down": ("................", "................", "................", "................", "...XX...........",
             "..XXXX..........", "XXXoXXXXXXXXXX..", "..XXXXXXXXXXXXXX", ".....XXXXXXXXX..", ".......XXXXXX...",
             "........XXXXX...", ".........XXXX...", "..........XX...."),
}


def raven(pose):
    """Side view, facing left."""
    g = Layer(18, 15)
    rows = RAVENS[pose]
    on = {(x + 1, y + 1) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in "Xo"}
    for x, y in on:
        g.dot(x, y, "#6f86bd" if (x, y - 1) not in on else "#0d1122")
    for y, row in enumerate(rows):
        if "o" in row:
            g.dot(row.index("o") + 1, y + 1, "#e4f0ff")
    return g


# ---------------------------------------------------------------- scenery
def sky(w, h, bands):
    """Flat bands of colour, stitched together with ordered dithering."""
    g = Layer(w, h)
    for i, (y, colour) in enumerate(bands):
        g.rect(0, y, w, h - y, colour)
        if i:
            previous = bands[i - 1][1]
            g.dither(0, y, w, 4, previous, 9)
            g.dither(0, y + 4, w, 4, previous, 4)
    return g


def moon(r):
    size = 2 * r + 17
    g = Layer(size, size)
    c = size // 2
    for y in range(size):
        for x in range(size):
            dist = math.hypot(x - c, y - c)
            if dist <= r:
                shade = math.hypot(x - c + r * .35, y - c + r * .35)
                g.dot(x, y, "#f1f5fd" if shade < r * .9 else "#d7e0f1" if shade < r * 1.12 else "#b9c7e2")
    for ox, oy, cr in ((-.35, -.25, .2), (.28, .22, .27), (-.3, .45, .13), (.4, -.4, .1), (.02, -.02, .08)):
        x, y, rr = c + ox * r, c + oy * r, cr * r
        g.ellipse(round(x - rr), round(y - rr), round(x + rr), round(y + rr), "#c3cfe8")
        g.ellipse(round(x - rr) + 1, round(y - rr) + 1, round(x + rr), round(y + rr), "#d2dcef")
    for y in range(size):
        for x in range(size):
            dist = math.hypot(x - c, y - c)
            for inner, outer, level, colour in ((r, r + 3, 8, "#53699a"), (r + 3, r + 8, 3, "#40557f")):
                if inner < dist <= outer:
                    g.dither(x, y, 1, 1, colour, level)
    return g


def ridge(w, h, peaks, seed, fill, snow=None, shade=None, depth=12):
    """A mountain line through `peaks`, with jagged snow caps on the summits."""
    g = Layer(w, h)
    rnd = random.Random(seed)
    top = []
    wobble = 0.0
    for x in range(w):
        for (x0, y0), (x1, y1) in zip(peaks, peaks[1:]):
            if x0 <= x <= x1:
                wobble = max(-2.2, min(2.2, wobble + rnd.uniform(-1.1, 1.1)))
                top.append(round(y0 + (y1 - y0) * (x - x0) / (x1 - x0) + wobble))
                break
        else:
            top.append(h)
    for x, y in enumerate(top):
        g.rect(x, y, 1, max(0, h - y), fill)
    if snow:
        summits = [(x, y) for i, (x, y) in enumerate(peaks[1:-1], 1) if y < peaks[i - 1][1] and y < peaks[i + 1][1]]
        for px, py in summits:
            tooth = 0
            for x in range(max(0, px - 26), min(w, px + 27)):
                if x % 3 == 0:
                    tooth = rnd.randrange(-3, 4)
                reach = py + depth + tooth - abs(x - px) * .12
                for y in range(top[x], int(reach)):
                    g.dot(x, y, snow if x <= px + (y - py) * .25 else shade)
    return g


def ice_spires(w, h, spires):
    g = Layer(w, h)
    for x, base, height, half, lean in spires:
        tip = (x + lean, base - height)
        shape(g, [(x - half, base), (x - half * .55, base - height * .45), tip, (x + half * .5, base - height * .6),
                  (x + half, base)], "#5f8fbd", "#e3fbff", None, "#0e1c38")
        g.poly([(x - half + 1, base), (x - half * .55 + 1, base - height * .45), tip, (x - 1, base - height * .4),
                (x - 2, base)], "#9cc9e6")
        g.line([tip, (x - 1, base - height * .4), (x - 2, base)], "#e3fbff")
        g.line([(x + half * .5, base - height * .6), (x + 2, base - height * .3), (x + half * .4, base)], "#3f6795")
    return g


def pine(layer, x, base, height, colour="#0a1122", snow="#7f93bd"):
    tiers = max(3, height // 5)
    for i in range(tiers):
        y = base - height + i * (height - 3) / tiers
        half = 2 + (i + 1) * height * .3 / tiers
        layer.poly([(x, y), (x - half, y + height / tiers + 3), (x + half, y + height / tiers + 3)], colour)
        layer.line([(x, y), (x - half * .7, y + (height / tiers + 3) * .7)], snow)
    layer.rect(x, base - 3, 1, 4, colour)


def castle():
    """Returns the keep on its crag, plus its windows as a second layer so they can flicker."""
    g, lit = Layer(84, 70), Layer(84, 70)
    wall, face, roof, roof_lit, snow = "#0c1225", "#18223d", "#243155", "#3a4c7a", "#d7e4f7"
    crag = [(0, 70), (7, 58), (15, 53), (20, 49), (66, 48), (72, 54), (79, 58), (84, 70)]
    g.poly(crag, "#0b1020")
    g.line(crag[1:-1], "#8a9fc6")
    for a, b in (((20, 52), (14, 66)), ((60, 52), (68, 66)), ((38, 54), (34, 68))):
        g.line([a, b], "#1b2542")

    def block(x0, y0, x1, y1, teeth=True):
        g.rect(x0, y0, x1 - x0, y1 - y0, wall)
        g.rect(x0, y0, max(2, (x1 - x0) // 3), y1 - y0, face)
        if teeth:
            for x in range(x0, x1 - 1, 4):
                g.rect(x, y0 - 3, 2, 3, wall)
                g.dot(x, y0 - 4, snow)
                g.dot(x + 1, y0 - 4, snow)

    def cone(x0, y, x1, height):
        mid = (x0 + x1) // 2
        g.poly([(x0 - 2, y), (mid, y - height), (x1 + 1, y)], roof)
        g.poly([(x0 - 2, y), (mid, y - height), (mid - 1, y - height // 2), (mid - 3, y)], roof_lit)
        g.line([(x0 - 1, y - 2), (mid, y - height)], snow)
        g.rect(mid, y - height - 4, 1, 5, roof_lit)

    block(22, 36, 66, 50)
    block(30, 26, 54, 44)
    block(37, 14, 47, 28, False)
    cone(37, 14, 47, 13)
    block(14, 32, 24, 52, False)
    cone(14, 32, 24, 14)
    block(62, 30, 72, 52, False)
    g.poly([(62, 30), (62, 25), (65, 28), (67, 22), (69, 27), (72, 24), (72, 30)], wall)
    g.line([(62, 25), (65, 28), (67, 22)], snow)
    block(49, 20, 55, 34, False)
    cone(49, 20, 55, 11)
    g.rect(40, 41, 8, 9, "#3a1d0c")
    g.rect(41, 40, 6, 1, "#3a1d0c")
    g.rect(42, 43, 4, 7, "#c2661f")
    g.line([(44, 43), (44, 49)], wall)
    g.line([(41, 46), (47, 46)], wall)
    for x, y in ((41, 18), (44, 22), (34, 31), (41, 31), (49, 31), (17, 38), (19, 45), (66, 36), (68, 44), (51, 24),
                 (27, 43), (57, 42)):
        lit.rect(x, y, 2, 3, "#ffb347")
        lit.dot(x, y, "#ffe39a")
    return g, lit


def snowfall(w, h, count, seed, colour, big=False):
    g = Layer(w, h)
    rnd = random.Random(seed)
    for _ in range(count):
        x, y = rnd.randrange(w), rnd.randrange(h)
        g.dot(x, y, colour)
        if big:
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                g.dot(x + dx, y + dy, colour)
    return g


def falling(scene, name, layer, seconds):
    """Loops a snow layer: two copies, one canvas-height apart."""
    content = paths(layer.im) + paths(layer.im, 0, -layer.h)
    return scene.move(name, content, ((0, 0, 0), (100, 0, layer.h)), seconds, layer.h)


FLAMES = (("..r..", "..o..", ".ooy.", ".oyo.", "oyWyo", "oyWyo", ".obo."),
          (".r...", ".oo..", ".oyo.", ".oWyo", "oyWyo", "oyWyo", ".obo."),
          ("...r.", "..oo.", ".oyo.", "oyWo.", "oyWyo", "oyWyo", ".obo."))


def candle(height, frame):
    g = Layer(9, height + 8)
    g.sprite(2, 0, FLAMES[frame], {"r": "#e0481f", "o": "#ff9b2f", "y": "#ffd45e", "W": "#fff8da", "b": "#5b7fd6"})
    g.rect(1, 8, 7, height, "#e8dcbc")
    g.rect(1, 8, 2, height, "#fff6da")
    g.rect(6, 8, 2, height, "#a8987a")
    g.rect(3, 8, 1, max(2, height // 2), "#fff6da")
    g.dot(4, 7, "#2a1c10")
    return g


def sleeper():
    """The drake curled up in the snow, one wing folded over itself."""
    g = Layer(108, 48)
    body = bezier((38, 31), (48, 18), (68, 18), (80, 33))
    spikes(g, body, (.2, .4, .6, .8), 11, 11, 5, "#c9593c", (0, -1), 1)
    mask, d = blank(108, 48)
    tube(d, body, 11, 11)
    d.polygon([(24, 36), (40, 26), (78, 30), (86, 44), (26, 44)], fill=1)
    paint(g, mask, BASE, LIGHT, DARK, scale=SCALE)
    shape(g, [(44, 27), (54, 10), (61, 4), (66, 11), (77, 16), (88, 31), (78, 28), (72, 34), (66, 27), (58, 33),
              (51, 27)], "#a9403a", "#d4663f", "#7a2b36")
    for tip in ((88, 31), (72, 34), (58, 33)):
        g.line([(61, 4), tip], "#6e2130")
    g.line([(44, 27), (61, 4)], "#6e2130", 2)
    g.line([(44, 25), (61, 3), (77, 15), (88, 30)], "#e58a4c")
    g.poly([(60, 4), (57, 0), (63, 3)], BONE)
    mask, d = blank(108, 48)
    tube(d, bezier((46, 31), (34, 22), (30, 36), (24, 38)), 7.5, 5.5)
    paint(g, mask, BASE, LIGHT, DARK, scale=SCALE)
    shape(g, [(26, 32), (33, 27), (41, 26), (35, 30), (29, 36)], BONE, "#ffffff", BONE_DARK)
    shape(g, [(30, 34), (23, 31), (17, 34), (7, 37), (4, 40), (7, 44), (20, 44), (29, 42), (33, 38)], BASE, LIGHT, DARK)
    g.line([(19, 36), (22, 37), (25, 36)], OUT)
    g.line([(19, 35), (24, 34)], LIGHT)
    g.line([(6, 41), (21, 41)], OUT)
    g.dot(8, 38, OUT)
    g.dot(9, 38, OUT)
    for x in (10, 14, 18):
        g.dot(x, 42, "#fff6de")
    mask, d = blank(108, 48)
    tube(d, bezier((72, 37), (68, 44), (60, 42), (52, 43)), 5, 2.8)
    paint(g, mask, BASE, LIGHT, DARK)
    for x in (48, 49, 51):
        g.dot(x, 45, BONE)
    tail = bezier((82, 33), (108, 40), (90, 50), (38, 45))
    mask, d = blank(108, 48)
    tube(d, tail, 7, 1.6)
    paint(g, mask, BASE, LIGHT, DARK, scale=SCALE)
    shape(g, [(40, 45), (32, 40), (29, 42), (35, 45), (28, 47), (34, 47), (41, 46)], "#c4573b", "#f0a060")
    return g


def smoke(step):
    g = Layer(16, 22)
    for x, y, r in (((9, 17, 1),), ((8, 13, 2), (11, 18, 1)), ((6, 8, 3), (10, 15, 1)), ((5, 3, 2),))[step]:
        g.ellipse(x - r, y - r, x + r, y + r, "#8c9abc")
        g.dot(x - 1, y - r + 1, "#c3cde4")
    return g


# ---------------------------------------------------------------- scene furniture
def border(scene):
    g = Layer(scene.w, scene.h)
    for inset, colour in ((0, INK), (2, GOLD)):
        w, h = scene.w - 2 * inset, scene.h - 2 * inset
        for x, y, ww, hh in ((inset, inset, w, 1), (inset, inset + h - 1, w, 1), (inset, inset, 1, h),
                             (inset + w - 1, inset, 1, h)):
            g.rect(x, y, ww, hh, colour)
    g.rect(1, 1, scene.w - 2, 1, INK)
    g.rect(1, scene.h - 2, scene.w - 2, 1, INK)
    g.rect(1, 1, 1, scene.h - 2, INK)
    g.rect(scene.w - 2, 1, 1, scene.h - 2, INK)
    for x in (1, scene.w - 4):
        for y in (1, scene.h - 4):
            g.rect(x, y, 3, 3, GOLD)
            g.dot(x + 1, y + 1, "#ffe6a6")
    scene.layer(g)


def stars(scene, count, height, seed):
    rnd = random.Random(seed)
    still, twinkle = Layer(scene.w, scene.h), Layer(scene.w, scene.h)
    for i in range(count):
        (twinkle if i % 4 == 0 else still).dot(rnd.randrange(scene.w), rnd.randrange(height),
                                               rnd.choice(("#5c6f9e", "#8fa3cf", "#dfe8ff")))
    scene.layer(still)
    scene.add(scene.pulse(paths(twinkle.im), 3.1, .15))


def snowfield(w, h, level, swell):
    g = Layer(w, h)
    for x in range(w):
        y = round(level + math.sin(x / 31) * swell + math.sin(x / 11))
        g.rect(x, y, 1, h - y, "#b4c5e3")
        for i, colour in enumerate(("#f4f8ff", "#dde8fa", "#cbdaf3")):
            g.dot(x, y + i, colour)
    g.dither(0, h - 10, w, 5, "#8c9fc7", 6)
    g.dither(0, h - 5, w, 5, "#8c9fc7", 12)
    return g
