package com.petfood.app.data

import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter

/** Formatea unidades menores a moneda es-CO: $ 45.900 (0 decimales) o $ 12,50 (2 decimales). */
fun formatMoney(cents: Int?, symbol: String = "$", decimals: Int = 0): String {
    if (cents == null) return "—"
    val negative = cents < 0
    val absolute = kotlin.math.abs(cents.toLong())
    val scale: Long = when (decimals) {
        1 -> 10L
        2 -> 100L
        else -> 1L
    }
    val whole = absolute / scale
    val fraction = absolute % scale
    val grouped = whole.toString().reversed().chunked(3).joinToString(".").reversed()
    val decimalPart = if (decimals > 0) "," + fraction.toString().padStart(decimals, '0') else ""
    val prefix = if (symbol.isNotEmpty()) "$symbol " else ""
    return (if (negative) "-" else "") + prefix + grouped + decimalPart
}

/** Normaliza la dirección de la API: agrega http:// si falta y quita barras o /api/v1 finales. */
fun normalizeBaseUrl(raw: String): String? {
    var value = raw.trim()
    if (value.isEmpty()) return null
    if (!value.startsWith("http://") && !value.startsWith("https://")) {
        value = "http://$value"
    }
    value = value.trimEnd('/')
    if (value.endsWith("/api/v1")) value = value.removeSuffix("/api/v1").trimEnd('/')
    val pattern = Regex("^https?://[A-Za-z0-9.\\-]+(:\\d{1,5})?$")
    if (!pattern.matches(value)) return null
    val port = value.substringAfter("://").substringAfter(":", "")
    if (port.isNotEmpty()) {
        val number = port.toIntOrNull() ?: return null
        if (number !in 1..65535) return null
    }
    return value
}

fun orderStatusLabel(status: String): String = when (status) {
    "PENDING" -> "Pendiente"
    "CONFIRMED" -> "Confirmado"
    "PREPARING" -> "En preparación"
    "READY" -> "Listo"
    "OUT_FOR_DELIVERY" -> "En camino"
    "DELIVERED" -> "Entregado"
    "CANCELLED" -> "Cancelado"
    else -> status
}

fun paymentStatusLabel(status: String): String = when (status) {
    "PENDING" -> "Pago pendiente"
    "PAID" -> "Pagado"
    "REFUNDED" -> "Reembolsado"
    else -> status
}

fun paymentMethodLabel(method: String): String = when (method) {
    "CASH" -> "Efectivo"
    "TRANSFER" -> "Transferencia"
    else -> method
}

fun fulfillmentLabel(type: String): String = when (type) {
    "DELIVERY" -> "Entrega a domicilio"
    "PICKUP" -> "Recoger en tienda"
    else -> type
}

/** Convierte una fecha ISO 8601 (UTC) a la zona horaria local del dispositivo. */
fun formatDate(iso: String?): String {
    if (iso.isNullOrBlank()) return "—"
    return try {
        val parsed = OffsetDateTime.parse(iso).atZoneSameInstant(ZoneId.systemDefault())
        DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm").format(parsed)
    } catch (_: Exception) {
        iso.take(16).replace("T", " ")
    }
}

/** Pasos del seguimiento según el tipo de entrega (máquina de estados del backend). */
fun orderTimeline(fulfillmentType: String): List<String> = buildList {
    add("PENDING")
    add("CONFIRMED")
    add("PREPARING")
    add("READY")
    if (fulfillmentType == "DELIVERY") add("OUT_FOR_DELIVERY")
    add("DELIVERED")
}
