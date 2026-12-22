"""Double-entry journal header and lines."""
from datetime import datetime
from uuid import uuid4
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class JournalEntry(Base):
    __tablename__ = "journal_entries"
    __table_args__ = (UniqueConstraint("source_type", "source_id", name="uq_journal_source"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    entry_no: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)
    source_id: Mapped[str] = mapped_column(String(36), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="posted", nullable=False)
    posted_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

class JournalLine(Base):
    __tablename__ = "journal_lines"
    __table_args__ = (CheckConstraint("debit_minor >= 0 AND credit_minor >= 0 AND ((debit_minor > 0 AND credit_minor = 0) OR (credit_minor > 0 AND debit_minor = 0))", name="ck_journal_line_one_side"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    journal_entry_id: Mapped[str] = mapped_column(ForeignKey("journal_entries.id", ondelete="CASCADE"), index=True, nullable=False)
    chart_account_id: Mapped[str] = mapped_column(ForeignKey("chart_of_accounts.id"), index=True, nullable=False)
    debit_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    credit_minor: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    branch_id: Mapped[str | None] = mapped_column(ForeignKey("branches.id"))
    member_id: Mapped[str | None] = mapped_column(ForeignKey("members.id"))
    member_account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"))
    loan_id: Mapped[str | None] = mapped_column(ForeignKey("loans.id"))
    memo: Mapped[str | None] = mapped_column(String(240))
