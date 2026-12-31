#!/usr/bin/env python3
"""Sounds mode tile and Track Edit icon: the panel's blue-black steel, its white lines and champagne plates, our lettering
big in the middle. MIT, (c) 2026 GreasyCratez."""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lettering as L  # noqa: E402

S = 4
OUT = os.path.join(os.path.dirname(HERE), "browser_images")
INK, CHAMP, PLATE = (240, 241, 244), (200, 180, 128), (212, 196, 154)


class Pen:
    """the little of stomp3d's Print that lettering needs"""

    def __init__(self, d):
        self.d = self
        self.im = d

    def line(self, pts, fill, width):
        w = int(width * S)
        q = [(x * S, y * S) for x, y in pts]
        self.im.line(q, fill=fill, width=w, joint="curve")
        for x, y in (q[0], q[-1]):
            self.im.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)


def steel(w, h):
    im = Image.new("RGB", (w * S, h * S))
    d = ImageDraw.Draw(im)
    for y in range(h * S):
        t = y / (h * S - 1)
        d.line([(0, y), (w * S, y)], fill=(int(42 - 18 * t), int(47 - 19 * t), int(64 - 26 * t)))
    return im


def knob(d, x, y, r):
    c = lambda rr, fill: d.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S], fill=fill)  # noqa: E731
    c(r, (10, 11, 14))
    c(r * .78, (238, 238, 234))
    d.line([((x - r * .72) * S, (y - r * .72) * S), ((x - r * 1.04) * S, (y - r * 1.04) * S)], fill=(255, 255, 255), width=int(r * .2 * S))


def pad(d, x, y, s, rnd):
    box = [(x - s / 2) * S, (y - s / 2) * S, (x + s / 2) * S, (y + s / 2) * S]
    (d.ellipse if rnd else d.rectangle)(box, fill=PLATE)
    g = [(x - s / 2 - 2.5) * S, (y - s / 2 - 2.5) * S, (x + s / 2 + 2.5) * S, (y + s / 2 + 2.5) * S]
    (d.ellipse if rnd else d.rectangle)(g, outline=INK if not rnd else CHAMP, width=int(1.1 * S))


def line(d, pts, col=INK, w=1.3):
    d.line([(x * S, y * S) for x, y in pts], fill=col, width=int(w * S), joint="curve")


def main():
    os.makedirs(OUT, exist_ok=True)
    im = steel(270, 110)
    d = ImageDraw.Draw(im)
    line(d, [(30, 20), (52, 20), (66, 8), (150, 8), (164, 20), (190, 20)], CHAMP)
    line(d, [(36, 84), (52, 84), (70, 98), (172, 98), (196, 80), (236, 80)])
    line(d, [(230, 34), (214, 34), (200, 20), (190, 20)])
    knob(d, 26, 26, 17)
    knob(d, 244, 80, 17)
    pad(d, 26, 84, 22, False)
    pad(d, 244, 26, 24, True)
    pad(d, 84, 90, 13, True)
    pad(d, 188, 92, 12, False)
    L.draw(Pen(d), 135, 55, 40, "covenz", INK, weight=5.2, note=False)
    tile = im.resize((270, 110), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (270 * S, 110 * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, 270 * S - 1, 110 * S - 1], radius=4 * S, fill=255)
    tile.putalpha(m.resize((270, 110), Image.LANCZOS))
    tile.save(os.path.join(OUT, "soundsmode.png"))

    icon = steel(64, 64)
    d = ImageDraw.Draw(icon)
    line(d, [(6, 46), (16, 46), (26, 56), (48, 56)], CHAMP, 1.6)
    pad(d, 14, 18, 10, True)
    pad(d, 50, 47, 9, False)
    d.polygon([(24 * S, 18 * S), (48 * S, 32 * S), (24 * S, 46 * S)], fill=(255, 255, 255))
    d.ellipse([S, S, 63 * S, 63 * S], outline=INK, width=2 * S)
    icon = icon.convert("RGBA")
    a = Image.new("L", icon.size, 0)
    ImageDraw.Draw(a).ellipse([S, S, 63 * S, 63 * S], fill=255)
    icon.putalpha(a)
    icon.resize((64, 64), Image.LANCZOS).save(os.path.join(OUT, "trackedit.png"))
    big = Image.new("RGB", (270 * 3 + 64 * 3 + 30, 110 * 3 + 20), (40, 40, 44))
    for name, x in (("soundsmode.png", 10), ("trackedit.png", 830)):
        p = Image.open(os.path.join(OUT, name))
        p = p.resize((p.width * 3, p.height * 3), Image.LANCZOS)
        big.paste(p, (x, 10), p)
    os.makedirs(os.path.join(os.path.dirname(HERE), "build"), exist_ok=True)
    big.save(os.path.join(os.path.dirname(HERE), "build", "tile.png"))


if __name__ == "__main__":
    main()
