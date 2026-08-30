import flet as ft
import app.services.garzon_se as garzon_se
import app.services.venta_se as venta_se


def calcular_comision_venta(v) -> int:
    """Calcula la comisión exacta de una venta:
    (precio_cliente - precio_garzon) * cantidad + propina
    """
    comision_items = sum(
        (linea.precio_cliente - linea.precio_garzon) * linea.cantidad
        for linea in getattr(v, "lineas_venta", [])
    )
    return comision_items + getattr(v, "propina", 0)


class ReportesView(ft.Container):
    """Vista dedicada a la Liquidación de Comisiones y Detalle de Ventas por Garzón."""

    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page
        self.init_ui()

    def load_data(self):
        self.refresh_garzones_dropdown()
        self.refresh_comisiones()
        self.refresh_ventas_garzon()

    def refresh_garzones_dropdown(self):
        garzones = garzon_se.listar_garzones(solo_activos=False)
        options = [ft.dropdown.Option(key="todos", text="Todos los Garzones")]
        for g in garzones:
            options.append(ft.dropdown.Option(key=str(g.id), text=f"{g.nombre} {g.apellido}"))
        self.dd_garzon_filter.options = options
        if not self.dd_garzon_filter.value:
            self.dd_garzon_filter.value = "todos"

    def refresh_comisiones(self):
        garzones = garzon_se.listar_garzones(solo_activos=False)
        ventas_todas = venta_se.listar_ventas()
        rows = []
        tot_ventas = 0
        tot_pendientes = 0
        tot_pagadas = 0

        for g in garzones:
            ventas_garzon = [
                v for v in ventas_todas if (v.garzon and v.garzon.id == g.id) and not v.anulada
            ]
            ventas_count = len(ventas_garzon)
            total_ventas_cliente = sum(v.total_cliente for v in ventas_garzon)

            comisiones_totales = sum(calcular_comision_venta(v) for v in ventas_garzon)
            comisiones_pendientes = sum(
                calcular_comision_venta(v) for v in ventas_garzon if not v.comision_pagada
            )
            comisiones_pagadas = sum(
                calcular_comision_venta(v) for v in ventas_garzon if v.comision_pagada
            )

            tot_ventas += total_ventas_cliente
            tot_pendientes += comisiones_pendientes
            tot_pagadas += comisiones_pagadas

            btn_pagar = ft.ElevatedButton(
                "Pagar Comisión",
                icon=ft.Icons.PAYMENT,
                style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.GREEN_600),
                disabled=comisiones_pendientes == 0,
                on_click=lambda e, gid=g.id: self.pay_commission(gid),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"{g.nombre} {g.apellido}", weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(str(ventas_count))),
                        ft.DataCell(ft.Text(f"${total_ventas_cliente:,}".replace(",", "."))),
                        ft.DataCell(
                            ft.Text(f"${comisiones_totales:,}".replace(",", "."), weight=ft.FontWeight.BOLD)
                        ),
                        ft.DataCell(
                            ft.Text(
                                f"${comisiones_pendientes:,}".replace(",", "."),
                                color=ft.Colors.RED_400 if comisiones_pendientes > 0 else ft.Colors.GREY_400,
                                weight=ft.FontWeight.BOLD,
                            )
                        ),
                        ft.DataCell(
                            ft.Text(f"${comisiones_pagadas:,}".replace(",", "."), color=ft.Colors.GREEN_400)
                        ),
                        ft.DataCell(btn_pagar),
                    ]
                )
            )

        self.table_comisiones.rows = rows
        self.card_tot_ventas.value = f"${tot_ventas:,}".replace(",", ".")
        self.card_tot_pendientes.value = f"${tot_pendientes:,}".replace(",", ".")
        self.card_tot_pagadas.value = f"${tot_pagadas:,}".replace(",", ".")
        self.app_page.update()

    def refresh_ventas_garzon(self, e=None):
        garzon_val = self.dd_garzon_filter.value
        garzon_id = int(garzon_val) if (garzon_val and garzon_val != "todos") else None

        comision_val = self.dd_comision_filter.value
        comision_pagada_opt = None
        if comision_val == "pendientes":
            comision_pagada_opt = False
        elif comision_val == "pagadas":
            comision_pagada_opt = True

        search_str = self.tf_search_venta.value.strip() if self.tf_search_venta.value else None

        ventas = venta_se.listar_ventas(
            garzon_id=garzon_id,
            comision_pagada=comision_pagada_opt,
            solo_activas=False,
        )

        if search_str and search_str.isdigit():
            v_id = int(search_str)
            ventas = [v for v in ventas if v.id == v_id]

        rows = []
        sum_total_ventas = 0
        sum_comisiones_pendientes = 0
        sum_comisiones_pagadas = 0

        for v in ventas:
            comision = calcular_comision_venta(v)
            if not v.anulada:
                sum_total_ventas += v.total_cliente
                if v.comision_pagada:
                    sum_comisiones_pagadas += comision
                else:
                    sum_comisiones_pendientes += comision

            fecha_str = v.created_at.strftime("%d/%m/%Y %H:%M") if hasattr(v, "created_at") and v.created_at else "-"
            garzon_nombre = f"{v.garzon.nombre} {v.garzon.apellido}" if v.garzon else "N/A"
            cajero_nombre = f"{v.cajero.nombre} {v.cajero.apellido}" if v.cajero else "N/A"

            # Badge Estado Comisión
            if v.anulada:
                badge_comision = ft.Container(
                    padding=ft.Padding(8, 4, 8, 4),
                    bgcolor=ft.Colors.GREY_800,
                    border_radius=4,
                    content=ft.Text("N/A (Anulada)", size=11, color=ft.Colors.GREY_400),
                )
            elif v.comision_pagada:
                badge_comision = ft.Container(
                    padding=ft.Padding(8, 4, 8, 4),
                    bgcolor=ft.Colors.GREEN_900,
                    border_radius=4,
                    content=ft.Text("COBRADA / PAGADA", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_300),
                )
            else:
                badge_comision = ft.Container(
                    padding=ft.Padding(8, 4, 8, 4),
                    bgcolor=ft.Colors.RED_900,
                    border_radius=4,
                    content=ft.Text("PENDIENTE", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_300),
                )

            # Badge Estado Venta
            badge_venta = ft.Container(
                padding=ft.Padding(8, 4, 8, 4),
                bgcolor=ft.Colors.RED_900 if v.anulada else ft.Colors.BLUE_900,
                border_radius=4,
                content=ft.Text("ANULADA" if v.anulada else "ACTIVA", size=11, weight=ft.FontWeight.BOLD),
            )

            btn_detalle = ft.IconButton(
                ft.Icons.RECEIPT_LONG,
                icon_color=ft.Colors.BLUE_400,
                tooltip="Ver Ticket Garzón / Detalle",
                on_click=lambda e, venta_obj=v: self.mostrar_modal_detalle(venta_obj),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"#{v.id}", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(fecha_str, size=12)),
                        ft.DataCell(ft.Text(garzon_nombre, weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(cajero_nombre, size=12)),
                        ft.DataCell(ft.Text(f"${v.total_cliente:,}".replace(",", "."))),
                        ft.DataCell(ft.Text(f"${comision:,}".replace(",", "."), weight=ft.FontWeight.BOLD)),
                        ft.DataCell(badge_comision),
                        ft.DataCell(badge_venta),
                        ft.DataCell(btn_detalle),
                    ]
                )
            )

        self.table_ventas_garzon.rows = rows
        self.lbl_det_tot_ventas.value = f"${sum_total_ventas:,}".replace(",", ".")
        self.lbl_det_comision_pendiente.value = f"${sum_comisiones_pendientes:,}".replace(",", ".")
        self.lbl_det_comision_pagada.value = f"${sum_comisiones_pagadas:,}".replace(",", ".")
        self.app_page.update()

    def mostrar_modal_detalle(self, venta):
        metodo_nombre = venta.metodo_pago.nombre if venta.metodo_pago else "Efectivo"
        cajero_str = f"{venta.cajero.nombre} {venta.cajero.apellido}" if venta.cajero else f"ID #{venta.cajero_id}"
        garzon_str = f"{venta.garzon.nombre} {venta.garzon.apellido}" if venta.garzon else f"ID #{venta.garzon_id}"
        fecha_str = venta.created_at.strftime("%d/%m/%Y %H:%M") if getattr(venta, "created_at", None) else "-"
        comision_total = calcular_comision_venta(venta)

        rows = []
        for item in getattr(venta, "lineas_venta", []):
            subtotal_comision_item = (item.precio_cliente - item.precio_garzon) * item.cantidad
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(item.producto.nombre, weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(str(item.cantidad))),
                        ft.DataCell(ft.Text(f"${item.precio_cliente:,}".replace(",", "."))),
                        ft.DataCell(ft.Text(f"${item.subtotal_cliente:,}".replace(",", "."))),
                        ft.DataCell(ft.Text(f"${subtotal_comision_item:,}".replace(",", "."), color=ft.Colors.AMBER_400)),
                    ]
                )
            )

        table_detalle = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Producto")),
                ft.DataColumn(ft.Text("Cant.")),
                ft.DataColumn(ft.Text("P. Cliente")),
                ft.DataColumn(ft.Text("Subtotal")),
                ft.DataColumn(ft.Text("Comisión")),
            ],
            rows=rows,
        )

        subtotal_prods = venta.total_cliente - venta.propina

        if venta.anulada:
            badge_comision_txt = "N/A (Venta Anulada)"
            badge_color = ft.Colors.GREY_400
        elif venta.comision_pagada:
            badge_comision_txt = "COBRADA / PAGADA"
            badge_color = ft.Colors.GREEN_400
        else:
            badge_comision_txt = "PENDIENTE DE COBRO"
            badge_color = ft.Colors.RED_400

        self.dlg_detalle.content = ft.Container(
            width=580,
            height=390,
            padding=10,
            content=ft.Column(
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(f"Ticket Garzón N° {venta.id}", weight=ft.FontWeight.BOLD, size=15),
                            ft.Text(f"Caja N° {venta.numero_caja}", color=ft.Colors.ORANGE_300, weight=ft.FontWeight.BOLD),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(f"Fecha: {fecha_str}  |  Método: {metodo_nombre}", size=12, color=ft.Colors.GREY_300),
                    ft.Text(f"Garzón: {garzon_str}  |  Cajero: {cajero_str}", size=12, color=ft.Colors.BLUE_300),
                    ft.Divider(height=10),
                    ft.Container(
                        height=180,
                        content=ft.ListView(controls=[table_detalle]),
                    ),
                    ft.Divider(height=10),
                    ft.Row(
                        controls=[
                            ft.Text("Subtotal Productos:"),
                            ft.Text(f"${subtotal_prods:,}".replace(",", ".")),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Propina:"),
                            ft.Text(f"${venta.propina:,}".replace(",", ".")),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("TOTAL CLIENTE:", weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"${venta.total_cliente:,}".replace(",", "."),
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.GREEN_400,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(
                        padding=8,
                        border_radius=6,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        content=ft.Row(
                            controls=[
                                ft.Text("COMISIÓN GARZÓN TOTAL:", weight=ft.FontWeight.BOLD, size=13),
                                ft.Text(
                                    f"${comision_total:,}".replace(",", "."),
                                    size=15,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.AMBER_400,
                                ),
                                ft.Text(badge_comision_txt, weight=ft.FontWeight.BOLD, color=badge_color, size=12),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    ),
                ],
                spacing=6,
            ),
        )

        self.dlg_detalle.open = True
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def pay_commission(self, garzon_id):
        try:
            monto = venta_se.pagar_comision_garzon(garzon_id)
            self.show_snack(f"Se realizó el pago de comisión por ${monto:,}".replace(",", "."))
            self.refresh_comisiones()
            self.refresh_ventas_garzon()
        except Exception as ex:
            self.show_snack(f"Error al pagar comisión: {str(ex)}", is_error=True)

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    def init_ui(self):
        # Modal Diálogo de Detalle Ticket Garzón
        self.dlg_detalle = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.DEEP_ORANGE_400),
                    ft.Text(
                        "Ticket Garzón / Detalle de Venta",
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Container(expand=True),
                    ft.IconButton(
                        ft.Icons.CLOSE,
                        on_click=lambda e: (setattr(self.dlg_detalle, "open", False), self.app_page.update()),
                    ),
                ]
            ),
            actions=[
                ft.TextButton(
                    "Cerrar",
                    on_click=lambda e: (setattr(self.dlg_detalle, "open", False), self.app_page.update()),
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        if hasattr(self.app_page, "overlay"):
            self.app_page.overlay.append(self.dlg_detalle)

        # Pestaña 1: Resumen y Liquidación de Comisiones acumuladas
        self.card_tot_ventas = ft.Text("$0", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
        self.card_tot_pendientes = ft.Text("$0", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_400)
        self.card_tot_pagadas = ft.Text("$0", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)

        summary_row = ft.Row(
            controls=[
                ft.Card(
                    content=ft.Container(
                        padding=16,
                        width=250,
                        content=ft.Column(
                            controls=[
                                ft.Text("Ventas Totales Garzones", size=13, color=ft.Colors.GREY_400),
                                self.card_tot_ventas,
                            ]
                        ),
                    )
                ),
                ft.Card(
                    content=ft.Container(
                        padding=16,
                        width=250,
                        content=ft.Column(
                            controls=[
                                ft.Text("Comisiones Pendientes", size=13, color=ft.Colors.GREY_400),
                                self.card_tot_pendientes,
                            ]
                        ),
                    )
                ),
                ft.Card(
                    content=ft.Container(
                        padding=16,
                        width=250,
                        content=ft.Column(
                            controls=[
                                ft.Text("Comisiones Pagadas", size=13, color=ft.Colors.GREY_400),
                                self.card_tot_pagadas,
                            ]
                        ),
                    )
                ),
            ],
            spacing=16,
        )

        self.table_comisiones = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Garzón")),
                ft.DataColumn(ft.Text("N° Ventas")),
                ft.DataColumn(ft.Text("Total Vendido")),
                ft.DataColumn(ft.Text("Comisión Total")),
                ft.DataColumn(ft.Text("Pendiente")),
                ft.DataColumn(ft.Text("Pagada")),
                ft.DataColumn(ft.Text("Liquidación")),
            ],
            column_spacing=16,
            horizontal_margin=10,
            expand=True,
        )

        self.tab_comisiones_content = ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    summary_row,
                    ft.Divider(height=20),
                    ft.Text("Resumen por Garzón", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(
                        expand=True,
                        content=ft.ListView(
                            controls=[
                                ft.Row(
                                    scroll=ft.ScrollMode.AUTO,
                                    controls=[self.table_comisiones],
                                )
                            ]
                        ),
                    ),
                ]
            ),
        )

        # Pestaña 2: Ventas por Garzón y Estado de Cobro de Comisión
        self.dd_garzon_filter = ft.Dropdown(
            label="Seleccionar Garzón",
            width=240,
            value="todos",
            options=[ft.dropdown.Option(key="todos", text="Todos los Garzones")],
            on_select=self.refresh_ventas_garzon,
        )

        self.dd_comision_filter = ft.Dropdown(
            label="Estado de Comisión",
            width=220,
            value="todas",
            options=[
                ft.dropdown.Option(key="todas", text="Todas las Ventas"),
                ft.dropdown.Option(key="pendientes", text="Pendientes de Cobro"),
                ft.dropdown.Option(key="pagadas", text="Comisión Cobrada / Pagada"),
            ],
            on_select=self.refresh_ventas_garzon,
        )

        self.tf_search_venta = ft.TextField(
            label="Buscar por N° Venta",
            hint_text="Ej: 15",
            width=180,
            on_change=self.refresh_ventas_garzon,
        )

        self.lbl_det_tot_ventas = ft.Text("$0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
        self.lbl_det_comision_pendiente = ft.Text("$0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_400)
        self.lbl_det_comision_pagada = ft.Text("$0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)

        det_summary_row = ft.Row(
            controls=[
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        width=220,
                        content=ft.Column(
                            controls=[
                                ft.Text("Ventas Filtradas", size=12, color=ft.Colors.GREY_400),
                                self.lbl_det_tot_ventas,
                            ]
                        ),
                    )
                ),
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        width=220,
                        content=ft.Column(
                            controls=[
                                ft.Text("Comisiones Pendientes", size=12, color=ft.Colors.GREY_400),
                                self.lbl_det_comision_pendiente,
                            ]
                        ),
                    )
                ),
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        width=220,
                        content=ft.Column(
                            controls=[
                                ft.Text("Comisiones Cobradas", size=12, color=ft.Colors.GREY_400),
                                self.lbl_det_comision_pagada,
                            ]
                        ),
                    )
                ),
            ],
            spacing=12,
        )

        self.table_ventas_garzon = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("N° Venta", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Fecha / Hora", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Garzón", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Cajero", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Total Cliente", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Comisión Garzón", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Estado Comisión", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Estado Venta", size=12, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Acciones", size=12, weight=ft.FontWeight.BOLD)),
            ],
            column_spacing=14,
            horizontal_margin=10,
            expand=True,
        )

        filter_bar = ft.Card(
            content=ft.Container(
                padding=12,
                content=ft.Row(
                    controls=[
                        self.dd_garzon_filter,
                        self.dd_comision_filter,
                        self.tf_search_venta,
                        ft.IconButton(
                            ft.Icons.REFRESH,
                            tooltip="Actualizar Lista",
                            icon_color=ft.Colors.BLUE_400,
                            on_click=self.refresh_ventas_garzon,
                        ),
                    ],
                    spacing=12,
                ),
            )
        )

        self.tab_ventas_garzon_content = ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    filter_bar,
                    det_summary_row,
                    ft.Divider(height=10),
                    ft.Text("Listado de Ventas por Garzón", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(
                        expand=True,
                        content=ft.ListView(
                            controls=[
                                ft.Row(
                                    scroll=ft.ScrollMode.AUTO,
                                    controls=[self.table_ventas_garzon],
                                )
                            ]
                        ),
                    ),
                ],
                spacing=10,
            ),
        )

        self.subview_container = ft.Container(
            expand=True,
            content=self.tab_comisiones_content,
        )

        self.segmented_button = ft.SegmentedButton(
            selected=["comisiones"],
            segments=[
                ft.Segment(
                    value="comisiones",
                    label=ft.Text("Liquidación de Comisiones"),
                    icon=ft.Icon(ft.Icons.MONETIZATION_ON),
                ),
                ft.Segment(
                    value="ventas_garzon",
                    label=ft.Text("Ventas por Garzón"),
                    icon=ft.Icon(ft.Icons.RECEIPT_LONG),
                ),
            ],
            on_change=self.on_subtab_changed,
        )

        self.content = ft.Column(
            expand=True,
            controls=[
                ft.Container(
                    padding=10,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border_radius=8,
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.MONETIZATION_ON, color=ft.Colors.GREEN_400, size=28),
                            ft.Text("Comisiones y Ventas de Garzones", size=20, weight=ft.FontWeight.BOLD),
                            ft.Container(expand=True),
                            self.segmented_button,
                        ]
                    ),
                ),
                self.subview_container,
            ],
        )

    def on_subtab_changed(self, e):
        sel = e.control.selected
        val = sel[0] if isinstance(sel, list) else list(sel)[0]
        if val == "comisiones":
            self.subview_container.content = self.tab_comisiones_content
            self.refresh_comisiones()
        else:
            self.subview_container.content = self.tab_ventas_garzon_content
            self.refresh_ventas_garzon()
        self.app_page.update()
