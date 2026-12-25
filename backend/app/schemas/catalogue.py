"""Schemas for branch and product configuration."""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class BranchCreate(BaseModel):
    code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=160)
    county: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=254)
    is_head_office: bool = False

class BranchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    county: str | None
    location: str | None
    phone: str | None
    email: str | None
    is_active: bool
    is_head_office: bool
    created_at: datetime

class ProductCreate(BaseModel):
    product_code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9_-]+$")
    product_name: str = Field(min_length=2, max_length=120)
    product_type: str = Field(pattern=r"^(savings|shares|fixed_deposit|loan)$")
    description: str | None = Field(default=None, max_length=1000)
    currency: str = Field(default="KES", min_length=3, max_length=3)
    min_opening_balance_minor: int = Field(default=0, ge=0)
    interest_rate: float = Field(default=0.0, ge=0, le=100)
    interest_method: str = Field(default="flat", pattern=r"^(flat|reducing_balance|daily_balance)$")
    min_loan_amount_minor: int = Field(default=10000, ge=1)
    max_loan_amount_minor: int = Field(default=100000000, ge=1)
    max_term_months: int = Field(default=36, ge=1, le=120)

class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    product_code: str
    product_name: str
    product_type: str
    description: str | None
    currency: str
    min_opening_balance_minor: int
    interest_rate: float
    interest_method: str
    min_loan_amount_minor: int
    max_loan_amount_minor: int
    max_term_months: int
    is_active: bool
    created_at: datetime


class StaffCreate(BaseModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    role: str = Field(min_length=3, max_length=40)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=30)
    branch_id: str | None = None


class BranchUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    county: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=254)
    is_head_office: bool | None = None


class StaffUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    role: str | None = Field(default=None, min_length=3, max_length=40)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=30)
    branch_id: str | None = None


class ProductUpdate(BaseModel):
    product_name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    min_opening_balance_minor: int | None = Field(default=None, ge=0)
    interest_rate: float | None = Field(default=None, ge=0, le=100)
    interest_method: str | None = Field(default=None, pattern=r"^(flat|reducing_balance|daily_balance)$")
    min_loan_amount_minor: int | None = Field(default=None, ge=1)
    max_loan_amount_minor: int | None = Field(default=None, ge=1)
    max_term_months: int | None = Field(default=None, ge=1, le=120)
