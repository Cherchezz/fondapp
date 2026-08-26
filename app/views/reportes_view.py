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
    """Vista dedicada a la Liquidación de Comisiones de Garzones."""

    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page
        self.init_ui()

    def load_data(self):
        self.refresh_comisiones()

    def refresh_comisiones(self):
        garzones = garzon_se.listar_garzones(solo_activos=False)
        ventas_todas = venta_se.listar_ventas()
        rows = []
        tot_ventas = 0
        tot_pendientes = 0
        tot_pagadas = 0

        for g in garzones:
            ventas_garzon = [v for v in ventas_todas if (v.garzon and v.garzon.id == g.id) and not v.anulada]
            ventas_count = len(ventas_garzon)
            total_ventas_cliente = sum(v.total_cliente for v in ventas_garzon)

            # Regla de negocio calculada explícitamente en la vista por ítem:
            # (precio_cliente - precio_garzon) * cantidad + propina
            comisiones_totales = sum(calcular_comision_venta(v) for v in ventas_garzon)
            comisiones_pendientes = sum(calcular_comision_venta(v) for v in ventas_garzon if not v.comision_pagada)
            comisiones_pagadas = sum(calcular_comision_venta(v) for v in ventas_garzon if v.comision_pagada)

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
                        ft.DataCell(ft.Text(f"${comisiones_totales:,}".replace(",", "."), weight=ft.FontWeight.BOLD)),
                        ft.DataCell(
                            ft.Text(
                                f"${comisiones_pendientes:,}".replace(",", "."),
                                color=ft.Colors.RED_400 if comisiones_pendientes > 0 else ft.Colors.GREY_400,
                                weight=ft.FontWeight.BOLD,
                            )
                        ),
                        ft.DataCell(ft.Text(f"${comisiones_pagadas:,}".replace(",", "."), color=ft.Colors.GREEN_400)),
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
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    summary_row,
                    ft.Divider(height=20),
                    ft.Text("Resumen por Garzón", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_comisiones])),
                ]
            ),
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
                            ft.Text("Liquidación de Comisiones de Garzones", size=20, weight=ft.FontWeight.BOLD),
                        ]
                    ),
                ),
                tab_comisiones_content,
            ],
        )
