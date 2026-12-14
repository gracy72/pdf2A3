# -*- coding: utf-8 -*-
"""Uruchamia wszystkie testy z katalogu testy/ i zbiera wyniki.

    python uruchom_testy.py
"""
import os
import subprocess
import sys

TU = os.path.dirname(os.path.abspath(__file__))


def main():
    pliki = sorted(f for f in os.listdir(TU) if f.startswith("test_") and f.endswith(".py"))
    wyniki = []
    for f in pliki:
        print("=" * 70)
        print(">>> %s" % f)
        print("=" * 70)
        r = subprocess.run([sys.executable, os.path.join(TU, f)])
        wyniki.append((f, r.returncode))
    print("\n" + "=" * 70)
    for f, rc in wyniki:
        print("  %-22s %s" % (f, "OK" if rc == 0 else "BLAD (kod %d)" % rc))
    bledy = sum(1 for _, rc in wyniki if rc != 0)
    print("=" * 70)
    print("razem: %d testow, %d blednych" % (len(wyniki), bledy))
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
