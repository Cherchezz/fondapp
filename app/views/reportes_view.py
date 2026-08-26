import flet as ft
import app.services.garzon_se as garzon_se
import app.services.venta_se as venta_se
from app.utils.date_utils import formatear_fecha_local


class ReportesView(ft.Container):
    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page
        self.init_ui()


    def load_data(self):
        self.refresh_comisiones()
        self.refresh_ventas()

    def refresh_comisiones(self):
        garzones = garzon_se.listar_garzones(solo_activos=False)
        rows = []
        tot_ventas = 0
        tot_pendientes = 0
        tot_pagadas = 0

        for g in garzones:
            resumen = venta_se.obtener_resumen_garzon(g.id)
            tot_ventas += resumen.total_ventas_cliente
            tot_pendientes += resumen.comisiones_pendientes
            tot_pagadas += resumen.comisiones_pagadas

            btn_pagar = ft.ElevatedButton(
                "Pagar Comisión",
                icon=ft.Icons.PAYMENT,
                style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.GREEN_600),
                disabled=resumen.comisiones_pendientes == 0,
                on_click=lambda e, gid=g.id: self.pay_commission(gid),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"{g.nombre} {g.apellido}", weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(str(resumen.ventas_count))),
                        ft.DataCell(ft.Text(f"${resumen.total_ventas_cliente:,}".replace(",", "."))),
                        ft.DataCell(ft.Text(f"${resumen.comisiones_totales:,}".replace(",", "."), weight=ft.FontWeight.BOLD)),
                        ft.DataCell(
                            ft.Text(
                                f"${resumen.comisiones_pendientes:,}".replace(",", "."),
                                color=ft.Colors.RED_400 if resumen.comisiones_pendientes > 0 else ft.Colors.GREY_400,
                                weight=ft.FontWeight.BOLD,
                            )
                        ),
                        ft.DataCell(ft.Text(f"${resumen.comisiones_pagadas:,}".replace(",", "."), color=ft.Colors.GREEN_400)),
                        ft.DataCell(btn_pagar),
                    ]
                )
            )

        self.table_comisiones.rows = rows
        self.card_tot_ventas.value = f"${tot_ventas:,}".replace(",", ".")
        self.card_tot_pendientes.value = f"${tot_pendientes:,}".replace(",", ".")
        self.card_tot_pagadas.value = f"${tot_pagadas:,}".replace(",", ".")
        self.app_page.update()

    def pay_commission(self, garzon_id):
        try:
            monto = venta_se.pagar_comision_garzon(garzon_id)
            self.show_snack(f"Se realizó el pago de comisión por ${monto:,}".replace(",", "."))
            self.refresh_comisiones()
        except Exception as ex:
            self.show_snack(f"Error al pagar comisión: {str(ex)}", is_error=True)

    def refresh_ventas(self):
        ventas = venta_se.listar_ventas()
        rows = []
        for v in ventas:
            fecha_str = formatear_fecha_local(v.created_at, "%Y-%m-%d %H:%M") or "-"
            estado_chip = ft.Chip(
                label=ft.Text("ANULADA" if v.anulada else "COMPLETADA"),
                color=ft.Colors.RED_400 if v.anulada else ft.Colors.GREEN_400,
            )

            btn_anular = ft.IconButton(
                ft.Icons.CANCEL,
                icon_color=ft.Colors.RED_400,
                disabled=v.anulada,
                on_click=lambda e, vid=v.id: self.anular_venta(vid),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(v.id), weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(fecha_str, size=12)),
                        ft.DataCell(ft.Text(f"Caja {v.numero_caja}")),
                        ft.DataCell(ft.Text(f"{v.cajero.nombre} {v.cajero.apellido}")),
                        ft.DataCell(ft.Text(f"{v.garzon.nombre} {v.garzon.apellido}")),
                        ft.DataCell(ft.Text(f"${v.total_cliente:,}".replace(",", "."), color=ft.Colors.GREEN_400, weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(f"${v.propina:,}".replace(",", "."))),
                        ft.DataCell(ft.Text(f"${v.total_garzon:,}".replace(",", "."))),
                        ft.DataCell(estado_chip),
                        ft.DataCell(btn_anular),
                    ]
                )
            )

        self.table_ventas.rows = rows
        self.app_page.update()

    def anular_venta(self, venta_id):
        try:
            venta_se.anular_venta(venta_id)
            self.show_snack(f"La venta #{venta_id} ha sido anulada")
            self.refresh_ventas()
            self.refresh_comisiones()
        except Exception as ex:
            self.show_snack(f"Error al anular venta: {str(ex)}", is_error=True)

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    def init_ui(self):
        # Summary Cards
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
            expand=True,
        )

        tab_comisiones_content = ft.Container(
            padding=16,
            content=ft.Column(
                controls=[
                    summary_row,
                    ft.Divider(height=20),
                    ft.Text("Resumen por Garzón", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_comisiones])),
                ]
            ),
        )

        self.table_ventas = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Fecha/Hora")),
                ft.DataColumn(ft.Text("Caja")),
                ft.DataColumn(ft.Text("Cajero")),
                ft.DataColumn(ft.Text("Garzón")),
                ft.DataColumn(ft.Text("Total Cliente")),
                ft.DataColumn(ft.Text("Propina")),
                ft.DataColumn(ft.Text("Comisión Garzón")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Anular")),
            ],
            expand=True,
        )

        tab_ventas_content = ft.Container(
            padding=16,
            content=ft.Column(
                controls=[
                    ft.Text("Historial General de Ventas", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_ventas])),
                ]
            ),
        )

        self.tab_comisiones_content = tab_comisiones_content
        self.tab_ventas_content = tab_ventas_content

        self.subview_container = ft.Container(
            expand=True,
            content=self.tab_comisiones_content,
        )

        self.segmented_button = ft.SegmentedButton(
            selected=["comisiones"],
            segments=[
                ft.Segment(value="comisiones", label=ft.Text("Comisiones Garzones"), icon=ft.Icon(ft.Icons.MONETIZATION_ON)),
                ft.Segment(value="ventas", label=ft.Text("Historial de Ventas"), icon=ft.Icon(ft.Icons.RECEIPT_LONG)),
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
                            ft.Icon(ft.Icons.ASSESSMENT, color=ft.Colors.DEEP_ORANGE_400, size=28),
                            ft.Text("Reportes y Liquidación de Comisiones", size=20, weight=ft.FontWeight.BOLD),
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
        else:
            self.subview_container.content = self.tab_ventas_content
        self.app_page.update()



