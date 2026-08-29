"""Script para crear la estructura de tablas de la base de datos SQLite sin insertar datos iniciales."""

from app.models.database import Base, _engine
import app.models.caja  # noqa: F401
import app.models.cajero  # noqa: F401
import app.models.garzon  # noqa: F401
import app.models.producto  # noqa: F401
import app.models.venta  # noqa: F401


def make_db_sqlite():
    print("Creando la estructura de tablas en la base de datos SQLite...")
    Base.metadata.create_all(_engine)
    print("¡Estructura de base de datos creada exitosamente (sin datos)!")


if __name__ == "__main__":
    make_db_sqlite()
