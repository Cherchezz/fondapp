from typing import List, TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.database import Base

if TYPE_CHECKING:
    from app.models.venta import Venta

class Garzon(Base):
    __tablename__ = "garzones"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30))
    apellido: Mapped[str] = mapped_column(String(30))
    rut: Mapped[str] = mapped_column(String(12), unique=True)
    activo: Mapped[bool] = mapped_column(default=True)
    ventas: Mapped[List["Venta"]] = relationship(back_populates="garzon")

    def __repr__(self) -> str:
        return f"Garzon='{self.nombre} {self.apellido}' Rut='{self.rut}'"
