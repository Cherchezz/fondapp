import os
import shutil
import uuid

# Carpeta de subida en la raíz del proyecto
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")


def get_uploads_dir() -> str:
    """Asegura que la carpeta uploads exista y retorna su ruta absoluta."""
    if not os.path.exists(UPLOADS_DIR):
        os.makedirs(UPLOADS_DIR, exist_ok=True)
    return UPLOADS_DIR


def guardar_imagen_producto(origen_path: str) -> str | None:
    """
    Copia una imagen desde cualquier ubicación local a la carpeta uploads/
    con un nombre único y retorna la ruta relativa (ej: 'uploads/abc123_foto.jpg').
    Si la ruta ya está dentro de uploads/, retorna la ruta relativa existente.
    """
    if not origen_path or not isinstance(origen_path, str):
        return None

    origen_path = origen_path.strip()
    if not origen_path:
        return None

    uploads_dir = get_uploads_dir()

    # Si ya es una ruta relativa que empieza por 'uploads/' y el archivo existe
    if origen_path.startswith("uploads/") or origen_path.startswith("uploads\\"):
        abs_path = os.path.join(BASE_DIR, origen_path)
        if os.path.exists(abs_path):
            return origen_path.replace("\\", "/")

    # Si no existe el archivo de origen en el disco duro, retornar la ruta ingresada
    if not os.path.exists(origen_path):
        return origen_path

    # Generar nombre único
    ext = os.path.splitext(origen_path)[1].lower()
    if not ext:
        ext = ".jpg"

    nombre_original = os.path.basename(origen_path)
    nombre_limpio = "".join(c for c in nombre_original if c.isalnum() or c in (".", "_", "-"))
    nuevo_nombre = f"{uuid.uuid4().hex[:8]}_{nombre_limpio}"

    destino_abs = os.path.join(uploads_dir, nuevo_nombre)

    # Copiar archivo
    shutil.copy2(origen_path, destino_abs)

    # Retornar ruta relativa normalizada
    return f"uploads/{nuevo_nombre}"
