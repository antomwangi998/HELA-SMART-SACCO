"""Idempotent database initialization performed before the API starts."""
import re

from sqlalchemy import select, text

import app.models  # noqa: F401 - register every model with SQLAlchemy metadata
from app.core.config import settings
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.chart_account import ChartAccount
from app.models.user import User


INITIAL_CHART_OF_ACCOUNTS = (
    ("1000", "Cash on Hand", "asset", "debit", False),
    ("1010", "Bank and M-Pesa Clearing", "asset", "debit", False),
    ("1100", "Loans Receivable", "asset", "debit", True),
    ("2000", "Member Savings Deposits", "liability", "credit", True),
    ("2100", "Member Share Capital", "equity", "credit", True),
    ("4000", "Loan Interest Income", "income", "credit", False),
    ("5000", "Operating Expenses", "expense", "debit", False),
)


def initialize_database() -> None:
    """Create missing tables, seed base accounts, and optionally create first admin."""
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        try:
            # Serialize startup seeding across multiple PostgreSQL workers/instances.
            if db.bind and db.bind.dialect.name == "postgresql":
                db.execute(text("SELECT pg_advisory_xact_lock(731904221)"))

            for code, name, account_type, normal_balance, is_control in INITIAL_CHART_OF_ACCOUNTS:
                account = db.scalar(select(ChartAccount).where(ChartAccount.code == code))
                if account is None:
                    db.add(
                        ChartAccount(
                            code=code,
                            name=name,
                            account_type=account_type,
                            normal_balance=normal_balance,
                            is_control_account=is_control,
                        )
                    )

            existing_admin = db.scalar(select(User).where(User.role == "super_admin"))
            if existing_admin is None and settings.initial_admin_enabled:
                username = settings.initial_admin_username
                full_name = settings.initial_admin_name
                password = settings.initial_admin_password

                if not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", username):
                    raise RuntimeError(
                        "INITIAL_ADMIN_USERNAME must be 3-80 characters using letters, numbers, dot, underscore or hyphen."
                    )
                if not full_name:
                    raise RuntimeError("INITIAL_ADMIN_NAME is required for first administrator setup.")
                if len(password) < 12:
                    raise RuntimeError("INITIAL_ADMIN_PASSWORD must contain at least 12 characters.")
                if db.scalar(select(User).where(User.username == username)):
                    raise RuntimeError(
                        "INITIAL_ADMIN_USERNAME is already used by a non-super-admin account. Choose another username."
                    )

                db.add(
                    User(
                        username=username,
                        full_name=full_name,
                        password_hash=hash_password(password),
                        role="super_admin",
                        is_active=True,
                        must_change_password=True,
                    )
                )

            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
