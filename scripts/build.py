"""Builds the pixel-art SVGs used by the profile README.

Edit the text below, then run:  pip install pillow && python scripts/build.py
"""
import math
import random

import creatures as cast
from pixel import ASSETS, Layer, Scene, font, paths, text_width

NAME = "Urvi Gupta"
ROLE = "CONSULTANT AT MICROSOFT"
TAGLINE = "Full-stack developer"
FAREWELL = "Until next time"

TITLE, HEAD = font("Cinzel:wght@900", 24), font("Cinzel:wght@700", 18)
CAPS, BODY = font("Silkscreen", 8), font("Tiny5", 8)
INK, GOLD = "#060914", "#b8924e"

ICONS = {
    "tower": ("......X......", "......XX.....", ".....XXX.....", ".....ooo.....", "....XXXXX....", "....XXXXX....",
              "...ooooooo...", "...XXXXXXX...", "..XXXXXXXXX..", "..ooooooooo..", ".XXXXXoXXXXX.", "XXXXXoooXXXXX"),
    "code": ("........XX.....", "....X...X..X...", "...XX..XX..XX..", "..XX...XX...XX.", ".XX....X.....XX",
             ".XX....X.....XX", "..XX..XX....XX.", "...XX.XX...XX..", "....X.X....X...", ".....XX........"),
    "reel": ("....XXXXX....", "..XXXXXXXXX..", ".XXXooXooXXX.", ".XXXooXooXXX.", "XXXXXXXXXXXXX", "XooXXXXXXXooX",
             "XooXXXoXXXooX", "XXXXXXXXXXXXX", ".XXXooXooXXX.", ".XXXooXooXXX.", "..XXXXXXXXX..", "....XXXXX...."),
    "shield": ("XXXXXXXXXXXXX", "XoooooXoooooX", "XoooooXoooooX", "XoXXXXXXXXXoX", "XoooooXoooooX",
               "XoooooXoooooX", ".XooooXooooX.", ".XooooXooooX.", "..XoooXoooX..", "...XooXooX...",
               "....XXXXX....", "......X......"),
    "keep": ("X.X.X...X.X.X", "XXXXX...XXXXX", ".XoX.X.X.XoX.", ".XXX.XXX.XXX.", ".XXXXXXXXXXX.", ".XoXXXXXXXoX.",
             ".XXXXXXXXXXX.", ".XXXXoooXXXX.", ".XXXoooooXXX.", ".XXXoooooXXX.", "XXXXoooooXXXX"),
    "quill": ("..........XXX", "........XXXXX", ".......XXXoX.", ".....XXXXoXX.", "....XXXXoXX..", "...XXXXoXX...",
              "...XXXoXX....", "..XXXoXX.....", "..XXoX.......", "..XoX........", "..o..........", ".o..........."),
    "anvil": ("XXXXXXXXXXXXX", "XooooooooooXX", ".XXXXXXXXXXX.", "...XXXXXXX...", "....XXXXX....", "....XXXXX....",
              "...XXXXXXX...", ".XXXXXXXXXXX.", ".XXXXXXXXXXX."),
    "key": (".XXXX........", "XX..XX.......", "X....XXXXXXXX", "X....XXXXXXXX", "XX..XX...X.XX", ".XXXX....X.X."),
    "swords": ("X...........X", "XX.........XX", ".XX.......XX.", "..XX.....XX..", "...XX...XX...", "....XX.XX....",
               ".....XXX.....", "..o..XXX..o..", "..ooXX.XXoo..", "...oo...oo...", "..XXoo.ooXX..", ".XX.......XX."),
    "raven": (".......XX....", "......XXXX...", ".......XXXX..", "..XX...XXXX..", ".XoXX.XXXX...", "XXXXXXXXXXX..",
              "..XXXXXXXXXXX", "....XXXXXXXXX", "......XXXX...", ".......X.X...", "......XX.XX.."),
}
PALE = {"X": "#e6ecfb", "o": "#5b6c9c"}
BRASS = {"X": "#f0cd83", "o": "#8d6a2f"}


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


# ---------------------------------------------------------------- hero
def hero():
    W, H = 282, 150
    s = Scene(W, H, "%s, Consultant at Microsoft. Pixel art: an ember drake breathes fire over a snowbound keep while "
                    "hooded frost revenants march below." % NAME)
    s.layer(cast.sky(W, H, [(0, "#080b1a"), (22, "#0d1328"), (44, "#131d38"), (66, "#1b2a4b"), (88, "#27395f"),
                            (104, "#344b74")]))
    aurora = Layer(W, H)
    for x in range(W):
        top = round(4 + math.sin(x / 27) * 3 + math.sin(x / 8))
        for k in range(9):
            aurora.dither(x, top + k, 1, 1, "#3c9a8c" if k < 3 else "#285f78", max(1, 5 - k // 2))
    s.add(s.pulse(paths(aurora.im), 9, .45))
    stars(s, 95, 84, 4)
    s.layer(cast.moon(23), 170, 1)
    s.layer(cast.ridge(W, H, [(0, 106), (26, 80), (48, 102), (74, 74), (100, 104), (128, 86), (152, 108), (180, 80),
                              (206, 106), (238, 74), (264, 102), (281, 88)], 7, "#233255", "#93a9d2", "#5b6f9b", 9))
    s.layer(cast.ridge(W, H, [(0, 116), (34, 104), (62, 120), (98, 108), (132, 122), (172, 108), (204, 124),
                              (244, 108), (281, 120)], 9, "#18223f"))

    keep, windows = cast.castle()
    s.layer(keep, 34, 63)
    s.add(s.pulse(paths(windows.im, 34, 63), 2.6, .5))
    woods, rnd = Layer(W, H), random.Random(12)
    for x in (5, 14, 23, 30, 120, 129, 137, 147, 156, 196, 207, 215, 225):
        cast.pine(woods, x + rnd.randrange(-2, 3), 132 + rnd.randrange(3), rnd.randrange(13, 25))
    s.layer(woods)
    far = [cast.far_revenant(0), cast.far_revenant(1)]
    host = "".join(s.frames(far, 1.1, dx, 120 + dy, i * .37) for i, (dx, dy) in
                   enumerate(((0, 0), (13, 2), (24, -1), (41, 1), (52, -1), (70, 1))))
    s.add(s.move("host", host, ((0, -90, 0), (100, 290, 0)), 110, 380, 50))
    s.layer(cast.ice_spires(W, H, [(246, 138, 32, 8, -2), (262, 140, 52, 11, 3), (278, 140, 30, 9, 2)]))
    s.layer(snowfield(W, H, 130, 3))

    x, y = 168, 4
    wings = {side: [cast.drake_wing(p, side) for p in ("up", "mid", "down", "mid")] for side in (False, True)}
    drake = s.frames(wings[False], 1.2, x, y) + paths(cast.drake_body().im, x, y) + s.frames(wings[True], 1.2, x, y)
    # the breath leaves the mouth at (12, 27) on the drake and (80, 4) on its own canvas
    for i, (shot, windows_) in enumerate(((cast.fire(.35, 1), ((52, 56), (84, 88))),
                                          (cast.fire(1.0, 2), ((56, 60), (64, 68), (72, 76), (80, 84))),
                                          (cast.fire(.93, 5), ((60, 64), (68, 72), (76, 80))))):
        drake += s.show("fire%d" % i, paths(shot.im, x + 12 - 80, y + 27 - 4), windows_, 7)
    s.add(s.move("hover", drake, ((0, 0, 1), (25, 0, 0), (50, 0, -2), (75, 0, -1), (100, 0, 1)), 1.2))

    flock = [cast.raven(p) for p in ("up", "mid", "down", "mid")]
    for i, (ry, seconds, delay) in enumerate(((70, 19, 4), (86, 23, 12), (77, 29, 23))):
        s.add(s.move("flock%d" % i, s.frames(flock, .7, 0, ry, i * .17), ((0, 290, 0), (100, -20, -10)),
                     seconds, 310, delay))

    walk, glow = [cast.revenant(0), cast.revenant(1)], cast.revenant_glow()
    for i in range(3):
        body = s.frames(walk, .9, 0, 100, i * .3) + s.pulse(paths(glow.im, 0, 100), 1.7, .3, i * .5)
        s.add(s.move("march%d" % i, body, ((0, -40, 0), (100, 290, 0)), 54, 330, (10, 17, 40)[i]))

    s.add(cast.falling(s, "snowfar", cast.snowfall(W, H, 140, 2, "#9fb4dc"), 24))
    s.add(cast.falling(s, "snownear", cast.snowfall(W, H, 26, 8, "#ffffff", True), 13))
    words = Layer(W, H)
    wide = words.text(13, 14, NAME, TITLE, "#f8faff", spacing=1, outline=INK, fade="#a9c4ec")
    words.rect(13, 36, wide, 1, GOLD)
    words.poly([(13 + wide // 2, 33), (16 + wide // 2, 36), (13 + wide // 2, 39), (10 + wide // 2, 36)], "#f4c56c")
    words.text(13, 43, ROLE, CAPS, "#f4c56c", outline=INK)
    words.text(13, 54, TAGLINE, BODY, "#dbe6fb", outline=INK)
    s.layer(words)
    border(s)
    s.save("hero.svg")


# ---------------------------------------------------------------- footer: the only two candles
def footer():
    W, H = 282, 80
    s = Scene(W, H, "%s. Pixel art: a drake asleep in the snow and a wolf howling at the moon." % FAREWELL)
    s.layer(cast.sky(W, H, [(0, "#080b1a"), (20, "#0d1328"), (40, "#16223f"), (56, "#253761")]))
    stars(s, 60, 48, 9)
    s.layer(cast.moon(19), 4, 8)
    s.layer(cast.ridge(W, H, [(0, 66), (40, 58), (70, 68), (104, 46), (134, 66), (170, 50), (200, 66), (240, 40),
                              (281, 62)], 5, "#1d2a4a", "#8398c2", "#506390", 7))
    woods, rnd = Layer(W, H), random.Random(31)
    for x in (66, 75, 84, 93, 112, 120, 158, 168, 268, 276):
        cast.pine(woods, x, 70 + rnd.randrange(3), rnd.randrange(14, 28))
    s.layer(woods)
    s.layer(snowfield(W, H, 68, 2))
    rock = Layer(W, H)
    rock.poly([(4, 76), (10, 61), (22, 54), (42, 55), (50, 63), (56, 76)], "#111932")
    rock.line([(10, 61), (22, 54), (42, 55), (50, 63)], "#dde8fa", 2)
    s.layer(rock)
    s.layer(cast.wolf(), 18, 25)

    s.layer(cast.sleeper(), 166, 28)
    puffs = [cast.smoke(i) for i in range(4)]
    s.add(s.frames(puffs, 2.8, 163, 47))

    for i, (x, height) in enumerate(((133, 13), (144, 9))):
        top = 72 - (height + 7)
        halo = Layer(W, H)
        for hx in range(x - 8, x + 17):
            for hy in range(top - 9, top + 14):
                d = math.hypot(hx - (x + 4), hy - (top + 4))
                if d < 12:
                    halo.dither(hx, hy, 1, 1, "#d98a45", 5 if d < 7 else 2)
        s.add(s.pulse(paths(halo.im), 1.3, .45, i * .4))
        s.add(s.frames([cast.candle(height, k) for k in range(3)], .45, x, top, i * .2))

    s.add(cast.falling(s, "snowfar", cast.snowfall(W, H, 70, 14, "#9fb4dc"), 14))
    s.add(cast.falling(s, "snownear", cast.snowfall(W, H, 12, 3, "#ffffff", True), 8))
    words = Layer(W, H)
    words.text(170, 10, FAREWELL, HEAD, "#f6f9ff", outline=INK, align="center", fade="#a9c4ec")
    assert 170 - text_width(FAREWELL, HEAD) // 2 > 60, "farewell runs into the wolf"
    s.layer(words)
    border(s)
    s.save("footer.svg")


# ---------------------------------------------------------------- section headers
def header(name, title, icon):
    W, H = 282, 23
    s = Scene(W, H, title)
    g = Layer(W, H)
    half = text_width(title, HEAD, 1) // 2 + 27
    left, right = W // 2 - half, W // 2 + half
    for x0, x1 in ((8, left - 6), (right + 6, W - 8)):
        g.rect(x0, 10, x1 - x0, 1, "#7688b8")
        g.rect(x0, 11, x1 - x0, 1, "#39486f")
    for x in (8, left - 6, right + 6, W - 9):
        g.poly([(x, 8), (x + 2, 10), (x, 13), (x - 2, 10)], "#8ea0cc")
    g.poly([(left, 11), (left + 9, 1), (right - 9, 1), (right, 11), (right - 9, 21), (left + 9, 21)], GOLD)
    g.poly([(left + 2, 11), (left + 10, 2), (right - 10, 2), (right - 2, 11), (right - 10, 20), (left + 10, 20)],
           "#141d36")
    g.text(W // 2, 5, title, HEAD, "#f5e9c8", spacing=1, outline=INK, align="center")
    for x in (left + 8, right - 21):
        g.sprite(x, 5, ICONS[icon], BRASS)
    s.layer(g)
    s.save(name)


# ---------------------------------------------------------------- armoury (toolbox)
def armoury():
    groups = (
        ("TONGUES", "languages", "quill", "#1d2c52", "#263966",
         ("Python", "JavaScript", "TypeScript", "C++", "C#", "SQL")),
        ("FORGE", "frameworks", "anvil", "#471d2b", "#5c2737",
         ("React", "Node.js", "Express", "Tailwind", ".NET", "Flutter")),
        ("VAULTS", "data & cloud", "key", "#16382f", "#1e4a3e",
         ("MySQL", "MongoDB", "Azure", "Power Platform", "Hugging Face", "PyTorch")),
    )
    W, H = 282, 127
    s = Scene(W, H, ". ".join("%s: %s" % (sub.capitalize(), ", ".join(items)) for _, sub, _, _, _, items in groups))
    for i, (head, sub, icon, dark, light, items) in enumerate(groups):
        g = Layer(84, H)
        g.poly([(3, 6), (80, 6), (80, H - 2), (42, H - 13), (3, H - 2)], INK)
        g.poly([(4, 6), (79, 6), (79, H - 4), (42, H - 14), (4, H - 4)], dark)
        for x in range(10, 74, 16):
            g.rect(x, 7, 6, H - 21, light)
            g.dither(x + 6, 7, 2, H - 21, light, 8)
        g.line([(6, 9), (77, 9), (77, H - 7), (42, H - 17), (6, H - 7), (6, 9)], GOLD)
        g.rect(1, 3, 82, 3, "#7a86a8")
        g.rect(1, 3, 82, 1, "#c2cbe4")
        for x in (0, 80):
            g.rect(x, 2, 4, 5, GOLD)
            g.dot(x + 1, 3, "#ffe6a6")
        g.sprite(36, 12, ICONS[icon], BRASS)
        g.text(42, 28, head, CAPS, "#ffd98a", outline=INK, align="center")
        g.text(42, 38, sub, BODY, "#a9c4ec", align="center")
        g.rect(26, 46, 33, 1, GOLD)
        g.poly([(42, 44), (44, 46), (42, 48), (40, 46)], GOLD)
        for j, item in enumerate(items):
            g.text(42, 53 + j * 9, item, BODY, "#f2f5ff", align="center")
        s.layer(g, 8 + i * 91, 0)
    s.save("toolbox.svg")


# ---------------------------------------------------------------- deeds (projects)
def work(name, title, line, tags, icon, honour=None):
    W, H = 264, 39
    s = Scene(W, H, "%s: %s Built with %s. Select to unfold." % (title.title(), line, ", ".join(tags)))
    g = Layer(W, H)
    g.rect(1, 6, 262, 32, INK)
    g.rect(2, 7, 260, 30, "#4a5b86")
    g.rect(3, 8, 258, 28, "#151f3a")
    g.dither(3, 8, 258, 28, "#1b2749", 3)
    g.rect(3, 34, 258, 2, "#101830")
    g.rect(7, 12, 23, 21, GOLD)
    g.rect(8, 13, 21, 19, "#0a1020")
    art = ICONS[icon]
    g.sprite(18 - len(art[0]) // 2, 22 - len(art) // 2, art, PALE)
    g.text(36, 13, title, CAPS, "#f1f5ff", outline=INK)
    g.text(36, 21, line, BODY, "#b9cbee")
    g.text(36, 29, "  -  ".join(tags), BODY, "#e2b96d")
    assert 36 + text_width(line, BODY) <= 252, "description too long: " + name

    rnd = random.Random(name)
    up, drip = 2, 1
    for x in range(1, 263):
        if x % 3 == 0:
            up = max(1, min(3, up + rnd.choice((-1, 0, 1))))
            drip = max(0, min(2, drip + rnd.choice((-1, 0, 1))))
        g.rect(x, 6 - up, 1, up + 1 + drip, "#eaf2fe")
        g.dot(x, 6 + drip, "#a7bae0")
    for x in rnd.sample(range(8, 252), 9):
        g.rect(x, 8, 1, rnd.randrange(2, 5), "#cfe4fb")
    if honour:
        w = text_width(honour, BODY) + 9
        g.rect(246 - w, 10, w, 9, GOLD)
        g.rect(247 - w, 11, w - 2, 7, "#8e2430")
        g.text(251 - w, 12, honour, BODY, "#ffe9bd")
    s.layer(g)
    arrow = Layer(W, H)
    arrow.sprite(248, 28, ("XX...XX", ".XX.XX.", "..XXX..", "...X..."), BRASS)
    s.add(s.move("bob", paths(arrow.im), ((0, 0, 0), (50, 0, 2), (100, 0, 0)), 1.2))
    s.save("work-%s.svg" % name)


# ---------------------------------------------------------------- button
def button():
    words = ("SEND A RAVEN", "find me on LinkedIn")
    W, H = 38 + max(text_width(words[0], CAPS), text_width(words[1], BODY)), 28
    s = Scene(W, H, "Send a raven: find me on LinkedIn")
    g = Layer(W, H)
    g.rect(0, 1, W, H - 2, INK)
    g.rect(1, 0, W - 2, H, INK)
    g.rect(1, 1, W - 2, H - 2, GOLD)
    g.rect(2, 2, W - 4, H - 4, "#141d36")
    g.ellipse(6, 5, 24, 23, "#e8eefb")
    g.ellipse(10, 9, 14, 13, "#c6d2ea")
    g.ellipse(16, 16, 20, 20, "#c6d2ea")
    g.text(31, 7, words[0], CAPS, "#f1f5ff", outline=INK)
    g.text(31, 17, words[1], BODY, "#f4c56c")
    s.layer(g)
    s.add(s.frames([cast.raven(p) for p in ("up", "mid", "down", "mid")], .9, 5, 6))
    s.save("btn-raven.svg")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    hero()
    button()
    header("title-armoury.svg", "The Armoury", "swords")
    header("title-deeds.svg", "Deeds", "shield")
    header("title-watch.svg", "The Long Watch", "raven")
    armoury()
    work("babel", "BABEL", "A two-pass AI translator: literal first, then in context.",
         ("React", "OpenAI", "Azure"), "tower", "2x WINNER")
    work("codeeditor", "CODE EDITOR", "Write and run code in the browser, in many languages.",
         ("React", "Vite", "Judge0"), "code")
    work("movie", "MOVIE TRACKER API", "A tidy API for saving and searching film picks.",
         ("C#", "ASP.NET Core"), "reel")
    work("hospital", "HOSPITAL MANAGER", "Patient and doctor logins, with appointment booking.",
         ("React", "Express", "MySQL"), "shield")
    work("hostel", "HOSTEL MANAGER", "Rooms, mess dues and complaints, with role-based logins.",
         ("React", "Express", "MongoDB"), "keep")
    work("grader", "ANSWER GRADER", "Scores written exam answers with NLP and a language model.",
         ("Python", "NLTK", "OpenAI"), "quill")
    footer()
    for f in sorted(ASSETS.glob("*.svg")):
        print("%-22s %6.1f KB" % (f.name, f.stat().st_size / 1024))
