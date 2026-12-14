# -*- coding: utf-8 -*-
"""CLI: dzielenie / skalowanie PDF do A3 bez GUI.

Przyklady:
    python split_a3.py rysunki.pdf
    python split_a3.py rysunki.pdf -o rysunki_A3.pdf --zakladka 20 --etykiety
    python split_a3.py rysunki.pdf --tryb scale
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pdf2a3 as app


def main():
    ap = argparse.ArgumentParser(description="Dzielenie szerokich stron PDF na arkusze A3 (1:1) lub skalowanie do A3.")
    ap.add_argument("plik", help="plik PDF do przetworzenia")
    ap.add_argument("-o", "--wyjscie", help="sciezka pliku wynikowego (domyslnie: nazwa_A3.pdf obok oryginalu)")
    ap.add_argument("--tryb", choices=["split", "scale"], default="split",
                    help="split = podzial 1:1 (domyslnie), scale = skalowanie do A3")
    ap.add_argument("--zakladka", type=float, default=0.0,
                    help="szerokosc zakladki miedzy arkuszami w mm (0 = bez zakladki)")
    ap.add_argument("--etykiety", action="store_true", help='podpis "arkusz k/n" w narozniku')
    ap.add_argument("--wszystko", action="store_true", help="przetwarzaj takze strony A4 i A3")
    ap.add_argument("-q", "--cicho", action="store_true", help="bez podsumowania")
    a = ap.parse_args()

    if app.mu is None:
        sys.exit("Brak biblioteki PyMuPDF. Zainstaluj: pip install pymupdf")

    opts = app.Options(mode=a.tryb,
                       keep_small=not a.wszystko,
                       overlap=a.zakladka > 0,
                       overlap_mm=a.zakladka if a.zakladka > 0 else 20.0,
                       label=a.etykiety)
    dst = a.wyjscie or app.output_path(a.plik, opts)

    st = app.process_pdf(a.plik, dst, opts,
                         report=(lambda **k: None) if a.cicho else
                         (lambda **k: sys.stdout.write("\r  %-20s" % k.get("msg", ""))))
    issues = app.verify_pdf(dst)

    print("\nzapisano: %s" % dst)
    print("strony: %d -> %d  (arkusze nowe: %d, nietkniete: %d, skalowane: %d)"
          % (st["src_pages"], st["out_pages"], st["split_tiles"], st["untouched"], st["scaled"]))
    for pno, wmm, n in st["split_pages"]:
        print("  str. %d (%d mm) -> %d arkusz(y)" % (pno, wmm, n))
    for w in st["warnings"]:
        print("  UWAGA: %s" % w)
    print("kontrola: %s" % ("OK" if not issues else "; ".join(issues)))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
