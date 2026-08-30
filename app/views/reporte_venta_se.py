from datetime import datetime, time, timedelta
import flet as ft

import app.services.impresora_se as impresora_se
import app.services.producto_se as producto_se
import app.services.reporte_se as reporte_se
import app.services.venta_se as venta_se
from app.utils.date_utils import formatear_fecha_local, obtener_tzinfo


def _parse_time_value(val, fallback_time: time) -> time:
    if val is None:
        return fallback_time
    if isinstance(val, time):
        return val
    if isinstance(val, timedelta):
        tot_sec = int(val.total_seconds())
        h = (tot_sec // 3600) % 24
        m = (tot_sec % 3600) // 60
        s = tot_sec % 60
        return time(h, m, s)
    if isinstance(val, str):
        try:
            parts = val.strip().split(":")
            h = int(parts[0])
            m = int(parts[1])
            s = int(parts[2]) if len(parts) > 2 else 0
            return time(h, m, s)
        except Exception:
            return fallback_time
    if hasattr(val, "hour") and hasattr(val, "minute"):
        return time(val.hour, val.minute, getattr(val, "second", 0))
    return fallback_time


class ReporteVentaView(ft.Container):
    """Vista interactiva para consultar e imprimir reportes de ventas por categoría y por garzón."""

    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page

        # Filtros con Zona Horaria Local explícita
        tz = obtener_tzinfo()
        now = datetime.now(tz)
        self.dt_inicio = datetime.combine(now.date(), time(0, 0, 0), tzinfo=tz)
        self.dt_fin = datetime.combine(now.date(), time(23, 59, 59), tzinfo=tz)
        self.reporte_cat_actual = None
        self.reporte_garzon_actual = None

        self.init_ui()

    def load_data(self):
        self.cargar_cajas_dropdown()
        self.cargar_categorias_dropdown()
        self.generar_reportes()

    def cargar_cajas_dropdown(self):
        try:
            cajas = venta_se.listar_cajas(solo_activas=False)
            options = [ft.dropdown.Option(key="todas", text="Todas")]
            for c in cajas:
                options.append(ft.dropdown.Option(key=str(c.id), text=f"Caja {c.id}"))
            self.dd_caja.options = options
            if self.dd_caja.value not in [opt.key for opt in options]:
                self.dd_caja.value = "todas"
        except Exception:
            pass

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
        caja_val = None
        if hasattr(self, "dd_caja") and self.dd_caja.value and self.dd_caja.value != "todas":
            try:
                caja_val = int(self.dd_caja.value)
            except ValueError:
                caja_val = None

        cat_id_val = None
        if hasattr(self, "dd_categoria") and self.dd_categoria.value and self.dd_categoria.value != "todas":
            try:
                cat_id_val = int(self.dd_categoria.value)
            except ValueError:
                cat_id_val = None

        # 1. Reporte por Categoría
        self.reporte_cat_actual = reporte_se.obtener_reporte_ventas_categoria(
            fecha_inicio=self.dt_inicio,
            fecha_fin=self.dt_fin,
            numero_caja=caja_val,
            categoria_id=cat_id_val,
        )

        if self.reporte_cat_actual and self.reporte_cat_actual.items:
            prods_map = {p.id: p.precio_garzon for p in producto_se.listar_productos()}
            total_cat_garzon = 0
            for item in self.reporte_cat_actual.items:
                p_garzon = prods_map.get(item.producto_id, 0)
                sub_garzon = p_garzon * item.cantidad
                item.subtotal = sub_garzon
                total_cat_garzon += sub_garzon
            self.reporte_cat_actual.total_general = total_cat_garzon

        self.render_tabla_categoria()

        # 2. Reporte por Garzón
        self.reporte_garzon_actual = reporte_se.obtener_reporte_ventas_garzon(
            fecha_inicio=self.dt_inicio,
            fecha_fin=self.dt_fin,
            numero_caja=caja_val,
        )

        if self.reporte_garzon_actual and self.reporte_garzon_actual.items:
            ventas = venta_se.listar_ventas(solo_activas=True)
            garzon_totals = {}
            dt_ini = self.dt_inicio.replace(tzinfo=None) if self.dt_inicio and getattr(self.dt_inicio, "tzinfo", None) else self.dt_inicio
            dt_end = self.dt_fin.replace(tzinfo=None) if self.dt_fin and getattr(self.dt_fin, "tzinfo", None) else self.dt_fin

            for v in ventas:
                if getattr(v, "anulada", False):
                    continue
                v_created = getattr(v, "created_at", None)
                if v_created:
                    v_created_naive = v_created.replace(tzinfo=None) if getattr(v_created, "tzinfo", None) else v_created
                    if dt_ini and v_created_naive < dt_ini:
                        continue
                    if dt_end and v_created_naive > dt_end:
                        continue

                if caja_val is not None and getattr(v, "numero_caja", None) != caja_val:
                    continue

                gid = getattr(v, "garzon_id", None) or (v.garzon.id if hasattr(v, "garzon") and v.garzon else None)
                if gid not in garzon_totals:
                    garzon_totals[gid] = 0
                for lv in getattr(v, "lineas_venta", []):
                    garzon_totals[gid] += lv.precio_garzon * lv.cantidad

            total_garzon_gen = 0
            for item in self.reporte_garzon_actual.items:
                tot_p_garzon = garzon_totals.get(item.garzon_id, 0)
                item.total_precio_garzon = tot_p_garzon
                total_garzon_gen += tot_p_garzon
            self.reporte_garzon_actual.total_general = total_garzon_gen

        self.render_tabla_garzon()

        if self.app_page:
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
                        ft.DataCell(ft.Text(f"{item.cantidad}x", size=11, weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(item.producto_nombre, size=11, weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(item.categoria_nombre, size=11, color=ft.Colors.ORANGE_300)),
                        ft.DataCell(
                            ft.Text(
                                f"${item.subtotal:,}".replace(",", "."),
                                size=11,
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

    def render_tabla_garzon(self):
        if not self.reporte_garzon_actual:
            return

        rep = self.reporte_garzon_actual
        rows = []
        for item in rep.items:
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(item.garzon_nombre, size=11, weight=ft.FontWeight.W_500)),
                        ft.DataCell(ft.Text(str(item.cantidad_productos), size=11, weight=ft.FontWeight.BOLD)),
                        ft.DataCell(
                            ft.Text(
                                f"${item.total_precio_garzon:,}".replace(",", "."),
                                size=11,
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

    def abrir_picker_inicio(self, e=None):
        if hasattr(self.app_page, "open"):
            self.app_page.open(self.date_picker_inicio)
        else:
            self.date_picker_inicio.open = True
            self.app_page.update()

    def abrir_picker_fin(self, e=None):
        if hasattr(self.app_page, "open"):
            self.app_page.open(self.date_picker_fin)
        else:
            self.date_picker_fin.open = True
            self.app_page.update()

    def abrir_time_picker_inicio(self, e=None):
        if hasattr(self.app_page, "open"):
            self.app_page.open(self.time_picker_inicio)
        else:
            self.time_picker_inicio.open = True
            self.app_page.update()

    def abrir_time_picker_fin(self, e=None):
        if hasattr(self.app_page, "open"):
            self.app_page.open(self.time_picker_fin)
        else:
            self.time_picker_fin.open = True
            self.app_page.update()

    def on_fecha_inicio_changed(self, e):
        val = getattr(e, "value", None) or getattr(e.control, "value", None)
        if val:
            if isinstance(val, str):
                d = datetime.strptime(val[:10], "%Y-%m-%d").date()
            elif isinstance(val, datetime):
                d = val.date()
            else:
                d = val
            tz = obtener_tzinfo()
            self.dt_inicio = datetime.combine(d, self.dt_inicio.time(), tzinfo=tz)
            self.dd_rango_fecha.value = "custom"
            self.actualizar_visibilidad_custom(True)
            self.actualizar_texto_botones_fecha()
            self.generar_reportes()

    def on_fecha_fin_changed(self, e):
        val = getattr(e, "value", None) or getattr(e.control, "value", None)
        if val:
            if isinstance(val, str):
                d = datetime.strptime(val[:10], "%Y-%m-%d").date()
            elif isinstance(val, datetime):
                d = val.date()
            else:
                d = val
            tz = obtener_tzinfo()
            self.dt_fin = datetime.combine(d, self.dt_fin.time(), tzinfo=tz)
            self.dd_rango_fecha.value = "custom"
            self.actualizar_visibilidad_custom(True)
            self.actualizar_texto_botones_fecha()
            self.generar_reportes()

    def on_hora_inicio_changed(self, e):
        val = getattr(e, "value", None) or getattr(e.control, "value", None)
        tz = obtener_tzinfo()
        t_val = _parse_time_value(val, self.dt_inicio.time())
        self.dt_inicio = datetime.combine(self.dt_inicio.date(), t_val, tzinfo=tz)
        if hasattr(self, "time_picker_inicio"):
            self.time_picker_inicio.value = t_val
        self.dd_rango_fecha.value = "custom"
        self.actualizar_visibilidad_custom(True)
        self.actualizar_texto_botones_fecha()
        self.generar_reportes()

    def on_hora_fin_changed(self, e):
        val = getattr(e, "value", None) or getattr(e.control, "value", None)
        tz = obtener_tzinfo()
        t_val = _parse_time_value(val, self.dt_fin.time())
        self.dt_fin = datetime.combine(self.dt_fin.date(), t_val, tzinfo=tz)
        if hasattr(self, "time_picker_fin"):
            self.time_picker_fin.value = t_val
        self.dd_rango_fecha.value = "custom"
        self.actualizar_visibilidad_custom(True)
        self.actualizar_texto_botones_fecha()
        self.generar_reportes()

    def on_preset_fecha_changed(self, e):
        preset = self.dd_rango_fecha.value
        tz = obtener_tzinfo()
        now = datetime.now(tz)
        es_custom = (preset == "custom")

        if preset == "hoy":
            self.dt_inicio = datetime.combine(now.date(), time(0, 0, 0), tzinfo=tz)
            self.dt_fin = datetime.combine(now.date(), time(23, 59, 59), tzinfo=tz)
        elif preset == "ayer":
            ayer = now.date() - timedelta(days=1)
            self.dt_inicio = datetime.combine(ayer, time(0, 0, 0), tzinfo=tz)
            self.dt_fin = datetime.combine(ayer, time(23, 59, 59), tzinfo=tz)
        elif preset == "7_dias":
            hace_7 = now.date() - timedelta(days=6)
            self.dt_inicio = datetime.combine(hace_7, time(0, 0, 0), tzinfo=tz)
            self.dt_fin = datetime.combine(now.date(), time(23, 59, 59), tzinfo=tz)
        elif preset == "este_mes":
            inicio_mes = now.date().replace(day=1)
            self.dt_inicio = datetime.combine(inicio_mes, time(0, 0, 0), tzinfo=tz)
            self.dt_fin = datetime.combine(now.date(), time(23, 59, 59), tzinfo=tz)

        self.actualizar_visibilidad_custom(es_custom)
        self.actualizar_texto_botones_fecha()
        self.generar_reportes()

    def actualizar_visibilidad_custom(self, visible: bool):
        if hasattr(self, "btn_fecha_inicio"):
            self.btn_fecha_inicio.visible = visible
            self.btn_hora_inicio.visible = visible
            self.btn_fecha_fin.visible = visible
            self.btn_hora_fin.visible = visible
            try:
                self.btn_fecha_inicio.update()
                self.btn_hora_inicio.update()
                self.btn_fecha_fin.update()
                self.btn_hora_fin.update()
            except Exception:
                pass

    def actualizar_texto_botones_fecha(self):
        txt_f_ini = f"Desde: {self.dt_inicio.strftime('%Y-%m-%d')}"
        txt_f_fin = f"Hasta: {self.dt_fin.strftime('%Y-%m-%d')}"
        txt_h_ini = f"Hora: {self.dt_inicio.strftime('%H:%M')}"
        txt_h_fin = f"Hora: {self.dt_fin.strftime('%H:%M')}"

        if hasattr(self, "lbl_fecha_inicio"):
            self.lbl_fecha_inicio.value = txt_f_ini
            try:
                self.lbl_fecha_inicio.update()
            except Exception:
                pass

        if hasattr(self, "lbl_fecha_fin"):
            self.lbl_fecha_fin.value = txt_f_fin
            try:
                self.lbl_fecha_fin.update()
            except Exception:
                pass

        if hasattr(self, "lbl_hora_inicio"):
            self.lbl_hora_inicio.value = txt_h_ini
            try:
                self.lbl_hora_inicio.update()
            except Exception:
                pass

        if hasattr(self, "lbl_hora_fin"):
            self.lbl_hora_fin.value = txt_h_fin
            try:
                self.lbl_hora_fin.update()
            except Exception:
                pass

        if hasattr(self, "btn_fecha_inicio"):
            self.btn_fecha_inicio.text = txt_f_ini
            self.btn_fecha_fin.text = txt_f_fin
            self.btn_hora_inicio.text = txt_h_ini
            self.btn_hora_fin.text = txt_h_fin
            try:
                self.btn_fecha_inicio.update()
                self.btn_fecha_fin.update()
                self.btn_hora_inicio.update()
                self.btn_hora_fin.update()
            except Exception:
                pass

        if self.app_page:
            try:
                self.app_page.update()
            except Exception:
                pass

    def init_ui(self):
        # Selectores y Pickers de Fecha y Hora
        self.date_picker_inicio = ft.DatePicker(
            on_change=self.on_fecha_inicio_changed,
            value=self.dt_inicio,
        )
        self.date_picker_fin = ft.DatePicker(
            on_change=self.on_fecha_fin_changed,
            value=self.dt_fin,
        )
        self.time_picker_inicio = ft.TimePicker(
            on_change=self.on_hora_inicio_changed,
            value=self.dt_inicio.time(),
        )
        self.time_picker_fin = ft.TimePicker(
            on_change=self.on_hora_fin_changed,
            value=self.dt_fin.time(),
        )
        self.app_page.overlay.extend([
            self.date_picker_inicio,
            self.date_picker_fin,
            self.time_picker_inicio,
            self.time_picker_fin,
        ])

        self.dd_rango_fecha = ft.Dropdown(
            label="Rango Fecha",
            value="custom",
            width=150,
            height=36,
            content_padding=6,
            options=[
                ft.dropdown.Option("custom", "Personalizado"),
                ft.dropdown.Option("hoy", "Hoy"),
                ft.dropdown.Option("ayer", "Ayer"),
                ft.dropdown.Option("7_dias", "Últimos 7 días"),
                ft.dropdown.Option("este_mes", "Este mes"),
            ],
            on_select=self.on_preset_fecha_changed,
        )

        self.lbl_fecha_inicio = ft.Text(f"Desde: {self.dt_inicio.strftime('%Y-%m-%d')}", size=11)
        self.btn_fecha_inicio = ft.OutlinedButton(
            content=ft.Row(
                controls=[ft.Icon(ft.Icons.CALENDAR_MONTH, size=16), self.lbl_fecha_inicio],
                spacing=4,
                tight=True,
            ),
            height=32,
            on_click=self.abrir_picker_inicio,
        )

        self.lbl_hora_inicio = ft.Text(f"Hora: {self.dt_inicio.strftime('%H:%M')}", size=11)
        self.btn_hora_inicio = ft.OutlinedButton(
            content=ft.Row(
                controls=[ft.Icon(ft.Icons.ACCESS_TIME, size=16), self.lbl_hora_inicio],
                spacing=4,
                tight=True,
            ),
            height=32,
            on_click=self.abrir_time_picker_inicio,
        )

        self.lbl_fecha_fin = ft.Text(f"Hasta: {self.dt_fin.strftime('%Y-%m-%d')}", size=11)
        self.btn_fecha_fin = ft.OutlinedButton(
            content=ft.Row(
                controls=[ft.Icon(ft.Icons.CALENDAR_MONTH, size=16), self.lbl_fecha_fin],
                spacing=4,
                tight=True,
            ),
            height=32,
            on_click=self.abrir_picker_fin,
        )

        self.lbl_hora_fin = ft.Text(f"Hora: {self.dt_fin.strftime('%H:%M')}", size=11)
        self.btn_hora_fin = ft.OutlinedButton(
            content=ft.Row(
                controls=[ft.Icon(ft.Icons.ACCESS_TIME, size=16), self.lbl_hora_fin],
                spacing=4,
                tight=True,
            ),
            height=32,
            on_click=self.abrir_time_picker_fin,
        )

        # Filtros de Caja y Categoría
        self.dd_caja = ft.Dropdown(
            label="Caja",
            value="todas",
            width=130,
            height=36,
            content_padding=6,
            options=[
                ft.dropdown.Option("todas", "Todas"),
            ],
            on_select=self.generar_reportes,
        )

        self.dd_categoria = ft.Dropdown(
            label="Categoría",
            value="todas",
            width=180,
            height=36,
            content_padding=6,
            options=[ft.dropdown.Option("todas", "Todas")],
            on_select=self.generar_reportes,
        )

        btn_consultar = ft.ElevatedButton(
            "Consultar Reportes",
            icon=ft.Icons.REFRESH,
            height=34,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.DEEP_ORANGE_600),
            on_click=self.generar_reportes,
        )

        filters_bar = ft.Card(
            content=ft.Container(
                padding=6,
                content=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.FILTER_ALT, color=ft.Colors.ORANGE_400, size=18),
                        ft.Text("Filtros:", weight=ft.FontWeight.BOLD, size=12),
                        self.dd_rango_fecha,
                        self.btn_fecha_inicio,
                        self.btn_hora_inicio,
                        self.btn_fecha_fin,
                        self.btn_hora_fin,
                        self.dd_caja,
                        self.dd_categoria,
                        btn_consultar,
                    ],
                    spacing=6,
                    wrap=True,
                ),
            )
        )

        # Tab 1: Reporte por Categoría
        self.lbl_tot_cat = ft.Text("$0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
        self.lbl_cant_cat = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)

        self.table_cat = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Cantidad", size=11, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Producto", size=11, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Categoría", size=11, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Subtotal", size=11, weight=ft.FontWeight.BOLD)),
            ],
            column_spacing=12,
            heading_row_height=32,
            data_row_min_height=26,
            data_row_max_height=30,
            expand=True,
        )

        tab_cat_content = ft.Container(
            padding=6,
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Card(
                                content=ft.Container(
                                    padding=6,
                                    width=180,
                                    content=ft.Column(
                                        controls=[
                                            ft.Text("Total Productos Vendidos", size=11, color=ft.Colors.GREY_400),
                                            self.lbl_cant_cat,
                                        ],
                                        spacing=2,
                                    ),
                                )
                            ),
                            ft.Card(
                                content=ft.Container(
                                    padding=6,
                                    width=180,
                                    content=ft.Column(
                                        controls=[
                                            ft.Text("Monto Total Cliente", size=11, color=ft.Colors.GREY_400),
                                            self.lbl_tot_cat,
                                        ],
                                        spacing=2,
                                    ),
                                )
                            ),
                            ft.ElevatedButton(
                                "Imprimir Ticket",
                                icon=ft.Icons.PRINT,
                                height=32,
                                style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_600),
                                on_click=self.imprimir_cat,
                            ),
                        ],
                        spacing=8,
                    ),
                    ft.Divider(height=6),
                    ft.Text("Ventas por Producto y Categoría", size=14, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_cat])),
                ],
                spacing=6,
            ),
        )

        # Tab 2: Reporte por Garzón
        self.lbl_tot_garzon = ft.Text("$0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
        self.lbl_cant_garzon = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)

        self.table_garzon = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Garzón", size=11, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Cant. Productos Vendidos", size=11, weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Total", size=11, weight=ft.FontWeight.BOLD)),
            ],
            column_spacing=12,
            heading_row_height=32,
            data_row_min_height=26,
            data_row_max_height=30,
            expand=True,
        )

        tab_garzon_content = ft.Container(
            padding=6,
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Card(
                                content=ft.Container(
                                    padding=6,
                                    width=180,
                                    content=ft.Column(
                                        controls=[
                                            ft.Text("Total Productos Vendidos", size=11, color=ft.Colors.GREY_400),
                                            self.lbl_cant_garzon,
                                        ],
                                        spacing=2,
                                    ),
                                )
                            ),
                            ft.Card(
                                content=ft.Container(
                                    padding=6,
                                    width=180,
                                    content=ft.Column(
                                        controls=[
                                            ft.Text("Venta Total Garzones", size=11, color=ft.Colors.GREY_400),
                                            self.lbl_tot_garzon,
                                        ],
                                        spacing=2,
                                    ),
                                )
                            ),
                            ft.ElevatedButton(
                                "Imprimir Ticket",
                                icon=ft.Icons.PRINT,
                                height=32,
                                style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_600),
                                on_click=self.imprimir_garzon,
                            ),
                        ],
                        spacing=8,
                    ),
                    ft.Divider(height=6),
                    ft.Text("Resumen de Ventas por Garzón", size=14, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_garzon])),
                ],
                spacing=6,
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
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Container(
                    padding=6,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border_radius=6,
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.ANALYTICS, color=ft.Colors.DEEP_ORANGE_400, size=22),
                            ft.Text("Prueba de Reportes de Ventas", size=16, weight=ft.FontWeight.BOLD),
                            ft.Container(expand=True),
                            self.segmented_button,
                        ]
                    ),
                ),
                filters_bar,
                self.subview_container,
            ],
            spacing=6,
        )

    def on_subtab_changed(self, e):
        sel = e.control.selected
        val = sel[0] if isinstance(sel, list) else list(sel)[0]
        if val == "categoria":
            self.subview_container.content = self.tab_cat_content
        else:
            self.subview_container.content = self.tab_garzon_content
        self.app_page.update()
