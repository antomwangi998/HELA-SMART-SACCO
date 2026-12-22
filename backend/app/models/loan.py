"""Loan application, approval, disbursement and repayment status model."""
from datetime import date, datetime
from uuid import uuid4
from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, BigInteger, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Loan(Base):
    __tablename__ = "loans"
    __table_args__ = (CheckConstraint("principal_amount_minor > 0", name="ck_loan_principal_positive"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    loan_no: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    member_id: Mapped[str] = mapped_column(ForeignKey("members.id"), index=True, nullable=False)
    product_id: Mapped[str | None] = mapped_column(ForeignKey("products.id"))
    branch_id: Mapped[str | None] = mapped_column(ForeignKey("branches.id"))
    loan_purpose: Mapped[str | None] = mapped_column(String(240))
    principal_amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    approved_amount_minor: Mapped[int | None] = mapped_column(BigInteger)
    disbursed_amount_minor: Mapped[int | None] = mapped_column(BigInteger)
    interest_rate: Mapped[float] = mapped_column(Float, nullable=False)
    interest_method: Mapped[str] = mapped_column(String(30), default="flat", nullable=False)
    term_months: Mapped[int] = mapped_column(BigInteger, nullable=False)
    application_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)
    outstanding_principal_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    outstanding_interest_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    total_repaid_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    disbursement_account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"))
    disbursement_attempt: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    disbursed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    next_payment_date: Mapped[date | None] = mapped_column(Date)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
