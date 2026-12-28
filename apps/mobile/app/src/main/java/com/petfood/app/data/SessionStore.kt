package com.petfood.app.data

import android.content.Context
import org.json.JSONObject

/** Persistencia local de la dirección del servidor y la sesión del cliente. */
class SessionStore(context: Context) {
    private val prefs = context.applicationContext
        .getSharedPreferences("petfood_session", Context.MODE_PRIVATE)

    var baseUrl: String
        get() = prefs.getString("base_url", "") ?: ""
        set(value) = prefs.edit().putString("base_url", value).apply()

    var accessToken: String?
        get() = prefs.getString("access_token", null)
        set(value) = prefs.edit().putString("access_token", value).apply()

    var refreshToken: String?
        get() = prefs.getString("refresh_token", null)
        set(value) = prefs.edit().putString("refresh_token", value).apply()

    fun saveTokens(tokens: AuthTokens) {
        prefs.edit()
            .putString("access_token", tokens.accessToken)
            .putString("refresh_token", tokens.refreshToken)
            .putString("user", userToJson(tokens.user))
            .apply()
    }

    fun saveUser(user: User) {
        prefs.edit().putString("user", userToJson(user)).apply()
    }

    fun user(): User? {
        val raw = prefs.getString("user", null) ?: return null
        return runCatching { parseUser(JSONObject(raw)) }.getOrNull()
    }

    fun clearSession() {
        prefs.edit()
            .remove("access_token")
            .remove("refresh_token")
            .remove("user")
            .apply()
    }
}
