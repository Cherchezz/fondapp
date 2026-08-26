from datetime import datetime
from pydantic import BaseModel, ConfigDict, NonNegativeInt, PositiveInt
from app.dto.cajeroDTO import CajeroDTO
from app.dto.garzonDTO import GarzonDTO
from app.dto.productoDTO import ProductoDTO


class VentaDTO(BaseModel):
    id: int
    numero_caja: int
    cajero: CajeroDTO
    garzon: GarzonDTO
    metodo_pago: "MetodoPagoDTO | None" = None
    lineas_venta: list["LineaVentaDTO"] = []
    comision_pagada: bool
    propina: NonNegativeInt
    total_garzon: NonNegativeInt
    total_cliente: NonNegativeInt
    monto_recibido: NonNegativeInt = 0
    vuelto: NonNegativeInt = 0
    anulada: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LineaVentaDTO(BaseModel):
    id: int
    producto: ProductoDTO
    precio_cliente: PositiveInt
    precio_garzon: PositiveInt
    cantidad: PositiveInt
    subtotal_garzon: NonNegativeInt
    subtotal_cliente: NonNegativeInt

    model_config = ConfigDict(from_attributes=True)


class MetodoPagoDTO(BaseModel):
    id: int
    nombre: str
    permite_vuelto: bool = False

    model_config = ConfigDict(from_attributes=True)


class MetodoPagoCreateDTO(BaseModel):
    nombre: str
    permite_vuelto: bool = False


class MetodoPagoUpdateDTO(BaseModel):
    nombre: str | None = None
    permite_vuelto: bool | None = None



class LineaVentaCreateDTO(BaseModel):
    producto_id: int
    cantidad: PositiveInt


class VentaCreateDTO(BaseModel):
    numero_caja: int
    cajero_id: int
    garzon_id: int
    metodo_pago_id: int
    propina: NonNegativeInt = 0
    monto_recibido: NonNegativeInt = 0
    vuelto: NonNegativeInt = 0
    lineas: list[LineaVentaCreateDTO]


class ResumenGarzonDTO(BaseModel):
    garzon_id: int
    nombre_completo: str
    ventas_count: int
    total_ventas_cliente: NonNegativeInt
    comisiones_totales: NonNegativeInt
    comisiones_pendientes: NonNegativeInt
    comisiones_pagadas: NonNegativeInt

