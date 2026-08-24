from sqlalchemy import select
from sqlalchemy.orm import Session
from app.dto.garzonDTO import GarzonDTO, GarzonCreateDTO, GarzonUpdateDTO
from app.models.garzon import Garzon
from app.models.database import session as default_sessionmaker


def crear_garzon(data: GarzonCreateDTO, db: Session | None = None) -> GarzonDTO:
    def _logic(s: Session) -> GarzonDTO:
        existing = s.scalar(select(Garzon).where(Garzon.rut == data.rut))
        if existing:
            raise ValueError(f"Ya existe un garzón con el RUT {data.rut}")
        garzon = Garzon(
            nombre=data.nombre,
            apellido=data.apellido,
            rut=data.rut,
            activo=data.activo,
        )
        s.add(garzon)
        s.commit()
        s.refresh(garzon)
        return GarzonDTO.model_validate(garzon)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_garzon(garzon_id: int, db: Session | None = None) -> GarzonDTO | None:
    def _logic(s: Session) -> GarzonDTO | None:
        garzon = s.get(Garzon, garzon_id)
        if not garzon:
            return None
        return GarzonDTO.model_validate(garzon)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_garzon_por_rut(rut: str, db: Session | None = None) -> GarzonDTO | None:
    def _logic(s: Session) -> GarzonDTO | None:
        garzon = s.scalar(select(Garzon).where(Garzon.rut == rut))
        if not garzon:
            return None
        return GarzonDTO.model_validate(garzon)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_garzones(solo_activos: bool = False, db: Session | None = None) -> list[GarzonDTO]:
    def _logic(s: Session) -> list[GarzonDTO]:
        stmt = select(Garzon)
        if solo_activos:
            stmt = stmt.where(Garzon.activo.is_(True))
        stmt = stmt.order_by(Garzon.id)
        garzones = s.scalars(stmt).all()
        return [GarzonDTO.model_validate(g) for g in garzones]

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def actualizar_garzon(garzon_id: int, data: GarzonUpdateDTO, db: Session | None = None) -> GarzonDTO | None:
    def _logic(s: Session) -> GarzonDTO | None:
        garzon = s.get(Garzon, garzon_id)
        if not garzon:
            return None
        if data.rut is not None and data.rut != garzon.rut:
            existing = s.scalar(select(Garzon).where(Garzon.rut == data.rut))
            if existing:
                raise ValueError(f"Ya existe un garzón con el RUT {data.rut}")
            garzon.rut = data.rut
        if data.nombre is not None:
            garzon.nombre = data.nombre
        if data.apellido is not None:
            garzon.apellido = data.apellido
        if data.activo is not None:
            garzon.activo = data.activo
        s.commit()
        s.refresh(garzon)
        return GarzonDTO.model_validate(garzon)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def cambiar_estado_garzon(garzon_id: int, activo: bool, db: Session | None = None) -> GarzonDTO | None:
    def _logic(s: Session) -> GarzonDTO | None:
        garzon = s.get(Garzon, garzon_id)
        if not garzon:
            return None
        garzon.activo = activo
        s.commit()
        s.refresh(garzon)
        return GarzonDTO.model_validate(garzon)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def eliminar_garzon(garzon_id: int, db: Session | None = None) -> bool:
    def _logic(s: Session) -> bool:
        garzon = s.get(Garzon, garzon_id)
        if not garzon:
            return False
        s.delete(garzon)
        s.commit()
        return True

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)
