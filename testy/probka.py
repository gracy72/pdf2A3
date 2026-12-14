# -*- coding: utf-8 -*-
"""Probka testowa: PDF z A4, A3 i dwiema szerokimi wstegami (990 i 1646 mm)."""
import pymupdf as mu

MM = 72 / 25.4
A4W, A4H = 595.276, 841.890
A3W, A3H = 1190.551, 841.890

# (szerokosc w mm, etykieta) - 420 mm to po prostu A3
WSTEPY = ((420, "A3"), (990, "wstega 990 mm"), (1646, "wstega 1646 mm"))


def zbuduj(sciezka):
    """Tworzy plik testowy, zwraca mape: numer_strony -> szerokosc w mm."""
    d = mu.open()

    p = d.new_page(width=A4W, height=A4H)
    p.insert_text((60, 90), "Strona A4 - ma zostac nietknieta", fontsize=16)
    p.draw_rect(mu.Rect(20, 20, A4W - 20, A4H - 20), width=2)

    info = {1: A4W / MM}
    for szer_mm, tytul in WSTEPY:
        w, h = szer_mm * MM, 297 * MM
        q = d.new_page(width=w, height=h)
        q.draw_rect(mu.Rect(10, 10, w - 10, h - 10), width=2)
        x = 0.0
        while x < w:                      # pionowe linie (rozstaw 37 pt - nieokresowy wzgledem typowych skal)
            q.draw_line(mu.Point(x, 0), mu.Point(x, h), width=0.5, color=(0.6, 0.6, 0.6))
            x += 37
        q.insert_text((40, 60), "%s (%.0f mm)" % (tytul, szer_mm), fontsize=24)
        q.insert_text((max(20, w - 300), h - 40), "PRAWA KRAWEDZ", fontsize=18)
        info[q.number + 1] = szer_mm

    d.save(sciezka)
    d.close()
    return info


if __name__ == "__main__":
    import sys
    m = zbuduj(sys.argv[1] if len(sys.argv) > 1 else "probka.pdf")
    print("utworzono probke, strony:", m)
