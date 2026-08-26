from typing import List, TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.database import Base

if TYPE_CHECKING:
    from app.models.venta import Venta


class Caja(Base):
    __tablename__ = "cajas"

    id: Mapped[int] = mapped_column(primary_key=True)
    id_machine: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True, index=True)
    activo: Mapped[bool] = mapped_column(default=True, nullable=False)

    ventas: Mapped[List["Venta"]] = relationship(back_populates="caja")

    def __repr__(self) -> str:
        return f"Caja(id:{self.id}, id_machine:{self.id_machine})"
