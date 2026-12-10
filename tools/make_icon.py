# -*- coding: utf-8 -*-
"""Render the launcher icon: dark plate, gradient monogram, thin accent ring.

    python tools/make_icon.py
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFont

SIZE = 512
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "fonts", "NebulaSans.otf")
OUT = os.path.join(ROOT, "assets", "icon_512.png")

STOPS = [(56, 189, 248), (167, 139, 250), (244, 114, 182)]


def ramp(t: float):
    t = max(0.0, min(1.0, t))
    pos = t * (len(STOPS) - 1)
    idx = min(int(pos), len(STOPS) - 2)
    frac = pos - idx
    a, b = STOPS[idx], STOPS[idx + 1]
    return tuple(int(a[i] + (b[i] - a[i]) * frac) for i in range(3))


def main() -> int:
    plate = Image.new("RGB", (SIZE, SIZE), (5, 7, 12))
    draw = ImageDraw.Draw(plate)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        draw.line([(0, y), (SIZE, y)], fill=(int(5 + 12 * t), int(8 + 18 * t), int(14 + 30 * t)))

    font = ImageFont.truetype(FONT, int(SIZE * 0.50))
    mask = Image.new("L", (SIZE, SIZE), 0)
    md = ImageDraw.Draw(mask)
    box = md.textbbox((0, 0), "N", font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    md.text(((SIZE - w) / 2 - box[0], (SIZE - h) / 2 - box[1] - SIZE * 0.055),
            "N", font=font, fill=255)

    gradient = Image.new("RGB", (SIZE, SIZE))
    gd = ImageDraw.Draw(gradient)
    for x in range(SIZE):
        gd.line([(x, 0), (x, SIZE)], fill=ramp(x / (SIZE - 1)))
    plate.paste(gradient, (0, 0), mask)

    small = ImageFont.truetype(FONT, int(SIZE * 0.085))
    sd = ImageDraw.Draw(plate)
    caption = "C A L C"
    cbox = sd.textbbox((0, 0), caption, font=small)
    cw = cbox[2] - cbox[0]
    sd.text(((SIZE - cw) / 2 - cbox[0], SIZE * 0.665), caption, font=small,
            fill=(126, 148, 172))

    ring = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    inset = int(SIZE * 0.055)
    rd.ellipse([inset, inset, SIZE - inset, SIZE - inset],
               outline=(110, 255, 200, 40), width=max(2, SIZE // 160))
    rd.line([(SIZE * 0.20, SIZE * 0.84), (SIZE * 0.80, SIZE * 0.84)],
            fill=(110, 255, 200, 90), width=max(2, SIZE // 220))

    out = Image.alpha_composite(plate.convert("RGBA"), ring)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.save(OUT)
    print("wrote", OUT, out.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
