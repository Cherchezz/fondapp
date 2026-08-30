import flet as ft

from app.dto.ventaDTO import LineaVentaCreateDTO, VentaCreateDTO
import app.services.cajero_se as cajero_se
import app.services.garzon_se as garzon_se
import app.services.producto_se as producto_se
import app.services.venta_se as venta_se
import app.services.impresora_se as impresora_se

class PosView(ft.Container):
    """Vista de Punto de Venta (POS) con caja automática por id_machine,

    login de cajero por RUT en sesión y selección rápida de garzones con buscador emergente.
    """

    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page

        # Estado de sesión y datos
        self.caja_local = None
        self.cajero_actual = None
        self.garzon_actual = None
        self.carrito = {}  # {producto_id: {"producto": ProductoDTO, "cantidad": int}}
        self.categoria_seleccionada_id = None
        self.auto_propina_10 = False

        self.garzones = []
        self.productos = []
        self.categorias = []
        self.metodos_pago = []

        self.init_ui()

    def load_data(self):
        # 1. Obtener la caja local según el identificador de la máquina (sin auto-crear)
        try:
            self.caja_local = venta_se.obtener_caja_local()
            if not self.caja_local:
                self.show_snack("Este equipo no tiene una caja asignada. Vincule una caja en Configuración.", is_error=True)
            elif not self.caja_local.activo:
                self.show_snack(f"Atención: La Caja N° {self.caja_local.id} está inactiva", is_error=True)
        except Exception as ex:
            self.show_snack(f"Error al obtener caja local: {str(ex)}", is_error=True)
        self.update_header_badge()

        # 2. Cargar listas de catálogo, garzones y métodos de pago
        self.garzones = garzon_se.listar_garzones(solo_activos=True)
        self.metodos_pago = venta_se.listar_metodos_pago()
        self.categorias = producto_se.listar_categorias()
        self.productos = producto_se.listar_productos(solo_activos=True)

        # Cargar métodos de pago y seleccionar el primero por defecto
        if self.metodos_pago and not getattr(self, "metodo_pago_seleccionado_id", None):
            self.metodo_pago_seleccionado_id = self.metodos_pago[0].id
        self.render_metodos_pago_buttons()
        self.on_metodo_changed()

        # Renderizar vistas
        self.render_category_chips()
        self.render_products_grid()
        self.update_cart_ui()
        self.update_garzon_button_label()

        # 3. Validar si requiere inicio de sesión de Cajero por RUT
        if self.cajero_actual is None:
            self.mostrar_modal_login_cajero()
        else:
            self.update_cajero_label()

        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    # --- Autenticación de Cajero por RUT ---

    # --- Autenticación de Cajero por RUT / Modal Interactivo ---

    def mostrar_modal_login_cajero(self, e=None):
        self.tf_search_cajero.value = ""
        self.render_cajeros_grid()
        self.dlg_cajero.open = True
        self.app_page.update()

    def filtrar_cajeros(self, e):
        query = self.tf_search_cajero.value.lower().strip()
        self.render_cajeros_grid(query)
        self.app_page.update()

    def submit_search_cajero(self, e=None):
        query = self.tf_search_cajero.value.lower().strip() if self.tf_search_cajero.value else ""
        cajeros_activos = cajero_se.listar_cajeros(solo_activos=True)
        filtered = [
            c
            for c in cajeros_activos
            if not query
            or query in c.nombre.lower()
            or query in c.apellido.lower()
            or query in str(c.id)
        ]
        if len(filtered) == 1:
            self.seleccionar_cajero_directo(filtered[0])

    def render_cajeros_grid(self, filter_text=""):
        cajeros_activos = cajero_se.listar_cajeros(solo_activos=True)
        filtered = [
            c
            for c in cajeros_activos
            if not filter_text
            or filter_text in c.nombre.lower()
            or filter_text in c.apellido.lower()
            or filter_text in str(c.id)
        ]

        controls = []
        for c in filtered:
            is_selected = (
                self.cajero_actual and self.cajero_actual.id == c.id
            )
            controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=10,
                        width=210,
                        border_radius=8,
                        bgcolor=ft.Colors.BLUE_900
                        if is_selected
                        else ft.Colors.SURFACE_CONTAINER_HIGH,
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Icon(
                                            ft.Icons.ACCOUNT_CIRCLE,
                                            color=ft.Colors.WHITE
                                            if is_selected
                                            else ft.Colors.BLUE_300,
                                        ),
                                        ft.Text(
                                            f"ID #{c.id}",
                                            size=11,
                                            color=ft.Colors.WHITE70,
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Text(
                                    f"{c.nombre} {c.apellido}",
                                    weight=ft.FontWeight.BOLD,
                                    size=14,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    f"RUT: {c.rut}",
                                    size=11,
                                    color=ft.Colors.GREY_400,
                                ),
                                ft.ElevatedButton(
                                    "Seleccionar"
                                    if not is_selected
                                    else "Seleccionado",
                                    icon=ft.Icons.CHECK if is_selected else None,
                                    style=ft.ButtonStyle(
                                        color=ft.Colors.WHITE,
                                        bgcolor={
                                            ft.ControlState.HOVERED: ft.Colors.GREEN_400,
                                            ft.ControlState.DEFAULT: ft.Colors.GREEN_600
                                            if is_selected
                                            else ft.Colors.BLUE_700,
                                        },
                                    ),
                                    on_click=lambda e, cajero_obj=c: self.seleccionar_cajero_directo(
                                        cajero_obj
                                    ),
                                ),
                            ],
                            spacing=6,
                        ),
                    )
                )
            )

        if not controls:
            controls.append(
                ft.Container(
                    padding=20,
                    content=ft.Text(
                        "No se encontraron cajeros activos que coincidan con la búsqueda.",
                        color=ft.Colors.RED_400,
                    ),
                )
            )

        self.grid_cajeros.controls = controls

    def seleccionar_cajero_directo(self, cajero_obj):
        self.cajero_actual = cajero_obj
        self.dlg_cajero.open = False
        self.update_cajero_label()
        self.show_snack(
            f"Sesión iniciada: Cajero {cajero_obj.nombre} {cajero_obj.apellido}"
        )
        self.app_page.update()

    def update_header_badge(self):
        if self.caja_local:
            estado_str = "" if self.caja_local.activo else " (INACTIVA)"
            caja_str = f"Caja N° {self.caja_local.id}{estado_str}"
        else:
            caja_str = "Caja N° (Sin asignar)"

        cajero_str = (
            f"{self.cajero_actual.nombre} {self.cajero_actual.apellido}"
            if self.cajero_actual
            else "(Sin Sesión)"
        )
        garzon_str = (
            f"{self.garzon_actual.nombre} {self.garzon_actual.apellido}"
            if self.garzon_actual
            else "(No seleccionado)"
        )
        self.badge_caja.value = (
            f"{caja_str}   |   Cajero: {cajero_str}   |   Garzón: {garzon_str}"
        )

    def update_cajero_label(self):
        self.update_header_badge()
        if self.cajero_actual:
            cajero_name = f"{self.cajero_actual.nombre} {self.cajero_actual.apellido}"
            self.btn_cajero_status.text = f"Cajero: {cajero_name}"
            self.btn_cajero_status.icon = ft.Icons.ACCOUNT_CIRCLE
            self.btn_cajero_status.style = ft.ButtonStyle(
                color=ft.Colors.WHITE, bgcolor=ft.Colors.GREY_800
            )
        else:
            self.btn_cajero_status.text = "Seleccionar Cajero"
            self.btn_cajero_status.icon = ft.Icons.LOCK
            self.btn_cajero_status.style = ft.ButtonStyle(
                color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_700
            )
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    # --- Seleccionador Rápido de Garzón (>80 Garzones) ---

    def abrir_modal_garzon(self, e=None):
        self.tf_search_garzon.value = ""
        self.render_garzones_grid()
        self.dlg_garzon.open = True
        self.app_page.update()

    def filtrar_garzones(self, e):
        query = self.tf_search_garzon.value.lower().strip()
        self.render_garzones_grid(query)
        self.app_page.update()

    def submit_search_garzon(self, e=None):
        query = self.tf_search_garzon.value.lower().strip() if self.tf_search_garzon.value else ""
        filtered = [
            g
            for g in self.garzones
            if not query
            or query in g.nombre.lower()
            or query in g.apellido.lower()
            or query in str(g.id)
        ]
        if len(filtered) == 1:
            self.seleccionar_garzon(filtered[0])

    def render_garzones_grid(self, filter_text=""):
        filtered = [
            g
            for g in self.garzones
            if not filter_text
            or filter_text in g.nombre.lower()
            or filter_text in g.apellido.lower()
            or filter_text in str(g.id)
        ]

        controls = []
        for g in filtered:
            is_selected = (
                self.garzon_actual and self.garzon_actual.id == g.id
            )
            controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=10,
                        width=210,
                        border_radius=8,
                        bgcolor=ft.Colors.DEEP_ORANGE_900
                        if is_selected
                        else ft.Colors.SURFACE_CONTAINER_HIGH,
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Icon(
                                            ft.Icons.PERSON,
                                            color=ft.Colors.WHITE
                                            if is_selected
                                            else ft.Colors.ORANGE_300,
                                        ),
                                        ft.Text(
                                            f"ID #{g.id}",
                                            size=11,
                                            color=ft.Colors.WHITE70,
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Text(
                                    f"{g.nombre} {g.apellido}",
                                    weight=ft.FontWeight.BOLD,
                                    size=14,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    f"RUT: {g.rut}",
                                    size=11,
                                    color=ft.Colors.GREY_400,
                                ),
                                ft.ElevatedButton(
                                    "Seleccionar"
                                    if not is_selected
                                    else "Seleccionado",
                                    icon=ft.Icons.CHECK if is_selected else None,
                                    style=ft.ButtonStyle(
                                        color=ft.Colors.WHITE,
                                        bgcolor={
                                            ft.ControlState.HOVERED: ft.Colors.GREEN_400,
                                            ft.ControlState.DEFAULT: ft.Colors.GREEN_600
                                            if is_selected
                                            else ft.Colors.ORANGE_700,
                                        },
                                    ),
                                    on_click=lambda e, garzon_obj=g: self.seleccionar_garzon(
                                        garzon_obj
                                    ),
                                ),
                            ],
                            spacing=6,
                        ),
                    )
                )
            )

        if not controls:
            controls.append(
                ft.Container(
                    padding=20,
                    content=ft.Text(
                        "No se encontraron garzones que coincidan con la búsqueda.",
                        color=ft.Colors.RED_400,
                    ),
                )
            )

        self.grid_garzones.controls = controls

    def seleccionar_garzon(self, garzon_obj):
        self.garzon_actual = garzon_obj
        self.dlg_garzon.open = False
        self.update_garzon_button_label()
        self.show_snack(
            f"Garzón seleccionado: {garzon_obj.nombre} {garzon_obj.apellido}"
        )
        self.app_page.update()

    def update_garzon_button_label(self):
        self.update_header_badge()
        if self.garzon_actual:
            self.btn_garzon_select.text = f"Garzón: {self.garzon_actual.nombre} {self.garzon_actual.apellido}"
            self.btn_garzon_select.icon = ft.Icons.CHECK_CIRCLE
            self.btn_garzon_select.style = ft.ButtonStyle(
                color=ft.Colors.WHITE, bgcolor=ft.Colors.GREY_800
            )
        else:
            self.btn_garzon_select.text = "Seleccionar Garzón (F2 / Click)"
            self.btn_garzon_select.icon = ft.Icons.PERSON_SEARCH
            self.btn_garzon_select.style = ft.ButtonStyle(
                color=ft.Colors.WHITE, bgcolor=ft.Colors.DEEP_ORANGE_600
            )
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    # --- Catálogo y Carrito de Compras ---

    def render_category_chips(self):
        chips = [
            ft.Chip(
                label=ft.Text("Todos"),
                selected=self.categoria_seleccionada_id is None,
                on_select=lambda e, cid=None: self.filter_category(cid),
            )
        ]
        for cat in self.categorias:
            chips.append(
                ft.Chip(
                    label=ft.Text(cat.nombre),
                    selected=self.categoria_seleccionada_id == cat.id,
                    on_select=lambda e, cid=cat.id: self.filter_category(cid),
                )
            )
        self.row_categories.controls = chips

    def filter_category(self, cat_id):
        self.categoria_seleccionada_id = cat_id
        self.render_category_chips()
        self.render_products_grid()
        self.app_page.update()

    def _build_product_card(self, prod):
        if prod.imagen_producto:
            img_widget = ft.Image(
                src=prod.imagen_producto,
                width=120,
                height=55,
                fit="cover",
                border_radius=4,
            )
        else:
            img_widget = ft.Icon(
                ft.Icons.RESTAURANT_MENU, size=24, color=ft.Colors.AMBER_400
            )

        return ft.GestureDetector(
            on_tap=lambda e, p=prod: self.add_to_cart(p),
            on_secondary_tap=lambda e, p=prod: self.modify_qty(p.id, -1),
            content=ft.Card(
                content=ft.Container(
                    padding=4,
                    width=135,
                    tooltip="Clic Izquierdo: +1 | Clic Derecho: -1",
                    content=ft.Column(
                        controls=[
                            img_widget,
                            ft.Text(
                                prod.nombre,
                                weight=ft.FontWeight.BOLD,
                                size=11,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Text(
                                f"${prod.precio_cliente:,}".replace(",", "."),
                                size=12,
                                color=ft.Colors.GREEN_400,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.ElevatedButton(
                                "Agregar",
                                icon=ft.Icons.ADD_SHOPPING_CART,
                                style=ft.ButtonStyle(
                                    color=ft.Colors.WHITE,
                                    bgcolor=ft.Colors.GREEN_700,
                                    padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                                ),
                                height=26,
                                on_click=lambda e, p=prod: self.add_to_cart(p),
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=2,
                    ),
                )
            ),
        )

    def render_products_grid(self):
        filtered = [
            p
            for p in self.productos
            if self.categoria_seleccionada_id is None
            or p.categoria.id == self.categoria_seleccionada_id
        ]

        if not filtered:
            self.catalog_listview.controls = [
                ft.Text("No hay productos disponibles.", color=ft.Colors.GREY_400)
            ]
            return

        if self.categoria_seleccionada_id is None:
            cats_dict = {c.id: c.nombre for c in self.categorias}
            grouped = {}
            for p in filtered:
                cid = p.categoria.id if (p.categoria and hasattr(p.categoria, "id")) else 0
                if cid not in grouped:
                    grouped[cid] = []
                grouped[cid].append(p)

            section_controls = []
            for cid, prods_in_cat in grouped.items():
                prods_in_cat.sort(key=lambda p: p.nombre.lower() if p.nombre else "")
                cat_name = cats_dict.get(
                    cid,
                    prods_in_cat[0].categoria.nombre
                    if (prods_in_cat and prods_in_cat[0].categoria)
                    else "Sin Categoría",
                )

                cards_row = ft.Row(
                    wrap=True,
                    spacing=12,
                    controls=[self._build_product_card(p) for p in prods_in_cat],
                )

                section_controls.append(
                    ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Icon(
                                        ft.Icons.CATEGORY_OUTLINED,
                                        size=18,
                                        color=ft.Colors.DEEP_ORANGE_400,
                                    ),
                                    ft.Text(
                                        cat_name,
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.DEEP_ORANGE_300,
                                    ),
                                    ft.Text(
                                        f"({len(prods_in_cat)})",
                                        size=12,
                                        color=ft.Colors.GREY_400,
                                    ),
                                ],
                                spacing=6,
                            ),
                            ft.Divider(height=1, color=ft.Colors.DEEP_ORANGE_400),
                            ft.Container(height=4),
                            cards_row,
                            ft.Container(height=12),
                        ],
                        spacing=4,
                    )
                )

            self.catalog_listview.controls = section_controls
        else:
            filtered.sort(key=lambda p: p.nombre.lower() if p.nombre else "")
            cards_row = ft.Row(
                wrap=True,
                spacing=12,
                controls=[self._build_product_card(p) for p in filtered],
            )
            self.catalog_listview.controls = [cards_row]

    def add_to_cart(self, producto):
        pid = producto.id
        if pid in self.carrito:
            self.carrito[pid]["cantidad"] += 1
        else:
            self.carrito[pid] = {"producto": producto, "cantidad": 1}
        self.update_cart_ui()
        if getattr(self, "cart_listview", None):
            try:
                self.cart_listview.scroll_to(offset=-1, duration=100)
            except Exception:
                pass
        self.app_page.update()

    def modify_qty(self, producto_id, delta):
        if producto_id in self.carrito:
            self.carrito[producto_id]["cantidad"] += delta
            if self.carrito[producto_id]["cantidad"] <= 0:
                del self.carrito[producto_id]
        self.update_cart_ui()
    def vaciar_carrito(self, e=None):
        self.carrito.clear()
        self.auto_propina_10 = False
        self.tf_propina.value = "0"
        self.tf_monto_recibido.value = ""
        self.update_cart_ui()
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def update_cart_ui(self):
        cart_rows = []
        tot_cliente = 0
        tot_garzon = 0
        tot_articulos = 0

        for pid, item in self.carrito.items():
            prod = item["producto"]
            cant = item["cantidad"]
            tot_articulos += cant

            sub_cliente = prod.precio_cliente * cant
            sub_garzon = (prod.precio_cliente - prod.precio_garzon) * cant

            tot_cliente += sub_cliente
            tot_garzon += sub_garzon

            cart_rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(
                            ft.Text(
                                prod.nombre,
                                size=12,
                                weight=ft.FontWeight.W_500,
                            )
                        ),
                        ft.DataCell(
                            ft.Row(
                                controls=[
                                    ft.IconButton(
                                        ft.Icons.REMOVE,
                                        icon_size=14,
                                        on_click=lambda e, p_id=pid: self.modify_qty(
                                            p_id, -1
                                        ),
                                    ),
                                    ft.Text(
                                        str(cant), weight=ft.FontWeight.BOLD
                                    ),
                                    ft.IconButton(
                                        ft.Icons.ADD,
                                        icon_size=14,
                                        on_click=lambda e, p_id=pid: self.modify_qty(
                                            p_id, 1
                                        ),
                                    ),
                                ],
                                spacing=2,
                            )
                        ),
                        ft.DataCell(
                            ft.Text(
                                f"${sub_cliente:,}".replace(",", "."), size=12
                            )
                        ),
                    ]
                )
            )

        self.table_cart.rows = cart_rows
        if getattr(self, "lbl_cart_count_text", None):
            self.lbl_cart_count_text.value = str(tot_articulos)

        if getattr(self, "cart_listview", None):
            try:
                self.cart_listview.scroll_to(offset=-1, duration=100)
            except Exception:
                pass

        if getattr(self, "auto_propina_10", False):
            if self.carrito:
                propina_10 = round(tot_cliente * 0.10)
                self.tf_propina.value = f"{propina_10:,}".replace(",", ".")
            else:
                self.auto_propina_10 = False
                self.tf_propina.value = "0"

        if getattr(self, "btn_propina_10", None):
            if getattr(self, "auto_propina_10", False):
                self.btn_propina_10.style.bgcolor = ft.Colors.GREEN_600
                self.btn_propina_10.icon = ft.Icons.CHECK
            else:
                self.btn_propina_10.style.bgcolor = ft.Colors.AMBER_800
                self.btn_propina_10.icon = ft.Icons.PERCENT

        propina_val = 0
        try:
            digits = "".join(ch for ch in (self.tf_propina.value or "") if ch.isdigit())
            propina_val = int(digits) if digits else 0
        except ValueError:
            pass

        tot_final_cliente = tot_cliente + propina_val
        tot_final_garzon = tot_garzon + propina_val

        self.lbl_total_cliente.value = f"${tot_final_cliente:,}".replace(
            ",", "."
        )
        self.lbl_total_garzon.value = f"${tot_final_garzon:,}".replace(
            ",", "."
        )
        self.on_monto_recibido_changed()

    def render_metodos_pago_buttons(self):
        btn_controls = []
        for m in self.metodos_pago:
            is_selected = (
                getattr(self, "metodo_pago_seleccionado_id", None) == m.id
            )
            btn_controls.append(
                ft.ElevatedButton(
                    m.nombre,
                    icon=ft.Icons.CHECK if is_selected else None,
                    height=30,
                    style=ft.ButtonStyle(
                        color=ft.Colors.WHITE,
                        bgcolor=ft.Colors.GREEN_600
                        if is_selected
                        else ft.Colors.GREY_800,
                    ),
                    on_click=lambda e, m_id=m.id: self.seleccionar_metodo_pago(m_id),
                )
            )
        self.row_metodos_pago.controls = btn_controls

    def seleccionar_metodo_pago(self, metodo_id):
        self.metodo_pago_seleccionado_id = metodo_id
        self.render_metodos_pago_buttons()
        self.on_metodo_changed()
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def get_selected_metodo_pago(self):
        if not getattr(self, "metodo_pago_seleccionado_id", None):
            return None
        for m in self.metodos_pago:
            if m.id == self.metodo_pago_seleccionado_id:
                return m
        return None

    def on_metodo_changed(self, e=None):
        metodo = self.get_selected_metodo_pago()
        if metodo and metodo.permite_vuelto:
            self.container_vuelto.visible = True
            self.on_monto_recibido_changed()
        else:
            self.container_vuelto.visible = False
            self.tf_monto_recibido.value = ""
            self.lbl_vuelto.value = "$0"
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def get_cart_total(self):
        tot_cliente = sum(
            item["producto"].precio_cliente * item["cantidad"]
            for item in self.carrito.values()
        )
        propina_val = 0
        try:
            digits = "".join(ch for ch in (self.tf_propina.value or "") if ch.isdigit())
            propina_val = int(digits) if digits else 0
        except ValueError:
            pass
        return tot_cliente + propina_val

    def on_monto_recibido_changed(self, e=None):
        total = self.get_cart_total()
        val_str = (self.tf_monto_recibido.value or "").strip()

        if "-" in val_str:
            self.tf_monto_recibido.value = ""
            val_str = ""
            self.show_snack("El monto de pago no puede ser un valor negativo", is_error=True)

        digits = "".join(ch for ch in val_str if ch.isdigit())
        recibido_val = 0
        if digits:
            recibido_val = int(digits)
            formatted = f"{recibido_val:,}".replace(",", ".")
            if self.tf_monto_recibido.value != formatted:
                self.tf_monto_recibido.value = formatted
        else:
            self.tf_monto_recibido.value = ""

        vuelto = max(0, recibido_val - total) if recibido_val > 0 else 0
        self.lbl_vuelto.value = f"${vuelto:,}".replace(",", ".")

        if getattr(self, "btn_exacto", None):
            if recibido_val > 0 and recibido_val == total:
                self.btn_exacto.style.bgcolor = ft.Colors.GREEN_600
                self.btn_exacto.icon = ft.Icons.CHECK
            else:
                self.btn_exacto.style.bgcolor = ft.Colors.BLUE_700
                self.btn_exacto.icon = None

    def modify_preset_bill(self, bill_val, is_add=True):
        if bill_val == "exacto":
            total = self.get_cart_total()
            new_val = total
        else:
            raw_str = self.tf_monto_recibido.value or ""
            digits = "".join(ch for ch in raw_str if ch.isdigit())
            current_val = int(digits) if digits else 0

            delta = int(bill_val)
            if is_add:
                new_val = current_val + delta
            else:
                new_val = max(0, current_val - delta)

        if new_val > 0:
            self.tf_monto_recibido.value = f"{new_val:,}".replace(",", ".")
        else:
            self.tf_monto_recibido.value = ""

        self.on_monto_recibido_changed()
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def calcular_propina_10(self, e=None):
        self.auto_propina_10 = not getattr(self, "auto_propina_10", False)
        if not self.auto_propina_10:
            self.tf_propina.value = "0"
        self.update_cart_ui()
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def on_propina_changed(self, e=None):
        self.auto_propina_10 = False
        val_str = (self.tf_propina.value or "").strip()
        if "-" in val_str:
            self.tf_propina.value = "0"
            self.show_snack("La propina no puede ser un valor negativo", is_error=True)
            val_str = "0"

        digits = "".join(ch for ch in val_str if ch.isdigit())
        if digits:
            val_int = int(digits)
            formatted = f"{val_int:,}".replace(",", ".")
            if self.tf_propina.value != formatted:
                self.tf_propina.value = formatted
        else:
            self.tf_propina.value = "0"

        self.update_cart_ui()
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def procesar_venta(self, e):
        if not self.caja_local:
            try:
                self.caja_local = venta_se.obtener_caja_local()
            except Exception:
                pass

        if not self.caja_local:
            self.show_snack("No se ha asignado una caja a este equipo. Vincule una caja en Configuración.", is_error=True)
            return

        if not self.caja_local.activo:
            self.show_snack(f"La Caja N° {self.caja_local.id} está inactiva. Contacte al administrador.", is_error=True)
            return

        if not self.cajero_actual:
            self.show_snack("Debe ingresar un RUT de cajero para procesar ventas", is_error=True)
            self.mostrar_modal_login_cajero()
            return

        if not self.garzon_actual:
            self.show_snack("Debe seleccionar un garzón antes de registrar la venta", is_error=True)
            self.abrir_modal_garzon()
            return

        if not self.carrito:
            self.show_snack("El carrito está vacío. Agregue productos para realizar la venta.", is_error=True)
            return

        if not self.get_selected_metodo_pago():
            self.show_snack("Seleccione un método de pago", is_error=True)
            return

        propina_val = 0
        try:
            digits = "".join(ch for ch in (self.tf_propina.value or "") if ch.isdigit())
            propina_val = int(digits) if digits else 0
        except ValueError:
            pass

        metodo = self.get_selected_metodo_pago()
        monto_recibido_val = 0
        vuelto_val = 0

        if metodo and metodo.permite_vuelto:
            try:
                digits = "".join(ch for ch in (self.tf_monto_recibido.value or "") if ch.isdigit())
                monto_recibido_val = int(digits) if digits else 0
            except ValueError:
                pass

            total_venta = self.get_cart_total()
            if monto_recibido_val < total_venta:
                self.show_snack(
                    f"El monto recibido (${monto_recibido_val:,}) es menor al total de la venta (${total_venta:,})".replace(",", "."),
                    is_error=True,
                )
                return
            vuelto_val = monto_recibido_val - total_venta

        lineas_create = [
            LineaVentaCreateDTO(producto_id=pid, cantidad=item["cantidad"])
            for pid, item in self.carrito.items()
        ]

        caja_num = self.caja_local.id if self.caja_local else 1

        v_data = VentaCreateDTO(
            numero_caja=caja_num,
            cajero_id=self.cajero_actual.id,
            garzon_id=self.garzon_actual.id,
            metodo_pago_id=metodo.id,
            propina=propina_val,
            monto_recibido=monto_recibido_val,
            vuelto=vuelto_val,
            lineas=lineas_create,
        )

        try:
            venta_creada = venta_se.crear_venta(v_data)
            venta_creada.monto_recibido = monto_recibido_val
            venta_creada.vuelto = vuelto_val

            # Intentar imprimir el ticket desde la vista POS
            try:
                impresora_se.imprimir_ticket_venta(venta_creada)
                self.show_snack(f"Venta N° {venta_creada.id} registrada e impresa exitosamente")
            except Exception as print_ex:
                self.show_snack(
                    f"Venta N° {venta_creada.id} registrada en BD (Aviso Impresora: {str(print_ex)})",
                    is_error=False,
                )

            self.carrito.clear()
            self.garzon_actual = None
            self.auto_propina_10 = False
            self.tf_propina.value = "0"
            self.tf_monto_recibido.value = ""
            self.update_cart_ui()
            self.update_garzon_button_label()
            self.app_page.update()
        except Exception as ex:
            self.show_snack(f"Error al registrar venta: {str(ex)}", is_error=True)

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    # --- Construcción de UI ---

    def init_ui(self):
        # Header Controls
        self.badge_caja = ft.Text(
            "Caja N° ...",
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ORANGE_300,
            size=12,
        )

        self.btn_cajero_status = ft.ElevatedButton(
            "Seleccionar Cajero",
            icon=ft.Icons.ACCOUNT_CIRCLE,
            height=32,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_700),
            on_click=self.mostrar_modal_login_cajero,
        )

        self.btn_garzon_select = ft.ElevatedButton(
            "Seleccionar Garzón (F2)",
            icon=ft.Icons.PERSON_SEARCH,
            height=32,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.DEEP_ORANGE_600),
            on_click=self.abrir_modal_garzon,
        )

        header_container = ft.Container(
            padding=6,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border_radius=6,
            content=ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.POINT_OF_SALE,
                        color=ft.Colors.DEEP_ORANGE_400,
                        size=22,
                    ),
                    self.badge_caja,
                    ft.Container(expand=True),
                    self.btn_cajero_status,
                    self.btn_garzon_select,
                ],
                spacing=8,
            ),
        )

        # Categorías y Grilla de Productos
        self.row_categories = ft.Row(wrap=True, spacing=4)
        self.catalog_listview = ft.ListView(expand=True, spacing=6)

        catalog_container = ft.Column(
            expand=True,
            controls=[
                self.row_categories,
                ft.Divider(height=6),
                ft.Container(
                    expand=True,
                    content=self.catalog_listview,
                ),
            ],
            spacing=4,
        )

        # Panel del Carrito de Venta
        self.table_cart = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Producto", size=11)),
                ft.DataColumn(ft.Text("Cant.", size=11)),
                ft.DataColumn(ft.Text("Subtotal", size=11)),
            ],
            expand=True,
            column_spacing=12,
        )

        self.cart_listview = ft.ListView(
            controls=[self.table_cart],
            expand=True,
            auto_scroll=True,
        )

        self.lbl_cart_count_text = ft.Text(
            "0",
            size=11,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.AMBER_300,
        )

        self.badge_cart_count = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.SHOPPING_CART, color=ft.Colors.AMBER_400, size=16),
                    self.lbl_cart_count_text,
                ],
                spacing=4,
            ),
            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border=ft.Border.all(1, ft.Colors.AMBER_400),
            tooltip="Cantidad de artículos en el detalle",
        )

        self.tf_propina = ft.TextField(
            label="Propina",
            value="0",
            keyboard_type=ft.KeyboardType.NUMBER,
            width=100,
            height=32,
            content_padding=6,
            text_align=ft.TextAlign.RIGHT,
            prefix=ft.Text("$ "),
            on_change=self.on_propina_changed,
        )

        self.btn_propina_10 = ft.ElevatedButton(
            "+ 10%",
            icon=ft.Icons.PERCENT,
            height=32,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.AMBER_800),
            on_click=self.calcular_propina_10,
        )

        row_propina = ft.Row(
            controls=[
                self.btn_propina_10,
                self.tf_propina,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        self.metodo_pago_seleccionado_id = None
        self.row_metodos_pago = ft.Row(wrap=True, spacing=4)

        self.tf_monto_recibido = ft.TextField(
            label="Paga con",
            value="",
            keyboard_type=ft.KeyboardType.NUMBER,
            expand=True,
            height=32,
            content_padding=6,
            text_align=ft.TextAlign.RIGHT,
            prefix=ft.Text("$ "),
            on_change=self.on_monto_recibido_changed,
        )

        self.lbl_vuelto = ft.Text(
            "$0",
            size=16,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.GREEN_400,
        )

        def create_bill_chip(label, value):
            return ft.GestureDetector(
                on_tap=lambda e, v=value: self.modify_preset_bill(v, is_add=True),
                on_secondary_tap=lambda e, v=value: self.modify_preset_bill(v, is_add=False),
                content=ft.Container(
                    content=ft.Text(label, size=10, weight=ft.FontWeight.BOLD),
                    padding=ft.Padding.symmetric(horizontal=6, vertical=3),
                    border_radius=4,
                    border=ft.Border.all(1, ft.Colors.BLUE_400),
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                ),
            )

        self.btn_exacto = ft.ElevatedButton(
            "Exacto",
            height=32,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_700),
            on_click=lambda e: self.modify_preset_bill("exacto"),
        )

        self.container_vuelto = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        self.btn_exacto,
                        self.tf_monto_recibido,
                    ],
                    spacing=6,
                ),
                ft.Row(
                    controls=[
                        ft.Text(
                            "Billetes (Izq: + | Der: -):",
                            size=10,
                            color=ft.Colors.GREY_400,
                        )
                    ]
                ),
                ft.Row(
                    controls=[
                        create_bill_chip("$1.000", 1000),
                        create_bill_chip("$2.000", 2000),
                        create_bill_chip("$5.000", 5000),
                        create_bill_chip("$10.000", 10000),
                        create_bill_chip("$20.000", 20000),
                    ],
                    wrap=True,
                    spacing=4,
                ),
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                    border_radius=6,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border=ft.Border.all(1, ft.Colors.GREEN_600),
                    content=ft.Row(
                        controls=[
                            ft.Text("Vuelto a entregar:", size=12, weight=ft.FontWeight.BOLD),
                            self.lbl_vuelto,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ),
            ],
            spacing=4,
            visible=False,
        )

        self.lbl_total_cliente = ft.Text(
            "$0", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400
        )
        self.lbl_total_garzon = ft.Text(
            "$0", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_400
        )

        container_total_cliente = ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=6),
            border_radius=6,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border=ft.Border.all(1, ft.Colors.GREEN_600),
            content=ft.Row(
                controls=[
                    ft.Text(
                        "Total a Pagar:",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                    ),
                    self.lbl_total_cliente,
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

        btn_procesar_venta = ft.ElevatedButton(
            "Procesar Venta",
            icon=ft.Icons.CHECK_CIRCLE_OUTLINE,
            expand=True,
            style=ft.ButtonStyle(
                color=ft.Colors.WHITE, bgcolor=ft.Colors.GREEN_600
            ),
            height=40,
            on_click=self.procesar_venta,
        )

        cart_panel = ft.Container(
            width=330,
            padding=6,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            border_radius=6,
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Text(
                                        "Detalle de la Venta",
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    self.badge_cart_count,
                                ],
                                spacing=6,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_SWEEP,
                                icon_color=ft.Colors.RED_400,
                                tooltip="Vaciar Detalle de Venta",
                                on_click=self.vaciar_carrito,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(
                        height=240,
                        content=self.cart_listview,
                    ),
                    row_propina,
                    ft.Divider(height=4),
                    container_total_cliente,
                    ft.Divider(height=4),
                    ft.Column(
                        controls=[
                            ft.Text("Método de Pago:", size=12, weight=ft.FontWeight.BOLD),
                            self.row_metodos_pago,
                        ],
                        spacing=3,
                    ),
                    self.container_vuelto,
                    ft.Row(
                        controls=[
                            btn_procesar_venta,
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
                spacing=4,
            ),
        )

        # Modal Autenticación / Selección Rápida de Cajero
        self.tf_search_cajero = ft.TextField(
            label="Buscar Cajero por Nombre o ID...",
            prefix_icon=ft.Icons.SEARCH,
            autofocus=True,
            height=38,
            content_padding=8,
            on_change=self.filtrar_cajeros,
            on_submit=self.submit_search_cajero,
        )

        self.grid_cajeros = ft.Row(wrap=True, spacing=8)

        self.dlg_cajero = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.ACCOUNT_CIRCLE, color=ft.Colors.BLUE_400),
                    ft.Text(
                        "Selección de Cajero",
                        weight=ft.FontWeight.BOLD,
                        size=15,
                    ),
                    ft.Container(expand=True),
                    ft.IconButton(
                        ft.Icons.CLOSE,
                        on_click=lambda e: (setattr(self.dlg_cajero, "open", False), self.app_page.update()),
                    ),
                ]
            ),
            content=ft.Container(
                width=780,
                height=430,
                padding=8,
                content=ft.Column(
                    controls=[
                        self.tf_search_cajero,
                        ft.Divider(height=4),
                        ft.Container(
                            expand=True,
                            content=ft.ListView(controls=[self.grid_cajeros]),
                        ),
                    ],
                    spacing=8,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cerrar",
                    on_click=lambda e: (setattr(self.dlg_cajero, "open", False), self.app_page.update()),
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        # Modal Búsqueda Rápida Garzón (>80 garzones)
        self.tf_search_garzon = ft.TextField(
            label="Buscar Garzón por Nombre o ID...",
            prefix_icon=ft.Icons.SEARCH,
            autofocus=True,
            height=38,
            content_padding=8,
            on_change=self.filtrar_garzones,
            on_submit=self.submit_search_garzon,
        )

        self.grid_garzones = ft.Row(wrap=True, spacing=8)

        self.dlg_garzon = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.PERSON_SEARCH, color=ft.Colors.DEEP_ORANGE_400),
                    ft.Text(
                        "Selección Rápida de Garzón",
                        weight=ft.FontWeight.BOLD,
                        size=15,
                    ),
                    ft.Container(expand=True),
                    ft.IconButton(
                        ft.Icons.CLOSE,
                        on_click=lambda e: (setattr(self.dlg_garzon, "open", False), self.app_page.update()),
                    ),
                ]
            ),
            content=ft.Container(
                width=780,
                height=430,
                padding=8,
                content=ft.Column(
                    controls=[
                        self.tf_search_garzon,
                        ft.Divider(height=4),
                        ft.Container(
                            expand=True,
                            content=ft.ListView(controls=[self.grid_garzones]),
                        ),
                    ],
                    spacing=8,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cerrar",
                    on_click=lambda e: (setattr(self.dlg_garzon, "open", False), self.app_page.update()),
                )
            ],
        )

        # Registrar eventos de teclado: F2 para modal de garzones, Escape para cerrar modales
        def on_page_keyboard(e: ft.KeyboardEvent):
            if e.key == "F2":
                self.abrir_modal_garzon()
            elif e.key in ("Escape", "Esc"):
                closed = False
                if getattr(self, "dlg_cajero", None) and self.dlg_cajero.open:
                    self.dlg_cajero.open = False
                    closed = True
                if getattr(self, "dlg_garzon", None) and self.dlg_garzon.open:
                    self.dlg_garzon.open = False
                    closed = True
                if closed and hasattr(self, "app_page") and self.app_page:
                    self.app_page.update()

        if hasattr(self.app_page, "on_keyboard_event"):
            self.app_page.on_keyboard_event = on_page_keyboard

        # Registrar diálogos en el overlay de la página
        if hasattr(self.app_page, "overlay"):
            self.app_page.overlay.extend([self.dlg_cajero, self.dlg_garzon])

        # Ensamblado principal de la vista
        self.content = ft.Column(
            expand=True,
            controls=[
                header_container,
                ft.Row(
                    expand=True,
                    controls=[catalog_container, cart_panel],
                    spacing=12,
                ),
            ],
        )
