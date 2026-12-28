package com.petfood.app.data

import org.json.JSONArray
import org.json.JSONObject

data class User(
    val id: Int,
    val name: String,
    val email: String,
    val phone: String?,
    val role: String,
)

data class CategoryBrief(
    val id: Int,
    val name: String,
    val slug: String,
    val icon: String?,
)

data class Category(
    val id: Int,
    val name: String,
    val slug: String,
    val icon: String?,
    val productCount: Int,
)

data class Product(
    val id: Int,
    val name: String,
    val slug: String,
    val description: String,
    val priceCents: Int,
    val compareAtPriceCents: Int?,
    val stock: Int,
    val category: CategoryBrief,
    val imageUrl: String?,
    val isActive: Boolean,
    val isFeatured: Boolean,
    val isOnSale: Boolean,
    val discountPercent: Int?,
    val isLowStock: Boolean,
)

data class ProductPage(
    val items: List<Product>,
    val total: Int,
    val page: Int,
    val pages: Int,
)

data class StoreConfig(
    val storeName: String,
    val tagline: String,
    val phone: String,
    val email: String,
    val address: String,
    val currency: String,
    val currencySymbol: String,
    val currencyDecimals: Int,
    val deliveryFeeCents: Int,
    val pickupEnabled: Boolean,
    val deliveryEnabled: Boolean,
)

val DEFAULT_STORE_CONFIG = StoreConfig(
    storeName = "PetFood",
    tagline = "Todo para consentir a tu mascota",
    phone = "",
    email = "",
    address = "",
    currency = "COP",
    currencySymbol = "$",
    currencyDecimals = 0,
    deliveryFeeCents = 0,
    pickupEnabled = true,
    deliveryEnabled = true,
)

data class Address(
    val id: Int,
    val label: String,
    val recipientName: String,
    val phone: String,
    val line1: String,
    val city: String,
    val notes: String?,
    val isDefault: Boolean,
)

data class OrderItem(
    val id: Int,
    val productName: String,
    val unitPriceCents: Int,
    val quantity: Int,
    val lineTotalCents: Int,
)

data class OrderHistory(
    val id: Int,
    val fromStatus: String?,
    val toStatus: String,
    val note: String?,
    val createdAt: String,
)

data class Order(
    val id: Int,
    val code: String,
    val status: String,
    val fulfillmentType: String,
    val paymentMethod: String,
    val paymentStatus: String,
    val subtotalCents: Int,
    val deliveryFeeCents: Int,
    val totalCents: Int,
    val addressRecipient: String?,
    val addressPhone: String?,
    val addressLine1: String?,
    val addressCity: String?,
    val addressNotes: String?,
    val notes: String?,
    val createdAt: String,
    val deliveredAt: String?,
    val cancelledAt: String?,
    val cancellationReason: String?,
    val items: List<OrderItem>,
    val history: List<OrderHistory>,
) {
    val itemCount: Int get() = items.sumOf { it.quantity }
}

data class AuthTokens(
    val accessToken: String,
    val refreshToken: String,
    val user: User,
)

data class CartLine(
    val product: Product,
    val quantity: Int,
)

// ---------------------------------------------------------------------------
// Parseo de respuestas JSON de la API
// ---------------------------------------------------------------------------

internal fun JSONObject.strOrNull(key: String): String? =
    if (isNull(key)) null else optString(key).takeIf { it.isNotEmpty() }

internal fun JSONObject.strOr(key: String, fallback: String = ""): String =
    if (isNull(key)) fallback else optString(key, fallback)

internal fun JSONObject.intOrNull(key: String): Int? = if (isNull(key)) null else optInt(key)

fun parseUser(json: JSONObject): User = User(
    id = json.optInt("id"),
    name = json.strOr("name"),
    email = json.strOr("email"),
    phone = json.strOrNull("phone"),
    role = json.strOr("role", "CUSTOMER"),
)

fun userToJson(user: User): String = JSONObject()
    .put("id", user.id)
    .put("name", user.name)
    .put("email", user.email)
    .put("phone", user.phone ?: JSONObject.NULL)
    .put("role", user.role)
    .toString()

fun parseCategory(json: JSONObject): Category = Category(
    id = json.optInt("id"),
    name = json.strOr("name"),
    slug = json.strOr("slug"),
    icon = json.strOrNull("icon"),
    productCount = json.optInt("product_count"),
)

fun parseProduct(json: JSONObject): Product {
    val category = json.optJSONObject("category") ?: JSONObject()
    return Product(
        id = json.optInt("id"),
        name = json.strOr("name"),
        slug = json.strOr("slug"),
        description = json.strOr("description"),
        priceCents = json.optInt("price_cents"),
        compareAtPriceCents = json.intOrNull("compare_at_price_cents"),
        stock = json.optInt("stock"),
        category = CategoryBrief(
            id = category.optInt("id"),
            name = category.strOr("name"),
            slug = category.strOr("slug"),
            icon = category.strOrNull("icon"),
        ),
        imageUrl = json.strOrNull("image_url"),
        isActive = json.optBoolean("is_active", true),
        isFeatured = json.optBoolean("is_featured", false),
        isOnSale = json.optBoolean("is_on_sale", false),
        discountPercent = json.intOrNull("discount_percent"),
        isLowStock = json.optBoolean("is_low_stock", false),
    )
}

fun parseProductPage(json: JSONObject): ProductPage {
    val items = json.optJSONArray("items") ?: JSONArray()
    return ProductPage(
        items = (0 until items.length()).map { parseProduct(items.getJSONObject(it)) },
        total = json.optInt("total"),
        page = json.optInt("page", 1),
        pages = json.optInt("pages", 1),
    )
}

fun parseStoreConfig(json: JSONObject): StoreConfig = StoreConfig(
    storeName = json.strOr("store_name", "PetFood"),
    tagline = json.strOr("tagline"),
    phone = json.strOr("phone"),
    email = json.strOr("email"),
    address = json.strOr("address"),
    currency = json.strOr("currency", "COP"),
    currencySymbol = json.strOr("currency_symbol", "$"),
    currencyDecimals = json.optInt("currency_decimals", 0),
    deliveryFeeCents = json.optInt("delivery_fee_cents"),
    pickupEnabled = json.optBoolean("pickup_enabled", true),
    deliveryEnabled = json.optBoolean("delivery_enabled", true),
)

fun parseAddress(json: JSONObject): Address = Address(
    id = json.optInt("id"),
    label = json.strOr("label"),
    recipientName = json.strOr("recipient_name"),
    phone = json.strOr("phone"),
    line1 = json.strOr("line1"),
    city = json.strOr("city"),
    notes = json.strOrNull("notes"),
    isDefault = json.optBoolean("is_default", false),
)

fun parseOrder(json: JSONObject): Order {
    val items = json.optJSONArray("items") ?: JSONArray()
    val history = json.optJSONArray("history") ?: JSONArray()
    return Order(
        id = json.optInt("id"),
        code = json.strOr("code"),
        status = json.strOr("status"),
        fulfillmentType = json.strOr("fulfillment_type"),
        paymentMethod = json.strOr("payment_method"),
        paymentStatus = json.strOr("payment_status"),
        subtotalCents = json.optInt("subtotal_cents"),
        deliveryFeeCents = json.optInt("delivery_fee_cents"),
        totalCents = json.optInt("total_cents"),
        addressRecipient = json.strOrNull("address_recipient"),
        addressPhone = json.strOrNull("address_phone"),
        addressLine1 = json.strOrNull("address_line1"),
        addressCity = json.strOrNull("address_city"),
        addressNotes = json.strOrNull("address_notes"),
        notes = json.strOrNull("notes"),
        createdAt = json.strOr("created_at"),
        deliveredAt = json.strOrNull("delivered_at"),
        cancelledAt = json.strOrNull("cancelled_at"),
        cancellationReason = json.strOrNull("cancellation_reason"),
        items = (0 until items.length()).map { index ->
            val item = items.getJSONObject(index)
            OrderItem(
                id = item.optInt("id"),
                productName = item.strOr("product_name"),
                unitPriceCents = item.optInt("unit_price_cents"),
                quantity = item.optInt("quantity"),
                lineTotalCents = item.optInt("line_total_cents"),
            )
        },
        history = (0 until history.length()).map { index ->
            val event = history.getJSONObject(index)
            OrderHistory(
                id = event.optInt("id"),
                fromStatus = event.strOrNull("from_status"),
                toStatus = event.strOr("to_status"),
                note = event.strOrNull("note"),
                createdAt = event.strOr("created_at"),
            )
        },
    )
}

fun parseTokens(json: JSONObject): AuthTokens = AuthTokens(
    accessToken = json.strOr("access_token"),
    refreshToken = json.strOr("refresh_token"),
    user = parseUser(json.optJSONObject("user") ?: JSONObject()),
)
