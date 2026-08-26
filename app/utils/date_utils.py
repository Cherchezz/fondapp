import os
import re
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import settings


def obtener_tzinfo() -> timezone | ZoneInfo:
    """Retorna el objeto tzinfo basado en TIME_ZONE de settings.py.
    Soporta zonas IANA como 'America/Santiago' (cambio automático UTC-4 / UTC-3)
    y formatos de offset fijo como 'UTC-4', 'UTC-3', '-04:00'.
    """
    tz_setting = os.getenv("TIME_ZONE", getattr(settings, "TIME_ZONE", "America/Santiago")).strip()

    # Intentar parsear como zona IANA (ej. "America/Santiago")
    try:
        return ZoneInfo(tz_setting)
    except Exception:
        pass

    # Intentar parsear formatos UTC-4, UTC-3, -04:00, +03:00
    match = re.match(r"^UTC?([+-]?\d{1,2})(?::?(\d{2}))?$", tz_setting, re.IGNORECASE)
    if match:
        hours = int(match.group(1))
        minutes = int(match.group(2) or 0)
        if hours < 0:
            minutes = -minutes
        return timezone(timedelta(hours=hours, minutes=minutes))

    # Fallback por defecto a America/Santiago
    return ZoneInfo("America/Santiago")


def convertir_a_hora_local(dt: datetime | None) -> datetime | None:
    """Convierte un objeto datetime (naive en UTC o timezone-aware) a la hora local configurada."""
    if dt is None:
        return None

    if dt.tzinfo is None:
        # Si es naive, asumimos que viene en UTC desde la base de datos
        dt = dt.replace(tzinfo=timezone.utc)

    tz = obtener_tzinfo()
    return dt.astimezone(tz)


def formatear_fecha_local(dt: datetime | None, formato: str = "%d/%m/%Y %H:%M") -> str:
    """Convierte la fecha a la zona horaria local configurada y la devuelve como string.
    Si dt es None o inválido, devuelve string vacío.
    """
    if dt is None:
        return ""

    if hasattr(dt, "strftime"):
        dt_local = convertir_a_hora_local(dt)
        if dt_local:
            return dt_local.strftime(formato)

    return str(dt or "")


def convertir_a_utc(dt: datetime | None) -> datetime | None:
    """Convierte un objeto datetime (naive en hora local o timezone-aware) a UTC."""
    if dt is None:
        return None

    if dt.tzinfo is None:
        tz = obtener_tzinfo()
        dt = dt.replace(tzinfo=tz)

    return dt.astimezone(timezone.utc)
