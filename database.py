import sqlite3
from contextlib import contextmanager
from pathlib import Path

from models import ResumLote


class Database:
    _COLUMNES_RESUM = (
        "NombreArchivo",
        "NumeroOT",
        "Producto",
        "FechaInicio",
        "HoraInicio",
        "FechaFin",
        "HoraFin",
        "FuerzaCompresion",
        "FuerzaPrecompresion",
        "Produccion",
        "VelocidadMedia",
    )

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
            columnas_actuales = tuple(
                fila[1]
                for fila in conn.execute("PRAGMA table_info(ResumenLotes)")
            )
            if columnas_actuales == self._COLUMNES_RESUM:
                self._recuperar_tabla_anterior(conn)
                return
            if not columnas_actuales:
                self._crear_tabla_resumen(conn)
                return
            self._migrar_tabla_resumen(conn, set(columnas_actuales))

    def _recuperar_tabla_anterior(self, conn):
        tabla_anterior = "ResumenLotes_anterior"
        existe_anterior = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (tabla_anterior,),
        ).fetchone()
        if not existe_anterior:
            return

        columnas_anterior = tuple(
            fila[1]
            for fila in conn.execute(f"PRAGMA table_info({tabla_anterior})")
        )
        if columnas_anterior != self._COLUMNES_RESUM:
            raise RuntimeError(
                f"No es pot recuperar la base de dades: "
                f"{tabla_anterior} té un esquema inesperat."
            )

        filas_actuals = conn.execute(
            "SELECT COUNT(*) FROM ResumenLotes"
        ).fetchone()[0]
        filas_anteriores = conn.execute(
            f"SELECT COUNT(*) FROM {tabla_anterior}"
        ).fetchone()[0]
        if filas_actuals and filas_anteriores:
            raise RuntimeError(
                "No es pot recuperar la base de dades automàticament: "
                "ResumenLotes i ResumenLotes_anterior tenen dades."
            )
        if filas_anteriores:
            conn.execute(
                f"INSERT INTO ResumenLotes SELECT * FROM {tabla_anterior}"
            )
        conn.execute(f"DROP TABLE {tabla_anterior}")

    @staticmethod
    def _crear_tabla_resumen(conn):
        conn.execute("""
            CREATE TABLE ResumenLotes (
                NombreArchivo TEXT PRIMARY KEY,
                NumeroOT TEXT,
                Producto TEXT,
                FechaInicio TEXT,
                HoraInicio TEXT,
                FechaFin TEXT,
                HoraFin TEXT,
                FuerzaCompresion REAL,
                FuerzaPrecompresion REAL,
                Produccion REAL,
                VelocidadMedia REAL
            )
        """)

    def _migrar_tabla_resumen(self, conn, columnas_antiguas):
        requeridas = {
            "FechaInicio",
            "FechaFin",
            "Producto",
            "ProduccionTotal",
            "Prom_Velocitat_h",
        }
        faltantes = requeridas - columnas_antiguas
        if faltantes or not ({"Lote", "ArchivoOrigen"} & columnas_antiguas):
            detalle = ", ".join(sorted(faltantes)) or "Lote/ArchivoOrigen"
            raise RuntimeError(
                f"No es pot migrar ResumenLotes: falten columnes compatibles ({detalle})."
            )

        tabla_anterior = "ResumenLotes_anterior"
        existe_anterior = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (tabla_anterior,),
        ).fetchone()
        if existe_anterior:
            raise RuntimeError(
                f"No es pot migrar ResumenLotes: ja existeix {tabla_anterior}."
            )

        conn.execute(
            f"ALTER TABLE ResumenLotes RENAME TO {tabla_anterior}"
        )
        self._crear_tabla_resumen(conn)

        if {"ArchivoOrigen", "Lote"}.issubset(columnas_antiguas):
            origen = "COALESCE(NULLIF(ArchivoOrigen, ''), Lote)"
        elif "ArchivoOrigen" in columnas_antiguas:
            origen = "COALESCE(NULLIF(ArchivoOrigen, ''), '')"
        else:
            origen = "Lote"
        nombre_archivo = (
            f"CASE WHEN lower(substr({origen}, -4)) = '.csv' "
            f"THEN {origen} ELSE {origen} || '.csv' END"
        )
        numero_ot = "NumeroOT" if "NumeroOT" in columnas_antiguas else "NULL"

        conn.execute(f"""
            INSERT INTO ResumenLotes (
                NombreArchivo, NumeroOT, Producto, FechaInicio, HoraInicio,
                FechaFin, HoraFin, FuerzaCompresion, FuerzaPrecompresion,
                Produccion, VelocidadMedia
            )
            SELECT
                {nombre_archivo},
                {numero_ot},
                Producto,
                COALESCE(date(FechaInicio), substr(FechaInicio, 1, 10)),
                COALESCE(time(FechaInicio), substr(FechaInicio, 12, 8)),
                COALESCE(date(FechaFin), substr(FechaFin, 1, 10)),
                COALESCE(time(FechaFin), substr(FechaFin, 12, 8)),
                NULL,
                NULL,
                ProduccionTotal,
                Prom_Velocitat_h
            FROM {tabla_anterior}
        """)

        total_anterior = conn.execute(
            f"SELECT COUNT(*) FROM {tabla_anterior}"
        ).fetchone()[0]
        total_nuevo = conn.execute(
            "SELECT COUNT(*) FROM ResumenLotes"
        ).fetchone()[0]
        if total_anterior != total_nuevo:
            raise RuntimeError(
                "La migració de ResumenLotes no ha conservat tots els registres."
            )
        conn.execute(f"DROP TABLE {tabla_anterior}")

    def guardar_resumen(self, resumen: ResumLote):
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO ResumenLotes (
                    NombreArchivo, NumeroOT, Producto, FechaInicio, HoraInicio,
                    FechaFin, HoraFin, FuerzaCompresion, FuerzaPrecompresion,
                    Produccion, VelocidadMedia
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                resumen.nombre_archivo,
                resumen.numero_ot,
                resumen.producto,
                resumen.fecha_inicio.isoformat() if resumen.fecha_inicio else None,
                resumen.hora_inicio.isoformat(timespec="seconds") if resumen.hora_inicio else None,
                resumen.fecha_fin.isoformat() if resumen.fecha_fin else None,
                resumen.hora_fin.isoformat(timespec="seconds") if resumen.hora_fin else None,
                resumen.fuerza_compresion,
                resumen.fuerza_precompresion,
                resumen.produccion,
                resumen.velocidad_media,
            ))

    def resum_complet(self, nombre_archivo: str) -> bool:
        with self._connect() as conn:
            fila = conn.execute("""
                SELECT 1
                FROM ResumenLotes
                WHERE NombreArchivo = ?
                    AND NumeroOT IS NOT NULL
                    AND Producto IS NOT NULL
                    AND FechaInicio IS NOT NULL
                    AND HoraInicio IS NOT NULL
                    AND FechaFin IS NOT NULL
                    AND HoraFin IS NOT NULL
                    AND FuerzaCompresion IS NOT NULL
                    AND FuerzaPrecompresion IS NOT NULL
                    AND Produccion IS NOT NULL
                    AND VelocidadMedia IS NOT NULL
            """, (nombre_archivo,)).fetchone()
            return fila is not None

    def listar_resumenes(self, limite=100):
        with self._connect() as conn:
            cur = conn.execute("""
                SELECT NombreArchivo, NumeroOT, Producto, FechaInicio, HoraInicio,
                       FechaFin, HoraFin, FuerzaCompresion, FuerzaPrecompresion,
                       Produccion, VelocidadMedia
                FROM ResumenLotes
                ORDER BY FechaInicio DESC, HoraInicio DESC
                LIMIT ?
            """, (limite,))
            return cur.fetchall()

    def exportar_a_excel(self, ruta_excel: Path):
        import pandas as pd

        with self._connect() as conn:
            df = pd.read_sql_query(
                "SELECT * FROM ResumenLotes ORDER BY FechaInicio, HoraInicio",
                conn,
            )
        df.to_excel(ruta_excel, index=False)
        return ruta_excel
