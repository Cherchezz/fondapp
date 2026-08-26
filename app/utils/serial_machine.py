import os
from pathlib import Path


def obtener_id_machine() -> str | None:
    """Obtiene el identificador único del sistema host desde /etc/machine-id o /var/lib/dbus/machine-id.

    Si los archivos no existen, están vacíos o no se pueden leer, retorna None.
    """
    rutas_candidatas = [
        Path("/etc/machine-id"),
        Path("/var/lib/dbus/machine-id"),
    ]

    for ruta in rutas_candidatas:
        try:
            if ruta.exists() and ruta.is_file():
                contenido = ruta.read_text(encoding="utf-8").strip()
                if contenido:
                    return contenido
        except Exception:
            continue

    return None
