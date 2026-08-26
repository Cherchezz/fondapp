from typing import List, TYPE_CHECKING
from sqlalchemy import DateTime, ForeignKey, Integer, func, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.database import Base
from datetime import datetime
if TYPE_CHECKING:
    from app.models.caja import Caja
    from app.models.cajero import Cajero
    from app.models.garzon import Garzon
    from app.models.producto import Producto


class Venta(Base):
    __tablename__ = "ventas"
    id: Mapped[int] = mapped_column(primary_key=True)
    numero_caja: Mapped[int] = mapped_column(Integer)
    caja_id: Mapped[int | None] = mapped_column(ForeignKey("cajas.id"), index=True, nullable=True)
    cajero_id: Mapped[int] = mapped_column(ForeignKey("cajeros.id"), index=True)
    garzon_id: Mapped[int] = mapped_column(ForeignKey("garzones.id"), index=True)
    comision_pagada: Mapped[bool] = mapped_column(default=False)
    propina: Mapped[int] = mapped_column(Integer)
    total_garzon: Mapped[int] = mapped_column(Integer)
    total_cliente: Mapped[int] = mapped_column(Integer)
    metodo_pago_id: Mapped[int] = mapped_column(
        ForeignKey("metodos_pago.id"), index=True
    )
    lineas_venta: Mapped[List["LineaVenta"]] = relationship(
        back_populates="venta", cascade="all, delete-orphan"
    )
    caja: Mapped["Caja | None"] = relationship(back_populates="ventas")
    cajero: Mapped["Cajero"] = relationship(back_populates="ventas")
    garzon: Mapped["Garzon"] = relationship(back_populates="ventas")
    metodo_pago: Mapped["MetodoPago"] = relationship(back_populates="ventas")
    anulada: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return (
            f"Venta(id:{self.id} Total {self.total_cliente} Caja:{self.numero_caja} )"
        )


class LineaVenta(Base):
    __tablename__ = "lineas_venta"
    id: Mapped[int] = mapped_column(primary_key=True)
    venta_id: Mapped[int] = mapped_column(ForeignKey("ventas.id"), index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), index=True)
    precio_cliente: Mapped[int] = mapped_column(Integer)
    precio_garzon: Mapped[int] = mapped_column(Integer)
    cantidad: Mapped[int] = mapped_column(Integer)
    subtotal_garzon: Mapped[int] = mapped_column(Integer)
    subtotal_cliente: Mapped[int] = mapped_column(Integer)
    venta: Mapped[Venta] = relationship(back_populates="lineas_venta")
    producto: Mapped["Producto"] = relationship(back_populates="lineas_venta")

    def __repr__(self) -> str:
        return f"LineaVenta(Id: {self.id} Cantidad: {self.cantidad} producto_id: {self.producto_id})"


class MetodoPago(Base):
    __tablename__ = "metodos_pago"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(20))
    permite_vuelto: Mapped[bool] = mapped_column(default=False, nullable=False)
    ventas: Mapped[List["Venta"]] = relationship(back_populates="metodo_pago")

    def __repr__(self) -> str:
        return f"MetodoPago(id:{self.id}, nombre:{self.nombre}, permite_vuelto:{self.permite_vuelto})"
