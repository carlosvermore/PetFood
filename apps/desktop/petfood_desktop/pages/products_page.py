"""Página «Productos» y diálogo de creación/edición con carga de imagen."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import CurrencyFormatter
from .base import BasePage

PAGE_SIZE = 25


class ProductDialog(QDialog):
    """Formulario modal para crear o editar un producto."""

    def __init__(
        self,
        api: DesktopApi,
        currency: CurrencyFormatter,
        categories: list[dict[str, Any]],
        product: dict[str, Any] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.currency = currency
        self.categories = categories
        self.product = product
        self.saved_product: dict[str, Any] | None = None
        self.image_path: str | None = None
        self.editing = product is not None

        self.setWindowTitle("Editar producto" if self.editing else "Nuevo producto")
        self.setModal(True)
        self.setMinimumWidth(640)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)

        title = QLabel("Editar producto" if self.editing else "Nuevo producto")
        title.setProperty("role", "h1")
        outer.addWidget(title)
        subtitle = QLabel(
            "Completa la información del producto. El stock inicial solo se define al crear; "
            "los ajustes posteriores se registran desde Inventario."
        )
        subtitle.setProperty("role", "subtitle")
        subtitle.setWordWrap(True)
        outer.addWidget(subtitle)

        self.banner = widgets.Banner()
        outer.addWidget(self.banner)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Ej.: Concentrado Premium Perro Adulto 3 kg")
        self.name_input.setMaxLength(160)
        self.name_field = widgets.Field("Nombre del producto", self.name_input)

        self.category_combo = QComboBox()
        for category in categories:
            icon = category.get("icon") or ""
            label = f"{icon} {category.get('name', '')}".strip()
            if not category.get("is_active", True):
                label += " (inactiva)"
            self.category_combo.addItem(label, category.get("id"))
        self.category_field = widgets.Field("Categoría", self.category_combo)

        self.price_input = QLineEdit()
        self.price_input.setPlaceholderText("45000" if currency.decimals == 0 else "12.50")
        self.price_field = widgets.Field(f"Precio ({currency.currency})", self.price_input)

        self.compare_input = QLineEdit()
        self.compare_input.setPlaceholderText("Vacío si no está en oferta")
        self.compare_field = widgets.Field("Precio anterior (opcional)", self.compare_input)

        self.stock_spin = QSpinBox()
        self.stock_spin.setRange(0, 1_000_000)
        self.stock_field = widgets.Field("Stock inicial", self.stock_spin)

        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(0, 100_000)
        self.threshold_spin.setValue(5)
        self.threshold_field = widgets.Field("Umbral de stock bajo", self.threshold_spin)

        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("Beneficios, ingredientes, presentación…")
        self.description_edit.setFixedHeight(86)
        self.description_field = widgets.Field("Descripción", self.description_edit)

        self.image_label = QLabel("Sin imagen personalizada")
        self.image_label.setProperty("role", "muted")
        self.image_label.setWordWrap(True)
        self.pick_image_button = widgets.button("Elegir imagen…", on_click=self._pick_image)
        self.clear_image_button = widgets.button(
            "Quitar selección", "ghost", on_click=self._clear_image
        )
        image_row = QWidget()
        image_layout = QHBoxLayout(image_row)
        image_layout.setContentsMargins(0, 0, 0, 0)
        image_layout.setSpacing(8)
        image_layout.addWidget(self.pick_image_button)
        image_layout.addWidget(self.clear_image_button)
        image_layout.addWidget(self.image_label, 1)
        self.image_field = widgets.Field(
            "Imagen (JPG, PNG o WebP, máx. 2 MB)",
            image_row,
            "Se optimiza automáticamente a 1200 px como máximo.",
        )

        grid.addWidget(self.name_field, 0, 0, 1, 2)
        grid.addWidget(self.category_field, 1, 0)
        grid.addWidget(self.price_field, 1, 1)
        grid.addWidget(self.compare_field, 2, 0)
        grid.addWidget(self.threshold_field, 2, 1)
        grid.addWidget(self.stock_field, 3, 0)
        grid.addWidget(self.description_field, 4, 0, 1, 2)
        grid.addWidget(self.image_field, 5, 0, 1, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        outer.addLayout(grid)

        toggles = QHBoxLayout()
        toggles.setSpacing(24)
        self.active_check = QCheckBox("Producto activo (visible en la tienda)")
        self.active_check.setChecked(True)
        self.featured_check = QCheckBox("Destacado en la página de inicio")
        toggles.addWidget(self.active_check)
        toggles.addWidget(self.featured_check)
        toggles.addStretch(1)
        outer.addLayout(toggles)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addStretch(1)
        self.cancel_button = widgets.button("Cancelar", "ghost", on_click=self.reject)
        self.save_button = widgets.button(
            "Guardar cambios" if self.editing else "Crear producto",
            "primary",
            on_click=self._save,
        )
        self.save_button.setDefault(True)
        footer.addWidget(self.cancel_button)
        footer.addWidget(self.save_button)
        outer.addLayout(footer)

        if product:
            self._populate(product)

    def _populate(self, product: dict[str, Any]) -> None:
        self.name_input.setText(str(product.get("name", "")))
        index = self.category_combo.findData(product.get("category_id"))
        if index >= 0:
            self.category_combo.setCurrentIndex(index)
        self.price_input.setText(self.currency.to_input(product.get("price_cents")))
        self.compare_input.setText(self.currency.to_input(product.get("compare_at_price_cents")))
        self.stock_spin.setValue(int(product.get("stock", 0)))
        self.stock_spin.setEnabled(False)
        self.stock_field.label.setText("Stock actual (se gestiona en Inventario)")
        self.threshold_spin.setValue(int(product.get("low_stock_threshold", 5)))
        self.description_edit.setPlainText(str(product.get("description", "")))
        self.active_check.setChecked(bool(product.get("is_active", True)))
        self.featured_check.setChecked(bool(product.get("is_featured", False)))
        image_url = product.get("image_url")
        self.image_label.setText(
            f"Imagen actual: {Path(str(image_url)).name}"
            if image_url
            else "Sin imagen personalizada"
        )

    # ---------------------------------------------------------------- imagen
    def _pick_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecciona una imagen",
            str(Path.home()),
            "Imágenes (*.jpg *.jpeg *.png *.webp)",
        )
        if path:
            self._set_image_path(path)

    def _set_image_path(self, path: str) -> None:
        self.image_path = path
        self.image_label.setText(f"Imagen seleccionada: {Path(path).name}")
        self.image_field.set_error(None)

    def _clear_image(self) -> None:
        self.image_path = None
        if self.product and self.product.get("image_url"):
            self.image_label.setText(f"Imagen actual: {Path(str(self.product['image_url'])).name}")
        else:
            self.image_label.setText("Sin imagen personalizada")

    # ---------------------------------------------------------------- guardar
    def _clear_errors(self) -> None:
        for field in (
            self.name_field,
            self.category_field,
            self.price_field,
            self.compare_field,
            self.stock_field,
            self.threshold_field,
            self.description_field,
            self.image_field,
        ):
            field.set_error(None)
        self.banner.clear()

    def _save(self) -> None:
        self._clear_errors()
        errors: dict[str, str] = {}
        name = self.name_input.text().strip()
        category_id = self.category_combo.currentData()
        price_cents = self.currency.parse(self.price_input.text())
        compare_raw = self.compare_input.text().strip()
        compare_cents = self.currency.parse(compare_raw) if compare_raw else None
        description = self.description_edit.toPlainText().strip()

        if len(name) < 2:
            errors["name"] = "El nombre debe tener al menos 2 caracteres."
        if category_id is None:
            errors["category_id"] = "Selecciona una categoría."
        if price_cents is None or price_cents <= 0:
            errors["price_cents"] = "Ingresa un precio válido mayor que cero."
        if compare_raw and (compare_cents is None or compare_cents <= 0):
            errors["compare_at_price_cents"] = "Ingresa un precio anterior válido o déjalo vacío."
        elif compare_cents is not None and price_cents is not None and compare_cents <= price_cents:
            errors["compare_at_price_cents"] = (
                "El precio anterior debe ser mayor que el precio actual."
            )
        if len(description) > 3000:
            errors["description"] = "La descripción no puede superar 3000 caracteres."

        mapping = {
            "name": self.name_field,
            "category_id": self.category_field,
            "price_cents": self.price_field,
            "compare_at_price_cents": self.compare_field,
            "description": self.description_field,
        }
        if errors:
            for key, message in errors.items():
                mapping[key].set_error(message)
            self.banner.show_message("Revisa los campos marcados para continuar.", "error")
            return

        payload: dict[str, Any] = {
            "name": name,
            "category_id": int(category_id),
            "description": description,
            "price_cents": price_cents,
            "compare_at_price_cents": compare_cents,
            "low_stock_threshold": int(self.threshold_spin.value()),
            "is_active": self.active_check.isChecked(),
            "is_featured": self.featured_check.isChecked(),
        }
        if not self.editing:
            payload["stock"] = int(self.stock_spin.value())

        self.save_button.setEnabled(False)
        try:
            if self.product is not None:
                saved = self.api.patch(f"/admin/products/{self.product['id']}", payload)
            else:
                saved = self.api.post("/admin/products", payload)
        except ApiClientError as exc:
            self._apply_api_error(exc)
            self.save_button.setEnabled(True)
            return

        self.product = saved
        self.editing = True
        if self.image_path:
            try:
                saved = self.api.upload_product_image(int(saved["id"]), self.image_path)
                self.product = saved
                self.image_path = None
            except ApiClientError as exc:
                self._apply_api_error(exc)
                self.save_button.setEnabled(True)
                return

        self.saved_product = saved
        self.save_button.setEnabled(True)
        self.accept()

    def _apply_api_error(self, exc: ApiClientError) -> None:
        mapping = {
            "name": self.name_field,
            "category_id": self.category_field,
            "price_cents": self.price_field,
            "compare_at_price_cents": self.compare_field,
            "description": self.description_field,
            "low_stock_threshold": self.threshold_field,
        }
        for key, field in mapping.items():
            if key in exc.field_errors:
                field.set_error(exc.field_errors[key])
        self.banner.show_message(exc.message, "error")


class ProductsPage(BasePage):
    def __init__(
        self, api: DesktopApi, currency: CurrencyFormatter, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.currency = currency
        self.products: list[dict[str, Any]] = []
        self.categories: list[dict[str, Any]] = []
        self.page = 1
        self.pages = 1
        self.total = 0
        self._selected_id: int | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Productos",
            "Crea y edita productos, precios, descuentos, imágenes y visibilidad en la tienda.",
        )
        self.new_button = widgets.button("Nuevo producto", "primary", on_click=self._new_product)
        header.add_action(self.new_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        filters = widgets.Card()
        filters.body.setContentsMargins(16, 12, 16, 12)
        filters.body.setSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre o descripción…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self._apply_search)
        self.search_button = widgets.button("Buscar", "primary", on_click=self._apply_search)
        self.category_combo = QComboBox()
        self.category_combo.setMinimumWidth(170)
        self.category_combo.addItem("Todas las categorías", None)
        self.category_combo.currentIndexChanged.connect(self._on_filter_changed)
        self.low_stock_check = QCheckBox("Stock bajo")
        self.low_stock_check.toggled.connect(self._on_filter_changed)
        self.sale_check = QCheckBox("En oferta")
        self.sale_check.toggled.connect(self._on_filter_changed)
        self.clear_button = widgets.button("Limpiar", "ghost", on_click=self._clear_filters)
        row.addWidget(self.search_input, 1)
        row.addWidget(self.search_button)
        row.addWidget(self.category_combo)
        row.addWidget(self.low_stock_check)
        row.addWidget(self.sale_check)
        row.addWidget(self.clear_button)
        filters.body.addLayout(row)
        self.count_label = QLabel("")
        self.count_label.setProperty("role", "muted")
        filters.body.addWidget(self.count_label)
        self.body.addWidget(filters)

        table_card = widgets.Card()
        table_card.body.setContentsMargins(6, 6, 6, 6)
        self.table = widgets.DataTable(
            ["Producto", "Categoría", "Precio", "Stock", "Estado", "Destacado", "Vendidos"],
            stretch_column=0,
        )
        self.table.setMinimumHeight(300)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.table.cellDoubleClicked.connect(lambda *_: self._edit_selected())
        table_card.body.addWidget(self.table)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.edit_button = widgets.button("Editar seleccionado", on_click=self._edit_selected)
        self.delete_button = widgets.button(
            "Eliminar / desactivar", "ghostDanger", on_click=self._delete_selected
        )
        self.prev_button = widgets.button(
            "← Anterior", "ghost", on_click=lambda: self._change_page(-1)
        )
        self.page_label = QLabel("Página 1 de 1")
        self.page_label.setProperty("role", "muted")
        self.next_button = widgets.button(
            "Siguiente →", "ghost", on_click=lambda: self._change_page(1)
        )
        footer.addWidget(self.edit_button)
        footer.addWidget(self.delete_button)
        footer.addStretch(1)
        footer.addWidget(self.prev_button)
        footer.addWidget(self.page_label)
        footer.addWidget(self.next_button)
        table_card.body.addLayout(footer)
        self.body.addWidget(table_card)
        self.body.addStretch(1)

    # ------------------------------------------------------------- carga
    def refresh(self) -> None:
        self._load_categories()
        self._load_products()

    def _load_categories(self) -> None:
        try:
            categories = self.api.get("/admin/categories")
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.categories = list(categories)
        current = self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("Todas las categorías", None)
        for category in self.categories:
            icon = category.get("icon") or ""
            label = f"{icon} {category.get('name', '')}".strip()
            self.category_combo.addItem(label, category.get("id"))
        index = self.category_combo.findData(current)
        self.category_combo.setCurrentIndex(index if index >= 0 else 0)
        self.category_combo.blockSignals(False)

    def _load_products(self) -> None:
        params: dict[str, Any] = {"page": self.page, "page_size": PAGE_SIZE}
        query = self.search_input.text().strip()
        if query:
            params["q"] = query
        category_id = self.category_combo.currentData()
        if category_id is not None:
            params["category_id"] = category_id
        if self.low_stock_check.isChecked():
            params["low_stock"] = "true"
        if self.sale_check.isChecked():
            params["on_sale"] = "true"
        try:
            page_data = self.api.get("/admin/products", params)
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.products = list(page_data.get("items", []))
        self.total = int(page_data.get("total", 0))
        self.pages = max(1, int(page_data.get("pages", 1)))
        self.page = int(page_data.get("page", self.page))
        self._apply_rows()

    def _apply_rows(self) -> None:
        rows: list[list[Any]] = []
        for product in self.products:
            stock = int(product.get("stock", 0))
            if stock <= 0:
                stock_cell = widgets.BadgeSpec("Agotado", "danger")
            elif product.get("is_low_stock"):
                stock_cell = widgets.BadgeSpec(f"{stock} · bajo", "warning")
            else:
                stock_cell = widgets.BadgeSpec(f"{stock} uds.", "success")
            price_text = self.currency.format(product.get("price_cents", 0))
            if product.get("is_on_sale") and product.get("compare_at_price_cents"):
                price_text += (
                    f"  (antes {self.currency.format(product.get('compare_at_price_cents'))})"
                )
            category = product.get("category") or {}
            category_name = f"{category.get('icon') or ''} {category.get('name', '')}".strip()
            rows.append(
                [
                    product.get("name", ""),
                    category_name or "—",
                    price_text,
                    stock_cell,
                    widgets.BadgeSpec(
                        "Activo" if product.get("is_active", True) else "Inactivo",
                        "brand" if product.get("is_active", True) else "neutral",
                    ),
                    widgets.BadgeSpec("Sí", "warning") if product.get("is_featured") else "—",
                    str(product.get("units_sold", 0)),
                ]
            )
        target_row: int | None = None
        if self._selected_id is not None:
            target_row = next(
                (
                    index
                    for index, item in enumerate(self.products)
                    if item.get("id") == self._selected_id
                ),
                None,
            )
        self.table.blockSignals(True)
        self.table.set_rows(rows, data=self.products)
        if target_row is not None:
            self.table.selectRow(target_row)
        elif self.products:
            self.table.selectRow(0)
            target_row = 0
        self.table.blockSignals(False)
        if target_row is not None:
            self._selected_id = self.products[target_row].get("id")
        else:
            self._selected_id = None
        self.count_label.setText(
            f"{self.total} {'producto' if self.total == 1 else 'productos'} encontrados"
        )
        self.page_label.setText(f"Página {self.page} de {self.pages}")
        self.prev_button.setEnabled(self.page > 1)
        self.next_button.setEnabled(self.page < self.pages)

    # ------------------------------------------------------------- filtros
    def _apply_search(self) -> None:
        self.page = 1
        self._selected_id = None
        self.banner.clear()
        self._load_products()

    def _on_filter_changed(self) -> None:
        self.page = 1
        self._selected_id = None
        self.banner.clear()
        self._load_products()

    def _clear_filters(self) -> None:
        self.search_input.clear()
        self.category_combo.blockSignals(True)
        self.category_combo.setCurrentIndex(0)
        self.category_combo.blockSignals(False)
        self.low_stock_check.blockSignals(True)
        self.low_stock_check.setChecked(False)
        self.low_stock_check.blockSignals(False)
        self.sale_check.blockSignals(True)
        self.sale_check.setChecked(False)
        self.sale_check.blockSignals(False)
        self.page = 1
        self._selected_id = None
        self.banner.clear()
        self._load_products()

    def _change_page(self, delta: int) -> None:
        new_page = self.page + delta
        if 1 <= new_page <= self.pages:
            self.page = new_page
            self._selected_id = None
            self._load_products()

    def _on_selection_changed(self) -> None:
        product = self.table.selected_data()
        if isinstance(product, dict):
            self._selected_id = product.get("id")

    def _selected_product(self) -> dict[str, Any] | None:
        product = self.table.selected_data()
        if isinstance(product, dict):
            return product
        for item in self.products:
            if item.get("id") == self._selected_id:
                return item
        return None

    # ------------------------------------------------------------ acciones
    def _new_product(self) -> None:
        if not self.categories:
            self.banner.show_message(
                "Primero crea al menos una categoría para poder registrar productos.", "warning"
            )
            return
        dialog = ProductDialog(self.api, self.currency, self.categories, None, self)
        dialog.exec()
        if dialog.saved_product:
            self.banner.show_message("Producto creado correctamente.", "success")
            self._selected_id = int(dialog.saved_product.get("id"))
            self.refresh()
        elif dialog.banner.text():
            self.banner.show_message(dialog.banner.text(), "warning")

    def _edit_selected(self) -> None:
        product = self._selected_product()
        if product is None:
            self.banner.show_message("Selecciona un producto de la tabla para editarlo.", "info")
            return
        dialog = ProductDialog(self.api, self.currency, self.categories, product, self)
        dialog.exec()
        if dialog.saved_product:
            self.banner.show_message("Producto actualizado correctamente.", "success")
            self._selected_id = int(dialog.saved_product.get("id"))
            self._load_categories()
            self._load_products()

    def _delete_selected(self) -> None:
        product = self._selected_product()
        if product is None:
            self.banner.show_message(
                "Selecciona un producto para eliminarlo o desactivarlo.", "info"
            )
            return
        confirmed = widgets.confirm(
            self,
            "Eliminar o desactivar producto",
            f"¿Eliminar «{product.get('name', '')}»? Si el producto tiene pedidos asociados se "
            "desactivará en lugar de borrarse; esta acción no se puede deshacer.",
            "Eliminar producto",
            "Conservar",
            destructive=True,
        )
        if not confirmed:
            return
        try:
            self.api.delete(f"/admin/products/{product['id']}")
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.banner.show_message("Producto eliminado o desactivado correctamente.", "success")
        self._selected_id = None
        self.refresh()
