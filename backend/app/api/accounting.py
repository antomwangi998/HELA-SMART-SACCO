"""Read-only general ledger reports and journal inquiry."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles
from app.database import get_db
from app.models.chart_account import ChartAccount
from app.models.journal import JournalEntry, JournalLine
from app.models.account import Account
from app.models.loan import Loan
from app.models.user import User

router = APIRouter(prefix="/accounting", tags=["accounting"])
READERS = ("super_admin", "admin", "manager", "accountant", "auditor")

@router.get("/chart")
def chart_of_accounts(db: Session = Depends(get_db), actor: User = Depends(require_roles(*READERS))):
    rows = db.scalars(select(ChartAccount).where(ChartAccount.is_active.is_(True)).order_by(ChartAccount.code)).all()
    return [{"id": row.id, "code": row.code, "name": row.name, "account_type": row.account_type, "normal_balance": row.normal_balance, "is_control_account": row.is_control_account} for row in rows]

@router.get("/trial-balance")
def trial_balance(db: Session = Depends(get_db), actor: User = Depends(require_roles(*READERS))):
    debit_sum = func.coalesce(func.sum(JournalLine.debit_minor), 0)
    credit_sum = func.coalesce(func.sum(JournalLine.credit_minor), 0)
    stmt = select(ChartAccount, debit_sum.label("debits"), credit_sum.label("credits")).outerjoin(JournalLine, JournalLine.chart_account_id == ChartAccount.id).outerjoin(JournalEntry, JournalEntry.id == JournalLine.journal_entry_id).where(ChartAccount.is_active.is_(True))
    if actor.role == "accountant":
        stmt = stmt.where(JournalLine.branch_id == actor.branch_id)
    stmt = stmt.group_by(ChartAccount.id).order_by(ChartAccount.code)
    result = []
    total_debits = 0
    total_credits = 0
    for account, debits, credits in db.execute(stmt):
        debits, credits = int(debits), int(credits)
        total_debits += debits
        total_credits += credits
        balance = debits - credits if account.normal_balance == "debit" else credits - debits
        result.append({"code": account.code, "name": account.name, "account_type": account.account_type, "debit_minor": debits, "credit_minor": credits, "normal_balance_minor": balance})
    return {"currency": "KES", "accounts": result, "total_debits_minor": total_debits, "total_credits_minor": total_credits, "is_balanced": total_debits == total_credits}

@router.get("/journals")
def list_journals(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db), actor: User = Depends(require_roles(*READERS))):
    stmt = select(JournalEntry).order_by(JournalEntry.posted_at.desc())
    if actor.role == "accountant":
        stmt = stmt.where(JournalEntry.id.in_(select(JournalLine.journal_entry_id).where(JournalLine.branch_id == actor.branch_id)))
    rows = db.scalars(stmt.offset(offset).limit(limit)).all()
    return [{"id": row.id, "entry_no": row.entry_no, "source_type": row.source_type, "source_id": row.source_id, "description": row.description, "status": row.status, "posted_at": row.posted_at} for row in rows]

@router.get("/journals/{entry_id}")
def get_journal(entry_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*READERS))):
    entry = db.get(JournalEntry, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    stmt = select(JournalLine, ChartAccount).join(ChartAccount, ChartAccount.id == JournalLine.chart_account_id).where(JournalLine.journal_entry_id == entry.id).order_by(ChartAccount.code)
    if actor.role == "accountant":
        stmt = stmt.where(JournalLine.branch_id == actor.branch_id)
    lines = []
    for line, account in db.execute(stmt):
        lines.append({"account_code": account.code, "account_name": account.name, "debit_minor": line.debit_minor, "credit_minor": line.credit_minor, "branch_id": line.branch_id, "member_id": line.member_id, "member_account_id": line.member_account_id, "loan_id": line.loan_id, "memo": line.memo})
    if actor.role == "accountant" and not lines:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return {"id": entry.id, "entry_no": entry.entry_no, "description": entry.description, "source_type": entry.source_type, "source_id": entry.source_id, "status": entry.status, "posted_at": entry.posted_at, "lines": lines}


@router.get("/reconciliation/member-balances")
def reconcile_member_balances(db: Session = Depends(get_db), actor: User = Depends(require_roles(*READERS))):
    account_stmt = select(Account)
    loan_stmt = select(Loan)
    if actor.role == "accountant":
        account_stmt = account_stmt.where(Account.branch_id == actor.branch_id)
        loan_stmt = loan_stmt.where(Loan.branch_id == actor.branch_id)
    member_accounts = db.scalars(account_stmt).all()
    loans = db.scalars(loan_stmt).all()
    savings_subledger = sum(row.balance_minor for row in member_accounts if row.account_type in ("savings", "fixed_deposit"))
    shares_subledger = sum(row.balance_minor for row in member_accounts if row.account_type == "shares")
    loan_subledger = sum(row.outstanding_principal_minor for row in loans if row.status == "active")

    def control_balance(code: str, normal: str = "credit") -> int:
        stmt = select(func.coalesce(func.sum(JournalLine.credit_minor), 0), func.coalesce(func.sum(JournalLine.debit_minor), 0)).join(ChartAccount, ChartAccount.id == JournalLine.chart_account_id).where(ChartAccount.code == code)
        if actor.role == "accountant":
            stmt = stmt.where(JournalLine.branch_id == actor.branch_id)
        credits, debits = db.execute(stmt).one()
        return int(credits - debits if normal == "credit" else debits - credits)

    savings_gl = control_balance("2000")
    shares_gl = control_balance("2100")
    loans_gl = control_balance("1100", "debit")
    checks = {
        "member_savings": {"subledger_minor": savings_subledger, "general_ledger_minor": savings_gl, "difference_minor": savings_subledger - savings_gl},
        "member_shares": {"subledger_minor": shares_subledger, "general_ledger_minor": shares_gl, "difference_minor": shares_subledger - shares_gl},
        "loan_principal": {"subledger_minor": loan_subledger, "general_ledger_minor": loans_gl, "difference_minor": loan_subledger - loans_gl},
    }
    return {"currency": "KES", "checks": checks, "is_reconciled": all(item["difference_minor"] == 0 for item in checks.values())}
