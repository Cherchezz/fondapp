import flet as ft

from app.dto.cajaDTO import CajaCreateDTO, CajaUpdateDTO
import app.services.venta_se as venta_se
from app.utils.serial_machine import obtener_id_machine


class SettingView(ft.Container):
    """Vista de configuración modular para la administración del sistema FondaApp."""

    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page
        self.caja_edit_id = None
        self.metodo_edit_id = None
        self.init_ui()

    def load_data(self):
        self.refresh_cajas()
        self.refresh_machine_info()
        self.refresh_metodos_pago()

    def refresh_machine_info(self):
        machine_id = obtener_id_machine()
        if machine_id:
            self.lbl_machine_id.value = machine_id
            self.lbl_machine_id.color = ft.Colors.GREEN_400
        else:
            self.lbl_machine_id.value = "No detectado (/etc/machine-id no disponible)"
            self.lbl_machine_id.color = ft.Colors.ORANGE_400
        self.app_page.update()

    def refresh_cajas(self):
        cajas = venta_se.listar_cajas(solo_activas=False)
        rows = []

        for c in cajas:
            machine_text = c.id_machine if c.id_machine else "(Sin serial asignado)"

            switch_estado = ft.Switch(
                value=c.activo,
                on_change=lambda e, cid=c.id, current=c.activo: self.toggle_caja(cid, not current),
            )

            btn_edit = ft.IconButton(
                ft.Icons.EDIT,
                icon_color=ft.Colors.BLUE_400,
                tooltip="Editar Caja",
                on_click=lambda e, caja_dto=c: self.preparar_edicion_caja(caja_dto),
            )

            btn_delete = ft.IconButton(
                ft.Icons.DELETE,
                icon_color=ft.Colors.RED_400,
                tooltip="Eliminar Caja",
                on_click=lambda e, cid=c.id: self.eliminar_caja(cid),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"Caja {c.id}", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(machine_text, size=12, font_family="monospace")),
                        ft.DataCell(
                            ft.Container(
                                padding=ft.Padding(8, 4, 8, 4),
                                bgcolor=ft.Colors.GREEN_900 if c.activo else ft.Colors.RED_900,
                                border_radius=4,
                                content=ft.Text("ACTIVA" if c.activo else "INACTIVA", size=11, weight=ft.FontWeight.BOLD),
                            )
                        ),
                        ft.DataCell(switch_estado),
                        ft.DataCell(
                            ft.Row(
                                controls=[btn_edit, btn_delete],
                                spacing=4,
                            )
                        ),
                    ]
                )
            )

        self.table_cajas.rows = rows
        self.app_page.update()

    def refresh_metodos_pago(self):
        metodos = venta_se.listar_metodos_pago()
        rows = []

        for m in metodos:
            btn_edit = ft.IconButton(
                ft.Icons.EDIT,
                icon_color=ft.Colors.BLUE_400,
                tooltip="Editar Método",
                on_click=lambda e, metodo_dto=m: self.preparar_edicion_metodo(metodo_dto),
            )

            btn_delete = ft.IconButton(
                ft.Icons.DELETE,
                icon_color=ft.Colors.RED_400,
                tooltip="Eliminar Método",
                on_click=lambda e, mid=m.id: self.eliminar_metodo(mid),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"#{m.id}", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(m.nombre, weight=ft.FontWeight.W_500)),
                        ft.DataCell(
                            ft.Container(
                                padding=ft.Padding(8, 4, 8, 4),
                                bgcolor=ft.Colors.GREEN_900 if m.permite_vuelto else ft.Colors.GREY_800,
                                border_radius=4,
                                content=ft.Text(
                                    "SÍ (Calcula Vuelto)" if m.permite_vuelto else "NO (Monto Fijo)",
                                    size=11,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            )
                        ),
                        ft.DataCell(
                            ft.Row(
                                controls=[btn_edit, btn_delete],
                                spacing=4,
                            )
                        ),
                    ]
                )
            )

        self.table_metodos.rows = rows
        self.app_page.update()

    def vincular_caja_local(self, e):
        try:
            caja = venta_se.obtener_o_crear_caja_local()
            self.show_snack(f"Caja {caja.id} vinculada exitosamente con el serial local")
            self.refresh_machine_info()
            self.refresh_cajas()
        except Exception as ex:
            self.show_snack(f"Error al vincular caja local: {str(ex)}", is_error=True)

    def guardar_caja(self, e):
        caja_id_str = self.tf_caja_id.value.strip()
        machine_id_str = self.tf_machine_id.value.strip() or None
        activo_val = self.sw_caja_activo.value

        try:
            if self.caja_edit_id is not None:
                # Edición
                venta_se.actualizar_caja(
                    self.caja_edit_id,
                    CajaUpdateDTO(
                        id_machine=machine_id_str,
                        activo=activo_val,
                    ),
                )
                self.show_snack(f"Caja {self.caja_edit_id} actualizada correctamente")
            else:
                # Creación
                c_id = int(caja_id_str) if caja_id_str else None
                nueva = venta_se.crear_caja(
                    CajaCreateDTO(
                        id=c_id,
                        id_machine=machine_id_str,
                        activo=activo_val,
                    )
                )
                self.show_snack(f"Caja {nueva.id} registrada con éxito")

            self.limpiar_form_caja()
            self.refresh_cajas()
        except Exception as ex:
            self.show_snack(f"Error al guardar caja: {str(ex)}", is_error=True)

    def preparar_edicion_caja(self, caja):
        self.caja_edit_id = caja.id
        self.tf_caja_id.value = str(caja.id)
        self.tf_caja_id.disabled = True
        self.tf_machine_id.value = caja.id_machine or ""
        self.sw_caja_activo.value = caja.activo
        self.btn_guardar_caja.text = "Guardar Cambios"
        self.btn_guardar_caja.icon = ft.Icons.SAVE
        self.btn_cancelar_caja.visible = True
        self.app_page.update()

    def limpiar_form_caja(self, e=None):
        self.caja_edit_id = None
        self.tf_caja_id.value = ""
        self.tf_caja_id.disabled = False
        self.tf_machine_id.value = ""
        self.sw_caja_activo.value = True
        self.btn_guardar_caja.text = "Registrar Caja"
        self.btn_guardar_caja.icon = ft.Icons.ADD
        self.btn_cancelar_caja.visible = False
        self.app_page.update()

    def toggle_caja(self, caja_id, nuevo_estado):
        try:
            venta_se.actualizar_caja(caja_id, CajaUpdateDTO(activo=nuevo_estado))
            self.show_snack(f"Estado de Caja {caja_id} actualizado")
            self.refresh_cajas()
        except Exception as ex:
            self.show_snack(f"Error al actualizar estado: {str(ex)}", is_error=True)

    def eliminar_caja(self, caja_id):
        try:
            eliminada_fisica = venta_se.eliminar_caja(caja_id)
            if eliminada_fisica:
                self.show_snack(f"Caja {caja_id} eliminada")
            else:
                self.show_snack(f"Caja {caja_id} desactivada por tener ventas asociadas", is_error=False)
            self.refresh_cajas()
        except Exception as ex:
            self.show_snack(f"Error al eliminar caja: {str(ex)}", is_error=True)

    # --- CRUD Métodos de Pago ---

    def guardar_metodo(self, e):
        nombre_str = self.tf_metodo_nombre.value.strip()
        permite_vuelto_val = self.sw_metodo_permite_vuelto.value

        if not nombre_str:
            self.show_snack("Ingrese un nombre para el método de pago", is_error=True)
            return

        try:
            if self.metodo_edit_id is not None:
                venta_se.actualizar_metodo_pago(
                    self.metodo_edit_id,
                    venta_se.MetodoPagoUpdateDTO(
                        nombre=nombre_str,
                        permite_vuelto=permite_vuelto_val,
                    ),
                )
                self.show_snack(f"Método de pago '{nombre_str}' actualizado con éxito")
            else:
                nueva = venta_se.crear_metodo_pago(
                    venta_se.MetodoPagoCreateDTO(
                        nombre=nombre_str,
                        permite_vuelto=permite_vuelto_val,
                    )
                )
                self.show_snack(f"Método de pago '{nueva.nombre}' registrado correctamente")

            self.limpiar_form_metodo()
            self.refresh_metodos_pago()
        except Exception as ex:
            self.show_snack(f"Error al guardar método de pago: {str(ex)}", is_error=True)

    def preparar_edicion_metodo(self, metodo_dto):
        self.metodo_edit_id = metodo_dto.id
        self.tf_metodo_nombre.value = metodo_dto.nombre
        self.sw_metodo_permite_vuelto.value = metodo_dto.permite_vuelto
        self.btn_guardar_metodo.text = "Guardar Cambios"
        self.btn_guardar_metodo.icon = ft.Icons.SAVE
        self.btn_cancelar_metodo.visible = True
        self.app_page.update()

    def limpiar_form_metodo(self, e=None):
        self.metodo_edit_id = None
        self.tf_metodo_nombre.value = ""
        self.sw_metodo_permite_vuelto.value = False
        self.btn_guardar_metodo.text = "Registrar Método"
        self.btn_guardar_metodo.icon = ft.Icons.ADD
        self.btn_cancelar_metodo.visible = False
        self.app_page.update()

    def eliminar_metodo(self, metodo_id):
        try:
            venta_se.eliminar_metodo_pago(metodo_id)
            self.show_snack(f"Método de pago #{metodo_id} eliminado")
            self.refresh_metodos_pago()
        except Exception as ex:
            self.show_snack(f"Error al eliminar método de pago: {str(ex)}", is_error=True)

    def usar_local_machine_id(self, e):
        machine_id = obtener_id_machine()
        if machine_id:
            self.tf_machine_id.value = machine_id
            self.app_page.update()
        else:
            self.show_snack("No se pudo obtener el serial local del equipo", is_error=True)

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    def init_ui(self):
        # Información de la Máquina Local
        self.lbl_machine_id = ft.Text("Cargando...", weight=ft.FontWeight.BOLD, font_family="monospace")

        card_machine_info = ft.Card(
            content=ft.Container(
                padding=16,
                content=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.COMPUTER, color=ft.Colors.BLUE_400, size=32),
                        ft.Column(
                            controls=[
                                ft.Text("Serial de esta Máquina Host (/etc/machine-id):", size=12, color=ft.Colors.GREY_400),
                                self.lbl_machine_id,
                            ],
                            expand=True,
                        ),
                        ft.ElevatedButton(
                            "Vincular como Caja Local",
                            icon=ft.Icons.LINK,
                            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.GREEN_600),
                            on_click=self.vincular_caja_local,
                        ),
                    ]
                ),
            )
        )

        # Formulario de Registro / Edición de Caja
        self.tf_caja_id = ft.TextField(
            label="N° Caja (ID opcional)",
            hint_text="Ej: 1, 2...",
            width=160,
        )

        self.tf_machine_id = ft.TextField(
            label="ID Machine / Serial (opcional)",
            hint_text="Serial único de la máquina host",
            expand=True,
        )

        btn_usar_serial = ft.IconButton(
            ft.Icons.CONTENT_PASTE,
            icon_color=ft.Colors.BLUE_400,
            tooltip="Copiar Serial Local",
            on_click=self.usar_local_machine_id,
        )

        self.sw_caja_activo = ft.Switch(label="Activa", value=True)

        self.btn_guardar_caja = ft.ElevatedButton(
            "Registrar Caja",
            icon=ft.Icons.ADD,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.DEEP_ORANGE_600),
            on_click=self.guardar_caja,
        )

        self.btn_cancelar_caja = ft.TextButton(
            "Cancelar",
            visible=False,
            on_click=self.limpiar_form_caja,
        )

        card_form_caja = ft.Card(
            content=ft.Container(
                padding=16,
                content=ft.Column(
                    controls=[
                        ft.Text("Registrar / Editar Caja", size=15, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                self.tf_caja_id,
                                self.tf_machine_id,
                                btn_usar_serial,
                                self.sw_caja_activo,
                                self.btn_guardar_caja,
                                self.btn_cancelar_caja,
                            ],
                            spacing=12,
                        ),
                    ]
                ),
            )
        )

        # Tabla de Cajas
        self.table_cajas = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("N° Caja")),
                ft.DataColumn(ft.Text("ID Machine / Serial")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Activar/Desactivar")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            expand=True,
        )

        tab_cajas_content = ft.Container(
            padding=16,
            content=ft.Column(
                controls=[
                    card_machine_info,
                    ft.Divider(height=10),
                    card_form_caja,
                    ft.Divider(height=10),
                    ft.Text("Listado de Cajas Registradas", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_cajas])),
                ]
            ),
        )

        # Formulario y Tabla de Métodos de Pago
        self.tf_metodo_nombre = ft.TextField(
            label="Nombre del Método de Pago",
            hint_text="Ej: Efectivo, Débito, Junaeb...",
            expand=True,
        )

        self.sw_metodo_permite_vuelto = ft.Switch(
            label="Permite Vuelto (Efectivo)", value=False
        )

        self.btn_guardar_metodo = ft.ElevatedButton(
            "Registrar Método",
            icon=ft.Icons.ADD,
            style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_600),
            on_click=self.guardar_metodo,
        )

        self.btn_cancelar_metodo = ft.TextButton(
            "Cancelar",
            visible=False,
            on_click=self.limpiar_form_metodo,
        )

        card_form_metodo = ft.Card(
            content=ft.Container(
                padding=16,
                content=ft.Column(
                    controls=[
                        ft.Text("Registrar / Editar Método de Pago", size=15, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                self.tf_metodo_nombre,
                                self.sw_metodo_permite_vuelto,
                                self.btn_guardar_metodo,
                                self.btn_cancelar_metodo,
                            ],
                            spacing=12,
                        ),
                    ]
                ),
            )
        )

        self.table_metodos = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Nombre del Método")),
                ft.DataColumn(ft.Text("Permite Vuelto")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            expand=True,
        )

        tab_metodos_content = ft.Container(
            padding=16,
            content=ft.Column(
                controls=[
                    card_form_metodo,
                    ft.Divider(height=10),
                    ft.Text("Métodos de Pago Habilitados", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_metodos])),
                ]
            ),
        )

        # Tab General (Placeholder para futuras configuraciones)
        tab_general_content = ft.Container(
            padding=32,
            content=ft.Column(
                controls=[
                    ft.Icon(ft.Icons.CONSTRUCTION, size=48, color=ft.Colors.ORANGE_400),
                    ft.Text("Configuración General", size=18, weight=ft.FontWeight.BOLD),
                    ft.Text("Esta sección estará disponible para nuevas funcionalidades del sistema.", color=ft.Colors.GREY_400),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        self.tab_cajas_content = tab_cajas_content
        self.tab_metodos_content = tab_metodos_content
        self.tab_general_content = tab_general_content

        self.subview_container = ft.Container(
            expand=True,
            content=self.tab_cajas_content,
        )

        self.segmented_button = ft.SegmentedButton(
            selected=["cajas"],
            segments=[
                ft.Segment(
                    value="cajas",
                    label=ft.Text("Gestión de Cajas"),
                    icon=ft.Icon(ft.Icons.POINT_OF_SALE),
                ),
                ft.Segment(
                    value="metodos_pago",
                    label=ft.Text("Métodos de Pago"),
                    icon=ft.Icon(ft.Icons.PAYMENT),
                ),
                ft.Segment(
                    value="general",
                    label=ft.Text("General"),
                    icon=ft.Icon(ft.Icons.TUNE),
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
                            ft.Icon(ft.Icons.SETTINGS, color=ft.Colors.DEEP_ORANGE_400, size=22),
                            ft.Text("Configuración del Sistema", size=16, weight=ft.FontWeight.BOLD),
                            ft.Container(expand=True),
                            self.segmented_button,
                        ]
                    ),
                ),
                self.subview_container,
            ],
            spacing=6,
        )

    def on_subtab_changed(self, e):
        sel = e.control.selected
        val = sel[0] if isinstance(sel, list) else list(sel)[0]
        if val == "cajas":
            self.subview_container.content = self.tab_cajas_content
        elif val == "metodos_pago":
            self.subview_container.content = self.tab_metodos_content
            self.refresh_metodos_pago()
        else:
            self.subview_container.content = self.tab_general_content
        self.app_page.update()
