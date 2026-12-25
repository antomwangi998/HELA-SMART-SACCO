package com.helasacco.mobile.data

class Repository(private val client: ApiClient) {
    val api get() = client.api
    fun token() = client.token()
    fun saveToken(token: String) = client.saveToken(token)
    fun clearToken() = client.clearToken()
}
