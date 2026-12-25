package com.helasacco.mobile.data

import com.squareup.moshi.Json
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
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
data class User(
    val id: String,
    val username: String,
    val role: String,
    @Json(name = "full_name") val fullName: String,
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
data class LoanApplyRequest(val amount: Double, @Json(name = "term_months") val termMonths: Int, val purpose: String, @Json(name = "product_id") val productId: String?)
data class LoanApplyResponse(@Json(name = "loan_no") val loanNo: String, val status: String, val message: String)
data class StkRequest(val amount: Double, val phone: String?)
data class StkResponse(@Json(name = "payment_id") val paymentId: String, val status: String, val message: String)
data class ApiError(val detail: Any? = null)

interface HelaApi {
    @POST("api/auth/login") suspend fun login(@Body body: LoginRequest): TokenResponse
    @POST("api/auth/register") suspend fun register(@Body body: RegisterRequest): RegisterResponse

    @GET("api/me") suspend fun dashboard(): Dashboard
    @GET("api/me/statement") suspend fun statement(@Query("limit") limit: Int = 50, @Query("offset") offset: Int = 0): Statement
    @GET("api/me/loans") suspend fun loans(): LoanList
    @GET("api/me/loan-products") suspend fun loanProducts(): LoanProducts
    @POST("api/me/loan_apply") suspend fun applyLoan(@Body body: LoanApplyRequest): LoanApplyResponse
    @POST("api/me/stk_deposit") suspend fun stkDeposit(@Body body: StkRequest): StkResponse
}
