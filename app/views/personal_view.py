import flet as ft
from app.dto.cajeroDTO import CajeroCreateDTO, CajeroUpdateDTO
from app.dto.garzonDTO import GarzonCreateDTO, GarzonUpdateDTO
import app.services.cajero_se as cajero_se
import app.services.garzon_se as garzon_se


class PersonalView(ft.Container):
    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page

        # Estado de edición
        self.current_edit_garzon_id = None
        self.current_edit_cajero_id = None

        self.init_ui()

    def load_data(self):
        self.refresh_garzones()
        self.refresh_cajeros()

    def refresh_garzones(self):
        garzones = garzon_se.listar_garzones(solo_activos=False)
        rows = []
        for g in garzones:
            estado_switch = ft.Switch(
                value=g.activo,
                on_change=lambda e, gid=g.id, val=g.activo: self.toggle_garzon(gid, not val),
            )

            btn_edit = ft.IconButton(
                ft.Icons.EDIT_OUTLINED,
                icon_color=ft.Colors.BLUE_400,
                tooltip="Editar Garzón",
                on_click=lambda e, garzon_obj=g: self.open_edit_garzon_modal(garzon_obj),
            )
            btn_delete = ft.IconButton(
                ft.Icons.DELETE_OUTLINE,
                icon_color=ft.Colors.RED_400,
                tooltip="Eliminar Garzón",
                on_click=lambda e, gid=g.id: self.delete_garzon(gid),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(g.id))),
                        ft.DataCell(ft.Text(f"{g.nombre} {g.apellido}")),
                        ft.DataCell(ft.Text(g.rut)),
                        ft.DataCell(
                            ft.Container(
                                padding=ft.Padding(8, 4, 8, 4),
                                bgcolor=ft.Colors.GREEN_900 if g.activo else ft.Colors.RED_900,
                                border_radius=4,
                                content=ft.Text("ACTIVO" if g.activo else "INACTIVO", size=11, weight=ft.FontWeight.BOLD),
                            )
                        ),
                        ft.DataCell(estado_switch),
                        ft.DataCell(ft.Row(controls=[btn_edit, btn_delete], spacing=0)),
                    ]
                )
            )
        self.table_garzones.rows = rows
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def toggle_garzon(self, garzon_id, nuevo_estado):
        try:
            garzon_se.cambiar_estado_garzon(garzon_id, nuevo_estado)
            self.show_snack("Estado de garzón actualizado")
            self.refresh_garzones()
        except Exception as ex:
            self.show_snack(f"Error: {str(ex)}", is_error=True)

    def delete_garzon(self, garzon_id):
        try:
            garzon_se.eliminar_garzon(garzon_id)
            self.show_snack("Garzón eliminado correctamente")
            self.refresh_garzones()
        except Exception as ex:
            self.show_snack(f"Error: {str(ex)}", is_error=True)

    def add_garzon(self, e):
        nom = self.tf_g_nombre.value
        ape = self.tf_g_apellido.value
        rut = self.tf_g_rut.value

        if not nom or not ape or not rut:
            self.show_snack("Complete todos los campos del garzón", is_error=True)
            return

        try:
            garzon_se.crear_garzon(GarzonCreateDTO(nombre=nom, apellido=ape, rut=rut, activo=True))
            self.show_snack(f"Garzón {nom} {ape} registrado con éxito")
            self.tf_g_nombre.value = ""
            self.tf_g_apellido.value = ""
            self.tf_g_rut.value = ""
            self.refresh_garzones()
        except Exception as ex:
            self.show_snack(f"Error al registrar garzón: {str(ex)}", is_error=True)

    def open_edit_garzon_modal(self, g):
        self.current_edit_garzon_id = g.id
        self.tf_edit_g_nombre.value = g.nombre
        self.tf_edit_g_apellido.value = g.apellido
        self.tf_edit_g_rut.value = g.rut
        self.dlg_edit_garzon.open = True
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def save_edit_garzon(self, e):
        if not self.current_edit_garzon_id:
            return
        nom = self.tf_edit_g_nombre.value
        ape = self.tf_edit_g_apellido.value
        rut = self.tf_edit_g_rut.value

        if not nom or not ape or not rut:
            self.show_snack("Complete todos los campos del garzón", is_error=True)
            return

        try:
            garzon_se.actualizar_garzon(
                self.current_edit_garzon_id,
                GarzonUpdateDTO(nombre=nom, apellido=ape, rut=rut)
            )
            self.show_snack("Garzón actualizado con éxito")
            self.dlg_edit_garzon.open = False
            self.refresh_garzones()
        except Exception as ex:
            self.show_snack(f"Error al actualizar garzón: {str(ex)}", is_error=True)

    def refresh_cajeros(self):
        cajeros = cajero_se.listar_cajeros(solo_activos=False)
        rows = []
        for c in cajeros:
            estado_switch = ft.Switch(
                value=c.activo,
                on_change=lambda e, cid=c.id, val=c.activo: self.toggle_cajero(cid, not val),
            )

            btn_edit = ft.IconButton(
                ft.Icons.EDIT_OUTLINED,
                icon_color=ft.Colors.BLUE_400,
                tooltip="Editar Cajero",
                on_click=lambda e, cajero_obj=c: self.open_edit_cajero_modal(cajero_obj),
            )
            btn_delete = ft.IconButton(
                ft.Icons.DELETE_OUTLINE,
                icon_color=ft.Colors.RED_400,
                tooltip="Eliminar Cajero",
                on_click=lambda e, cid=c.id: self.delete_cajero(cid),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(c.id))),
                        ft.DataCell(ft.Text(f"{c.nombre} {c.apellido}")),
                        ft.DataCell(ft.Text(c.rut)),
                        ft.DataCell(
                            ft.Container(
                                padding=ft.Padding(8, 4, 8, 4),
                                bgcolor=ft.Colors.GREEN_900 if c.activo else ft.Colors.RED_900,
                                border_radius=4,
                                content=ft.Text("ACTIVO" if c.activo else "INACTIVO", size=11, weight=ft.FontWeight.BOLD),
                            )
                        ),
                        ft.DataCell(estado_switch),
                        ft.DataCell(ft.Row(controls=[btn_edit, btn_delete], spacing=0)),
                    ]
                )
            )
        self.table_cajeros.rows = rows
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def toggle_cajero(self, cajero_id, nuevo_estado):
        try:
            cajero_se.cambiar_estado_cajero(cajero_id, nuevo_estado)
            self.show_snack("Estado de cajero actualizado")
            self.refresh_cajeros()
        except Exception as ex:
            self.show_snack(f"Error: {str(ex)}", is_error=True)

    def delete_cajero(self, cajero_id):
        try:
            cajero_se.eliminar_cajero(cajero_id)
            self.show_snack("Cajero eliminado correctamente")
            self.refresh_cajeros()
        except Exception as ex:
            self.show_snack(f"Error: {str(ex)}", is_error=True)

    def add_cajero(self, e):
        nom = self.tf_c_nombre.value
        ape = self.tf_c_apellido.value
        rut = self.tf_c_rut.value

        if not nom or not ape or not rut:
            self.show_snack("Complete todos los campos del cajero", is_error=True)
            return

        try:
            cajero_se.crear_cajero(CajeroCreateDTO(nombre=nom, apellido=ape, rut=rut))
            self.show_snack(f"Cajero {nom} {ape} registrado con éxito")
            self.tf_c_nombre.value = ""
            self.tf_c_apellido.value = ""
            self.tf_c_rut.value = ""
            self.refresh_cajeros()
        except Exception as ex:
            self.show_snack(f"Error al registrar cajero: {str(ex)}", is_error=True)

    def open_edit_cajero_modal(self, c):
        self.current_edit_cajero_id = c.id
        self.tf_edit_c_nombre.value = c.nombre
        self.tf_edit_c_apellido.value = c.apellido
        self.tf_edit_c_rut.value = c.rut
        self.dlg_edit_cajero.open = True
        if hasattr(self, "app_page") and self.app_page:
            self.app_page.update()

    def save_edit_cajero(self, e):
        if not self.current_edit_cajero_id:
            return
        nom = self.tf_edit_c_nombre.value
        ape = self.tf_edit_c_apellido.value
        rut = self.tf_edit_c_rut.value

        if not nom or not ape or not rut:
            self.show_snack("Complete todos los campos del cajero", is_error=True)
            return

        try:
            cajero_se.actualizar_cajero(
                self.current_edit_cajero_id,
                CajeroUpdateDTO(nombre=nom, apellido=ape, rut=rut)
            )
            self.show_snack("Cajero actualizado con éxito")
            self.dlg_edit_cajero.open = False
            self.refresh_cajeros()
        except Exception as ex:
            self.show_snack(f"Error al actualizar cajero: {str(ex)}", is_error=True)

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    def init_ui(self):
        # --- Garzones UI ---
        self.tf_g_nombre = ft.TextField(label="Nombre", expand=True)
        self.tf_g_apellido = ft.TextField(label="Apellido", expand=True)
        self.tf_g_rut = ft.TextField(label="RUT (ej: 12.345.678-9)", expand=True)

        self.tf_edit_g_nombre = ft.TextField(label="Nombre", expand=True)
        self.tf_edit_g_apellido = ft.TextField(label="Apellido", expand=True)
        self.tf_edit_g_rut = ft.TextField(label="RUT (ej: 12.345.678-9)", expand=True)

        self.dlg_edit_garzon = ft.AlertDialog(
            modal=True,
            title=ft.Text("Editar Garzón", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=450,
                height=220,
                content=ft.Column(
                    controls=[
                        self.tf_edit_g_nombre,
                        self.tf_edit_g_apellido,
                        self.tf_edit_g_rut,
                    ],
                    spacing=10,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: (
                        setattr(self.dlg_edit_garzon, "open", False),
                        self.app_page.update(),
                    ),
                ),
                ft.ElevatedButton(
                    "Guardar Cambios",
                    icon=ft.Icons.SAVE,
                    style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_700),
                    on_click=self.save_edit_garzon,
                ),
            ],
        )

        self.table_garzones = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Nombre Completo")),
                ft.DataColumn(ft.Text("RUT")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Activar/Desactivar")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            expand=True,
        )

        tab_garzones_content = ft.Container(
            padding=16,
            content=ft.Column(
                controls=[
                    ft.Text("Registrar Nuevo Garzón", size=16, weight=ft.FontWeight.BOLD),
                    ft.Row(controls=[self.tf_g_nombre, self.tf_g_apellido, self.tf_g_rut]),
                    ft.ElevatedButton("Agregar Garzón", icon=ft.Icons.PERSON_ADD, on_click=self.add_garzon),
                    ft.Divider(height=20),
                    ft.Text("Listado de Garzones", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_garzones])),
                ]
            ),
        )

        # --- Cajeros UI ---
        self.tf_c_nombre = ft.TextField(label="Nombre", expand=True)
        self.tf_c_apellido = ft.TextField(label="Apellido", expand=True)
        self.tf_c_rut = ft.TextField(label="RUT (ej: 12.345.678-9)", expand=True)

        self.tf_edit_c_nombre = ft.TextField(label="Nombre", expand=True)
        self.tf_edit_c_apellido = ft.TextField(label="Apellido", expand=True)
        self.tf_edit_c_rut = ft.TextField(label="RUT (ej: 12.345.678-9)", expand=True)

        self.dlg_edit_cajero = ft.AlertDialog(
            modal=True,
            title=ft.Text("Editar Cajero", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=450,
                height=220,
                content=ft.Column(
                    controls=[
                        self.tf_edit_c_nombre,
                        self.tf_edit_c_apellido,
                        self.tf_edit_c_rut,
                    ],
                    spacing=10,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: (
                        setattr(self.dlg_edit_cajero, "open", False),
                        self.app_page.update(),
                    ),
                ),
                ft.ElevatedButton(
                    "Guardar Cambios",
                    icon=ft.Icons.SAVE,
                    style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE_700),
                    on_click=self.save_edit_cajero,
                ),
            ],
        )

        self.table_cajeros = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Nombre Completo")),
                ft.DataColumn(ft.Text("RUT")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Activar/Desactivar")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            expand=True,
        )

        tab_cajeros_content = ft.Container(
            padding=16,
            content=ft.Column(
                controls=[
                    ft.Text("Registrar Nuevo Cajero", size=16, weight=ft.FontWeight.BOLD),
                    ft.Row(controls=[self.tf_c_nombre, self.tf_c_apellido, self.tf_c_rut]),
                    ft.ElevatedButton("Agregar Cajero", icon=ft.Icons.PERSON_ADD_ALT_1, on_click=self.add_cajero),
                    ft.Divider(height=20),
                    ft.Text("Listado de Cajeros", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True, content=ft.ListView(controls=[self.table_cajeros])),
                ]
            ),
        )

        # Registrar diálogos en overlay
        if hasattr(self.app_page, "overlay"):
            self.app_page.overlay.extend([self.dlg_edit_garzon, self.dlg_edit_cajero])

        self.tab_garzones_content = tab_garzones_content
        self.tab_cajeros_content = tab_cajeros_content

        self.subview_container = ft.Container(
            expand=True,
            content=self.tab_garzones_content,
        )

        self.segmented_button = ft.SegmentedButton(
            selected=["garzones"],
            segments=[
                ft.Segment(value="garzones", label=ft.Text("Garzones"), icon=ft.Icon(ft.Icons.BADGE)),
                ft.Segment(value="cajeros", label=ft.Text("Cajeros"), icon=ft.Icon(ft.Icons.POINT_OF_SALE)),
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
                            ft.Icon(ft.Icons.PEOPLE_ALT, color=ft.Colors.DEEP_ORANGE_400, size=22),
                            ft.Text("Administración de Personal", size=16, weight=ft.FontWeight.BOLD),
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
        if val == "garzones":
            self.subview_container.content = self.tab_garzones_content
        else:
            self.subview_container.content = self.tab_cajeros_content
        self.app_page.update()
