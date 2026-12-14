# -*- coding: utf-8 -*-
"""Smoke test GUI: buduje okno aplikacji i zamyka je po 1,5 s (bez udzialu uzytkownika)."""
import os
import sys
import traceback

TU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TU))

try:
    import tkinter
except ImportError:
    print("POMINIETO: brak tkinter")
    sys.exit(0)

import pdf2a3


def main():
    if pdf2a3.mu is None:
        print("POMINIETO: brak PyMuPDF")
        return 0

    orig = tkinter.Tk.mainloop

    def fake(self, *a, **kw):
        self.after(1500, self.destroy)
        try:
            orig(self, *a, **kw)
        except tkinter.TclError:
            pass

    tkinter.Tk.mainloop = fake
    try:
        pdf2a3.run_gui()
    except Exception:
        print("  BLAD - okno sie nie zbudowalo:")
        traceback.print_exc()
        return 1
    finally:
        tkinter.Tk.mainloop = orig
    print("  OK   okno zbudowane i zamkniete")
    print("\nwynik: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
