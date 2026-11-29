import sqlite3
from contextlib import contextmanager
from pathlib import Path
from models import ResumLote

class Database:
    def __init__(self, ruta_db: Path):
        self.ruta_db = Path(ruta_db)
        self.ruta_db.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(str(self.ruta_db))
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def crear_tablas(self):
        with self._connect() as conn:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS ResumenLotes (
                Lote TEXT PRIMARY KEY,
                Producto TEXT,
                NumeroOT TEXT,
                FechaInicio TEXT,
                FechaFin TEXT,
                TiempoTotal_min REAL,
                ProduccionTotal REAL,
                Prom_Velocitat_seg REAL,
                Prom_Velocitat_h REAL,
                ArchivoOrigen TEXT,
                NumRegistros INTEGER
            )
            """)
            columnas = {
                fila[1]
                for fila in conn.execute("PRAGMA table_info(ResumenLotes)")
            }
            if "NumeroOT" not in columnas:
                conn.execute(
                    "ALTER TABLE ResumenLotes ADD COLUMN NumeroOT TEXT"
                )

    def guardar_resumen(self, resumen: ResumLote):
        """INSERT OR REPLACE: si reprocesas un lote, no se duplica."""
        with self._connect() as conn:
            conn.execute("""
            INSERT OR REPLACE INTO ResumenLotes
            (Lote, Producto, NumeroOT, FechaInicio, FechaFin, TiempoTotal_min, ProduccionTotal,
             Prom_Velocitat_seg, Prom_Velocitat_h, ArchivoOrigen, NumRegistros)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                resumen.lote, resumen.producto, resumen.numero_ot,
                resumen.fecha_inicio.isoformat() if resumen.fecha_inicio else None,
                resumen.fecha_fin.isoformat() if resumen.fecha_fin else None,
                resumen.tiempo_total_min, resumen.produccion_total,
                resumen.prom_velocitat_seg, resumen.prom_velocitat_h,
                resumen.archivo_origen, resumen.num_registros,
            ))

    def listar_resumenes(self, limite=100):
        with self._connect() as conn:
            cur = conn.execute("SELECT Lote, Producto, NumeroOT, FechaInicio, ProduccionTotal FROM ResumenLotes ORDER BY FechaInicio DESC LIMIT ?", (limite,))
            return cur.fetchall()

    def exportar_a_excel(self, ruta_excel: Path):
        """Export controlado para jefes: ellos ven Excel, no la DB."""
        import pandas as pd
        with self._connect() as conn:
            df = pd.read_sql_query("SELECT * FROM ResumenLotes ORDER BY FechaInicio", conn)
        df.to_excel(ruta_excel, index=False)
        return ruta_excel