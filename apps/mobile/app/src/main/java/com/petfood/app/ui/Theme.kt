package com.petfood.app.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val Brand = Color(0xFF0F766E)
val BrandDark = Color(0xFF0B3B3E)
val BrandMid = Color(0xFF115E59)
val BrandSoft = Color(0xFFF0FDFA)
val BrandBorder = Color(0xFFD5F1EC)
val Cream = Color(0xFFFFFBF5)
val Orange = Color(0xFFF97316)
val OrangeSoft = Color(0xFFFFEDD5)
val Ink = Color(0xFF0F2E2F)
val InkSoft = Color(0xFF48605F)
val Success = Color(0xFF047857)
val SuccessSoft = Color(0xFFD1FAE5)
val Warning = Color(0xFFB45309)
val WarningSoft = Color(0xFFFEF3C7)
val Danger = Color(0xFFBE123C)
val DangerSoft = Color(0xFFFFE4E6)
val Violet = Color(0xFF5B21B6)
val VioletSoft = Color(0xFFEDE9FE)
val Info = Color(0xFF075985)
val InfoSoft = Color(0xFFE0F2FE)
val Indigo = Color(0xFF3730A3)
val IndigoSoft = Color(0xFFE0E7FF)
val NeutralSoft = Color(0xFFE2E8F0)

private val PetFoodColors = lightColorScheme(
    primary = Brand,
    onPrimary = Color.White,
    primaryContainer = Color(0xFFCCFBF1),
    onPrimaryContainer = BrandMid,
    secondary = Orange,
    onSecondary = Color.White,
    secondaryContainer = OrangeSoft,
    onSecondaryContainer = Color(0xFF9A3412),
    background = Cream,
    onBackground = Ink,
    surface = Color.White,
    onSurface = Ink,
    surfaceVariant = BrandSoft,
    onSurfaceVariant = InkSoft,
    outline = Color(0xFFB9D9D4),
    outlineVariant = BrandBorder,
    error = Danger,
    onError = Color.White,
    errorContainer = DangerSoft,
    onErrorContainer = Color(0xFF9F1239),
)

@Composable
fun PetFoodTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = PetFoodColors, content = content)
}

/** Colores (fondo, texto) para las etiquetas de estado de pedido. */
fun statusColors(status: String): Pair<Color, Color> = when (status) {
    "PENDING" -> WarningSoft to Warning
    "CONFIRMED" -> InfoSoft to Info
    "PREPARING" -> VioletSoft to Violet
    "READY" -> Color(0xFFCCFBF1) to BrandMid
    "OUT_FOR_DELIVERY" -> IndigoSoft to Indigo
    "DELIVERED" -> SuccessSoft to Success
    "CANCELLED" -> DangerSoft to Danger
    else -> NeutralSoft to InkSoft
}

fun paymentColors(status: String): Pair<Color, Color> = when (status) {
    "PENDING" -> WarningSoft to Warning
    "PAID" -> SuccessSoft to Success
    else -> NeutralSoft to InkSoft
}
