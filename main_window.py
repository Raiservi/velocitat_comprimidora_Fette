import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from config import DIRECTORI_ENTRADA_PER_DEFECTE, FILTRE_CSV_PER_DEFECTE, NOM_FITXER_ICONA

class MainWindow:
    def __init__(self, procesador):
        self.procesador = procesador
        self.root = tk.Tk()
        self.root.title("Calcul de velocitats Fette")
        self.root.geometry("420x340")
        self.root.resizable(False, False)
        ruta_icono = Path(__file__).resolve().parent.parent / NOM_FITXER_ICONA
        if ruta_icono.exists():
            try:
                self.root.iconbitmap(str(ruta_icono))
            except Exception:
                pass
        self._build()

    def _build(self):
        root = self.root
        tk.Label(root, text="Directori on hi ha els arxius:").pack(anchor="w", padx=10, pady=(15, 2))
        frame_path = tk.Frame(root); frame_path.pack(fill="x", padx=10)
        self.entry_path = tk.Entry(frame_path, width=30); self.entry_path.pack(side="left", fill="x", expand=True)
        self.entry_path.insert(0, str(DIRECTORI_ENTRADA_PER_DEFECTE))
        tk.Button(frame_path, text="Seleccionar", command=self._triar_entrada).pack(side="left", padx=5)

        tk.Label(root, text="Directori de sortida (buit = mateixa carpeta):").pack(anchor="w", padx=10, pady=(10, 2))
        frame_sortida = tk.Frame(root); frame_sortida.pack(fill="x", padx=10)
        self.entry_sortida = tk.Entry(frame_sortida, width=35); self.entry_sortida.pack(side="left", fill="x", expand=True)
        tk.Button(frame_sortida, text="Seleccionar", command=self._triar_sortida).pack(side="left", padx=5)

        tk.Label(root, text="Filtre dels csv:").pack(anchor="w", padx=10, pady=(15, 2))
        frame_ext = tk.Frame(root); frame_ext.pack(fill="x", padx=12)
        self.entry_ext = tk.Entry(frame_ext, width=35); self.entry_ext.insert(0, FILTRE_CSV_PER_DEFECTE); self.entry_ext.pack(side="left")

        self.progress = ttk.Progressbar(root, mode="determinate", length=360)
        self.progress.pack(padx=10, pady=(15, 5))
        self.label_status = tk.Label(root, text=""); self.label_status.pack()

        frame_botons = tk.Frame(root); frame_botons.pack(pady=10)
        tk.Button(frame_botons, text="Processar", command=self._accio_ok, width=18, height=2, bg="#4CAF50", fg="white", font=("Arial", 10, "bold")).pack(side="left", padx=10)
        tk.Button(frame_botons, text="Sortir", command=self.root.destroy, width=12, height=2, bg="#f44336", fg="white", font=("Arial", 10, "bold")).pack(side="left", padx=10)

    def _triar_entrada(self):
        d = filedialog.askdirectory(title="Selecciona directori d'entrada")
        if d:
            self.entry_path.delete(0, tk.END); self.entry_path.insert(0, d)
    def _triar_sortida(self):
        d = filedialog.askdirectory(title="Selecciona directori de SORTIDA")
        if d:
            self.entry_sortida.delete(0, tk.END); self.entry_sortida.insert(0, d)

    def _accio_ok(self):
        directori = self.entry_path.get().strip()
        filtre = self.entry_ext.get().strip() or FILTRE_CSV_PER_DEFECTE
        dir_sortida = self.entry_sortida.get().strip() or None
        if not directori or not Path(directori).exists():
            messagebox.showerror("Error", "Has de seleccionar un directori valid", parent=self.root)
            return
        threading.Thread(target=self._procesar_en_hilo, args=(directori, filtre, dir_sortida), daemon=True).start()

    def _procesar_en_hilo(self, directori, filtre, dir_sortida):
        def on_progres(actual, total, nombre):
            self.root.after(0, lambda: self._update_progress(actual, total, nombre))
        resultado = self.procesador.procesar(directori, filtre, dir_sortida, on_progres=on_progres)
        self.root.after(0, lambda: self._mostrar_resultado(resultado))

    def _update_progress(self, actual, total, nombre):
        self.progress["maximum"] = total
        self.progress["value"] = actual
        self.label_status.config(text=f"{actual}/{total} - {nombre}")

    def _mostrar_resultado(self, r):
        errores = r["errors"][:20]
        msg = f"CSV trobats: {r['total']}\nProcessats: {r['ok']}\nOmesos: {r['omesos']}\nErrors: {len(r['errors'])}\n\n" + ("\n".join(errores) if errores else "Cap")
        messagebox.showinfo("Fet!!!!!!", msg, parent=self.root)
        self.label_status.config(text="Fet")

    def run(self):
        self.root.mainloop()