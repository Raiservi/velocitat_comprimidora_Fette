from dataclasses import dataclass
from datetime import date, time
from typing import Optional


@dataclass
class ResumLote:
    nombre_archivo: str
    numero_ot: Optional[str]
    producto: str
    fecha_inicio: Optional[date] = None
    hora_inicio: Optional[time] = None
    fecha_fin: Optional[date] = None
    hora_fin: Optional[time] = None
    fuerza_compresion: Optional[float] = None
    fuerza_precompresion: Optional[float] = None
    produccion: Optional[float] = None
    velocidad_media: Optional[float] = None
