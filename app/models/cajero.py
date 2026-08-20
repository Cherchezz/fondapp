from sqlalchemy import String
from typing import List
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.database import Base


class Cajero(Base):
    __tablename__ = "cajeros"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30))
    apellido: Mapped[str] = mapped_column(String(30))
    rut: Mapped[str] = mapped_column(String(12), unique=True)
    activo: Mapped[bool] = mapped_column(default=True)

    ventas: Mapped[List["Venta"]] = relationship(back_populates="cajero")

    def __repr__(self) -> str:
        return f"Cajero: {self.nombre} {self.apellido} RUT: {self.rut}"
