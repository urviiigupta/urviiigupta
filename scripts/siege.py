"""Builds the siege animation from a GitHub contribution graph.

Usage: python scripts/siege.py OUT.svg [calendar.json]
Without a JSON file it asks the GitHub API, using GH_TOKEN and GH_USER.
"""
import json
import math
import os
import random
import sys
import urllib.request
from pathlib import Path

import creatures as cast
from pixel import Layer, Scene, paths

W, H = 282, 136
T = 16.0                    # seconds per loop
CELL, PITCH, GY = 4, 5, 90  # graph tiles, and the top edge of the graph
SWEEP = (1.4, 8.4)          # when the drake crosses the sky
FLIGHT = (330, -135)        # where its x starts and ends
REFREEZE = 11.2
FROST_SPEED = PITCH / .045    # the frost wave, pixels per second
WALK = 6                    # walker speed, pixels per second

# ember colours -> frost colours
FROSTED = dict(zip(
    ("#8a2b33 #d4663f #521a2c #6e2130 #a9403a #7a2b36 #e58a4c #54203a #6b293e #3b1530 #38132a #63263a #c9593c "
     "#f0a060 #ffd08a #e6a35c #a9653c #c4573b #f0e3c4 #a8917a #d8c8a6 #776455 #fff27a #ff9b2f #3a0a16 #d8434a "
     "#4a1a2e #140a14 #8e2430 #e0481f #ff8c2a #ffc94a #fff6c8").split(),
    ("#3a6aa8 #8fd8f2 #24406e #2f5890 #5a8fc8 #3a6aa8 #e3fbff #233a66 #2c4a7c #182a4c #152442 #2a4672 #bfe6fb "
     "#ffffff #e3fbff #bfd8ee #7f9bc4 #6fa8d8 #e3fbff #8fa9c8 #c8dcf0 #6a7f9c #d8ffff #2fd0ff #0d1a3a #6ad0f0 "
     "#1c2f55 #050a1a #2a4a8c #3f7fd0 #6fc3ee #a6e4fa #ffffff").split()))
FROSTED["#fff6de"] = "#ffffff"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{weekday contributionLevel}}}}}}"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
ICE = ("#24395f", "#4f7fb0", "#74b4da", "#a6ddf2", "#e3fbff")
BURN = ((0, "#fff6c8"), (.15, "#ffc94a"), (.4, "#ff8c2a"), (.75, "#e0481f"), (1.2, "#8e2430"), (1.8, "#2b1522"))
SHARDS = ((0, -12), (9, -9), (13, 0), (9, 8), (0, 11), (-9, 8), (-13, 0), (-9, -9))


def calendar(path=None):
    """Returns {(week, weekday): level}."""
    if path:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    else:
        body = json.dumps({"query": QUERY, "variables": {"login": os.environ["GH_USER"]}}).encode()
        request = urllib.request.Request("https://api.github.com/graphql", data=body,
                                         headers={"Authorization": "bearer " + os.environ["GH_TOKEN"]})
        data = json.load(urllib.request.urlopen(request, timeout=30))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {(col, day["weekday"]): LEVELS[day["contributionLevel"]]
            for col, week in enumerate(weeks) for day in week["contributionDays"]}


def pct(t):
    return t / T * 100


def flight(t):
    """The drake's x position at time t."""
    return FLIGHT[0] + (FLIGHT[1] - FLIGHT[0]) * (t - SWEEP[0]) / (SWEEP[1] - SWEEP[0])


def reached(x, offset):
    """When the fire, `offset` pixels left of the drake, gets to x."""
    return SWEEP[0] + (FLIGHT[0] - offset - x) / (FLIGHT[0] - FLIGHT[1]) * (SWEEP[1] - SWEEP[0])


def rule(scene, name, stops, timing="steps(1)"):
    """A looping animation from (seconds, css) stops; each value holds until the next by default."""
    frames = "".join("%.2f%%{%s}" % (pct(t), css) for t, css in stops)
    scene.css[name] = "@keyframes %s{%s}.%s{animation:%s %ss %s infinite}" % (name, frames, name, name, T, timing)


def once(cls, delay, content):
    """Plays a shared one-shot effect `delay` seconds into every loop."""
    return '<g class="%s" opacity="0" style="animation-delay:%.3fs">%s</g>' % (cls, delay, content)


def use(ref, x, y):
    return '<use href="#%s" x="%d" y="%d"/>' % (ref, x, y)


# ---------------------------------------------------------------- effect sprites
def flame(height, sway):
    g = Layer(11, 18)
    for frac, colour, half in ((1.0, "#e0481f", 4.6), (.76, "#ff8c2a", 3.4), (.52, "#ffc94a", 2.3), (.3, "#fff6c8", 1.3)):
        h = height * frac
        g.poly([(5 - half, 15), (5 - half * .6, 16 - h * .6), (5 + sway * frac, 17 - h), (5 + half * .5, 16 - h * .45),
                (5 + half, 15), (5, 17)], colour)
    return g


def blast(step):
    g = Layer(21, 21)
    rnd = random.Random(step)
    if step == 0:
        g.ellipse(6, 6, 14, 14, "#ffc94a")
        g.ellipse(8, 8, 12, 12, "#ffffff")
    elif step == 1:
        g.ellipse(2, 2, 18, 18, "#e0481f")
        g.ellipse(4, 4, 16, 16, "#ff8c2a")
        g.ellipse(6, 6, 14, 14, "#fff6c8")
    else:
        colours = ("#ffc94a", "#ff8c2a", "#e0481f") if step == 2 else ("#8c9abc", "#56648a", "#8c9abc")
        for _ in range(46):
            a, r = rnd.uniform(0, 6.283), rnd.uniform(6, 10)
            x, y = 10 + math.cos(a) * r, 10 + math.sin(a) * r - (step - 2) * 3
            g.rect(int(x), int(y), 2, 2, rnd.choice(colours))
    return g


def beam(height):
    """A rising spark: white-hot at the head, thinning into embers below."""
    g = Layer(7, height)
    for y in range(height):
        fade = 1 - y / height
        g.dither(1, y, 5, 1, "#ff8c2a", max(1, round(12 * fade * fade)))
        if y < height * .55:
            g.dot(3, y, "#ffffff" if y < height * .25 else "#ffd45e")
    g.rect(2, 0, 3, 3, "#fff6c8")
    return g


def fire_glow():
    g = Layer(100, 100)
    for y in range(52, 100):
        for x in range(0, 64):
            d = math.hypot(x - 31, y - 78)
            if d < 27:
                g.dither(x, y, 1, 1, "#b4522a", 6 if d < 19 else 2)
    return g


# ---------------------------------------------------------------- the scene
def backdrop(s):
    s.layer(cast.sky(W, H, [(0, "#070a17"), (20, "#0c1226"), (40, "#121b35"), (60, "#1a2848"), (78, "#24365c")]))
    cast.stars(s, 80, 70, 21)
    s.layer(cast.moon(11), 4, 3)
    s.layer(cast.ridge(W, H, [(0, 78), (30, 60), (58, 80), (92, 56), (124, 82), (160, 64), (190, 84), (226, 58),
                              (256, 80), (281, 66)], 17, "#1f2d50", "#8398c2", "#50638f", 7))
    flock = [cast.raven(p) for p in ("up", "mid", "down", "mid")]
    for i, (y, seconds, delay) in enumerate(((16, 23, 6), (40, 31, 19), (55, 27, 12))):
        s.add(s.move("flock%d" % i, s.frames(flock, .7, 0, y, i * .2), ((0, 290, 0), (100, -24, -8)), seconds, 310, delay))


def horde(s):
    """Walkers on the ice wall: each shatters when the fire arrives, then rises again."""
    out = []
    speed = (FLIGHT[0] - FLIGHT[1]) / (SWEEP[1] - SWEEP[0])
    # (start x, sprite, top, half width, fire lead, shard size)
    captains = [(x, "bg", GY - 45, 18, 24, 3) for x in (26, 118, 214)]
    soldiers = [(x, "wk", GY - 18, 7, 40, 2) for x in (2, 14, 58, 72, 92, 104, 154, 168, 188, 202, 250, 264)]
    for i, (x0, kind, top, half, lead, size) in enumerate(captains + soldiers):
        hit = (FLIGHT[0] - lead - x0 - half + speed * SWEEP[0]) / (speed + WALK)
        rise = REFREEZE + .4 + max(0, x0 + half - 8) / FROST_SPEED + (i % 3) * .08
        behind = -WALK * (T - rise)
        at = "transform:translate(%.1fpx,%dpx);opacity:%d"
        sink = 40 if kind == "bg" else 18
        rule(s, "w%d" % i, [(0, at % (0, 0, 1)), (hit, at % (WALK * hit, 0, 1)), (hit + .02, at % (WALK * hit, 0, 0)),
                            (rise, at % (behind, sink, 0)), (rise + .02, at % (behind, sink, 1)),
                            (rise + .8, at % (behind + WALK * .8, 0, 1)), (T, at % (0, 0, 1))], "linear")
        step = .9 if kind == "bg" else .7
        body = "".join('<g %sstyle="animation:f2 %ss steps(1) -%.3fs infinite">%s</g>'
                       % ('visibility="hidden" ' if k else "", step, ((2 - k) % 2) * step / 2 + i * .17,
                          use("%s%d" % (kind, k), 0, 0))
                       for k in range(2))
        out.append('<g transform="translate(%d %d)"><g class="w%d">%s</g></g>' % (x0, top, i, body))
        for k in range(len(SHARDS)):
            for level in ((12, 28) if kind == "bg" else (7,)):
                out.append(once("sh%d" % k, hit, '<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>'
                                % (x0 + WALK * hit + half, top + level, size, size, ("#e3fbff", "#8fd8f2")[k % 2])))
    s.css["f2"] = "@keyframes f2{0%{visibility:visible}50%,100%{visibility:hidden}}"
    return "".join(out)


def smoulder(s, rnd, gx, cols):
    """Smoke lifting off the ash once the drake has gone."""
    puffs = s.frames([cast.smoke(1), cast.smoke(2)], .5)
    rule(s, "fume", [(0, "transform:translate(0,0);opacity:1"), (2.2, "transform:translate(3px,-22px);opacity:.2"),
                     (2.21, "opacity:0"), (T, "opacity:0")], "linear")
    return "".join(once("fume", 7.6 + rnd.random() * 1.6, '<g transform="translate(%d %d)">%s</g>'
                        % (gx + col * PITCH - 6, GY - 14 + rnd.randrange(12), puffs))
                   for col in rnd.sample(range(cols), 14))


def ice_drake(s, gx):
    """The drake's frozen twin: flies the other way and freezes the wall again."""
    def frost(layer):
        return cast.recolour(layer, FROSTED).flipped()

    wings = {near: [frost(cast.drake_wing(p, near)) for p in ("up", "mid", "down", "mid")] for near in (False, True)}
    breath = [frost(cast.fire(1.2, seed, 100)) for seed in (3, 6, 11)]
    mouth = cast.DW - 13                      # the mirrored mouth
    start, end = REFREEZE - .6, T - .2
    lead = mouth + 53                         # its breath lands this far ahead of it
    x0, x1 = (gx - lead + FROST_SPEED * (when - REFREEZE) for when in (start, end))
    at = "transform:translate(%dpx,0);opacity:%d"
    rule(s, "glide", [(0, at % (x0, 0)), (start, at % (x0, 1)), (end, at % (x1, 1)), (end + .02, at % (x1, 0)),
                      (T, at % (x1, 0))], "linear")
    rule(s, "chill", [(0, "opacity:0"), (REFREEZE - .25, "opacity:1"), (REFREEZE + 2.7, "opacity:0"), (T, "opacity:0")])
    body = (s.frames(wings[False], .9) + paths(frost(cast.drake_body()).im) + s.frames(wings[True], .9)
            + '<g class="chill" opacity="0">%s</g>' % s.frames(breath, .27, mouth - 3, 23))
    bob = s.move("hover", body, ((0, 0, 1), (25, 0, 0), (50, 0, -2), (75, 0, -1), (100, 0, 1)), 1.0)
    return '<g transform="translate(0 2)"><g class="glide" opacity="0">%s</g></g>' % bob


def build(days):
    cols = max(c for c, _ in days) + 1
    gx = (W - (cols * PITCH - 1)) // 2
    active = sorted(k for k, level in days.items() if level)
    s = Scene(W, H, "Pixel art: an ember drake sets my contribution graph ablaze as ice walkers shatter, "
                    "until a frost drake freezes it over again.")
    rnd = random.Random(5)

    for k, (dx, dy) in enumerate(SHARDS):
        rule(s, "sh%d" % k, [(0, "transform:translate(0,0);opacity:1"),
                             (.65, "transform:translate(%dpx,%dpx);opacity:1" % (dx, dy)),
                             (.66, "opacity:0"), (T, "opacity:0")], "linear")
    for name, seconds in (("flare", 1.15), ("pop", .13)):
        rule(s, name, [(0, "opacity:1"), (seconds, "opacity:0"), (T, "opacity:0")])
    rule(s, "rise", [(0, "transform:translate(0,0);opacity:1"), (.45, "transform:translate(0,-52px);opacity:1"),
                     (.46, "opacity:0"), (T, "opacity:0")], "linear")
    for k, (dx, dy) in enumerate(SHARDS):
        rule(s, "fw%d" % k, [(0, "transform:translate(0,0);opacity:1"),
                             (.45, "transform:translate(%dpx,%dpx);opacity:1" % (dx * 2, dy * 2)),
                             (1.0, "transform:translate(%dpx,%dpx);opacity:0" % (dx * 5 // 2, dy * 5 // 2 + 9)),
                             (T, "opacity:0")], "linear")

    flames = [flame(16, -2), flame(13, 1), flame(15, 3)]
    sprites = {"fl%d" % i: f for i, f in enumerate(flames)}
    sprites.update({"bl%d" % i: blast(i) for i in range(4)})
    for step_ in (0, 1):
        big = cast.revenant(step_)
        big.paste(cast.revenant_glow())
        sprites.update({"wk%d" % step_: cast.walker(step_), "bg%d" % step_: big})
    sprites["ray"] = beam(30)
    s.add("<defs>%s</defs>" % "".join('<g id="%s">%s</g>' % (k, paths(v.im)) for k, v in sprites.items()))
    backdrop(s)

    # ------------------------------------------------ everything that shakes
    scene = [horde(s)]
    frame = Layer(W, H)
    x0, x1 = gx - 4, gx + cols * PITCH + 3
    frame.rect(x0, GY - 4, x1 - x0, 7 * PITCH + 7, "#060914")
    frame.rect(x0 + 1, GY - 3, x1 - x0 - 2, 7 * PITCH + 5, "#5d77ab")
    frame.rect(x0 + 2, GY - 2, x1 - x0 - 4, 7 * PITCH + 3, "#0c1230")
    up = 2
    for x in range(x0, x1):
        if x % 3 == 0:
            up = max(1, min(3, up + rnd.choice((-1, 0, 1))))
        frame.rect(x, GY - 3 - up, 1, up, "#eaf2fe")
    scene.append(paths(frame.im))

    embers, gold_tiles = [], []
    for col in range(cols):
        x = gx + col * PITCH
        lit = reached(x + 2, 53)
        frost = REFREEZE + col * .045
        burn = [(lit + t, "fill:" + c) for t, c in BURN]
        rule(s, "c%d" % col, [(0, "fill:" + ICE[0])] + burn +
             [(frost, "fill:#bfe6fb"), (frost + .2, "fill:" + ICE[0]), (T, "fill:" + ICE[0])])
        for day in range(7):
            if (col, day) not in days:
                continue
            y, level = GY + day * PITCH, days[(col, day)]
            cls = "c%d" % col
            if level:
                cls = "g%d_%d" % (col, level)
                stops = [(0, "fill:" + ICE[level]), (lit, "fill:#ffffff"), (lit + .2, "fill:#fff6c8"),
                         (lit + .6, "fill:#ffc94a")]
                t, k = lit + 1.0, 0
                while t < frost - .1:
                    stops.append((t, "fill:" + ("#ffe27a", "#ffab30")[k % 2]))
                    t, k = t + .35, k + 1
                rule(s, cls, stops + [(frost, "fill:#bfe6fb"), (frost + .2, "fill:" + ICE[level]), (T, "fill:" + ICE[level])])
                gold_tiles.append((x, y, lit))
            elif rnd.random() < .09:
                rule(s, "e%d_%d" % (col, day), [(0, "opacity:0"), (lit + 1.8, "opacity:1"), (frost, "opacity:0"),
                                                (T, "opacity:0")])
                dot = '<rect x="%d" y="%d" width="2" height="2" fill="%s"/>' % (x + 1, y + 1, rnd.choice(("#ff8c2a", "#e0481f")))
                embers.append('<g class="e%d_%d" opacity="0">%s</g>' % (col, day, s.pulse(dot, .9, .2, rnd.random())))
            scene.append('<rect class="%s" x="%d" y="%d" width="%d" height="%d" fill="%s"/>'
                         % (cls, x, y, CELL, CELL, ICE[level]))
        if col % 2 == 0:
            tongues = "".join('<g %sstyle="animation:f3 .3s steps(1) -%.2fs infinite">%s</g>'
                              % ('visibility="hidden" ' if k else "", ((3 - k) % 3) * .1 + col * .03,
                                 use("fl%d" % ((col // 2 + k) % 3), x - 3, GY + (col * 7 % 11) - 9))
                              for k in range(3))
            embers.append(once("flare", lit, tongues))
    scene += embers
    s.css.setdefault("f3", "@keyframes f3{0%{visibility:visible}33.33%,100%{visibility:hidden}}")

    # explosions on the days with commits, capped so a busy year stays light
    step = max(1, math.ceil(len(gold_tiles) / 20))
    for x, y, lit in gold_tiles[::step]:
        scene += [once("pop", lit + k * .13, use("bl%d" % k, x - 8, y - 8)) for k in range(4)]

    shake = [(0, "transform:translate(0,0)")]
    t, k = reached(W - 10, 53), 0
    while t < reached(10, 53) + .3:
        shake.append((t, "transform:translate(%dpx,%dpx)" % ((1, 0), (-1, 1), (0, -1), (1, 1))[k % 4]))
        t, k = t + .09, k + 1
    rule(s, "quake", shake + [(t, "transform:translate(0,0)"), (T, "transform:translate(0,0)")])
    s.add('<g class="quake">%s</g>' % "".join(scene))

    # ------------------------------------------------ finale: commit days go off like fireworks
    s.add(smoulder(s, rnd, gx, cols))
    picks = gold_tiles[::max(1, math.ceil(len(gold_tiles) / 12))] or [(gx + c * PITCH, GY + 10, 0) for c in (6, 18, 31, 44)]
    order = list(range(len(picks)))
    rnd.shuffle(order)
    colours = ("#fff6c8", "#ffc94a", "#ff8c2a", "#ff5d73", "#8ffcff")
    for n, i in enumerate(order):
        x, y, _ = picks[i]
        when, lift = 7.0 + n * min(.3, 2.8 / len(picks)), (n % 3) * 9
        peak = y - 52 - lift
        s.add(once("rise", when, use("ray", x - 1, y - lift)))
        s.add(*[once("pop", when + .45 + k * .13, use("bl%d" % k, x - 8, peak - 8)) for k in range(4)])
        s.add(*[once("fw%d" % k, when + .5, '<rect x="%d" y="%d" width="2" height="2" fill="%s"/>'
                     % (x + 1, peak + 1, colours[(n + k % 2) % len(colours)])) for k in range(len(SHARDS))])

    ground = cast.snowfield(W, H, 129, 2)
    for x, h in ((3, 17), (11, 12), (270, 13), (278, 19)):
        cast.pine(ground, x, 132, h)
    s.layer(ground)

    # ------------------------------------------------ the drake, strafing right to left
    rest = 150
    wings = {near: [cast.drake_wing(p, near) for p in ("up", "mid", "down", "mid")] for near in (False, True)}
    breath = [cast.fire(1.2, seed, 100) for seed in (2, 5, 9)]
    on, off = reached(W - 4, 53) - .15, reached(gx, 53) + 1.0
    rule(s, "breath", [(0, "opacity:0"), (on, "opacity:1"), (off, "opacity:0"), (T, "opacity:0")])
    drake = (s.frames(wings[False], .9) + paths(cast.drake_body().im) + s.frames(wings[True], .9)
             + '<g class="breath" opacity="0">%s%s</g>' % (paths(fire_glow().im, -84, 23), s.frames(breath, .27, -84, 23)))
    at = "transform:translate(%dpx,0)"
    s.css["strafe"] = ("@keyframes strafe{0%%{%s}%.2f%%{%s}%.2f%%{%s;animation-timing-function:steps(1)}100%%{%s}}"
                       ".strafe{animation:strafe %ss linear infinite}"
                       % (at % (FLIGHT[0] - rest), pct(SWEEP[0]), at % (FLIGHT[0] - rest), pct(SWEEP[1]),
                          at % (FLIGHT[1] - rest), at % (FLIGHT[0] - rest), T))
    hover = s.move("hover", drake, ((0, 0, 1), (25, 0, 0), (50, 0, -2), (75, 0, -1), (100, 0, 1)), 1.0)
    s.add('<g transform="translate(%d 2)"><g class="strafe">%s</g></g>' % (rest, hover))
    s.add(ice_drake(s, gx))

    # ------------------------------------------------ weather and light
    flash = Layer(W, H)
    flash.dither(0, 0, W, H, "#ff8c2a", 4)
    s.add(s.show("flash", paths(flash.im), ((pct(on), pct(on) + .6), (pct(on) + 1.1, pct(on) + 1.5)), T))
    s.add(cast.falling(s, "snowfar", cast.snowfall(W, H, 120, 4, "#9fb4dc"), 22))
    s.add(cast.falling(s, "snownear", cast.snowfall(W, H, 22, 6, "#ffffff", True), 12))
    rule(s, "storm", [(0, "opacity:0"), (REFREEZE - .5, "opacity:1"), (REFREEZE + 3, "opacity:0"), (T, "opacity:0")])
    s.add('<g class="storm" opacity="0">%s</g>' % cast.falling(s, "gale", cast.snowfall(W, H, 230, 13, "#dfe8ff"), 5))
    cast.border(s)
    return s


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    build(calendar(sys.argv[2] if len(sys.argv) > 2 else None)).save(out)
    print("%s %.1f KB" % (out.name, out.stat().st_size / 1024))
