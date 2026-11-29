from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class ResumLote:
    """Una fila resumen por lote. Es lo que va a SQLite."""
    lote: str
    producto: str
    numero_ot: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    tiempo_total_min: Optional[float] = None
    produccion_total: Optional[float] = None
    prom_velocitat_seg: Optional[float] = None
    prom_velocitat_h: Optional[float] = None
    archivo_origen: str = ""
    num_registros: int = 0