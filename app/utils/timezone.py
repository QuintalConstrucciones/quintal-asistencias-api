from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

# Zona horaria de operación de la obra. Los timestamps se almacenan en UTC
# (datetime.utcnow) y se convierten a esta zona solo para mostrarlos.
CDMX = ZoneInfo("America/Mexico_City")


def to_cdmx(dt: Optional[datetime]) -> Optional[datetime]:
    """
    Convierte un datetime a hora de CDMX.

    Si el datetime es naive se asume UTC (como lo guarda la BD con
    datetime.utcnow). Si ya tiene zona, se respeta y se reexpresa en CDMX.
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(CDMX)
