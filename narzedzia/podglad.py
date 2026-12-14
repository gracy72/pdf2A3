# -*- coding: utf-8 -*-
"""Podglad stron PDF jako jeden obraz PNG (do szybkiego sprawdzenia wyniku).

Przyklad:
    python podglad.py plik.pdf -s 1,31,33,34 -z 0.3 -o podglad.png
"""
import argparse
import os
import sys

import pymupdf as mu
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser(description="Podglad wybranych stron PDF w jednym PNG.")
    ap.add_argument("plik")
    ap.add_argument("-s", "--strony", default="1",
                    help="numery stron po przecinku (1-based), np. 1,31,33  (domyslnie: 1)")
    ap.add_argument("-z", "--zoom", type=float, default=0.3, help="skala renderu (domyslnie 0.3)")
    ap.add_argument("-o", "--wyjscie", default=None, help="plik PNG (domyslnie: <nazwa>_podglad.png)")
    a = ap.parse_args()

    d = mu.open(a.plik)
    numery = [int(x) for x in a.strony.split(",") if x.strip()]
    out = a.wyjscie or os.path.splitext(a.plik)[0] + "_podglad.png"

    imgs = []
    for n in numery:
        if not (1 <= n <= d.page_count):
            print("pomijam str. %d (plik ma %d stron)" % (n, d.page_count))
            continue
        pix = d[n - 1].get_pixmap(matrix=mu.Matrix(a.zoom, a.zoom), colorspace=mu.csRGB, alpha=False)
        imgs.append((n, Image.frombytes("RGB", (pix.width, pix.height), pix.samples)))
    if not imgs:
        sys.exit("brak stron do podgladu")

    pad = 6
    W = max(i[1].width for i in imgs) + 2 * pad
    H = sum(i[1].height + 2 * pad + 14 for i in imgs)
    canvas = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(canvas)
    y = 0
    for n, im in imgs:
        y += 4
        dr.text((pad, y), "str. %d  %dx%d px" % (n, im.width, im.height), fill="black")
        y += 14
        canvas.paste(im, (pad, y))
        dr.rectangle([pad, y, pad + im.width - 1, y + im.height - 1], outline="red")
        y += im.height + pad
    canvas.save(out)
    print("zapisano: %s (%dx%d)" % (out, canvas.width, canvas.height))


if __name__ == "__main__":
    main()
