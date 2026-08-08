from typing import List
from sqlalchemy import DateTime, ForeignKey, Integer, func, Date, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.database import Base
from datetime import datetime, time, date


class Venta(Base):
    __tablename__ = "ventas"
    id: Mapped[int] = mapped_column(primary_key=True)
    numero_caja: Mapped[int] = mapped_column(Integer)
    cajero_id: Mapped[int] = mapped_column(ForeignKey("cajeros.id"))
    garzon_id: Mapped[int] = mapped_column(ForeignKey("garzones.id"))
    comicion_pagada: Mapped[bool] = mapped_column(default=False)
    propina: Mapped[int] = mapped_column(Integer)
    total_cliente: Mapped[int] = mapped_column(Integer)
    metodopago_id: Mapped[int] = mapped_column(ForeignKey("metodos_pago.id"))
    lineas: Mapped[List["LineaVenta"]] = relationship(back_populates="venta")

    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    hora: Mapped[time] = mapped_column(Time, server_default=func.current_time())

    create_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    update_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return (
            f"Venta(id:{self.id} Total {self.total_cliente} Caja:{self.numero_caja} )"
        )


class LineaVenta(Base):
    __tablename__ = "lineas_venta"
    id: Mapped[int] = mapped_column(primary_key=True)
    venta_id: Mapped[int] = mapped_column(ForeignKey("ventas.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    precio_cliente: Mapped[int] = mapped_column(Integer)
    precio_fonda: Mapped[int] = mapped_column(Integer)
    cantidad: Mapped[int] = mapped_column(Integer)
    subtotal_garzon: Mapped[int] = mapped_column(Integer)
    subtotal_cliente: Mapped[int] = mapped_column(Integer)
    venta: Mapped[Venta] = relationship(back_populates="lineas")

    def __repr__(self) -> str:
        return f"LineaVenta(Id: {self.id} Cantidad: {self.cantidad} producto_id: {self.producto_id})"


class MetodoPago(Base):
    __tablename__ = "metodos_pago"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column()
