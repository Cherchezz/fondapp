from typing import List, TYPE_CHECKING
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.database import Base

if TYPE_CHECKING:
    from app.models.venta import LineaVenta


class Categoria(Base):
    __tablename__ = "categorias"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30))
    productos: Mapped[List["Producto"]] = relationship(back_populates="categoria")

    def __repr__(self) -> str:
        return f"Categoria:{self.nombre} ID:{self.id}"


class Producto(Base):
    __tablename__ = "productos"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50))
    precio_garzon: Mapped[int] = mapped_column(nullable=False)
    precio_cliente: Mapped[int] = mapped_column(nullable=False)
    imagen_producto: Mapped[str | None] = mapped_column(String(255), nullable=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id"), index=True)
    activo: Mapped[bool] = mapped_column(default=True, nullable=False)
    categoria: Mapped["Categoria"] = relationship(back_populates="productos")
    lineas_venta: Mapped[List["LineaVenta"]] = relationship(back_populates="producto")

    def __repr__(self) -> str:
        return f"Producto:{self.nombre} Id: {self.id}  Precio Cliente:{self.precio_cliente}"
