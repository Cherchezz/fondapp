import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.database import Base, _engine
from app.dto.cajeroDTO import CajeroCreateDTO, CajeroUpdateDTO
from app.dto.garzonDTO import GarzonCreateDTO, GarzonUpdateDTO
from app.dto.productoDTO import CategoriaCreateDTO, CategoriaUpdateDTO, ProductoCreateDTO, ProductoUpdateDTO
from app.dto.ventaDTO import MetodoPagoCreateDTO, MetodoPagoUpdateDTO, VentaCreateDTO, LineaVentaCreateDTO

import app.services.cajero_se as cajero_se
import app.services.garzon_se as garzon_se
import app.services.producto_se as producto_se
import app.services.venta_se as venta_se


@pytest.fixture
def db_session(monkeypatch):
    Base.metadata.create_all(_engine)
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
    with TestingSession() as session:
        yield session


def test_cajero_service(db_session):
    # Crear Cajero
    cajero_data = CajeroCreateDTO(nombre="Juan", apellido="Pérez", rut="11111111-1")
    cajero = cajero_se.crear_cajero(cajero_data, db=db_session)
    assert cajero.id is not None
    assert cajero.nombre == "Juan"
    assert cajero.rut == "11111111-1"

    # RUT Duplicado
    with pytest.raises(ValueError, match="Ya existe un cajero"):
        cajero_se.crear_cajero(cajero_data, db=db_session)

    # Obtener por ID y RUT
    c1 = cajero_se.obtener_cajero(cajero.id, db=db_session)
    assert c1 is not None and c1.nombre == "Juan"

    c2 = cajero_se.obtener_cajero_por_rut("11111111-1", db=db_session)
    assert c2 is not None and c2.id == cajero.id

    # Listar
    cajeros = cajero_se.listar_cajeros(db=db_session)
    assert len(cajeros) == 1

    # Actualizar
    upd = cajero_se.actualizar_cajero(cajero.id, CajeroUpdateDTO(nombre="Juan Carlos"), db=db_session)
    assert upd.nombre == "Juan Carlos"

    # Eliminar
    res = cajero_se.eliminar_cajero(cajero.id, db=db_session)
    assert res is True
    assert cajero_se.obtener_cajero(cajero.id, db=db_session) is None


def test_garzon_service(db_session):
    # Crear Garzón
    g_data = GarzonCreateDTO(nombre="Pedro", apellido="Gómez", rut="22222222-2", activo=True)
    garzon = garzon_se.crear_garzon(g_data, db=db_session)
    assert garzon.id is not None
    assert garzon.activo is True

    # Cambiar estado
    g_updated = garzon_se.cambiar_estado_garzon(garzon.id, False, db=db_session)
    assert g_updated.activo is False

    # Listar solo activos vs todos
    g_activos = garzon_se.listar_garzones(solo_activos=True, db=db_session)
    assert len(g_activos) == 0

    g_todos = garzon_se.listar_garzones(solo_activos=False, db=db_session)
    assert len(g_todos) == 1


def test_producto_categoria_service(db_session):
    # Crear Categoría
    cat_dto = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Bebidas"), db=db_session)
    assert cat_dto.id is not None
    assert cat_dto.nombre == "Bebidas"

    # Crear Producto
    p_data = ProductoCreateDTO(
        nombre="Empanada de Pino",
        precio_garzon=500,
        precio_cliente=2500,
        categoria_id=cat_dto.id,
    )
    prod = producto_se.crear_producto(p_data, db=db_session)
    assert prod.id is not None
    assert prod.precio_garzon == 500
    assert prod.precio_cliente == 2500
    assert prod.categoria.nombre == "Bebidas"

    # Listar Productos
    prods = producto_se.listar_productos(categoria_id=cat_dto.id, db=db_session)
    assert len(prods) == 1

    # Actualizar Categoría
    cat_upd = producto_se.actualizar_categoria(cat_dto.id, CategoriaUpdateDTO(nombre="Bebidas Frías"), db=db_session)
    assert cat_upd is not None and cat_upd.nombre == "Bebidas Frías"

    # Actualizar Producto
    p_upd = producto_se.actualizar_producto(prod.id, ProductoUpdateDTO(nombre="Empanada de Pino Especial", precio_cliente=3000), db=db_session)
    assert p_upd is not None and p_upd.nombre == "Empanada de Pino Especial" and p_upd.precio_cliente == 3000

    # Intentar eliminar categoría con productos (debe fallar)
    with pytest.raises(ValueError, match="productos asociados"):
        producto_se.eliminar_categoria(cat_dto.id, db=db_session)

    # Eliminar Producto sin ventas (borrado físico) y luego eliminar Categoría
    res_p = producto_se.eliminar_producto(prod.id, db=db_session)
    assert res_p == (True, True)
    res_c = producto_se.eliminar_categoria(cat_dto.id, db=db_session)
    assert res_c is True


def test_venta_flujo_completo(db_session):
    # Setup de dependencias: Cajero, Garzon, Categoría, Producto, Método de Pago
    cajero = cajero_se.crear_cajero(CajeroCreateDTO(nombre="Carlos", apellido="Díaz", rut="33333333-3"), db=db_session)
    garzon = garzon_se.crear_garzon(GarzonCreateDTO(nombre="María", apellido="Rojas", rut="44444444-4", activo=True), db=db_session)
    cat = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Comidas"), db=db_session)

    prod1 = producto_se.crear_producto(ProductoCreateDTO(nombre="Antucho", precio_garzon=1000, precio_cliente=5000, categoria_id=cat.id), db=db_session)
    prod2 = producto_se.crear_producto(ProductoCreateDTO(nombre="Mote con Huesillo", precio_garzon=400, precio_cliente=2000, categoria_id=cat.id), db=db_session)

    mp = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo"), db=db_session)

    # 1. Crear Venta
    # 2 Antuchos (2 * (5000 - 1000) = 8000 comisión garzon)
    # 3 Mote (3 * (2000 - 400) = 4800 comisión garzon)
    # Propina: 1000
    # Total Cliente: 10000 + 6000 + 1000 = 17000
    # Total Garzón: 8000 + 4800 + 1000 = 13800
    v_data = VentaCreateDTO(
        numero_caja=1,
        cajero_id=cajero.id,
        garzon_id=garzon.id,
        metodo_pago_id=mp.id,
        propina=1000,
        lineas=[
            LineaVentaCreateDTO(producto_id=prod1.id, cantidad=2),
            LineaVentaCreateDTO(producto_id=prod2.id, cantidad=3),
        ]
    )

    venta = venta_se.crear_venta(v_data, db=db_session)

    assert venta.id is not None
    assert venta.total_cliente == 17000
    assert venta.total_garzon == 13800
    assert venta.comision_pagada is False
    assert venta.anulada is False
    assert len(venta.lineas_venta) == 2

    # 2. Intentar crear venta con garzón inactivo (debe fallar)
    garzon_se.cambiar_estado_garzon(garzon.id, False, db=db_session)
    with pytest.raises(ValueError, match="no está activo"):
        venta_se.crear_venta(v_data, db=db_session)

    # Reactivar garzon
    garzon_se.cambiar_estado_garzon(garzon.id, True, db=db_session)

    # Crear segunda venta (1 Antucho = 5000 cliente, (5000 - 1000) = 4000 garzon, propina 0)
    v2_data = VentaCreateDTO(
        numero_caja=1,
        cajero_id=cajero.id,
        garzon_id=garzon.id,
        metodo_pago_id=mp.id,
        propina=0,
        lineas=[LineaVentaCreateDTO(producto_id=prod1.id, cantidad=1)]
    )
    v2 = venta_se.crear_venta(v2_data, db=db_session)
    assert v2.total_cliente == 5000
    assert v2.total_garzon == 4000

    # 3. Consultar Resumen del Garzón
    resumen = venta_se.obtener_resumen_garzon(garzon.id, db=db_session)
    assert resumen.ventas_count == 2
    assert resumen.total_ventas_cliente == 22000
    assert resumen.comisiones_totales == 17800
    assert resumen.comisiones_pendientes == 17800
    assert resumen.comisiones_pagadas == 0

    # 4. Pagar comisiones del Garzón
    pagado = venta_se.pagar_comision_garzon(garzon.id, db=db_session)
    assert pagado == 17800

    resumen_post_pago = venta_se.obtener_resumen_garzon(garzon.id, db=db_session)
    assert resumen_post_pago.comisiones_pendientes == 0
    assert resumen_post_pago.comisiones_pagadas == 17800

    # Eliminar producto con ventas registradas (Soft Delete: exito=True, es_fisico=False)
    res_del = producto_se.eliminar_producto(prod1.id, db=db_session)
    assert res_del == (True, False)
    p1_check = producto_se.obtener_producto(prod1.id, db=db_session)
    assert p1_check is not None and p1_check.activo is False

    # 5. Anular venta v2
    v2_anulada = venta_se.anular_venta(v2.id, db=db_session)
    assert v2_anulada.anulada is True

    # Intentar anular de nuevo
    with pytest.raises(ValueError, match="ya se encuentra anulada"):
        venta_se.anular_venta(v2.id, db=db_session)


def test_producto_imagen_copiado(db_session, tmp_path):
    cat_dto = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Postres"), db=db_session)

    # Crear archivo de imagen temporal fuera de uploads/
    src_file = tmp_path / "foto_test.png"
    src_file.write_bytes(b"fake_image_bytes")

    p_data = ProductoCreateDTO(
        nombre="Flan Casero",
        precio_garzon=300,
        precio_cliente=1800,
        categoria_id=cat_dto.id,
        imagen_producto=str(src_file),
    )

    prod = producto_se.crear_producto(p_data, db=db_session)
    assert prod.imagen_producto is not None
    assert prod.imagen_producto.startswith("uploads/")


def test_metodo_pago_service(db_session):
    # Crear método de pago
    mp = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Tarjeta Debito"), db=db_session)
    assert mp.id is not None
    assert mp.nombre == "Tarjeta Debito"

    # Obtener método de pago por ID
    mp_found = venta_se.obtener_metodo_pago(mp.id, db=db_session)
    assert mp_found is not None
    assert mp_found.nombre == "Tarjeta Debito"

    # Actualizar método de pago
    mp_updated = venta_se.actualizar_metodo_pago(
        mp.id, MetodoPagoUpdateDTO(nombre="Débito WebPay"), db=db_session
    )
    assert mp_updated is not None
    assert mp_updated.nombre == "Débito WebPay"

    # Duplicado al actualizar (debe fallar)
    venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo"), db=db_session)
    with pytest.raises(ValueError, match="Ya existe un método de pago"):
        venta_se.actualizar_metodo_pago(mp.id, MetodoPagoUpdateDTO(nombre="Efectivo"), db=db_session)

    # Eliminar método de pago sin ventas asociadas
    deleted = venta_se.eliminar_metodo_pago(mp.id, db=db_session)
    assert deleted is True
    assert venta_se.obtener_metodo_pago(mp.id, db=db_session) is None


def test_formatear_ticket_impresora(db_session):
    import app.services.impresora_se as impresora_se

    cajero = cajero_se.crear_cajero(CajeroCreateDTO(nombre="Pedro", apellido="Pérez", rut="55555555-5"), db=db_session)
    garzon = garzon_se.crear_garzon(GarzonCreateDTO(nombre="Ana", apellido="Gómez", rut="66666666-6", activo=True), db=db_session)
    cat = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Bebidas"), db=db_session)
    prod = producto_se.crear_producto(ProductoCreateDTO(nombre="Bebida 500ml", precio_garzon=300, precio_cliente=1500, categoria_id=cat.id), db=db_session)
    mp = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo Ticket"), db=db_session)

    v_data = VentaCreateDTO(
        numero_caja=1,
        cajero_id=cajero.id,
        garzon_id=garzon.id,
        metodo_pago_id=mp.id,
        propina=500,
        lineas=[LineaVentaCreateDTO(producto_id=prod.id, cantidad=2)]
    )
    venta = venta_se.crear_venta(v_data, db=db_session)

    ticket_text = impresora_se.formatear_ticket_venta(venta)
    assert "FONDA LA BERTA" in ticket_text
    assert "Bebida 500ml" in ticket_text
    assert "$3.500" in ticket_text  # Total 3000 + 500 propina

    ticket_garzon = impresora_se.formatear_ticket_garzon(venta)
    assert "TICKET GARZON" in ticket_garzon or "TICKET GARZÓN" in ticket_garzon
    assert "$1.200" in ticket_garzon  # Comisión unitaria (1500 - 300)
    assert "$2.400" in ticket_garzon  # Subtotal comisión (1200 * 2)
    assert "$500" in ticket_garzon  # Propina

    comandas = impresora_se.formatear_comanda(venta)
    assert isinstance(comandas, dict)
    assert "Bebidas" in comandas
    assert "*** COMANDA - BEBIDAS ***" in comandas["Bebidas"]
    assert "2x" in comandas["Bebidas"]
    assert "Bebida 500ml" in comandas["Bebidas"]


def test_formatear_comandas_multicategoria(db_session):
    import app.services.impresora_se as impresora_se

    cajero = cajero_se.crear_cajero(CajeroCreateDTO(nombre="Pedro", apellido="Pérez", rut="77777777-7"), db=db_session)
    garzon = garzon_se.crear_garzon(GarzonCreateDTO(nombre="Ana", apellido="Gómez", rut="88888888-8", activo=True), db=db_session)
    
    cat_cocina = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Cocina"), db=db_session)
    cat_bar = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Bar"), db=db_session)

    p1 = producto_se.crear_producto(ProductoCreateDTO(nombre="Empanada", precio_garzon=500, precio_cliente=2000, categoria_id=cat_cocina.id), db=db_session)
    p2 = producto_se.crear_producto(ProductoCreateDTO(nombre="Cerveza", precio_garzon=400, precio_cliente=3000, categoria_id=cat_bar.id), db=db_session)

    mp = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo Test"), db=db_session)

    v_data = VentaCreateDTO(
        numero_caja=1,
        cajero_id=cajero.id,
        garzon_id=garzon.id,
        metodo_pago_id=mp.id,
        propina=0,
        lineas=[
            LineaVentaCreateDTO(producto_id=p1.id, cantidad=3),
            LineaVentaCreateDTO(producto_id=p2.id, cantidad=2),
        ]
    )
    venta = venta_se.crear_venta(v_data, db=db_session)

    comandas = impresora_se.formatear_comanda(venta)
    assert len(comandas) == 2
    assert "Cocina" in comandas
    assert "Bar" in comandas

    assert "*** COMANDA - COCINA ***" in comandas["Cocina"]
    assert "3x" in comandas["Cocina"]
    assert "Empanada" in comandas["Cocina"]
    assert "Cerveza" not in comandas["Cocina"]

    assert "*** COMANDA - BAR ***" in comandas["Bar"]
    assert "2x" in comandas["Bar"]
    assert "Cerveza" in comandas["Bar"]
    assert "Empanada" not in comandas["Bar"]


def test_date_utils_timezone_chile():
    from datetime import datetime, timezone
    from app.utils.date_utils import formatear_fecha_local

    # Invierno en Chile (julio): UTC-4 (18:30 UTC -> 14:30 Chile)
    dt_invierno = datetime(2026, 7, 15, 18, 30, 0, tzinfo=timezone.utc)
    res_inv = formatear_fecha_local(dt_invierno, "%d/%m/%Y %H:%M")
    assert res_inv == "15/07/2026 14:30"

    # Verano en Chile (diciembre): UTC-3 (18:30 UTC -> 15:30 Chile)
    dt_verano = datetime(2026, 12, 15, 18, 30, 0, tzinfo=timezone.utc)
    res_ver = formatear_fecha_local(dt_verano, "%d/%m/%Y %H:%M")
    assert res_ver == "15/12/2026 15:30"

    # Naive datetime (proviene de DB en UTC)
    dt_naive = datetime(2026, 7, 15, 18, 30, 0)
    res_naive = formatear_fecha_local(dt_naive, "%d/%m/%Y %H:%M")
    assert res_naive == "15/07/2026 14:30"


def test_reporte_ventas_categoria_service(db_session):
    from datetime import datetime, timedelta
    import app.services.reporte_se as reporte_se
    import app.services.impresora_se as impresora_se

    cajero = cajero_se.crear_cajero(CajeroCreateDTO(nombre="Ana", apellido="López", rut="99999999-9"), db=db_session)
    garzon = garzon_se.crear_garzon(GarzonCreateDTO(nombre="Luis", apellido="Pérez", rut="10101010-1", activo=True), db=db_session)
    
    cat1 = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Comidas"), db=db_session)
    cat2 = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Bebidas"), db=db_session)

    prod1 = producto_se.crear_producto(ProductoCreateDTO(nombre="Empanada Pino", precio_garzon=500, precio_cliente=2500, categoria_id=cat1.id), db=db_session)
    prod2 = producto_se.crear_producto(ProductoCreateDTO(nombre="Jugo Natural", precio_garzon=300, precio_cliente=1500, categoria_id=cat2.id), db=db_session)

    mp = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo Reportes"), db=db_session)

    now = datetime.now()
    fecha_inicio = now - timedelta(days=1)
    fecha_fin = now + timedelta(days=1)

    v1_data = VentaCreateDTO(
        numero_caja=1,
        cajero_id=cajero.id,
        garzon_id=garzon.id,
        metodo_pago_id=mp.id,
        propina=0,
        lineas=[
            LineaVentaCreateDTO(producto_id=prod1.id, cantidad=3),
            LineaVentaCreateDTO(producto_id=prod2.id, cantidad=2),
        ]
    )
    venta_se.crear_venta(v1_data, db=db_session)

    reporte = reporte_se.obtener_reporte_ventas_categoria(fecha_inicio, fecha_fin, db=db_session)
    assert len(reporte.items) == 2
    assert reporte.total_general == (3 * 2500) + (2 * 1500)  # 7500 + 3000 = 10500

    # Filtrar por categoría 1
    reporte_cat1 = reporte_se.obtener_reporte_ventas_categoria(fecha_inicio, fecha_fin, categoria_id=cat1.id, db=db_session)
    assert len(reporte_cat1.items) == 1
    assert reporte_cat1.items[0].producto_nombre == "Empanada Pino"
    assert reporte_cat1.total_general == 7500

    # Probar formateo de ticket
    ticket_text = impresora_se.formatear_reporte_ventas_categoria(reporte)
    assert "REPORTE VENTAS POR CATEGORIA" in ticket_text
    assert "Empanada Pino" in ticket_text
    assert "$10.500" in ticket_text


def test_reporte_ventas_garzon_service(db_session):
    from datetime import datetime, timedelta
    import app.services.reporte_se as reporte_se
    import app.services.impresora_se as impresora_se

    cajero = cajero_se.crear_cajero(CajeroCreateDTO(nombre="Marta", apellido="Silva", rut="12121212-2"), db=db_session)
    garzon1 = garzon_se.crear_garzon(GarzonCreateDTO(nombre="Juan", apellido="Soto", rut="13131313-3", activo=True), db=db_session)
    garzon2 = garzon_se.crear_garzon(GarzonCreateDTO(nombre="Maria", apellido="Jara", rut="14141414-4", activo=True), db=db_session)
    
    cat = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Menu"), db=db_session)
    prod = producto_se.crear_producto(ProductoCreateDTO(nombre="Plato Fondo", precio_garzon=1000, precio_cliente=6000, categoria_id=cat.id), db=db_session)
    mp = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Débito Reportes"), db=db_session)

    now = datetime.now()
    fecha_inicio = now - timedelta(days=1)
    fecha_fin = now + timedelta(days=1)

    # Venta Garzón 1: 4 productos -> 24000
    v1_data = VentaCreateDTO(
        numero_caja=2,
        cajero_id=cajero.id,
        garzon_id=garzon1.id,
        metodo_pago_id=mp.id,
        propina=0,
        lineas=[LineaVentaCreateDTO(producto_id=prod.id, cantidad=4)]
    )
    venta_se.crear_venta(v1_data, db=db_session)

    # Venta Garzón 2: 2 productos -> 12000
    v2_data = VentaCreateDTO(
        numero_caja=2,
        cajero_id=cajero.id,
        garzon_id=garzon2.id,
        metodo_pago_id=mp.id,
        propina=0,
        lineas=[LineaVentaCreateDTO(producto_id=prod.id, cantidad=2)]
    )
    venta_se.crear_venta(v2_data, db=db_session)

    reporte = reporte_se.obtener_reporte_ventas_garzon(fecha_inicio, fecha_fin, numero_caja=2, db=db_session)
    assert len(reporte.items) == 2
    assert reporte.total_productos == 6
    assert reporte.total_general == 30000  # (4*5000) + (2*5000)
    assert reporte.items[0].garzon_nombre == "Juan Soto"
    assert reporte.items[0].total_precio_garzon == 20000
    assert reporte.items[1].garzon_nombre == "Maria Jara"
    assert reporte.items[1].total_precio_garzon == 10000

    # Probar formateo de ticket
    ticket_text = impresora_se.formatear_reporte_ventas_garzon(reporte)
    assert "REPORTE VENTAS GARZON" in ticket_text
    assert "Juan Soto" in ticket_text
    assert "Maria Jara" in ticket_text
    assert "$30.000" in ticket_text


def test_serial_machine_obtener_id():
    from app.utils.serial_machine import obtener_id_machine

    res = obtener_id_machine()
    # Retorna un string con el serial único de Linux (ej. /etc/machine-id) o None si no existe
    assert res is None or isinstance(res, str)


def test_caja_service_crud(db_session):
    from app.dto.cajaDTO import CajaCreateDTO, CajaUpdateDTO

    # 1. Crear Caja
    c1_data = CajaCreateDTO(id_machine="machine-id-111", activo=True)
    c1 = venta_se.crear_caja(c1_data, db=db_session)
    assert c1.id is not None
    assert c1.id_machine == "machine-id-111"

    # 2. Duplicate id_machine (debe fallar)
    with pytest.raises(ValueError, match="Ya existe una caja asignada al id_machine"):
        venta_se.crear_caja(c1_data, db=db_session)

    # 3. Obtener por ID e id_machine
    c_found = venta_se.obtener_caja(c1.id, db=db_session)
    assert c_found is not None and c_found.id_machine == "machine-id-111"

    c_m_found = venta_se.obtener_caja_por_machine_id("machine-id-111", db=db_session)
    assert c_m_found is not None and c_m_found.id == c1.id

    # 4. Listar cajas
    cajas = venta_se.listar_cajas(db=db_session)
    assert len(cajas) == 1

    # 5. Actualizar caja
    c_upd = venta_se.actualizar_caja(c1.id, CajaUpdateDTO(id_machine="machine-id-222"), db=db_session)
    assert c_upd is not None and c_upd.id_machine == "machine-id-222"

    # 6. Eliminar caja sin ventas (borrado físico)
    del_res = venta_se.eliminar_caja(c1.id, db=db_session)
    assert del_res is True
    assert venta_se.obtener_caja(c1.id, db=db_session) is None


def test_reporte_venta_view_cargar_cajas_dropdown(db_session, monkeypatch):
    from unittest.mock import MagicMock
    import flet as ft
    from app.views.reporte_venta_se import ReporteVentaView
    from app.dto.cajaDTO import CajaDTO, CajaCreateDTO

    monkeypatch.setattr("app.services.venta_se.listar_cajas", lambda solo_activas=False, db=None: [CajaDTO(id=1, activo=True), CajaDTO(id=2, activo=True)])

    # Create dummy cajas in DB
    venta_se.crear_caja(CajaCreateDTO(id_machine="test-machine-1", activo=True), db=db_session)
    venta_se.crear_caja(CajaCreateDTO(id_machine="test-machine-2", activo=True), db=db_session)

    mock_page = MagicMock(spec=ft.Page)
    view = ReporteVentaView(mock_page)
    
    # Run load_data which calls cargar_cajas_dropdown
    view.load_data()

    option_keys = [opt.key for opt in view.dd_caja.options]
    assert "todas" in option_keys
    assert len(view.dd_caja.options) >= 3


def test_reporte_venta_view_rango_fecha(db_session):
    from unittest.mock import MagicMock
    from datetime import datetime, timedelta
    import flet as ft
    from app.views.reporte_venta_se import ReporteVentaView

    mock_page = MagicMock(spec=ft.Page)
    mock_page.overlay = []
    view = ReporteVentaView(mock_page)

    # Assert default preset is custom and custom buttons are visible
    assert view.dd_rango_fecha.value == "custom"
    assert view.btn_fecha_inicio.visible is True

    # Test preset "ayer" hides custom date buttons
    view.dd_rango_fecha.value = "ayer"
    view.on_preset_fecha_changed(None)
    
    ayer = datetime.now().date() - timedelta(days=1)
    assert view.dt_inicio.date() == ayer
    assert view.dt_fin.date() == ayer
    assert view.btn_fecha_inicio.visible is False

    # Test preset "7_dias"
    view.dd_rango_fecha.value = "7_dias"
    view.on_preset_fecha_changed(None)
    hace_7 = datetime.now().date() - timedelta(days=6)
    assert view.dt_inicio.date() == hace_7
    assert view.btn_fecha_inicio.visible is False

    # Test preset "custom" shows buttons again
    view.dd_rango_fecha.value = "custom"
    view.on_preset_fecha_changed(None)
    assert view.btn_fecha_inicio.visible is True


def test_venta_caja_inactiva_rechazada(db_session):
    from app.dto.cajaDTO import CajaCreateDTO, CajaUpdateDTO
    from app.dto.cajeroDTO import CajeroCreateDTO
    from app.dto.garzonDTO import GarzonCreateDTO
    from app.dto.productoDTO import CategoriaCreateDTO, ProductoCreateDTO
    from app.dto.ventaDTO import MetodoPagoCreateDTO, VentaCreateDTO, LineaVentaCreateDTO

    # Setup entities
    cajero = cajero_se.crear_cajero(CajeroCreateDTO(nombre="Cajero", apellido="Test", rut="99999999-9"), db=db_session)
    garzon = garzon_se.crear_garzon(GarzonCreateDTO(nombre="Garzon", apellido="Test", rut="88888888-8"), db=db_session)
    metodo = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo Test", permite_vuelto=True), db=db_session)
    cat = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Test Cat"), db=db_session)
    prod = producto_se.crear_producto(ProductoCreateDTO(nombre="Prod Test", precio_garzon=100, precio_cliente=500, categoria_id=cat.id), db=db_session)

    # 1. Caja inactiva rechazada
    caja = venta_se.crear_caja(CajaCreateDTO(id_machine="machine-inactiva", activo=False), db=db_session)
    venta_data_caja_inactiva = VentaCreateDTO(
        numero_caja=caja.id,
        cajero_id=cajero.id,
        garzon_id=garzon.id,
        metodo_pago_id=metodo.id,
        lineas=[LineaVentaCreateDTO(producto_id=prod.id, cantidad=1)],
    )
    with pytest.raises(ValueError, match="se encuentra inactiva"):
        venta_se.crear_venta(venta_data_caja_inactiva, db=db_session)

    # 2. Activar caja -> venta exitosa
    venta_se.actualizar_caja(caja.id, CajaUpdateDTO(activo=True), db=db_session)
    v_ok = venta_se.crear_venta(venta_data_caja_inactiva, db=db_session)
    assert v_ok.id is not None
    assert v_ok.numero_caja == caja.id


def test_obtener_id_machine_fallback(monkeypatch):
    from app.utils.serial_machine import obtener_id_machine
    from pathlib import Path

    # Simular que los archivos no existen
    monkeypatch.setattr(Path, "exists", lambda self: False)
    machine_id = obtener_id_machine()
    assert machine_id is not None
    assert isinstance(machine_id, str)


def test_listar_ventas_filtro_comision_pagada(db_session):
    from app.dto.cajeroDTO import CajeroCreateDTO
    from app.dto.garzonDTO import GarzonCreateDTO
    from app.dto.productoDTO import CategoriaCreateDTO, ProductoCreateDTO
    from app.dto.ventaDTO import MetodoPagoCreateDTO, VentaCreateDTO, LineaVentaCreateDTO

    cajero = cajero_se.crear_cajero(CajeroCreateDTO(nombre="CajeroCom", apellido="Test", rut="77777777-7"), db=db_session)
    garzon = garzon_se.crear_garzon(GarzonCreateDTO(nombre="GarzonCom", apellido="Test", rut="66666666-6", activo=True), db=db_session)
    metodo = venta_se.crear_metodo_pago(MetodoPagoCreateDTO(nombre="Efectivo Com", permite_vuelto=True), db=db_session)
    cat = producto_se.crear_categoria(CategoriaCreateDTO(nombre="Cat Com"), db=db_session)
    prod = producto_se.crear_producto(ProductoCreateDTO(nombre="Prod Com", precio_garzon=200, precio_cliente=1000, categoria_id=cat.id), db=db_session)

    v1_dto = VentaCreateDTO(
        numero_caja=1,
        cajero_id=cajero.id,
        garzon_id=garzon.id,
        metodo_pago_id=metodo.id,
        lineas=[LineaVentaCreateDTO(producto_id=prod.id, cantidad=1)],
    )
    v1 = venta_se.crear_venta(v1_dto, db=db_session)

    # 1. Al crearse, comision_pagada es False
    pendientes = venta_se.listar_ventas(garzon_id=garzon.id, comision_pagada=False, db=db_session)
    pagadas = venta_se.listar_ventas(garzon_id=garzon.id, comision_pagada=True, db=db_session)
    assert len(pendientes) == 1
    assert len(pagadas) == 0

    # 2. Pagar comisión
    venta_se.pagar_comision_garzon(garzon.id, db=db_session)

    pendientes_post = venta_se.listar_ventas(garzon_id=garzon.id, comision_pagada=False, db=db_session)
    pagadas_post = venta_se.listar_ventas(garzon_id=garzon.id, comision_pagada=True, db=db_session)
    assert len(pendientes_post) == 0
    assert len(pagadas_post) == 1
    assert pagadas_post[0].id == v1.id


def test_reportes_view_init_and_load_data(db_session):
    from unittest.mock import MagicMock
    import flet as ft
    from app.views.reportes_view import ReportesView

    mock_page = MagicMock(spec=ft.Page)
    mock_page.overlay = []
    
    view = ReportesView(mock_page)
    assert view.segmented_button is not None
    assert view.dd_garzon_filter is not None
    assert view.dd_comision_filter is not None

    view.load_data()
    assert len(view.dd_garzon_filter.options) >= 1


def test_obtener_caja_local_sin_autocreacion(db_session, monkeypatch):
    monkeypatch.setattr("app.services.venta_se.obtener_id_machine", lambda: "unique-machine-test-123")

    # 1. Al no existir caja en la BD, obtener_caja_local debe retornar None sin insertar nada
    caja = venta_se.obtener_caja_local(db=db_session)
    assert caja is None

    cajas_en_bd = venta_se.listar_cajas(db=db_session)
    assert len(cajas_en_bd) == 0

    # 2. Si se crea una caja vinculada a ese serial, ahora sí la debe retornar
    venta_se.crear_caja(venta_se.CajaCreateDTO(id_machine="unique-machine-test-123", activo=True), db=db_session)
    caja_encontrada = venta_se.obtener_caja_local(db=db_session)
    assert caja_encontrada is not None
    assert caja_encontrada.id_machine == "unique-machine-test-123"













