"""
PDF Tools — Convertir en Word & Pivoter les pages
Dépendances : pip install pdf2docx pypdf
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, os, sys
from pathlib import Path

# ── Dépendances ───────────────────────────────────────────────────────────────
for pkg in ["pdf2docx", "pypdf"]:
    try:
        __import__(pkg)
    except ImportError:
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

from pdf2docx import Converter
from pypdf import PdfReader, PdfWriter

# ── Palette ───────────────────────────────────────────────────────────────────
BG      = "#1e1e2e"
SURF    = "#2a2a3e"
SURF2   = "#32324a"
ACCENT  = "#7c6ef7"
AHOV    = "#6b5de6"
TEXT    = "#e2e2f0"
SUB     = "#9090b0"
SUCCESS = "#4ecca3"
ERROR   = "#ff6b6b"
WARN    = "#f5a623"
BORDER  = "#3a3a52"


# ─────────────────────────────────────────────────────────────────────────────
# ScrollableFrame
# ─────────────────────────────────────────────────────────────────────────────
class ScrollableFrame(tk.Frame):
    def __init__(self, master, bg=BG, **kw):
        super().__init__(master, bg=bg, **kw)
        self._canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self._sb     = ttk.Scrollbar(self, orient="vertical",
                                     command=self._canvas.yview)
        self.inner   = tk.Frame(self._canvas, bg=bg)
        self._win_id = self._canvas.create_window((0,0), window=self.inner, anchor="nw")
        self._canvas.configure(yscrollcommand=self._sb.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        self._sb.pack(side="right", fill="y")
        self.inner.bind("<Configure>", self._on_inner)
        self._canvas.bind("<Configure>", self._on_canvas)
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self._canvas.bind_all(seq, self._on_scroll)

    def _on_inner(self, _=None):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas(self, event):
        self._canvas.itemconfig(self._win_id, width=event.width)

    def _on_scroll(self, event):
        if   event.num == 4: self._canvas.yview_scroll(-1, "units")
        elif event.num == 5: self._canvas.yview_scroll( 1, "units")
        else:                self._canvas.yview_scroll(int(-event.delta/120), "units")

    def scroll_top(self):
        self._canvas.yview_moveto(0)


# ─────────────────────────────────────────────────────────────────────────────
# RoundedButton
# ─────────────────────────────────────────────────────────────────────────────
class RoundedButton(tk.Canvas):
    def __init__(self, master, text, command,
                 width=210, height=42, color=ACCENT, hover=AHOV, fg=TEXT, **kw):
        super().__init__(master, width=width, height=height,
                         bg=BG, bd=0, highlightthickness=0, **kw)
        self._cmd = command
        self.color, self.hover, self.fg = color, hover, fg
        self.text, self._on = text, True
        self._draw(color)
        self.bind("<Button-1>", lambda e: self._cmd() if self._on else None)
        self.bind("<Enter>",    lambda e: self._draw(hover) if self._on else None)
        self.bind("<Leave>",    lambda e: self._draw(color) if self._on else None)

    def _draw(self, fill):
        self.delete("all")
        r=10; w,h = int(self["width"]), int(self["height"])
        for x0,y0,x1,y1,s,e in [
            (0,0,2*r,2*r,90,90),(w-2*r,0,w,2*r,0,90),
            (0,h-2*r,2*r,h,180,90),(w-2*r,h-2*r,w,h,270,90)]:
            self.create_arc(x0,y0,x1,y1,start=s,extent=e,fill=fill,outline=fill)
        self.create_rectangle(r,0,w-r,h,fill=fill,outline=fill)
        self.create_rectangle(0,r,w,h-r,fill=fill,outline=fill)
        self.create_text(w//2,h//2,text=self.text,fill=self.fg,
                         font=("Segoe UI",10,"bold"))

    def enable(self):
        self._on=True;  self.config(cursor="hand2"); self._draw(self.color)

    def disable(self):
        self._on=False; self.config(cursor="");       self._draw(BORDER)

    def set_text(self, t):
        self.text=t; self._draw(self.color if self._on else BORDER)


# ─────────────────────────────────────────────────────────────────────────────
# DropZone
# ─────────────────────────────────────────────────────────────────────────────
class DropZone(tk.Frame):
    def __init__(self, master, on_file, **kw):
        super().__init__(master, bg=SURF, highlightthickness=2,
                         highlightbackground=BORDER, **kw)
        self._cb = on_file
        self._icon  = tk.Label(self, text="📄", font=("Segoe UI",28), bg=SURF, fg=SUB)
        self._title = tk.Label(self, text="Cliquer pour choisir un PDF",
                               font=("Segoe UI",11,"bold"), bg=SURF, fg=TEXT)
        self._sub   = tk.Label(self, text="ou glisser-déposer ici",
                               font=("Segoe UI",9), bg=SURF, fg=SUB)
        for w in (self._icon, self._title, self._sub):
            w.pack(pady=3)
        self._sub.pack(pady=(0,14))
        for w in [self]+list(self.winfo_children()):
            w.bind("<Button-1>", self._browse)

    def _browse(self, _=None):
        p = filedialog.askopenfilename(
            title="Sélectionner un PDF",
            filetypes=[("Fichiers PDF","*.pdf"),("Tous","*.*")])
        if p:
            self._icon.config(text="✅", fg=SUCCESS)
            self._title.config(text=Path(p).name, fg=SUCCESS)
            self._sub.config(text="Cliquer pour changer")
            self.config(highlightbackground=SUCCESS)
            self._cb(p)


# ─────────────────────────────────────────────────────────────────────────────
# App
# ─────────────────────────────────────────────────────────────────────────────
class App(tk.Tk):
    ANGLES = {"Aucune": 0, "90° ↻": 90, "180° ↕": 180, "270° ↺": 270}
    MODES  = ["Convertir en Word (.docx)", "Pivoter et sauvegarder (PDF)"]

    def __init__(self):
        super().__init__()
        self.title("PDF Tools — Convertir & Pivoter")
        self.configure(bg=BG)
        self.resizable(True, True)
        self._center(560, 700)

        self.pdf_path   = tk.StringVar()
        self.out_path   = tk.StringVar()
        self.mode       = tk.StringVar(value=self.MODES[0])
        self.rot_global = tk.StringVar(value="Aucune")
        self.rot_scope  = tk.StringVar(value="toutes")
        self.start_pg   = tk.IntVar(value=1)
        self.end_pg     = tk.IntVar(value=1)
        self.num_pages  = 0
        self.working    = False

        self._build()

    def _center(self, w, h):
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.minsize(460, 500)

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        P = dict(padx=28)

        # En-tête fixe (hors scroll)
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", pady=(18,0))
        tk.Label(hdr, text="PDF Tools", font=("Segoe UI",22,"bold"),
                 bg=BG, fg=ACCENT).pack()
        tk.Label(hdr, text="Convertir en Word  •  Pivoter les pages",
                 font=("Segoe UI",10), bg=BG, fg=SUB).pack(pady=(2,10))

        # Zone scrollable
        self._sf = ScrollableFrame(self)
        self._sf.pack(fill="both", expand=True)
        inn = self._sf.inner

        # Barre de progression + statut (fixe en bas)
        bot = tk.Frame(self, bg=BG)
        bot.pack(fill="x", pady=(4,0))

        s = ttk.Style(); s.theme_use("clam")
        s.configure("P.Horizontal.TProgressbar",
                    troughcolor=SURF, background=ACCENT,
                    bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT)
        self.progress = ttk.Progressbar(bot, mode="indeterminate",
                                        style="P.Horizontal.TProgressbar")
        self.progress.pack(fill="x", padx=28, pady=(0,4))
        self.status_lbl = tk.Label(bot, text="En attente d'un fichier PDF…",
                                   font=("Segoe UI",9), bg=BG, fg=SUB)
        self.status_lbl.pack(pady=(0,10))

        # ── Contenu scrollable ──

        # 1. Drop zone
        self.drop = DropZone(inn, on_file=self._on_pdf, cursor="hand2")
        self.drop.pack(fill="x", **P, pady=(14,0))

        self._sep(inn)

        # 2. Mode
        self._lbl(inn, "Mode d'opération", **P)
        for m in self.MODES:
            tk.Radiobutton(inn, text=m, variable=self.mode, value=m,
                           command=self._on_mode_change,
                           bg=BG, fg=TEXT, selectcolor=SURF,
                           activebackground=BG, font=("Segoe UI",10)
                           ).pack(anchor="w", padx=42, pady=2)

        self._sep(inn)

        # 3. Angle de rotation
        self._lbl(inn, "Rotation", **P)
        self._lbl(inn, "Angle :", padx=42, color=SUB, size=9)

        rot_row = tk.Frame(inn, bg=BG)
        rot_row.pack(anchor="w", padx=42, pady=(4,10))
        self._rot_rbs = {}
        for lbl in self.ANGLES:
            rb = tk.Radiobutton(
                rot_row, text=lbl, variable=self.rot_global, value=lbl,
                command=self._refresh_rot,
                bg=SURF, fg=ACCENT, selectcolor=SURF,
                activebackground=SURF, activeforeground=ACCENT,
                relief="flat", padx=12, pady=7,
                font=("Segoe UI",10,"bold"),
                indicatoron=False, borderwidth=0,
                highlightthickness=1, highlightbackground=BORDER,
                cursor="hand2")
            rb.pack(side="left", padx=(0,6))
            self._rot_rbs[lbl] = rb
        self._refresh_rot()

        # 4. Portée
        self._lbl(inn, "Appliquer sur :", padx=42, color=SUB, size=9)

        for txt, val in [("Toutes les pages", "toutes"),
                         ("Une plage de pages spécifique", "selection")]:
            tk.Radiobutton(inn, text=txt, variable=self.rot_scope, value=val,
                           command=self._on_scope,
                           bg=BG, fg=TEXT, selectcolor=SURF,
                           activebackground=BG, font=("Segoe UI",10)
                           ).pack(anchor="w", padx=54, pady=2)

        # Spinbox plage
        self._range_f = tk.Frame(inn, bg=BG)
        self._range_f.pack(anchor="w", padx=68, pady=(6,4))

        tk.Label(self._range_f, text="De la page", bg=BG, fg=SUB,
                 font=("Segoe UI",9)).grid(row=0, column=0, padx=(0,6))
        self._sp_start = tk.Spinbox(
            self._range_f, from_=1, to=9999, textvariable=self.start_pg,
            width=5, bg=SURF, fg=TEXT, insertbackground=TEXT,
            buttonbackground=SURF2, relief="flat",
            font=("Segoe UI",10), state="disabled")
        self._sp_start.grid(row=0, column=1, padx=(0,18))

        tk.Label(self._range_f, text="à la page", bg=BG, fg=SUB,
                 font=("Segoe UI",9)).grid(row=0, column=2, padx=(0,6))
        self._sp_end = tk.Spinbox(
            self._range_f, from_=1, to=9999, textvariable=self.end_pg,
            width=5, bg=SURF, fg=TEXT, insertbackground=TEXT,
            buttonbackground=SURF2, relief="flat",
            font=("Segoe UI",10), state="disabled")
        self._sp_end.grid(row=0, column=3)

        self._pg_info = tk.Label(inn, text="", bg=BG, fg=SUB,
                                 font=("Segoe UI",8,"italic"))
        self._pg_info.pack(anchor="w", padx=68, pady=(0,4))

        self._sep(inn)

        # 5. Dossier de sortie
        self._lbl(inn, "Dossier de sortie", **P)
        out_row = tk.Frame(inn, bg=SURF, highlightthickness=1,
                           highlightbackground=BORDER)
        out_row.pack(fill="x", **P, pady=(4,14))
        tk.Entry(out_row, textvariable=self.out_path,
                 bg=SURF, fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=("Segoe UI",10), bd=8
                 ).pack(side="left", fill="x", expand=True)
        tk.Button(out_row, text="Parcourir", command=self._browse_out,
                  bg=ACCENT, fg=TEXT, relief="flat", bd=0,
                  font=("Segoe UI",9,"bold"), padx=10,
                  activebackground=AHOV, activeforeground=TEXT,
                  cursor="hand2").pack(side="right", pady=2, padx=2)

        # 6. Bouton action
        self._sep(inn, pady=2)
        self.btn = RoundedButton(inn, text="⚡  Convertir en Word",
                                 command=self._start, width=220, height=44)
        self.btn.pack(pady=14)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _sep(self, p, pady=8):
        tk.Frame(p, bg=BORDER, height=1).pack(fill="x", padx=28, pady=pady)

    def _lbl(self, p, text, padx=28, size=10, bold=True, color=TEXT):
        tk.Label(p, text=text, bg=BG, fg=color,
                 font=("Segoe UI", size, "bold" if bold else "normal")
                 ).pack(anchor="w", padx=padx, pady=(6,2))

    def _status(self, msg, color=SUB):
        self.status_lbl.config(text=msg, fg=color)

    def _refresh_rot(self):
        sel = self.rot_global.get()
        for lbl, rb in self._rot_rbs.items():
            a = lbl == sel
            rb.config(bg=SURF if a else BG, fg=ACCENT if a else TEXT,
                      highlightbackground=ACCENT if a else BORDER,
                      font=("Segoe UI",10,"bold" if a else "normal"))

    def _on_mode_change(self):
        is_word = self.mode.get() == self.MODES[0]
        self.btn.set_text("⚡  Convertir en Word" if is_word
                          else "💾  Pivoter & Sauvegarder")

    def _on_scope(self):
        sel = self.rot_scope.get() == "selection"
        state = "normal" if sel else "disabled"
        self._sp_start.config(state=state)
        self._sp_end.config(state=state)

    def _on_pdf(self, path):
        self.pdf_path.set(path)
        self.out_path.set(str(Path(path).parent))
        try:
            n = len(PdfReader(path).pages)
            self.num_pages = n
            self.start_pg.set(1)
            self.end_pg.set(n)
            self._sp_start.config(to=n)
            self._sp_end.config(to=n)
            self._pg_info.config(
                text=f"Ce PDF contient {n} page{'s' if n>1 else ''}  (1 à {n})")
        except Exception:
            self._pg_info.config(text="")
        self._status(f"Fichier sélectionné : {Path(path).name}", SUB)
        self._sf.scroll_top()

    def _browse_out(self):
        d = filedialog.askdirectory(title="Dossier de sortie")
        if d: self.out_path.set(d)

    # ── Lancement ─────────────────────────────────────────────────────────────
    def _start(self):
        if self.working: return
        pdf     = self.pdf_path.get().strip()
        out_dir = self.out_path.get().strip()

        if not pdf:
            messagebox.showwarning("Fichier manquant","Sélectionnez un PDF."); return
        if not os.path.isfile(pdf):
            messagebox.showerror("Introuvable", f"Fichier introuvable :\n{pdf}"); return
        if not out_dir:
            messagebox.showwarning("Dossier manquant","Choisissez un dossier de sortie."); return

        angle   = self.ANGLES[self.rot_global.get()]
        is_word = self.mode.get() == self.MODES[0]
        scope   = self.rot_scope.get()
        pg_from = self.start_pg.get() - 1   # 0-indexé
        pg_to   = self.end_pg.get()          # exclusif dans range()
        stem    = Path(pdf).stem
        out     = os.path.join(out_dir, stem + (".docx" if is_word else "_rotated.pdf"))

        if scope == "selection" and self.num_pages > 0:
            if pg_from < 0 or pg_to > self.num_pages or pg_from >= pg_to:
                messagebox.showwarning("Plage invalide",
                    f"La plage doit être entre 1 et {self.num_pages},\n"
                    "et la page de début doit être < page de fin."); return

        if not is_word and angle == 0:
            messagebox.showinfo("Aucune rotation","Choisissez un angle de rotation."); return

        self.working = True
        self.btn.disable()
        self.progress.start(12)

        if is_word:
            self._status("Conversion en cours…", ACCENT)
            threading.Thread(target=self._do_convert,
                args=(pdf, out, angle, scope, pg_from, pg_to), daemon=True).start()
        else:
            self._status("Rotation en cours…", WARN)
            threading.Thread(target=self._do_rotate,
                args=(pdf, out, angle, scope, pg_from, pg_to), daemon=True).start()

    # ── Workers ───────────────────────────────────────────────────────────────
    def _do_convert(self, pdf, docx, angle, scope, pg_from, pg_to):
        try:
            src, tmp = pdf, None
            if angle != 0:
                tmp = str(Path(pdf).parent / (Path(pdf).stem + "_tmp_rot.pdf"))
                self._rotate_pdf(pdf, tmp, angle, scope, pg_from, pg_to)
                src = tmp
            cv = Converter(src)
            cv.convert(docx)
            cv.close()
            if tmp and os.path.exists(tmp): os.remove(tmp)
            self.after(0, self._ok, docx, "Converti en Word")
        except Exception as ex:
            self.after(0, self._err, str(ex))

    def _do_rotate(self, pdf, out, angle, scope, pg_from, pg_to):
        try:
            self._rotate_pdf(pdf, out, angle, scope, pg_from, pg_to)
            self.after(0, self._ok, out, "PDF pivoté sauvegardé")
        except Exception as ex:
            self.after(0, self._err, str(ex))

    @staticmethod
    def _rotate_pdf(src, dst, degrees, scope, pg_from, pg_to):
        reader = PdfReader(src)
        writer = PdfWriter()
        for i, page in enumerate(reader.pages):
            if scope == "toutes" or (scope == "selection" and pg_from <= i < pg_to):
                page.rotate(degrees)
            writer.add_page(page)
        with open(dst, "wb") as f:
            writer.write(f)

    # ── Résultats ─────────────────────────────────────────────────────────────
    def _ok(self, out, msg):
        self._reset()
        self._status(f"✅  {msg} → {Path(out).name}", SUCCESS)
        if messagebox.askyesno("Succès", f"{msg} !\n\n{out}\n\nOuvrir le dossier ?"):
            self._open(Path(out).parent)

    def _err(self, msg):
        self._reset()
        self._status(f"❌  {msg}", ERROR)
        messagebox.showerror("Erreur", msg)

    def _reset(self):
        self.working = False
        self.progress.stop()
        self.btn.enable()

    @staticmethod
    def _open(path):
        import subprocess, platform
        s = platform.system()
        if   s == "Windows": os.startfile(path)
        elif s == "Darwin":  subprocess.Popen(["open", str(path)])
        else:                subprocess.Popen(["xdg-open", str(path)])


if __name__ == "__main__":
    App().mainloop()
