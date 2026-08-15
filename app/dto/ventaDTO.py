from datetime import datetime
from pydantic import BaseModel, ConfigDict, PositiveInt
from app.dto.cajeroDTO import CajeroDTO
from app.dto.garzonDTO import GarzonDTO
from app.dto.productoDTO import ProductoDTO


class VentaDTO(BaseModel):
    id: int
    numero_caja: int
    cajero: CajeroDTO
    garzon: GarzonDTO
    comision_pagada: bool
    propina: PositiveInt
    total_garzon: PositiveInt
    total_cliente: PositiveInt
    anulada: bool
    creada: datetime
    actulizada: datetime

    model_config = ConfigDict(from_attributes=True)


class LineaVentaDTO(BaseModel):
    id: int
    venta: VentaDTO
    producto: ProductoDTO
    precio_cliente: PositiveInt
    precio_garzon: PositiveInt
    cantidad: PositiveInt
    subtotal_garzon: PositiveInt
    subtotal_cliente: PositiveInt

    model_config = ConfigDict(from_attributes=True)


class MetodoPagoDTO(BaseModel):
    id: int
    nombre: str

    model_config = ConfigDict(from_attributes=True)
