package com.helasacco.mobile.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.helasacco.mobile.data.*
import java.io.IOException
import java.math.BigDecimal
import java.math.RoundingMode
import java.util.UUID
import kotlinx.coroutines.CancellationException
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
    private val _notice = MutableStateFlow<String?>(null)
    val notice: StateFlow<String?> = _notice
    private val _user = MutableStateFlow<User?>(null)
    val user: StateFlow<User?> = _user
    private val _dashboard = MutableStateFlow<Dashboard?>(null)
    val dashboard: StateFlow<Dashboard?> = _dashboard
    private val _statement = MutableStateFlow<Statement?>(null)
    val statement: StateFlow<Statement?> = _statement
    private val _memberLoans = MutableStateFlow<LoanList?>(null)
    val memberLoans: StateFlow<LoanList?> = _memberLoans
    private val _memberProducts = MutableStateFlow<LoanProducts?>(null)
    val memberProducts: StateFlow<LoanProducts?> = _memberProducts
    private val _investments = MutableStateFlow<InvestmentsResponse?>(null)
    val investments: StateFlow<InvestmentsResponse?> = _investments
    private val _paymentId = MutableStateFlow<String?>(null)
    val paymentId: StateFlow<String?> = _paymentId
    private val _paymentStatus = MutableStateFlow<Map<String, Any?>?>(null)
    val paymentStatus: StateFlow<Map<String, Any?>?> = _paymentStatus
    private val _memberSchedule = MutableStateFlow<MemberScheduleResponse?>(null)
    val memberSchedule: StateFlow<MemberScheduleResponse?> = _memberSchedule

    private val _members = MutableStateFlow<List<Member>>(emptyList())
    val members: StateFlow<List<Member>> = _members
    private val _staffLoans = MutableStateFlow<List<LoanRecord>>(emptyList())
    val staffLoans: StateFlow<List<LoanRecord>> = _staffLoans
    private val _accounts = MutableStateFlow<List<Account>>(emptyList())
    val accounts: StateFlow<List<Account>> = _accounts
    private val _products = MutableStateFlow<List<Product>>(emptyList())
    val products: StateFlow<List<Product>> = _products
    private val _branches = MutableStateFlow<List<Branch>>(emptyList())
    val branches: StateFlow<List<Branch>> = _branches
    private val _trialBalance = MutableStateFlow<TrialBalance?>(null)
    val trialBalance: StateFlow<TrialBalance?> = _trialBalance
    private val _staffSchedule = MutableStateFlow<ScheduleResponse?>(null)
    val staffSchedule: StateFlow<ScheduleResponse?> = _staffSchedule

    private val staffRoles = setOf(
        "super_admin", "admin", "manager", "branch_manager", "field_officer",
        "senior_teller", "teller", "accountant", "senior_loans_officer",
        "loans_officer", "credit_analyst", "auditor",
    )
    private val memberListRoles = staffRoles - "auditor"
    private val tellerRoles = setOf("super_admin", "admin", "manager", "branch_manager", "senior_teller", "teller", "accountant")
    private val loanRoles = setOf(
        "super_admin", "admin", "manager", "branch_manager", "senior_loans_officer",
        "loans_officer", "field_officer", "credit_analyst", "senior_teller", "teller", "accountant",
    )
    private val loanApplicantRoles = setOf(
        "super_admin", "admin", "manager", "branch_manager", "senior_loans_officer",
        "loans_officer", "field_officer", "credit_analyst",
    )
    private val loanApproverRoles = setOf("super_admin", "admin", "manager", "senior_loans_officer")

    val isMember get() = _user.value?.role == "member"
    val needsPasswordChange get() = _user.value?.mustChangePassword == true
    val canReviewKyc get() = _user.value?.role?.let { it in setOf("super_admin", "admin", "manager", "branch_manager") } == true
    val canCreateMember get() = _user.value?.role?.let(memberListRoles::contains) == true
    val canUseTeller get() = _user.value?.role?.let(tellerRoles::contains) == true
    val canUseLoans get() = _user.value?.role?.let(loanRoles::contains) == true
    val canApplyStaffLoan get() = _user.value?.role?.let(loanApplicantRoles::contains) == true
    val canApproveLoan get() = _user.value?.role?.let(loanApproverRoles::contains) == true
    val canManageProducts get() = _user.value?.role?.let { it in setOf("super_admin", "admin", "manager") } == true
    val canManageBranches get() = _user.value?.role?.let { it in setOf("super_admin", "admin") } == true
    val canReadAccounting get() = _user.value?.role?.let { it in setOf("super_admin", "admin", "manager", "accountant", "auditor") } == true

    fun clearError() { _error.value = null }
    fun clearNotice() { _notice.value = null }

    private fun errorMessage(error: Exception): String {
        if (error is HttpException) {
            val detail = runCatching { error.response()?.errorBody()?.string() }
                .getOrNull()
                ?.let { Regex("\"detail\"\\s*:\\s*\"([^\"]+)\"").find(it)?.groupValues?.getOrNull(1) }
            if (detail != null) return detail
            return when (error.code()) {
                401 -> "Your session has expired. Sign in again."
                403 -> "Your account does not have permission for this action."
                409 -> "This action conflicts with the current account state."
                422 -> "Some details are invalid. Review the form and try again."
                else -> "HELA request failed (${error.code()})."
            }
        }
        return if (error is IOException) "Unable to connect to HELA services. Check your connection."
        else error.message?.takeIf(String::isNotBlank) ?: "The request could not be completed."
    }

    private fun perform(
        success: String? = null,
        refreshAfter: Boolean = false,
        action: suspend () -> Unit,
    ) {
        viewModelScope.launch {
            _busy.value = true
            _error.value = null
            try {
                action()
                if (success != null) _notice.value = success
                if (refreshAfter) {
                    try {
                        refreshData()
                    } catch (cancelled: CancellationException) {
                        throw cancelled
                    } catch (error: Exception) {
                        _notice.value = null
                        _error.value = "Action completed, but the latest data could not be refreshed: ${errorMessage(error)}"
                    }
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                _error.value = errorMessage(error)
                if (error is HttpException && error.code() == 401) logout()
            } finally {
                _busy.value = false
            }
        }
    }

    fun login(identifier: String, password: String) {
        val value = identifier.trim()
        val digitsOnlyPhone = value.count(Char::isDigit) >= 7 && value.all { it.isDigit() || it in "+ ()-" }
        perform {
            val request = if (digitsOnlyPhone) LoginRequest(value, null, password) else LoginRequest(null, value, password)
            val response = repository.api.login(request)
            authenticate(response.accessToken)
        }
    }

    fun register(firstName: String, lastName: String, phone: String, idNumber: String, email: String, password: String) {
        perform {
            val response = repository.api.register(
                RegisterRequest(firstName.trim(), lastName.trim(), phone.trim(), idNumber.trim(), email.trim().ifBlank { null }, password),
            )
            authenticate(response.accessToken)
            _notice.value = response.message
        }
    }

    private suspend fun authenticate(token: String) {
        repository.saveToken(token)
        _isLoggedIn.value = true
        try {
            _user.value = repository.api.currentUser()
        } catch (error: Exception) {
            repository.clearToken()
            _isLoggedIn.value = false
            _user.value = null
            throw error
        }
        if (!needsPasswordChange) refreshData()
    }

    fun changePassword(current: String, new: String) {
        perform("Password updated") {
            repository.api.changePassword(ChangePasswordRequest(current, new))
            _user.value = _user.value?.copy(mustChangePassword = false)
            refreshData()
        }
    }

    fun refresh() = perform { refreshData() }

    private suspend fun refreshData() {
        val role = _user.value?.role ?: return
        when (role) {
            "member" -> {
                _dashboard.value = repository.api.dashboard()
                _statement.value = repository.api.statement()
                _memberLoans.value = repository.api.memberLoans()
                _investments.value = repository.api.investments()
            }
            in staffRoles -> {
                if (role in memberListRoles) _members.value = repository.api.members()
                if (role in loanRoles) _staffLoans.value = repository.api.staffLoans()
                if (role in setOf(
                        "super_admin", "admin", "manager", "branch_manager", "senior_loans_officer",
                        "loans_officer", "senior_teller", "teller", "accountant", "field_officer",
                        "credit_analyst", "auditor",
                    )
                ) _products.value = repository.api.products()
                if (role in setOf("super_admin", "admin", "manager", "branch_manager", "auditor")) {
                    _branches.value = repository.api.branches()
                }
                if (role in setOf("super_admin", "admin", "manager", "accountant", "auditor")) {
                    _trialBalance.value = repository.api.trialBalance()
                }
            }
        }
    }

    fun loadLoanProducts() {
        perform {
            if (isMember) {
                _memberProducts.value = repository.api.memberLoanProducts()
            } else {
                _memberProducts.value = LoanProducts(_products.value.filter { it.productType == "loan" && it.isActive }.map {
                    LoanProduct(
                        it.id,
                        it.productCode,
                        it.productName,
                        it.interestRate,
                        it.minLoanAmountMinor / 100.0,
                        it.maxLoanAmountMinor / 100.0,
                        it.maxTermMonths,
                    )
                })
            }
        }
    }

    fun applyMemberLoan(amount: BigDecimal, term: Int, purpose: String, productId: String?) {
        perform("Loan application submitted for review", refreshAfter = true) {
            repository.api.applyMemberLoan(LoanApplyRequest(amount, term, purpose.trim(), productId))
        }
    }

    fun startStk(amount: BigDecimal, phone: String) {
        perform("M-Pesa prompt sent. Approve it on your phone to continue.") {
            _paymentId.value = repository.api.stkDeposit(StkRequest(amount, phone.trim().ifBlank { null })).paymentId
            _paymentStatus.value = null
        }
    }

    fun checkPayment() {
        val id = _paymentId.value ?: return
        perform {
            val status = repository.api.paymentStatus(id)
            _paymentStatus.value = status
            if (status["status"]?.toString()?.lowercase() == "success") {
                _dashboard.value = repository.api.dashboard()
                _statement.value = repository.api.statement()
            }
        }
    }

    fun loadMemberSchedule(loanId: String) {
        _memberSchedule.value = null
        perform { _memberSchedule.value = repository.api.memberLoanSchedule(loanId) }
    }

    fun searchMembers(query: String, status: String? = null) {
        perform { _members.value = repository.api.members(query.trim().ifBlank { null }, status) }
    }

    fun createMember(request: CreateMemberRequest) {
        perform("Member registered", refreshAfter = true) { repository.api.createMember(request) }
    }

    fun reviewKyc(memberId: String, approve: Boolean, reason: String = "") {
        perform(if (approve) "KYC approved" else "KYC returned for correction", refreshAfter = true) {
            if (approve) repository.api.approveKyc(memberId)
            else repository.api.rejectKyc(memberId, reason.trim())
        }
    }

    fun loadAccounts(memberId: String) {
        _accounts.value = emptyList()
        perform { _accounts.value = repository.api.memberAccounts(memberId) }
    }

    fun openAccount(memberId: String, type: String, productId: String?, amount: BigDecimal, maturity: String?) {
        perform("Account opened", refreshAfter = true) {
            val opened = repository.api.openAccount(AccountCreateRequest(memberId, type, productId, toMinor(amount), maturity))
            _accounts.value = listOf(opened) + _accounts.value.filterNot { it.id == opened.id }
        }
    }

    fun tellerTransaction(accountId: String, amount: BigDecimal, description: String, withdrawal: Boolean) {
        perform("Transaction posted successfully", refreshAfter = true) {
            val body = MoneyRequest(toMinor(amount), description.trim().ifBlank { null }, null, UUID.randomUUID().toString())
            if (withdrawal) repository.api.withdraw(accountId, body) else repository.api.deposit(accountId, body)
        }
    }

    fun transfer(sourceId: String, destinationId: String, amount: BigDecimal, description: String) {
        perform("Transfer completed", refreshAfter = true) {
            repository.api.transfer(
                sourceId,
                TransferRequest(toMinor(amount), description.trim().ifBlank { null }, UUID.randomUUID().toString(), destinationId),
            )
        }
    }

    fun createStaffLoan(memberId: String, productId: String, amount: BigDecimal, term: Int, purpose: String) {
        perform("Loan application created", refreshAfter = true) {
            repository.api.applyStaffLoan(LoanApplicationRequest(memberId, productId, toMinor(amount), term, purpose.trim()))
        }
    }

    fun reviewLoan(loanId: String, amount: BigDecimal) {
        perform("Loan approved", refreshAfter = true) {
            repository.api.approveLoan(loanId, ApprovalRequest(toMinor(amount)))
        }
    }

    fun rejectLoan(loanId: String, reason: String) {
        perform("Loan declined", refreshAfter = true) {
            repository.api.rejectLoan(loanId, RejectRequest(reason.trim()))
        }
    }

    fun disburseLoan(loanId: String, accountId: String) {
        perform("Loan disbursed", refreshAfter = true) {
            repository.api.disburseLoan(loanId, DisbursementRequest(accountId))
        }
    }

    fun repayLoan(loanId: String, accountId: String, amount: BigDecimal) {
        perform("Loan repayment posted", refreshAfter = true) {
            repository.api.repayLoan(loanId, RepaymentRequest(accountId, toMinor(amount), UUID.randomUUID().toString()))
        }
    }

    fun loadStaffSchedule(loanId: String) {
        _staffSchedule.value = null
        perform { _staffSchedule.value = repository.api.staffLoanSchedule(loanId) }
    }

    fun createProduct(request: CreateProductRequest) {
        perform("Product created", refreshAfter = true) { repository.api.createProduct(request) }
    }

    fun createBranch(request: CreateBranchRequest) {
        perform("Branch created", refreshAfter = true) { repository.api.createBranch(request) }
    }

    fun setAccountOpen(account: Account, open: Boolean, reason: String) {
        perform(if (open) "Account reactivated" else "Account closed", refreshAfter = true) {
            repository.api.accountStatus(account.id, if (open) "reactivate" else "close", mapOf("reason" to reason.trim()))
            _accounts.value = repository.api.memberAccounts(account.memberId)
        }
    }

    fun setMemberActive(member: Member, active: Boolean) {
        perform(if (active) "Member reactivated" else "Member deactivated", refreshAfter = true) {
            repository.api.memberStatus(member.id, if (active) "reactivate" else "deactivate")
        }
    }

    fun processOverdue() {
        perform("Overdue loans processed", refreshAfter = true) { repository.api.processOverdue() }
    }

    val api get() = repository.api

    fun call(success: String? = null, block: suspend () -> Unit) {
        perform(success, refreshAfter = success != null, action = block)
    }

    suspend fun reloadAccounts(memberId: String) {
        _accounts.value = repository.api.memberAccounts(memberId)
    }

    fun refreshAccounting() {
        perform { _trialBalance.value = repository.api.trialBalance() }
    }

    fun logout() {
        repository.clearToken()
        _isLoggedIn.value = false
        _user.value = null
        _dashboard.value = null
        _statement.value = null
        _memberLoans.value = null
        _memberProducts.value = null
        _investments.value = null
        _members.value = emptyList()
        _staffLoans.value = emptyList()
        _accounts.value = emptyList()
        _products.value = emptyList()
        _branches.value = emptyList()
    }

    private fun toMinor(amount: BigDecimal): Long =
        amount.setScale(2, RoundingMode.UNNECESSARY).movePointRight(2).longValueExact()

    init {
        if (_isLoggedIn.value) {
            perform {
                _user.value = repository.api.currentUser()
                if (!needsPasswordChange) refreshData()
            }
        }
    }
}
