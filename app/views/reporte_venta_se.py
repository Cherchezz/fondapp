from datetime import datetime, time, timedelta
import flet as ft

import app.services.impresora_se as impresora_se
import app.services.producto_se as producto_se
import app.services.reporte_se as reporte_se
from app.utils.date_utils import formatear_fecha_local


class ReporteVentaView(ft.Container):
    """Vista interactiva para consultar e imprimir reportes de ventas por categoría y por garzón."""

    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page

        # Filtros
        now = datetime.now()
        self.dt_inicio = datetime.combine(now.date(), time.min)
        self.dt_fin = datetime.combine(now.date(), time.max)
        self.reporte_cat_actual = None
        self.reporte_garzon_actual = None

        self.init_ui()

    def load_data(self):
        self.cargar_categorias_dropdown()
        self.generar_reportes()

    def cargar_categorias_dropdown(self):
        try:
            categorias = producto_se.listar_categorias()
            options = [ft.dropdown.Option(key="todas", text="Todas las categorías")]
            for c in categorias:
                options.append(ft.dropdown.Option(key=str(c.id), text=c.nombre))
            self.dd_categoria.options = options
            self.dd_categoria.value = "todas"
        except Exception:
            pass

    def generar_reportes(self, e=None):
        caja_val = None if self.dd_caja.value == "todas" else int(self.dd_caja.value)

        # 1. Reporte por Categoría
        cat_id_val = None if self.dd_categoria.value in [None, "todas"] else int(self.dd_categoria.value)
        self.reporte_cat_actual = reporte_se.obtener_reporte_ventas_categoria(
            fecha_inicio=self.dt_inicio,
            fecha_fin=self.dt_fin,
            numero_caja=caja_val,
            categoria_id=cat_id_val,
        )
        self.render_tabla_categoria()

        # 2. Reporte por Garzón
        self.reporte_garzon_actual = reporte_se.obtener_reporte_ventas_garzon(
            fecha_inicio=self.dt_inicio,
            fecha_fin=self.dt_fin,
            numero_caja=caja_val,
        )
        self.render_tabla_garzon()

        self.app_page.update()

    def render_tabla_categoria(self):
        if not self.reporte_cat_actual:
            return

        rep = self.reporte_cat_actual
        rows = []
        for item in rep.items:
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"{item.cantidad}x", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(item.producto_nombre, weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(item.categoria_nombre, color=ft.Colors.ORANGE_300)),
                        ft.DataCell(
                            ft.Text(
                                f"${item.subtotal:,}".replace(",", "."),
                                color=ft.Colors.GREEN_400,
                                weight=ft.FontWeight.BOLD,
                            )
                        ),
                    ]
                )
            )

        self.table_cat.rows = rows
        self.lbl_tot_cat.value = f"${rep.total_general:,}".replace(",", ".")
        self.lbl_cant_cat.value = str(sum(i.cantidad for i in rep.items))
        self.lbl_ticket_cat.value = impresora_se.formatear_reporte_ventas_categoria(rep)

    def render_tabla_garzon(self):
        if not self.reporte_garzon_actual:
            return

        rep = self.reporte_garzon_actual
        rows = []
        for item in rep.items:
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(item.garzon_nombre, weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(str(item.cantidad_productos), weight=ft.FontWeight.BOLD)),
                        ft.DataCell(
                            ft.Text(
                                f"${item.total_precio_cliente:,}".replace(",", "."),
                                color=ft.Colors.GREEN_400,
                                weight=ft.FontWeight.BOLD,
                            )
                        ),
                    ]
                )
            )

        self.table_garzon.rows = rows
        self.lbl_tot_garzon.value = f"${rep.total_general:,}".replace(",", ".")
        self.lbl_cant_garzon.value = str(rep.total_productos)
        self.lbl_ticket_garzon.value = impresora_se.formatear_reporte_ventas_garzon(rep)

    def imprimir_cat(self, e):
        if not self.reporte_cat_actual:
            return
        try:
            impresora_se.imprimir_reporte_ventas_categoria(self.reporte_cat_actual)
            self.show_snack("Reporte por categoría enviado a impresora correctamente")
        except Exception as ex:
            self.show_snack(f"Error al imprimir: {str(ex)}", is_error=True)

    def imprimir_garzon(self, e):
        if not self.reporte_garzon_actual:
            return
        try:
            impresora_se.imprimir_reporte_ventas_garzon(self.reporte_garzon_actual)
            self.show_snack("Reporte de garzón enviado a impresora correctamente")
        except Exception as ex:
            self.show_snack(f"Error al imprimir: {str(ex)}", is_error=True)

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    def init_ui(self):
        # Filtros de Caja y Categoría
        self.dd_caja = ft.Dropdown(
            label="Caja",
            value="todas",
            width=140,
            options=[
                ft.dropdown.Option("todas", "Todas"),
                ft.dropdown.Option("1", "Caja 1"),
                ft.dropdown.Option("2", "Caja 2"),
                ft.dropdown.Option("3", "Caja 3"),
            ],
            on_select=self.generar_reportes,
        )

        self.dd_categoria = ft.Dropdown(
            label="Categoría",
            value="todas",
            width=200,
            options=[ft.dropdown.Option("todas", "Todas")],
            on_select=self.generar_reportes,
        )

        btn_consultar = ft.ElevatedButton(
            "Consultar Reportes",
            icon=ft.Icons.REFRESH,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.DEEP_ORANGE_600),
            on_click=self.generar_reportes,
        )

        filters_bar = ft.Card(
            content=ft.Container(
                padding=12,
                content=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.FILTER_ALT, color=ft.Colors.ORANGE_400),
                        ft.Text("Filtros:", weight=ft.FontWeight.BOLD),
                        self.dd_caja,
                        self.dd_categoria,
                        btn_consultar,
                    ],
                    spacing=12,
                ),
            )
        )

        # Tab 1: Reporte por Categoría
        self.lbl_tot_cat = ft.Text("$0", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
        self.lbl_cant_cat = ft.Text("0", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
        self.lbl_ticket_cat = ft.Text("", font_family="monospace", size=11, color=ft.Colors.WHITE70)

        self.table_cat = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Cantidad")),
                ft.DataColumn(ft.Text("Producto")),
                ft.DataColumn(ft.Text("Categoría")),
                ft.DataColumn(ft.Text("Subtotal")),
            ],
            expand=True,
        )

        tab_cat_content = ft.Container(
            padding=16,
            content=ft.Row(
                expand=True,
                controls=[
                    ft.Column(
                        expand=3,
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Card(
                                        content=ft.Container(
                                            padding=12,
                                            width=200,
                                            content=ft.Column(
                                                controls=[
                                                    ft.Text("Total Productos Vendidos", size=12, color=ft.Colors.GREY_400),
                                                    self.lbl_cant_cat,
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
                                                    ft.Text("Monto Total Cliente", size=12, color=ft.Colors.GREY_400),
                                                    self.lbl_tot_cat,
                                                ]
                                            ),
                                        )
                                    ),
                                    ft.ElevatedButton(
                                        "Imprimir Ticket",
                                        icon=ft.Icons.PRINT,
                                        style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_600),
                                        on_click=self.imprimir_cat,
                                    ),
                                ],
                                spacing=16,
                            ),
                            ft.Divider(height=10),
                            ft.Text("Ventas por Producto y Categoría", size=16, weight=ft.FontWeight.BOLD),
                            ft.Container(expand=True, content=ft.ListView(controls=[self.table_cat])),
                        ],
                    ),
                    ft.Card(
                        content=ft.Container(
                            padding=16,
                            width=340,
                            bgcolor=ft.Colors.GREY_900,
                            content=ft.Column(
                                controls=[
                                    ft.Text("Vista Previa del Ticket", weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400),
                                    ft.Divider(),
                                    ft.Container(
                                        expand=True,
                                        content=ft.ListView(controls=[self.lbl_ticket_cat]),
                                    ),
                                ]
                            ),
                        )
                    ),
                ],
            ),
        )

        # Tab 2: Reporte por Garzón
        self.lbl_tot_garzon = ft.Text("$0", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
        self.lbl_cant_garzon = ft.Text("0", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
        self.lbl_ticket_garzon = ft.Text("", font_family="monospace", size=11, color=ft.Colors.WHITE70)

        self.table_garzon = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Garzón")),
                ft.DataColumn(ft.Text("Cant. Productos Vendidos")),
                ft.DataColumn(ft.Text("Total Precio Cliente")),
            ],
            expand=True,
        )

        tab_garzon_content = ft.Container(
            padding=16,
            content=ft.Row(
                expand=True,
                controls=[
                    ft.Column(
                        expand=3,
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Card(
                                        content=ft.Container(
                                            padding=12,
                                            width=200,
                                            content=ft.Column(
                                                controls=[
                                                    ft.Text("Total Productos Vendidos", size=12, color=ft.Colors.GREY_400),
                                                    self.lbl_cant_garzon,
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
                                                    ft.Text("Venta Total Garzones", size=12, color=ft.Colors.GREY_400),
                                                    self.lbl_tot_garzon,
                                                ]
                                            ),
                                        )
                                    ),
                                    ft.ElevatedButton(
                                        "Imprimir Ticket",
                                        icon=ft.Icons.PRINT,
                                        style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_600),
                                        on_click=self.imprimir_garzon,
                                    ),
                                ],
                                spacing=16,
                            ),
                            ft.Divider(height=10),
                            ft.Text("Resumen de Ventas por Garzón", size=16, weight=ft.FontWeight.BOLD),
                            ft.Container(expand=True, content=ft.ListView(controls=[self.table_garzon])),
                        ],
                    ),
                    ft.Card(
                        content=ft.Container(
                            padding=16,
                            width=340,
                            bgcolor=ft.Colors.GREY_900,
                            content=ft.Column(
                                controls=[
                                    ft.Text("Vista Previa del Ticket", weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400),
                                    ft.Divider(),
                                    ft.Container(
                                        expand=True,
                                        content=ft.ListView(controls=[self.lbl_ticket_garzon]),
                                    ),
                                ]
                            ),
                        )
                    ),
                ],
            ),
        )

        self.tab_cat_content = tab_cat_content
        self.tab_garzon_content = tab_garzon_content

        self.subview_container = ft.Container(
            expand=True,
            content=self.tab_cat_content,
        )

        self.segmented_button = ft.SegmentedButton(
            selected=["categoria"],
            segments=[
                ft.Segment(
                    value="categoria",
                    label=ft.Text("Ventas por Categoría"),
                    icon=ft.Icon(ft.Icons.CATEGORY),
                ),
                ft.Segment(
                    value="garzon",
                    label=ft.Text("Ventas por Garzón"),
                    icon=ft.Icon(ft.Icons.PERSON_SEARCH),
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
                            ft.Icon(ft.Icons.ANALYTICS, color=ft.Colors.DEEP_ORANGE_400, size=28),
                            ft.Text("Prueba de Reportes de Ventas", size=20, weight=ft.FontWeight.BOLD),
                            ft.Container(expand=True),
                            self.segmented_button,
                        ]
                    ),
                ),
                filters_bar,
                self.subview_container,
            ],
        )

    def on_subtab_changed(self, e):
        sel = e.control.selected
        val = sel[0] if isinstance(sel, list) else list(sel)[0]
        if val == "categoria":
            self.subview_container.content = self.tab_cat_content
        else:
            self.subview_container.content = self.tab_garzon_content
        self.app_page.update()
