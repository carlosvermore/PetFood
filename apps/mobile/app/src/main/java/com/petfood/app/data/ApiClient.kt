package com.petfood.app.data

import java.io.IOException
import java.util.concurrent.TimeUnit
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject

/** Error normalizado de la API con el mensaje en español que envía el backend. */
class ApiException(
    val status: Int,
    message: String,
    val code: String = "http_error",
) : Exception(message)

/**
 * Cliente HTTP síncrono (se invoca desde Dispatchers.IO) contra la API de PetFood.
 * Gestiona tokens JWT, renueva la sesión ante un 401 y expone métodos del catálogo,
 * autenticación, direcciones, favoritos y pedidos.
 */
class ApiClient(private val session: SessionStore) {
    private val http = OkHttpClient.Builder()
        .connectTimeout(6, TimeUnit.SECONDS)
        .readTimeout(25, TimeUnit.SECONDS)
        .writeTimeout(25, TimeUnit.SECONDS)
        .build()

    private val jsonMedia = "application/json; charset=utf-8".toMediaType()

    /** Se invoca cuando la sesión expira o es revocada y no puede renovarse. */
    var onSessionExpired: (() -> Unit)? = null

    // ------------------------------------------------------------------ base
    private fun endpoint(path: String, query: Map<String, String?> = emptyMap()): HttpUrl {
        val base = session.baseUrl.trim().trimEnd('/')
        if (base.isBlank()) {
            throw ApiException(0, "Configura primero la dirección del servidor.", "no_server")
        }
        val url = ("$base/api/v1$path").toHttpUrlOrNull()
            ?: throw ApiException(0, "La dirección del servidor no es válida.", "bad_url")
        val builder = url.newBuilder()
        query.forEach { (key, value) -> if (value != null) builder.addQueryParameter(key, value) }
        return builder.build()
    }

    private fun request(
        method: String,
        path: String,
        query: Map<String, String?> = emptyMap(),
        body: JSONObject? = null,
        auth: Boolean = true,
        retry: Boolean = true,
    ): String {
        val builder = Request.Builder().url(endpoint(path, query))
        val requestBody = when {
            body != null -> body.toString().toRequestBody(jsonMedia)
            method == "GET" -> null
            else -> ByteArray(0).toRequestBody(null)
        }
        builder.method(method, requestBody)
        if (auth) session.accessToken?.let { builder.header("Authorization", "Bearer $it") }

        val response = try {
            http.newCall(builder.build()).execute()
        } catch (e: IOException) {
            throw ApiException(
                0,
                "No se pudo conectar con el servidor. Revisa que PetFood Hub esté encendido y en la misma red Wi-Fi.",
                "network_error",
            )
        }
        response.use { resp ->
            if (resp.code == 401 && auth && retry && session.refreshToken != null) {
                if (refreshSession()) {
                    return request(method, path, query, body, auth, retry = false)
                }
            }
            val raw = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) {
                if (resp.code == 401 && auth) {
                    session.clearSession()
                    onSessionExpired?.invoke()
                }
                throw errorFrom(resp.code, raw)
            }
            return raw
        }
    }

    private fun errorFrom(status: Int, raw: String): ApiException {
        var message = "Error $status"
        var code = "http_error"
        try {
            val envelope = JSONObject(raw).optJSONObject("error")
            if (envelope != null) {
                code = envelope.strOr("code", code)
                message = envelope.strOr("message", message)
            }
        } catch (_: Exception) {
            // respuesta sin sobre JSON: se conserva el mensaje genérico
        }
        if (status == 429) {
            message = "Demasiados intentos. Espera unos minutos antes de volver a intentar."
        } else if (status == 0) {
            message = "No se pudo conectar con el servidor."
        }
        return ApiException(status, message, code)
    }

    private fun jsonObject(raw: String): JSONObject = JSONObject(raw)

    private fun array(raw: String): List<JSONObject> {
        if (raw.isBlank()) return emptyList()
        val arr = JSONArray(raw)
        return (0 until arr.length()).map { arr.getJSONObject(it) }
    }

    // ---------------------------------------------------------------- salud
    fun healthCheck(): Boolean {
        return try {
            val raw = request("GET", "/health", auth = false)
            JSONObject(raw).optString("status") == "ok"
        } catch (_: Exception) {
            false
        }
    }

    // --------------------------------------------------------------- catálogo
    fun getStoreConfig(): StoreConfig =
        parseStoreConfig(jsonObject(request("GET", "/settings/public", auth = false)))

    fun getCategories(): List<Category> =
        array(request("GET", "/categories", auth = false)).map(::parseCategory)

    fun getProducts(
        query: String? = null,
        category: String? = null,
        onSale: Boolean? = null,
        featured: Boolean? = null,
        page: Int = 1,
        pageSize: Int = 20,
    ): ProductPage {
        val raw = request(
            "GET",
            "/products",
            mapOf(
                "q" to query,
                "category" to category,
                "on_sale" to onSale?.toString(),
                "featured" to featured?.toString(),
                "page" to page.toString(),
                "page_size" to pageSize.toString(),
            ),
            auth = false,
        )
        return parseProductPage(jsonObject(raw))
    }

    fun getProduct(slug: String): Product =
        parseProduct(jsonObject(request("GET", "/products/$slug", auth = false)))

    // ---------------------------------------------------------- autenticación
    fun login(email: String, password: String): User {
        val body = JSONObject().put("email", email).put("password", password)
        val tokens = parseTokens(
            jsonObject(request("POST", "/auth/login", body = body, auth = false)),
        )
        session.saveTokens(tokens)
        return tokens.user
    }

    fun register(name: String, email: String, phone: String?, password: String): User {
        val body = JSONObject()
            .put("name", name)
            .put("email", email)
            .put("password", password)
        if (!phone.isNullOrBlank()) body.put("phone", phone)
        val tokens = parseTokens(
            jsonObject(request("POST", "/auth/register", body = body, auth = false)),
        )
        session.saveTokens(tokens)
        return tokens.user
    }

    /** Renueva el par de tokens usando el refresh token opaco; devuelve false si falla. */
    @Synchronized
    fun refreshSession(): Boolean {
        val refresh = session.refreshToken ?: return false
        return try {
            val url = endpoint("/auth/refresh")
            val body = JSONObject().put("refresh_token", refresh).toString()
                .toRequestBody(jsonMedia)
            val request = Request.Builder().url(url).post(body).build()
            http.newCall(request).execute().use { resp ->
                if (!resp.isSuccessful) {
                    session.clearSession()
                    false
                } else {
                    val tokens = parseTokens(JSONObject(resp.body?.string().orEmpty()))
                    session.saveTokens(tokens)
                    true
                }
            }
        } catch (_: Exception) {
            false
        }
    }

    fun logout() {
        val refresh = session.refreshToken
        try {
            if (refresh != null) {
                request(
                    "POST",
                    "/auth/logout",
                    body = JSONObject().put("refresh_token", refresh),
                    auth = false,
                )
            }
        } catch (_: Exception) {
            // el cierre de sesión local siempre debe completarse
        } finally {
            session.clearSession()
        }
    }

    // -------------------------------------------------------------- favoritos
    fun getFavorites(): List<Product> =
        array(request("GET", "/favorites")).map(::parseProduct)

    fun addFavorite(productId: Int) {
        request("POST", "/favorites/$productId")
    }

    fun removeFavorite(productId: Int) {
        request("DELETE", "/favorites/$productId")
    }

    // ------------------------------------------------------------ direcciones
    fun getAddresses(): List<Address> = array(request("GET", "/addresses")).map(::parseAddress)

    fun createAddress(payload: JSONObject): Address =
        parseAddress(jsonObject(request("POST", "/addresses", body = payload)))

    fun deleteAddress(addressId: Int) {
        request("DELETE", "/addresses/$addressId")
    }

    // ----------------------------------------------------------------- pedidos
    fun createOrder(payload: JSONObject): Order =
        parseOrder(jsonObject(request("POST", "/orders", body = payload)))

    fun getOrders(): List<Order> = array(request("GET", "/orders")).map(::parseOrder)

    fun getOrder(orderId: Int): Order =
        parseOrder(jsonObject(request("GET", "/orders/$orderId")))

    fun cancelOrder(orderId: Int, reason: String?): Order {
        val body = JSONObject()
        if (!reason.isNullOrBlank()) body.put("reason", reason)
        return parseOrder(jsonObject(request("POST", "/orders/$orderId/cancel", body = body)))
    }
}
