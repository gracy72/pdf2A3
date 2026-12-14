# pdf2A3

Apka do porządkowania PDF-ów budowlanych: **dzieli szerokie „wstęgi" na arkusze A3
w skali 1:1** albo **skaluje strony większe od A3** tak, by zmieściły się na jednym
arkuszu A3. Strony A4 (i A3) domyślnie pozostają nietknięte.

## Uruchamianie

- Skrót na pulpicie: **„LazProj - pdf2A3"**
- albo `Uruchom pdf2A3.bat` z tego folderu

## Obsługa

1. **Dodaj pliki...** (można zaznaczyć wiele) lub **Dodaj folder...** (bierze wszystkie PDF-y)
2. Wybierz tryb:
   - **Podział 1:1** – strony szersze niż A3 są cięte na arkusze A3; treść nie jest
     skalowana, więc rysunek zachowuje oryginalną skalę (np. 1:500)
   - **Skalowanie** – strona większa od A3 jest zmniejszana, by zmieściła się na A3
3. Opcje dodatkowe:
   - *Strony A4 i A3 zostaw nietknięte* – domyślnie włączone
   - *Zakładka 20 mm* – sąsiednie arkusze zachodzą na siebie; nadmiar odcina się przy
     sklejaniu, dzięki czemu nic nie ginie na marginesie drukarki
   - *Podpis „arkusz k/n"* – dyskretny podpis w narożniku ułatwia sklejanie
4. Miejsce zapisu: obok oryginału jako `nazwa_A3.pdf` (oryginał nigdy nie jest
   nadpisywany) albo do wskazanego folderu
5. **START** – postęp widać na dwóch paskach i w logu; **Anuluj** działa w trakcie

Po każdym pliku apka sama sprawdza wynik: czy wszystkie strony mają format A4/A3,
czy plik się otwiera i renderuje. Wynik kontroli trafia do logu.

## Rozpoznawanie stron

| Klasa | Warunek | Co się dzieje |
|---|---|---|
| `small` | ≤ A4 | nietknięte |
| `a3` | ≈ 420×297 mm | nietknięte |
| `big` | szersza niż A3 | dzielona (tryb 1:1) lub skalowana |

Rozmiar brany jest z postaci **wyświetlanej** (z uwzględnieniem `/Rotate`), a strony
obrócone są przed przetworzeniem „wypalane" funkcją `remove_rotation()` — bez tego
treść wychodziła obrócona o 90°.

## Wymagania

- Python 3.9+ (testowane na 3.12.7)
- PyMuPDF: `pip install pymupdf` (testowane na 1.28.2)
- tkinter — w standardzie Pythona dla Windows

## Narzędzia CLI (`narzedzia/`)

Ta sama logika bez okna — do użycia w skryptach i z wiersza poleceń:

| Plik | Do czego |
|---|---|
| `split_a3.py` | dzielenie/skalowanie PDF, np. `python narzedzia/split_a3.py plik.pdf --zakladka 20 --etykiety` |
| `weryfikuj.py` | sprawdza wynik: formaty stron, nietknięte A4/A3, dokładność 1:1 kafelków |
| `podglad.py` | podgląd wybranych stron jako PNG, np. `python narzedzia/podglad.py plik.pdf -s 1,31,33` |
| `make_icon.py` | generuje `pdf2a3.ico` |

## Testy (`testy/`)

```bat
python testy\uruchom_testy.py
```

Testy są samowystarczalne — budują własny dokument próbny (A4 + A3 + wstęgi
990 i 1646 mm), więc nie wymagają żadnych plików zewnętrznych:

- `test_core.py` — oba tryby, liczba arkuszy, nietknięte A4/A3 (porównanie renderu
  i rotacji), dokładność 1:1 kafelków, zakładka i podpisy, anulowanie
- `test_rotation.py` — strony z `/Rotate 270` nie tracą orientacji
- `test_gui.py` — smoke test okna (buduje okno i zamyka po 1,5 s)
- `probka.py` — generator dokumentu próbnego

## Pliki

```
pdf2a3.py            apka (GUI + logika, jeden plik)
pdf2a3.ico           ikona
Uruchom pdf2A3.bat   launcher (pythonw.exe, bez okna konsoli)
requirements.txt     pymupdf + Pillow
narzedzia\           narzedzia CLI (wersja bez GUI, weryfikacja, podglad, ikona)
testy\               testy automatyczne (uruchom_testy.py)
```

## Uwagi

- Rozmiar pliku wynikowego jest zwykle zbliżony do oryginału (treść nie jest
  rasteryzowana – kafelki współdzielą te same obrazy).
- Jeśli PDF ma podpis cyfrowy, po przetworzeniu przestanie być ważny.
- Zakładki (spis treści) są przenoszone.
- W trybie „wszystko do A3" (odznaczone *Zostaw A4/A3*) strony pionowe trafiają na A3
  pionowo, poziome — na A3 poziomo.
