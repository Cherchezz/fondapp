from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dto.reporteDTO import (
    ReporteVentaCategoriaDTO,
    ReporteVentaCategoriaItemDTO,
    ReporteVentaGarzonDTO,
    ReporteVentaGarzonItemDTO,
)
from app.models.database import session as default_sessionmaker
from app.models.garzon import Garzon
from app.models.producto import Categoria, Producto
from app.models.venta import LineaVenta, Venta
from app.utils.date_utils import convertir_a_utc


def obtener_reporte_ventas_categoria(
    fecha_inicio: datetime,
    fecha_fin: datetime,
    numero_caja: int | None = None,
    categoria_id: int | None = None,
    db: Session | None = None,
) -> ReporteVentaCategoriaDTO:
    """Obtiene el reporte de ventas por categoría de producto y producto dentro de un rango de fechas.

    Permite filtrar por número de caja y/o por una categoría de producto específica.
    """

    def _logic(s: Session) -> ReporteVentaCategoriaDTO:
        f_ini_utc = convertir_a_utc(fecha_inicio)
        f_fin_utc = convertir_a_utc(fecha_fin)

        stmt = (
            select(
                Producto.id.label("producto_id"),
                Producto.nombre.label("producto_nombre"),
                Categoria.nombre.label("categoria_nombre"),
                func.sum(LineaVenta.cantidad).label("cantidad"),
                func.sum(LineaVenta.subtotal_cliente).label("subtotal"),
            )
            .select_from(LineaVenta)
            .join(Venta, LineaVenta.venta_id == Venta.id)
            .join(Producto, LineaVenta.producto_id == Producto.id)
            .join(Categoria, Producto.categoria_id == Categoria.id)
            .where(
                Venta.anulada.is_(False),
                Venta.created_at >= f_ini_utc,
                Venta.created_at <= f_fin_utc,
            )
        )

        if numero_caja is not None:
            stmt = stmt.where(Venta.numero_caja == numero_caja)

        if categoria_id is not None:
            stmt = stmt.where(Producto.categoria_id == categoria_id)

        stmt = stmt.group_by(Producto.id, Producto.nombre, Categoria.nombre).order_by(
            Categoria.nombre, Producto.nombre
        )

        rows = s.execute(stmt).all()

        items: list[ReporteVentaCategoriaItemDTO] = []
        for r in rows:
            items.append(
                ReporteVentaCategoriaItemDTO(
                    producto_id=r.producto_id,
                    producto_nombre=r.producto_nombre,
                    categoria_nombre=r.categoria_nombre,
                    cantidad=int(r.cantidad or 0),
                    subtotal=int(r.subtotal or 0),
                )
            )

        total_general = sum(item.subtotal for item in items)

        cat_nombre = None
        if categoria_id is not None:
            cat_obj = s.get(Categoria, categoria_id)
            if cat_obj:
                cat_nombre = cat_obj.nombre
            elif items:
                cat_nombre = items[0].categoria_nombre

        return ReporteVentaCategoriaDTO(
            numero_caja=numero_caja,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            categoria_id=categoria_id,
            categoria_nombre=cat_nombre,
            items=items,
            total_general=total_general,
        )

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_reporte_ventas_garzon(
    fecha_inicio: datetime,
    fecha_fin: datetime,
    numero_caja: int | None = None,
    garzon_id: int | None = None,
    db: Session | None = None,
) -> ReporteVentaGarzonDTO:
    """Obtiene el reporte de ventas agrupado por garzón dentro de un rango de fechas.

    Permite filtrar opcionalmente por número de caja y/o por garzón.
    """

    def _logic(s: Session) -> ReporteVentaGarzonDTO:
        f_ini_utc = convertir_a_utc(fecha_inicio)
        f_fin_utc = convertir_a_utc(fecha_fin)

        subtotal_expr = func.sum(LineaVenta.subtotal_garzon)
        stmt = (
            select(
                Garzon.id.label("garzon_id"),
                Garzon.nombre.label("garzon_nombre"),
                Garzon.apellido.label("garzon_apellido"),
                func.sum(LineaVenta.cantidad).label("cantidad_productos"),
                subtotal_expr.label("total_precio_garzon"),
            )
            .select_from(LineaVenta)
            .join(Venta, LineaVenta.venta_id == Venta.id)
            .join(Garzon, Venta.garzon_id == Garzon.id)
            .where(
                Venta.anulada.is_(False),
                Venta.created_at >= f_ini_utc,
                Venta.created_at <= f_fin_utc,
            )
        )

        if numero_caja is not None:
            stmt = stmt.where(Venta.numero_caja == numero_caja)

        if garzon_id is not None:
            stmt = stmt.where(Venta.garzon_id == garzon_id)

        stmt = stmt.group_by(Garzon.id, Garzon.nombre, Garzon.apellido).order_by(
            subtotal_expr.desc()
        )

        rows = s.execute(stmt).all()

        items: list[ReporteVentaGarzonItemDTO] = []
        for r in rows:
            items.append(
                ReporteVentaGarzonItemDTO(
                    garzon_id=r.garzon_id,
                    garzon_nombre=f"{r.garzon_nombre} {r.garzon_apellido}",
                    cantidad_productos=int(r.cantidad_productos or 0),
                    total_precio_garzon=int(r.total_precio_garzon or 0),
                )
            )

        total_productos = sum(i.cantidad_productos for i in items)
        total_general = sum(i.total_precio_garzon for i in items)

        return ReporteVentaGarzonDTO(
            numero_caja=numero_caja,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            items=items,
            total_productos=total_productos,
            total_general=total_general,
        )

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)
