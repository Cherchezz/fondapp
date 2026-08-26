import flet as ft
from app.dto.productoDTO import (
    CategoriaCreateDTO,
    CategoriaUpdateDTO,
    ProductoCreateDTO,
    ProductoUpdateDTO,
)
import app.services.producto_se as producto_se


class ProductosView(ft.Container):
    def __init__(self, page: ft.Page):
        super().__init__(expand=True)
        self.app_page = page
        
        # Estado local
        self.current_edit_product_id = None
        self.current_edit_category_id = None
        self.temp_image_path = None
        self.edit_temp_image_path = None
        self.edit_image_modified = False

        self.init_ui()

    # --- Cargar / Refrescar Datos ---

    def load_data(self):
        self.refresh_kpi()
        self.refresh_categorias()
        self.refresh_productos()

    def refresh_kpi(self):
        try:
            prods = producto_se.listar_productos()
            cats = producto_se.listar_categorias()

            total_prods = len(prods)
            total_cats = len(cats)
            avg_price = sum(p.precio_cliente for p in prods) / total_prods if total_prods > 0 else 0

            self.kpi_prods_val.value = str(total_prods)
            self.kpi_cats_val.value = str(total_cats)
            self.kpi_avg_val.value = f"${avg_price:,.0f}".replace(",", ".")
            self.app_page.update()
        except Exception as ex:
            print(f"Error al actualizar KPI: {ex}")

    def refresh_categorias(self):
        cats = producto_se.listar_categorias()
        prods = producto_se.listar_productos()

        # Conteo de productos por categoría
        prod_counts = {}
        for p in prods:
            cat_id = p.categoria.id
            prod_counts[cat_id] = prod_counts.get(cat_id, 0) + 1

        # Actualizar opciones en dropdowns (formulario nuevo prod, edit prod y filtro)
        cat_options = [ft.dropdown.Option(str(c.id), c.nombre) for c in cats]
        self.dd_new_p_cat.options = cat_options
        self.dd_edit_p_cat.options = cat_options

        if cats and not self.dd_new_p_cat.value:
            self.dd_new_p_cat.value = str(cats[0].id)

        filter_options = [ft.dropdown.Option("TODAS", "Todas las categorías")] + cat_options
        self.dd_filter_categoria.options = filter_options
        if not self.dd_filter_categoria.value:
            self.dd_filter_categoria.value = "TODAS"

        # Filtrar tabla categorías
        search_query = (self.tf_search_cat.value or "").strip().lower()
        rows = []
        for c in cats:
            if search_query and search_query not in c.nombre.lower():
                continue

            c_count = prod_counts.get(c.id, 0)
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(c.id), weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400)),
                        ft.DataCell(ft.Text(c.nombre, weight=ft.FontWeight.W_600, size=14)),
                        ft.DataCell(
                            ft.Chip(
                                label=ft.Text(f"{c_count} producto(s)", size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
                                bgcolor=ft.Colors.BLUE_900 if c_count > 0 else ft.Colors.SURFACE_CONTAINER_HIGH,
                            )
                        ),
                        ft.DataCell(
                            ft.Row(
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT_OUTLINED,
                                        icon_color=ft.Colors.BLUE_400,
                                        tooltip="Editar Categoría",
                                        on_click=lambda e, category=c: self.open_edit_category_modal(category),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        icon_color=ft.Colors.RED_400,
                                        tooltip="Eliminar Categoría",
                                        on_click=lambda e, category=c: self.confirm_delete_category(category),
                                    ),
                                ],
                                spacing=4,
                            )
                        ),
                    ]
                )
            )

        self.table_categorias.rows = rows
        self.app_page.update()

    def refresh_productos(self):
        cat_filter = self.dd_filter_categoria.value
        cat_id_param = int(cat_filter) if cat_filter and cat_filter != "TODAS" else None
        
        prods = producto_se.listar_productos(categoria_id=cat_id_param)
        search_query = (self.tf_search_prod.value or "").strip().lower()

        rows = []
        for p in prods:
            if search_query and search_query not in p.nombre.lower():
                continue

            if p.imagen_producto:
                img_control = ft.Container(
                    width=44,
                    height=44,
                    border_radius=8,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    content=ft.Image(
                        src=p.imagen_producto,
                        width=44,
                        height=44,
                        fit="cover",
                        error_content=ft.Icon(ft.Icons.IMAGE_NOT_SUPPORTED, size=24, color=ft.Colors.GREY_600),
                    ),
                )
            else:
                img_control = ft.Container(
                    width=44,
                    height=44,
                    border_radius=8,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    alignment=ft.Alignment(0, 0),
                    content=ft.Icon(ft.Icons.FASTFOOD_OUTLINED, size=22, color=ft.Colors.DEEP_ORANGE_300),
                )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(p.id), weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400)),
                        ft.DataCell(img_control),
                        ft.DataCell(
                            ft.Column(
                                controls=[
                                    ft.Text(p.nombre, weight=ft.FontWeight.W_600, size=14),
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=2,
                            )
                        ),
                        ft.DataCell(
                            ft.Chip(
                                label=ft.Text(p.categoria.nombre, size=12, color=ft.Colors.DEEP_ORANGE_200, weight=ft.FontWeight.W_600),
                                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                            )
                        ),
                        ft.DataCell(
                            ft.Text(
                                f"${p.precio_cliente:,}".replace(",", "."),
                                color=ft.Colors.GREEN_400,
                                weight=ft.FontWeight.BOLD,
                                size=14,
                            )
                        ),
                        ft.DataCell(
                            ft.Text(
                                f"${p.precio_garzon:,}".replace(",", "."),
                                color=ft.Colors.AMBER_400,
                                weight=ft.FontWeight.W_500,
                                size=13,
                            )
                        ),
                        ft.DataCell(
                            ft.Container(
                                padding=ft.Padding(8, 4, 8, 4),
                                bgcolor=ft.Colors.GREEN_900 if p.activo else ft.Colors.RED_900,
                                border_radius=4,
                                content=ft.Text("ACTIVO" if p.activo else "INACTIVO", size=11, weight=ft.FontWeight.BOLD),
                            )
                        ),
                        ft.DataCell(
                            ft.Switch(
                                value=p.activo,
                                on_change=lambda e, pid=p.id, val=p.activo: self.toggle_producto_estado(pid, not val),
                            )
                        ),
                        ft.DataCell(
                            ft.Row(
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT_OUTLINED,
                                        icon_color=ft.Colors.BLUE_400,
                                        tooltip="Editar Producto",
                                        on_click=lambda e, prod=p: self.open_edit_product_modal(prod),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        icon_color=ft.Colors.RED_400,
                                        tooltip="Eliminar Producto",
                                        on_click=lambda e, prod=p: self.confirm_delete_product(prod),
                                    ),
                                ],
                                spacing=4,
                            )
                        ),
                    ]
                )
            )

        self.table_productos.rows = rows
        self.app_page.update()

    # --- Modales y Operaciones de Categorías ---

    def open_new_category_modal(self, e=None):
        self.tf_new_cat_nombre.value = ""
        self.open_dialog(self.dlg_new_category)

    def save_new_category(self, e):
        nom = (self.tf_new_cat_nombre.value or "").strip()
        if not nom:
            self.show_snack("Ingrese el nombre de la categoría", is_error=True)
            return

        try:
            cat = producto_se.crear_categoria(CategoriaCreateDTO(nombre=nom))
            self.show_snack(f"Categoría '{cat.nombre}' creada con éxito")
            self.close_dialog(self.dlg_new_category)
            self.refresh_categorias()
            self.refresh_kpi()
        except Exception as ex:
            self.show_snack(f"Error al crear categoría: {str(ex)}", is_error=True)

    def open_edit_category_modal(self, category):
        self.current_edit_category_id = category.id
        self.tf_edit_cat_nombre.value = category.nombre
        self.open_dialog(self.dlg_edit_category)

    def save_edit_category(self, e):
        nom = (self.tf_edit_cat_nombre.value or "").strip()
        if not nom:
            self.show_snack("El nombre de la categoría no puede estar vacío", is_error=True)
            return

        try:
            cat_upd = producto_se.actualizar_categoria(
                self.current_edit_category_id,
                CategoriaUpdateDTO(nombre=nom),
            )
            if cat_upd:
                self.show_snack(f"Categoría '{cat_upd.nombre}' actualizada correctamente")
            self.close_dialog(self.dlg_edit_category)
            self.refresh_categorias()
            self.refresh_productos()
            self.refresh_kpi()
        except Exception as ex:
            self.show_snack(f"Error al actualizar categoría: {str(ex)}", is_error=True)

    def confirm_delete_category(self, category):
        self.category_to_delete = category
        self.txt_confirm_cat_msg.value = (
            f"¿Está seguro de eliminar la categoría '{category.nombre}'?\n"
            "Esta acción no se puede deshacer."
        )
        self.open_dialog(self.dlg_confirm_delete_cat)

    def execute_delete_category(self, e):
        try:
            if hasattr(self, "category_to_delete") and self.category_to_delete:
                producto_se.eliminar_categoria(self.category_to_delete.id)
                self.show_snack(f"Categoría '{self.category_to_delete.nombre}' eliminada con éxito")
                self.close_dialog(self.dlg_confirm_delete_cat)
                self.refresh_categorias()
                self.refresh_kpi()
        except Exception as ex:
            self.close_dialog(self.dlg_confirm_delete_cat)
            self.show_snack(f"Error: {str(ex)}", is_error=True)

    # --- Modales y Operaciones de Productos ---

    def open_new_product_modal(self, e=None):
        cats = producto_se.listar_categorias()
        if not cats:
            self.show_snack("Debe crear al menos una categoría antes de registrar un producto", is_error=True)
            return

        self.tf_new_p_nombre.value = ""
        self.tf_new_p_cliente.value = ""
        self.tf_new_p_garzon.value = ""
        self.temp_image_path = None
        self.txt_new_img_status.value = "Sin imagen elegida"
        self.img_new_preview.visible = False

        self.open_dialog(self.dlg_new_product)

    async def pick_new_product_image(self, e):
        try:
            files = await self.file_picker.pick_files(
                dialog_title="Seleccionar Imagen del Producto",
                file_type=ft.FilePickerFileType.IMAGE,
            )
            if files and len(files) > 0:
                self.temp_image_path = files[0].path
                self.txt_new_img_status.value = f"✓ {files[0].name}"
                self.img_new_preview.src = files[0].path
                self.img_new_preview.visible = True
            self.app_page.update()
        except Exception as ex:
            self.show_snack(f"Error al seleccionar imagen: {str(ex)}", is_error=True)

    def clear_new_product_image(self, e):
        self.temp_image_path = None
        self.txt_new_img_status.value = "Sin imagen elegida"
        self.img_new_preview.visible = False
        self.app_page.update()

    def save_new_product(self, e):
        nom = (self.tf_new_p_nombre.value or "").strip()
        pc = self.tf_new_p_cliente.value
        pg = self.tf_new_p_garzon.value
        cat_id = self.dd_new_p_cat.value

        if not nom or not pc or not pg or not cat_id:
            self.show_snack("Por favor complete todos los campos requeridos", is_error=True)
            return

        try:
            precio_cliente = int(pc)
            precio_garzon = int(pg)
            if precio_cliente <= 0 or precio_garzon <= 0:
                raise ValueError("Los precios deben ser mayores a 0")
        except ValueError:
            self.show_snack("Los precios deben ser números enteros válidos mayores a 0", is_error=True)
            return

        try:
            dto = ProductoCreateDTO(
                nombre=nom,
                precio_cliente=precio_cliente,
                precio_garzon=precio_garzon,
                categoria_id=int(cat_id),
                imagen_producto=self.temp_image_path,
            )
            prod = producto_se.crear_producto(dto)
            self.show_snack(f"Producto '{prod.nombre}' creado con éxito")
            self.close_dialog(self.dlg_new_product)
            self.refresh_productos()
            self.refresh_kpi()
        except Exception as ex:
            self.show_snack(f"Error al crear producto: {str(ex)}", is_error=True)

    def open_edit_product_modal(self, product):
        self.current_edit_product_id = product.id
        self.tf_edit_p_nombre.value = product.nombre
        self.tf_edit_p_cliente.value = str(product.precio_cliente)
        self.tf_edit_p_garzon.value = str(product.precio_garzon)
        self.dd_edit_p_cat.value = str(product.categoria.id)

        self.edit_temp_image_path = product.imagen_producto
        self.edit_image_modified = False

        if product.imagen_producto:
            self.img_edit_preview.src = product.imagen_producto
            self.img_edit_preview.visible = True
            self.txt_edit_img_status.value = "Imagen actual cargada"
        else:
            self.img_edit_preview.visible = False
            self.txt_edit_img_status.value = "Sin imagen"

        self.open_dialog(self.dlg_edit_product)

    async def pick_edit_product_image(self, e):
        try:
            files = await self.file_picker.pick_files(
                dialog_title="Cambiar Imagen del Producto",
                file_type=ft.FilePickerFileType.IMAGE,
            )
            if files and len(files) > 0:
                self.edit_temp_image_path = files[0].path
                self.edit_image_modified = True
                self.txt_edit_img_status.value = f"✓ {files[0].name}"
                self.img_edit_preview.src = files[0].path
                self.img_edit_preview.visible = True
            self.app_page.update()
        except Exception as ex:
            self.show_snack(f"Error al seleccionar imagen: {str(ex)}", is_error=True)

    def clear_edit_product_image(self, e):
        self.edit_temp_image_path = ""
        self.edit_image_modified = True
        self.txt_edit_img_status.value = "Imagen eliminada"
        self.img_edit_preview.visible = False
        self.app_page.update()

    def save_edit_product(self, e):
        nom = (self.tf_edit_p_nombre.value or "").strip()
        pc = self.tf_edit_p_cliente.value
        pg = self.tf_edit_p_garzon.value
        cat_id = self.dd_edit_p_cat.value

        if not nom or not pc or not pg or not cat_id:
            self.show_snack("Por favor complete todos los campos requeridos", is_error=True)
            return

        try:
            precio_cliente = int(pc)
            precio_garzon = int(pg)
            if precio_cliente <= 0 or precio_garzon <= 0:
                raise ValueError("Los precios deben ser mayores a 0")
        except ValueError:
            self.show_snack("Los precios deben ser números enteros válidos mayores a 0", is_error=True)
            return

        try:
            upd_data = ProductoUpdateDTO(
                nombre=nom,
                precio_cliente=precio_cliente,
                precio_garzon=precio_garzon,
                categoria_id=int(cat_id),
                imagen_producto=self.edit_temp_image_path if self.edit_image_modified else None,
            )
            prod = producto_se.actualizar_producto(self.current_edit_product_id, upd_data)
            if prod:
                self.show_snack(f"Producto '{prod.nombre}' actualizado con éxito")
            self.close_dialog(self.dlg_edit_product)
            self.refresh_productos()
            self.refresh_kpi()
        except Exception as ex:
            self.show_snack(f"Error al actualizar producto: {str(ex)}", is_error=True)

    def toggle_producto_estado(self, producto_id, nuevo_estado):
        try:
            producto_se.cambiar_estado_producto(producto_id, nuevo_estado)
            msg = "Producto activado en el POS" if nuevo_estado else "Producto desactivado del POS"
            self.show_snack(msg)
            self.refresh_productos()
            self.refresh_kpi()
        except Exception as ex:
            self.show_snack(f"Error: {str(ex)}", is_error=True)

    def confirm_delete_product(self, product):
        self.product_to_delete = product
        self.txt_confirm_prod_msg.value = (
            f"¿Está seguro de eliminar el producto '{product.nombre}'?\n"
            "Si el producto registra ventas pasadas, se desactivará automáticamente para conservar el historial."
        )
        self.open_dialog(self.dlg_confirm_delete_prod)

    def execute_delete_product(self, e):
        try:
            if hasattr(self, "product_to_delete") and self.product_to_delete:
                exito, es_fisico = producto_se.eliminar_producto(self.product_to_delete.id)
                self.close_dialog(self.dlg_confirm_delete_prod)
                if es_fisico:
                    self.show_snack(f"Producto '{self.product_to_delete.nombre}' eliminado permanentemente")
                else:
                    self.show_snack(
                        f"Producto '{self.product_to_delete.nombre}' desactivado (Soft Delete) para conservar el historial de ventas"
                    )
                self.refresh_productos()
                self.refresh_kpi()
        except Exception as ex:
            self.close_dialog(self.dlg_confirm_delete_prod)
            self.show_snack(f"Error: {str(ex)}", is_error=True)

    # --- Utilitarios ---

    def open_dialog(self, dialog):
        if dialog not in self.app_page.overlay:
            self.app_page.overlay.append(dialog)
        dialog.open = True
        self.app_page.update()

    def close_dialog(self, dialog):
        dialog.open = False
        self.app_page.update()

    def show_snack(self, message, is_error=False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
            bgcolor=ft.Colors.RED_600 if is_error else ft.Colors.GREEN_600,
            show_close_icon=True,
        )
        self.app_page.overlay.append(snack)
        snack.open = True
        self.app_page.update()

    # --- Construcción de la Interfaz ---

    def init_ui(self):
        # FilePicker setup
        self.file_picker = ft.FilePicker()
        if hasattr(self.app_page, "services") and self.file_picker not in self.app_page.services:
            self.app_page.services.append(self.file_picker)
        elif self.file_picker not in self.app_page.overlay:
            self.app_page.overlay.append(self.file_picker)

        # 1. Header con Resumen KPI
        self.kpi_prods_val = ft.Text("0", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.DEEP_ORANGE_300)
        self.kpi_cats_val = ft.Text("0", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_300)
        self.kpi_avg_val = ft.Text("$0", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_300)

        card_kpi_prods = ft.Container(
            expand=True,
            padding=14,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border_radius=10,
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.SHOPPING_BAG_OUTLINED, color=ft.Colors.DEEP_ORANGE_400, size=32),
                    ft.Column(
                        controls=[
                            ft.Text("Productos Totales", size=12, color=ft.Colors.GREY_400),
                            self.kpi_prods_val,
                        ],
                        spacing=0,
                    ),
                ]
            ),
        )

        card_kpi_cats = ft.Container(
            expand=True,
            padding=14,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border_radius=10,
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.CATEGORY_OUTLINED, color=ft.Colors.BLUE_400, size=32),
                    ft.Column(
                        controls=[
                            ft.Text("Categorías", size=12, color=ft.Colors.GREY_400),
                            self.kpi_cats_val,
                        ],
                        spacing=0,
                    ),
                ]
            ),
        )

        card_kpi_avg = ft.Container(
            expand=True,
            padding=14,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border_radius=10,
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.ATTACH_MONEY, color=ft.Colors.GREEN_400, size=32),
                    ft.Column(
                        controls=[
                            ft.Text("Precio Promedio", size=12, color=ft.Colors.GREY_400),
                            self.kpi_avg_val,
                        ],
                        spacing=0,
                    ),
                ]
            ),
        )

        header_container = ft.Container(
            padding=14,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            border_radius=12,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.INVENTORY_2_ROUNDED, color=ft.Colors.DEEP_ORANGE_400, size=30),
                            ft.Column(
                                controls=[
                                    ft.Text("Catálogo de Productos y Categorías", size=20, weight=ft.FontWeight.BOLD),
                                    ft.Text("Gestión integral CRUD de productos, categorías y comisiones", size=12, color=ft.Colors.GREY_400),
                                ],
                                spacing=2,
                            ),
                        ]
                    ),
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    ft.Row(controls=[card_kpi_prods, card_kpi_cats, card_kpi_avg], spacing=12),
                ]
            ),
        )

        # 2. Controls Tabla Productos
        self.tf_search_prod = ft.TextField(
            hint_text="Buscar producto por nombre...",
            prefix_icon=ft.Icons.SEARCH,
            width=280,
            height=42,
            content_padding=10,
            on_change=lambda e: self.refresh_productos(),
        )
        self.dd_filter_categoria = ft.Dropdown(
            label="Categoría",
            width=220,
            height=42,
            content_padding=10,
            on_select=lambda e: self.refresh_productos(),
        )

        self.table_productos = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Imagen")),
                ft.DataColumn(ft.Text("Nombre del Producto")),
                ft.DataColumn(ft.Text("Categoría")),
                ft.DataColumn(ft.Text("Precio Cliente")),
                ft.DataColumn(ft.Text("Precio Garzón (Base/Costo)")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Activar/Desactivar")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            expand=True,
        )

        tab_productos_view = ft.Container(
            padding=ft.Padding(0, 10, 0, 0),
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            self.tf_search_prod,
                            self.dd_filter_categoria,
                            ft.Container(expand=True),
                            ft.ElevatedButton(
                                "Nuevo Producto",
                                icon=ft.Icons.ADD_BOX_ROUNDED,
                                style=ft.ButtonStyle(
                                    bgcolor=ft.Colors.DEEP_ORANGE_600,
                                    color=ft.Colors.WHITE,
                                ),
                                on_click=self.open_new_product_modal,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(height=8),
                    ft.Container(
                        expand=True,
                        border=ft.Border.all(1, ft.Colors.SURFACE_CONTAINER_HIGHEST),
                        border_radius=8,
                        content=ft.ListView(controls=[self.table_productos], expand=True),
                    ),
                ],
                expand=True,
            ),
        )

        # 3. Controls Tabla Categorías
        self.tf_search_cat = ft.TextField(
            hint_text="Buscar categoría...",
            prefix_icon=ft.Icons.SEARCH,
            width=280,
            height=42,
            content_padding=10,
            on_change=lambda e: self.refresh_categorias(),
        )

        self.table_categorias = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Nombre de Categoría")),
                ft.DataColumn(ft.Text("Productos Asociados")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            expand=True,
        )

        tab_categorias_view = ft.Container(
            padding=ft.Padding(0, 10, 0, 0),
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            self.tf_search_cat,
                            ft.Container(expand=True),
                            ft.ElevatedButton(
                                "Nueva Categoría",
                                icon=ft.Icons.CATEGORY_ROUNDED,
                                style=ft.ButtonStyle(
                                    bgcolor=ft.Colors.BLUE_700,
                                    color=ft.Colors.WHITE,
                                ),
                                on_click=self.open_new_category_modal,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(height=8),
                    ft.Container(
                        expand=True,
                        border=ft.Border.all(1, ft.Colors.SURFACE_CONTAINER_HIGHEST),
                        border_radius=8,
                        content=ft.ListView(controls=[self.table_categorias], expand=True),
                    ),
                ],
                expand=True,
            ),
        )

        # 4. Segmented Tabs Container
        self.subview_container = ft.Container(expand=True, content=tab_productos_view)

        self.segmented_button = ft.SegmentedButton(
            selected=["productos"],
            segments=[
                ft.Segment(value="productos", label=ft.Text("Productos"), icon=ft.Icon(ft.Icons.RESTAURANT_MENU)),
                ft.Segment(value="categorias", label=ft.Text("Categorías"), icon=ft.Icon(ft.Icons.CATEGORY)),
            ],
            on_change=self.on_tab_changed,
        )

        self.tab_productos_view = tab_productos_view
        self.tab_categorias_view = tab_categorias_view

        # --- Modales / Diálogos Dialog Build ---

        # Diálogo Nueva Categoría
        self.tf_new_cat_nombre = ft.TextField(label="Nombre de Categoría", autofocus=True)
        self.dlg_new_category = ft.AlertDialog(
            title=ft.Text("Nueva Categoría"),
            content=ft.Container(width=400, content=self.tf_new_cat_nombre),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(self.dlg_new_category)),
                ft.ElevatedButton("Guardar", icon=ft.Icons.SAVE, on_click=self.save_new_category),
            ],
        )

        # Diálogo Editar Categoría
        self.tf_edit_cat_nombre = ft.TextField(label="Nombre de Categoría", autofocus=True)
        self.dlg_edit_category = ft.AlertDialog(
            title=ft.Text("Editar Categoría"),
            content=ft.Container(width=400, content=self.tf_edit_cat_nombre),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(self.dlg_edit_category)),
                ft.ElevatedButton("Actualizar", icon=ft.Icons.CHECK, on_click=self.save_edit_category),
            ],
        )

        # Diálogo Confirmar Borrar Categoría
        self.txt_confirm_cat_msg = ft.Text("", size=14)
        self.dlg_confirm_delete_cat = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=self.txt_confirm_cat_msg,
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(self.dlg_confirm_delete_cat)),
                ft.ElevatedButton(
                    "Eliminar",
                    icon=ft.Icons.DELETE_FOREVER,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE),
                    on_click=self.execute_delete_category,
                ),
            ],
        )

        # Diálogo Nuevo Producto
        self.tf_new_p_nombre = ft.TextField(label="Nombre del Producto", expand=True)
        self.dd_new_p_cat = ft.Dropdown(label="Categoría", width=200)
        self.tf_new_p_cliente = ft.TextField(label="Precio Cliente ($)", width=150, keyboard_type=ft.KeyboardType.NUMBER)
        self.tf_new_p_garzon = ft.TextField(label="Precio Garzón ($)", width=150, keyboard_type=ft.KeyboardType.NUMBER)

        self.txt_new_img_status = ft.Text("Sin imagen elegida", size=12, color=ft.Colors.GREY_400)
        self.img_new_preview = ft.Image(src="", width=60, height=60, fit="cover", border_radius=6, visible=False)

        self.dlg_new_product = ft.AlertDialog(
            title=ft.Text("Nuevo Producto"),
            content=ft.Container(
                width=520,
                content=ft.Column(
                    controls=[
                        ft.Row(controls=[self.tf_new_p_nombre, self.dd_new_p_cat]),
                        ft.Row(controls=[self.tf_new_p_cliente, self.tf_new_p_garzon]),
                        ft.Divider(),
                        ft.Row(
                            controls=[
                                ft.OutlinedButton("Seleccionar Imagen", icon=ft.Icons.IMAGE_SEARCH, on_click=self.pick_new_product_image),
                                ft.IconButton(icon=ft.Icons.CLEAR, icon_color=ft.Colors.RED_400, tooltip="Quitar Imagen", on_click=self.clear_new_product_image),
                                self.img_new_preview,
                                self.txt_new_img_status,
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=10,
                        ),
                    ],
                    tight=True,
                    spacing=12,
                ),
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(self.dlg_new_product)),
                ft.ElevatedButton("Crear Producto", icon=ft.Icons.SAVE, on_click=self.save_new_product),
            ],
        )

        # Diálogo Editar Producto
        self.tf_edit_p_nombre = ft.TextField(label="Nombre del Producto", expand=True)
        self.dd_edit_p_cat = ft.Dropdown(label="Categoría", width=200)
        self.tf_edit_p_cliente = ft.TextField(label="Precio Cliente ($)", width=150, keyboard_type=ft.KeyboardType.NUMBER)
        self.tf_edit_p_garzon = ft.TextField(label="Precio Garzón ($)", width=150, keyboard_type=ft.KeyboardType.NUMBER)

        self.txt_edit_img_status = ft.Text("Sin imagen", size=12, color=ft.Colors.GREY_400)
        self.img_edit_preview = ft.Image(src="", width=60, height=60, fit="cover", border_radius=6, visible=False)

        self.dlg_edit_product = ft.AlertDialog(
            title=ft.Text("Editar Producto"),
            content=ft.Container(
                width=520,
                content=ft.Column(
                    controls=[
                        ft.Row(controls=[self.tf_edit_p_nombre, self.dd_edit_p_cat]),
                        ft.Row(controls=[self.tf_edit_p_cliente, self.tf_edit_p_garzon]),
                        ft.Divider(),
                        ft.Row(
                            controls=[
                                ft.OutlinedButton("Cambiar Imagen", icon=ft.Icons.IMAGE_SEARCH, on_click=self.pick_edit_product_image),
                                ft.IconButton(icon=ft.Icons.CLEAR, icon_color=ft.Colors.RED_400, tooltip="Quitar Imagen", on_click=self.clear_edit_product_image),
                                self.img_edit_preview,
                                self.txt_edit_img_status,
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=10,
                        ),
                    ],
                    tight=True,
                    spacing=12,
                ),
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(self.dlg_edit_product)),
                ft.ElevatedButton("Actualizar Producto", icon=ft.Icons.CHECK, on_click=self.save_edit_product),
            ],
        )

        # Diálogo Confirmar Borrar Producto
        self.txt_confirm_prod_msg = ft.Text("", size=14)
        self.dlg_confirm_delete_prod = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=self.txt_confirm_prod_msg,
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(self.dlg_confirm_delete_prod)),
                ft.ElevatedButton(
                    "Eliminar",
                    icon=ft.Icons.DELETE_FOREVER,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE),
                    on_click=self.execute_delete_product,
                ),
            ],
        )

        # Main Layout
        self.content = ft.Column(
            expand=True,
            controls=[
                header_container,
                ft.Row(
                    controls=[
                        self.segmented_button,
                    ],
                    alignment=ft.MainAxisAlignment.START,
                ),
                self.subview_container,
            ],
            spacing=14,
        )

    def on_tab_changed(self, e):
        sel = e.control.selected
        val = sel[0] if isinstance(sel, list) else list(sel)[0]
        if val == "productos":
            self.subview_container.content = self.tab_productos_view
            self.refresh_productos()
        else:
            self.subview_container.content = self.tab_categorias_view
            self.refresh_categorias()
        self.app_page.update()
