from sqlalchemy import select
from sqlalchemy.orm import Session
from app.dto.cajeroDTO import CajeroDTO, CajeroCreateDTO, CajeroUpdateDTO
from app.models.cajero import Cajero
from app.models.database import session as default_sessionmaker


def crear_cajero(data: CajeroCreateDTO, db: Session | None = None) -> CajeroDTO:
    def _logic(s: Session) -> CajeroDTO:
        existing = s.scalar(select(Cajero).where(Cajero.rut == data.rut))
        if existing:
            raise ValueError(f"Ya existe un cajero con el RUT {data.rut}")
        cajero = Cajero(
            nombre=data.nombre,
            apellido=data.apellido,
            rut=data.rut,
            activo=data.activo,
        )
        s.add(cajero)
        s.commit()
        s.refresh(cajero)
        return CajeroDTO.model_validate(cajero)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_cajero(cajero_id: int, db: Session | None = None) -> CajeroDTO | None:
    def _logic(s: Session) -> CajeroDTO | None:
        cajero = s.get(Cajero, cajero_id)
        if not cajero:
            return None
        return CajeroDTO.model_validate(cajero)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_cajero_por_rut(rut: str, db: Session | None = None) -> CajeroDTO | None:
    def _logic(s: Session) -> CajeroDTO | None:
        cajero = s.scalar(select(Cajero).where(Cajero.rut == rut))
        if not cajero:
            return None
        return CajeroDTO.model_validate(cajero)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_cajeros(solo_activos: bool = False, db: Session | None = None) -> list[CajeroDTO]:
    def _logic(s: Session) -> list[CajeroDTO]:
        stmt = select(Cajero)
        if solo_activos:
            stmt = stmt.where(Cajero.activo.is_(True))
        stmt = stmt.order_by(Cajero.id)
        cajeros = s.scalars(stmt).all()
        return [CajeroDTO.model_validate(c) for c in cajeros]

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def actualizar_cajero(cajero_id: int, data: CajeroUpdateDTO, db: Session | None = None) -> CajeroDTO | None:
    def _logic(s: Session) -> CajeroDTO | None:
        cajero = s.get(Cajero, cajero_id)
        if not cajero:
            return None
        if data.rut is not None and data.rut != cajero.rut:
            existing = s.scalar(select(Cajero).where(Cajero.rut == data.rut))
            if existing:
                raise ValueError(f"Ya existe un cajero con el RUT {data.rut}")
            cajero.rut = data.rut
        if data.nombre is not None:
            cajero.nombre = data.nombre
        if data.apellido is not None:
            cajero.apellido = data.apellido
        if data.activo is not None:
            cajero.activo = data.activo
        s.commit()
        s.refresh(cajero)
        return CajeroDTO.model_validate(cajero)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def cambiar_estado_cajero(cajero_id: int, activo: bool, db: Session | None = None) -> CajeroDTO | None:
    def _logic(s: Session) -> CajeroDTO | None:
        cajero = s.get(Cajero, cajero_id)
        if not cajero:
            return None
        cajero.activo = activo
        s.commit()
        s.refresh(cajero)
        return CajeroDTO.model_validate(cajero)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)

def eliminar_cajero(cajero_id: int, db: Session | None = None) -> bool:
    def _logic(s: Session) -> bool:
        cajero = s.get(Cajero, cajero_id)
        if not cajero:
            return False
        s.delete(cajero)
        s.commit()
        return True

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)

