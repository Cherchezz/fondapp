import flet as ft
from app.seed import init_db_and_seed
from app.views.historial_venta_view import HistorialVentaView
from app.views.personal_view import PersonalView
from app.views.pos_view import PosView
from app.views.productos_view import ProductosView
from app.views.reporte_venta_se import ReporteVentaView
from app.views.reportes_view import ReportesView
from app.views.setting_view import SettingView


def main(page: ft.Page):
    page.title = "FondaApp - Sistema POS y Gestión de Comisiones"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 10
    page.spacing = 10

    # Inicializar Base de Datos y Datos Semilla
    #init_db_and_seed()

    # Instanciar Vistas
    view_pos = PosView(page)
    view_historial = HistorialVentaView(page)
    view_productos = ProductosView(page)
    view_personal = PersonalView(page)
    view_reportes = ReportesView(page)
    view_reporte_venta = ReporteVentaView(page)
    view_setting = SettingView(page)

    views = [
        view_pos,
        view_historial,
        view_productos,
        view_personal,
        view_reportes,
        view_reporte_venta,
        view_setting,
    ]

    content_area = ft.Container(expand=True)

    def change_view(index):
        selected_view = views[index]
        content_area.content = selected_view
        if hasattr(selected_view, "load_data"):
            selected_view.load_data()
        page.update()

    def on_nav_change(e):
        change_view(e.control.selected_index)

    nav_rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=100,
        extended=False,
        on_change=on_nav_change,
        destinations=[
            ft.NavigationRailDestination(
                icon=ft.Icons.POINT_OF_SALE_OUTLINED,
                selected_icon=ft.Icons.POINT_OF_SALE,
                label="POS (Ventas)",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.HISTORY_TOGGLE_OFF_OUTLINED,
                selected_icon=ft.Icons.HISTORY_TOGGLE_OFF,
                label="Historial Ventas",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.RESTAURANT_MENU_OUTLINED,
                selected_icon=ft.Icons.RESTAURANT_MENU,
                label="Productos",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.BADGE_OUTLINED,
                selected_icon=ft.Icons.BADGE,
                label="Personal",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.ASSESSMENT_OUTLINED,
                selected_icon=ft.Icons.ASSESSMENT,
                label="Liquidación",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.QUERY_STATS_OUTLINED,
                selected_icon=ft.Icons.QUERY_STATS,
                label="Reportes Venta",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.SETTINGS_OUTLINED,
                selected_icon=ft.Icons.SETTINGS,
                label="Configuración",
            ),
        ],
    )

    app_layout = ft.Row(
        expand=True,
        controls=[
            nav_rail,
            ft.VerticalDivider(width=1),
            content_area,
        ],
    )

    page.add(app_layout)

    # Cargar vista inicial (POS)
    change_view(0)


if __name__ == "__main__":
    ft.run(main)
