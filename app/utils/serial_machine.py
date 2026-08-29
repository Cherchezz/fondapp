import os
import platform
import uuid
from pathlib import Path


def obtener_id_machine() -> str | None:
    """Obtiene el identificador único del sistema host desde /etc/machine-id o /var/lib/dbus/machine-id.

    Si los archivos no existen o no se pueden leer, genera un identificador alternativo
    basado en el nombre del host y la dirección MAC de la máquina.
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

    try:
        node_name = platform.node()
        mac_addr = hex(uuid.getnode())[2:]
        if node_name or mac_addr:
            return f"{node_name}-{mac_addr}"
    except Exception:
        pass

    return None

