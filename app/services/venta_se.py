from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload
from app.dto.cajaDTO import CajaDTO, CajaCreateDTO, CajaUpdateDTO
from app.dto.ventaDTO import (
    VentaDTO,
    VentaCreateDTO,
    MetodoPagoDTO,
    MetodoPagoCreateDTO,
    MetodoPagoUpdateDTO,
    ResumenGarzonDTO,
)
from app.models.caja import Caja
from app.models.cajero import Cajero
from app.models.garzon import Garzon
from app.models.producto import Producto
from app.models.venta import Venta, LineaVenta, MetodoPago
from app.models.database import session as default_sessionmaker

from app.services import impresora_se
from app.utils.serial_machine import obtener_id_machine

def _eager_load_venta_query():
    return select(Venta).options(
        joinedload(Venta.cajero),
        joinedload(Venta.garzon),
        joinedload(Venta.metodo_pago),
        selectinload(Venta.lineas_venta).joinedload(LineaVenta.producto).joinedload(Producto.categoria),
    )


# --- Métodos de Pago ---

def crear_metodo_pago(data: MetodoPagoCreateDTO, db: Session | None = None) -> MetodoPagoDTO:
    def _logic(s: Session) -> MetodoPagoDTO:
        existing = s.scalar(select(MetodoPago).where(MetodoPago.nombre == data.nombre))
        if existing:
            raise ValueError(f"Ya existe un método de pago con el nombre '{data.nombre}'")
        metodo = MetodoPago(nombre=data.nombre, permite_vuelto=data.permite_vuelto)
        s.add(metodo)
        s.commit()
        s.refresh(metodo)
        return MetodoPagoDTO.model_validate(metodo)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_metodo_pago(metodo_pago_id: int, db: Session | None = None) -> MetodoPagoDTO | None:
    def _logic(s: Session) -> MetodoPagoDTO | None:
        metodo = s.get(MetodoPago, metodo_pago_id)
        if not metodo:
            return None
        return MetodoPagoDTO.model_validate(metodo)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_metodos_pago(db: Session | None = None) -> list[MetodoPagoDTO]:
    def _logic(s: Session) -> list[MetodoPagoDTO]:
        metodos = s.scalars(select(MetodoPago).order_by(MetodoPago.id)).all()
        return [MetodoPagoDTO.model_validate(m) for m in metodos]

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def actualizar_metodo_pago(
    metodo_pago_id: int, data: MetodoPagoUpdateDTO, db: Session | None = None
) -> MetodoPagoDTO | None:
    def _logic(s: Session) -> MetodoPagoDTO | None:
        metodo = s.get(MetodoPago, metodo_pago_id)
        if not metodo:
            return None
        if data.nombre is not None and data.nombre != metodo.nombre:
            existing = s.scalar(select(MetodoPago).where(MetodoPago.nombre == data.nombre))
            if existing:
                raise ValueError(f"Ya existe un método de pago con el nombre '{data.nombre}'")
            metodo.nombre = data.nombre
        if data.permite_vuelto is not None:
            metodo.permite_vuelto = data.permite_vuelto
        s.commit()
        s.refresh(metodo)
        return MetodoPagoDTO.model_validate(metodo)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def eliminar_metodo_pago(metodo_pago_id: int, db: Session | None = None) -> bool:
    def _logic(s: Session) -> bool:
        metodo = s.get(MetodoPago, metodo_pago_id)
        if not metodo:
            return False
        ventas_asociadas = s.scalars(
            select(Venta).where(Venta.metodo_pago_id == metodo_pago_id)
        ).all()
        if ventas_asociadas:
            raise ValueError(
                f"No se puede eliminar el método de pago porque tiene {len(ventas_asociadas)} ventas asociadas"
            )
        s.delete(metodo)
        s.commit()
        return True

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)



# --- Ventas ---

def crear_venta(data: VentaCreateDTO, db: Session | None = None) -> VentaDTO:
    def _logic(s: Session) -> VentaDTO:
        # Validar Cajero
        cajero = s.get(Cajero, data.cajero_id)
        if not cajero:
            raise ValueError(f"El cajero con ID {data.cajero_id} no existe")
        if not cajero.activo:
            raise ValueError(f"El cajero con ID {cajero.nombre} {cajero.apellido} no está activo para realizar ventas")

        # Validar Caja
        caja = s.get(Caja, data.numero_caja)
        if not caja:
            caja = Caja(id=data.numero_caja, activo=True)
            s.add(caja)
            s.flush()
        elif not caja.activo:
            raise ValueError(f"La caja N° {caja.id} se encuentra inactiva")

        # Validar Garzón
        garzon = s.get(Garzon, data.garzon_id)
        if not garzon:
            raise ValueError(f"El garzón con ID {data.garzon_id} no existe")
        if not garzon.activo:
            raise ValueError(f"El garzón '{garzon.nombre} {garzon.apellido}' no está activo para realizar ventas")

        # Validar Método de Pago
        metodo_pago = s.get(MetodoPago, data.metodo_pago_id)
        if not metodo_pago:
            raise ValueError(f"El método de pago con ID {data.metodo_pago_id} no existe")

        # Validar Líneas de Venta
        if not data.lineas:
            raise ValueError("La venta debe contener al menos un producto")

        lineas_model: list[LineaVenta] = []
        total_garzon_acumulado = 0
        total_cliente_acumulado = 0
        

        for item in data.lineas:
            producto = s.get(Producto, item.producto_id)
            if not producto:
                raise ValueError(f"El producto con ID {item.producto_id} no existe")

            subtotal_cliente = producto.precio_cliente * item.cantidad
            subtotal_garzon = (producto.precio_cliente - producto.precio_garzon) * item.cantidad

            total_cliente_acumulado += subtotal_cliente
            total_garzon_acumulado += subtotal_garzon

            linea = LineaVenta(
                producto_id=producto.id,
                precio_cliente=producto.precio_cliente,
                precio_garzon=producto.precio_garzon,
                cantidad=item.cantidad,
                subtotal_cliente=subtotal_cliente,
                subtotal_garzon=subtotal_garzon,
            )
            lineas_model.append(linea)

        venta = Venta(
            numero_caja=data.numero_caja,
            cajero_id=data.cajero_id,
            garzon_id=data.garzon_id,
            metodo_pago_id=data.metodo_pago_id,
            propina=data.propina,
            total_cliente=total_cliente_acumulado + data.propina,
            total_garzon=total_garzon_acumulado + data.propina,
            comision_pagada=False,
            anulada=False,
            lineas_venta=lineas_model,
        )

        s.add(venta)
        s.commit()
    
        # Imprimir DESPUÉS del commit exitoso
        #impresora_se.imprimir_ticket_venta(venta)



        # Re-consultar venta con relaciones cargadas para la conversión a DTO
        venta_cargada = s.scalar(_eager_load_venta_query().where(Venta.id == venta.id))
        return VentaDTO.model_validate(venta_cargada)


    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_venta(venta_id: int, db: Session | None = None) -> VentaDTO | None:
    def _logic(s: Session) -> VentaDTO | None:
        venta = s.scalar(_eager_load_venta_query().where(Venta.id == venta_id))
        if not venta:
            return None
        return VentaDTO.model_validate(venta)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_ventas_paginadas(
    page: int = 1,
    page_size: int = 10,
    cajero_id: int | None = None,
    garzon_id: int | None = None,
    solo_activas: bool = False,
    query_search: str | None = None,
    comision_pagada: bool | None = None,
    db: Session | None = None,
) -> tuple[list[VentaDTO], int, int]:
    def _logic(s: Session) -> tuple[list[VentaDTO], int, int]:
        stmt = _eager_load_venta_query()
        if cajero_id is not None:
            stmt = stmt.where(Venta.cajero_id == cajero_id)
        if garzon_id is not None:
            stmt = stmt.where(Venta.garzon_id == garzon_id)
        if solo_activas:
            stmt = stmt.where(Venta.anulada.is_(False))
        if comision_pagada is not None:
            stmt = stmt.where(Venta.comision_pagada.is_(comision_pagada))
        if query_search and query_search.strip():
            q = query_search.strip()
            if q.isdigit():
                stmt = stmt.where(Venta.id == int(q))

        # Contar total de registros
        count_stmt = select(func.count(Venta.id))
        if cajero_id is not None:
            count_stmt = count_stmt.where(Venta.cajero_id == cajero_id)
        if garzon_id is not None:
            count_stmt = count_stmt.where(Venta.garzon_id == garzon_id)
        if solo_activas:
            count_stmt = count_stmt.where(Venta.anulada.is_(False))
        if comision_pagada is not None:
            count_stmt = count_stmt.where(Venta.comision_pagada.is_(comision_pagada))
        if query_search and query_search.strip().isdigit():
            count_stmt = count_stmt.where(Venta.id == int(query_search.strip()))

        total_count = s.scalar(count_stmt) or 0
        total_pages = max(1, (total_count + page_size - 1) // page_size)

        offset = (max(1, page) - 1) * page_size
        stmt = stmt.order_by(Venta.id.desc()).offset(offset).limit(page_size)
        ventas = s.scalars(stmt).unique().all()

        return [VentaDTO.model_validate(v) for v in ventas], total_count, total_pages

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_ventas(
    cajero_id: int | None = None,
    garzon_id: int | None = None,
    solo_activas: bool = False,
    comision_pagada: bool | None = None,
    db: Session | None = None,
) -> list[VentaDTO]:
    ventas, _, _ = listar_ventas_paginadas(
        page=1,
        page_size=100000,
        cajero_id=cajero_id,
        garzon_id=garzon_id,
        solo_activas=solo_activas,
        comision_pagada=comision_pagada,
        db=db,
    )
    return ventas


def anular_venta(venta_id: int, db: Session | None = None) -> VentaDTO | None:
    def _logic(s: Session) -> VentaDTO | None:
        venta = s.get(Venta, venta_id)
        if not venta:
            return None
        if venta.anulada:
            raise ValueError(f"La venta ID {venta_id} ya se encuentra anulada")

        venta.anulada = True
        s.commit()

        venta_cargada = s.scalar(_eager_load_venta_query().where(Venta.id == venta.id))
        return VentaDTO.model_validate(venta_cargada)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def pagar_comision_garzon(garzon_id: int, db: Session | None = None) -> int:
    def _logic(s: Session) -> int:
        garzon = s.get(Garzon, garzon_id)
        if not garzon:
            raise ValueError(f"El garzón con ID {garzon_id} no existe")

        stmt = select(Venta).where(
            Venta.garzon_id == garzon_id,
            Venta.anulada.is_(False),
            Venta.comision_pagada.is_(False),
        )
        ventas_pendientes = s.scalars(stmt).all()

        monto_total_pagado = 0
        for venta in ventas_pendientes:
            venta.comision_pagada = True
            monto_total_pagado += venta.total_garzon

        s.commit()
        return monto_total_pagado

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_resumen_garzon(garzon_id: int, db: Session | None = None) -> ResumenGarzonDTO:
    def _logic(s: Session) -> ResumenGarzonDTO:
        garzon = s.get(Garzon, garzon_id)
        if not garzon:
            raise ValueError(f"El garzón con ID {garzon_id} no existe")

        stmt = select(Venta).where(
            Venta.garzon_id == garzon_id,
            Venta.anulada.is_(False),
        )
        ventas = s.scalars(stmt).all()

        total_ventas_cliente = sum(v.total_cliente for v in ventas)
        comisiones_totales = sum(v.total_garzon for v in ventas)
        comisiones_pendientes = sum(v.total_garzon for v in ventas if not v.comision_pagada)
        comisiones_pagadas = sum(v.total_garzon for v in ventas if v.comision_pagada)

        return ResumenGarzonDTO(
            garzon_id=garzon.id,
            nombre_completo=f"{garzon.nombre} {garzon.apellido}",
            ventas_count=len(ventas),
            total_ventas_cliente=total_ventas_cliente,
            comisiones_totales=comisiones_totales,
            comisiones_pendientes=comisiones_pendientes,
            comisiones_pagadas=comisiones_pagadas,
        )

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


# --- Cajas ---

def crear_caja(data: CajaCreateDTO, db: Session | None = None) -> CajaDTO:
    """Crea una nueva caja en el sistema.

    Si se proporciona id_machine, valida que no esté en uso por otra caja.
    """

    def _logic(s: Session) -> CajaDTO:
        if data.id_machine:
            existing = s.scalar(select(Caja).where(Caja.id_machine == data.id_machine))
            if existing:
                raise ValueError(
                    f"Ya existe una caja asignada al id_machine '{data.id_machine}' (Caja ID {existing.id})"
                )

        if data.id is not None:
            existing_id = s.get(Caja, data.id)
            if existing_id:
                raise ValueError(f"Ya existe una caja registrada con el ID {data.id}")

        caja = (
            Caja(
                id=data.id,
                id_machine=data.id_machine,
                activo=data.activo,
            )
            if data.id is not None
            else Caja(
                id_machine=data.id_machine,
                activo=data.activo,
            )
        )

        s.add(caja)
        s.commit()
        s.refresh(caja)
        return CajaDTO.model_validate(caja)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_caja(caja_id: int, db: Session | None = None) -> CajaDTO | None:
    """Obtiene los datos de una caja por su ID."""

    def _logic(s: Session) -> CajaDTO | None:
        caja = s.get(Caja, caja_id)
        if not caja:
            return None
        return CajaDTO.model_validate(caja)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_caja_por_machine_id(
    id_machine: str, db: Session | None = None
) -> CajaDTO | None:
    """Busca una caja por su código identificador id_machine."""

    def _logic(s: Session) -> CajaDTO | None:
        caja = s.scalar(select(Caja).where(Caja.id_machine == id_machine))
        if not caja:
            return None
        return CajaDTO.model_validate(caja)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_caja_local(db: Session | None = None) -> CajaDTO | None:
    """Obtiene la caja asignada a esta máquina según su serial o identificador único.

    Retorna None si no hay ninguna caja registrada/vinculada a este equipo.
    """
    machine_id = obtener_id_machine()
    if not machine_id:
        return None
    return obtener_caja_por_machine_id(machine_id, db=db)


def obtener_o_crear_caja_local(db: Session | None = None) -> CajaDTO:
    """Obtiene la caja asignada a esta máquina según su serial (/etc/machine-id).

    Si no se encuentra ninguna registrada con dicho serial, la crea automáticamente.
    """
    machine_id = obtener_id_machine()

    def _logic(s: Session) -> CajaDTO:
        if machine_id:
            caja_existente = s.scalar(select(Caja).where(Caja.id_machine == machine_id))
            if caja_existente:
                return CajaDTO.model_validate(caja_existente)

        nueva_caja = Caja(id_machine=machine_id)
        s.add(nueva_caja)
        try:
            s.commit()
            s.refresh(nueva_caja)
            return CajaDTO.model_validate(nueva_caja)
        except IntegrityError:
            s.rollback()
            if machine_id:
                caja_existente = s.scalar(select(Caja).where(Caja.id_machine == machine_id))
                if caja_existente:
                    return CajaDTO.model_validate(caja_existente)
            raise

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_cajas(
    solo_activas: bool = False, db: Session | None = None
) -> list[CajaDTO]:
    """Retorna el listado de cajas registradas."""

    def _logic(s: Session) -> list[CajaDTO]:
        stmt = select(Caja)
        if solo_activas:
            stmt = stmt.where(Caja.activo.is_(True))
        stmt = stmt.order_by(Caja.id)
        cajas = s.scalars(stmt).all()
        return [CajaDTO.model_validate(c) for c in cajas]

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def actualizar_caja(
    caja_id: int, data: CajaUpdateDTO, db: Session | None = None
) -> CajaDTO | None:
    """Actualiza la información de una caja existente."""

    def _logic(s: Session) -> CajaDTO | None:
        caja = s.get(Caja, caja_id)
        if not caja:
            return None

        if data.id_machine is not None and data.id_machine != caja.id_machine:
            existing = s.scalar(select(Caja).where(Caja.id_machine == data.id_machine))
            if existing:
                raise ValueError(
                    f"Ya existe una caja asignada al id_machine '{data.id_machine}' (Caja ID {existing.id})"
                )
            caja.id_machine = data.id_machine


        if data.activo is not None:
            caja.activo = data.activo

        s.commit()
        s.refresh(caja)
        return CajaDTO.model_validate(caja)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def eliminar_caja(caja_id: int, db: Session | None = None) -> bool:
    """Elimina una caja. Si tiene ventas registradas, realiza soft-delete (activo=False)."""

    def _logic(s: Session) -> bool:
        caja = s.get(Caja, caja_id)
        if not caja:
            return False

        ventas_asociadas = s.scalars(select(Venta).where(Venta.caja_id == caja_id)).all()
        if ventas_asociadas:
            caja.activo = False
            s.commit()
            return False

        s.delete(caja)
        s.commit()
        return True

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)

