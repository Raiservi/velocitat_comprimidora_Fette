# CONTROLADOR: orquesta logica + datos. Es el unico que conoce a los dos.
# La UI solo llama aqui. No sabe como se calcula ni donde se guarda.
from pathlib import Path
import csv_io
from database import Database
from velocitat import crear_dataframe_velocitat, resumir_lot

class ProcesadorLotes:
    def __init__(self, db: Database):
        self.db = db

    def procesar(self, directori, filtre, dir_sortida=None, on_progres=None):
        """
        on_progres: funcion opcional que la UI pasa para actualizar barra: on_progres(actual, total, nombre)
        Devuelve dict con ok, omesos, errors.
        """
        vector = csv_io.crear_vector_arxius(directori, filtre)
        if not vector:
            return {"total": 0, "ok": 0, "omesos": 0, "errors": ["No se ha encontrado ningun archivo"]}

        ok_count = 0
        omesos_count = 0
        arxius_error = []

        for idx, ruta in enumerate(vector, 1):
            if on_progres:
                on_progres(idx, len(vector), Path(ruta).name)
            desti = csv_io.get_nom_sortida(ruta, dir_sortida, directori_entrada=directori)
            ruta_nombre = Path(ruta)
            nombre_archivo = f"{ruta_nombre.stem}{ruta_nombre.suffix.lower()}"
            if desti and desti.exists() and self.db.resum_complet(nombre_archivo):
                omesos_count += 1
                continue
            try:
                linia_cap, encoding, linies = csv_io.trobar_capcalera_i_encoding(ruta)
                df_raw = csv_io.llegir_csv_segur(ruta, linia_cap, encoding)
                df, fila_especial = crear_dataframe_velocitat(df_raw)
                resumen = resumir_lot(df, fila_especial, nombre_archivo)
                if not desti or not desti.exists():
                    csv_io.afegir_encapcalament_i_guardar(df, linies, ruta, encoding, dir_sortida=dir_sortida, directori_entrada=directori, fila_especial=fila_especial)
                # Resumen para SQLite: 1 fila por lote
                self.db.guardar_resumen(resumen)
                ok_count += 1
            except Exception as exc:
                detall = f"{Path(ruta).name}: {type(exc).__name__}: {exc}"
                try:
                    ruta_error = csv_io.guardar_csv_error(ruta, dir_sortida=dir_sortida, directori_entrada=directori)
                    detall += f" (CSV copiat a {ruta_error})"
                except Exception as e2:
                    detall += f" (no s'ha pogut copiar: {e2})"
                arxius_error.append(detall)

        return {"total": len(vector), "ok": ok_count, "omesos": omesos_count, "errors": arxius_error}