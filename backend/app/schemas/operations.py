"""Validated request and response schemas for core SACCO operations."""
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, EmailStr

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

class MoneyCommand(BaseModel):
    amount_minor: int = Field(gt=0, le=100_000_000_00)
    description: str | None = Field(default=None, max_length=240)
    reference_number: str | None = Field(default=None, max_length=100)
    idempotency_key: str = Field(min_length=8, max_length=100)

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
    posted_date: datetime
