from datetime import datetime
from pydantic import BaseModel, ConfigDict, NonNegativeInt


class ReporteVentaCategoriaItemDTO(BaseModel):
    producto_id: int
    producto_nombre: str
    categoria_nombre: str
    cantidad: NonNegativeInt
    precio_garzon: NonNegativeInt = 0
    precio_cliente: NonNegativeInt = 0
    subtotal_garzon: NonNegativeInt = 0
    subtotal_cliente: NonNegativeInt = 0
    subtotal: NonNegativeInt = 0

    model_config = ConfigDict(from_attributes=True)


class ReporteVentaCategoriaDTO(BaseModel):
    numero_caja: int | None = None
    fecha_inicio: datetime
    fecha_fin: datetime
    categoria_id: int | None = None
    categoria_nombre: str | None = None
    items: list[ReporteVentaCategoriaItemDTO] = []
    total_general: NonNegativeInt = 0
    total_garzon_general: NonNegativeInt = 0

    model_config = ConfigDict(from_attributes=True)


class ReporteVentaGarzonItemDTO(BaseModel):
    garzon_id: int
    garzon_nombre: str
    cantidad_productos: NonNegativeInt
    total_precio_garzon: NonNegativeInt = 0
    total_precio_cliente: NonNegativeInt = 0

    model_config = ConfigDict(from_attributes=True)


class ReporteVentaGarzonDTO(BaseModel):
    numero_caja: int | None = None
    fecha_inicio: datetime
    fecha_fin: datetime
    items: list[ReporteVentaGarzonItemDTO] = []
    total_productos: NonNegativeInt = 0
    total_general: NonNegativeInt = 0
    total_cliente_general: NonNegativeInt = 0

    model_config = ConfigDict(from_attributes=True)
