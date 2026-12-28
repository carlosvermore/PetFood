package com.petfood.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.FavoriteBorder
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Phone
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.ShoppingCart
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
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
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.petfood.app.AppViewModel
import com.petfood.app.data.Category
import com.petfood.app.data.Product

// ---------------------------------------------------------------------------
// Estructura raíz
// ---------------------------------------------------------------------------

@Composable
fun PetFoodRoot(vm: AppViewModel) {
    PetFoodTheme {
        when {
            vm.bootstrapping -> SplashScreen()
            vm.serverUrl.isBlank() -> ConnectScreen(vm)
            else -> MainScaffold(vm)
        }
    }
}

@Composable
fun SplashScreen() {
    Box(
        modifier = Modifier.fillMaxSize().background(Cream),
        contentAlignment = Alignment.Center,
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            BrandLogo(fontSize = 42)
            Spacer(Modifier.height(18.dp))
            CircularProgressIndicator(color = Brand, strokeWidth = 3.dp)
            Spacer(Modifier.height(12.dp))
            Text("Conectando con tu tienda…", color = InkSoft, fontSize = 13.sp)
        }
    }
}

@Composable
fun BrandLogo(fontSize: Int = 34) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text("petf", color = BrandMid, fontSize = fontSize.sp, fontWeight = FontWeight.Black)
        Text("🐾", fontSize = (fontSize * 0.8f).sp, modifier = Modifier.padding(horizontal = 2.dp))
        Text("d", color = Brand, fontSize = fontSize.sp, fontWeight = FontWeight.Black)
    }
}

@Composable
fun ScreenHeader(
    title: String,
    subtitle: String? = null,
    onBack: (() -> Unit)? = null,
    actions: @Composable RowScope.() -> Unit = {},
) {
    Row(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (onBack != null) {
            IconButton(onClick = onBack) {
                Icon(Icons.Filled.ArrowBack, contentDescription = "Volver", tint = Ink)
            }
        }
        Column(Modifier.weight(1f)) {
            Text(title, fontSize = 22.sp, fontWeight = FontWeight.Black, color = Ink)
            if (!subtitle.isNullOrBlank()) {
                Text(subtitle, fontSize = 12.sp, color = InkSoft, lineHeight = 16.sp)
            }
        }
        actions()
    }
}

// ---------------------------------------------------------------------------
// Pantalla de conexión con el servidor local
// ---------------------------------------------------------------------------

@Composable
fun ConnectScreen(vm: AppViewModel) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Cream)
            .verticalScroll(rememberScrollState())
            .padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Spacer(Modifier.height(36.dp))
        BrandLogo(fontSize = 42)
        Spacer(Modifier.height(8.dp))
        Text("Tu tienda de mascotas, en tu bolsillo", fontSize = 22.sp, fontWeight = FontWeight.Black, color = Ink, textAlign = TextAlign.Center)
        Spacer(Modifier.height(6.dp))
        Text(
            "Conéctate a la misma red Wi-Fi que el computador donde está abierto PetFood Hub.",
            color = InkSoft,
            fontSize = 14.sp,
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(24.dp))
        PetCard(modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(18.dp)) {
                Text("Dirección del servidor", fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, color = Ink)
                Spacer(Modifier.height(10.dp))
                PetTextField(
                    value = vm.urlInput,
                    onValueChange = { vm.urlInput = it },
                    label = "URL de PetFood Hub",
                    placeholder = "http://192.168.1.20:8000",
                    keyboardType = KeyboardType.Uri,
                    isError = vm.connectError != null,
                )
                if (vm.connectError != null) {
                    Spacer(Modifier.height(8.dp))
                    Text(vm.connectError ?: "", color = Danger, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                }
                Spacer(Modifier.height(14.dp))
                PetButton(
                    text = "Conectar con mi tienda",
                    onClick = { vm.connect() },
                    loading = vm.connecting,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        }
        Spacer(Modifier.height(16.dp))
        PetCard(modifier = Modifier.fillMaxWidth(), background = BrandSoft, border = Color(0xFFCCFBF1)) {
            Column(Modifier.padding(16.dp)) {
                Text("¿Dónde encuentro la dirección?", fontWeight = FontWeight.Bold, color = BrandMid, fontSize = 14.sp)
                Spacer(Modifier.height(6.dp))
                Text(
                    "1. Abre PetFood Hub en el computador de la tienda.\n" +
                        "2. Entra a la pestaña «Servidor».\n" +
                        "3. Copia la dirección de la red local (por ejemplo http://192.168.1.20:8000) o escanea el código QR con la cámara.",
                    color = InkSoft,
                    fontSize = 13.sp,
                    lineHeight = 19.sp,
                )
            }
        }
        Spacer(Modifier.height(24.dp))
    }
}

// ---------------------------------------------------------------------------
// Scaffold principal con navegación inferior
// ---------------------------------------------------------------------------

private data class TabItem(val route: String, val label: String, val icon: ImageVector)

private val TABS = listOf(
    TabItem("home", "Inicio", Icons.Filled.Home),
    TabItem("catalog", "Tienda", Icons.Filled.Search),
    TabItem("cart", "Carrito", Icons.Filled.ShoppingCart),
    TabItem("orders", "Pedidos", Icons.Filled.List),
    TabItem("account", "Cuenta", Icons.Filled.Person),
)

@Composable
fun MainScaffold(vm: AppViewModel) {
    val navController = rememberNavController()
    val snackbarHostState = remember { SnackbarHostState() }
    val backStackEntry by navController.currentBackStackEntryAsState()
    val currentRoute = backStackEntry?.destination?.route
    val showBottomBar = currentRoute in TABS.map { it.route }

    LaunchedEffect(vm.message) {
        val text = vm.message
        if (text != null) {
            snackbarHostState.showSnackbar(text)
            vm.consumeMessage()
        }
    }

    fun goTab(route: String) {
        navController.navigate(route) {
            popUpTo(navController.graph.findStartDestination().id) { saveState = true }
            launchSingleTop = true
            restoreState = true
        }
    }

    Scaffold(
        containerColor = Cream,
        snackbarHost = { SnackbarHost(snackbarHostState) },
        bottomBar = {
            if (showBottomBar) {
                NavigationBar(containerColor = Color.White, tonalElevation = 4.dp) {
                    val cartCount = vm.cart.sumOf { it.quantity }
                    TABS.forEach { tab ->
                        NavigationBarItem(
                            selected = currentRoute == tab.route,
                            onClick = { goTab(tab.route) },
                            icon = {
                                if (tab.route == "cart" && cartCount > 0) {
                                    BadgedBox(badge = { Badge(containerColor = Orange, contentColor = Color.White) { Text(cartCount.toString(), fontSize = 10.sp) } }) {
                                        Icon(tab.icon, contentDescription = tab.label)
                                    }
                                } else {
                                    Icon(tab.icon, contentDescription = tab.label)
                                }
                            },
                            label = { Text(tab.label, fontSize = 11.sp, fontWeight = FontWeight.SemiBold) },
                            colors = NavigationBarItemDefaults.colors(
                                selectedIconColor = Brand,
                                selectedTextColor = Brand,
                                indicatorColor = Color(0xFFCCFBF1),
                                unselectedIconColor = InkSoft,
                                unselectedTextColor = InkSoft,
                            ),
                        )
                    }
                }
            }
        },
    ) { innerPadding ->
        NavHost(
            navController = navController,
            startDestination = "home",
            modifier = Modifier.padding(innerPadding),
        ) {
            composable("home") {
                HomeScreen(
                    vm = vm,
                    onOpenCatalog = { slug ->
                        vm.setCategoryFilter(slug)
                        goTab("catalog")
                    },
                    onOpenProduct = { product -> navController.navigate("product/${product.slug}") },
                )
            }
            composable("catalog") {
                CatalogScreen(vm = vm, onOpenProduct = { product -> navController.navigate("product/${product.slug}") })
            }
            composable(
                "product/{slug}",
                arguments = listOf(navArgument("slug") { type = NavType.StringType }),
            ) { entry ->
                val slug = entry.arguments?.getString("slug").orEmpty()
                ProductDetailScreen(
                    vm = vm,
                    slug = slug,
                    onBack = { navController.popBackStack() },
                    onOpenCart = { goTab("cart") },
                    onRequireLogin = { navController.navigate("login") },
                )
            }
            composable("cart") {
                CartScreen(
                    vm = vm,
                    onGoCatalog = { goTab("catalog") },
                    onOpenProduct = { product -> navController.navigate("product/${product.slug}") },
                    onCheckout = {
                        if (vm.user == null) navController.navigate("login") else navController.navigate("checkout")
                    },
                )
            }
            composable("checkout") {
                CheckoutScreen(
                    vm = vm,
                    onBack = { navController.popBackStack() },
                    onRequireLogin = { navController.navigate("login") },
                    onOrderCreated = { orderId ->
                        navController.navigate("order/$orderId") {
                            popUpTo("home")
                        }
                    },
                )
            }
            composable("orders") {
                OrdersScreen(
                    vm = vm,
                    onOpenOrder = { orderId -> navController.navigate("order/$orderId") },
                    onRequireLogin = { navController.navigate("login") },
                    onGoCatalog = { goTab("catalog") },
                )
            }
            composable(
                "order/{id}",
                arguments = listOf(navArgument("id") { type = NavType.IntType }),
            ) { entry ->
                val orderId = entry.arguments?.getInt("id") ?: 0
                OrderDetailScreen(vm = vm, orderId = orderId, onBack = { navController.popBackStack() })
            }
            composable("account") {
                AccountScreen(
                    vm = vm,
                    onOpenOrders = { goTab("orders") },
                    onOpenAddresses = { navController.navigate("addresses") },
                    onOpenFavorites = { navController.navigate("favorites") },
                    onLogin = { navController.navigate("login") },
                    onRegister = { navController.navigate("register") },
                )
            }
            composable("addresses") {
                AddressesScreen(vm = vm, onBack = { navController.popBackStack() })
            }
            composable("favorites") {
                FavoritesScreen(
                    vm = vm,
                    onBack = { navController.popBackStack() },
                    onOpenProduct = { product -> navController.navigate("product/${product.slug}") },
                )
            }
            composable("login") {
                LoginScreen(
                    vm = vm,
                    onBack = { navController.popBackStack() },
                    onSuccess = { navController.popBackStack() },
                    onGoRegister = { navController.navigate("register") },
                )
            }
            composable("register") {
                RegisterScreen(
                    vm = vm,
                    onBack = { navController.popBackStack() },
                    onSuccess = { navController.popBackStack() },
                    onGoLogin = { navController.popBackStack() },
                )
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Inicio
// ---------------------------------------------------------------------------

@Composable
fun HomeScreen(
    vm: AppViewModel,
    onOpenCatalog: (String?) -> Unit,
    onOpenProduct: (Product) -> Unit,
) {
    val config = vm.storeConfig
    LazyColumn(
        modifier = Modifier.fillMaxSize().background(Cream),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Hola 👋", fontSize = 13.sp, color = InkSoft, fontWeight = FontWeight.SemiBold)
                    Text("¿Qué necesita tu mascota hoy?", fontSize = 21.sp, fontWeight = FontWeight.Black, color = Ink)
                }
                IconButton(onClick = { vm.refreshHome() }) {
                    Icon(Icons.Filled.Refresh, contentDescription = "Actualizar", tint = Brand)
                }
            }
        }
        item {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(24.dp))
                    .background(Brush.linearGradient(listOf(BrandDark, Brand))),
            ) {
                Column(Modifier.padding(20.dp)) {
                    Text(config.storeName, color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.Black)
                    Text(config.tagline, color = Color.White.copy(alpha = 0.9f), fontSize = 14.sp)
                    Spacer(Modifier.height(10.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Filled.LocationOn, contentDescription = null, tint = Color(0xFF99F6E4), modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(4.dp))
                        Text(config.address, color = Color.White.copy(alpha = 0.9f), fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                    Spacer(Modifier.height(14.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        InlineButton(text = "Explorar tienda", background = Orange, foreground = Color.White) {
                            vm.setCategoryFilter(null)
                            onOpenCatalog(null)
                        }
                        InlineButton(text = "Ofertas", background = Color.White.copy(alpha = 0.15f), foreground = Color.White) {
                            if (!vm.filterOnSale) vm.toggleOnSale()
                            onOpenCatalog(null)
                        }
                    }
                }
            }
        }
        if (vm.categories.isNotEmpty()) {
            item {
                Column {
                    SectionHeader("Compra por mascota", actionLabel = "Ver todo") { onOpenCatalog(null) }
                    LazyRow(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        items(vm.categories, key = { it.id }) { category ->
                            CategoryCard(category) { onOpenCatalog(category.slug) }
                        }
                    }
                }
            }
        }
        if (vm.featured.isNotEmpty()) {
            item {
                Column {
                    SectionHeader("Los favoritos de la casa", actionLabel = "Ver más") { onOpenCatalog(null) }
                    Spacer(Modifier.height(4.dp))
                    LazyRow(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        items(vm.featured, key = { it.id }) { product ->
                            HomeProductCard(vm, product) { onOpenProduct(product) }
                        }
                    }
                }
            }
        }
        item {
            PetCard(background = BrandSoft, border = Color(0xFFCCFBF1)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    InfoRow(
                        icon = Icons.Filled.LocationOn,
                        title = if (config.deliveryEnabled) "Entrega a domicilio" else "Recogida en tienda",
                        subtitle = if (config.deliveryEnabled) {
                            "Envío desde ${vm.formatPrice(config.deliveryFeeCents)}${if (config.pickupEnabled) " · también puedes recoger" else ""}"
                        } else {
                            "Recoge tu pedido en ${config.address}"
                        },
                    )
                    DividerLine()
                    InfoRow(
                        icon = Icons.Filled.Phone,
                        title = "¿Necesitas ayuda?",
                        subtitle = listOf(config.phone, config.email).filter { it.isNotBlank() }.joinToString(" · "),
                    )
                    DividerLine()
                    InfoRow(
                        icon = Icons.Filled.ShoppingCart,
                        title = "Pago sencillo y seguro",
                        subtitle = "Efectivo al recibir o transferencia verificada por la tienda.",
                    )
                }
            }
        }
    }
}

@Composable
private fun InlineButton(text: String, background: Color, foreground: Color, onClick: () -> Unit) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(50))
            .background(background)
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 9.dp),
    ) {
        Text(text, color = foreground, fontWeight = FontWeight.Bold, fontSize = 13.sp)
    }
}

@Composable
private fun CategoryCard(category: Category, onClick: () -> Unit) {
    Column(
        modifier = Modifier
            .width(92.dp)
            .clip(RoundedCornerShape(18.dp))
            .background(Color.White)
            .clickable(onClick = onClick)
            .padding(vertical = 12.dp, horizontal = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(
            modifier = Modifier.size(46.dp).clip(CircleShape).background(BrandSoft),
            contentAlignment = Alignment.Center,
        ) {
            Text(category.icon ?: "🐾", fontSize = 24.sp)
        }
        Spacer(Modifier.height(6.dp))
        Text(category.name, fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text("${category.productCount} prod.", fontSize = 10.sp, color = InkSoft)
    }
}

@Composable
private fun HomeProductCard(vm: AppViewModel, product: Product, onClick: () -> Unit) {
    PetCard(modifier = Modifier.width(172.dp).clickable(onClick = onClick)) {
        Column(Modifier.padding(10.dp)) {
            Box {
                ProductImage(
                    url = vm.imageUrl(product.imageUrl),
                    contentDescription = product.name,
                    modifier = Modifier.fillMaxWidth().aspectRatio(1f),
                )
                if (product.isOnSale && product.discountPercent != null) {
                    StatusBadge("-${product.discountPercent}%", Orange, Color.White, Modifier.padding(8.dp).align(Alignment.TopStart))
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
            if (product.compareAtPriceCents != null && product.isOnSale) {
                Text(
                    vm.formatPrice(product.compareAtPriceCents),
                    fontSize = 11.sp,
                    color = InkSoft,
                    textDecoration = TextDecoration.LineThrough,
                )
            }
            Spacer(Modifier.height(8.dp))
            PetButton(
                text = if (product.stock > 0) "Agregar" else "Agotado",
                onClick = { vm.addToCart(product) },
                enabled = product.stock > 0,
                modifier = Modifier.fillMaxWidth().height(38.dp),
            )
        }
    }
}

// ---------------------------------------------------------------------------
// Catálogo
// ---------------------------------------------------------------------------

@Composable
fun CatalogScreen(vm: AppViewModel, onOpenProduct: (Product) -> Unit) {
    var query by remember(vm.filterQuery) { mutableStateOf(vm.filterQuery) }
    var selectedCategory by remember { mutableStateOf<String?>(vm.filterCategory) }
    val keyboard = LocalSoftwareKeyboardController.current
    val hasFilters = vm.filterCategory != null || vm.filterQuery.isNotBlank() || vm.filterOnSale

    LaunchedEffect(Unit) {
        selectedCategory = vm.filterCategory
        vm.loadCatalog()
    }
    LaunchedEffect(vm.filterCategory) { selectedCategory = vm.filterCategory }

    Column(Modifier.fillMaxSize().background(Cream).padding(top = 8.dp)) {
        ScreenHeader(title = "Tienda", subtitle = "Encuentra alimentos, premios y cuidado para cada especie.")
        Column(Modifier.padding(horizontal = 16.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                PetTextField(
                    value = query,
                    onValueChange = { query = it },
                    label = "Buscar productos",
                    modifier = Modifier.weight(1f),
                    placeholder = "Alimento, premio, marca…",
                )
                Spacer(Modifier.width(8.dp))
                Box(
                    modifier = Modifier
                        .size(52.dp)
                        .clip(CircleShape)
                        .background(Brand)
                        .clickable {
                            keyboard?.hide()
                            vm.applySearch(query)
                        },
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(Icons.Filled.Search, contentDescription = "Buscar", tint = Color.White)
                }
            }
            Spacer(Modifier.height(8.dp))
            Row(
                modifier = Modifier.horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                FilterChip(
                    selected = selectedCategory == null,
                    onClick = {
                        selectedCategory = null
                        vm.setCategoryFilter(null)
                    },
                    label = { Text("Todos") },
                    colors = FilterChipDefaults.filterChipColors(selectedContainerColor = Color(0xFFCCFBF1), selectedLabelColor = BrandMid),
                )
                vm.categories.forEach { category ->
                    FilterChip(
                        selected = selectedCategory == category.slug,
                        onClick = {
                            selectedCategory = category.slug
                            vm.setCategoryFilter(category.slug)
                        },
                        label = { Text("${category.icon ?: ""} ${category.name}".trim()) },
                        colors = FilterChipDefaults.filterChipColors(selectedContainerColor = Color(0xFFCCFBF1), selectedLabelColor = BrandMid),
                    )
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                FilterChip(
                    selected = vm.filterOnSale,
                    onClick = { vm.toggleOnSale() },
                    label = { Text("Solo ofertas") },
                    colors = FilterChipDefaults.filterChipColors(selectedContainerColor = OrangeSoft, selectedLabelColor = Color(0xFF9A3412)),
                )
                Spacer(Modifier.weight(1f))
                if (hasFilters) {
                    TextButton(onClick = {
                        query = ""
                        selectedCategory = null
                        vm.clearFilters()
                    }) { Text("Limpiar", color = Brand, fontWeight = FontWeight.Bold) }
                }
            }
            Text("${vm.catalogTotal} productos encontrados", fontSize = 12.sp, color = InkSoft)
        }
        when {
            vm.catalogLoading && vm.products.isEmpty() -> LoadingBox(Modifier.weight(1f))
            vm.catalogError != null && vm.products.isEmpty() -> Box(Modifier.padding(16.dp)) {
                ErrorBox(message = vm.catalogError ?: "", onRetry = { vm.loadCatalog() })
            }
            vm.products.isEmpty() && !vm.catalogLoading -> EmptyBox(
                icon = Icons.Filled.Search,
                title = "Sin resultados",
                message = "No encontramos productos con esos filtros. Prueba con otras palabras o límpialos.",
                actionLabel = if (hasFilters) "Ver todo el catálogo" else null,
                onAction = if (hasFilters) {
                    {
                        query = ""
                        selectedCategory = null
                        vm.clearFilters()
                    }
                } else {
                    null
                },
                modifier = Modifier.weight(1f),
            )
            else -> LazyVerticalGrid(
                columns = GridCells.Fixed(2),
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(16.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                items(vm.products, key = { it.id }) { product ->
                    CatalogProductCard(vm, product) { onOpenProduct(product) }
                }
            }
        }
    }
}

@Composable
private fun CatalogProductCard(vm: AppViewModel, product: Product, onClick: () -> Unit) {
    PetCard(modifier = Modifier.fillMaxWidth().clickable(onClick = onClick)) {
        Column(Modifier.padding(10.dp)) {
            Box {
                ProductImage(
                    url = vm.imageUrl(product.imageUrl),
                    contentDescription = product.name,
                    modifier = Modifier.fillMaxWidth().aspectRatio(1f),
                )
                if (product.isOnSale && product.discountPercent != null) {
                    StatusBadge("-${product.discountPercent}%", Orange, Color.White, Modifier.padding(8.dp).align(Alignment.TopStart))
                }
                if (product.stock <= 0) {
                    StatusBadge("Agotado", Ink.copy(alpha = 0.85f), Color.White, Modifier.padding(8.dp).align(Alignment.BottomStart))
                }
            }
            Spacer(Modifier.height(8.dp))
            Text(
                "${product.category.icon ?: ""} ${product.category.name}".trim(),
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold,
                color = Brand,
            )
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
            Row(verticalAlignment = Alignment.Bottom) {
                Text(vm.formatPrice(product.priceCents), fontSize = 16.sp, fontWeight = FontWeight.Black, color = BrandMid)
                if (product.compareAtPriceCents != null && product.isOnSale) {
                    Spacer(Modifier.width(6.dp))
                    Text(
                        vm.formatPrice(product.compareAtPriceCents),
                        fontSize = 11.sp,
                        color = InkSoft,
                        textDecoration = TextDecoration.LineThrough,
                    )
                }
            }
            if (product.isLowStock && product.stock > 0) {
                Text("¡Últimas ${product.stock} unidades!", fontSize = 11.sp, color = Warning, fontWeight = FontWeight.SemiBold)
            }
            Spacer(Modifier.height(8.dp))
            PetButton(
                text = if (product.stock > 0) "Agregar" else "Agotado",
                onClick = { vm.addToCart(product) },
                enabled = product.stock > 0,
                modifier = Modifier.fillMaxWidth().height(38.dp),
            )
        }
    }
}

// ---------------------------------------------------------------------------
// Detalle de producto
// ---------------------------------------------------------------------------

@Composable
fun ProductDetailScreen(
    vm: AppViewModel,
    slug: String,
    onBack: () -> Unit,
    onOpenCart: () -> Unit,
    onRequireLogin: () -> Unit,
) {
    LaunchedEffect(slug) { vm.loadProduct(slug) }

    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(title = "Producto", onBack = onBack)
        when {
            vm.productLoading -> LoadingBox()
            vm.productError != null -> Box(Modifier.padding(16.dp)) {
                ErrorBox(message = vm.productError ?: "", onRetry = { vm.loadProduct(slug) })
            }
            vm.productDetail == null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("Producto no encontrado", color = InkSoft)
            }
            else -> {
                val product = vm.productDetail!!
                val favorite = vm.isFavorite(product.id)
                var quantity by remember(product.id) { mutableStateOf(1) }
                val maxQuantity = minOf(product.stock, 99)
                LazyColumn(
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp),
                ) {
                    item {
                        Box {
                            ProductImage(
                                url = vm.imageUrl(product.imageUrl),
                                contentDescription = product.name,
                                modifier = Modifier.fillMaxWidth().aspectRatio(1f),
                                iconSize = 72.sp,
                            )
                            Row(Modifier.padding(12.dp).align(Alignment.TopStart), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                if (product.isOnSale && product.discountPercent != null) {
                                    StatusBadge("-${product.discountPercent}% de descuento", Orange, Color.White)
                                }
                                if (product.isFeatured) {
                                    StatusBadge("⭐ Destacado", Color.White, BrandMid)
                                }
                            }
                        }
                    }
                    item {
                        Text(
                            "${product.category.icon ?: ""} ${product.category.name}".trim(),
                            color = Brand,
                            fontWeight = FontWeight.Bold,
                            fontSize = 12.sp,
                        )
                        Spacer(Modifier.height(4.dp))
                        Text(product.name, fontSize = 24.sp, fontWeight = FontWeight.Black, color = Ink, lineHeight = 29.sp)
                        Spacer(Modifier.height(10.dp))
                        Row(verticalAlignment = Alignment.Bottom) {
                            PriceLabel(vm.formatPrice(product.priceCents), fontSize = 28.sp)
                            if (product.compareAtPriceCents != null && product.isOnSale) {
                                Spacer(Modifier.width(10.dp))
                                Text(
                                    vm.formatPrice(product.compareAtPriceCents),
                                    fontSize = 15.sp,
                                    color = InkSoft,
                                    textDecoration = TextDecoration.LineThrough,
                                    modifier = Modifier.padding(bottom = 4.dp),
                                )
                            }
                        }
                        if (product.isOnSale && product.compareAtPriceCents != null) {
                            val savings = product.compareAtPriceCents - product.priceCents
                            Text(
                                "Ahorras ${vm.formatPrice(savings)} en este producto",
                                color = Success,
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Bold,
                            )
                        }
                    }
                    item {
                        when {
                            product.stock <= 0 -> StatusBadge("Agotado temporalmente", DangerSoft, Danger)
                            product.isLowStock -> StatusBadge("¡Apúrate! Solo quedan ${product.stock} unidades", WarningSoft, Warning)
                            else -> StatusBadge("Disponible · ${product.stock} en stock", SuccessSoft, Success)
                        }
                    }
                    item {
                        Text(product.description, color = InkSoft, fontSize = 14.sp, lineHeight = 21.sp)
                    }
                    item {
                        PetCard {
                            Column(Modifier.padding(14.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    QuantityStepper(
                                        quantity = quantity,
                                        onDecrease = { if (quantity > 1) quantity -= 1 },
                                        onIncrease = { if (quantity < maxQuantity) quantity += 1 },
                                        canIncrease = quantity < maxQuantity,
                                    )
                                    Spacer(Modifier.width(12.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text("Cantidad", fontSize = 12.sp, color = InkSoft)
                                        Text("Total: ${vm.formatPrice(product.priceCents * quantity)}", fontWeight = FontWeight.Black, color = BrandMid, fontSize = 15.sp)
                                    }
                                }
                                if (maxQuantity in 1..98) {
                                    Text("Máximo $maxQuantity unidades por pedido según el stock disponible.", fontSize = 11.sp, color = InkSoft, modifier = Modifier.padding(top = 6.dp))
                                }
                                Spacer(Modifier.height(12.dp))
                                PetButton(
                                    text = if (product.stock > 0) "Agregar al carrito" else "Agotado",
                                    onClick = { vm.addToCart(product, quantity) },
                                    enabled = product.stock > 0,
                                    modifier = Modifier.fillMaxWidth(),
                                )
                                Spacer(Modifier.height(8.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    PetButton(
                                        text = "Comprar ahora",
                                        onClick = {
                                            vm.addToCart(product, quantity)
                                            onOpenCart()
                                        },
                                        enabled = product.stock > 0,
                                        containerColor = Orange,
                                        modifier = Modifier.weight(1f),
                                    )
                                    PetOutlinedButton(
                                        text = if (favorite) "♥ En favoritos" else "♡ Guardar",
                                        onClick = {
                                            if (vm.user == null) onRequireLogin() else vm.toggleFavorite(product)
                                        },
                                    )
                                }
                            }
                        }
                    }
                    item {
                        PetCard(background = BrandSoft, border = Color(0xFFCCFBF1)) {
                            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                val config = vm.storeConfig
                                InfoRow(
                                    icon = Icons.Filled.LocationOn,
                                    title = if (config.deliveryEnabled) "Entrega a domicilio" else "Solo recogida en tienda",
                                    subtitle = if (config.deliveryEnabled) {
                                        "Envío de ${vm.formatPrice(config.deliveryFeeCents)} en la ciudad."
                                    } else {
                                        "Te avisamos cuando esté listo para recoger."
                                    },
                                )
                                InfoRow(
                                    icon = Icons.Filled.Favorite,
                                    title = "Cancelación sencilla",
                                    subtitle = "Puedes cancelar sin costo mientras el pedido esté pendiente.",
                                )
                                InfoRow(
                                    icon = Icons.Filled.ShoppingCart,
                                    title = "Pago seguro",
                                    subtitle = "Efectivo al recibir o transferencia verificada por el equipo.",
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Carrito
// ---------------------------------------------------------------------------

@Composable
fun CartScreen(
    vm: AppViewModel,
    onGoCatalog: () -> Unit,
    onOpenProduct: (Product) -> Unit,
    onCheckout: () -> Unit,
) {
    val subtotal = vm.cart.sumOf { it.product.priceCents * it.quantity }
    val itemCount = vm.cart.sumOf { it.quantity }
    val config = vm.storeConfig

    Column(Modifier.fillMaxSize().background(Cream)) {
        ScreenHeader(
            title = "Carrito",
            subtitle = if (itemCount > 0) "$itemCount ${if (itemCount == 1) "producto" else "productos"} en tu carrito" else null,
            actions = {
                if (vm.cart.isNotEmpty()) {
                    TextButton(onClick = { vm.clearCart() }) {
                        Text("Vaciar", color = Danger, fontWeight = FontWeight.Bold)
                    }
                }
            },
        )
        if (vm.cart.isEmpty()) {
            EmptyBox(
                icon = Icons.Filled.ShoppingCart,
                title = "Tu carrito está vacío",
                message = "Explora el catálogo y agrega los productos favoritos de tu mascota.",
                actionLabel = "Ir a la tienda",
                onAction = onGoCatalog,
            )
        } else {
            LazyColumn(
                modifier = Modifier.weight(1f),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                items(vm.cart, key = { it.product.id }) { line ->
                    val product = line.product
                    PetCard {
                        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                            ProductImage(
                                url = vm.imageUrl(product.imageUrl),
                                contentDescription = product.name,
                                modifier = Modifier.size(76.dp).clickable { onOpenProduct(product) },
                                iconSize = 28.sp,
                            )
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f)) {
                                Text(product.name, fontWeight = FontWeight.Bold, fontSize = 14.sp, color = Ink, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                Text("${vm.formatPrice(product.priceCents)} c/u", fontSize = 12.sp, color = InkSoft)
                                Spacer(Modifier.height(6.dp))
                                QuantityStepper(
                                    quantity = line.quantity,
                                    onDecrease = { vm.setQuantity(product.id, line.quantity - 1) },
                                    onIncrease = { vm.setQuantity(product.id, line.quantity + 1) },
                                    canIncrease = line.quantity < minOf(product.stock, 99),
                                )
                            }
                            Column(horizontalAlignment = Alignment.End) {
                                PriceLabel(vm.formatPrice(product.priceCents * line.quantity), fontSize = 15.sp)
                                IconButton(onClick = { vm.removeFromCart(product.id) }) {
                                    Icon(Icons.Filled.Delete, contentDescription = "Quitar del carrito", tint = InkSoft)
                                }
                            }
                        }
                    }
                }
                item {
                    PetCard {
                        Column(Modifier.padding(16.dp)) {
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text("Productos ($itemCount)", color = InkSoft, fontSize = 14.sp)
                                Text(vm.formatPrice(subtotal), fontWeight = FontWeight.Bold, color = Ink)
                            }
                            Spacer(Modifier.height(6.dp))
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text(if (config.deliveryEnabled) "Envío a domicilio" else "Recogida en tienda", color = InkSoft, fontSize = 14.sp)
                                Text(
                                    if (config.deliveryEnabled) "Desde ${vm.formatPrice(config.deliveryFeeCents)}" else "Sin costo",
                                    fontSize = 13.sp,
                                    color = InkSoft,
                                )
                            }
                            Spacer(Modifier.height(10.dp))
                            DividerLine()
                            Spacer(Modifier.height(10.dp))
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                Text("Total productos", fontWeight = FontWeight.ExtraBold, color = Ink, fontSize = 16.sp)
                                PriceLabel(vm.formatPrice(subtotal), fontSize = 22.sp)
                            }
                            Spacer(Modifier.height(4.dp))
                            Text(
                                "El valor del envío y el método de pago se eligen en el siguiente paso. No se realiza ningún cobro en línea.",
                                fontSize = 11.sp,
                                color = InkSoft,
                            )
                            Spacer(Modifier.height(12.dp))
                            PetButton(
                                text = "Continuar con el pedido",
                                onClick = onCheckout,
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                }
            }
        }
    }
}
