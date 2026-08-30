import flet as ft
from app.dto.ventaDTO import VentaDTO
import app.services.impresora_se as impresora_se
import app.services.venta_se as venta_se
from app.utils.date_utils import formatear_fecha_local


class HistorialVentaView(ft.Container):
    """Vista de Historial de Ventas con paginación, anulación de ventas
    y reimpresión rápida de las últimas 3 comandas.
    """

    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page

        # Estado de paginación y selección
        self.current_page = 1
        self.total_pages = 1
        self.total_count = 0
        self.venta_para_anular = None

        self.init_ui()

    def load_data(self):
        self.cargar_ultimas_3_comandas()
        self.cargar_ventas_paginadas()

    def cargar_ultimas_3_comandas(self):
        """Carga y muestra las últimas 3 comandas/ventas con botón de reimpresión rápida."""
        ventas_3, _, _ = venta_se.listar_ventas_paginadas(
            page=1, page_size=3, solo_activas=True
        )

        cards = []
        for v in ventas_3:
            metodo_nombre = v.metodo_pago.nombre if v.metodo_pago else "Efectivo"
            garzon_nombre = (
                f"{v.garzon.nombre} {v.garzon.apellido}"
                if v.garzon
                else f"ID #{v.garzon_id}"
            )
            fecha_str = formatear_fecha_local(v.created_at, "%d/%m/%Y %H:%M")

            cards.append(
                ft.Card(
                    content=ft.Container(
                        padding=6,
                        width=230,
                        border_radius=6,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Row(
                                            controls=[
                                                ft.Icon(
                                                    ft.Icons.RECEIPT_LONG,
                                                    color=ft.Colors.DEEP_ORANGE_400,
                                                    size=18,
                                                ),
                                                ft.Text(
                                                    f"Comanda #{v.id}",
                                                    weight=ft.FontWeight.BOLD,
                                                    size=12,
                                                ),
                                            ],
                                            spacing=4,
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.RECEIPT_LONG,
                                            icon_color=ft.Colors.BLUE_400,
                                            icon_size=18,
                                            tooltip="Ver Detalle",
                                            on_click=lambda e, venta_obj=v: self.mostrar_modal_detalle(
                                                venta_obj
                                            ),
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Text(
                                    f"Garzón: {garzon_nombre}",
                                    size=11,
                                    color=ft.Colors.GREY_300,
                                ),
                                ft.Text(
                                    f"Fecha: {fecha_str}",
                                    size=10,
                                    color=ft.Colors.GREY_400,
                                ),
                                ft.Row(
                                    controls=[
                                        ft.Text(
                                            f"${v.total_cliente:,}".replace(
                                                ",", "."
                                            ),
                                            size=14,
                                            weight=ft.FontWeight.BOLD,
                                            color=ft.Colors.GREEN_400,
                                        ),
                                        ft.Text(
                                            metodo_nombre,
                                            size=10,
                                            color=ft.Colors.GREY_400,
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.ElevatedButton(
                                    "Reimprimir Comanda",
                                    icon=ft.Icons.PRINT,
                                    height=28,
                                    style=ft.ButtonStyle(
                                        color=ft.Colors.WHITE,
                                        bgcolor=ft.Colors.BLUE_700,
                                    ),
                                    on_click=lambda e, venta_obj=v: self.reimprimir_ticket(
                                        venta_obj
                                    ),
                                ),
                            ],
                            spacing=4,
                        ),
                    )
                )
            )

        if not cards:
            cards.append(
                ft.Text(
                    "No hay comandas recientes registradas.",
                    color=ft.Colors.GREY_400,
                )
            )

        self.cards_ultimas_comandas.controls = cards
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def cargar_ventas_paginadas(self):
        query_str = self.tf_search.value.strip() or None
        solo_act = True if self.dd_estado.value == "activas" else False

        page_size = int(self.dd_page_size.value or 10)

        ventas, total_count, total_pages = venta_se.listar_ventas_paginadas(
            page=self.current_page,
            page_size=page_size,
            solo_activas=solo_act,
            query_search=query_str,
        )

        if self.dd_estado.value == "anuladas":
            ventas = [v for v in ventas if v.anulada]

        self.total_count = total_count
        self.total_pages = total_pages

        rows = []
        for v in ventas:
            metodo_nombre = (
                v.metodo_pago.nombre if v.metodo_pago else "Efectivo"
            )
            cajero_str = (
                f"{v.cajero.nombre} {v.cajero.apellido}"
                if v.cajero
                else f"ID #{v.cajero_id}"
            )
            garzon_str = (
                f"{v.garzon.nombre} {v.garzon.apellido}"
                if v.garzon
                else f"ID #{v.garzon_id}"
            )
            fecha_str = formatear_fecha_local(v.created_at, "%d/%m/%Y %H:%M")

            btn_detalle = ft.IconButton(
                ft.Icons.RECEIPT_LONG,
                icon_color=ft.Colors.BLUE_400,
                tooltip="Ver Detalle",
                on_click=lambda e, venta_obj=v: self.mostrar_modal_detalle(
                    venta_obj
                ),
            )

            btn_print = ft.IconButton(
                ft.Icons.PRINT,
                icon_color=ft.Colors.GREEN_400,
                tooltip="Reimprimir Ticket",
                on_click=lambda e, venta_obj=v: self.reimprimir_ticket(
                    venta_obj
                ),
            )

            btn_anular = ft.IconButton(
                ft.Icons.CANCEL,
                icon_color=ft.Colors.RED_400 if not v.anulada else ft.Colors.GREY_600,
                tooltip="Anular Venta" if not v.anulada else "Venta Anulada",
                disabled=v.anulada,
                on_click=lambda e, venta_obj=v: self.confirmar_anulacion(
                    venta_obj
                ),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(
                            ft.Text(f"#{v.id}", weight=ft.FontWeight.BOLD)
                        ),
                        ft.DataCell(
                            ft.Text(fecha_str, size=12, color=ft.Colors.GREY_300)
                        ),
                        ft.DataCell(ft.Text(cajero_str, size=12)),
                        ft.DataCell(ft.Text(garzon_str, size=12)),
                        ft.DataCell(ft.Text(metodo_nombre, size=12)),
                        ft.DataCell(
                            ft.Text(
                                f"${v.total_cliente:,}".replace(",", "."),
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.GREEN_400
                                if not v.anulada
                                else ft.Colors.GREY_500,
                            )
                        ),
                        ft.DataCell(
                            ft.Container(
                                padding=ft.Padding(8, 4, 8, 4),
                                bgcolor=ft.Colors.GREEN_900
                                if not v.anulada
                                else ft.Colors.RED_900,
                                border_radius=4,
                                content=ft.Text(
                                    "ACTIVADA" if not v.anulada else "ANULADA",
                                    size=11,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            )
                        ),
                        ft.DataCell(
                            ft.Row(
                                controls=[btn_detalle, btn_print, btn_anular],
                                spacing=2,
                            )
                        ),
                    ]
                )
            )

        self.table_ventas.rows = rows
        self.actualizar_controles_paginacion()
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def actualizar_controles_paginacion(self):
        self.btn_prev.disabled = self.current_page <= 1
        self.btn_next.disabled = self.current_page >= self.total_pages
        self.lbl_paginacion.value = f"Página {self.current_page} de {self.total_pages} (Total: {self.total_count} ventas)"

    def prev_page(self, e):
        if self.current_page > 1:
            self.current_page -= 1
            self.cargar_ventas_paginadas()

    def next_page(self, e):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.cargar_ventas_paginadas()

    def on_search(self, e):
        self.current_page = 1
        self.cargar_ventas_paginadas()

    def on_filter_changed(self, e):
        self.current_page = 1
        self.cargar_ventas_paginadas()

    def reimprimir_ticket(self, venta: VentaDTO):
        try:
            impresora_se.imprimir_ticket_venta(venta)
            self.show_snack(
                f"Ticket N° {venta.id} reimpreso exitosamente", is_error=False
            )
        except Exception as ex:
            self.show_snack(
                f"No se pudo reimprimir el ticket N° {venta.id}: {str(ex)}",
                is_error=True,
            )

    def mostrar_modal_detalle(self, venta: VentaDTO):
        metodo_nombre = (
            venta.metodo_pago.nombre if venta.metodo_pago else "Efectivo"
        )
        cajero_str = (
            f"{venta.cajero.nombre} {venta.cajero.apellido}"
            if venta.cajero
            else f"ID #{venta.cajero_id}"
        )
        garzon_str = (
            f"{venta.garzon.nombre} {venta.garzon.apellido}"
            if venta.garzon
            else f"ID #{venta.garzon_id}"
        )

        rows = []
        for item in venta.lineas_venta:
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(item.producto.nombre)),
                        ft.DataCell(ft.Text(str(item.cantidad))),
                        ft.DataCell(
                            ft.Text(
                                f"${item.precio_cliente:,}".replace(",", ".")
                            )
                        ),
                        ft.DataCell(
                            ft.Text(
                                f"${item.subtotal_cliente:,}".replace(",", ".")
                            )
                        ),
                    ]
                )
            )

        table_detalle = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Producto")),
                ft.DataColumn(ft.Text("Cant.")),
                ft.DataColumn(ft.Text("P. Unit")),
                ft.DataColumn(ft.Text("Subtotal")),
            ],
            rows=rows,
        )

        subtotal_prods = venta.total_cliente - venta.propina
        vuelto_val = getattr(venta, "vuelto", 0)
        recibido_val = getattr(venta, "monto_recibido", 0)
        self.dlg_detalle.content = ft.Container(
            width=550,
            height=380,
            padding=10,
            content=ft.Column(
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(f"Ticket N° {venta.id}", weight=ft.FontWeight.BOLD),
                            ft.Text(f"Caja N° {venta.numero_caja}", color=ft.Colors.ORANGE_300),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(f"Cajero: {cajero_str}  |  Garzón: {garzon_str}", size=12, color=ft.Colors.GREY_300),
                    ft.Text(f"Método de Pago: {metodo_nombre}", size=12, color=ft.Colors.BLUE_300),
                    ft.Divider(),
                    ft.Container(
                        height=180,
                        content=ft.ListView(controls=[table_detalle]),
                    ),
                    ft.Divider(),
                    ft.Row(
                        controls=[
                            ft.Text("Subtotal Productos:", size=12),
                            ft.Text(f"${subtotal_prods:,}".replace(",", "."), size=12),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Propina:", size=12),
                            ft.Text(f"${venta.propina:,}".replace(",", "."), size=12),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Total Cliente:", size=14, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"${venta.total_cliente:,}".replace(",", "."),
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.GREEN_400,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(),
                    ft.Row(
                        controls=[
                            ft.Text("Monto Recibido:", size=12),
                            ft.Text(f"${recibido_val:,}".replace(",", "."), size=12),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Vuelto Entregado:", size=12, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"${vuelto_val:,}".replace(",", "."),
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.GREEN_400,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
                spacing=4,
            ),
        )

        self.dlg_detalle.open = True
        self.app_page.update()

    def confirmar_anulacion(self, venta: VentaDTO):
        self.venta_para_anular = venta
        self.lbl_anular_info.value = (
            f"¿Está seguro de que desea ANULAR la Venta Ticket N° {venta.id} "
            f"por un total de ${venta.total_cliente:,}?".replace(",", ".")
        )
        self.dlg_anular_confirm.open = True
        self.app_page.update()

    def ejecutar_anulacion(self, e):
        if not self.venta_para_anular:
            return

        try:
            venta_anulada = venta_se.anular_venta(self.venta_para_anular.id)
            self.show_snack(
                f"Venta Ticket N° {venta_anulada.id} fue ANULADA con éxito",
                is_error=False,
            )
            self.dlg_anular_confirm.open = False
            self.cargar_ultimas_3_comandas()
            self.cargar_ventas_paginadas()
        except Exception as ex:
            self.show_snack(
                f"Error al anular la venta: {str(ex)}", is_error=True
            )

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    def init_ui(self):
        # Header Controls
        self.cards_ultimas_comandas = ft.Row(wrap=True, spacing=10)

        card_top_comandas = ft.Card(
            content=ft.Container(
                padding=12,
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(
                                    ft.Icons.HISTORY_TOGGLE_OFF,
                                    color=ft.Colors.DEEP_ORANGE_400,
                                    size=24,
                                ),
                                ft.Text(
                                    "Últimas 3 Comandas para Reimpresión Rápida",
                                    size=15,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ]
                        ),
                        ft.Divider(height=6),
                        self.cards_ultimas_comandas,
                    ],
                    spacing=8,
                ),
            )
        )

        # Filtros y Paginación UI
        self.tf_search = ft.TextField(
            label="Buscar por Ticket N°...",
            prefix_icon=ft.Icons.SEARCH,
            width=220,
            on_submit=self.on_search,
        )

        self.dd_estado = ft.Dropdown(
            label="Estado",
            options=[
                ft.dropdown.Option("todas", "Todas"),
                ft.dropdown.Option("activas", "Activas"),
                ft.dropdown.Option("anuladas", "Anuladas"),
            ],
            value="todas",
            width=140,
            on_select=self.on_filter_changed,
        )

        self.dd_page_size = ft.Dropdown(
            label="Por Página",
            options=[
                ft.dropdown.Option("10", "10 ventas"),
                ft.dropdown.Option("25", "25 ventas"),
                ft.dropdown.Option("50", "50 ventas"),
            ],
            value="10",
            width=140,
            on_select=self.on_filter_changed,
        )

        btn_buscar = ft.ElevatedButton(
            "Buscar",
            icon=ft.Icons.SEARCH,
            style=ft.ButtonStyle(
                color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_700
            ),
            on_click=self.on_filter_changed,
        )

        # Tabla Principal de Ventas
        self.table_ventas = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("N° Ticket")),
                ft.DataColumn(ft.Text("Fecha / Hora")),
                ft.DataColumn(ft.Text("Cajero")),
                ft.DataColumn(ft.Text("Garzón")),
                ft.DataColumn(ft.Text("Forma Pago")),
                ft.DataColumn(ft.Text("Total Cliente")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            expand=True,
        )

        # Paginación Inferior
        self.lbl_paginacion = ft.Text(
            "Página 1 de 1", size=13, weight=ft.FontWeight.W_500
        )
        self.btn_prev = ft.ElevatedButton(
            "< Anterior",
            icon=ft.Icons.ARROW_BACK_IOS,
            on_click=self.prev_page,
        )
        self.btn_next = ft.ElevatedButton(
            "Siguiente >",
            icon=ft.Icons.ARROW_FORWARD_IOS,
            on_click=self.next_page,
        )

        row_paginacion = ft.Row(
            controls=[
                self.btn_prev,
                self.lbl_paginacion,
                self.btn_next,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        # Modal de Detalle de Venta
        self.dlg_detalle = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.BLUE_400),
                    ft.Text(
                        "Detalle Completo de la Venta", weight=ft.FontWeight.BOLD
                    ),
                    ft.Container(expand=True),
                    ft.IconButton(
                        ft.Icons.CLOSE,
                        on_click=lambda e: (
                            setattr(self.dlg_detalle, "open", False),
                            self.app_page.update(),
                        ),
                    ),
                ]
            ),
            content=ft.Container(width=550, height=400),
            actions=[
                ft.TextButton(
                    "Cerrar",
                    on_click=lambda e: (
                        setattr(self.dlg_detalle, "open", False),
                        self.app_page.update(),
                    ),
                )
            ],
        )

        # Modal de Confirmación de Anulación
        self.lbl_anular_info = ft.Text("", size=14)

        self.dlg_anular_confirm = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.RED_400),
                    ft.Text("Confirmar Anulación de Venta", weight=ft.FontWeight.BOLD),
                ]
            ),
            content=ft.Container(
                width=450,
                height=110,
                content=ft.Column(
                    controls=[
                        self.lbl_anular_info,
                        ft.Text(
                            "Esta acción no se puede deshacer.",
                            size=12,
                            color=ft.Colors.RED_300,
                        ),
                    ],
                    spacing=10,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: (
                        setattr(self.dlg_anular_confirm, "open", False),
                        self.app_page.update(),
                    ),
                ),
                ft.ElevatedButton(
                    "Sí, Anular Venta",
                    icon=ft.Icons.CANCEL,
                    style=ft.ButtonStyle(
                        color=ft.Colors.WHITE, bgcolor=ft.Colors.RED_700
                    ),
                    on_click=self.ejecutar_anulacion,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        # Registrar diálogos en el overlay de la página
        if hasattr(self.app_page, "overlay"):
            self.app_page.overlay.extend(
                [self.dlg_detalle, self.dlg_anular_confirm]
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
                            ft.Icon(
                                ft.Icons.HISTORY,
                                color=ft.Colors.DEEP_ORANGE_400,
                                size=28,
                            ),
                            ft.Text(
                                "Historial de Ventas y Comandas",
                                size=20,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ]
                    ),
                ),
                card_top_comandas,
                ft.Container(
                    padding=10,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                    border_radius=8,
                    content=ft.Row(
                        controls=[
                            self.tf_search,
                            self.dd_estado,
                            self.dd_page_size,
                            btn_buscar,
                        ],
                        spacing=10,
                    ),
                ),
                ft.Container(
                    expand=True,
                    content=ft.ListView(controls=[self.table_ventas], expand=True),
                ),
                row_paginacion,
            ],
            spacing=10,
        )
