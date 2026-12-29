"""Pruebas de interfaz de las páginas administrativas (contra la API real)."""

from __future__ import annotations

import json
import socket
from pathlib import Path

import httpx
from petfood_desktop import widgets
from petfood_desktop.api_client import DesktopApi
from petfood_desktop.app import prepare_runtime
from petfood_desktop.formatting import CurrencyFormatter
from petfood_desktop.pages.audit_page import AuditPage
from petfood_desktop.pages.categories_page import CategoriesPage, CategoryDialog
from petfood_desktop.pages.customers_page import CustomersPage
from petfood_desktop.pages.dashboard_page import DashboardPage
from petfood_desktop.pages.inventory_page import InventoryPage
from petfood_desktop.pages.orders_page import OrdersPage
from petfood_desktop.pages.products_page import ProductDialog, ProductsPage
from petfood_desktop.pages.reports_page import ReportsPage
from petfood_desktop.pages.settings_page import SettingsPage
from petfood_desktop.pages.users_page import UserDialog, UsersPage
from PIL import Image
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QLabel
from ui_helpers import api_url, create_order, create_staff, register_customer


def _currency(api: DesktopApi) -> CurrencyFormatter:
    currency = CurrencyFormatter()
    currency.load(api)
    return currency


def _pay_order(server, order_id: int) -> dict:
    admin = DesktopApi(server.local_base)
    admin.login("admin@petfood.com", "Admin1234!")
    try:
        return admin.post(f"/admin/orders/{order_id}/payment", {})
    finally:
        admin.close()


# ---------------------------------------------------------------------------
# Tablero y clientes
# ---------------------------------------------------------------------------


def test_dashboard_and_customers_pages(qtbot, running_server, desktop_api):
    currency = _currency(desktop_api)
    token, _ = register_customer(running_server)
    order = create_order(running_server, token, quantity=2)

    dashboard = DashboardPage(desktop_api, currency)
    qtbot.addWidget(dashboard)
    dashboard.refresh()
    assert dashboard.data is not None
    assert dashboard.data["orders_total"] == 1
    assert dashboard.data["orders_open"] == 1
    assert dashboard.kpis["orders_open"].value_label.text() == "1"
    assert dashboard.kpis["revenue_today"].value_label.text() == currency.format(0)
    assert dashboard.kpis["customers"].value_label.text() == "1"
    assert dashboard.status_table.rowCount() == 7
    assert dashboard.status_table.item(0, 1).text() == "1"  # PENDING
    assert dashboard.recent_table.rowCount() == 1
    assert dashboard.recent_table.item(0, 0).text() == order["code"]
    assert dashboard.recent_table.item(0, 1).text() == "Cliente Prueba"
    assert dashboard.top_table.rowCount() == 1
    assert "Adulto" in dashboard.top_table.item(0, 1).text()
    assert dashboard.chart.has_data() is False

    # Al registrar el pago, las ventas y el gráfico se actualizan
    _pay_order(running_server, order["id"])
    dashboard.refresh()
    assert dashboard.data["revenue_today_cents"] == order["total_cents"]
    assert (
        currency.format(order["total_cents"]) in dashboard.kpis["revenue_today"].value_label.text()
    )
    assert dashboard.chart.has_data() is True

    # Clientes
    customers = CustomersPage(desktop_api, currency)
    qtbot.addWidget(customers)
    customers.refresh()
    assert customers.table.rowCount() == 1
    assert customers.table.item(0, 0).text() == "Cliente Prueba"
    assert customers.table.item(0, 1).text() == "cliente@petfood.com"
    assert customers.table.item(0, 3).text() == "1"
    assert customers.table.item(0, 4).text() == currency.format(order["total_cents"])
    assert "1 cliente" in customers.count_label.text()

    customers.search_input.setText("no-existe@petfood.com")
    customers._apply_search()
    assert customers.table.rowCount() == 0
    customers._clear_search()
    assert customers.table.rowCount() == 1


# ---------------------------------------------------------------------------
# Pedidos
# ---------------------------------------------------------------------------


def test_orders_page_transitions_cancel_and_errors(qtbot, running_server, desktop_api, monkeypatch):
    currency = _currency(desktop_api)
    token_a, _ = register_customer(running_server, name="Ana Pérez", email="ana@petfood.com")
    token_b, _ = register_customer(
        running_server, name="Beto Ruiz", email="beto@petfood.com", phone="3110000000"
    )
    order_a = create_order(
        running_server, token_a, product_id=1, quantity=1, fulfillment="DELIVERY", notes="Casa"
    )
    order_b = create_order(
        running_server,
        token_b,
        product_id=2,
        quantity=2,
        fulfillment="PICKUP",
        payment="TRANSFER",
        notes="Recoger a las 5",
    )

    page = OrdersPage(desktop_api, currency)
    qtbot.addWidget(page)
    page.refresh()
    assert page.table.rowCount() == 2
    assert "2 pedidos" in page.count_label.text()
    # El pedido más reciente queda seleccionado automáticamente
    assert page.selected is not None and page.selected["id"] == order_b["id"]
    assert order_b["code"] in page.detail_title.text()
    assert "Recoger en tienda" in page.delivery_label.text()
    assert "Beto Ruiz" in page.customer_label.text()
    assert "Transferencia" in page.payment_label.text()
    assert "Recoger a las 5" in page.notes_label.text()
    assert not page.notes_label.isHidden()
    assert page.items_table.rowCount() == 1
    assert page.items_table.item(0, 1).text() == "2"
    assert page.total_label.text().startswith("Subtotal $")

    # Filtros
    index_pending = page.status_combo.findData("PENDING")
    page.status_combo.setCurrentIndex(index_pending)
    assert page.table.rowCount() == 2
    page.status_combo.setCurrentIndex(page.status_combo.findData("DELIVERED"))
    assert page.table.rowCount() == 0
    assert "0 pedidos" in page.count_label.text()
    assert page.selected is None
    page._clear_filters()
    assert page.table.rowCount() == 2

    page.search_input.setText(order_a["code"])
    page._apply_filters()
    assert page.table.rowCount() == 1
    assert order_a["code"] in page.detail_title.text()
    assert "Entrega a domicilio" in page.delivery_label.text()
    assert "Calle 10 # 20-30" in page.delivery_label.text()
    assert "Portón azul" in page.delivery_label.text()
    page._clear_filters()
    assert page.table.rowCount() == 2

    # Seleccionar el pedido B (fila 0 por ser el más reciente)
    page.table.selectRow(0)
    page._on_selection_changed()
    assert page.selected is not None and page.selected["id"] == order_b["id"]
    assert set(page.action_buttons) == {"CONFIRMED", "CANCELLED"}
    assert page.pay_button is not None

    # Confirmar con nota
    page.note_input.setText("Confirmado por teléfono")
    page.action_buttons["CONFIRMED"].click()
    assert page.selected["status"] == "CONFIRMED"
    assert "confirmado" in page.banner.text().lower()
    assert set(page.action_buttons) == {"PREPARING", "CANCELLED"}
    changes = [
        (page.history_table.item(row, 1).text(), page.history_table.item(row, 2).text())
        for row in range(page.history_table.rowCount())
    ]
    assert ("Pendiente → Confirmado", "Confirmado por teléfono") in changes

    # Preparar y entregar (recogida en tienda)
    page.action_buttons["PREPARING"].click()
    assert set(page.action_buttons) == {"READY", "CANCELLED"}
    page.action_buttons["READY"].click()
    assert set(page.action_buttons) == {"DELIVERED", "CANCELLED"}
    page.action_buttons["DELIVERED"].click()
    assert page.selected["status"] == "DELIVERED"
    # Al entregar se marca el pago como recibido y el pedido queda cerrado
    assert page.selected["payment_status"] == "PAID"
    assert page.action_buttons == {}
    assert page.pay_button is None
    assert "entregado y pagado" in page.action_hint.text().lower()

    # Cancelar el pedido A: primero se rechaza la confirmación y luego se acepta
    row_a = next(i for i, item in enumerate(page.orders) if item["id"] == order_a["id"])
    page.table.selectRow(row_a)
    page._on_selection_changed()
    assert page.selected["id"] == order_a["id"]

    monkeypatch.setattr(widgets, "confirm", lambda *args, **kwargs: False)
    page.action_buttons["CANCELLED"].click()
    assert page.selected["status"] == "PENDING"

    monkeypatch.setattr(widgets, "confirm", lambda *args, **kwargs: True)
    page.action_buttons["CANCELLED"].click()
    assert page.selected["status"] == "CANCELLED"
    assert "cancelado" in page.banner.text().lower()
    assert page.action_buttons == {}
    assert page.pay_button is None
    assert "pedido cancelado" in page.action_hint.text().lower()

    # Una transición inválida muestra el error del backend en el detalle
    page._transition("CONFIRMED")
    assert not page.detail_banner.isHidden()
    assert page.detail_banner.text()

    # Sesión inválida: se notifica la pérdida de sesión
    lost: list[bool] = []
    page.auth_lost = lambda: lost.append(True)
    desktop_api._access_token = "token-invalido"
    desktop_api._refresh_token = "refresh-invalido-1234567890"
    page.refresh()
    assert lost == [True]


# ---------------------------------------------------------------------------
# Productos
# ---------------------------------------------------------------------------


def test_products_page_filters_dialog_and_delete(
    qtbot, running_server, desktop_api, monkeypatch, tmp_path
):
    currency = _currency(desktop_api)
    page = ProductsPage(desktop_api, currency)
    qtbot.addWidget(page)
    page.refresh()
    assert page.total == 10
    assert page.table.rowCount() == 10
    assert page.category_combo.count() == 6
    assert page.category_combo.itemData(0) is None
    assert "10 productos" in page.count_label.text()

    # Búsqueda
    page.search_input.setText("aves")
    page._apply_search()
    assert page.total == 1
    assert page.products[0]["name"] == "Mezcla para Aves Cantoras 500 g"
    assert "Mezcla" in page.table.item(0, 0).text()

    # Filtro por categoría, stock bajo y oferta
    page._clear_filters()
    categories = desktop_api.get("/admin/categories")
    perros_id = next(c["id"] for c in categories if c["slug"] == "perros")
    page.category_combo.setCurrentIndex(page.category_combo.findData(perros_id))
    assert page.total == 3
    page.low_stock_check.setChecked(True)
    assert page.total == 0
    page.low_stock_check.setChecked(False)
    page.sale_check.setChecked(True)
    assert page.total == 1
    assert "adulto" in page.products[0]["name"].lower()
    assert "(antes" in page.table.item(0, 2).text()
    page._clear_filters()
    assert page.total == 10

    # Sin selección, editar solo informa (no abre ningún diálogo modal)
    page.table.clearSelection()
    page._selected_id = None
    page._edit_selected()
    assert "Selecciona un producto" in page.banner.text()

    # Diálogo: validaciones locales
    dialog = ProductDialog(desktop_api, currency, page.categories)
    qtbot.addWidget(dialog)
    dialog._save()
    assert dialog.saved_product is None
    assert "Revisa los campos" in dialog.banner.text()
    assert not dialog.name_field.error_label.isHidden()
    assert not dialog.price_field.error_label.isHidden()

    dialog.name_input.setText("Juguete Pelota Interactiva")
    dialog.category_combo.setCurrentIndex(dialog.category_combo.findData(perros_id))
    dialog.price_input.setText("abc")
    dialog._save()
    assert dialog.saved_product is None
    assert "precio válido" in dialog.price_field.error_label.text()

    # Precio fuera del límite permitido por la API (1.000.000.000)
    dialog.price_input.setText("2000000000")
    dialog.save_button.click()
    assert dialog.saved_product is None
    assert not dialog.banner.isHidden()
    assert not dialog.price_field.error_label.isHidden()

    # Creación válida
    dialog.price_input.setText("25.000")
    dialog.compare_input.setText("30000")
    dialog.stock_spin.setValue(7)
    dialog.threshold_spin.setValue(3)
    dialog.description_edit.setPlainText("Pelota con dispensador de premios.")
    dialog.featured_check.setChecked(True)
    dialog.save_button.click()
    assert dialog.saved_product is not None
    created = dialog.saved_product
    assert created["price_cents"] == 25000
    assert created["compare_at_price_cents"] == 30000
    assert created["stock"] == 7
    assert created["is_featured"] is True
    assert created["is_on_sale"] is True
    assert created["discount_percent"] == 17

    saved = desktop_api.get(f"/admin/products/{created['id']}")
    assert saved["name"] == "Juguete Pelota Interactiva"
    assert saved["stock"] == 7

    # Edición con carga de imagen
    image_file = tmp_path / "pelota.png"
    Image.new("RGB", (96, 96), (15, 118, 110)).save(image_file, format="PNG")
    edit_dialog = ProductDialog(desktop_api, currency, page.categories, saved)
    qtbot.addWidget(edit_dialog)
    assert edit_dialog.stock_spin.isEnabled() is False
    edit_dialog.price_input.setText("23500")
    edit_dialog._set_image_path(str(image_file))
    edit_dialog.save_button.click()
    assert edit_dialog.saved_product is not None
    edited = edit_dialog.saved_product
    assert edited["price_cents"] == 23500
    assert edited["image_url"].startswith("/media/uploads/products/")
    image_response = httpx.get(f"{running_server.local_base}{edited['image_url']}", timeout=10)
    assert image_response.status_code == 200
    assert image_response.headers["content-type"].startswith("image/jpeg")

    # Eliminar desde la página (producto sin pedidos)
    page.refresh()
    page.search_input.setText("Juguete Pelota")
    page._apply_search()
    assert page.total == 1
    monkeypatch.setattr(widgets, "confirm", lambda *args, **kwargs: True)
    page._delete_selected()
    assert "eliminado o desactivado" in page.banner.text().lower()
    page._apply_search()
    assert page.total == 0


# ---------------------------------------------------------------------------
# Inventario
# ---------------------------------------------------------------------------


def test_inventory_page_adjustments(qtbot, desktop_api):
    page = InventoryPage(desktop_api)
    qtbot.addWidget(page)
    page.refresh()
    assert page.kpi_total.value_label.text() == "10"
    assert page.stock_table.rowCount() == 10
    assert page.movements_table.rowCount() == 10
    expected_units = sum(int(p["stock"]) for p in page.products)
    assert page.kpi_units.value_label.text() == str(expected_units)

    # Seleccionar producto 1 y registrar una entrada
    index = page.product_combo.findData(1)
    page.product_combo.setCurrentIndex(index)
    stock_before = page._products_by_id[1]["stock"]
    assert page.quantity_spin.value() == 1
    assert page.preview_label.text() == f"Stock resultante: {stock_before + 1} unidades"
    page.quantity_spin.setValue(3)
    assert page.preview_label.text() == f"Stock resultante: {stock_before + 3} unidades"
    page.note_input.setText("Compra a proveedor")
    page.adjust_button.click()
    assert "actualizado" in page.adjust_banner.text().lower()
    assert str(stock_before + 3) in page.adjust_banner.text()
    assert page._products_by_id[1]["stock"] == stock_before + 3
    assert page.movements_table.rowCount() == 11
    assert page.movements_table.item(0, 1).text().startswith("Alimento Premium")
    assert page.movements_table.item(0, 2).text() == "+3"
    assert page.movements_table.item(0, 4).text() == "Ajuste manual"
    assert page.movements_table.item(0, 5).text() == "Compra a proveedor"

    # Salida mayor al stock disponible: error controlado 409
    page.mode_out.setChecked(True)
    page.quantity_spin.setValue(stock_before + 10)
    assert "supera" in page.preview_label.text()
    page.adjust_button.click()
    assert not page.adjust_banner.isHidden()
    assert page.adjust_banner.text()
    assert page._products_by_id[1]["stock"] == stock_before + 3
    assert desktop_api.get("/admin/products/1")["stock"] == stock_before + 3

    # Seleccionar una fila de la tabla carga el producto en el ajuste
    row2 = next(i for i, p in enumerate(page.products) if p["id"] == 2)
    page.stock_table.selectRow(row2)
    page._on_stock_selected()
    assert page.product_combo.currentData() == 2


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------


def test_settings_page_validation_save_and_forbidden(qtbot, running_server, desktop_api):
    currency = _currency(desktop_api)
    page = SettingsPage(desktop_api, currency)
    qtbot.addWidget(page)
    signals: list[bool] = []
    page.settings_saved.connect(lambda: signals.append(True))
    page.refresh()
    assert page.store_name_input.text() == "PetFood Pruebas"
    assert page.delivery_fee_input.text() == "5000"
    assert "$ 5.000" in page.fee_preview.text()

    # Validaciones locales: nombre vacío, sin canales de entrega, envío inválido
    page.store_name_input.setText("")
    page.pickup_check.setChecked(False)
    page.delivery_check.setChecked(False)
    page.delivery_fee_input.setText("abc")
    page._save()
    assert signals == []
    assert "método de entrega" in page.banner.text()
    assert not page.fields["store_name"].error_label.isHidden()
    assert not page.fields["delivery_fee"].error_label.isHidden()
    assert desktop_api.get("/admin/settings")["store_name"] == "PetFood Pruebas"

    # Vista previa con dos decimales
    page.decimals_combo.setCurrentIndex(page.decimals_combo.findData(2))
    page.delivery_fee_input.setText("12.50")
    assert "$ 12,50" in page.fee_preview.text()

    # Guardado válido (COP sin decimales, solo recogida en tienda)
    page.decimals_combo.setCurrentIndex(page.decimals_combo.findData(0))
    page.store_name_input.setText("PetFood La Casa")
    page.tagline_input.setText("Consentimos a tu mascota")
    page.email_input.setText("hola@petfood.com")
    page.address_input.setText("Carrera 45 # 12-34, Bogotá")
    page.delivery_fee_input.setText("7500")
    page.pickup_check.setChecked(True)
    page.save_button.click()
    assert signals == [True]
    assert "Configuración guardada" in page.banner.text()
    assert "$ 7.500" in page.fee_preview.text()

    public = desktop_api.get("/settings/public")
    assert public["store_name"] == "PetFood La Casa"
    assert public["delivery_fee_cents"] == 7500
    assert public["pickup_enabled"] is True
    assert public["delivery_enabled"] is False

    # Correo inválido
    page.email_input.setText("correo-malo")
    page.save_button.click()
    assert not page.fields["email"].error_label.isHidden()
    assert "correo electrónico válido" in page.fields["email"].error_label.text()

    # Un empleado no puede acceder a la configuración (403)
    create_staff(desktop_api, name="Empleado Staff", email="staff.settings@petfood.com")
    staff_api = DesktopApi(running_server.local_base)
    try:
        staff_api.login("staff.settings@petfood.com", "Staff1234!")
        staff_page = SettingsPage(staff_api, CurrencyFormatter())
        qtbot.addWidget(staff_page)
        staff_page.refresh()
        assert not staff_page.banner.isHidden()
        assert staff_page.banner.text()
        assert staff_page.store_name_input.text() == ""
    finally:
        staff_api.close()


# ---------------------------------------------------------------------------
# Categorías, usuarios, reportes y auditoría
# ---------------------------------------------------------------------------


def test_categories_page_and_dialog(qtbot, desktop_api, monkeypatch):
    page = CategoriesPage(desktop_api)
    qtbot.addWidget(page)
    page.refresh()
    assert page.table.rowCount() == 5
    assert "5 categorías" in page.count_label.text()

    # Validaciones del diálogo
    dialog = CategoryDialog(desktop_api)
    qtbot.addWidget(dialog)
    dialog.name_input.setText("A")
    dialog.slug_input.setText("Con Mayúsculas")
    dialog._save()
    assert dialog.saved_category is None
    assert not dialog.name_field.error_label.isHidden()
    assert not dialog.slug_field.error_label.isHidden()

    # Crear categoría
    dialog.name_input.setText("Conejos")
    dialog.icon_input.setText("🐰")
    dialog.slug_input.setText("conejos")
    dialog.order_spin.setValue(6)
    dialog.description_edit.setPlainText("Heno y alimento para conejos")
    dialog.save_button.click()
    assert dialog.saved_category is not None
    created = dialog.saved_category
    assert created["slug"] == "conejos"
    assert created["product_count"] == 0

    page.refresh()
    assert page.table.rowCount() == 6

    # Ocultar / activar
    row = next(i for i, c in enumerate(page.categories) if c["id"] == created["id"])
    page.table.selectRow(row)
    page._toggle_selected()
    assert "ocultada" in page.banner.text().lower()
    assert desktop_api.get("/admin/categories")[-1]["is_active"] is False
    row = next(i for i, c in enumerate(page.categories) if c["id"] == created["id"])
    page.table.selectRow(row)
    page._toggle_selected()
    assert "activada" in page.banner.text().lower()

    # No se puede eliminar una categoría con productos
    row_perros = next(i for i, c in enumerate(page.categories) if c["slug"] == "perros")
    page.table.selectRow(row_perros)
    monkeypatch.setattr(widgets, "confirm", lambda *args, **kwargs: True)
    page._delete_selected()
    assert "productos" in page.banner.text().lower()
    assert len(desktop_api.get("/admin/categories")) == 6

    # Eliminar una categoría vacía
    page.refresh()
    row = next(i for i, c in enumerate(page.categories) if c["id"] == created["id"])
    page.table.selectRow(row)
    page._delete_selected()
    assert "eliminada" in page.banner.text().lower()
    assert len(desktop_api.get("/admin/categories")) == 5


def test_users_page_and_dialog(qtbot, running_server, desktop_api):
    page = UsersPage(desktop_api)
    qtbot.addWidget(page)
    page.refresh()
    assert page.table.rowCount() == 1
    assert page.table.item(0, 0).text() == "Administradora Prueba"
    assert "1 usuario" in page.count_label.text()

    # Validaciones
    dialog = UserDialog(desktop_api)
    qtbot.addWidget(dialog)
    dialog.name_input.setText("X")
    dialog.email_input.setText("mal")
    dialog.password_input.setText("abc")
    dialog._save()
    assert dialog.saved_user is None
    assert not dialog.name_field.error_label.isHidden()
    assert not dialog.email_field.error_label.isHidden()
    assert not dialog.password_field.error_label.isHidden()

    # Contraseña sin números
    dialog.name_input.setText("Empleado Dos")
    dialog.email_input.setText("empleado2@petfood.com")
    dialog.password_input.setText("SinNumeros")
    dialog._save()
    assert dialog.saved_user is None
    assert "letras y números" in dialog.password_field.error_label.text()

    # Creación válida como empleado
    dialog.phone_input.setText("3100000000")
    dialog.role_combo.setCurrentIndex(dialog.role_combo.findData("STAFF"))
    dialog.password_input.setText("Empleado123!")
    dialog.save_button.click()
    assert dialog.saved_user is not None
    staff_user = dialog.saved_user
    assert staff_user["role"] == "STAFF" and staff_user["email"] == "empleado2@petfood.com"

    # El nuevo empleado puede iniciar sesión pero no es administrador
    staff_api = DesktopApi(running_server.local_base)
    try:
        user = staff_api.login("empleado2@petfood.com", "Empleado123!")
        assert user["role"] == "STAFF"
        assert staff_api.is_admin is False
    finally:
        staff_api.close()

    page.refresh()
    assert page.table.rowCount() == 2

    # Filtros
    page.role_combo.setCurrentIndex(page.role_combo.findData("ADMIN"))
    assert page.table.rowCount() == 1
    page.role_combo.setCurrentIndex(0)
    page.search_input.setText("empleado2")
    page._apply_search()
    assert page.table.rowCount() == 1
    page._clear_search()
    assert page.table.rowCount() == 2

    # Edición: desactivar y cambiar contraseña
    edit_dialog = UserDialog(desktop_api, staff_user)
    qtbot.addWidget(edit_dialog)
    assert edit_dialog.email_input.isEnabled() is False
    edit_dialog.active_check.setChecked(False)
    edit_dialog.password_input.setText("OtraClave123!")
    edit_dialog._save()
    assert edit_dialog.saved_user is not None
    assert edit_dialog.saved_user["is_active"] is False

    with httpx.Client(timeout=10) as client:
        response = client.post(
            api_url(running_server, "/auth/login"),
            json={"email": "empleado2@petfood.com", "password": "OtraClave123!"},
        )
        # Una cuenta desactivada no puede iniciar sesión aunque la contraseña sea correcta
        assert response.status_code == 403


def test_reports_and_audit_pages(qtbot, running_server, desktop_api, monkeypatch, tmp_path):
    token, _ = register_customer(running_server, name="Carla Díaz", email="carla@petfood.com")
    order = create_order(running_server, token, product_id=3, quantity=1, fulfillment="PICKUP")
    _pay_order(running_server, order["id"])

    # --- Reportes -----------------------------------------------------
    reports = ReportsPage(desktop_api)
    qtbot.addWidget(reports)
    reports.refresh()
    assert reports.columns_table.rowCount() == 10
    reports._apply_preset(None)
    assert reports.all_dates_check.isChecked()
    assert reports.from_edit.isEnabled() is False
    reports._apply_preset(6)
    assert reports.all_dates_check.isChecked() is False
    assert reports.from_edit.isEnabled() is True
    assert reports.from_edit.date() == QDate.currentDate().addDays(-6)

    # Rango inválido
    reports.from_edit.setDate(QDate.currentDate().addDays(1))
    reports.to_edit.setDate(QDate.currentDate())
    reports._download()
    assert "fecha inicial" in reports.banner.text().lower()
    assert reports.last_saved_path is None

    # Descarga válida (se fuerza el nombre sin extensión para comprobar que se agrega .csv)
    reports._apply_preset(None)
    target = tmp_path / "reporte-ventas"
    monkeypatch.setattr(
        "petfood_desktop.pages.reports_page.QFileDialog.getSaveFileName",
        lambda *args, **kwargs: (str(target), "Archivos CSV (*.csv)"),
    )
    reports.download_button.click()
    saved_path = reports.last_saved_path
    assert saved_path is not None and saved_path.name == "reporte-ventas.csv"
    content = saved_path.read_bytes()
    assert content.startswith("\ufeff".encode())
    assert order["code"].encode() in content
    assert "Reporte guardado correctamente" in reports.banner.text()
    assert str(saved_path) in reports.last_saved_label.text()

    # Cancelar el diálogo de guardado
    monkeypatch.setattr(
        "petfood_desktop.pages.reports_page.QFileDialog.getSaveFileName",
        lambda *args, **kwargs: ("", ""),
    )
    reports.download_button.click()
    assert "cancelada" in reports.banner.text().lower()

    # --- Auditoría ----------------------------------------------------
    audit = AuditPage(desktop_api)
    qtbot.addWidget(audit)
    audit.refresh()
    assert audit.table.rowCount() > 0
    actions = {audit.logs[i].get("action") for i in range(len(audit.logs))}
    assert "order.created" in actions
    assert "auth.login" in actions
    created_index = next(
        i for i, log in enumerate(audit.logs) if log.get("action") == "order.created"
    )
    created_detail = audit.table.item(created_index, 4).text()
    assert order["code"] in created_detail
    assert "Total" in created_detail
    created_badge = audit.table.cellWidget(created_index, 2)
    assert created_badge is not None
    badge_label = created_badge.findChild(QLabel)
    assert badge_label is not None and badge_label.text() == "Pedido creado"
    action_item = audit.table.item(created_index, 2)
    assert action_item is not None and action_item.toolTip() == "order.created"
    detail_item = audit.table.item(created_index, 4)
    assert detail_item is not None and '"total_cents"' in detail_item.toolTip()

    audit.entity_combo.setCurrentIndex(audit.entity_combo.findData("order"))
    assert audit.table.rowCount() > 0
    for row in range(audit.table.rowCount()):
        assert audit.table.item(row, 3).text().startswith("Pedido")
    audit.entity_combo.setCurrentIndex(0)
    audit.limit_combo.setCurrentIndex(0)
    assert audit.table.rowCount() > 0
    assert "eventos" in audit.count_label.text()


# ---------------------------------------------------------------------------
# Resolución de puerto al iniciar
# ---------------------------------------------------------------------------


def test_prepare_runtime_picks_free_port_when_busy(tmp_path: Path):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen(1)
        occupied = busy.getsockname()[1]
        prefs_file = tmp_path / "desktop.json"
        prefs_file.write_text(
            json.dumps({"host": "127.0.0.1", "port": occupied, "auto_start_server": True}),
            encoding="utf-8",
        )
        settings, prefs = prepare_runtime(tmp_path)
        assert prefs.port != occupied
        assert settings.port == prefs.port
        saved = json.loads(prefs_file.read_text(encoding="utf-8"))
        assert saved["port"] == prefs.port


def test_prepare_runtime_creates_default_preferences(tmp_path: Path):
    settings, prefs = prepare_runtime(tmp_path / "nuevo")
    assert settings.data_dir == tmp_path / "nuevo"
    assert settings.seed_default_admin is False
    assert prefs.seed_demo_data is True
    assert settings.seed_demo_data is True
    assert (settings.data_dir / "desktop.json").is_file()
    assert 1 <= prefs.port <= 65535
