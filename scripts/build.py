"""Builds the animated SVGs used by the profile README.

Edit the text below, then run:  pip install fonttools && python scripts/build.py
"""
import base64
import re
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ASSETS = Path(__file__).resolve().parent.parent / "assets"

INK = "#4a3570"
PINK, ROSE, LILAC, SKY = "#ffc8dd", "#ff7eb0", "#cdb4ff", "#bde0fe"
MINT, BUTTER, PEACH, CREAM = "#c9f2c7", "#fff3b0", "#ffd6a5", "#fff9f4"

# ---------------------------------------------------------------- fonts
# Fonts are embedded because SVGs shown as images cannot load web fonts.
FONT_SPECS = {
    "bold": ("Fredoka", 600, "'Segoe UI',sans-serif"),
    "soft": ("Fredoka", 500, "'Segoe UI',sans-serif"),
    "hand": ("Gaegu", 700, "'Comic Sans MS',cursive"),
    "code": ("Fira Code", 500, "Consolas,monospace"),
}
CHARSET = "".join(map(chr, range(32, 127))) + "’·×→…"
_cache = {}


def font_bytes(key):
    if key not in _cache:
        family, weight, _ = FONT_SPECS[key]
        url = ("https://fonts.googleapis.com/css2?family=%s:wght@%d&text=%s"
               % (family.replace(" ", "+"), weight, urllib.parse.quote(CHARSET)))
        css = urllib.request.urlopen(url).read().decode()
        src = re.search(r"url\((https://[^)]+)\)", css).group(1)
        data = urllib.request.urlopen(src).read()
        font = TTFont(BytesIO(data))
        _cache[key] = (data, font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm)
    return _cache[key]


def width(text, key, size):
    _, cmap, hmtx, upm = font_bytes(key)
    total = 0.0
    for ch in text:
        if ord(ch) in cmap:
            total += hmtx[cmap[ord(ch)]][0] / upm * size
        elif ord(ch) != 0xFE0F:
            total += size * 1.3  # emoji
    return total


def font_face(key, chars):
    data, *_ = font_bytes(key)
    font = TTFont(BytesIO(data))
    opts = subset.Options()
    opts.layout_features = ["kern"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)) + " ")
    sub.subset(font)
    out = BytesIO()
    font.save(out)
    b64 = base64.b64encode(out.getvalue()).decode()
    return ("@font-face{font-family:'%s';src:url(data:font/ttf;base64,%s)}"
            ".%s{font-family:'%s',%s;font-variant-ligatures:none}"
            % (key, b64, key, key, FONT_SPECS[key][2]))


# ---------------------------------------------------------------- canvas
class Svg:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.css, self.defs, self.body, self.used = [], [], [], {}

    def use(self, key, text):
        self.used.setdefault(key, set()).update(text)

    def text(self, x, y, s, key="soft", size=16, fill=INK, extra=""):
        self.use(key, s)
        return ('<text x="%.1f" y="%.1f" class="%s" font-size="%s" fill="%s" %s>%s</text>'
                % (x, y, key, size, fill, extra, escape(s)))

    def add(self, *parts):
        self.body.extend(parts)

    def save(self, name):
        faces = "".join(font_face(k, v) for k, v in self.used.items())
        reduce = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
               'role="img" aria-label="%s"><title>%s</title><style>%s%s%s</style><defs>%s</defs>%s</svg>'
               % (self.w, self.h, self.w, self.h, escape(self.label), escape(self.label),
                  faces, "".join(self.css), reduce, "".join(self.defs), "".join(self.body)))
        (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- shapes
SPARKLE = "M0,-10C1.2,-3 3,-1.2 10,0C3,1.2 1.2,3 0,10C-1.2,3 -3,1.2 -10,0C-3,-1.2 -1.2,-3 0,-10Z"
HEART = "M0,7C-3,4 -11,-1 -11,-6C-11,-12 -3,-13 0,-7C3,-13 11,-12 11,-6C11,-1 3,4 0,7Z"

TWINKLE = ("@keyframes tw{0%,100%{transform:scale(.35) rotate(0);opacity:.35}"
           "50%{transform:scale(1) rotate(45deg);opacity:1}}.tw{animation:tw 2.4s ease-in-out infinite}")
BEAT = ("@keyframes beat{0%,40%,100%{transform:scale(1)}20%{transform:scale(1.3)}}"
        ".beat{animation:beat 1.4s ease-in-out infinite}")


def sparkle(x, y, s=1.0, delay=0.0, fill="#fff"):
    return ('<g transform="translate(%s %s) scale(%s)"><path class="tw" style="animation-delay:-%ss" '
            'd="%s" fill="%s"/></g>' % (x, y, s, delay, SPARKLE, fill))


def heart(x, y, s=1.0, fill=ROSE, cls="beat"):
    return ('<g transform="translate(%s %s) scale(%s)"><path class="%s" d="%s" fill="%s"/></g>'
            % (x, y, s, cls, HEART, fill))


def flower(x, y, petal, s=1.0):
    petals = "".join('<circle cx="0" cy="-8" r="6.5" transform="rotate(%d)"/>' % a for a in range(0, 360, 72))
    return ('<g transform="translate(%s %s) scale(%s)"><g fill="%s">%s</g>'
            '<circle r="4.5" fill="#ffd166"/></g>' % (x, y, s, petal, petals))


def cloud(fill="#fff", opacity=1.0):
    return ('<g fill="%s" opacity="%s"><circle cx="-34" cy="6" r="18"/><circle cx="-8" cy="-6" r="26"/>'
            '<circle cx="24" cy="0" r="22"/><circle cx="44" cy="10" r="14"/>'
            '<rect x="-52" y="4" width="110" height="22" rx="11"/></g>' % (fill, opacity))


# ---------------------------------------------------------------- hero
def cat():
    line = 'stroke="%s" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"' % INK
    fur = "#fffaf3"
    tail = "M38 112C96 122 116 74 92 46"
    out = []
    out.append('<g><animateTransform attributeName="transform" type="rotate" dur="2.6s" repeatCount="indefinite" '
               'values="-5 38 112;9 38 112;-5 38 112" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1"/>'
               '<path d="%s" fill="none" stroke="%s" stroke-width="21" stroke-linecap="round"/>'
               '<path d="%s" fill="none" stroke="#ffc9a3" stroke-width="15" stroke-linecap="round"/></g>'
               % (tail, INK, tail))
    out.append('<path d="M-38 30C-60 60-62 112-40 124L40 124C62 112 60 60 38 30Z" fill="%s" %s/>' % (fur, line))
    # ears, head, patch
    out.append('<path d="M-50-12L-46-60Q-43-66-36-61L-10-42Z" fill="%s" %s/>' % (fur, line))
    out.append('<path d="M50-12L46-60Q43-66 36-61L10-42Z" fill="#ffc9a3" %s/>' % line)
    out.append('<path d="M-43-24L-40-51L-21-39Z M43-24L40-51L21-39Z" fill="#ffb3cc"/>')
    out.append('<ellipse rx="55" ry="46" fill="%s" %s/>' % (fur, line))
    out.append('<path d="M12-43C36-43 51-29 53-9C38-10 18-21 12-43Z" fill="#ffc9a3"/>')
    # face
    for x in (-22, 22):
        out.append('<g class="blink"><ellipse cx="%d" cy="2" rx="7" ry="9" fill="#35234f"/>'
                   '<circle cx="%d" cy="-1.5" r="2.8" fill="#fff"/><circle cx="%d" cy="6" r="1.3" fill="#fff"/></g>'
                   % (x, x + 2, x - 2.5))
    out.append('<ellipse cx="-36" cy="17" rx="9" ry="5.5" fill="#ff8fb8" opacity=".6"/>'
               '<ellipse cx="36" cy="17" rx="9" ry="5.5" fill="#ff8fb8" opacity=".6"/>')
    out.append('<path d="M-4.5 11L4.5 11L0 16Z" fill="%s"/>' % ROSE)
    out.append('<path d="M-10 20Q-5 27 0 19Q5 27 10 20" fill="none" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>' % INK)
    out.append('<path d="M-45 9L-70 4M-45 18L-70 21M45 9L70 4M45 18L70 21" stroke="%s" stroke-width="2" stroke-linecap="round" opacity=".6"/>' % INK)
    # bow
    out.append('<g transform="translate(-34 -42) rotate(-18)" %s fill="%s"><path d="M0 0L-18-11Q-23 0-18 11Z"/>'
               '<path d="M0 0L18-11Q23 0 18 11Z"/><circle r="6"/></g>' % (line.replace('width="3"', 'width="2.4"'), ROSE))
    # laptop
    out.append('<rect x="-45" y="62" width="90" height="58" rx="9" fill="#d9c8ff" %s/>' % line)
    out.append(heart(0, 92, 1.25))
    out.append('<path d="M-58 119H58L52 129H-52Z" fill="#b79cf5" %s/>' % line)
    for x, d in ((-53, 0), (53, .18)):
        out.append('<ellipse class="tap" style="animation-delay:-%ss" cx="%d" cy="112" rx="13" ry="10" fill="%s" %s/>'
                   % (d, x, fur, line))
    return "".join(out)


def typewriter(svg, x, y, phrases, size=19, slot=3.4):
    """Types each phrase one character at a time, then erases it, looping."""
    total = slot * len(phrases)
    cw = width("m", "code", size)
    cur_t, cur_x = [0], [x]
    for i, phrase in enumerate(phrases):
        start, n = i * slot, len(phrase)
        steps = [(start + 1.2 * k / n, k) for k in range(n + 1)]
        steps += [(start + slot - .7 + .6 * (n - k) / n, k) for k in range(n - 1, -1, -1)]
        if i:
            steps.insert(0, (0, 0))
        times = ";".join("%.4f" % (t / total) for t, _ in steps)
        widths = ";".join("%.1f" % (k * cw) for _, k in steps)
        svg.defs.append(
            '<clipPath id="tw%d"><rect x="%s" y="%s" height="%s" width="0"><animate attributeName="width" '
            'calcMode="discrete" dur="%ss" repeatCount="indefinite" keyTimes="%s" values="%s"/></rect></clipPath>'
            % (i, x, y - size, size * 1.5, total, times, widths))
        svg.add(svg.text(x, y, phrase, "code", size, INK, 'clip-path="url(#tw%d)"' % i))
        for t, k in steps[1:] if i else steps:
            cur_t.append(t / total)
            cur_x.append(x + k * cw)
    pairs = sorted(dict(zip(cur_t, cur_x)).items())
    svg.add('<rect class="caret" y="%s" width="9" height="%s" rx="2" fill="%s">'
            '<animate attributeName="x" calcMode="discrete" dur="%ss" repeatCount="indefinite" keyTimes="%s" values="%s"/></rect>'
            % (y - size + 2, size + 4, ROSE, total,
               ";".join("%.4f" % t for t, _ in pairs), ";".join("%.1f" % (v + 2) for _, v in pairs)))


def chip(svg, x, y, label, fill="#ffffff", size=17):
    w = width(label, "soft", size) + 28
    svg.add('<rect x="%.1f" y="%d" width="%.1f" height="34" rx="17" fill="%s" opacity=".88"/>' % (x, y, w, fill),
            svg.text(x + 14, y + 23, label, "soft", size))
    return x + w + 10


def hero():
    s = Svg(850, 370, "Hi, I'm Urvi Gupta, Consultant at Microsoft. Full-stack developer and AI tinkerer from Delhi. "
                      "CSE at Shiv Nadar, class of 2026, and two-time hackathon winner.")
    s.css += [TWINKLE, BEAT,
              "@keyframes drift{from{transform:translateX(-140px)}to{transform:translateX(990px)}}"
              ".drift{animation:drift 46s linear infinite}"
              "@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}"
              ".float{animation:float 4.5s ease-in-out infinite}"
              "@keyframes wave{0%,40%,100%{transform:translateY(0)}20%{transform:translateY(-13px)}}"
              ".wave{animation:wave 3s ease-in-out infinite}"
              "@keyframes blink{0%,91%,100%{transform:scaleY(1)}94%{transform:scaleY(.08)}}"
              ".blink{animation:blink 4s infinite;transform-box:fill-box;transform-origin:center}"
              "@keyframes tap{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}"
              ".tap{animation:tap .36s ease-in-out infinite}"
              "@keyframes rise{0%{transform:translateY(20px);opacity:0}20%{opacity:1}100%{transform:translateY(-90px);opacity:0}}"
              ".rise{animation:rise 4s ease-out infinite;opacity:0}"
              "@keyframes hi{0%,60%,100%{transform:rotate(0)}10%,30%{transform:rotate(18deg)}20%,40%{transform:rotate(-8deg)}}"
              ".hi{animation:hi 2.8s ease-in-out infinite}"
              "@keyframes blinkc{50%{opacity:0}}.caret{animation:blinkc .9s steps(1) infinite}"]
    s.defs.append('<linearGradient id="sky" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#a995f2"/>'
                  '<stop offset=".55" stop-color="#f3aed8"/><stop offset="1" stop-color="#ffd3b0"/></linearGradient>'
                  '<radialGradient id="glow"><stop offset="0" stop-color="#fff6c2" stop-opacity=".9"/>'
                  '<stop offset="1" stop-color="#fff6c2" stop-opacity="0"/></radialGradient>'
                  '<mask id="crescent"><circle r="32" fill="#fff"/><circle cx="15" cy="-9" r="28" fill="#000"/></mask>'
                  '<clipPath id="frame"><rect width="850" height="370" rx="30"/></clipPath>')
    s.add('<g clip-path="url(#frame)"><rect width="850" height="370" fill="url(#sky)"/>')
    s.add('<g transform="translate(786 62)"><circle r="62" fill="url(#glow)"/>'
          '<circle r="32" fill="#fff3b0" mask="url(#crescent)"/></g>')
    for y, scale, op, delay in ((46, .75, .5, 8), (290, 1.1, .35, 30), (130, .5, .4, 41)):
        s.add('<g transform="translate(0 %d) scale(%s)"><g class="drift" style="animation-delay:-%ds">%s</g></g>'
              % (y, scale, delay, cloud("#fff", op)))
    for i, (x, y, sc) in enumerate([(30, 34, .9), (262, 36, .6), (420, 66, 1.1), (505, 34, .7), (584, 98, .9),
                                    (716, 34, .6), (822, 160, 1), (486, 232, .8), (806, 292, .6), (22, 214, .6),
                                    (330, 112, .5)]):
        s.add(sparkle(x, y, sc, round(i * .53 % 2.4, 2)))
    for i in range(34):
        s.add('<g transform="translate(%d %d)"><circle class="tw" style="animation-delay:-%.1fs" r="1.8" fill="#fff"/></g>'
              % ((i * 137) % 840 + 5, (i * 71) % 190 + 10, i * .37 % 2.4))
    s.add('<path d="M0 340Q60 312 130 336T290 334T450 340T610 330T760 338T850 326V370H0Z" fill="#fff" opacity=".45"/>')

    shadow = 'opacity=".35"'
    hello = "hii there! i'm"  # ASCII apostrophe: Gaegu's curly one is full-width
    s.add(s.text(50, 66, hello, "hand", 34, INK, shadow), s.text(48, 64, hello, "hand", 34, "#fff"))
    hx = 48 + width(hello, "hand", 34) + 22
    s.add('<g transform="translate(%.1f 66)"><g class="hi">'
          '<text y="-2" x="-14" font-size="28">👋</text></g></g>' % hx)
    x = 46.0
    for i, ch in enumerate("Urvi Gupta"):
        if ch != " ":
            s.add('<g class="wave" style="animation-delay:%.2fs">%s%s</g>'
                  % (i * .1, s.text(x + 4, 146, ch, "bold", 76, INK, shadow), s.text(x, 141, ch, "bold", 76, "#fff")))
        x += width(ch, "bold", 76)
    role = "💼 Consultant @ Microsoft"
    s.add('<rect x="44" y="160" width="%.1f" height="38" rx="19" fill="%s"/>' % (width(role, "bold", 20) + 36, INK),
          s.text(62, 186, role, "bold", 20, "#fff"))
    s.add('<rect x="44" y="210" width="420" height="44" rx="22" fill="#fff" opacity=".85"/>')
    s.add(s.text(62, 239, "~$", "code", 19, "#8a63d2"))
    typewriter(s, 96, 239, ["full-stack developer", "AI / LLM tinkerer", "hackathon winner x2",
                            "professional bug squisher"])
    x = chip(s, 44, 268, "📍 Delhi, India")
    chip(s, x, 268, "🎓 CSE @ Shiv Nadar ’26")
    chip(s, 44, 310, "🏆 Hackdata + Startathon 2024", BUTTER)

    s.add('<g transform="translate(662 176)"><g class="float">')
    seat = '<g transform="translate(-4 %d) scale(2.05 1.15)">%s</g>'
    s.add('<g opacity=".55">%s</g>' % (seat % (152, cloud(LILAC))))
    s.add(cat())
    s.add(seat % (146, cloud("#fff")))
    for x, y, label, delay in ((-112, 46, "</>", 0), (96, 6, "{ }", 1.4), (-98, -28, "♡", 2.7)):
        s.add('<g class="rise" style="animation-delay:%ss">%s</g>'
              % (delay, s.text(x, y, label, "code", 20, "#fff", 'stroke="%s" stroke-width="3" paint-order="stroke"' % INK)))
    s.add('</g></g></g>')
    s.save("hero.svg")


# ---------------------------------------------------------------- section titles
def title(name, label, petal):
    s = Svg(850, 70, label)
    s.css += [TWINKLE,
              "@keyframes march{to{stroke-dashoffset:-32}}.march{animation:march 1.2s linear infinite}"
              "@keyframes spin{to{transform:rotate(360deg)}}.spin{animation:spin 9s linear infinite}"]
    w = width(label, "hand", 34) + 112
    left = 425 - w / 2
    s.add('<path class="march" d="M40 36H%.0f M%.0f 36H810" stroke="#b79cf5" stroke-width="4" '
          'stroke-linecap="round" stroke-dasharray="2 14" fill="none"/>' % (left - 16, left + w + 16))
    s.add('<rect x="%.1f" y="10" width="%.1f" height="52" rx="26" fill="%s" stroke="%s" stroke-width="3"/>'
          % (left, w, PINK, INK))
    for x in (left + 28, left + w - 28):
        s.add('<g transform="translate(%.1f 36)"><g class="spin">%s</g></g>' % (x, flower(0, 0, petal)))
    s.add(s.text(425, 46, label, "hand", 34, INK, 'text-anchor="middle"'))
    s.add(sparkle(22, 36, 1, 0, "#ffb703"), sparkle(828, 36, 1, 1.2, "#ffb703"))
    s.save(name)


# ---------------------------------------------------------------- about window
def about():
    K, C, T, P = "#c13d8f", "#7446d6", "#c4573a", INK
    lines = [
        [("class ", K), ("Urvi", C), ("(Developer):", P)],
        [("    work     ", P), ("= ", K), ('"Consultant @ Microsoft"', T)],
        [("    home     ", P), ("= ", K), ('"Delhi, India"', T)],
        [("    studied  ", P), ("= ", K), ('"CSE @ Shiv Nadar, class of \'26"', T)],
        [("    builds   ", P), ("= ", K), ('["web apps", "AI experiments", "tiny games"]', T)],
        [("    wins     ", P), ("= ", K), ('["Hackdata 2024", "Startathon 2024"]', T)],
        [("    motto    ", P), ("= ", K), ('"build the boring thing well"', T)],
        [("", P)],
        [("    def ", K), ("today", C), ("(self):", P)],
        [("        return ", K), ('"chai + code + one more commit"', T)],
    ]
    s = Svg(850, 376, "About me: Consultant at Microsoft, from Delhi, studied CSE at Shiv Nadar (class of 2026), "
                      "builds web apps, AI experiments and tiny games, won Hackdata and Startathon 2024.")
    s.css += [BEAT, TWINKLE,
              "@keyframes blinkc{50%{opacity:0}}.caret{animation:blinkc .9s steps(1) infinite}"
              "@keyframes steam{0%{transform:translateY(8px);opacity:0}40%{opacity:.9}100%{transform:translateY(-18px);opacity:0}}"
              ".steam{animation:steam 2.6s ease-in-out infinite}"]
    s.add('<rect x="14" y="16" width="830" height="354" rx="22" fill="%s"/>' % LILAC)
    s.add('<rect x="4" y="4" width="830" height="354" rx="22" fill="%s" stroke="%s" stroke-width="3"/>' % (CREAM, INK))
    s.add('<path d="M4 50V26Q4 4 26 4H812Q834 4 834 26V50Z" fill="%s" stroke="%s" stroke-width="3"/>' % (PINK, INK))
    s.add(heart(34, 29, .9, ROSE), '<circle cx="62" cy="27" r="9" fill="%s" stroke="%s" stroke-width="2"/>' % (BUTTER, INK),
          '<circle cx="88" cy="27" r="9" fill="%s" stroke="%s" stroke-width="2"/>' % (MINT, INK))
    s.add(s.text(419, 34, "about_me.py", "bold", 19, INK, 'text-anchor="middle"'))
    cycle, t, size = 30.0, .4, 17
    cw = width("m", "code", size)
    end_x = end_y = 0
    for i, segs in enumerate(lines):
        y = 82 + i * 28
        s.add(s.text(28, y, "%2d" % (i + 1), "code", 14, "#b9a8dc", 'xml:space="preserve"'))
        plain = "".join(a for a, _ in segs)
        if not plain:
            continue
        w, dur = len(plain) * cw, len(plain) * .022
        s.defs.append('<clipPath id="l%d"><rect x="66" y="%d" height="26" width="0"><animate attributeName="width" '
                      'dur="%ss" repeatCount="indefinite" keyTimes="0;%.4f;%.4f;1" values="0;0;%.1f;%.1f"/></rect></clipPath>'
                      % (i, y - 19, cycle, t / cycle, (t + dur) / cycle, w + 4, w + 4))
        s.use("code", plain)
        spans = "".join('<tspan fill="%s">%s</tspan>' % (col, escape(a)) for a, col in segs)
        s.add('<text x="66" y="%d" class="code" font-size="%d" xml:space="preserve" clip-path="url(#l%d)">%s</text>'
              % (y, size, i, spans))
        t += dur + .12
        end_x, end_y = 66 + w + 3, y
    s.add('<rect class="caret" x="%.1f" y="%d" width="9" height="20" rx="2" fill="%s"><animate attributeName="visibility" '
          'calcMode="discrete" dur="%ss" repeatCount="indefinite" keyTimes="0;%.4f" values="hidden;visible"/></rect>'
          % (end_x, end_y - 16, ROSE, cycle, t / cycle))
    # mug with a face and steam
    s.add('<g transform="translate(704 256)">')
    for x, d in ((16, 0), (36, .9), (56, 1.7)):
        s.add('<path class="steam" style="animation-delay:-%ss" d="M%d -6q-8-10 0-20t0-20" fill="none" '
              'stroke="%s" stroke-width="4" stroke-linecap="round"/>' % (d, x, LILAC))
    s.add('<path d="M72 14h8a18 18 0 010 36h-10" fill="none" stroke="%s" stroke-width="8"/>' % INK)
    s.add('<path d="M72 14h8a18 18 0 010 36h-10" fill="none" stroke="%s" stroke-width="3"/>' % PINK)
    s.add('<path d="M0 0H72V46Q72 72 46 72H26Q0 72 0 46Z" fill="%s" stroke="%s" stroke-width="3"/>' % (PINK, INK))
    s.add('<path d="M17 32q5-7 10 0M45 32q5-7 10 0" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>' % INK)
    s.add('<path d="M29 43q7 8 14 0" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>' % INK)
    s.add('<ellipse cx="14" cy="42" rx="6" ry="4" fill="%s" opacity=".6"/><ellipse cx="58" cy="42" rx="6" ry="4" fill="%s" opacity=".6"/>' % (ROSE, ROSE))
    s.add('<ellipse cx="36" cy="80" rx="54" ry="7" fill="%s" stroke="%s" stroke-width="2.5"/></g>' % (SKY, INK))
    s.add(sparkle(792, 90, 1.1, .3, "#ffb703"), sparkle(756, 122, .7, 1.4, ROSE), sparkle(800, 176, .8, .9, LILAC))
    s.save("about.svg")


# ---------------------------------------------------------------- toolbox
def toolbox():
    groups = [
        ("i speak", ["🐍 Python", "💛 JavaScript", "💙 TypeScript", "🧩 C++", "💜 C#", "🗂️ SQL"]),
        ("i build with", ["⚛️ React", "🌿 Node.js", "🚂 Express", "🎨 Tailwind", "🔮 .NET", "🦋 Flutter"]),
        ("data, cloud + AI", ["🐬 MySQL", "🍃 MongoDB", "🔷 Azure", "⚡ Power Platform", "🤗 Hugging Face", "🔥 PyTorch"]),
    ]
    colors = [PINK, LILAC, SKY, MINT, BUTTER, PEACH]
    size, pad, gap = 16, 26, 10
    placed, labels, y, n = [], [], 16, 0
    for name, items in groups:
        labels.append((name, y + 22))
        y += 34
        widths = [width(item, "soft", size) + pad for item in items]
        x = 425 - (sum(widths) + gap * (len(items) - 1)) / 2
        assert x >= 20, "toolbox row too wide: " + name
        for item, w in zip(items, widths):
            placed.append((x, y, w, item, colors[n % 6], n))
            x, n = x + w + gap, n + 1
        y += 56
    s = Svg(850, y + 4, "Toolbox: " + ", ".join(i.split(" ", 1)[1] for _, items in groups for i in items))
    s.css.append("@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}"
                 ".bob{animation:bob 2.8s ease-in-out infinite}")
    s.add('<rect x="3" y="3" width="844" height="%d" rx="24" fill="%s" stroke="%s" stroke-width="3"/>' % (y - 2, CREAM, INK))
    for name, ly in labels:
        s.add(s.text(425, ly, name, "hand", 27, "#8a54c9", 'text-anchor="middle"'))
    for x, py, w, item, color, i in placed:
        s.add('<g class="bob" style="animation-delay:-%.2fs"><rect x="%.1f" y="%d" width="%.1f" height="40" rx="20" '
              'fill="#e6dcf7"/><rect x="%.1f" y="%d" width="%.1f" height="38" rx="19" fill="%s" stroke="%s" '
              'stroke-width="2"/>%s</g>' % (i * .23 % 2.8, x + 3, py + 4, w, x, py, w, color, INK,
                                            s.text(x + pad / 2, py + 25, item, "soft", size)))
    s.save("toolbox.svg")


# ---------------------------------------------------------------- project cards
def wrap(text, size, limit):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if width(trial, "soft", size) > limit and cur:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


def card(name, emoji, heading, desc, tags, color, sticker=None):
    s = Svg(410, 230, "%s: %s Built with %s." % (heading, desc, ", ".join(tags)))
    s.css += [TWINKLE, BEAT,
              "@keyframes wiggle{0%,60%,100%{transform:rotate(0)}68%,84%{transform:rotate(-12deg)}76%,92%{transform:rotate(12deg)}}"
              ".wiggle{animation:wiggle 3.2s ease-in-out infinite}"
              "@keyframes nudge{50%{transform:translateX(6px)}}.nudge{animation:nudge 1.2s ease-in-out infinite}"]
    s.add('<rect x="12" y="24" width="394" height="202" rx="22" fill="%s" opacity=".35"/>' % INK)
    s.add('<rect x="4" y="16" width="394" height="202" rx="22" fill="%s" stroke="%s" stroke-width="3"/>' % (color, INK))
    s.add('<rect x="14" y="26" width="374" height="182" rx="15" fill="#fff" opacity=".72"/>')
    s.add('<g transform="rotate(-4 200 16)"><rect x="152" y="5" width="96" height="22" fill="%s" opacity=".85"/>'
          '<path d="M162 5l-10 22M180 5l-10 22M198 5l-10 22M216 5l-10 22M234 5l-10 22" stroke="#fff" '
          'stroke-width="4" opacity=".7"/></g>' % (LILAC if color != LILAC else PINK))
    s.add('<g transform="translate(57 70)"><circle r="28" fill="%s" stroke="%s" stroke-width="2.5"/>'
          '<g class="wiggle"><text y="11" font-size="30" text-anchor="middle">%s</text></g></g>' % (color, INK, emoji))
    size = 24
    while width(heading, "bold", size) > 270:
        size -= 1
    s.add(s.text(98, 78, heading, "bold", size))
    for i, row in enumerate(wrap(desc, 16.5, 346)):
        s.add(s.text(32, 126 + i * 23, row, "soft", 16.5, "#5f4b85"))
    x = 30.0
    for tag in tags:
        w = width(tag, "soft", 13.5) + 20
        s.add('<rect x="%.1f" y="174" width="%.1f" height="25" rx="12.5" fill="%s" stroke="%s" stroke-width="1.6"/>'
              % (x, w, color, INK), s.text(x + 10, 191, tag, "soft", 13.5))
        x += w + 8
    s.add('<g class="nudge">%s</g>' % s.text(376, 193, "→", "bold", 24, ROSE, 'text-anchor="end"'))
    s.add(sparkle(372, 46, .9, len(name) % 3 * .7, "#ffb703"))
    if sticker:
        w = width(sticker, "bold", 13.5) + 26
        s.add('<g transform="translate(%.1f 30) rotate(7)"><g class="beat" style="animation-duration:2.4s">'
              '<rect x="%.1f" y="-15" width="%.1f" height="30" rx="15" fill="#ffd166" stroke="%s" stroke-width="2.5"/>'
              '%s</g></g>' % (398 - w / 2, -w / 2, w, INK, s.text(0, 5, sticker, "bold", 13.5, INK, 'text-anchor="middle"')))
    s.save("card-%s.svg" % name)


# ---------------------------------------------------------------- footer + button
def footer():
    s = Svg(850, 230, "Thanks for stopping by!")
    s.css += [BEAT, TWINKLE, "@keyframes flap{50%{transform:scaleX(.25)}}.flap{animation:flap .32s ease-in-out infinite}"]
    s.defs.append('<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a995f2"/>'
                  '<stop offset="1" stop-color="#ffc8dd"/></linearGradient>'
                  '<clipPath id="frame"><rect width="850" height="230" rx="30"/></clipPath>')
    s.add('<g clip-path="url(#frame)"><rect width="850" height="230" fill="url(#dusk)"/>')
    for i, (x, y) in enumerate([(60, 40), (170, 84), (235, 30), (620, 34), (700, 90), (792, 46), (110, 120), (750, 130)]):
        s.add(sparkle(x, y, .5 + i % 3 * .22, i * .4))
    msg = "thanks for stopping by!"
    s.add(s.text(427, 75, msg, "hand", 42, INK, 'text-anchor="middle" opacity=".35"'),
          s.text(425, 72, msg, "hand", 42, "#fff", 'text-anchor="middle"'))
    half = width(msg, "hand", 42) / 2 + 30
    s.add(heart(425 - half, 60, 1.4), heart(425 + half, 60, 1.4))
    s.add(s.text(425, 104, "come say hi, i don’t bite (the cat might)", "soft", 17, INK, 'text-anchor="middle"'))
    s.add('<path d="M0 172Q150 120 330 166T640 150T850 160V230H0Z" fill="#b8e6b0"/>')
    s.add('<path d="M0 190Q200 164 420 190T850 184V230H0Z" fill="#8fd69a"/>')
    petals = [ROSE, "#fff", LILAC, "#ffd6a5", PINK]
    for i, x in enumerate([34, 92, 150, 232, 300, 372, 466, 540, 612, 690, 752, 815]):
        h = 24 + (i * 7) % 18
        base = 206 + (i * 5) % 14
        s.add('<g><animateTransform attributeName="transform" type="rotate" dur="%.1fs" repeatCount="indefinite" '
              'values="-7 %d %d;7 %d %d;-7 %d %d"/><path d="M%d %dv-%d" stroke="#3f9b5c" stroke-width="3" '
              'stroke-linecap="round"/><ellipse cx="%d" cy="%d" rx="7" ry="3.5" fill="#3f9b5c"/>%s</g>'
              % (2.4 + i % 4 * .4, x, base, x, base, x, base, x, base, h, x + 6, base - 8,
                 flower(x, base - h, petals[i % 5], .95)))
    # hopping bunny
    hops = "M-60 186" + "".join(" q40 -52 80 0 l8 0" for _ in range(11))
    line = 'stroke="%s" stroke-width="2.5"' % INK
    s.add('<g><animateMotion dur="14s" repeatCount="indefinite" path="%s"/>'
          '<g fill="#fff" %s><circle cx="-24" cy="-12" r="8"/><ellipse cx="-4" cy="-13" rx="22" ry="16"/>'
          '<ellipse cx="11" cy="-48" rx="5.5" ry="17" transform="rotate(-18 11 -48)"/>'
          '<ellipse cx="23" cy="-48" rx="5.5" ry="17" transform="rotate(6 23 -48)"/>'
          '<circle cx="17" cy="-25" r="15"/><ellipse cx="-10" cy="0" rx="12" ry="6"/><ellipse cx="13" cy="0" rx="9" ry="5"/></g>'
          '<circle cx="22" cy="-28" r="2.6" fill="%s"/><ellipse cx="24" cy="-20" rx="4" ry="2.5" fill="%s" opacity=".7"/></g>'
          % (hops, line, INK, ROSE))
    for path, dur, color in (("M-30 130C120 60 200 170 340 120S560 90 640 140S820 100 890 80", 17, "#ffd166"),
                             ("M890 150C760 90 700 180 560 130S300 100 220 150S60 90 -40 110", 21, ROSE)):
        s.add('<g><animateMotion dur="%ds" repeatCount="indefinite" path="%s"/><g class="flap">'
              '<g fill="%s" stroke="%s" stroke-width="1.6"><ellipse cx="-9" cy="-5" rx="9" ry="8"/>'
              '<ellipse cx="9" cy="-5" rx="9" ry="8"/><ellipse cx="-7" cy="6" rx="6" ry="5"/>'
              '<ellipse cx="7" cy="6" rx="6" ry="5"/></g></g><path d="M0-10V11" stroke="%s" stroke-width="3" '
              'stroke-linecap="round"/></g>' % (dur, path, color, INK, INK))
    s.add('</g>')
    s.save("footer.svg")


def button():
    s = Svg(270, 60, "Say hi on LinkedIn")
    s.css.append(BEAT)
    s.add('<rect x="7" y="9" width="260" height="48" rx="24" fill="%s" opacity=".35"/>' % INK)
    s.add('<rect x="3" y="3" width="260" height="48" rx="24" fill="%s" stroke="%s" stroke-width="3"/>' % (SKY, INK))
    s.add(s.text(34, 34, "say hi on LinkedIn", "bold", 20), heart(234, 29, 1.1))
    s.save("btn-linkedin.svg")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    hero()
    button()
    title("title-about.svg", "about me", ROSE)
    title("title-toolbox.svg", "my little toolbox", LILAC)
    title("title-projects.svg", "things i've made", "#fff")
    title("title-snake.svg", "snack time", "#8fd69a")
    about()
    toolbox()
    card("babel", "🌍", "Babel", "A two-pass AI translator: literal first, then context-aware, so it sounds human.",
         ["React", "OpenAI", "Azure"], PINK, "2× winner")
    card("codeeditor", "💻", "Code Editor", "Write and run code in your browser, in a bunch of languages.",
         ["React", "Vite", "Judge0"], LILAC)
    card("movie", "🎬", "Movie Tracker API", "A tiny, tidy API for saving and searching movie recommendations.",
         ["C#", "ASP.NET Core"], PEACH)
    card("hospital", "🏥", "Hospital Manager", "Patient and doctor logins plus appointment booking on a SQL backend.",
         ["React", "Express", "MySQL"], SKY)
    card("hostel", "🏠", "Hostel Manager", "Rooms, mess dues, complaints and grants, with role-based logins.",
         ["React", "Express", "MongoDB"], MINT)
    card("grader", "📝", "Answer Grader", "Scores subjective exam answers using NLP and a language model.",
         ["Python", "NLTK", "OpenAI"], BUTTER)
    footer()
    for f in sorted(ASSETS.glob("*.svg")):
        print("%-22s %6.1f KB" % (f.name, f.stat().st_size / 1024))
