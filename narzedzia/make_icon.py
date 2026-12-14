# -*- coding: utf-8 -*-
"""Generuje ikone pdf2a3.ico (arkusz A3 na niebieskim tle).

Uruchomienie:  python make_icon.py [-o sciezka.ico]
Wymaga Pillow. Font Arial Bold z Windows; na innych systemach szukamy zapasowych.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONTS = [
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
S = 512


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(description="Generuje ikone pdf2a3.ico")
    ap.add_argument("-o", "--wyjscie", default=os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pdf2a3.ico"))
    a = ap.parse_args()

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, S - 8, S - 8], radius=80, fill=(21, 71, 122, 255))

    pw, ph = 300, 424                        # proporcje arkusza A3
    x0, y0 = (S - pw) // 2, (S - ph) // 2 + 6
    d.rectangle([x0 + 12, y0 + 12, x0 + pw + 12, y0 + ph + 12], fill=(0, 0, 0, 70))
    d.rectangle([x0, y0, x0 + pw, y0 + ph], fill=(255, 255, 255, 255),
                outline=(40, 40, 40, 255), width=3)

    c = 62
    d.polygon([(x0 + pw - c, y0), (x0 + pw, y0 + c), (x0 + pw - c, y0 + c)],
              fill=(198, 214, 230, 255))
    d.line([(x0 + pw - c, y0), (x0 + pw, y0 + c)], fill=(120, 140, 160, 255), width=3)

    for i, yy in enumerate(range(y0 + 90, y0 + ph - 40, 46)):
        d.line([(x0 + 30, yy), (x0 + pw - 30 - (i % 3) * 40, yy)], fill=(150, 170, 190, 255), width=6)

    f = font(150)
    tw = d.textlength("A3", font=f)
    d.text((x0 + (pw - tw) / 2, y0 + ph - 180), "A3", font=f, fill=(21, 71, 122, 255))

    img.save(a.wyjscie, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("zapisano: %s (%d B)" % (a.wyjscie, os.path.getsize(a.wyjscie)))


if __name__ == "__main__":
    main()
