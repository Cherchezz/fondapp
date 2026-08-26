from app.models.database import Base, _engine, session
from app.dto.cajeroDTO import CajeroCreateDTO
from app.dto.garzonDTO import GarzonCreateDTO
from app.dto.productoDTO import CategoriaCreateDTO, ProductoCreateDTO
from app.dto.ventaDTO import MetodoPagoCreateDTO

import app.services.cajero_se as cajero_se
import app.services.garzon_se as garzon_se
import app.services.producto_se as producto_se
import app.services.venta_se as venta_se


from sqlalchemy import text


def init_db_and_seed():
    Base.metadata.create_all(_engine)

    # Migración automática si la columna 'activo' no existía previamente en la BD de SQLite
    with _engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE productos ADD COLUMN activo BOOLEAN DEFAULT 1"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE cajeros ADD COLUMN activo BOOLEAN DEFAULT 1"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE ventas ADD COLUMN caja_id INTEGER REFERENCES cajas(id)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE metodos_pago ADD COLUMN permite_vuelto BOOLEAN DEFAULT 0"))
            conn.commit()
        except Exception:
            pass

    with session() as db:
        # 1. Métodos de pago
        metodos = venta_se.listar_metodos_pago(db=db)
        if not metodos:
            venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo", permite_vuelto=True), db=db)
            for nombre in ["Débito", "Crédito", "Transferencia"]:
                venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre=nombre, permite_vuelto=False), db=db)

        # 2. Categorías y Productos
        categorias = producto_se.listar_categorias(db=db)
        if not categorias:
            cat_comidas = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Comidas"), db=db)
            cat_bebidas = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Bebidas"), db=db)
            cat_tragos = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Tragos"), db=db)
            cat_postres = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Postres"), db=db)

            productos_iniciales = [
                ("Empanada de Pino", 500, 2500, cat_comidas.id, "uploads/empanada.png"),
                ("Anticucho de Carne", 1000, 4500, cat_comidas.id, "uploads/anticucho.png"),
                ("Choripán en Marraqueta", 400, 2000, cat_comidas.id, None),
                ("Sopaipillas con Pebre (3 un)", 300, 1500, cat_comidas.id, None),
                ("Terremoto 500cc", 800, 3500, cat_tragos.id, "uploads/terremoto.png"),
                ("Chicha de Curacaví 1L", 1000, 5000, cat_tragos.id, None),
                ("Mote con Huesillo", 400, 2000, cat_bebidas.id, "uploads/mote_huesillo.png"),
                ("Bebida en Lata 350cc", 300, 1500, cat_bebidas.id, None),
                ("Leche Asada", 400, 2000, cat_postres.id, None),
            ]

            for nombre, p_garzon, p_cliente, cat_id, img_path in productos_iniciales:
                producto_se.crear_producto(
                    ProductoCreateDTO(
                        nombre=nombre,
                        precio_garzon=p_garzon,
                        precio_cliente=p_cliente,
                        categoria_id=cat_id,
                        imagen_producto=img_path,
                    ),
                    db=db,
                )

        # 3. Cajeros
        cajeros = cajero_se.listar_cajeros(db=db)
        if not cajeros:
            cajero_se.crear_cajero(CajeroCreateDTO(nombre="Juan", apellido="Pérez", rut="11.111.111-1"), db=db)
            cajero_se.crear_cajero(CajeroCreateDTO(nombre="María", apellido="González", rut="12.222.222-2"), db=db)

        # 4. Garzones
        garzones = garzon_se.listar_garzones(db=db)
        if not garzones:
            garzon_se.crear_garzon(GarzonCreateDTO(nombre="Pedro", apellido="Morales", rut="15.333.333-3", activo=True), db=db)
            garzon_se.crear_garzon(GarzonCreateDTO(nombre="Ana", apellido="Sepúlveda", rut="16.444.444-4", activo=True), db=db)
            garzon_se.crear_garzon(GarzonCreateDTO(nombre="Diego", apellido="Torres", rut="17.555.555-5", activo=False), db=db)


if __name__ == "__main__":
    init_db_and_seed()
    print("Base de datos inicializada y datos de prueba cargados correctamente.")
