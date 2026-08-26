import os

# Configuración de base de datos con fallback a SQLite local
DB_SQLALCHEMY_URL = os.getenv("DB_SQLALCHEMY_URL", "sqlite:///DB_FONDA.DB")


# postgresql
# DB_SQLALCHEMY_URL = "postgresql+psycopg://admin:pass@localhost/fondadb"
#

NAME = "FONDA LA BERTA"

# Printer configuracion
PRINTER = {
    "id_vendor": 0x1fc9,
    "id_product": 0x2016,
    "in_ep": 0x82,
    "out_ep": 0x01,
    "columnas":48,
}

TIME_ZONE = os.getenv("TIME_ZONE", os.getenv("TIMEZONE", "America/Santiago"))
TIMEZONE = TIME_ZONE