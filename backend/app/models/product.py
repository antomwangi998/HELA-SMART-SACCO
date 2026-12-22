"""SACCO savings, shares and loan product catalogue."""
from datetime import datetime
from uuid import uuid4
from sqlalchemy import Boolean, DateTime, BigInteger, String, Text, Float
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Product(Base):
    __tablename__ = "products"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    product_code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    product_name: Mapped[str] = mapped_column(String(120), nullable=False)
    product_type: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    currency: Mapped[str] = mapped_column(String(3), default="KES", nullable=False)
    min_opening_balance_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    interest_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # Annual percentage rate.
    interest_method: Mapped[str] = mapped_column(String(40), default="flat", nullable=False)
    min_loan_amount_minor: Mapped[int] = mapped_column(BigInteger, default=10000, nullable=False)
    max_loan_amount_minor: Mapped[int] = mapped_column(BigInteger, default=100000000, nullable=False)
    max_term_months: Mapped[int] = mapped_column(BigInteger, default=36, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
