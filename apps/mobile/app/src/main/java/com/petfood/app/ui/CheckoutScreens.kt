package com.petfood.app.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.petfood.app.AppViewModel
import com.petfood.app.data.Address
import com.petfood.app.data.Order
import com.petfood.app.data.formatDate
import com.petfood.app.data.fulfillmentLabel
import com.petfood.app.data.orderStatusLabel
import com.petfood.app.data.orderTimeline
import com.petfood.app.data.paymentMethodLabel
import com.petfood.app.data.paymentStatusLabel

// ---------------------------------------------------------------------------
// Checkout
// ---------------------------------------------------------------------------

@Composable
fun CheckoutScreen(
    vm: AppViewModel,
    onBack: () -> Unit,
    onRequireLogin: () -> Unit,
    onOrderCreated: (Int) -> Unit,
) {
    LaunchedEffect(Unit) {
        if (vm.user == null) {
            onRequireLogin()
        } else {
            vm.checkoutError = null
            vm.loadAddresses()
        }
    }

    val config = vm.storeConfig
    var fulfillment by remember { mutableStateOf(if (config.deliveryEnabled) "DELIVERY" else "PICKUP") }
    var payment by remember { mutableStateOf("CASH") }
    var selectedAddressId by remember { mutableStateOf<Int?>(null) }
    var notes by remember { mutableStateOf("") }
    var showAddressForm by remember { mutableStateOf(false) }
    var localError by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(vm.addresses) {
        if (selectedAddressId == null || vm.addresses.none { it.id == selectedAddressId }) {
            selectedAddressId = (vm.addresses.firstOrNull { it.isDefault } ?: vm.addresses.firstOrNull())?.id
        }
        if (vm.addresses.isEmpty()) showAddressForm = true
    }

    val subtotal = vm.cart.sumOf { it.product.priceCents * it.quantity }
    val deliveryFee = if (fulfillment == "DELIVERY") config.deliveryFeeCents else 0
    val total = subtotal + deliveryFee

    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(title = "Finalizar pedido", subtitle = "Elige entrega, pago y confirma tu pedido.", onBack = onBack)
        if (vm.cart.isEmpty()) {
            EmptyBox(
                icon = Icons.Filled.List,
                title = "No hay productos para pagar",
                message = "Agrega productos al carrito antes de finalizar tu pedido.",
                actionLabel = "Volver",
                onAction = onBack,
            )
        } else {
            LazyColumn(
                modifier = Modifier.weight(1f),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                item {
                    StepCard(number = "1", title = "¿Cómo quieres recibir tu pedido?") {
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            SelectableOption(
                                title = "Domicilio",
                                subtitle = if (config.deliveryEnabled) "Envío ${vm.formatPrice(config.deliveryFeeCents)}" else "No disponible",
                                selected = fulfillment == "DELIVERY",
                                enabled = config.deliveryEnabled,
                                modifier = Modifier.weight(1f),
                                onClick = { fulfillment = "DELIVERY" },
                            )
                            SelectableOption(
                                title = "Recoger en tienda",
                                subtitle = if (config.pickupEnabled) "Sin costo de envío" else "No disponible",
                                selected = fulfillment == "PICKUP",
                                enabled = config.pickupEnabled,
                                modifier = Modifier.weight(1f),
                                onClick = { fulfillment = "PICKUP" },
                            )
                        }
                        if (fulfillment == "PICKUP") {
                            Spacer(Modifier.height(10.dp))
                            PetCard(background = BrandSoft, border = Color(0xFFCCFBF1)) {
                                Column(Modifier.padding(12.dp)) {
                                    Text("Recoge en ${config.storeName}", fontWeight = FontWeight.Bold, color = BrandMid, fontSize = 14.sp)
                                    Text(config.address, color = InkSoft, fontSize = 13.sp)
                                    Text("Te avisaremos cuando tu pedido esté listo.", color = InkSoft, fontSize = 12.sp)
                                }
                            }
                        }
                    }
                }
                if (fulfillment == "DELIVERY") {
                    item {
                        PetCard {
                            Column(Modifier.padding(14.dp)) {
                                Text("Dirección de entrega", fontWeight = FontWeight.ExtraBold, color = Ink, fontSize = 15.sp)
                                Spacer(Modifier.height(8.dp))
                                if (vm.addressesLoading) {
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        CircularProgressIndicator(color = Brand, strokeWidth = 2.dp, modifier = Modifier.size(18.dp))
                                        Spacer(Modifier.width(8.dp))
                                        Text("Cargando direcciones…", color = InkSoft, fontSize = 13.sp)
                                    }
                                } else {
                                    vm.addresses.forEach { address ->
                                        AddressOption(
                                            address = address,
                                            selected = selectedAddressId == address.id,
                                            onClick = { selectedAddressId = address.id },
                                        )
                                        Spacer(Modifier.height(8.dp))
                                    }
                                }
                                if (!showAddressForm) {
                                    PetOutlinedButton(
                                        text = "+ Nueva dirección",
                                        onClick = { showAddressForm = true },
                                        modifier = Modifier.fillMaxWidth(),
                                    )
                                } else {
                                    AddressForm(
                                        vm = vm,
                                        defaults = vm.user,
                                        onSaved = { created ->
                                            selectedAddressId = created.id
                                            showAddressForm = false
                                        },
                                    )
                                }
                            }
                        }
                    }
                }
                item {
                    StepCard(number = "2", title = "Método de pago") {
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            SelectableOption(
                                title = "Efectivo",
                                subtitle = "Pagas al recibir o recoger tu pedido.",
                                selected = payment == "CASH",
                                modifier = Modifier.weight(1f),
                                onClick = { payment = "CASH" },
                            )
                            SelectableOption(
                                title = "Transferencia",
                                subtitle = "La tienda verifica el pago y lo confirma.",
                                selected = payment == "TRANSFER",
                                modifier = Modifier.weight(1f),
                                onClick = { payment = "TRANSFER" },
                            )
                        }
                        Spacer(Modifier.height(8.dp))
                        Text(
                            "No se realiza ningún cobro en línea ni se solicitan datos de tarjetas. El pedido queda pendiente hasta que la tienda lo confirme.",
                            fontSize = 11.sp,
                            color = InkSoft,
                        )
                    }
                }
                item {
                    StepCard(number = "3", title = "Notas para tu pedido") {
                        PetTextField(
                            value = notes,
                            onValueChange = { if (it.length <= 500) notes = it },
                            label = "Notas (opcional)",
                            placeholder = "Ej.: llamar al llegar, dejar con el celador…",
                            singleLine = false,
                            minLines = 3,
                        )
                    }
                }
                item {
                    PetCard {
                        Column(Modifier.padding(16.dp)) {
                            Text("Tu pedido", fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, color = Ink)
                            Spacer(Modifier.height(8.dp))
                            vm.cart.forEach { line ->
                                Row(Modifier.fillMaxWidth().padding(vertical = 3.dp), verticalAlignment = Alignment.Top) {
                                    Text(
                                        "${line.quantity} × ${line.product.name}",
                                        modifier = Modifier.weight(1f),
                                        fontSize = 13.sp,
                                        color = Ink,
                                        maxLines = 2,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                    Spacer(Modifier.width(8.dp))
                                    Text(vm.formatPrice(line.product.priceCents * line.quantity), fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = Ink)
                                }
                            }
                            Spacer(Modifier.height(8.dp))
                            DividerLine()
                            Spacer(Modifier.height(8.dp))
                            SummaryRow("Subtotal", vm.formatPrice(subtotal))
                            SummaryRow(if (fulfillment == "DELIVERY") "Envío a domicilio" else "Recogida en tienda", if (deliveryFee == 0) "Gratis" else vm.formatPrice(deliveryFee))
                            Spacer(Modifier.height(6.dp))
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                Text("Total a pagar", fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, color = Ink)
                                PriceLabel(vm.formatPrice(total), fontSize = 22.sp)
                            }
                            val error = localError ?: vm.checkoutError
                            if (error != null) {
                                Spacer(Modifier.height(8.dp))
                                Text(error, color = Danger, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                            }
                            Spacer(Modifier.height(12.dp))
                            PetButton(
                                text = "Confirmar pedido · ${vm.formatPrice(total)}",
                                onClick = {
                                    if (fulfillment == "DELIVERY" && selectedAddressId == null) {
                                        localError = "Selecciona o agrega una dirección de entrega para continuar."
                                    } else {
                                        localError = null
                                        vm.placeOrder(
                                            fulfillment = fulfillment,
                                            payment = payment,
                                            addressId = if (fulfillment == "DELIVERY") selectedAddressId else null,
                                            notes = notes,
                                            onSuccess = { order -> onOrderCreated(order.id) },
                                        )
                                    }
                                },
                                loading = vm.checkoutBusy,
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun StepCard(number: String, title: String, content: @Composable () -> Unit) {
    PetCard {
        Column(Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(
                    modifier = Modifier.size(26.dp).clip(CircleShape).background(Brand),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(number, color = Color.White, fontWeight = FontWeight.Black, fontSize = 13.sp)
                }
                Spacer(Modifier.width(8.dp))
                Text(title, fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = Ink)
            }
            Spacer(Modifier.height(12.dp))
            content()
        }
    }
}

@Composable
private fun SelectableOption(
    title: String,
    subtitle: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
) {
    val borderColor = if (selected) Brand else BrandBorder
    val background = if (selected) BrandSoft else Color.White
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(14.dp))
            .background(background)
            .border(BorderStroke(if (selected) 2.dp else 1.dp, borderColor), RoundedCornerShape(14.dp))
            .clickable(enabled = enabled, onClick = onClick)
            .padding(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(title, fontWeight = FontWeight.Bold, fontSize = 14.sp, color = if (enabled) Ink else InkSoft.copy(alpha = 0.5f), modifier = Modifier.weight(1f))
            if (selected) {
                Icon(Icons.Filled.Check, contentDescription = null, tint = Brand, modifier = Modifier.size(18.dp))
            }
        }
        Spacer(Modifier.height(2.dp))
        Text(subtitle, fontSize = 11.sp, color = InkSoft, lineHeight = 15.sp)
    }
}

@Composable
private fun AddressOption(address: Address, selected: Boolean, onClick: () -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .background(if (selected) BrandSoft else Color.White)
            .border(BorderStroke(if (selected) 2.dp else 1.dp, if (selected) Brand else BrandBorder), RoundedCornerShape(14.dp))
            .clickable(onClick = onClick)
            .padding(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Pill(address.label.ifBlank { "Dirección" })
            if (address.isDefault) {
                Spacer(Modifier.width(6.dp))
                Pill("Principal", background = Color(0xFFCCFBF1), foreground = BrandMid)
            }
            Spacer(Modifier.weight(1f))
            if (selected) {
                Icon(Icons.Filled.Check, contentDescription = "Seleccionada", tint = Brand, modifier = Modifier.size(18.dp))
            }
        }
        Spacer(Modifier.height(6.dp))
        Text(address.recipientName, fontWeight = FontWeight.Bold, color = Ink, fontSize = 14.sp)
        Text("${address.line1} · ${address.city}", color = InkSoft, fontSize = 12.sp)
        Text("Tel. ${address.phone}", color = InkSoft, fontSize = 12.sp)
        if (!address.notes.isNullOrBlank()) {
            Text(address.notes, color = InkSoft, fontSize = 11.sp)
        }
    }
}

@Composable
private fun AddressForm(
    vm: AppViewModel,
    defaults: com.petfood.app.data.User?,
    onSaved: (Address) -> Unit,
) {
    var label by remember { mutableStateOf("Casa") }
    var recipient by remember { mutableStateOf(defaults?.name.orEmpty()) }
    var phone by remember { mutableStateOf(defaults?.phone.orEmpty()) }
    var line1 by remember { mutableStateOf("") }
    var city by remember { mutableStateOf("Bogotá") }
    var notes by remember { mutableStateOf("") }
    var localError by remember { mutableStateOf<String?>(null) }

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .background(BrandSoft)
            .padding(12.dp),
    ) {
        Text("Nueva dirección", fontWeight = FontWeight.Bold, color = Ink, fontSize = 14.sp)
        Spacer(Modifier.height(8.dp))
        PetTextField(
            value = label,
            onValueChange = { label = it },
            label = "Nombre corto",
            placeholder = "Casa, Trabajo…",
            modifier = Modifier.padding(bottom = 8.dp),
        )
        PetTextField(recipient, { recipient = it }, "¿Quién recibe?")
        Spacer(Modifier.height(8.dp))
        PetTextField(phone, { phone = it }, "Teléfono", keyboardType = KeyboardType.Phone)
        Spacer(Modifier.height(8.dp))
        PetTextField(line1, { line1 = it }, "Dirección", placeholder = "Carrera 45 # 12-34, apto 302")
        Spacer(Modifier.height(8.dp))
        PetTextField(city, { city = it }, "Ciudad")
        Spacer(Modifier.height(8.dp))
        PetTextField(notes, { notes = it }, "Indicaciones (opcional)")
        val error = localError ?: vm.addressError
        if (error != null) {
            Spacer(Modifier.height(6.dp))
            Text(error, color = Danger, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
        }
        Spacer(Modifier.height(10.dp))
        PetButton(
            text = "Guardar y usar dirección",
            onClick = {
                if (label.isBlank() || recipient.isBlank() || phone.isBlank() || line1.isBlank() || city.isBlank()) {
                    localError = "Completa nombre corto, quién recibe, teléfono, dirección y ciudad."
                } else {
                    localError = null
                    vm.addAddress(label, recipient, phone, line1, city, notes) { created -> onSaved(created) }
                }
            },
            modifier = Modifier.fillMaxWidth(),
        )
    }
}

@Composable
private fun SummaryRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth().padding(vertical = 2.dp), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = InkSoft, fontSize = 13.sp)
        Text(value, color = Ink, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
    }
}

// ---------------------------------------------------------------------------
// Mis pedidos
// ---------------------------------------------------------------------------

@Composable
fun OrdersScreen(
    vm: AppViewModel,
    onOpenOrder: (Int) -> Unit,
    onRequireLogin: () -> Unit,
    onGoCatalog: () -> Unit,
) {
    LaunchedEffect(Unit) {
        if (vm.user != null) vm.loadOrders()
    }
    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(
            title = "Mis pedidos",
            subtitle = "Revisa el estado y el historial de tus compras.",
            actions = {
                if (vm.user != null) {
                    TextButton(onClick = { vm.loadOrders() }) {
                        Icon(Icons.Filled.Refresh, contentDescription = null, tint = Brand, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(4.dp))
                        Text("Actualizar", color = Brand, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                    }
                }
            },
        )
        when {
            vm.user == null -> EmptyBox(
                icon = Icons.Filled.List,
                title = "Inicia sesión",
                message = "Ingresa con tu cuenta para ver tus pedidos y su seguimiento.",
                actionLabel = "Iniciar sesión",
                onAction = onRequireLogin,
            )
            vm.ordersLoading && vm.orders.isEmpty() -> LoadingBox()
            vm.ordersError != null && vm.orders.isEmpty() -> Box(Modifier.padding(16.dp)) {
                ErrorBox(message = vm.ordersError ?: "", onRetry = { vm.loadOrders() })
            }
            vm.orders.isEmpty() -> EmptyBox(
                icon = Icons.Filled.List,
                title = "Aún no tienes pedidos",
                message = "Cuando hagas tu primera compra aparecerá aquí con su estado actualizado.",
                actionLabel = "Explorar tienda",
                onAction = onGoCatalog,
            )
            else -> LazyColumn(
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                items(vm.orders, key = { it.id }) { order ->
                    OrderCard(vm, order) { onOpenOrder(order.id) }
                }
            }
        }
    }
}

@Composable
private fun OrderCard(vm: AppViewModel, order: Order, onClick: () -> Unit) {
    val (statusBg, statusFg) = statusColors(order.status)
    val (payBg, payFg) = paymentColors(order.paymentStatus)
    ClickableCard(modifier = Modifier.fillMaxWidth(), onClick = onClick) {
        Column(Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(order.code, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, color = Ink)
                    Text(
                        "${formatDate(order.createdAt)} · ${fulfillmentLabel(order.fulfillmentType)}",
                        fontSize = 11.sp,
                        color = InkSoft,
                    )
                }
                StatusBadge(orderStatusLabel(order.status), statusBg, statusFg)
            }
            Spacer(Modifier.height(10.dp))
            DividerLine()
            Spacer(Modifier.height(10.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    order.items.take(2).joinToString(" · ") { "${it.quantity} × ${it.productName}" } +
                        if (order.items.size > 2) " · +${order.items.size - 2} más" else "",
                    fontSize = 12.sp,
                    color = InkSoft,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f),
                )
                Spacer(Modifier.width(8.dp))
                PriceLabel(vm.formatPrice(order.totalCents), fontSize = 17.sp)
            }
            Spacer(Modifier.height(8.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                StatusBadge(paymentStatusLabel(order.paymentStatus), payBg, payFg)
                Spacer(Modifier.weight(1f))
                Text("Ver detalle →", color = Brand, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Detalle de pedido
// ---------------------------------------------------------------------------

@Composable
fun OrderDetailScreen(vm: AppViewModel, orderId: Int, onBack: () -> Unit) {
    LaunchedEffect(orderId) { vm.loadOrder(orderId) }
    var showCancelDialog by remember { mutableStateOf(false) }
    var cancelReason by remember { mutableStateOf("") }

    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(title = "Detalle del pedido", onBack = onBack)
        when {
            vm.orderDetailLoading -> LoadingBox()
            vm.orderDetailError != null -> Box(Modifier.padding(16.dp)) {
                ErrorBox(message = vm.orderDetailError ?: "", onRetry = { vm.loadOrder(orderId) })
            }
            vm.orderDetail == null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("Pedido no encontrado", color = InkSoft)
            }
            else -> {
                val order = vm.orderDetail!!
                val (statusBg, statusFg) = statusColors(order.status)
                val (payBg, payFg) = paymentColors(order.paymentStatus)
                LazyColumn(
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp),
                ) {
                    item {
                        PetCard {
                            Column(Modifier.padding(16.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Column(Modifier.weight(1f)) {
                                        Text("PEDIDO", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = InkSoft)
                                        Text(order.code, fontSize = 20.sp, fontWeight = FontWeight.Black, color = Ink)
                                    }
                                    StatusBadge(orderStatusLabel(order.status), statusBg, statusFg)
                                }
                                Spacer(Modifier.height(6.dp))
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text("Creado el ${formatDate(order.createdAt)}", fontSize = 12.sp, color = InkSoft, modifier = Modifier.weight(1f))
                                    StatusBadge(paymentStatusLabel(order.paymentStatus), payBg, payFg)
                                }
                                Spacer(Modifier.height(8.dp))
                                PriceLabel(vm.formatPrice(order.totalCents), fontSize = 24.sp)
                            }
                        }
                    }
                    item {
                        PetCard {
                            Column(Modifier.padding(16.dp)) {
                                Text("Seguimiento", fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = Ink)
                                Spacer(Modifier.height(10.dp))
                                if (order.status == "CANCELLED") {
                                    Column(
                                        Modifier
                                            .fillMaxWidth()
                                            .clip(RoundedCornerShape(14.dp))
                                            .background(DangerSoft)
                                            .padding(12.dp),
                                    ) {
                                        Text("Pedido cancelado", fontWeight = FontWeight.Bold, color = Danger)
                                        Text(
                                            "${order.cancellationReason ?: "Sin motivo registrado"} · ${formatDate(order.cancelledAt)}",
                                            fontSize = 12.sp,
                                            color = Color(0xFF9F1239),
                                        )
                                        Text("Las unidades volvieron al inventario de la tienda.", fontSize = 11.sp, color = Color(0xFF9F1239))
                                    }
                                } else {
                                    val steps = orderTimeline(order.fulfillmentType)
                                    val currentIndex = steps.indexOf(order.status)
                                    val historyByStatus = buildMap<String, String> {
                                        order.history.forEach { event -> putIfAbsent(event.toStatus, event.createdAt) }
                                    }
                                    steps.forEachIndexed { index, step ->
                                        val done = currentIndex >= 0 && index <= currentIndex
                                        val isCurrent = index == currentIndex
                                        Row(
                                            modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            Box(
                                                modifier = Modifier
                                                    .size(26.dp)
                                                    .clip(CircleShape)
                                                    .background(if (done) Brand else BrandSoft)
                                                    .border(1.dp, if (done) Brand else BrandBorder, CircleShape),
                                                contentAlignment = Alignment.Center,
                                            ) {
                                                if (done) {
                                                    Icon(Icons.Filled.Check, contentDescription = null, tint = Color.White, modifier = Modifier.size(15.dp))
                                                } else {
                                                    Text((index + 1).toString(), fontSize = 11.sp, color = InkSoft, fontWeight = FontWeight.Bold)
                                                }
                                            }
                                            Spacer(Modifier.width(10.dp))
                                            Column(Modifier.weight(1f)) {
                                                Text(
                                                    orderStatusLabel(step),
                                                    fontWeight = if (isCurrent) FontWeight.Black else FontWeight.SemiBold,
                                                    fontSize = 14.sp,
                                                    color = if (done) Ink else InkSoft,
                                                )
                                                val date = historyByStatus[step]
                                                Text(
                                                    if (done && date != null) formatDate(date) else "Pendiente",
                                                    fontSize = 11.sp,
                                                    color = InkSoft,
                                                )
                                            }
                                            if (isCurrent) {
                                                Pill("Estado actual")
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    item {
                        PetCard {
                            Column(Modifier.padding(16.dp)) {
                                Text("Productos", fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = Ink)
                                Spacer(Modifier.height(6.dp))
                                order.items.forEach { item ->
                                    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.Top) {
                                        Column(Modifier.weight(1f)) {
                                            Text(item.productName, fontWeight = FontWeight.SemiBold, fontSize = 13.sp, color = Ink)
                                            Text("${item.quantity} × ${vm.formatPrice(item.unitPriceCents)}", fontSize = 12.sp, color = InkSoft)
                                        }
                                        Text(vm.formatPrice(item.lineTotalCents), fontWeight = FontWeight.Bold, fontSize = 13.sp, color = Ink)
                                    }
                                }
                                Spacer(Modifier.height(8.dp))
                                DividerLine()
                                Spacer(Modifier.height(8.dp))
                                SummaryRow("Subtotal", vm.formatPrice(order.subtotalCents))
                                SummaryRow("Envío", if (order.deliveryFeeCents > 0) vm.formatPrice(order.deliveryFeeCents) else "Sin costo")
                                Row(Modifier.fillMaxWidth().padding(top = 6.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                                    Text("Total", fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = Ink)
                                    PriceLabel(vm.formatPrice(order.totalCents), fontSize = 19.sp)
                                }
                            }
                        }
                    }
                    item {
                        PetCard(background = BrandSoft, border = Color(0xFFCCFBF1)) {
                            Column(Modifier.padding(16.dp)) {
                                Text(fulfillmentLabel(order.fulfillmentType), fontWeight = FontWeight.ExtraBold, fontSize = 14.sp, color = Ink)
                                Spacer(Modifier.height(4.dp))
                                if (order.fulfillmentType == "DELIVERY") {
                                    Text(order.addressRecipient ?: "—", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = Ink)
                                    Text("${order.addressLine1 ?: "—"}, ${order.addressCity ?: "—"}", fontSize = 13.sp, color = InkSoft)
                                    Text("Tel. ${order.addressPhone ?: "—"}", fontSize = 13.sp, color = InkSoft)
                                    if (!order.addressNotes.isNullOrBlank()) {
                                        Text(order.addressNotes, fontSize = 12.sp, color = InkSoft)
                                    }
                                } else {
                                    Text("Recoge en ${vm.storeConfig.storeName}", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = Ink)
                                    Text(vm.storeConfig.address, fontSize = 13.sp, color = InkSoft)
                                    Text("Presenta tu código de pedido al recoger.", fontSize = 12.sp, color = InkSoft)
                                }
                                Spacer(Modifier.height(10.dp))
                                DividerLine()
                                Spacer(Modifier.height(10.dp))
                                Text(
                                    "Pago: ${paymentMethodLabel(order.paymentMethod)} · ${paymentStatusLabel(order.paymentStatus)}",
                                    fontWeight = FontWeight.Bold,
                                    fontSize = 13.sp,
                                    color = Ink,
                                )
                                Text(
                                    when {
                                        order.paymentMethod == "CASH" && order.fulfillmentType == "DELIVERY" -> "Paga en efectivo al recibir tu pedido."
                                        order.paymentMethod == "CASH" -> "Paga en efectivo al recoger en tienda."
                                        order.paymentStatus == "PAID" -> "Transferencia verificada por la tienda."
                                        else -> "La tienda te compartirá los datos para transferir y confirmará el pago al verificarlo."
                                    },
                                    fontSize = 12.sp,
                                    color = InkSoft,
                                )
                                if (!order.notes.isNullOrBlank()) {
                                    Spacer(Modifier.height(8.dp))
                                    Text("Notas: ${order.notes}", fontSize = 12.sp, color = InkSoft)
                                }
                                if (order.history.isNotEmpty()) {
                                    Spacer(Modifier.height(10.dp))
                                    DividerLine()
                                    Spacer(Modifier.height(8.dp))
                                    Text("Historial", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = Ink)
                                    order.history.forEach { event ->
                                        val change = if (event.fromStatus != null) {
                                            "${orderStatusLabel(event.fromStatus)} → ${orderStatusLabel(event.toStatus)}"
                                        } else {
                                            "Creado como ${orderStatusLabel(event.toStatus)}"
                                        }
                                        Text(
                                            "${formatDate(event.createdAt)} · $change" + if (event.note != null) " · ${event.note}" else "",
                                            fontSize = 11.sp,
                                            color = InkSoft,
                                        )
                                    }
                                }
                            }
                        }
                    }
                    if (order.status == "PENDING") {
                        item {
                            PetCard(background = WarningSoft, border = Color(0xFFFDE68A)) {
                                Column(Modifier.padding(14.dp)) {
                                    Text(
                                        "¿Cambiaste de opinión? Aún puedes cancelar sin costo mientras el pedido esté pendiente.",
                                        fontSize = 13.sp,
                                        color = Color(0xFF92400E),
                                    )
                                    Spacer(Modifier.height(10.dp))
                                    PetButton(
                                        text = "Cancelar pedido",
                                        onClick = { showCancelDialog = true },
                                        containerColor = Danger,
                                        modifier = Modifier.fillMaxWidth(),
                                    )
                                }
                            }
                        }
                    }
                    if (order.status == "DELIVERED" && order.paymentStatus == "PENDING") {
                        item {
                            PetCard(background = WarningSoft, border = Color(0xFFFDE68A)) {
                                Text(
                                    "Tu pedido fue entregado; el pago queda pendiente de confirmación por la tienda.",
                                    fontSize = 13.sp,
                                    color = Color(0xFF92400E),
                                    modifier = Modifier.padding(14.dp),
                                )
                            }
                        }
                    }
                }

                if (showCancelDialog) {
                    AlertDialog(
                        onDismissRequest = { showCancelDialog = false },
                        title = { Text("Cancelar pedido", fontWeight = FontWeight.Bold) },
                        text = {
                            Column {
                                Text(
                                    "Los productos volverán al inventario y no se realizará ningún cobro. Esta acción no se puede deshacer.",
                                    fontSize = 13.sp,
                                    color = InkSoft,
                                )
                                Spacer(Modifier.height(10.dp))
                                PetTextField(
                                    value = cancelReason,
                                    onValueChange = { if (it.length <= 300) cancelReason = it },
                                    label = "Motivo (opcional)",
                                    singleLine = false,
                                    minLines = 2,
                                )
                            }
                        },
                        confirmButton = {
                            TextButton(onClick = {
                                vm.cancelOrder(order.id, cancelReason)
                                showCancelDialog = false
                            }) { Text("Sí, cancelar pedido", color = Danger, fontWeight = FontWeight.Bold) }
                        },
                        dismissButton = {
                            TextButton(onClick = { showCancelDialog = false }) { Text("Conservar pedido", color = InkSoft) }
                        },
                    )
                }
            }
        }
    }
}
