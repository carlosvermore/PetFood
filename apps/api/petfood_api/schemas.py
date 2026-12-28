"""Esquemas Pydantic de entrada, salida y validacion."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

from .enums import (
    FulfillmentType,
    InventoryReason,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    Role,
)

SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _normalize_email(value: str) -> str:
    return str(value).strip().lower()


def _strip_required(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} no puede estar vacio")
    return cleaned


def validate_password_strength(value: str) -> str:
    if len(value) < 8:
        raise ValueError("La contrasena debe tener al menos 8 caracteres")
    if len(value) > 128:
        raise ValueError("La contrasena no puede superar 128 caracteres")
    if not any(char.isalpha() for char in value) or not any(char.isdigit() for char in value):
        raise ValueError("La contrasena debe incluir al menos una letra y un numero")
    return value


def _validate_image_url(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    if not value.startswith("/media/"):
        raise ValueError("La imagen debe ser una ruta local /media/...")
    if ".." in value:
        raise ValueError("Ruta de imagen invalida")
    return value


# ---------------------------------------------------------------------------
# Generales
# ---------------------------------------------------------------------------


class MessageOut(BaseModel):
    message: str


class HealthOut(BaseModel):
    status: str
    app: str
    version: str
    time: datetime


# ---------------------------------------------------------------------------
# Autenticacion y usuarios
# ---------------------------------------------------------------------------


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str | None
    role: Role
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None


class CustomerBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str | None = None


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _strip_required(value, "El nombre")

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return _normalize_email(value)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=16, max_length=256)


class LogoutIn(BaseModel):
    refresh_token: str = Field(min_length=16, max_length=256)


class ProfileUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required(value, "El nombre")

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        return validate_password_strength(value)


# ---------------------------------------------------------------------------
# Catalogo
# ---------------------------------------------------------------------------


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    slug: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=300)
    icon: str | None = Field(default=None, max_length=16)
    sort_order: int = Field(default=0, ge=0, le=9999)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _strip_required(value, "El nombre de la categoria")

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if not SLUG_PATTERN.match(value):
            raise ValueError("El slug solo admite minusculas, numeros y guiones")
        return value


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    slug: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=300)
    icon: str | None = Field(default=None, max_length=16)
    sort_order: int | None = Field(default=None, ge=0, le=9999)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required(value, "El nombre de la categoria")

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not SLUG_PATTERN.match(value):
            raise ValueError("El slug solo admite minusculas, numeros y guiones")
        return value


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None
    icon: str | None
    sort_order: int
    is_active: bool
    product_count: int = 0


class CategoryBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    icon: str | None = None


class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category_id: int = Field(gt=0)
    description: str = Field(default="", max_length=3000)
    price_cents: int = Field(ge=0, le=1_000_000_000)
    compare_at_price_cents: int | None = Field(default=None, gt=0, le=1_000_000_000)
    stock: int = Field(default=0, ge=0, le=1_000_000)
    low_stock_threshold: int = Field(default=5, ge=0, le=100_000)
    image_url: str | None = Field(default=None, max_length=400)
    is_active: bool = True
    is_featured: bool = False
    slug: str | None = Field(default=None, max_length=160)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _strip_required(value, "El nombre del producto")

    @field_validator("image_url")
    @classmethod
    def validate_image(cls, value: str | None) -> str | None:
        return _validate_image_url(value)

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if not SLUG_PATTERN.match(value):
            raise ValueError("El slug solo admite minusculas, numeros y guiones")
        return value

    @model_validator(mode="after")
    def validate_prices(self) -> ProductCreate:
        if self.price_cents <= 0:
            raise ValueError("El precio debe ser mayor que cero")
        if (
            self.compare_at_price_cents is not None
            and self.compare_at_price_cents <= self.price_cents
        ):
            raise ValueError("El precio anterior debe ser mayor que el precio actual")
        return self


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    category_id: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=3000)
    price_cents: int | None = Field(default=None, ge=0, le=1_000_000_000)
    compare_at_price_cents: int | None = Field(default=None, gt=0, le=1_000_000_000)
    low_stock_threshold: int | None = Field(default=None, ge=0, le=100_000)
    image_url: str | None = Field(default=None, max_length=400)
    is_active: bool | None = None
    is_featured: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required(value, "El nombre del producto")

    @field_validator("image_url")
    @classmethod
    def validate_image(cls, value: str | None) -> str | None:
        return _validate_image_url(value)


class ProductMini(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    image_url: str | None = None


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str
    price_cents: int
    compare_at_price_cents: int | None
    stock: int
    low_stock_threshold: int
    category_id: int
    category: CategoryBrief
    image_url: str | None
    is_active: bool
    is_featured: bool
    is_on_sale: bool
    discount_percent: int | None
    is_low_stock: bool
    units_sold: int = 0
    created_at: datetime
    updated_at: datetime


class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    page_size: int
    pages: int


class ImageUploadOut(BaseModel):
    image_url: str


class InventoryAdjustIn(BaseModel):
    product_id: int = Field(gt=0)
    delta: int = Field(ge=-1_000_000, le=1_000_000)
    note: str | None = Field(default=None, max_length=255)

    @field_validator("delta")
    @classmethod
    def non_zero_delta(cls, value: int) -> int:
        if value == 0:
            raise ValueError("El ajuste debe ser diferente de cero")
        return value


class InventoryMovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product: ProductMini
    delta: int
    reason: InventoryReason
    order_id: int | None
    created_by: int | None
    note: str | None
    stock_after: int
    created_at: datetime


# ---------------------------------------------------------------------------
# Clientes: direcciones y pedidos
# ---------------------------------------------------------------------------


class AddressBase(BaseModel):
    label: str = Field(default="Casa", min_length=1, max_length=60)
    recipient_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=5, max_length=30)
    line1: str = Field(min_length=5, max_length=255)
    city: str = Field(min_length=2, max_length=100)
    notes: str | None = Field(default=None, max_length=255)
    is_default: bool = False

    @field_validator("label", "recipient_name", "phone", "line1", "city")
    @classmethod
    def clean_required(cls, value: str) -> str:
        return _strip_required(value, "El campo")

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class AddressCreate(AddressBase):
    pass


class AddressUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=60)
    recipient_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=5, max_length=30)
    line1: str | None = Field(default=None, min_length=5, max_length=255)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    notes: str | None = Field(default=None, max_length=255)
    is_default: bool | None = None


class AddressOut(AddressBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class OrderItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=99)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1, max_length=50)
    fulfillment_type: FulfillmentType = FulfillmentType.DELIVERY
    payment_method: PaymentMethod = PaymentMethod.CASH
    address_id: int | None = Field(default=None, gt=0)
    notes: str | None = Field(default=None, max_length=500)
    client_order_id: str | None = Field(default=None, min_length=8, max_length=64)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    unit_price_cents: int
    quantity: int
    line_total_cents: int


class OrderHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_status: OrderStatus | None
    to_status: OrderStatus
    changed_by: int | None
    note: str | None
    created_at: datetime


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    customer_id: int
    customer: CustomerBrief
    status: OrderStatus
    fulfillment_type: FulfillmentType
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    subtotal_cents: int
    delivery_fee_cents: int
    total_cents: int
    address_recipient: str | None
    address_phone: str | None
    address_line1: str | None
    address_city: str | None
    address_notes: str | None
    notes: str | None
    client_order_id: str | None
    created_at: datetime
    updated_at: datetime
    confirmed_at: datetime | None
    ready_at: datetime | None
    delivered_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None
    items: list[OrderItemOut]
    history: list[OrderHistoryOut]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)


class OrderCancelIn(BaseModel):
    reason: str | None = Field(default=None, max_length=300)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class OrderStatusUpdateIn(BaseModel):
    status: OrderStatus
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class OrderPaymentIn(BaseModel):
    note: str | None = Field(default=None, max_length=300)


# ---------------------------------------------------------------------------
# Administracion
# ---------------------------------------------------------------------------


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    role: Role = Role.STAFF

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _strip_required(value, "El nombre")

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        return validate_password_strength(value)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    role: Role | None = None
    is_active: bool | None = None
    new_password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required(value, "El nombre")

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_password_strength(value)


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str | None
    is_active: bool
    created_at: datetime
    order_count: int = 0
    total_spent_cents: int = 0


class StoreConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    store_name: str
    tagline: str
    phone: str
    email: str
    address: str
    currency: str
    currency_symbol: str
    currency_decimals: int
    locale: str
    delivery_fee_cents: int
    pickup_enabled: bool
    delivery_enabled: bool


class StoreConfigUpdate(BaseModel):
    store_name: str = Field(min_length=2, max_length=120)
    tagline: str = Field(default="", max_length=200)
    phone: str = Field(default="", max_length=40)
    email: EmailStr
    address: str = Field(default="", max_length=255)
    currency: str = Field(min_length=3, max_length=3)
    currency_symbol: str = Field(min_length=1, max_length=4)
    currency_decimals: int = Field(ge=0, le=2)
    locale: str = Field(min_length=2, max_length=16)
    delivery_fee_cents: int = Field(ge=0, le=1_000_000_000)
    pickup_enabled: bool = True
    delivery_enabled: bool = True

    @field_validator("store_name")
    @classmethod
    def clean_store_name(cls, value: str) -> str:
        return _strip_required(value, "El nombre de la tienda")

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return _normalize_email(value)

    @model_validator(mode="after")
    def validate_channels(self) -> StoreConfigUpdate:
        if not self.pickup_enabled and not self.delivery_enabled:
            raise ValueError("Debe estar habilitado al menos un metodo de entrega")
        return self


class StatusCount(BaseModel):
    status: OrderStatus
    count: int


class TopProduct(BaseModel):
    product_id: int
    name: str
    units_sold: int
    revenue_cents: int


class RecentOrder(BaseModel):
    id: int
    code: str
    customer_name: str
    total_cents: int
    status: OrderStatus
    payment_status: PaymentStatus
    created_at: datetime


class SalesDay(BaseModel):
    date: str
    revenue_cents: int
    orders: int


class DashboardOut(BaseModel):
    revenue_today_cents: int
    revenue_30d_cents: int
    orders_today: int
    orders_total: int
    orders_open: int
    customers_count: int
    active_products: int
    low_stock_count: int
    orders_by_status: list[StatusCount]
    top_products: list[TopProduct]
    recent_orders: list[RecentOrder]
    sales_last_7_days: list[SalesDay]


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    actor_email: str | None
    action: str
    entity: str
    entity_id: str | None
    detail: dict | None
    created_at: datetime
