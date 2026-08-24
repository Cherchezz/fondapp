from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.dto.productoDTO import (
    CategoriaDTO,
    CategoriaCreateDTO,
    CategoriaUpdateDTO,
    ProductoDTO,
    ProductoCreateDTO,
    ProductoUpdateDTO,
)
from app.models.producto import Categoria, Producto
from app.models.database import session as default_sessionmaker
from app.utils.image_handler import guardar_imagen_producto
from app.models.venta import LineaVenta

# --- Categorías ---


def crear_categoria(
    data: CategoriaCreateDTO, db: Session | None = None
) -> CategoriaDTO:
    def _logic(s: Session) -> CategoriaDTO:
        existing = s.scalar(select(Categoria).where(Categoria.nombre == data.nombre))
        if existing:
            raise ValueError(f"Ya existe una categoría con el nombre '{data.nombre}'")
        categoria = Categoria(nombre=data.nombre)
        s.add(categoria)
        s.commit()
        s.refresh(categoria)
        return CategoriaDTO.model_validate(categoria)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_categoria(
    categoria_id: int, db: Session | None = None
) -> CategoriaDTO | None:
    def _logic(s: Session) -> CategoriaDTO | None:
        cat = s.get(Categoria, categoria_id)
        if not cat:
            return None
        return CategoriaDTO.model_validate(cat)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_categorias(db: Session | None = None) -> list[CategoriaDTO]:
    def _logic(s: Session) -> list[CategoriaDTO]:
        cats = s.scalars(select(Categoria).order_by(Categoria.id)).all()
        return [CategoriaDTO.model_validate(c) for c in cats]

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def actualizar_categoria(
    categoria_id: int, data: CategoriaUpdateDTO, db: Session | None = None
) -> CategoriaDTO | None:
    def _logic(s: Session) -> CategoriaDTO | None:
        cat = s.get(Categoria, categoria_id)
        if not cat:
            return None
        if data.nombre is not None and data.nombre.strip():
            nuevo_nombre = data.nombre.strip()
            existing = s.scalar(
                select(Categoria).where(
                    Categoria.nombre == nuevo_nombre, Categoria.id != categoria_id
                )
            )
            if existing:
                raise ValueError(
                    f"Ya existe otra categoría con el nombre '{nuevo_nombre}'"
                )
            cat.nombre = nuevo_nombre
        s.commit()
        s.refresh(cat)
        return CategoriaDTO.model_validate(cat)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def eliminar_categoria(categoria_id: int, db: Session | None = None) -> bool:
    def _logic(s: Session) -> bool:
        cat = s.get(Categoria, categoria_id)
        if not cat:
            return False
        # Verificar si hay productos asociados
        prods = s.scalars(
            select(Producto).where(Producto.categoria_id == categoria_id)
        ).all()
        if prods:
            raise ValueError(
                f"No se puede eliminar la categoría porque tiene {len(prods)} productos asociados"
            )
        s.delete(cat)
        s.commit()
        return True

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


# --- Productos ---


def crear_producto(data: ProductoCreateDTO, db: Session | None = None) -> ProductoDTO:
    def _logic(s: Session) -> ProductoDTO:
        cat = s.get(Categoria, data.categoria_id)
        if not cat:
            raise ValueError(f"La categoría con ID {data.categoria_id} no existe")

        img_path = (
            guardar_imagen_producto(data.imagen_producto)
            if data.imagen_producto
            else None
        )

        producto = Producto(
            nombre=data.nombre,
            precio_garzon=data.precio_garzon,
            precio_cliente=data.precio_cliente,
            imagen_producto=img_path,
            categoria_id=data.categoria_id,
            activo=data.activo,
        )
        s.add(producto)
        s.commit()
        s.refresh(producto)
        # Asegurar carga de relación categoría para DTO
        s.refresh(producto, attribute_names=["categoria"])
        return ProductoDTO.model_validate(producto)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def obtener_producto(producto_id: int, db: Session | None = None) -> ProductoDTO | None:
    def _logic(s: Session) -> ProductoDTO | None:
        stmt = (
            select(Producto)
            .options(joinedload(Producto.categoria))
            .where(Producto.id == producto_id)
        )
        prod = s.scalar(stmt)
        if not prod:
            return None
        return ProductoDTO.model_validate(prod)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def listar_productos(
    categoria_id: int | None = None,
    solo_activos: bool = False,
    db: Session | None = None,
) -> list[ProductoDTO]:
    def _logic(s: Session) -> list[ProductoDTO]:
        stmt = select(Producto).options(joinedload(Producto.categoria))
        if solo_activos:
            stmt = stmt.where(Producto.activo == True)
        if categoria_id is not None:
            stmt = stmt.where(Producto.categoria_id == categoria_id)
        stmt = stmt.order_by(Producto.id)
        prods = s.scalars(stmt).unique().all()
        return [ProductoDTO.model_validate(p) for p in prods]

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def actualizar_producto(
    producto_id: int, data: ProductoUpdateDTO, db: Session | None = None
) -> ProductoDTO | None:
    def _logic(s: Session) -> ProductoDTO | None:
        stmt = (
            select(Producto)
            .options(joinedload(Producto.categoria))
            .where(Producto.id == producto_id)
        )
        prod = s.scalar(stmt)
        if not prod:
            return None
        if data.categoria_id is not None and data.categoria_id != prod.categoria_id:
            cat = s.get(Categoria, data.categoria_id)
            if not cat:
                raise ValueError(f"La categoría con ID {data.categoria_id} no existe")
            prod.categoria_id = data.categoria_id
        if data.nombre is not None:
            prod.nombre = data.nombre
        if data.precio_garzon is not None:
            prod.precio_garzon = data.precio_garzon
        if data.precio_cliente is not None:
            prod.precio_cliente = data.precio_cliente
        if data.imagen_producto is not None:
            prod.imagen_producto = (
                guardar_imagen_producto(data.imagen_producto)
                if data.imagen_producto
                else None
            )
        if data.activo is not None:
            prod.activo = data.activo
        s.commit()
        s.refresh(prod)
        s.refresh(prod, attribute_names=["categoria"])
        return ProductoDTO.model_validate(prod)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def cambiar_estado_producto(
    producto_id: int, activo: bool, db: Session | None = None
) -> ProductoDTO | None:
    def _logic(s: Session) -> ProductoDTO | None:
        stmt = (
            select(Producto)
            .options(joinedload(Producto.categoria))
            .where(Producto.id == producto_id)
        )
        prod = s.scalar(stmt)
        if not prod:
            return None
        prod.activo = activo
        s.commit()
        s.refresh(prod)
        s.refresh(prod, attribute_names=["categoria"])
        return ProductoDTO.model_validate(prod)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)


def eliminar_producto(producto_id: int, db: Session | None = None) -> tuple[bool, bool]:
    """
    Intenta eliminar un producto.
    Si no tiene ventas registradas, realiza un borrado físico.
    Si tiene ventas registradas, realiza un borrado lógico (desactivación).
    Retorna tupla (exito, es_borrado_fisico).
    """

    def _logic(s: Session) -> tuple[bool, bool]:
        prod = s.get(Producto, producto_id)
        if not prod:
            return (False, False)
        # Verificar si hay ventas registradas con este producto
        lineas = s.scalars(
            select(LineaVenta).where(LineaVenta.producto_id == producto_id)
        ).all()
        if lineas:
            # Borrado Lógico (Soft Delete)
            prod.activo = False
            s.commit()
            return (True, False)
        else:
            # Borrado Físico
            s.delete(prod)
            s.commit()
            return (True, True)

    if db is not None:
        return _logic(db)
    with default_sessionmaker() as db_session:
        return _logic(db_session)
