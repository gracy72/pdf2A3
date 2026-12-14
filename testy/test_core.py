# -*- coding: utf-8 -*-
"""Testy rdzenia: tryby pracy, liczba arkuszy, nietkniete A4/A3, dokladnosc 1:1."""
import math
import os
import sys
import tempfile

TU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TU))
sys.path.insert(0, TU)

import pymupdf as mu
import pdf2a3 as app
import probka

BLEDY = []


def sprawdz(warunek, opis):
    print(("  OK   " if warunek else "  BLAD ") + opis)
    if not warunek:
        BLEDY.append(opis)


def hash_strony(doc, n):
    p = doc[n].get_pixmap(matrix=mu.Matrix(1, 1), colorspace=mu.csGRAY, alpha=False)
    return p.samples, doc[n].rotation


def offset_kafelka(src, out, i, oi, k):
    """Szuka w pikselach, gdzie w zrodle lezy kafelek k (oczekiwane k*A3W)."""
    A3W = app.A3W
    full = src[i].get_pixmap(matrix=mu.Matrix(1, 1), colorspace=mu.csGRAY, alpha=False)
    clip = mu.Rect(0, 0, A3W, src[i].rect.height)
    tp = out[oi + k].get_pixmap(matrix=mu.Matrix(1, 1), clip=clip, colorspace=mu.csGRAY, alpha=False)
    tw = min(tp.width, int(round(min((k + 1) * A3W, src[i].rect.width) - k * A3W)))
    fw = full.width
    sfull, stp = full.samples, tp.samples      # wazne: samples kopiuje bufor przy kazdym odczycie
    rows = range(min(150, full.height - 1), min(190, full.height))
    best = None
    for dx in range(int(round(k * A3W)) - 4, int(round(k * A3W)) + 5):
        if dx < 0 or dx + tw > fw:
            continue
        err = cnt = 0
        for r in rows:
            o, t = r * fw + dx, r * tp.width
            for c in range(tw):            # pelne kolumny - przy okresowej tresci probkowanie mogloby oszukac
                err += abs(sfull[o + c] - stp[t + c])
                cnt += 1
        e = err / cnt
        if best is None or e < best[1]:
            best = (dx, e)
    return abs(best[0] - k * A3W), best[1]


def main():
    tmp = tempfile.mkdtemp(prefix="pdf2a3_test_")
    src_path = os.path.join(tmp, "probka.pdf")
    info = probka.zbuduj(src_path)
    print("probka: %d stron, szerokosci (mm): %s" % (len(info), info))

    # --- podzial 1:1 ---
    o1 = app.Options(mode="split", keep_small=True)
    d1 = os.path.join(tmp, "split.pdf")
    st = app.process_pdf(src_path, d1, o1)
    oczek = 1 + 1 + sum(len(app.tiled_starts(mm * app.MM, app.A3W)) for mm in (990, 1646))
    sprawdz(st["out_pages"] == oczek, "podzial 1:1: %d stron -> %d (oczekiwano %d)"
            % (st["src_pages"], st["out_pages"], oczek))
    sprawdz(not app.verify_pdf(d1), "podzial 1:1: kontrola formatow")

    # A4 bez zmian
    s, d = mu.open(src_path), mu.open(d1)
    sprawdz(hash_strony(s, 0) == hash_strony(d, 0), "A4 nietknieta (identyczny render i rotacja)")
    sprawdz(hash_strony(s, 1) == hash_strony(d, 1), "A3 nietkniety")

    # kafelki 1:1 (strony 3 i 4 w zrodle -> kolejne arkusze od pozycji 3)
    najgorszy = 0.0
    oi = 2   # po A4 i A3
    for i in (2, 3):
        n = len(app.tiled_starts(s[i].rect.width, app.A3W))
        for k in range(n):
            off, jakosc = offset_kafelka(s, d, i, oi, k)
            najgorszy = max(najgorszy, off)
        oi += n
    sprawdz(najgorszy <= 1.0, "kafelki leza 1:1 (najgorsze odchylenie %.2f px)" % najgorszy)

    # --- podzial z zakladka i podpisami ---
    o2 = app.Options(mode="split", keep_small=True, overlap=True, overlap_mm=20, label=True)
    d2 = os.path.join(tmp, "split_zakladka.pdf")
    st2 = app.process_pdf(src_path, d2, o2)
    krok = app.A3W - 20 * app.MM
    oczek2 = 1 + 1 + sum(len(app.tiled_starts(mm * app.MM, krok)) for mm in (990, 1646))
    sprawdz(st2["out_pages"] == oczek2, "zakladka 20 mm: %d stron (oczekiwano %d)"
            % (st2["out_pages"], oczek2))
    dd = mu.open(d2)
    z_podpisem = sum(1 for p in dd if "arkusz" in p.get_text())
    sprawdz(z_podpisem == st2["split_tiles"], "podpis 'arkusz k/n' na %d z %d arkuszy"
            % (z_podpisem, st2["split_tiles"]))

    # --- skalowanie ---
    o3 = app.Options(mode="scale", keep_small=True)
    d3 = os.path.join(tmp, "scale_keep.pdf")
    st3 = app.process_pdf(src_path, d3, o3)
    sprawdz(st3["out_pages"] == len(info), "skalowanie: liczba stron bez zmian (%d)" % st3["out_pages"])
    sprawdz(st3["scaled"] == 2, "skalowanie: przeskalowano %d strony (2 wstegi)" % st3["scaled"])
    sprawdz(not app.verify_pdf(d3), "skalowanie: kontrola formatow")

    o4 = app.Options(mode="scale", keep_small=False)
    d4 = os.path.join(tmp, "scale_all.pdf")
    st4 = app.process_pdf(src_path, d4, o4)
    sprawdz(st4["scaled"] == len(info), "skalowanie wszystkiego: %d stron przeskalowanych" % st4["scaled"])
    sprawdz(not app.verify_pdf(d4), "skalowanie wszystkiego: kontrola formatow")

    # --- anulowanie ---
    import threading
    ev = threading.Event()
    ev.set()
    try:
        app.process_pdf(src_path, os.path.join(tmp, "anulowane.pdf"), o1,
                        cancel=ev)
        sprawdz(False, "anulowanie: powinien byc wyjatek Cancelled")
    except app.Cancelled:
        sprawdz(True, "anulowanie: przerwane bez zapisu pliku")
    sprawdz(not os.path.exists(os.path.join(tmp, "anulowane.pdf")),
            "anulowanie: nie zostawiono pliku wynikowego")

    print("\nwynik: %s (%d bledow)" % ("OK" if not BLEDY else "BLEDY", len(BLEDY)))
    return 0 if not BLEDY else 1


if __name__ == "__main__":
    sys.exit(main())
