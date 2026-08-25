from escpos.printer import Usb
from app.dto.ventaDTO import VentaDTO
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
    fecha_hora_str = (
        venta.created_at.strftime("%d/%m/%Y %H:%M")
        if hasattr(venta.created_at, "strftime")
        else str(venta.created_at or "")
    )
    lineas = [
        "=" * ANCHO_TICKET,
        NAME.center(ANCHO_TICKET),
        "=" * ANCHO_TICKET,
        f"Ticket N°: {venta.id}".ljust(24) + f"Caja: {venta.numero_caja}".rjust(24),
        f"Fecha: {fecha_hora_str}".ljust(ANCHO_TICKET),
        f"Cajero: {venta.cajero_id} - {venta.cajero.nombre} {venta.cajero.apellido}".ljust(24) + f"Garzon: ID: {venta.garzon_id} {venta.garzon.nombre} {venta.garzon.apellido}".rjust(24),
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
        lineas.append("Propina:".ljust(37) + propina_val.rjust(11))
        lineas.append("-" * ANCHO_TICKET)

    total_val = f"${venta.total_cliente:,}".replace(",", ".")
    lineas.append("TOTAL:".ljust(37) + total_val.rjust(11))
    lineas.append("=" * ANCHO_TICKET)
    lineas.append("Gracias por su preferencia".center(ANCHO_TICKET))

    return "\n".join(lineas)


def formatear_ticket_garzon(venta: VentaDTO) -> str:
    """Formatea el ticket resumen para el garzón (48 columnas)."""
    fecha_hora_str = (
        venta.created_at.strftime("%d/%m/%Y %H:%M")
        if hasattr(venta.created_at, "strftime")
        else str(venta.created_at or "")
    )
    cajero_id = getattr(venta, "cajero_id", getattr(venta.cajero, "id", ""))
    garzon_id = getattr(venta, "garzon_id", getattr(venta.garzon, "id", ""))

    lineas = [
        "=" * ANCHO_TICKET,
        "TICKET GARZÓN".center(ANCHO_TICKET),
        "=" * ANCHO_TICKET,
        f"Ticket N°: {venta.id}".ljust(24) + f"Caja: {venta.numero_caja}".rjust(24),
        f"Fecha: {fecha_hora_str}".ljust(ANCHO_TICKET),
        f"Garzón: ID: {garzon_id} - {venta.garzon.nombre} {venta.garzon.apellido}".ljust(ANCHO_TICKET),
        f"Cajero: ID: {cajero_id} - {venta.cajero.nombre} {venta.cajero.apellido}".ljust(ANCHO_TICKET),
        "-" * ANCHO_TICKET,
        "CANT PRODUCTO".ljust(22) + "P.GARZ".rjust(8) + "COMIS".rjust(8) + "SUBTOTAL".rjust(10),
        "-" * ANCHO_TICKET,
    ]

    total_comision = 0
    for item in venta.lineas_venta:
        comision_item = (item.precio_cliente - item.precio_garzon) * item.cantidad
        total_comision += comision_item

        cant_prod = f"{item.cantidad}x  {item.producto.nombre}"[:21].ljust(22)
        p_garzon = f"${item.precio_garzon:,}".replace(",", ".").rjust(8)
        comis_str = f"${comision_item:,}".replace(",", ".").rjust(8)
        subtotal_str = f"${item.subtotal_garzon:,}".replace(",", ".").rjust(10)
        lineas.append(f"{cant_prod}{p_garzon}{comis_str}{subtotal_str}")

    lineas.append("-" * ANCHO_TICKET)

    subtotal_garzon_val = f"${venta.total_garzon:,}".replace(",", ".")
    comision_val = f"${total_comision:,}".replace(",", ".")
    propina_val = f"${venta.propina:,}".replace(",", ".")
    total_garzon_final = f"${venta.total_garzon + venta.propina:,}".replace(",", ".")

    lineas.append("Subtotal Garzón:".ljust(37) + subtotal_garzon_val.rjust(11))
    lineas.append("Comisión Garzón:".ljust(37) + comision_val.rjust(11))
    lineas.append("Propina:".ljust(37) + propina_val.rjust(11))
    lineas.append("-" * ANCHO_TICKET)
    lineas.append("TOTAL GARZÓN:".ljust(37) + total_garzon_final.rjust(11))
    lineas.append("=" * ANCHO_TICKET)

    return "\n".join(lineas)


def formatear_comanda(venta: VentaDTO) -> dict[str, str]:
    """Formatea comandas separadas por categoría de producto en tickets de 48 columnas.
    Retorna un diccionario {nombre_categoria: texto_comanda}.
    """
    fecha_hora_str = (
        venta.created_at.strftime("%d/%m/%Y %H:%M")
        if hasattr(venta.created_at, "strftime")
        else str(venta.created_at or "")
    )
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
            f"Garzón: ID: {garzon_id} - {venta.garzon.nombre} {venta.garzon.apellido}".ljust(ANCHO_TICKET),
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



