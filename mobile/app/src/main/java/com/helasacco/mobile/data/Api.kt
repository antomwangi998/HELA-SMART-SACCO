package com.helasacco.mobile.data

import com.squareup.moshi.Json
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.PATCH
import retrofit2.http.Path
import retrofit2.http.Query

data class LoginRequest(val phone: String?, val username: String?, val password: String)
data class RegisterRequest(
    @Json(name = "first_name") val firstName: String,
    @Json(name = "last_name") val lastName: String,
    val phone: String,
    @Json(name = "id_number") val idNumber: String,
    val email: String?,
    val password: String,
)
data class ChangePasswordRequest(
    @Json(name = "current_password") val currentPassword: String,
    @Json(name = "new_password") val newPassword: String,
)
data class User(
    val id: String,
    val username: String,
    val role: String,
    @Json(name = "full_name") val fullName: String,
    val email: String? = null,
    val phone: String? = null,
    @Json(name = "is_active") val isActive: Boolean = true,
    @Json(name = "must_change_password") val mustChangePassword: Boolean = false,
    @Json(name = "branch_id") val branchId: String? = null,
)
data class TokenResponse(
    @Json(name = "access_token") val accessToken: String,
    val token: String,
    val user: User,
)
data class RegisterResponse(
    @Json(name = "access_token") val accessToken: String,
    @Json(name = "member_no") val memberNo: String,
    val message: String,
    val user: User? = null,
)

data class Dashboard(
    @Json(name = "member_no") val memberNo: String,
    val name: String,
    val phone: String?,
    val email: String?,
    @Json(name = "kyc_status") val kycStatus: String,
    @Json(name = "account_no") val accountNo: String?,
    val balance: Double,
    val loans: List<LoanSummary>,
)
data class LoanSummary(
    val id: String,
    @Json(name = "loan_no") val loanNo: String,
    val amount: Double,
    val outstanding: Double,
    val installment: Double,
    @Json(name = "next_due") val nextDue: String?,
    val purpose: String,
    val status: String,
)
data class Statement(val transactions: List<Transaction>)
data class Transaction(
    val id: String,
    val type: String,
    val amount: Double,
    val balance: Double,
    val date: String,
    val channel: String,
    val description: String,
    @Json(name = "account_no") val accountNo: String,
)
data class LoanList(val loans: List<LoanSummary>)
data class LoanProduct(
    val id: String,
    val code: String,
    val name: String,
    @Json(name = "interest_rate") val interestRate: Double,
    @Json(name = "min_amount") val minAmount: Double,
    @Json(name = "max_amount") val maxAmount: Double,
    @Json(name = "max_term_months") val maxTermMonths: Int,
)
data class LoanProducts(val products: List<LoanProduct>)
data class LoanApplyRequest(
    val amount: java.math.BigDecimal,
    @Json(name = "term_months") val termMonths: Int,
    val purpose: String,
    @Json(name = "product_id") val productId: String?,
)
data class LoanApplyResponse(@Json(name = "loan_no") val loanNo: String, val status: String, val message: String)
data class StkRequest(val amount: java.math.BigDecimal, val phone: String?)
data class StkResponse(@Json(name = "payment_id") val paymentId: String, val status: String, val message: String)

data class Member(
    val id: String,
    @Json(name = "member_no") val memberNo: String,
    @Json(name = "branch_id") val branchId: String?,
    @Json(name = "first_name") val firstName: String,
    @Json(name = "last_name") val lastName: String,
    @Json(name = "other_names") val otherNames: String? = null,
    val phone: String?,
    val email: String?,
    @Json(name = "kyc_status") val kycStatus: String,
    @Json(name = "is_active") val isActive: Boolean,
    @Json(name = "membership_date") val membershipDate: String,
)
data class CreateMemberRequest(
    @Json(name = "first_name") val firstName: String,
    @Json(name = "last_name") val lastName: String,
    @Json(name = "other_names") val otherNames: String? = null,
    @Json(name = "id_number") val idNumber: String? = null,
    val phone: String,
    val email: String? = null,
    val county: String? = null,
    @Json(name = "branch_id") val branchId: String? = null,
)
data class Account(
    val id: String,
    @Json(name = "account_no") val accountNo: String,
    @Json(name = "member_id") val memberId: String,
    @Json(name = "product_id") val productId: String?,
    @Json(name = "account_type") val accountType: String,
    val currency: String,
    val status: String,
    @Json(name = "balance_minor") val balanceMinor: Long,
    @Json(name = "available_balance_minor") val availableBalanceMinor: Long,
    @Json(name = "maturity_date") val maturityDate: String?,
)
data class AccountCreateRequest(
    @Json(name = "member_id") val memberId: String,
    @Json(name = "account_type") val accountType: String,
    @Json(name = "product_id") val productId: String?,
    @Json(name = "initial_deposit_minor") val initialDepositMinor: Long,
    @Json(name = "maturity_date") val maturityDate: String? = null,
)
data class MoneyRequest(
    @Json(name = "amount_minor") val amountMinor: Long,
    val description: String?,
    @Json(name = "reference_number") val referenceNumber: String? = null,
    @Json(name = "idempotency_key") val idempotencyKey: String,
)
data class TransferRequest(
    @Json(name = "amount_minor") val amountMinor: Long,
    val description: String?,
    @Json(name = "idempotency_key") val idempotencyKey: String,
    @Json(name = "destination_account_id") val destinationAccountId: String,
)
data class PostedTransaction(
    val id: String,
    @Json(name = "transaction_ref") val transactionRef: String,
    @Json(name = "transaction_type") val transactionType: String,
    @Json(name = "amount_minor") val amountMinor: Long,
    val currency: String,
    val description: String?,
    @Json(name = "posted_date") val postedDate: String,
)
data class Product(
    val id: String,
    @Json(name = "product_code") val productCode: String,
    @Json(name = "product_name") val productName: String,
    @Json(name = "product_type") val productType: String,
    val description: String?,
    val currency: String,
    @Json(name = "min_opening_balance_minor") val minOpeningBalanceMinor: Long,
    @Json(name = "interest_rate") val interestRate: Double,
    @Json(name = "interest_method") val interestMethod: String,
    @Json(name = "min_loan_amount_minor") val minLoanAmountMinor: Long,
    @Json(name = "max_loan_amount_minor") val maxLoanAmountMinor: Long,
    @Json(name = "max_term_months") val maxTermMonths: Int,
    @Json(name = "is_active") val isActive: Boolean,
)
data class CreateProductRequest(
    @Json(name = "product_code") val productCode: String,
    @Json(name = "product_name") val productName: String,
    @Json(name = "product_type") val productType: String,
    val description: String?,
    val currency: String = "KES",
    @Json(name = "min_opening_balance_minor") val minOpeningBalanceMinor: Long = 0,
    @Json(name = "interest_rate") val interestRate: Double = 0.0,
    @Json(name = "interest_method") val interestMethod: String = "flat",
    @Json(name = "min_loan_amount_minor") val minLoanAmountMinor: Long = 10000,
    @Json(name = "max_loan_amount_minor") val maxLoanAmountMinor: Long = 100000000,
    @Json(name = "max_term_months") val maxTermMonths: Int = 36,
)
data class Branch(
    val id: String,
    val code: String,
    val name: String,
    val county: String?,
    val location: String?,
    @Json(name = "is_active") val isActive: Boolean,
    @Json(name = "is_head_office") val isHeadOffice: Boolean,
)
data class CreateBranchRequest(
    val code: String,
    val name: String,
    val county: String?,
    val location: String?,
    val phone: String?,
    val email: String?,
    @Json(name = "is_head_office") val isHeadOffice: Boolean,
)
data class LoanRecord(
    val id: String,
    @Json(name = "loan_no") val loanNo: String,
    @Json(name = "member_id") val memberId: String,
    @Json(name = "member_name") val memberName: String?,
    @Json(name = "member_no") val memberNo: String?,
    @Json(name = "product_id") val productId: String?,
    @Json(name = "principal_amount_minor") val principalAmountMinor: Long,
    @Json(name = "approved_amount_minor") val approvedAmountMinor: Long?,
    @Json(name = "disbursed_amount_minor") val disbursedAmountMinor: Long?,
    @Json(name = "outstanding_principal_minor") val outstandingPrincipalMinor: Long,
    @Json(name = "outstanding_interest_minor") val outstandingInterestMinor: Long,
    @Json(name = "total_repaid_minor") val totalRepaidMinor: Long,
    @Json(name = "interest_rate") val interestRate: Double,
    @Json(name = "term_months") val termMonths: Int,
    val status: String,
    val purpose: String? = null,
)
data class LoanApplicationRequest(
    @Json(name = "member_id") val memberId: String,
    @Json(name = "product_id") val productId: String,
    @Json(name = "requested_amount_minor") val requestedAmountMinor: Long,
    @Json(name = "term_months") val termMonths: Int,
    val purpose: String,
)
data class ApprovalRequest(@Json(name = "approved_amount_minor") val approvedAmountMinor: Long)
data class RejectRequest(val reason: String)
data class DisbursementRequest(@Json(name = "account_id") val accountId: String)
data class RepaymentRequest(
    @Json(name = "account_id") val accountId: String,
    @Json(name = "amount_minor") val amountMinor: Long,
    @Json(name = "idempotency_key") val idempotencyKey: String,
)
data class ScheduleResponse(val installments: List<Installment>)
data class Installment(
    @Json(name = "installment_no") val number: Int,
    @Json(name = "due_date") val dueDate: String,
    @Json(name = "principal_due_minor") val principalDueMinor: Long,
    @Json(name = "interest_due_minor") val interestDueMinor: Long,
    @Json(name = "principal_paid_minor") val principalPaidMinor: Long,
    @Json(name = "interest_paid_minor") val interestPaidMinor: Long,
    val status: String,
)
data class MemberScheduleResponse(val installments: List<MemberInstallment>)
data class MemberInstallment(
    val number: Int,
    @Json(name = "due_date") val dueDate: String,
    val amount: Double,
    val paid: Double,
    val status: String,
)
data class TrialBalance(
    val currency: String,
    val accounts: List<TrialAccount>,
    @Json(name = "total_debits_minor") val totalDebitsMinor: Long,
    @Json(name = "total_credits_minor") val totalCreditsMinor: Long,
    @Json(name = "is_balanced") val isBalanced: Boolean,
)
data class TrialAccount(
    val code: String,
    val name: String,
    @Json(name = "account_type") val accountType: String,
    @Json(name = "debit_minor") val debitMinor: Long,
    @Json(name = "credit_minor") val creditMinor: Long,
    @Json(name = "normal_balance_minor") val normalBalanceMinor: Long,
)
data class Investment(
    val id: String,
    val name: String,
    val type: String,
    val principal: Double,
    val interest: Double,
    val rate: Double,
    val maturity: String?,
    val status: String,
)
data class InvestmentsResponse(val investments: List<Investment>)

interface HelaApi {
    @POST("api/auth/login") suspend fun login(@Body body: LoginRequest): TokenResponse
    @POST("api/auth/register") suspend fun register(@Body body: RegisterRequest): RegisterResponse
    @GET("api/auth/me") suspend fun currentUser(): User
    @POST("api/auth/change-password") suspend fun changePassword(@Body body: ChangePasswordRequest): Map<String, String>

    @GET("api/me") suspend fun dashboard(): Dashboard
    @GET("api/me/statement") suspend fun statement(@Query("limit") limit: Int = 50, @Query("offset") offset: Int = 0): Statement
    @GET("api/me/loans") suspend fun memberLoans(): LoanList
    @GET("api/me/loans/{loanId}/schedule") suspend fun memberLoanSchedule(@Path("loanId") loanId: String): MemberScheduleResponse
    @GET("api/me/investments") suspend fun investments(): InvestmentsResponse
    @GET("api/me/loan-products") suspend fun memberLoanProducts(): LoanProducts
    @POST("api/me/loan_apply") suspend fun applyMemberLoan(@Body body: LoanApplyRequest): LoanApplyResponse
    @POST("api/me/stk_deposit") suspend fun stkDeposit(@Body body: StkRequest): StkResponse
    @GET("api/me/mpesa/{paymentId}") suspend fun paymentStatus(@Path("paymentId") paymentId: String): Map<String, Any?>

    @GET("api/members") suspend fun members(@Query("q") query: String? = null, @Query("status") status: String? = null): List<Member>
    @POST("api/members") suspend fun createMember(@Body body: CreateMemberRequest): Member
    @POST("api/members/{memberId}/kyc/approve") suspend fun approveKyc(@Path("memberId") memberId: String): Member
    @POST("api/members/{memberId}/kyc/reject") suspend fun rejectKyc(@Path("memberId") memberId: String, @Query("reason") reason: String): Member

    @GET("api/accounts/member/{memberId}") suspend fun memberAccounts(@Path("memberId") memberId: String): List<Account>
    @POST("api/accounts") suspend fun openAccount(@Body body: AccountCreateRequest): Account
    @POST("api/transactions/deposit/{accountId}") suspend fun deposit(@Path("accountId") accountId: String, @Body body: MoneyRequest): PostedTransaction
    @POST("api/transactions/withdraw/{accountId}") suspend fun withdraw(@Path("accountId") accountId: String, @Body body: MoneyRequest): PostedTransaction
    @POST("api/transactions/transfer/{sourceAccountId}") suspend fun transfer(@Path("sourceAccountId") sourceAccountId: String, @Body body: TransferRequest): PostedTransaction

    @GET("api/loans") suspend fun staffLoans(@Query("status") status: String? = null, @Query("member_id") memberId: String? = null): List<LoanRecord>
    @POST("api/loans/applications") suspend fun applyStaffLoan(@Body body: LoanApplicationRequest): LoanRecord
    @POST("api/loans/{loanId}/approve") suspend fun approveLoan(@Path("loanId") loanId: String, @Body body: ApprovalRequest): LoanRecord
    @POST("api/loans/{loanId}/reject") suspend fun rejectLoan(@Path("loanId") loanId: String, @Body body: RejectRequest): LoanRecord
    @POST("api/loans/{loanId}/disburse") suspend fun disburseLoan(@Path("loanId") loanId: String, @Body body: DisbursementRequest): LoanRecord
    @POST("api/loans/{loanId}/repay") suspend fun repayLoan(@Path("loanId") loanId: String, @Body body: RepaymentRequest): PostedTransaction
    @GET("api/loans/{loanId}/schedule") suspend fun staffLoanSchedule(@Path("loanId") loanId: String): ScheduleResponse

    @GET("api/products") suspend fun products(): List<Product>
    @POST("api/products") suspend fun createProduct(@Body body: CreateProductRequest): Product
    @GET("api/branches") suspend fun branches(): List<Branch>
    @POST("api/branches") suspend fun createBranch(@Body body: CreateBranchRequest): Branch
    @POST("api/accounts/{id}/{action}") suspend fun accountStatus(@Path("id") id: String, @Path("action") action: String, @Body body: Map<String, String>): Account
    @POST("api/members/{id}/{action}") suspend fun memberStatus(@Path("id") id: String, @Path("action") action: String): Member
    @POST("api/loans/process-overdue") suspend fun processOverdue(): Map<String, Any?>
    @GET("api/staff") suspend fun staff(): List<User>
    @POST("api/staff") suspend fun createStaff(@Body body: Map<String, String>): User
    @POST("api/staff/{id}/{action}") suspend fun staffStatus(@Path("id") id: String, @Path("action") action: String): User
    @POST("api/members/{id}/portal-access") suspend fun portalAccess(@Path("id") id: String, @Body body: Map<String, String>): Map<String, Any?>
    @GET("api/transactions/account/{id}") suspend fun accountHistory(@Path("id") id: String): List<PostedTransaction>
    @POST("api/transactions/{id}/reverse") suspend fun reverse(@Path("id") id: String, @Body body: Map<String, String>): PostedTransaction
    @GET("api/accounting/trial-balance") suspend fun trialBalance(): TrialBalance
}
