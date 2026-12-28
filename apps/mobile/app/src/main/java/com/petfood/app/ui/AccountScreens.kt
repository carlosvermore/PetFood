package com.petfood.app.ui

import android.util.Patterns
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.FavoriteBorder
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Person
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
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
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.petfood.app.AppViewModel
import com.petfood.app.data.Product
import com.petfood.app.data.User

// ---------------------------------------------------------------------------
// Mi cuenta
// ---------------------------------------------------------------------------

@Composable
fun AccountScreen(
    vm: AppViewModel,
    onOpenOrders: () -> Unit,
    onOpenAddresses: () -> Unit,
    onOpenFavorites: () -> Unit,
    onLogin: () -> Unit,
    onRegister: () -> Unit,
) {
    val config = vm.storeConfig
    Column(
        modifier = Modifier.fillMaxSize().background(Cream).verticalScroll(rememberScrollState()),
    ) {
        ScreenHeader(title = "Mi cuenta", subtitle = "Tu perfil, pedidos y preferencias.")
        Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            val account = vm.user
            if (account == null) {
                PetCard {
                    Column(Modifier.padding(18.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Box(
                            modifier = Modifier.size(64.dp).clip(CircleShape).background(BrandSoft),
                            contentAlignment = Alignment.Center,
                        ) {
                            Icon(Icons.Filled.Person, contentDescription = null, tint = Brand, modifier = Modifier.size(32.dp))
                        }
                        Spacer(Modifier.height(10.dp))
                        Text("Ingresa a tu cuenta", fontWeight = FontWeight.ExtraBold, fontSize = 18.sp, color = Ink)
                        Spacer(Modifier.height(4.dp))
                        Text(
                            "Guarda tus direcciones, marca favoritos y sigue el estado de tus pedidos.",
                            color = InkSoft,
                            fontSize = 13.sp,
                            textAlign = TextAlign.Center,
                        )
                        Spacer(Modifier.height(14.dp))
                        PetButton(text = "Iniciar sesión", onClick = onLogin, modifier = Modifier.fillMaxWidth())
                        Spacer(Modifier.height(8.dp))
                        PetOutlinedButton(text = "Crear mi cuenta", onClick = onRegister, modifier = Modifier.fillMaxWidth())
                    }
                }
            } else {
                ProfileCard(account)
                PetCard {
                    Column(Modifier.padding(vertical = 6.dp)) {
                        AccountMenuRow(Icons.Filled.List, "Mis pedidos", "Sigue el estado de tus compras", onOpenOrders)
                        DividerLine(Modifier.padding(horizontal = 14.dp))
                        AccountMenuRow(Icons.Filled.LocationOn, "Mis direcciones", "Guarda tus direcciones de entrega", onOpenAddresses)
                        DividerLine(Modifier.padding(horizontal = 14.dp))
                        AccountMenuRow(Icons.Filled.Favorite, "Mis favoritos", "Los productos que guardaste", onOpenFavorites)
                    }
                }
                PetButton(
                    text = "Cerrar sesión",
                    onClick = { vm.logout() },
                    containerColor = DangerSoft,
                    contentColor = Danger,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            PetCard(background = BrandSoft, border = Color(0xFFCCFBF1)) {
                Column(Modifier.padding(16.dp)) {
                    Text(config.storeName, fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = BrandMid)
                    if (config.tagline.isNotBlank()) Text(config.tagline, fontSize = 12.sp, color = InkSoft)
                    Spacer(Modifier.height(6.dp))
                    Text("📍 ${config.address}", fontSize = 12.sp, color = InkSoft)
                    Text("📞 ${config.phone}", fontSize = 12.sp, color = InkSoft)
                    Text("✉️ ${config.email}", fontSize = 12.sp, color = InkSoft)
                }
            }
            if (vm.user != null) {
                PetCard {
                    Column(Modifier.padding(16.dp)) {
                        Text("Servidor conectado", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = Ink)
                        Text(vm.serverUrl, fontSize = 12.sp, color = InkSoft)
                        Spacer(Modifier.height(8.dp))
                        PetOutlinedButton(
                            text = "Cambiar de servidor",
                            onClick = { vm.disconnect() },
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                }
            }
            Text(
                "PetFood · Versión 1.0.0\nProyecto académico de Calidad de Software",
                fontSize = 11.sp,
                color = InkSoft,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp),
            )
        }
    }
}

@Composable
private fun ProfileCard(user: User) {
    PetCard {
        Row(Modifier.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(
                modifier = Modifier.size(56.dp).clip(CircleShape).background(Brand),
                contentAlignment = Alignment.Center,
            ) {
                Text(user.name.trim().take(1).uppercase().ifBlank { "?" }, color = Color.White, fontWeight = FontWeight.Black, fontSize = 22.sp)
            }
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                Text(user.name, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp, color = Ink)
                Text(user.email, fontSize = 12.sp, color = InkSoft)
                if (!user.phone.isNullOrBlank()) {
                    Text("Tel. ${user.phone}", fontSize = 12.sp, color = InkSoft)
                }
                Spacer(Modifier.height(4.dp))
                Pill(if (user.role == "CUSTOMER") "Cliente" else user.role)
            }
        }
    }
}

@Composable
private fun AccountMenuRow(icon: ImageVector, title: String, subtitle: String, onClick: () -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            modifier = Modifier.size(38.dp).clip(RoundedCornerShape(12.dp)).background(BrandSoft),
            contentAlignment = Alignment.Center,
        ) {
            Icon(icon, contentDescription = null, tint = Brand, modifier = Modifier.size(20.dp))
        }
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(title, fontWeight = FontWeight.Bold, fontSize = 14.sp, color = Ink)
            Text(subtitle, fontSize = 11.sp, color = InkSoft)
        }
        Text("›", fontSize = 22.sp, color = InkSoft)
    }
}

// ---------------------------------------------------------------------------
// Direcciones
// ---------------------------------------------------------------------------

@Composable
fun AddressesScreen(vm: AppViewModel, onBack: () -> Unit) {
    LaunchedEffect(Unit) { vm.loadAddresses() }
    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(title = "Mis direcciones", subtitle = "Agiliza tus próximos pedidos a domicilio.", onBack = onBack)
        LazyColumn(
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (vm.addressesLoading && vm.addresses.isEmpty()) {
                item { LoadingBox() }
            }
            if (vm.addresses.isEmpty() && !vm.addressesLoading) {
                item {
                    Text(
                        "Aún no tienes direcciones guardadas. Agrega la primera para recibir tus pedidos.",
                        color = InkSoft,
                        fontSize = 13.sp,
                        modifier = Modifier.padding(horizontal = 4.dp),
                    )
                }
            }
            items(vm.addresses, key = { it.id }) { address ->
                PetCard {
                    Column(Modifier.padding(14.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Pill(address.label.ifBlank { "Dirección" })
                            if (address.isDefault) {
                                Spacer(Modifier.width(6.dp))
                                Pill("Principal", background = Color(0xFFCCFBF1), foreground = BrandMid)
                            }
                            Spacer(Modifier.weight(1f))
                            TextButton(onClick = { vm.deleteAddress(address.id) }) {
                                Text("Eliminar", color = Danger, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                            }
                        }
                        Text(address.recipientName, fontWeight = FontWeight.Bold, color = Ink, fontSize = 14.sp)
                        Text(address.line1, color = InkSoft, fontSize = 13.sp)
                        Text("${address.city} · Tel. ${address.phone}", color = InkSoft, fontSize = 12.sp)
                        if (!address.notes.isNullOrBlank()) {
                            Text(address.notes, color = InkSoft, fontSize = 12.sp)
                        }
                    }
                }
            }
            item {
                NewAddressCard(vm)
            }
            if (!vm.addressError.isNullOrBlank()) {
                item {
                    Text(vm.addressError ?: "", color = Danger, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
    }
}

@Composable
private fun NewAddressCard(vm: AppViewModel) {
    val user = vm.user
    var label by remember { mutableStateOf("Casa") }
    var recipient by remember(user) { mutableStateOf(user?.name.orEmpty()) }
    var phone by remember(user) { mutableStateOf(user?.phone.orEmpty()) }
    var line1 by remember { mutableStateOf("") }
    var city by remember { mutableStateOf("Bogotá") }
    var notes by remember { mutableStateOf("") }
    var localError by remember { mutableStateOf<String?>(null) }
    var savedMessage by remember { mutableStateOf<String?>(null) }

    PetCard {
        Column(Modifier.padding(14.dp)) {
            Text("Agregar dirección", fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, color = Ink)
            Spacer(Modifier.height(10.dp))
            PetTextField(label, { label = it }, "Nombre corto", placeholder = "Casa, Trabajo…")
            Spacer(Modifier.height(8.dp))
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
            if (savedMessage != null) {
                Spacer(Modifier.height(6.dp))
                Text(savedMessage ?: "", color = Success, fontSize = 12.sp, fontWeight = FontWeight.Bold)
            }
            Spacer(Modifier.height(10.dp))
            PetButton(
                text = "Guardar dirección",
                onClick = {
                    savedMessage = null
                    if (label.isBlank() || recipient.isBlank() || phone.isBlank() || line1.isBlank() || city.isBlank()) {
                        localError = "Completa nombre corto, quién recibe, teléfono, dirección y ciudad."
                    } else {
                        localError = null
                        vm.addAddress(label, recipient, phone, line1, city, notes) { created ->
                            line1 = ""
                            notes = ""
                            savedMessage = "Dirección «${created.label}» guardada."
                        }
                    }
                },
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

// ---------------------------------------------------------------------------
// Favoritos
// ---------------------------------------------------------------------------

@Composable
fun FavoritesScreen(vm: AppViewModel, onBack: () -> Unit, onOpenProduct: (Product) -> Unit) {
    LaunchedEffect(Unit) {
        if (vm.user != null) vm.loadFavorites()
    }
    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(title = "Mis favoritos", subtitle = "Los productos que guardaste para después.", onBack = onBack)
        when {
            vm.favoritesLoading && vm.favorites.isEmpty() -> LoadingBox()
            vm.favorites.isEmpty() -> EmptyBox(
                icon = Icons.Filled.FavoriteBorder,
                title = "Todavía no tienes favoritos",
                message = "Toca el corazón en cualquier producto del catálogo para guardarlo aquí.",
            )
            else -> LazyVerticalGrid(
                columns = GridCells.Fixed(2),
                contentPadding = PaddingValues(16.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                items(vm.favorites, key = { it.id }) { product ->
                    FavoriteCard(vm, product, onClick = { onOpenProduct(product) })
                }
            }
        }
    }
}

@Composable
private fun FavoriteCard(vm: AppViewModel, product: Product, onClick: () -> Unit) {
    PetCard(modifier = Modifier.fillMaxWidth().clickable(onClick = onClick)) {
        Column(Modifier.padding(10.dp)) {
            Box {
                ProductImage(
                    url = vm.imageUrl(product.imageUrl),
                    contentDescription = product.name,
                    modifier = Modifier.fillMaxWidth().aspectRatio(1f),
                )
                Box(
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(6.dp)
                        .size(34.dp)
                        .clip(CircleShape)
                        .background(Color.White.copy(alpha = 0.92f))
                        .clickable { vm.toggleFavorite(product) },
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(Icons.Filled.Favorite, contentDescription = "Quitar de favoritos", tint = Danger, modifier = Modifier.size(18.dp))
                }
            }
            Spacer(Modifier.height(8.dp))
            Text(
                product.name,
                fontSize = 13.sp,
                fontWeight = FontWeight.Bold,
                color = Ink,
                maxLines = 2,
                minLines = 2,
                overflow = TextOverflow.Ellipsis,
                lineHeight = 17.sp,
            )
            Spacer(Modifier.height(4.dp))
            Text(vm.formatPrice(product.priceCents), fontSize = 16.sp, fontWeight = FontWeight.Black, color = BrandMid)
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                PetButton(
                    text = if (product.stock > 0) "Agregar" else "Agotado",
                    onClick = { vm.addToCart(product) },
                    enabled = product.stock > 0,
                    modifier = Modifier.weight(1f).height(38.dp),
                )
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Iniciar sesión y registro
// ---------------------------------------------------------------------------

@Composable
fun LoginScreen(
    vm: AppViewModel,
    onBack: () -> Unit,
    onSuccess: () -> Unit,
    onGoRegister: () -> Unit,
) {
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var localError by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) { vm.clearAuthError() }

    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(title = "Iniciar sesión", subtitle = "Entra para seguir tus pedidos y guardar tus favoritos.", onBack = onBack)
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            PetCard {
                Column(Modifier.padding(16.dp)) {
                    BrandLogo(fontSize = 28)
                    Spacer(Modifier.height(12.dp))
                    PetTextField(
                        value = email,
                        onValueChange = { email = it },
                        label = "Correo electrónico",
                        keyboardType = KeyboardType.Email,
                    )
                    Spacer(Modifier.height(10.dp))
                    PetTextField(
                        value = password,
                        onValueChange = { password = it },
                        label = "Contraseña",
                        keyboardType = KeyboardType.Password,
                        visualTransformation = PasswordVisualTransformation(),
                    )
                    val error = localError ?: vm.authError
                    if (error != null) {
                        Spacer(Modifier.height(8.dp))
                        Text(error, color = Danger, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                    }
                    Spacer(Modifier.height(12.dp))
                    PetButton(
                        text = "Ingresar",
                        onClick = {
                            if (email.isBlank() || password.isBlank()) {
                                localError = "Completa correo y contraseña para ingresar."
                            } else {
                                localError = null
                                vm.login(email, password) { onSuccess() }
                            }
                        },
                        loading = vm.authBusy,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
            TextButton(onClick = onGoRegister, modifier = Modifier.fillMaxWidth()) {
                Text("¿No tienes cuenta? ", color = InkSoft, fontSize = 13.sp)
                Text("Regístrate gratis", color = Brand, fontWeight = FontWeight.Bold, fontSize = 13.sp)
            }
        }
    }
}

@Composable
fun RegisterScreen(
    vm: AppViewModel,
    onBack: () -> Unit,
    onSuccess: () -> Unit,
    onGoLogin: () -> Unit,
) {
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var confirm by remember { mutableStateOf("") }
    var localError by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) { vm.clearAuthError() }

    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(title = "Crear cuenta", subtitle = "Únete a PetFood y consiente a tu mascota.", onBack = onBack)
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            PetCard {
                Column(Modifier.padding(16.dp)) {
                    BrandLogo(fontSize = 28)
                    Spacer(Modifier.height(12.dp))
                    PetTextField(name, { name = it }, "Nombre completo")
                    Spacer(Modifier.height(10.dp))
                    PetTextField(email, { email = it }, "Correo electrónico", keyboardType = KeyboardType.Email)
                    Spacer(Modifier.height(10.dp))
                    PetTextField(phone, { phone = it }, "Teléfono (opcional)", keyboardType = KeyboardType.Phone)
                    Spacer(Modifier.height(10.dp))
                    PetTextField(
                        password,
                        { password = it },
                        "Contraseña",
                        keyboardType = KeyboardType.Password,
                        visualTransformation = PasswordVisualTransformation(),
                    )
                    Spacer(Modifier.height(10.dp))
                    PetTextField(
                        confirm,
                        { confirm = it },
                        "Confirmar contraseña",
                        keyboardType = KeyboardType.Password,
                        visualTransformation = PasswordVisualTransformation(),
                    )
                    Text(
                        "Mínimo 8 caracteres, combinando letras y números.",
                        fontSize = 11.sp,
                        color = InkSoft,
                        modifier = Modifier.padding(top = 6.dp),
                    )
                    val error = localError ?: vm.authError
                    if (error != null) {
                        Spacer(Modifier.height(8.dp))
                        Text(error, color = Danger, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                    }
                    Spacer(Modifier.height(12.dp))
                    PetButton(
                        text = "Crear mi cuenta",
                        onClick = {
                            val problem = when {
                                name.trim().length < 2 -> "Escribe tu nombre completo."
                                !Patterns.EMAIL_ADDRESS.matcher(email.trim()).matches() -> "Ingresa un correo electrónico válido."
                                password.length < 8 -> "La contraseña debe tener al menos 8 caracteres."
                                !password.any { it.isDigit() } || !password.any { it.isLetter() } -> "La contraseña debe combinar letras y números."
                                password != confirm -> "Las contraseñas no coinciden."
                                else -> null
                            }
                            if (problem != null) {
                                localError = problem
                            } else {
                                localError = null
                                vm.register(name, email, phone, password) { onSuccess() }
                            }
                        },
                        loading = vm.authBusy,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
            TextButton(onClick = onGoLogin, modifier = Modifier.fillMaxWidth()) {
                Text("¿Ya tienes cuenta? ", color = InkSoft, fontSize = 13.sp)
                Text("Inicia sesión", color = Brand, fontWeight = FontWeight.Bold, fontSize = 13.sp)
            }
        }
    }
}
