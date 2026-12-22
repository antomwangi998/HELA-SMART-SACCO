"""Idempotently seed HELA's initial chart of accounts."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
import app.models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.models.chart_account import ChartAccount

ACCOUNTS = [
    ("1000", "Cash on Hand", "asset", "debit", False),
    ("1010", "Bank and M-Pesa Clearing", "asset", "debit", False),
    ("1100", "Loans Receivable", "asset", "debit", True),
    ("2000", "Member Savings Deposits", "liability", "credit", True),
    ("2100", "Member Share Capital", "equity", "credit", True),
    ("4000", "Loan Interest Income", "income", "credit", False),
    ("5000", "Operating Expenses", "expense", "debit", False),
]

def main():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        created = 0
        for code, name, account_type, normal_balance, control in ACCOUNTS:
            existing = db.scalar(select(ChartAccount).where(ChartAccount.code == code))
            if not existing:
                db.add(ChartAccount(code=code, name=name, account_type=account_type, normal_balance=normal_balance, is_control_account=control))
                created += 1
        db.commit()
        print(f"Chart of accounts ready. Added {created} account(s).")

if __name__ == "__main__":
    main()
