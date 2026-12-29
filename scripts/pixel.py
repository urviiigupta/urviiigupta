"""A tiny pixel-art engine: draw on small layers, export them as crisp animated SVG."""
import re
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

SCALE = 3  # screen pixels per art pixel
ASSETS = Path(__file__).resolve().parent.parent / "assets"
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
_font_files = {}


def font(family, size):
    if family not in _font_files:
        url = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote_plus(family)
        css = urllib.request.urlopen(url).read().decode()
        _font_files[family] = urllib.request.urlopen(re.findall(r"url\((https://[^)]+)\)", css)[-1]).read()
    return ImageFont.truetype(BytesIO(_font_files[family]), size)


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def text_width(s, fnt, spacing=0):
    return sum(round(fnt.getlength(c)) + spacing for c in s) - spacing


class Layer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def dot(self, x, y, colour):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.im.putpixel((x, y), rgb(colour))

    def rect(self, x, y, w, h, colour):
        self.d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgb(colour))

    def poly(self, points, colour):
        self.d.polygon(points, fill=rgb(colour))

    def line(self, points, colour, width=1):
        self.d.line(points, fill=rgb(colour), width=width)

    def ellipse(self, x0, y0, x1, y1, colour):
        self.d.ellipse([x0, y0, x1, y1], fill=rgb(colour))

    def paste(self, other, x=0, y=0):
        self.im.paste(other.im, (x, y), other.im)

    def flipped(self):
        out = Layer(self.w, self.h)
        out.im.paste(self.im.transpose(Image.FLIP_LEFT_RIGHT))
        return out

    def dither(self, x, y, w, h, colour, level):
        """Ordered dither: `level` of every 16 pixels get the colour."""
        for yy in range(max(0, y), min(self.h, y + h)):
            for xx in range(max(0, x), min(self.w, x + w)):
                if BAYER[yy % 4][xx % 4] < level:
                    self.dot(xx, yy, colour)

    def sprite(self, x, y, rows, palette):
        """Hand-placed pixels: one string per row, '.' is transparent."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in palette:
                    self.dot(x + i, y + j, palette[ch])

    def text(self, x, y, s, fnt, colour, spacing=0, outline=None, align="left", fade=None):
        """Draws with the top of the capitals at y. `fade` is the colour at the baseline."""
        top, bottom = fnt.getbbox("H")[1], fnt.getbbox("H")[3]
        width = text_width(s, fnt, spacing)
        if align != "left":
            x -= width // 2 if align == "center" else width
        mask = Image.new("1", (width + 8, fnt.size * 2 + 8), 0)
        md = ImageDraw.Draw(mask)
        md.fontmode = "1"
        cursor = 4
        for ch in s:
            md.text((cursor, 4 - top), ch, font=fnt, fill=1)
            cursor += round(fnt.getlength(ch)) + spacing
        m = mask.load()
        lit = [(i - 4, j - 4) for j in range(mask.height) for i in range(mask.width) if m[i, j]]
        if outline:
            for i, j in lit:
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        self.dot(x + i + di, y + j + dj, outline)
        for i, j in lit:
            c = colour
            if fade and j > (bottom - top) * .55:
                c = fade
            self.dot(x + i, y + j, c)
        return width


def paths(im, dx=0, dy=0):
    """One SVG path per colour, with identical runs on consecutive rows merged."""
    px = im.load()
    open_runs, done = {}, []
    for y in range(im.height):
        row, x = [], 0
        while x < im.width:
            c, x0 = px[x, y], x
            x += 1
            while x < im.width and px[x, y] == c:
                x += 1
            if c[3]:
                row.append((x0, x - x0, c))
        keys = set(row)
        for key in [k for k in open_runs if k not in keys]:
            done.append((key, open_runs.pop(key)))
        for key in row:
            if key in open_runs:
                open_runs[key][1] += 1
            else:
                open_runs[key] = [y, 1]
    done.extend(open_runs.items())
    colours = {}
    for (x, w, c), (y, h) in done:
        colours.setdefault(c, []).append("M%d %dh%dv%dh-%dz" % (x + dx, y + dy, w, h, w))
    return "".join('<path fill="#%02x%02x%02x" d="%s"/>' % (c[0], c[1], c[2], "".join(d)) for c, d in colours.items())


class Scene:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.css, self.body = {}, []

    def add(self, *parts):
        self.body.extend(parts)

    def layer(self, layer, x=0, y=0):
        self.add(paths(layer.im, x, y))

    def frames(self, layers, seconds, x=0, y=0, offset=0.0):
        """Flip-book: shows one layer at a time."""
        n = len(layers)
        self.css["f%d" % n] = ("@keyframes f%d{0%%{visibility:visible}%.4f%%,100%%{visibility:hidden}}"
                               % (n, 100 / n))
        return "".join('<g %sstyle="animation:f%d %ss steps(1) -%.3fs infinite">%s</g>'
                       % ('visibility="hidden" ' if k else "", n, seconds, ((n - k) % n) * seconds / n + offset,
                          paths(layer.im, x, y))
                       for k, layer in enumerate(layers))

    def move(self, name, content, keys, seconds, steps=1, delay=0.0):
        """keys are (percent, x, y); steps(1) jumps between them, more steps glide in whole pixels."""
        self.css[name] = "@keyframes %s{%s}" % (
            name, "".join("%g%%{transform:translate(%dpx,%dpx)}" % k for k in keys))
        return '<g style="animation:%s %ss steps(%d) -%.3fs infinite">%s</g>' % (name, seconds, steps, delay, content)

    def show(self, name, content, windows, seconds):
        """Visible only inside the (start%, end%) windows of each cycle."""
        keys = ["0%{visibility:hidden}"]
        for start, end in windows:
            keys += ["%g%%{visibility:visible}" % start, "%g%%{visibility:hidden}" % end]
        self.css[name] = "@keyframes %s{%s}" % (name, "".join(keys))
        return '<g visibility="hidden" style="animation:%s %ss steps(1) infinite">%s</g>' % (name, seconds, content)

    def pulse(self, content, seconds, low=.25, delay=0.0):
        name = "p%d" % int(low * 100)
        self.css[name] = "@keyframes %s{50%%{opacity:%s}}" % (name, low)
        return '<g style="animation:%s %ss steps(4) -%.2fs infinite">%s</g>' % (name, seconds, delay, content)

    def save(self, name):
        reduce = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        label = escape(self.label, {'"': "&quot;"})
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
               'shape-rendering="crispEdges" role="img" aria-label="%s"><title>%s</title><style>%s%s</style>%s</svg>'
               % (self.w * SCALE, self.h * SCALE, self.w, self.h, label, label, "".join(self.css.values()), reduce,
                  "".join(self.body)))
        (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")
