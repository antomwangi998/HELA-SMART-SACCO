package com.helasacco.mobile.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.helasacco.mobile.data.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import retrofit2.HttpException

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val repository = Repository(ApiClient(app))

    private val _isLoggedIn = MutableStateFlow(repository.token() != null)
    val isLoggedIn: StateFlow<Boolean> = _isLoggedIn
    private val _busy = MutableStateFlow(false)
    val busy: StateFlow<Boolean> = _busy
    private val _error = MutableStateFlow<String?>(null)
    val error: StateFlow<String?> = _error
    private val _dashboard = MutableStateFlow<Dashboard?>(null)
    val dashboard: StateFlow<Dashboard?> = _dashboard
    private val _statement = MutableStateFlow<Statement?>(null)
    val statement: StateFlow<Statement?> = _statement
    private val _loans = MutableStateFlow<LoanList?>(null)
    val loans: StateFlow<LoanList?> = _loans
    private val _products = MutableStateFlow<LoanProducts?>(null)
    val products: StateFlow<LoanProducts?> = _products

    fun clearError() { _error.value = null }

    private fun fail(t: Throwable) {
        _error.value = if (t is HttpException) {
            when (t.code()) {
                401 -> "Incorrect login details"
                423 -> "Account temporarily locked. Try again later."
                403 -> "Access denied by the SACCO"
                409 -> "This action conflicts with existing account data"
                else -> "Request failed (${t.code()})"
            }
        } else "Unable to connect to HELA services"
    }

    fun login(phone: String, password: String) {
        viewModelScope.launch {
            _busy.value = true
            try {
                val response = repository.api.login(LoginRequest(phone, null, password))
                repository.saveToken(response.accessToken)
                _isLoggedIn.value = true
                refresh()
                _error.value = null
            } catch (t: Throwable) { fail(t) }
            finally { _busy.value = false }
        }
    }

    fun register(firstName: String, lastName: String, phone: String, idNumber: String, email: String, password: String) {
        viewModelScope.launch {
            _busy.value = true
            try {
                val response = repository.api.register(RegisterRequest(firstName, lastName, phone, idNumber, email.ifBlank { null }, password))
                repository.saveToken(response.accessToken)
                _isLoggedIn.value = true
                refresh()
                _error.value = null
            } catch (t: Throwable) { fail(t) }
            finally { _busy.value = false }
        }
    }

    fun refresh() {
        viewModelScope.launch {
            _busy.value = true
            try {
                _dashboard.value = repository.api.dashboard()
                _statement.value = repository.api.statement()
                _loans.value = repository.api.loans()
            } catch (t: Throwable) { fail(t) }
            finally { _busy.value = false }
        }
    }

    fun loadProducts() {
        viewModelScope.launch {
            try { _products.value = repository.api.loanProducts() }
            catch (t: Throwable) { fail(t) }
        }
    }

    fun applyLoan(amount: Double, termMonths: Int, purpose: String, productId: String?) {
        viewModelScope.launch {
            _busy.value = true
            try {
                val response = repository.api.applyLoan(LoanApplyRequest(amount, termMonths, purpose, productId))
                _error.value = null
                refresh()
                _loans.value = repository.api.loans()
            } catch (t: Throwable) { fail(t) }
            finally { _busy.value = false }
        }
    }

    fun startStk(amount: Double, phone: String) {
        viewModelScope.launch {
            _busy.value = true
            try {
                val response = repository.api.stkDeposit(StkRequest(amount, phone.ifBlank { null }))
                _error.value = "M-Pesa: ${response.message}"
                refresh()
            } catch (t: Throwable) { fail(t) }
            finally { _busy.value = false }
        }
    }

    fun logout() {
        repository.clearToken()
        _isLoggedIn.value = false
        _dashboard.value = null
        _statement.value = null
        _loans.value = null
    }

    init { if (_isLoggedIn.value) refresh() }
}
