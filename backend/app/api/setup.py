"""One-time, token-protected production bootstrap for HELA."""
import hmac
import re

from fastapi import APIRouter, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text

import app.models  # noqa: F401 - register models
from app.core.config import settings
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.chart_account import ChartAccount
from app.models.user import User

router = APIRouter(prefix="/setup", tags=["initial setup"])

ACCOUNTS = [
    ("1000", "Cash on Hand", "asset", "debit", False),
    ("1010", "Bank and M-Pesa Clearing", "asset", "debit", False),
    ("1100", "Loans Receivable", "asset", "debit", True),
    ("2000", "Member Savings Deposits", "liability", "credit", True),
    ("2100", "Member Share Capital", "equity", "credit", True),
    ("4000", "Loan Interest Income", "income", "credit", False),
    ("5000", "Operating Expenses", "expense", "debit", False),
]


class BootstrapRequest(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=12, max_length=128)


@router.post("/bootstrap", status_code=status.HTTP_201_CREATED)
def bootstrap(
    payload: BootstrapRequest,
    setup_token: str | None = Header(default=None, alias="X-HELA-SETUP-TOKEN"),
):
    configured_token = getattr(settings, "setup_token", "")
    if not configured_token:
        raise HTTPException(status_code=404, detail="Setup endpoint is disabled.")
    if not setup_token or not hmac.compare_digest(setup_token, configured_token):
        raise HTTPException(status_code=403, detail="Invalid setup authorization.")

    username = payload.username.strip()
    full_name = payload.full_name.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", username):
        raise HTTPException(status_code=422, detail="Username must be 3-80 characters using letters, numbers, dot, underscore or hyphen.")
    if not full_name:
        raise HTTPException(status_code=422, detail="Full name is required.")

    # Create missing tables from the registered SQLAlchemy models.
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        try:
            # Prevent two simultaneous bootstrap requests on PostgreSQL.
            if db.bind and db.bind.dialect.name == "postgresql":
                db.execute(text("SELECT pg_advisory_xact_lock(731904221)"))

            if db.scalar(select(User).where(User.role == "super_admin")):
                raise HTTPException(status_code=409, detail="A super administrator already exists. Bootstrap is closed.")
            if db.scalar(select(User).where(User.username == username)):
                raise HTTPException(status_code=409, detail="That username is already in use.")

            admin = User(
                username=username,
                full_name=full_name,
                password_hash=hash_password(payload.password),
                role="super_admin",
                is_active=True,
                must_change_password=False,
            )
            db.add(admin)
            db.flush()

            created = 0
            for code, name, account_type, normal_balance, control in ACCOUNTS:
                exists = db.scalar(select(ChartAccount).where(ChartAccount.code == code))
                if not exists:
                    db.add(ChartAccount(
                        code=code,
                        name=name,
                        account_type=account_type,
                        normal_balance=normal_balance,
                        is_control_account=control,
                    ))
                    created += 1

            db.commit()
            return {
                "status": "completed",
                "message": "HELA initial setup completed successfully.",
                "administrator": username,
                "chart_accounts_added": created,
                "setup": "one-time",
            }
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise HTTPException(status_code=500, detail="Setup failed. Check application logs; no setup changes were committed.")
