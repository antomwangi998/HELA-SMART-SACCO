"""Repayment allocation audit rows linking a transaction to instalments."""
from uuid import uuid4
from sqlalchemy import BigInteger, Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class LoanRepaymentAllocation(Base):
    __tablename__ = "loan_repayment_allocations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"), index=True, nullable=False)
    installment_id: Mapped[str] = mapped_column(ForeignKey("loan_installments.id"), index=True, nullable=False)
    principal_paid_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    interest_paid_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    is_reversed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
