"""Validated request and response schemas for core SACCO operations."""
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field

class MemberCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    other_names: str | None = Field(default=None, max_length=120)
    id_number: str | None = Field(default=None, min_length=4, max_length=40)
    phone: str = Field(min_length=7, max_length=30)
    email: str | None = Field(default=None, max_length=254)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=30)
    county: str | None = Field(default=None, max_length=100)
    occupation: str | None = Field(default=None, max_length=120)
    employer: str | None = Field(default=None, max_length=160)
    branch_id: str | None = None

class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    member_no: str
    branch_id: str | None
    first_name: str
    last_name: str
    other_names: str | None
    phone: str | None
    email: str | None
    kyc_status: str
    is_active: bool
    membership_date: date
    created_at: datetime

class AccountCreate(BaseModel):
    member_id: str
    account_type: str = Field(min_length=2, max_length=40)
    product_id: str | None = None
    branch_id: str | None = None
    maturity_date: date | None = None
    initial_deposit_minor: int = Field(default=0, ge=0, le=100_000_000_00)

class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    account_no: str
    member_id: str
    branch_id: str | None
    product_id: str | None
    account_type: str
    currency: str
    status: str
    balance_minor: int
    available_balance_minor: int
    blocked_amount_minor: int
    opening_date: date
    maturity_date: date | None

class MoneyCommand(BaseModel):
    amount_minor: int = Field(gt=0, le=100_000_000_00)
    description: str | None = Field(default=None, max_length=240)
    reference_number: str | None = Field(default=None, max_length=100)
    idempotency_key: str = Field(min_length=8, max_length=90)

class TransferCommand(MoneyCommand):
    destination_account_id: str

class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    transaction_ref: str
    account_id: str | None
    transaction_type: str
    amount_minor: int
    currency: str
    description: str | None
    reference_number: str | None
    channel: str
    journal_entry_id: str | None = None
    is_reversed: bool = False
    reversal_of_id: str | None = None
    posted_date: datetime


class LoanApply(BaseModel):
    member_id: str
    product_id: str
    requested_amount_minor: int = Field(gt=0, le=100_000_000_00)
    term_months: int = Field(ge=1, le=120)
    purpose: str = Field(min_length=5, max_length=240)

class LoanApproval(BaseModel):
    approved_amount_minor: int = Field(gt=0, le=100_000_000_00)

class LoanReject(BaseModel):
    reason: str = Field(min_length=5, max_length=240)

class LoanDisbursement(BaseModel):
    account_id: str

class LoanRepayment(BaseModel):
    account_id: str
    amount_minor: int = Field(gt=0, le=100_000_000_00)
    idempotency_key: str = Field(min_length=8, max_length=90)

class LoanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    loan_no: str
    member_id: str
    member_name: str | None = None
    member_no: str | None = None
    product_id: str | None
    principal_amount_minor: int
    approved_amount_minor: int | None
    disbursed_amount_minor: int | None
    interest_rate: float
    interest_method: str
    term_months: int
    status: str
    outstanding_principal_minor: int
    outstanding_interest_minor: int
    total_repaid_minor: int
    next_payment_date: date | None = None
    created_at: datetime


class MpesaStkRequest(BaseModel):
    account_id: str
    phone_number: str = Field(min_length=9, max_length=16)
    amount_minor: int = Field(gt=0, le=100_000_000_00)
    idempotency_key: str = Field(min_length=8, max_length=90)

class MpesaPaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    account_id: str
    amount_minor: int
    phone_number: str
    checkout_request_id: str | None
    mpesa_receipt: str | None
    status: str
    result_description: str | None
    created_at: datetime
    updated_at: datetime


class ReversalCommand(BaseModel):
    reason: str = Field(min_length=8, max_length=240)


class LoanInstallmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    installment_no: int
    due_date: date
    principal_due_minor: int
    interest_due_minor: int
    principal_paid_minor: int
    interest_paid_minor: int
    status: str

class LoanScheduleOut(BaseModel):
    loan_id: str
    loan_no: str
    currency: str = "KES"
    installments: list[LoanInstallmentOut]


from decimal import Decimal

class PortalStkDeposit(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    phone: str | None = Field(default=None, min_length=9, max_length=16)

class PortalLoanApply(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    term_months: int = Field(ge=1, le=60)
    purpose: str = Field(min_length=5, max_length=240)
    product_id: str | None = None


class MemberPortalAccessCreate(BaseModel):
    temporary_password: str = Field(min_length=12, max_length=128)

class MemberUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    other_names: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, min_length=7, max_length=30)
    email: str | None = Field(default=None, max_length=254)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=30)
    county: str | None = Field(default=None, max_length=100)
    occupation: str | None = Field(default=None, max_length=120)
    employer: str | None = Field(default=None, max_length=160)


class MemberResubmit(BaseModel):
    notes: str = Field(min_length=5, max_length=1000)


class AccountStatusCommand(BaseModel):
    reason: str = Field(min_length=8, max_length=240)


class InvestmentOperation(BaseModel):
    amount_minor: int = Field(gt=0, le=100_000_000_00)
    idempotency_key: str = Field(min_length=8, max_length=90)
    description: str | None = Field(default=None, max_length=240)


class MpesaReconcileRequest(BaseModel):
    reason: str = Field(min_length=8, max_length=240)
