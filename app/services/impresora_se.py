from escpos.printer import Usb
from app.dto.ventaDTO import VentaDTO
from app.dto.reporteDTO import ReporteVentaCategoriaDTO, ReporteVentaGarzonDTO
from app.utils.date_utils import formatear_fecha_local
from settings import PRINTER, NAME

ANCHO_TICKET = PRINTER["columnas"]


def obtener_impresora() -> Usb:
    """Retorna la instancia de la impresora USB configurada en settings.py."""
    return Usb(
        idVendor=PRINTER["id_vendor"],
        idProduct=PRINTER["id_product"],
        in_ep=PRINTER["in_ep"],
        out_ep=PRINTER["out_ep"],
    )


def formatear_ticket_venta(venta: VentaDTO) -> str: 
    """Formatea los datos de la venta en un ticket de 48 columnas."""
    fecha_hora_str = formatear_fecha_local(venta.created_at)
    cajero_id = getattr(venta, "cajero_id", getattr(venta.cajero, "id", ""))
    garzon_id = getattr(venta, "garzon_id", getattr(venta.garzon, "id", ""))
    metodo_nombre = venta.metodo_pago.nombre if hasattr(venta, "metodo_pago") and venta.metodo_pago else "Efectivo"

    lineas = [
        "=" * ANCHO_TICKET,
        NAME.center(ANCHO_TICKET),
        "=" * ANCHO_TICKET,
        f"Ticket N°: {venta.id}".ljust(24) + f"Caja: {venta.numero_caja}".rjust(24),
        f"Fecha: {fecha_hora_str}".ljust(ANCHO_TICKET),
        f"Cajero: {cajero_id} - {venta.cajero.nombre} {venta.cajero.apellido}".ljust(ANCHO_TICKET),
        f"Garzon: {garzon_id} - {venta.garzon.nombre} {venta.garzon.apellido}".ljust(ANCHO_TICKET),
        f"Forma de Pago: {metodo_nombre}".ljust(ANCHO_TICKET),
        "-" * ANCHO_TICKET,
        "CANT PRODUCTO".ljust(28) + "P.UNIT".rjust(9) + "SUBTOTAL".rjust(11),
        "-" * ANCHO_TICKET,
    ]

    for item in venta.lineas_venta:
        cant_prod = f"{item.cantidad}x  {item.producto.nombre}"[:27].ljust(28)
        p_unit = f"${item.precio_cliente:,}".replace(",", ".").rjust(9)
        subtotal = f"${item.subtotal_cliente:,}".replace(",", ".").rjust(11)
        lineas.append(f"{cant_prod}{p_unit}{subtotal}")

    lineas.append("-" * ANCHO_TICKET)

    if venta.propina > 0:
        subtotal_val = f"${venta.total_cliente - venta.propina:,}".replace(",", ".")
        propina_val = f"${venta.propina:,}".replace(",", ".")
        lineas.append("Subtotal:".ljust(37) + subtotal_val.rjust(11))
        lineas.append("Propina (10%):".ljust(37) + propina_val.rjust(11))
        lineas.append("-" * ANCHO_TICKET)

    total_val = f"${venta.total_cliente:,}".replace(",", ".")
    lineas.append("TOTAL:".ljust(37) + total_val.rjust(11))

    monto_recibido = getattr(venta, "monto_recibido", 0)
    vuelto = getattr(venta, "vuelto", 0)

    if monto_recibido > 0:
        recibido_val = f"${monto_recibido:,}".replace(",", ".")
        vuelto_val = f"${vuelto:,}".replace(",", ".")
        lineas.append("Paga con:".ljust(37) + recibido_val.rjust(11))
        lineas.append("Vuelto:".ljust(37) + vuelto_val.rjust(11))
    elif hasattr(venta, "metodo_pago") and venta.metodo_pago and getattr(venta.metodo_pago, "permite_vuelto", False):
        vuelto_val = f"${vuelto:,}".replace(",", ".")
        lineas.append("Vuelto:".ljust(37) + vuelto_val.rjust(11))

    lineas.append("=" * ANCHO_TICKET)
    lineas.append("Gracias por su preferencia".center(ANCHO_TICKET))

    return "\n".join(lineas)


def formatear_ticket_garzon(venta: VentaDTO) -> str:
    """Formatea el ticket resumen para el garzón (48 columnas)."""
    fecha_hora_str = formatear_fecha_local(venta.created_at)
    cajero_id = getattr(venta, "cajero_id", getattr(venta.cajero, "id", ""))
    garzon_id = getattr(venta, "garzon_id", getattr(venta.garzon, "id", ""))

    lineas = [
        "=" * ANCHO_TICKET,
        "TICKET GARZÓN".center(ANCHO_TICKET),
        "=" * ANCHO_TICKET,
        f"Ticket N°: {venta.id}".ljust(24) + f"Caja: {venta.numero_caja}".rjust(24),
        f"Fecha: {fecha_hora_str}".ljust(ANCHO_TICKET),
        f"Cajero: {cajero_id} - {venta.cajero.nombre} {venta.cajero.apellido}".ljust(ANCHO_TICKET),
        f"Garzon: {garzon_id} - {venta.garzon.nombre} {venta.garzon.apellido}".ljust(ANCHO_TICKET),
        "-" * ANCHO_TICKET,
        "CANT PRODUCTO".ljust(22) + "P.Cliet".rjust(8) + "COMIS".rjust(8) + "SUBTOTAL".rjust(10),
        "-" * ANCHO_TICKET,
    ]

    total_comision = 0
    for item in venta.lineas_venta:
        comision_item = (item.precio_cliente - item.precio_garzon)
        sub_total_comision = comision_item  * item.cantidad
        total_comision += comision_item  * item.cantidad

        cant_prod = f"{item.cantidad}x  {item.producto.nombre}"[:21].ljust(22)
        p_cliente = f"${item.precio_cliente:,}".replace(",", ".").rjust(8)
        comis_str = f"${comision_item:,}".replace(",", ".").rjust(8)
        subtotal_str = f"${sub_total_comision:,}".replace(",", ".").rjust(10)
        lineas.append(f"{cant_prod}{p_cliente}{comis_str}{subtotal_str}")

    lineas.append("-" * ANCHO_TICKET)

    comision_val = f"${total_comision:,}".replace(",", ".")
    propina_val = f"${venta.propina:,}".replace(",", ".")
    total_garzon_final = f"${total_comision + venta.propina:,}".replace(",", ".") 

    lineas.append("Comision Garzon:".ljust(37) + comision_val.rjust(11))
    lineas.append("Propina:".ljust(37) + propina_val.rjust(11))
    lineas.append("-" * ANCHO_TICKET)
    lineas.append("TOTAL GARZON:".ljust(37) + total_garzon_final.rjust(11))
    lineas.append("=" * ANCHO_TICKET)

    return "\n".join(lineas)


def formatear_comanda(venta: VentaDTO) -> dict[str, str]:
    """Formatea comandas separadas por categoría de producto en tickets de 48 columnas.
    Retorna un diccionario {nombre_categoria: texto_comanda}.
    """
    fecha_hora_str = formatear_fecha_local(venta.created_at)
    garzon_id = getattr(venta, "garzon_id", getattr(venta.garzon, "id", ""))

    # Agrupar productos por categoría
    categorias_map: dict[str, list] = {}
    for item in venta.lineas_venta:
        cat_nombre = (
            item.producto.categoria.nombre
            if (hasattr(item.producto, "categoria") and item.producto.categoria)
            else "General"
        )
        if cat_nombre not in categorias_map:
            categorias_map[cat_nombre] = []
        categorias_map[cat_nombre].append(item)

    comandas: dict[str, str] = {}
    for cat_nombre, items in categorias_map.items():
        lineas = [
            "=" * ANCHO_TICKET,
            f"*** COMANDA - {cat_nombre.upper()} ***".center(ANCHO_TICKET),
            "=" * ANCHO_TICKET,
            f"Ticket N°: {venta.id}".ljust(24) + f"Caja: {venta.numero_caja}".rjust(24),
            f"Fecha: {fecha_hora_str}".ljust(ANCHO_TICKET),
            f"Garzon: {garzon_id} - {venta.garzon.nombre} {venta.garzon.apellido}".ljust(ANCHO_TICKET),
            "-" * ANCHO_TICKET,
            "CANT".ljust(6) + "PRODUCTO".ljust(42),
            "-" * ANCHO_TICKET,
        ]

        for item in items:
            cant_str = f"{item.cantidad}x".ljust(6)
            prod_str = item.producto.nombre[:42].ljust(42)
            lineas.append(f"{cant_str}{prod_str}")

        lineas.append("=" * ANCHO_TICKET)
        comandas[cat_nombre] = "\n".join(lineas)

    return comandas


def imprimir_comanda(venta: VentaDTO, cortar: bool = True, printer: Usb | None = None) -> bool:
    """Imprime cada comanda por categoría en la impresora térmica y la corta."""
    owned_printer = False
    if printer is None:
        printer = obtener_impresora()
        owned_printer = True

    try:
        comandas = formatear_comanda(venta)
        for texto in comandas.values():
            printer.text(texto + "\n")
            if cortar:
                printer.cut()
        return True
    finally:
        if owned_printer and printer:
            printer.close()


def imprimir_ticket_venta(venta: VentaDTO, cortar: bool = True) -> bool:
    """Envía la venta a imprimir en la impresora térmica."""
    printer = obtener_impresora()
    try:
        printer.text(formatear_ticket_venta(venta) + "\n")
        if cortar:
            printer.cut()
        printer.text(formatear_ticket_garzon(venta) + "\n")
        if cortar:
            printer.cut()
        imprimir_comanda(venta, cortar=cortar, printer=printer)

        return True
    finally:
        printer.close()


def formatear_reporte_ventas_categoria(reporte: ReporteVentaCategoriaDTO) -> str:
    """Formatea los datos del reporte de ventas por categoría/producto en un ticket de 48 columnas."""
    fecha_ini_str = formatear_fecha_local(reporte.fecha_inicio)
    fecha_fin_str = formatear_fecha_local(reporte.fecha_fin)
    caja_str = f"Caja: {reporte.numero_caja}" if reporte.numero_caja is not None else "Caja: Todas"

    lineas = [
        "=" * ANCHO_TICKET,
        "REPORTE VENTAS POR CATEGORIA".center(ANCHO_TICKET),
        "=" * ANCHO_TICKET,
        f"{caja_str}".ljust(ANCHO_TICKET),
        f"Desde: {fecha_ini_str}".ljust(ANCHO_TICKET),
        f"Hasta: {fecha_fin_str}".ljust(ANCHO_TICKET),
    ]

    if reporte.categoria_nombre:
        lineas.append(f"Categoria: {reporte.categoria_nombre}".ljust(ANCHO_TICKET))

    lineas.extend([
        "-" * ANCHO_TICKET,
        "CANT PRODUCTO".ljust(35) + "SUBTOTAL".rjust(13),
        "-" * ANCHO_TICKET,
    ])

    for item in reporte.items:
        cant_prod = f"{item.cantidad}x  {item.producto_nombre}"[:34].ljust(35)
        subtotal = f"${item.subtotal:,}".replace(",", ".").rjust(13)
        lineas.append(f"{cant_prod}{subtotal}")

    lineas.append("-" * ANCHO_TICKET)
    total_val = f"${reporte.total_general:,}".replace(",", ".")
    lineas.append("TOTAL:".ljust(35) + total_val.rjust(13))
    lineas.append("=" * ANCHO_TICKET)

    return "\n".join(lineas)


def imprimir_reporte_ventas_categoria(
    reporte: ReporteVentaCategoriaDTO, cortar: bool = True, printer: Usb | None = None
) -> bool:
    """Envía el reporte de ventas por categoría a la impresora térmica."""
    owned_printer = False
    if printer is None:
        printer = obtener_impresora()
        owned_printer = True

    try:
        texto = formatear_reporte_ventas_categoria(reporte)
        printer.text(texto + "\n")
        if cortar:
            printer.cut()
        return True
    finally:
        if owned_printer and printer:
            printer.close()


def formatear_reporte_ventas_garzon(reporte: ReporteVentaGarzonDTO) -> str:
    """Formatea los datos del reporte de ventas por garzón en un ticket de 48 columnas."""
    fecha_ini_str = formatear_fecha_local(reporte.fecha_inicio)
    fecha_fin_str = formatear_fecha_local(reporte.fecha_fin)
    caja_str = f"Caja: {reporte.numero_caja}" if reporte.numero_caja is not None else "Caja: Todas"

    lineas = [
        "=" * ANCHO_TICKET,
        "REPORTE VENTAS GARZON".center(ANCHO_TICKET),
        "=" * ANCHO_TICKET,
        f"{caja_str}".ljust(ANCHO_TICKET),
        f"Desde: {fecha_ini_str}".ljust(ANCHO_TICKET),
        f"Hasta: {fecha_fin_str}".ljust(ANCHO_TICKET),
        "-" * ANCHO_TICKET,
        "GARZON".ljust(25) + "CANT PROD".rjust(10) + "TOTAL".rjust(13),
        "-" * ANCHO_TICKET,
    ]

    for item in reporte.items:
        garzon_str = item.garzon_nombre[:24].ljust(25)
        cant_str = str(item.cantidad_productos).rjust(10)
        total_str = f"${item.total_precio_cliente:,}".replace(",", ".").rjust(13)
        lineas.append(f"{garzon_str}{cant_str}{total_str}")

    lineas.append("-" * ANCHO_TICKET)
    lineas.append("TOTAL PRODUCTOS:".ljust(35) + str(reporte.total_productos).rjust(13))
    total_val = f"${reporte.total_general:,}".replace(",", ".")
    lineas.append("TOTAL CLIENTE:".ljust(35) + total_val.rjust(13))
    lineas.append("=" * ANCHO_TICKET)

    return "\n".join(lineas)


def imprimir_reporte_ventas_garzon(
    reporte: ReporteVentaGarzonDTO, cortar: bool = True, printer: Usb | None = None
) -> bool:
    """Envía el reporte de ventas por garzón a la impresora térmica."""
    owned_printer = False
    if printer is None:
        printer = obtener_impresora()
        owned_printer = True

    try:
        texto = formatear_reporte_ventas_garzon(reporte)
        printer.text(texto + "\n")
        if cortar:
            printer.cut()
        return True
    finally:
        if owned_printer and printer:
            printer.close()




