"""Member deposit and share account model."""
from datetime import date, datetime
from uuid import uuid4
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = (
        CheckConstraint("balance_minor >= 0", name="ck_account_balance_nonnegative"),
        CheckConstraint("available_balance_minor >= 0 AND available_balance_minor <= balance_minor", name="ck_account_available_balance_valid"),
        CheckConstraint("blocked_amount_minor >= 0", name="ck_account_blocked_nonnegative"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    account_no: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    member_id: Mapped[str] = mapped_column(ForeignKey("members.id"), index=True, nullable=False)
    branch_id: Mapped[str | None] = mapped_column(ForeignKey("branches.id"))
    product_id: Mapped[str | None] = mapped_column(ForeignKey("products.id"))
    account_type: Mapped[str] = mapped_column(String(40), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KES", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    balance_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    available_balance_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    blocked_amount_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    opening_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    maturity_date: Mapped[date | None] = mapped_column(Date)
    mobile_banking_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
