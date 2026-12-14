# -*- coding: utf-8 -*-
"""
pdf2A3 - dzielenie i skalowanie stron PDF do formatu A3.

Tryby pracy:
  * Podzial 1:1  - strony szersze niz A3 sa ciecia na arkusze A3 w skali 1:1
                   (bez skalowania tresci, opcjonalnie z zakladka i podpisem).
  * Skalowanie   - strony wieksze od A3 sa zmniejszane tak, by zmiescily sie
                   na jednym arkuszu A3.

Strony A4 (i inne strony nie wieksze od A3) domyslnie pozostaja nietkniete.

Autor: wygenerowane dla projektu "LazProj". Wymaga: Python 3.9+, PyMuPDF.
"""
import os
import sys
import math
import queue
import threading
import traceback
import datetime

APP_NAME = "pdf2A3"
VERSION = "1.0"

try:
    import pymupdf as mu
except ImportError:  # starsze wersje PyMuPDF
    try:
        import fitz as mu
    except ImportError:
        mu = None

# ---------------------------------------------------------------- geometria ---
A3W, A3H = 1190.551, 841.890      # A3 poziomo [pt]
A4W, A4H = 595.276, 841.890       # A4 pionowo [pt]
MM = 72.0 / 25.4
TOL = 2.0                         # tolerancja rozpoznania formatu [pt]
SUFFIX = "_A3"


def near(a, b, tol=TOL):
    return abs(a - b) <= tol


def classify(page):
    """'small' (<= A4), 'a3', 'big' (szersza niz A3) - wg rozmiaru wyswietlanego."""
    r = page.rect
    w, h = r.width, r.height
    if (near(w, A4W) and near(h, A4H)) or (near(w, A4H) and near(h, A4W)):
        return "small"
    if (near(w, A3W) and near(h, A3H)) or (near(w, A3H) and near(h, A3W)):
        return "a3"
    if w > A3W + TOL or h > A3H + TOL:
        return "big"
    return "small"


class Cancelled(Exception):
    pass


class Options(object):
    def __init__(self, mode="split", keep_small=True, overlap=False,
                 overlap_mm=20.0, label=True, out_mode="beside", out_dir=""):
        self.mode = mode              # 'split' | 'scale'
        self.keep_small = keep_small   # nie ruszaj stron <= A3
        self.overlap = overlap         # zakladka miedzy arkuszami
        self.overlap_mm = overlap_mm
        self.label = label             # podpis "arkusz k/n"
        self.out_mode = out_mode       # 'beside' | 'folder'
        self.out_dir = out_dir


def tiled_starts(width, step):
    """Poczatki kafelkow o szerokosci A3W, przesuwane co 'step'."""
    starts = [0.0]
    x = 0.0
    while x + A3W < width - 1e-6:
        x += step
        starts.append(x)
    return starts


def src_for_transform(src, i):
    """Zwraca (dokument, numer_strony, do_zamkniecia) z 'wypalonym' obrotem.

    Strony z /Rotate != 0 sa kopiowane do dokumentu tymczasowego i tam
    remove_rotation() zamienia obrot na rzeczywista transformacje tresci.
    Bez tego show_pdf_page() gubi obrot (strona wychodzi obrocona o 90 st.).
    """
    page = src[i]
    if page.rotation % 360 == 0:
        return src, i, None
    tmp = mu.open()
    try:
        tmp.insert_pdf(src, from_page=i, to_page=i)
        try:
            tmp[0].remove_rotation()
        except Exception:
            pass
        return tmp, 0, tmp
    except Exception:
        tmp.close()
        return src, i, None


def process_pdf(src_path, dst_path, opts, report=None, cancel=None):
    """Przetwarza jeden plik. Zwraca statystyki (dict)."""
    rep = report or (lambda **kw: None)

    def check_cancel():
        if cancel is not None and cancel.is_set():
            raise Cancelled()

    src = mu.open(src_path)
    out = mu.open()
    total = src.page_count
    ov = (opts.overlap_mm * MM) if opts.overlap else 0.0
    step = max(A3W - ov, A3W * 0.5)

    st = {"src_pages": total, "out_pages": 0, "untouched": 0, "split_pages": [],
          "split_tiles": 0, "scaled": 0, "rot_skipped": 0, "warnings": []}

    try:
        for i, page in enumerate(src):
            check_cancel()
            kind = classify(page)
            rep(frac=i / float(total), msg="strona %d/%d" % (i + 1, total))

            keep = opts.keep_small and kind in ("small", "a3")
            do_split = (opts.mode == "split" and kind == "big"
                        and page.rect.width > A3W + TOL)
            do_scale = (opts.mode == "scale" and not keep)

            if do_split:
                doc, pno, tmp = src_for_transform(src, i)
                try:
                    bp = doc[pno]
                    w, h = bp.mediabox.width, bp.mediabox.height
                    starts = tiled_starts(w, step)
                    n = len(starts)
                    st["split_pages"].append((i + 1, round(w / MM), n))
                    for k, x0 in enumerate(starts):
                        check_cancel()
                        x1 = min(x0 + A3W, w)
                        clip = mu.Rect(x0, 0, x1, h)
                        p = out.new_page(width=A3W, height=A3H)
                        p.show_pdf_page(mu.Rect(0, 0, clip.width, clip.height),
                                        doc, pno, clip=clip, keep_proportion=True)
                        if opts.label:
                            add_label(p, k + 1, n)
                        st["split_tiles"] += 1
                finally:
                    if tmp is not None:
                        tmp.close()
            elif do_scale:
                doc, pno, tmp = src_for_transform(src, i)
                try:
                    r = doc[pno].rect
                    tw, th = (A3W, A3H) if r.width >= r.height else (A3H, A3W)
                    p = out.new_page(width=tw, height=th)
                    p.show_pdf_page(p.rect, doc, pno, keep_proportion=True)
                    st["scaled"] += 1
                finally:
                    if tmp is not None:
                        tmp.close()
            else:
                out.insert_pdf(src, from_page=i, to_page=i, links=True,
                               annots=True, widgets=False)
                if keep:
                    st["untouched"] += 1

        check_cancel()
        # zakladki (z zachowaniem numeracji)
        try:
            toc = src.get_toc(simple=True)
            if toc:
                out.set_toc(toc)
        except Exception as e:
            st["warnings"].append("zakladki: %s" % e)
        try:
            md = src.metadata or {}
            md = dict((k, v) for k, v in md.items() if v)
            out.set_metadata(md)
        except Exception:
            pass

        tmp = dst_path + ".part"
        out.save(tmp, garbage=4, deflate=True, deflate_images=True, deflate_fonts=True)
        out.close()
        if cancel is not None and cancel.is_set():
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise Cancelled()
        if os.path.exists(dst_path):
            os.remove(dst_path)
        os.replace(tmp, dst_path)
        st["out_pages"] = _count_pages(dst_path)
        src.close()
        return st
    finally:
        try:
            out.close()
        except Exception:
            pass
        try:
            src.close()
        except Exception:
            pass


def add_label(page, k, n):
    """Dyskretny podpis 'arkusz k/n' w prawym dolnym naroznku."""
    try:
        txt = "arkusz %d/%d" % (k, n)
        tw = mu.get_text_length(txt, fontsize=8)
        page.insert_text((page.rect.width - 8 - tw, page.rect.height - 6), txt,
                         fontsize=8, color=(0.45, 0.45, 0.45))
    except Exception:
        pass


def _count_pages(path):
    try:
        d = mu.open(path)
        n = d.page_count
        d.close()
        return n
    except Exception:
        return -1


def verify_pdf(path, expect_a3_only_tiles=True):
    """Lekka kontrola po zapisie: formaty stron + czy plik sie otwiera."""
    issues = []
    try:
        d = mu.open(path)
    except Exception as e:
        return ["nie mozna otworzyc: %s" % e]
    if d.page_count == 0:
        issues.append("plik nie ma stron")
    for p in d:
        mb = p.mediabox
        w, h = mb.width, mb.height
        ok = ((near(w, A3W) and near(h, A3H)) or (near(w, A3H) and near(h, A3W))
              or (near(w, A4W) and near(h, A4H)) or (near(w, A4H) and near(h, A4W)))
        if not ok:
            issues.append("str. %d ma format %.0fx%.0f pt" % (p.number + 1, w, h))
            if len(issues) > 8:
                issues.append("... (dalsze pomijam)")
                break
    # test renderu kilku stron
    step = max(1, d.page_count // 5)
    for i in range(0, d.page_count, step):
        try:
            d[i].get_pixmap(matrix=mu.Matrix(0.2, 0.2))
        except Exception as e:
            issues.append("str. %d nie renderuje sie: %s" % (i + 1, e))
    d.close()
    return issues


def output_path(src_path, opts):
    base = os.path.splitext(os.path.basename(src_path))[0]
    folder = os.path.dirname(src_path)
    if opts.out_mode == "folder" and opts.out_dir:
        folder = opts.out_dir
    cand = os.path.join(folder, base + SUFFIX + ".pdf")
    n = 2
    while os.path.exists(cand):
        cand = os.path.join(folder, "%s%s (%d).pdf" % (base, SUFFIX, n))
        n += 1
        if n > 999:
            break
    return cand


# ================================================================== GUI ======
def run_gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    root.title("%s %s - PDF -> A3" % (APP_NAME, VERSION))
    root.geometry("880x720")
    root.minsize(760, 620)
    try:
        ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf2a3.ico")
        if os.path.exists(ico):
            root.iconbitmap(ico)
    except Exception:
        pass

    style = ttk.Style()
    try:
        style.theme_use("vista")
    except Exception:
        pass
    style.configure(".", font=("Segoe UI", 9))

    q = queue.Queue()
    state = {"running": False, "cancel": None, "last_dir": ""}

    # ---------------- lista plikow ----------------
    top = ttk.LabelFrame(root, text=" Pliki do przetworzenia ")
    top.pack(fill="both", expand=False, padx=10, pady=(10, 6))

    list_frame = ttk.Frame(top)
    list_frame.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)
    lb = tk.Listbox(list_frame, selectmode="extended", height=6,
                    font=("Segoe UI", 9), activestyle="none")
    sb = ttk.Scrollbar(list_frame, orient="vertical", command=lb.yview)
    lb.configure(yscrollcommand=sb.set)
    lb.pack(side="left", fill="both", expand=True)
    sb.pack(side="left", fill="y")

    btns = ttk.Frame(top)
    btns.pack(side="left", fill="y", padx=(0, 8), pady=8)

    files = []

    def refresh():
        lb.delete(0, "end")
        for f in files:
            try:
                mb = os.path.getsize(f) / 1048576.0
                lb.insert("end", "%s   [%.1f MB]" % (f, mb))
            except OSError:
                lb.insert("end", f)

    def add_files():
        sel = filedialog.askopenfilenames(
            title="Wybierz pliki PDF", filetypes=[("Pliki PDF", "*.pdf"), ("Wszystkie", "*.*")])
        for f in sel:
            if f not in files:
                files.append(f)
        refresh()

    def add_folder():
        d = filedialog.askdirectory(title="Wybierz folder z plikami PDF")
        if not d:
            return
        n = 0
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            if os.path.isfile(p) and name.lower().endswith(".pdf") and p not in files:
                files.append(p)
                n += 1
        refresh()
        if n == 0:
            messagebox.showinfo(APP_NAME, "W tym folderze nie ma nowych plikow PDF.")

    def remove_sel():
        for i in sorted(lb.curselection(), reverse=True):
            del files[i]
        refresh()

    def clear_all():
        del files[:]
        refresh()

    ttk.Button(btns, text="Dodaj pliki...", width=18, command=add_files).pack(fill="x", pady=2)
    ttk.Button(btns, text="Dodaj folder...", width=18, command=add_folder).pack(fill="x", pady=2)
    ttk.Button(btns, text="Usun zaznaczone", width=18, command=remove_sel).pack(fill="x", pady=2)
    ttk.Button(btns, text="Wyczysc liste", width=18, command=clear_all).pack(fill="x", pady=2)

    # ---------------- opcje ----------------
    opt = ttk.LabelFrame(root, text=" Opcje ")
    opt.pack(fill="x", padx=10, pady=6)

    mode = tk.StringVar(value="split")
    keep_small = tk.BooleanVar(value=True)
    overlap = tk.BooleanVar(value=False)
    label = tk.BooleanVar(value=True)
    out_mode = tk.StringVar(value="beside")
    out_dir = tk.StringVar(value="")

    l1 = ttk.Frame(opt)
    l1.pack(fill="x", padx=8, pady=(8, 2))
    ttk.Radiobutton(l1, text="Podzial 1:1 - potnij szerokie strony na arkusze A3 (bez skalowania)",
                    variable=mode, value="split").pack(anchor="w")
    ttk.Radiobutton(l1, text="Skalowanie - zmniejsz strony wieksze od A3, aby zmiescily sie na jednym A3",
                    variable=mode, value="scale").pack(anchor="w")

    l2 = ttk.Frame(opt)
    l2.pack(fill="x", padx=8, pady=(6, 2))
    ttk.Checkbutton(l2, text="Strony A4 i A3 zostaw nietkniete", variable=keep_small).pack(anchor="w")
    ttk.Checkbutton(l2, text="Zakladka 20 mm miedzy arkuszami (do sklejania)",
                    variable=overlap).pack(anchor="w")
    ttk.Checkbutton(l2, text="Podpis \"arkusz k/n\" w prawym dolnym narozniku",
                    variable=label).pack(anchor="w")

    l3 = ttk.Frame(opt)
    l3.pack(fill="x", padx=8, pady=(6, 8))
    ttk.Radiobutton(l3, text="Zapis obok oryginalu (nazwa_A3.pdf)",
                    variable=out_mode, value="beside").pack(anchor="w")
    row = ttk.Frame(l3)
    row.pack(fill="x", anchor="w")
    ttk.Radiobutton(row, text="Zapis do folderu:", variable=out_mode, value="folder").pack(side="left")
    ent = ttk.Entry(row, textvariable=out_dir)
    ent.pack(side="left", fill="x", expand=True, padx=6)

    def pick_dir():
        d = filedialog.askdirectory(title="Folder wynikowy")
        if d:
            out_dir.set(d)
            out_mode.set("folder")

    ttk.Button(row, text="Wybierz...", width=12, command=pick_dir).pack(side="left")

    # ---------------- postep ----------------
    pr = ttk.LabelFrame(root, text=" Postep ")
    pr.pack(fill="both", expand=True, padx=10, pady=6)

    cur_lbl = ttk.Label(pr, text="Gotowy do pracy.")
    cur_lbl.pack(anchor="w", padx=8, pady=(8, 2))
    bar_file = ttk.Progressbar(pr, mode="determinate", maximum=1000)
    bar_file.pack(fill="x", padx=8, pady=2)
    bar_all = ttk.Progressbar(pr, mode="determinate", maximum=1000)
    bar_all.pack(fill="x", padx=8, pady=(2, 6))

    logf = ttk.Frame(pr)
    logf.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    log = tk.Text(logf, height=10, wrap="none", font=("Consolas", 9),
                  background="#101418", foreground="#d8e0e6", insertbackground="#d8e0e6")
    lsb = ttk.Scrollbar(logf, orient="vertical", command=log.yview)
    log.configure(yscrollcommand=lsb.set, state="disabled")
    log.pack(side="left", fill="both", expand=True)
    lsb.pack(side="left", fill="y")

    def logmsg(txt):
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        log.configure(state="normal")
        log.insert("end", "[%s] %s\n" % (stamp, txt))
        log.see("end")
        log.configure(state="disabled")

    # ---------------- stopka ----------------
    foot = ttk.Frame(root)
    foot.pack(fill="x", padx=10, pady=(0, 10))

    btn_start = ttk.Button(foot, text="START", width=14)
    btn_start.pack(side="left")
    btn_cancel = ttk.Button(foot, text="Anuluj", width=12, state="disabled")
    btn_cancel.pack(side="left", padx=6)

    def open_out():
        d = state.get("last_dir")
        if d and os.path.isdir(d):
            try:
                os.startfile(d)
            except Exception as e:
                messagebox.showerror(APP_NAME, str(e))
        else:
            messagebox.showinfo(APP_NAME, "Brak folderu wynikowego.")

    btn_open = ttk.Button(foot, text="Otworz folder wynikowy", command=open_out, state="disabled")
    btn_open.pack(side="left", padx=6)
    ttk.Label(foot, text="silnik: %s" % (mu.__doc__.split(":")[0] if getattr(mu, "__doc__", None) else "PyMuPDF"),
              foreground="#666").pack(side="right")

    # ---------------- watek roboczy ----------------
    def worker(paths, o):
        try:
            for idx, path in enumerate(paths):
                if state["cancel"].is_set():
                    break
                q.put(("log", "--- (%d/%d) %s" % (idx + 1, len(paths), os.path.basename(path))))
                q.put(("file_start", idx, len(paths), path))
                try:
                    dst = output_path(path, o)
                    st = process_pdf(
                        path, dst, o,
                        report=lambda **kw: q.put(("progress", kw.get("frac", 0.0), kw.get("msg", ""))),
                        cancel=state["cancel"])
                    issues = verify_pdf(dst)
                    q.put(("log", "    zapisano: %s" % dst))
                    q.put(("log", "    strony %d -> %d (arkusze nowe: %d, nietkniete: %d, skalowane: %d)"
                           % (st["src_pages"], st["out_pages"], st["split_tiles"],
                              st["untouched"], st["scaled"])))
                    for pno, wmm, n in st["split_pages"]:
                        q.put(("log", "      str. %d (%d mm) -> %d arkusz(y)" % (pno, wmm, n)))
                    for w in st["warnings"]:
                        q.put(("log", "    UWAGA: %s" % w))
                    if issues:
                        q.put(("log", "    KONTROLA: " + "; ".join(issues)))
                    else:
                        q.put(("log", "    kontrola: formaty OK, plik sie otwiera i renderuje"))
                    q.put(("log_dir", os.path.dirname(dst)))
                except Cancelled:
                    q.put(("log", "    ANULOWANO - plik wynikowy nie zostal zapisany"))
                    break
                except Exception as e:
                    q.put(("log", "    BLAD: %s" % e))
                    q.put(("log", traceback.format_exc(limit=3).strip()))
                q.put(("file_done", idx, len(paths)))
            q.put(("finished", None))
        except Exception as e:
            q.put(("log", "BLAD KRYTYCZNY: %s" % e))
            q.put(("finished", None))

    def poll():
        try:
            while True:
                msg = q.get_nowait()
                kind = msg[0]
                if kind == "log":
                    logmsg(msg[1])
                elif kind == "progress":
                    frac, txt = msg[1], msg[2]
                    bar_file["value"] = int(frac * 1000)
                    base = state.get("file_index", 0)
                    total_f = max(1, state.get("files_total", 1))
                    cur_lbl.configure(text="Plik %d/%d  -  %s  -  %d%%"
                                      % (base + 1, total_f, txt, int(frac * 100)))
                elif kind == "file_start":
                    state["file_index"] = msg[1]
                    state["files_total"] = msg[2]
                    bar_file["value"] = 0
                elif kind == "file_done":
                    bar_all["value"] = int((msg[1] + 1) / float(max(1, msg[2])) * 1000)
                elif kind == "log_dir":
                    state["last_dir"] = msg[1]
                    btn_open.configure(state="normal")
                elif kind == "finished":
                    state["running"] = False
                    btn_start.configure(state="normal")
                    btn_cancel.configure(state="disabled")
                    bar_file["value"] = 0
                    cur_lbl.configure(text="Zakonczone.")
                    logmsg("=== zakonczone ===")
                    return
        except queue.Empty:
            pass
        root.after(80, poll)

    def start():
        if state["running"]:
            return
        if mu is None:
            messagebox.showerror(APP_NAME, "Brak biblioteki PyMuPDF.\nZainstaluj: pip install pymupdf")
            return
        if not files:
            messagebox.showwarning(APP_NAME, "Dodaj najpierw pliki PDF.")
            return
        if out_mode.get() == "folder":
            if not out_dir.get() or not os.path.isdir(out_dir.get()):
                messagebox.showwarning(APP_NAME, "Wskaz istniejacy folder wynikowy.")
                return
        o = Options(mode=mode.get(), keep_small=keep_small.get(),
                    overlap=overlap.get(), overlap_mm=20.0,
                    label=label.get(),
                    out_mode=out_mode.get(), out_dir=out_dir.get())
        state["running"] = True
        state["cancel"] = threading.Event()
        state["file_index"] = 0
        state["files_total"] = len(files)
        bar_file["value"] = 0
        bar_all["value"] = 0
        btn_start.configure(state="disabled")
        btn_cancel.configure(state="normal")
        logmsg("=== start: %d plik(ow), tryb: %s ===" % (len(files), "podzial 1:1" if o.mode == "split" else "skalowanie"))
        t = threading.Thread(target=worker, args=(list(files), o), daemon=True)
        t.start()
        root.after(80, poll)

    def do_cancel():
        if state["running"] and state["cancel"] is not None:
            state["cancel"].set()
            logmsg("... anulowanie, czekam na biezaca strone")
            btn_cancel.configure(state="disabled")

    btn_start.configure(command=start)
    btn_cancel.configure(command=do_cancel)
    lb.bind("<Delete>", lambda e: remove_sel())

    logmsg("%s %s" % (APP_NAME, VERSION))
    logmsg("Wybierz pliki, ustaw opcje i nacisnij START.")
    root.mainloop()


def main():
    if mu is None:
        msg = "Brak biblioteki PyMuPDF.\nZainstaluj ja komenda:\n\n    pip install pymupdf"
        try:
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk(); r.withdraw()
            messagebox.showerror(APP_NAME, msg)
            return
        except Exception:
            print(msg)
            return
    run_gui()


if __name__ == "__main__":
    main()
