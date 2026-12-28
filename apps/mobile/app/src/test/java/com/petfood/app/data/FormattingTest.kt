package com.petfood.app.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class FormattingTest {
    @Test
    fun formatMoneyCopWithoutDecimals() {
        assertEquals("$ 45.900", formatMoney(45900))
        assertEquals("$ 4.590.000", formatMoney(4590000))
        assertEquals("$ 0", formatMoney(0))
        assertEquals("-$ 45.000", formatMoney(-45000))
        assertEquals("—", formatMoney(null))
    }

    @Test
    fun formatMoneyWithTwoDecimals() {
        assertEquals("$ 12,50", formatMoney(1250, "$", 2))
        assertEquals("$ 0,05", formatMoney(5, "$", 2))
        assertEquals("$ 45.900,00", formatMoney(4590000, "$", 2))
        assertEquals("$ 1.234,56", formatMoney(123456, "$", 2))
    }

    @Test
    fun normalizeBaseUrlAcceptsLocalAddressesAndCleansPaths() {
        assertEquals("http://192.168.1.20:8000", normalizeBaseUrl("192.168.1.20:8000/"))
        assertEquals("http://192.168.1.20:8000", normalizeBaseUrl("  http://192.168.1.20:8000/api/v1/  "))
        assertEquals("https://petfood.local", normalizeBaseUrl("https://petfood.local"))
        assertEquals("http://localhost:8000", normalizeBaseUrl("localhost:8000"))
    }

    @Test
    fun normalizeBaseUrlRejectsInvalidValues() {
        assertNull(normalizeBaseUrl(""))
        assertNull(normalizeBaseUrl("   "))
        assertNull(normalizeBaseUrl("ftp://192.168.1.20"))
        assertNull(normalizeBaseUrl("http://"))
        assertNull(normalizeBaseUrl("http://192.168.1.20:99999"))
        assertNull(normalizeBaseUrl("http://192.168.1.20:8000/otra/ruta"))
        assertNull(normalizeBaseUrl("http://host con espacios"))
    }

    @Test
    fun orderLabelsAndTimelineFollowBackendStateMachine() {
        assertEquals("Pendiente", orderStatusLabel("PENDING"))
        assertEquals("En camino", orderStatusLabel("OUT_FOR_DELIVERY"))
        assertEquals("Cancelado", orderStatusLabel("CANCELLED"))
        assertEquals("Pagado", paymentStatusLabel("PAID"))
        assertEquals("Efectivo", paymentMethodLabel("CASH"))
        assertEquals("Transferencia", paymentMethodLabel("TRANSFER"))
        assertEquals("Entrega a domicilio", fulfillmentLabel("DELIVERY"))
        assertEquals("Recoger en tienda", fulfillmentLabel("PICKUP"))
        assertEquals(
            listOf("PENDING", "CONFIRMED", "PREPARING", "READY", "OUT_FOR_DELIVERY", "DELIVERED"),
            orderTimeline("DELIVERY"),
        )
        assertEquals(
            listOf("PENDING", "CONFIRMED", "PREPARING", "READY", "DELIVERED"),
            orderTimeline("PICKUP"),
        )
    }

    @Test
    fun formatDateIsTolerant() {
        assertEquals("—", formatDate(null))
        assertEquals("—", formatDate(""))
        val formatted = formatDate("2026-12-28T18:00:00Z")
        assertEquals(16, formatted.length)
        assertEquals('/', formatted[2])
    }
}
