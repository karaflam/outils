#!/usr/bin/env python3
"""
merge_pdf_gui.py — Fusionneur de PDFs avec interface graphique
Dépendances : pypdf
Lancer      : python merge_pdf_gui.py
"""

import os
import sys
import threading
from pathlib import Path

# ── Vérification des dépendances ────────────────────────────────────────────
try:
    from pypdf import PdfReader, PdfWriter
except ImportError:
    import subprocess
    print("Installation de pypdf…")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pypdf"])
    from pypdf import PdfReader, PdfWriter

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    sys.exit(
        "❌ tkinter est introuvable.\n"
        "   • Ubuntu/Debian : sudo apt install python3-tk\n"
        "   • Fedora        : sudo dnf install python3-tkinter\n"
        "   • macOS         : tkinter est inclus avec Python officiel\n"
        "   • Windows       : tkinter est inclus par défaut"
    )

# ── Utilitaires ─────────────────────────────────────────────────────────────

def human_size(n: int) -> str:
    for u in ("o", "Ko", "Mo", "Go"):
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} To"


def merge_pdfs(files: list[str], output: str, compression: str,
               progress_cb=None, log_cb=None) -> dict:
    """Fusionne les PDFs et retourne des stats."""

    def log(msg):
        if log_cb:
            log_cb(msg)

    writer = PdfWriter()
    total_input = sum(Path(f).stat().st_size for f in files)
    total_pages = 0

    for i, f in enumerate(files):
        try:
            reader = PdfReader(f)
            for page in reader.pages:
                writer.add_page(page)
                total_pages += 1
            log(f"✔  {Path(f).name}  ({len(reader.pages)} pages)")
        except Exception as e:
            log(f"⚠  Erreur : {Path(f).name} → {e}")
        if progress_cb:
            progress_cb(int((i + 1) / len(files) * 80))

    log("🗜  Compression en cours…")
    for page in writer.pages:
        page.compress_content_streams()

    if compression in ("moyen", "fort"):
        writer.compress_identical_objects(remove_identicals=True, remove_orphans=True)

    if progress_cb:
        progress_cb(90)

    with open(output, "wb") as fh:
        writer.write(fh)

    if progress_cb:
        progress_cb(100)

    out_size = Path(output).stat().st_size
    gain = total_input - out_size
    pct = gain / total_input * 100 if total_input else 0

    return {
        "pages": total_pages,
        "taille_entree": total_input,
        "taille_sortie": out_size,
        "gain": gain,
        "pct": pct,
    }


# ── Interface graphique ──────────────────────────────────────────────────────

class App(tk.Tk):
    FOND       = "#0f1117"
    SURFACE    = "#1a1d27"
    BORDURE    = "#2a2d3e"
    ACCENT     = "#6c63ff"
    ACCENT2    = "#a78bfa"
    TEXTE      = "#e8e8f0"
    TEXTE_SEC  = "#7c7d8a"
    SUCCES     = "#4ade80"
    ERREUR     = "#f87171"

    def __init__(self):
        super().__init__()
        self.title("PDF Merger")
        self.geometry("720x680")
        self.minsize(600, 560)
        self.configure(bg=self.FOND)
        self.resizable(True, True)

        self.files: list[str] = []
        self.compression = tk.StringVar(value="moyen")

        self._build_ui()

    # ── Construction de l'UI ────────────────────────────────────────────────

    def _build_ui(self):
        # Titre
        header = tk.Frame(self, bg=self.FOND)
        header.pack(fill="x", padx=28, pady=(24, 0))

        tk.Label(
            header, text="PDF Merger",
            font=("Georgia", 26, "bold"),
            fg=self.ACCENT2, bg=self.FOND,
        ).pack(side="left")

        tk.Label(
            header, text="  fusionner · compresser · simplifier",
            font=("Courier", 10),
            fg=self.TEXTE_SEC, bg=self.FOND,
        ).pack(side="left", pady=(8, 0))

        self._sep()

        # Zone liste de fichiers
        lf = tk.LabelFrame(
            self, text="  Fichiers PDF  ",
            font=("Georgia", 10, "italic"),
            fg=self.ACCENT2, bg=self.SURFACE,
            bd=1, relief="flat",
            highlightbackground=self.BORDURE, highlightthickness=1,
        )
        lf.pack(fill="both", expand=True, padx=24, pady=(0, 10))

        # Listbox + scrollbar
        list_frame = tk.Frame(lf, bg=self.SURFACE)
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        sb = tk.Scrollbar(list_frame, bg=self.BORDURE, troughcolor=self.SURFACE)
        sb.pack(side="right", fill="y")

        self.listbox = tk.Listbox(
            list_frame,
            bg=self.FOND, fg=self.TEXTE,
            selectbackground=self.ACCENT, selectforeground="#fff",
            font=("Courier", 10),
            bd=0, highlightthickness=0,
            activestyle="none",
            yscrollcommand=sb.set,
        )
        self.listbox.pack(fill="both", expand=True)
        sb.config(command=self.listbox.yview)

        # Hint drag-and-drop (label informatif)
        self.hint = tk.Label(
            lf,
            text="Cliquez sur  + Ajouter  pour sélectionner vos PDFs",
            font=("Courier", 9), fg=self.TEXTE_SEC, bg=self.SURFACE,
        )
        self.hint.pack(pady=(0, 6))

        # Boutons gestion liste
        btn_row = tk.Frame(self, bg=self.FOND)
        btn_row.pack(fill="x", padx=24, pady=(0, 8))

        self._btn(btn_row, "+ Ajouter",    self._add_files,  self.ACCENT).pack(side="left", padx=(0, 6))
        self._btn(btn_row, "↑ Monter",     self._move_up,    self.SURFACE).pack(side="left", padx=(0, 6))
        self._btn(btn_row, "↓ Descendre",  self._move_down,  self.SURFACE).pack(side="left", padx=(0, 6))
        self._btn(btn_row, "✕ Retirer",    self._remove,     self.SURFACE).pack(side="left", padx=(0, 6))
        self._btn(btn_row, "🗑 Tout vider", self._clear,      self.SURFACE).pack(side="left")

        self._sep()

        # Options
        opt_row = tk.Frame(self, bg=self.FOND)
        opt_row.pack(fill="x", padx=24, pady=(0, 12))

        tk.Label(opt_row, text="Compression :", font=("Georgia", 10),
                 fg=self.TEXTE, bg=self.FOND).pack(side="left")

        for val, label in [("faible", "Faible"), ("moyen", "Moyenne ✓"), ("fort", "Forte")]:
            tk.Radiobutton(
                opt_row, text=label, variable=self.compression, value=val,
                bg=self.FOND, fg=self.TEXTE, selectcolor=self.SURFACE,
                activebackground=self.FOND, activeforeground=self.ACCENT2,
                font=("Courier", 10),
            ).pack(side="left", padx=10)

        # Barre de progression
        style = ttk.Style(self)
        style.theme_use("default")
        style.configure(
            "Violet.Horizontal.TProgressbar",
            troughcolor=self.SURFACE, background=self.ACCENT,
            bordercolor=self.BORDURE, lightcolor=self.ACCENT, darkcolor=self.ACCENT,
        )

        self.progress = ttk.Progressbar(
            self, style="Violet.Horizontal.TProgressbar",
            orient="horizontal", length=100, mode="determinate",
        )
        self.progress.pack(fill="x", padx=24, pady=(0, 8))

        # Log
        self.log_text = tk.Text(
            self, height=6,
            bg=self.SURFACE, fg=self.TEXTE_SEC,
            font=("Courier", 9), bd=0,
            highlightthickness=1, highlightbackground=self.BORDURE,
            state="disabled",
        )
        self.log_text.pack(fill="x", padx=24, pady=(0, 12))

        # Bouton fusionner
        self.merge_btn = self._btn(
            self, "⚡  FUSIONNER LES PDFs", self._start_merge,
            self.ACCENT, big=True,
        )
        self.merge_btn.pack(padx=24, pady=(0, 20), fill="x")

    # ── Widgets helpers ─────────────────────────────────────────────────────

    def _sep(self):
        tk.Frame(self, bg=self.BORDURE, height=1).pack(fill="x", padx=24, pady=10)

    def _btn(self, parent, text, cmd, color, big=False):
        font = ("Georgia", 12, "bold") if big else ("Courier", 9)
        pady = 14 if big else 6
        b = tk.Button(
            parent, text=text, command=cmd,
            bg=color, fg=self.TEXTE,
            activebackground=self.ACCENT2, activeforeground="#fff",
            relief="flat", bd=0, cursor="hand2",
            font=font, padx=16, pady=pady,
        )
        return b

    # ── Actions liste ───────────────────────────────────────────────────────

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title="Sélectionner des PDFs",
            filetypes=[("Fichiers PDF", "*.pdf"), ("Tous", "*.*")],
        )
        added = 0
        for p in paths:
            if p not in self.files:
                self.files.append(p)
                self.listbox.insert("end", f"  {Path(p).name}")
                added += 1
        if added:
            self._update_hint()
            self._log(f"📥 {added} fichier(s) ajouté(s).")

    def _move_up(self):
        sel = self.listbox.curselection()
        if not sel or sel[0] == 0:
            return
        i = sel[0]
        self.files[i - 1], self.files[i] = self.files[i], self.files[i - 1]
        text = self.listbox.get(i)
        self.listbox.delete(i)
        self.listbox.insert(i - 1, text)
        self.listbox.selection_set(i - 1)

    def _move_down(self):
        sel = self.listbox.curselection()
        if not sel or sel[0] == len(self.files) - 1:
            return
        i = sel[0]
        self.files[i], self.files[i + 1] = self.files[i + 1], self.files[i]
        text = self.listbox.get(i)
        self.listbox.delete(i)
        self.listbox.insert(i + 1, text)
        self.listbox.selection_set(i + 1)

    def _remove(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        i = sel[0]
        self.listbox.delete(i)
        del self.files[i]
        self._update_hint()

    def _clear(self):
        self.listbox.delete(0, "end")
        self.files.clear()
        self._update_hint()

    def _update_hint(self):
        n = len(self.files)
        if n == 0:
            self.hint.config(text="Cliquez sur  + Ajouter  pour sélectionner vos PDFs")
        else:
            total = sum(Path(f).stat().st_size for f in self.files)
            self.hint.config(text=f"{n} fichier(s) sélectionné(s)  •  {human_size(total)} au total")

    # ── Fusion ──────────────────────────────────────────────────────────────

    def _start_merge(self):
        if not self.files:
            messagebox.showwarning("Aucun fichier", "Ajoutez au moins un PDF avant de fusionner.")
            return

        output = filedialog.asksaveasfilename(
            title="Enregistrer le PDF fusionné",
            defaultextension=".pdf",
            filetypes=[("Fichier PDF", "*.pdf")],
            initialfile="fusion.pdf",
        )
        if not output:
            return

        self.merge_btn.config(state="disabled", text="Fusion en cours…")
        self.progress["value"] = 0
        self._clear_log()

        def run():
            try:
                stats = merge_pdfs(
                    files=self.files,
                    output=output,
                    compression=self.compression.get(),
                    progress_cb=lambda v: self.after(0, lambda: self._set_progress(v)),
                    log_cb=lambda m: self.after(0, lambda msg=m: self._log(msg)),
                )
                self.after(0, lambda: self._on_done(stats, output))
            except Exception as e:
                self.after(0, lambda: self._on_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _set_progress(self, val):
        self.progress["value"] = val

    def _on_done(self, stats, output):
        self.merge_btn.config(state="normal", text="⚡  FUSIONNER LES PDFs")
        gain_txt = (
            f"{human_size(stats['gain'])} économisés ({stats['pct']:.1f} %)"
            if stats["gain"] > 0 else "fichier déjà optimisé"
        )
        self._log(f"\n✅ Terminé ! {stats['pages']} pages · {human_size(stats['taille_sortie'])} · {gain_txt}")
        messagebox.showinfo(
            "Fusion réussie ✅",
            f"Fichier créé :\n{output}\n\n"
            f"Pages      : {stats['pages']}\n"
            f"Taille     : {human_size(stats['taille_sortie'])}\n"
            f"Gain       : {gain_txt}",
        )

    def _on_error(self, msg):
        self.merge_btn.config(state="normal", text="⚡  FUSIONNER LES PDFs")
        self._log(f"❌ Erreur : {msg}")
        messagebox.showerror("Erreur", msg)

    # ── Log ─────────────────────────────────────────────────────────────────

    def _log(self, msg):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")


# ── Point d'entrée ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = App()
    app.mainloop()