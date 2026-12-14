# -*- coding: utf-8 -*-
"""Weryfikacja wyniku pdf2A3: formaty stron, nietkniete A4/A3 i dokladnosc 1:1 kafelkow.

Przyklad:
    python weryfikuj.py oryginal.pdf oryginal_A3.pdf
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pdf2a3 as app
import pymupdf as mu


def gray(doc, n, clip=None, zoom=1.0):
    p = doc[n]
    return p.get_pixmap(matrix=mu.Matrix(zoom, zoom), clip=clip,
                        colorspace=mu.csGRAY, alpha=False)


def map_pages(src):
    """Odtwarza mapowanie stron: src_index -> (out_index, liczba_kafelkow, tryb)."""
    near = app.near
    A3W, A3H, A4W, A4H = app.A3W, app.A3H, app.A4W, app.A4H
    mapping, out_idx = {}, 0
    for i, p in enumerate(src):
        mb = p.mediabox
        w, h = mb.width, mb.height
        unchanged = ((near(w, A4W) and near(h, A4H)) or (near(w, A4H) and near(h, A4W))
                     or (near(w, A3W) and near(h, A3H)) or (near(w, A3H) and near(h, A3W)))
        n = 1 if unchanged else int(math.ceil(p.rect.width / A3W - 1e-9))
        mapping[i] = (out_idx, n, "bez zmian" if unchanged else "podzial")
        out_idx += n
    return mapping


def check_unchanged(src, out, mapping):
    ok = bad = 0
    for i in range(src.page_count):
        oi, n, mode = mapping[i]
        if mode != "bez zmian" or oi >= out.page_count:
            continue
        try:
            a, b = gray(src, i), gray(out, oi)
        except Exception:
            continue
        if a.samples == b.samples and src[i].rotation == out[oi].rotation:
            ok += 1
        else:
            bad += 1
            print("  ROZNA strona: %d -> %d" % (i + 1, oi + 1))
    return ok, bad


def check_tiles(src, out, mapping, max_pages=8):
    """Dla kazdego kafelka szuka offsetu w pikselach - powinien byc ~0 (1:1)."""
    A3W = app.A3W
    worst = 0.0
    checked = 0
    for i in range(src.page_count):
        oi, n, mode = mapping[i]
        if mode != "podzial" or oi + n > out.page_count or checked >= max_pages:
            continue
        checked += 1
        full = gray(src, i)
        fw, fh = full.width, full.height
        sfull = full.samples                 # wazne: samples kopiuje bufor przy kazdym odczycie
        for k in range(n):
            tp = gray(out, oi + k, clip=mu.Rect(0, 0, A3W, src[i].rect.height))
            stp = tp.samples
            tw = min(tp.width, int(round(min((k + 1) * A3W, src[i].rect.width) - k * A3W)))
            rows = range(min(200, fh - 1), min(210, fh))
            best = None
            for dx in range(int(round(k * A3W)) - 4, int(round(k * A3W)) + 5):
                if dx < 0 or dx + tw > fw:
                    continue
                err = cnt = 0
                for r in rows:
                    o, t = r * fw + dx, r * tp.width
                    for c in range(tw):
                        err += abs(sfull[o + c] - stp[t + c])
                        cnt += 1
                if cnt:
                    e = err / cnt
                    if best is None or e < best[1]:
                        best = (dx, e)
            if best:
                off = abs(best[0] - k * A3W)
                worst = max(worst, off)
                print("  str %2d kafel %d/%d: offset %.2f px (blad %.2f px, jakosc %.2f/255)"
                      % (i + 1, k + 1, n, best[0], off, best[1]))
    return worst


def main():
    ap = argparse.ArgumentParser(description="Weryfikacja pliku wynikowego pdf2A3.")
    ap.add_argument("zrodlo")
    ap.add_argument("wynik")
    a = ap.parse_args()

    src = mu.open(a.zrodlo)
    out = mu.open(a.wynik)
    near = app.near

    print("stron: %d -> %d" % (src.page_count, out.page_count))

    bad_fmt = []
    for p in out:
        mb = p.mediabox
        w, h = mb.width, mb.height
        ok = ((near(w, app.A3W) and near(h, app.A3H)) or (near(w, app.A3H) and near(h, app.A3W))
              or (near(w, app.A4W) and near(h, app.A4H)) or (near(w, app.A4H) and near(h, app.A4W)))
        if not ok:
            bad_fmt.append((p.number + 1, round(w, 1), round(h, 1)))
    print("strony spoza A4/A3: %s" % (bad_fmt if bad_fmt else "brak"))

    mapping = map_pages(src)
    ok, bad = check_unchanged(src, out, mapping)
    print("strony nietkniete - identyczne: %d, rozne: %d" % (ok, bad))

    print("kafelki 1:1:")
    worst = check_tiles(src, out, mapping)
    print("najgorsze odchylenie: %.2f px" % worst)

    issues = app.verify_pdf(a.wynik)
    print("kontrola ogolna: %s" % ("OK" if not issues else "; ".join(issues)))

    return 1 if (bad_fmt or bad or issues or worst > 1.5) else 0


if __name__ == "__main__":
    sys.exit(main())
