package com.petfood.app

import android.app.Application
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import com.petfood.app.data.ApiClient
import com.petfood.app.data.ApiException
import com.petfood.app.data.DEFAULT_STORE_CONFIG
import com.petfood.app.data.Address
import com.petfood.app.data.CartLine
import com.petfood.app.data.Category
import com.petfood.app.data.Order
import com.petfood.app.data.Product
import com.petfood.app.data.SessionStore
import com.petfood.app.data.StoreConfig
import com.petfood.app.data.User
import com.petfood.app.data.formatMoney
import com.petfood.app.data.normalizeBaseUrl
import java.util.UUID
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

/** Estado y lógica de la app de clientes PetFood (patrón MVVM con estado observable). */
class AppViewModel(application: Application) : AndroidViewModel(application) {
    private val session = SessionStore(application)
    private val api = ApiClient(session)

    // ------------------------------------------------------------------ servidor
    var bootstrapping by mutableStateOf(true)
        private set
    var serverUrl by mutableStateOf("")
        private set
    var urlInput by mutableStateOf(session.baseUrl)
    var connecting by mutableStateOf(false)
        private set
    var connectError by mutableStateOf<String?>(null)
        private set
    var storeConfig by mutableStateOf(DEFAULT_STORE_CONFIG)
        private set

    // ------------------------------------------------------------------ inicio
    var categories by mutableStateOf<List<Category>>(emptyList())
        private set
    var featured by mutableStateOf<List<Product>>(emptyList())
        private set
    var homeLoading by mutableStateOf(false)
        private set

    // ------------------------------------------------------------------ catálogo
    var products by mutableStateOf<List<Product>>(emptyList())
        private set
    var catalogLoading by mutableStateOf(false)
        private set
    var catalogError by mutableStateOf<String?>(null)
        private set
    var catalogTotal by mutableStateOf(0)
        private set
    var filterCategory by mutableStateOf<String?>(null)
        private set
    var filterQuery by mutableStateOf("")
        private set
    var filterOnSale by mutableStateOf(false)
        private set

    var productDetail by mutableStateOf<Product?>(null)
        private set
    var productLoading by mutableStateOf(false)
        private set
    var productError by mutableStateOf<String?>(null)
        private set

    // ------------------------------------------------------------------ sesión
    var user by mutableStateOf<User?>(session.user())
        private set
    var authBusy by mutableStateOf(false)
        private set
    var authError by mutableStateOf<String?>(null)

    // ------------------------------------------------------------------ carrito
    var cart by mutableStateOf<List<CartLine>>(emptyList())
        private set

    // ------------------------------------------------------------------ direcciones
    var addresses by mutableStateOf<List<Address>>(emptyList())
        private set
    var addressesLoading by mutableStateOf(false)
        private set
    var addressError by mutableStateOf<String?>(null)

    // ------------------------------------------------------------------ checkout
    var checkoutBusy by mutableStateOf(false)
        private set
    var checkoutError by mutableStateOf<String?>(null)

    // ------------------------------------------------------------------ pedidos
    var orders by mutableStateOf<List<Order>>(emptyList())
        private set
    var ordersLoading by mutableStateOf(false)
        private set
    var ordersError by mutableStateOf<String?>(null)
    var orderDetail by mutableStateOf<Order?>(null)
        private set
    var orderDetailLoading by mutableStateOf(false)
        private set
    var orderDetailError by mutableStateOf<String?>(null)

    // ------------------------------------------------------------------ favoritos
    var favorites by mutableStateOf<List<Product>>(emptyList())
        private set
    var favoritesLoading by mutableStateOf(false)
        private set

    // ------------------------------------------------------------------ avisos
    var message by mutableStateOf<String?>(null)

    init {
        api.onSessionExpired = {
            viewModelScope.launch {
                user = null
                orders = emptyList()
                addresses = emptyList()
                favorites = emptyList()
                message = "Tu sesión expiró. Inicia sesión nuevamente."
            }
        }
        val saved = session.baseUrl
        urlInput = saved
        if (saved.isBlank()) {
            bootstrapping = false
        } else {
            connectTo(saved)
        }
    }

    private suspend fun <T> io(block: () -> T): T = withContext(Dispatchers.IO) { block() }

    fun consumeMessage() {
        message = null
    }

    fun formatPrice(cents: Int): String =
        formatMoney(cents, storeConfig.currencySymbol, storeConfig.currencyDecimals)

    fun imageUrl(path: String?): String? {
        if (path.isNullOrBlank()) return null
        return if (path.startsWith("http://") || path.startsWith("https://")) path else serverUrl + path
    }

    // =================================================================== servidor
    fun connect() {
        if (connecting) return
        val normalized = normalizeBaseUrl(urlInput)
        if (normalized == null) {
            connectError = "Escribe una dirección válida, por ejemplo http://192.168.1.20:8000"
            return
        }
        urlInput = normalized
        connectTo(normalized)
    }

    private fun connectTo(url: String) {
        connecting = true
        connectError = null
        viewModelScope.launch {
            try {
                session.baseUrl = url
                val config = io { api.getStoreConfig() }
                val cats = io { api.getCategories() }
                val feat = io { api.getProducts(featured = true, pageSize = 8).items }
                if (session.refreshToken != null) {
                    io { api.refreshSession() }
                }
                storeConfig = config
                categories = cats
                featured = feat
                serverUrl = url
                user = session.user()
                if (user != null) {
                    favorites = runCatching { io { api.getFavorites() } }.getOrDefault(emptyList())
                }
            } catch (e: ApiException) {
                connectError = e.message ?: "No se pudo conectar con el servidor."
            } catch (_: Exception) {
                connectError = "No se pudo conectar con el servidor."
            } finally {
                connecting = false
                bootstrapping = false
            }
        }
    }

    /** Vuelve a la pantalla de conexión para apuntar a otro servidor. */
    fun disconnect() {
        session.clearSession()
        user = null
        cart = emptyList()
        orders = emptyList()
        addresses = emptyList()
        favorites = emptyList()
        orderDetail = null
        serverUrl = ""
        connectError = null
        urlInput = session.baseUrl
    }

    fun refreshHome() {
        viewModelScope.launch {
            homeLoading = true
            try {
                val config = io { api.getStoreConfig() }
                val cats = io { api.getCategories() }
                val feat = io { api.getProducts(featured = true, pageSize = 8).items }
                storeConfig = config
                categories = cats
                featured = feat
            } catch (e: ApiException) {
                message = e.message
            } finally {
                homeLoading = false
            }
        }
    }

    // =================================================================== catálogo
    fun loadCatalog() {
        viewModelScope.launch {
            catalogLoading = true
            catalogError = null
            try {
                val page = io {
                    api.getProducts(
                        query = filterQuery.ifBlank { null },
                        category = filterCategory,
                        onSale = if (filterOnSale) true else null,
                        pageSize = 40,
                    )
                }
                products = page.items
                catalogTotal = page.total
            } catch (e: ApiException) {
                catalogError = e.message
            } finally {
                catalogLoading = false
            }
        }
    }

    fun setCategoryFilter(slug: String?) {
        filterCategory = slug
        loadCatalog()
    }

    fun applySearch(query: String) {
        filterQuery = query.trim()
        loadCatalog()
    }

    fun toggleOnSale() {
        filterOnSale = !filterOnSale
        loadCatalog()
    }

    fun clearFilters() {
        filterCategory = null
        filterQuery = ""
        filterOnSale = false
        loadCatalog()
    }

    fun loadProduct(slug: String) {
        viewModelScope.launch {
            productLoading = true
            productError = null
            productDetail = null
            try {
                productDetail = io { api.getProduct(slug) }
            } catch (e: ApiException) {
                productError = e.message
            } finally {
                productLoading = false
            }
        }
    }

    // =================================================================== sesión
    fun clearAuthError() {
        authError = null
    }

    fun login(email: String, password: String, onSuccess: () -> Unit) {
        if (authBusy) return
        authBusy = true
        authError = null
        viewModelScope.launch {
            try {
                val logged = io { api.login(email.trim(), password) }
                user = logged
                onSuccess()
                favorites = runCatching { io { api.getFavorites() } }.getOrDefault(emptyList())
            } catch (e: ApiException) {
                authError = e.message
            } finally {
                authBusy = false
            }
        }
    }

    fun register(
        name: String,
        email: String,
        phone: String,
        password: String,
        onSuccess: () -> Unit,
    ) {
        if (authBusy) return
        authBusy = true
        authError = null
        viewModelScope.launch {
            try {
                val created = io { api.register(name.trim(), email.trim(), phone.trim(), password) }
                user = created
                favorites = emptyList()
                onSuccess()
            } catch (e: ApiException) {
                authError = e.message
            } finally {
                authBusy = false
            }
        }
    }

    fun logout() {
        viewModelScope.launch {
            io { api.logout() }
            user = null
            orders = emptyList()
            addresses = emptyList()
            favorites = emptyList()
            orderDetail = null
            message = "Sesión cerrada."
        }
    }

    // =================================================================== carrito
    fun addToCart(product: Product, quantity: Int = 1) {
        if (product.stock <= 0) {
            message = "Este producto está agotado por el momento."
            return
        }
        val existing = cart.firstOrNull { it.product.id == product.id }
        val limit = minOf(product.stock, 99)
        val current = existing?.quantity ?: 0
        val next = minOf(current + quantity, limit)
        if (next == current) {
            message = "Solo hay $limit unidades disponibles de este producto."
            return
        }
        cart = if (existing != null) {
            cart.map { if (it.product.id == product.id) it.copy(product = product, quantity = next) else it }
        } else {
            cart + CartLine(product, next)
        }
        message = "${product.name} se agregó al carrito."
    }

    fun setQuantity(productId: Int, quantity: Int) {
        cart = cart.mapNotNull { line ->
            if (line.product.id != productId) {
                line
            } else {
                val limit = minOf(line.product.stock, 99)
                val clamped = quantity.coerceIn(0, limit)
                if (clamped == 0) null else line.copy(quantity = clamped)
            }
        }
    }

    fun removeFromCart(productId: Int) {
        cart = cart.filterNot { it.product.id == productId }
    }

    fun clearCart() {
        cart = emptyList()
    }

    // =================================================================== favoritos
    fun isFavorite(productId: Int): Boolean = favorites.any { it.id == productId }

    fun loadFavorites() {
        viewModelScope.launch {
            favoritesLoading = true
            try {
                favorites = io { api.getFavorites() }
            } catch (e: ApiException) {
                message = e.message
            } finally {
                favoritesLoading = false
            }
        }
    }

    fun toggleFavorite(product: Product) {
        viewModelScope.launch {
            try {
                if (isFavorite(product.id)) {
                    io { api.removeFavorite(product.id) }
                    favorites = favorites.filterNot { it.id == product.id }
                    message = "Producto quitado de favoritos."
                } else {
                    io { api.addFavorite(product.id) }
                    favorites = favorites + product
                    message = "Producto guardado en favoritos."
                }
            } catch (e: ApiException) {
                message = e.message
            }
        }
    }

    // =================================================================== direcciones
    fun loadAddresses() {
        viewModelScope.launch {
            addressesLoading = true
            addressError = null
            try {
                addresses = io { api.getAddresses() }
            } catch (e: ApiException) {
                addressError = e.message
            } finally {
                addressesLoading = false
            }
        }
    }

    fun addAddress(
        label: String,
        recipient: String,
        phone: String,
        line1: String,
        city: String,
        notes: String,
        onSuccess: (Address) -> Unit,
    ) {
        addressError = null
        viewModelScope.launch {
            try {
                val payload = JSONObject()
                    .put("label", label.trim())
                    .put("recipient_name", recipient.trim())
                    .put("phone", phone.trim())
                    .put("line1", line1.trim())
                    .put("city", city.trim())
                    .put("is_default", addresses.isEmpty())
                if (notes.isNotBlank()) payload.put("notes", notes.trim())
                val created = io { api.createAddress(payload) }
                val previous = if (created.isDefault) {
                    addresses.map { it.copy(isDefault = false) }
                } else {
                    addresses
                }
                addresses = listOf(created) + previous
                onSuccess(created)
            } catch (e: ApiException) {
                addressError = e.message
            }
        }
    }

    fun deleteAddress(addressId: Int) {
        viewModelScope.launch {
            try {
                io { api.deleteAddress(addressId) }
                val removedDefault = addresses.firstOrNull { it.id == addressId }?.isDefault == true
                addresses = addresses.filterNot { it.id == addressId }
                if (removedDefault && addresses.isNotEmpty()) {
                    addresses = io { api.getAddresses() }
                }
            } catch (e: ApiException) {
                addressError = e.message
            }
        }
    }

    // =================================================================== pedidos
    fun placeOrder(
        fulfillment: String,
        payment: String,
        addressId: Int?,
        notes: String,
        onSuccess: (Order) -> Unit,
    ) {
        if (checkoutBusy) return
        checkoutBusy = true
        checkoutError = null
        viewModelScope.launch {
            try {
                val items = JSONArray()
                cart.forEach { line ->
                    items.put(JSONObject().put("product_id", line.product.id).put("quantity", line.quantity))
                }
                val payload = JSONObject()
                    .put("items", items)
                    .put("fulfillment_type", fulfillment)
                    .put("payment_method", payment)
                    .put("client_order_id", "android-" + UUID.randomUUID().toString())
                if (addressId != null) payload.put("address_id", addressId)
                if (notes.isNotBlank()) payload.put("notes", notes.trim())
                val order = io { api.createOrder(payload) }
                cart = emptyList()
                orders = listOf(order) + orders.filterNot { it.id == order.id }
                onSuccess(order)
            } catch (e: ApiException) {
                checkoutError = e.message
            } finally {
                checkoutBusy = false
            }
        }
    }

    fun loadOrders() {
        viewModelScope.launch {
            ordersLoading = true
            ordersError = null
            try {
                orders = io { api.getOrders() }
            } catch (e: ApiException) {
                ordersError = e.message
            } finally {
                ordersLoading = false
            }
        }
    }

    fun loadOrder(orderId: Int) {
        viewModelScope.launch {
            orderDetailLoading = true
            orderDetailError = null
            orderDetail = null
            try {
                orderDetail = io { api.getOrder(orderId) }
            } catch (e: ApiException) {
                orderDetailError = e.message
            } finally {
                orderDetailLoading = false
            }
        }
    }

    fun cancelOrder(orderId: Int, reason: String) {
        viewModelScope.launch {
            try {
                val updated = io { api.cancelOrder(orderId, reason.ifBlank { null }) }
                orderDetail = updated
                orders = orders.map { if (it.id == updated.id) updated else it }
                message = "Pedido cancelado. El stock quedó disponible nuevamente."
            } catch (e: ApiException) {
                message = e.message
            }
        }
    }

    companion object {
        fun factory(application: Application): ViewModelProvider.Factory = viewModelFactory {
            initializer { AppViewModel(application) }
        }
    }
}
