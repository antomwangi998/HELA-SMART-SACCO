"""Financial transaction record model."""
from datetime import date, datetime
from uuid import uuid4
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, BigInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (CheckConstraint("amount_minor > 0", name="ck_transaction_amount_positive"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    transaction_ref: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"), index=True)
    journal_entry_id: Mapped[str | None] = mapped_column(ForeignKey("journal_entries.id"), index=True)
    transaction_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    amount_minor: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KES", nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    reference_number: Mapped[str | None] = mapped_column(String(100))
    loan_id: Mapped[str | None] = mapped_column(ForeignKey("loans.id"), index=True)
    teller_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    branch_id: Mapped[str | None] = mapped_column(ForeignKey("branches.id"))
    channel: Mapped[str] = mapped_column(String(30), default="branch", nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(100), unique=True)
    is_reversed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reversal_of_id: Mapped[str | None] = mapped_column(ForeignKey("transactions.id"), unique=True)
    posted_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    transaction_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
