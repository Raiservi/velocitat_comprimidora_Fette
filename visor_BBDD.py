import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from config import RUTA_DB
from database import Database
from config import RUTA_DB

class VisorSQLite:
    def __init__(self, root):
        self.root = root
        self.root.title("Visor SQLite Local")
        self.root.geometry("850x500")
        self.conexion = None

        # Barra superior amb botons i selector de taules
        frame_top = tk.Frame(root, pady=10, padx=10)
        frame_top.pack(fill=tk.X)

        btn_abrir = tk.Button(frame_top, text="📂 Obrir Base de Dades (.db)", command=self.abrir_db, bg="#0078D7", fg="white", padx=10)
        btn_abrir.pack(side=tk.LEFT, padx=(0, 15))

        tk.Label(frame_top, text="Selecciona una taula:").pack(side=tk.LEFT)
        self.combo_tablas = ttk.Combobox(frame_top, state="readonly", width=30)
        self.combo_tablas.pack(side=tk.LEFT, padx=5)
        self.combo_tablas.bind("<<ComboboxSelected>>", self.cargar_datos)

        btn_refrescar = tk.Button(frame_top, text="🔄 Actualitzar", command=self.cargar_datos)
        btn_refrescar.pack(side=tk.LEFT, padx=5)

        # Taula central amb barres de desplaçament
        frame_tabla = tk.Frame(root, padx=10, pady=5)
        frame_tabla.pack(fill=tk.BOTH, expand=True)

        scroll_y = ttk.Scrollbar(frame_tabla, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(frame_tabla, orient=tk.HORIZONTAL)

        self.tree = ttk.Treeview(frame_tabla, yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)

        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)

        if RUTA_DB.is_file():
            try:
                Database(RUTA_DB).crear_tablas()
                self._carregar_db(str(RUTA_DB))
            except Exception as exc:
                messagebox.showerror(
                    "Error",
                    f"No s'ha pogut preparar la base de dades:\n{exc}",
                    parent=self.root,
                )

    def abrir_db(self):
        ruta = filedialog.askopenfilename(
            title="Selecciona la teva base de dades SQLite",
            filetypes=[("Bases de dades SQLite", "*.db *.sqlite *.sqlite3"), ("Tots els arxius", "*.*")]
        )
        if not ruta:
            return

        self._carregar_db(ruta)

    def _carregar_db(self, ruta):
        try:
            if self.conexion:
                self.conexion.close()
            self.conexion = sqlite3.connect(ruta)
            cursor = self.conexion.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tablas = [fila[0] for fila in cursor.fetchall()]

            self.combo_tablas["values"] = tablas
            if tablas:
                tabla_resumen = next(
                    (i for i, tabla in enumerate(tablas)
                     if tabla.casefold() == "resumenlotes"),
                    0,
                )
                self.combo_tablas.current(tabla_resumen)
                self.cargar_datos()
            else:
                messagebox.showinfo("Buit", "Aquesta base de dades encara no té cap taula.")
        except Exception as e:
            messagebox.showerror("Error", f"No s'ha pogut obrir l'arxiu:\n{e}")

    def cargar_datos(self, event=None):
        tabla = self.combo_tablas.get()
        if not tabla or not self.conexion:
            return

        # Netejar taula anterior
        self.tree.delete(*self.tree.get_children())

        cursor = self.conexion.cursor()
        cursor.execute(f"SELECT * FROM {tabla}")
        filas = cursor.fetchall()
        columnas = [descripcion[0] for descripcion in cursor.description]

        self.tree["columns"] = columnas
        self.tree["show"] = "headings"

        etiquetes = {
            "NombreArchivo": "Nombre del archivo",
            "NumeroOT": "N.º OT",
            "Producto": "Producto",
            "FechaInicio": "Fecha inicio",
            "HoraInicio": "Hora inicio",
            "FechaFin": "Fecha fin",
            "HoraFin": "Hora fin",
            "FuerzaCompresion": "Fuerza de compresión",
            "FuerzaPrecompresion": "Fuerza de precompresión",
            "Produccion": "Producción",
            "VelocidadMedia": "Velocidad media (unid./h)",
        }
        for col in columnas:
            self.tree.heading(col, text=etiquetes.get(col, col))
            amplada = 180 if col == "NombreArchivo" else 150
            if col == "NumeroOT":
                amplada = 90
            self.tree.column(col, width=amplada, anchor=tk.W)

        for fila in filas:
            self.tree.insert("", tk.END, values=fila)

if __name__ == "__main__":
    root = tk.Tk()
    app = VisorSQLite(root)
    root.mainloop()
