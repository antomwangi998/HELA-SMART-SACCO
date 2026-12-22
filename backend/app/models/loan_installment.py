"""Scheduled principal and interest instalments for approved loans."""
from datetime import date
from uuid import uuid4
from sqlalchemy import BigInteger, CheckConstraint, Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class LoanInstallment(Base):
    __tablename__ = "loan_installments"
    __table_args__ = (
        UniqueConstraint("loan_id", "installment_no", name="uq_loan_installment_number"),
        CheckConstraint("principal_due_minor >= 0 AND interest_due_minor >= 0", name="ck_installment_due_nonnegative"),
        CheckConstraint("principal_paid_minor >= 0 AND interest_paid_minor >= 0", name="ck_installment_paid_nonnegative"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    loan_id: Mapped[str] = mapped_column(ForeignKey("loans.id"), index=True, nullable=False)
    installment_no: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    principal_due_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    interest_due_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    principal_paid_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    interest_paid_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)
