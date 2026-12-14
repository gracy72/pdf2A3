# -*- coding: utf-8 -*-
"""Test obrotu stron: /Rotate 270 nie moze gubic orientacji po przetworzeniu."""
import os
import sys
import tempfile

TU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TU))
sys.path.insert(0, TU)

import pymupdf as mu
import pdf2a3 as app

from PIL import Image

BLEDY = []


def sprawdz(warunek, opis):
    print(("  OK   " if warunek else "  BLAD ") + opis)
    if not warunek:
        BLEDY.append(opis)


def page_rot270(sciezka, szer=595.276, wys=841.890):
    """Strona A4 jako 'poziomy' MediaBox + Rotate 270 (typowe dla skanow/eksportow)."""
    d = mu.open()
    p = d.new_page(width=wys, height=szer)     # MediaBox poziomo
    p.insert_text((40, 60), "GORA ARKUSZA", fontsize=26)
    p.draw_rect(mu.Rect(0, 0, wys, szer), color=(1, 0, 0), width=3)
    p.set_rotation(270)                        # wyswietlane pionowo
    d.save(sciezka)
    d.close()


def main():
    tmp = tempfile.mkdtemp(prefix="pdf2a3_rot_")
    src = os.path.join(tmp, "rot270.pdf")
    page_rot270(src)
    s = mu.open(src)
    sprawdz(s[0].rotation == 270, "probka ma /Rotate 270 (wyswietlana %.0fx%.0f pt)"
            % (s[0].rect.width, s[0].rect.height))

    # 1) remove_rotation() nie zmienia wygladu
    baked = app.src_for_transform(s, 0)
    doc, pno, tmpdoc = baked
    a = s[0].get_pixmap(matrix=mu.Matrix(0.5, 0.5), colorspace=mu.csGRAY, alpha=False)
    b = doc[pno].get_pixmap(matrix=mu.Matrix(0.5, 0.5), colorspace=mu.csGRAY, alpha=False)
    sprawdz(a.samples == b.samples, "po wypaleniu obrotu render jest identyczny")
    sprawdz(doc[pno].rotation == 0, "wypalona strona ma Rotate 0")
    if tmpdoc is not None:
        tmpdoc.close()

    # 2) tryb skalowania: orientacja musi byc zachowana
    out = os.path.join(tmp, "scale.pdf")
    st = app.process_pdf(src, out, app.Options(mode="scale", keep_small=False))
    d = mu.open(out)
    sprawdz(st["scaled"] == 1, "strona przeskalowana (1)")

    ia = Image.frombytes("L", (a.width, a.height), a.samples)
    zz = a.width / d[0].rect.width
    pb = d[0].get_pixmap(matrix=mu.Matrix(zz, zz), colorspace=mu.csGRAY, alpha=False)
    ib = Image.frombytes("L", (pb.width, pb.height), pb.samples).resize(ia.size, Image.LANCZOS)
    diff = [abs(x - y) for x, y in zip(ia.tobytes()[::11], ib.tobytes()[::11])]
    srednia = sum(diff) / len(diff)
    sprawdz(srednia < 25, "orientacja po skalowaniu zachowana (srednia roznica %.1f/255)" % srednia)
    sprawdz(d[0].rect.height > d[0].rect.width, "strona pionowa trafila na A3 pionowo")

    print("\nwynik: %s (%d bledow)" % ("OK" if not BLEDY else "BLEDY", len(BLEDY)))
    return 0 if not BLEDY else 1


if __name__ == "__main__":
    sys.exit(main())
