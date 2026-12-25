"""Member deposit account endpoints."""
from uuid import uuid4
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles, assert_branch_access
from app.database import get_db
from app.models.account import Account
from app.models.branch import Branch
from app.models.member import Member
from app.models.product import Product
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.operations import AccountCreate, AccountOut, AccountStatusCommand, InvestmentOperation
from app.services.audit import record_audit
from app.services.accounting import post_journal
from app.services.ledger import post_investment_redemption

router = APIRouter(prefix="/accounts", tags=["accounts"])
STAFF = ("super_admin", "admin", "manager", "branch_manager", "senior_teller", "teller", "accountant")


@router.post("", response_model=AccountOut, status_code=201)
def open_account(payload: AccountCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    member = db.get(Member, payload.member_id)
    if not member or member.deleted_at or not member.is_active:
        raise HTTPException(status_code=404, detail="Active member not found")
    assert_branch_access(actor, member.branch_id)
    if member.kyc_status != "approved":
        raise HTTPException(status_code=409, detail="Member KYC must be approved before opening an account")
    product = None
    if payload.product_id:
        product = db.get(Product, payload.product_id)
        if not product or not product.is_active:
            raise HTTPException(status_code=404, detail="Active product not found")
        if product.product_type not in ("savings", "shares", "fixed_deposit"):
            raise HTTPException(status_code=422, detail="Selected product is not a deposit account product")
    account_type = payload.account_type.strip().lower()
    if account_type not in ("savings", "shares", "fixed_deposit"):
        raise HTTPException(status_code=422, detail="Unsupported account type")
    if account_type == "fixed_deposit" and (not payload.maturity_date or payload.maturity_date <= date.today()):
        raise HTTPException(status_code=422, detail="Fixed deposit accounts require a future maturity date")
    if account_type != "fixed_deposit" and payload.maturity_date:
        raise HTTPException(status_code=422, detail="Maturity date is only valid for fixed deposit accounts")
    account_branch_id = payload.branch_id or member.branch_id
    assert_branch_access(actor, account_branch_id)
    if payload.branch_id and member.branch_id and payload.branch_id != member.branch_id:
        raise HTTPException(status_code=422, detail="Account branch must match the member's registered branch")
    if account_branch_id and not db.get(Branch, account_branch_id):
        raise HTTPException(status_code=404, detail="Branch not found")
    if product and product.product_type != account_type:
        raise HTTPException(status_code=422, detail="Account type must match the selected product type")
    minimum_opening = product.min_opening_balance_minor if product else 0
    if payload.initial_deposit_minor < minimum_opening:
        raise HTTPException(status_code=422, detail=f"Initial deposit must be at least {minimum_opening} minor units")
    account = Account(
        account_no=f"HL-{uuid4().hex[:12].upper()}",
        member_id=member.id,
        branch_id=account_branch_id,
        product_id=payload.product_id,
        account_type=account_type,
        maturity_date=payload.maturity_date,
        currency=product.currency if product else "KES",
        status="active",
        balance_minor=payload.initial_deposit_minor,
        available_balance_minor=payload.initial_deposit_minor,
        created_by=actor.id,
    )
    db.add(account)
    db.flush()
    record_audit(db, actor.id, "account.opened", "account", account.id, {"account_no": account.account_no, "member_id": member.id})
    if payload.initial_deposit_minor > 0:
        opening_tx = Transaction(transaction_ref=f"HL{uuid4().hex[:16].upper()}", account_id=account.id, transaction_type="opening_deposit", amount_minor=payload.initial_deposit_minor, currency=account.currency, description="Initial account funding", teller_id=actor.id, branch_id=account.branch_id, channel="branch", idempotency_key=f"account-opening:{account.id}")
        db.add(opening_tx)
        db.flush()
        control_code = "2100" if account.account_type == "shares" else "2000"
        entry = post_journal(db, actor, "transaction", opening_tx.id, f"Initial funding for {account.account_no}", [
            {"code": "1000", "debit_minor": payload.initial_deposit_minor, "branch_id": account.branch_id, "memo": "Initial cash received"},
            {"code": control_code, "credit_minor": payload.initial_deposit_minor, "branch_id": account.branch_id, "member_account_id": account.id, "member_id": member.id, "memo": "Opening member funds"},
        ])
        opening_tx.journal_entry_id = entry.id
        record_audit(db, actor.id, "account.initial_funding", "account", account.id, {"amount_minor": payload.initial_deposit_minor})
    db.commit()
    db.refresh(account)
    return account


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    assert_branch_access(actor, account.branch_id)
    return account


@router.get("/member/{member_id}", response_model=list[AccountOut])
def list_member_accounts(member_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    member = db.get(Member, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    return db.scalars(select(Account).where(Account.member_id == member_id).order_by(Account.created_at.desc())).all()


@router.post("/{account_id}/close", response_model=AccountOut)
def close_account(account_id: str, payload: AccountStatusCommand, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    assert_branch_access(actor, account.branch_id)
    if account.status == "closed":
        return account
    if account.balance_minor != 0 or account.available_balance_minor != 0:
        raise HTTPException(status_code=409, detail="Account must have a zero balance before closure")
    account.status = "closed"
    record_audit(db, actor.id, "account.closed", "account", account.id, {"reason": payload.reason.strip()})
    db.commit()
    db.refresh(account)
    return account


@router.post("/{account_id}/reactivate", response_model=AccountOut)
def reactivate_account(account_id: str, payload: AccountStatusCommand, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    assert_branch_access(actor, account.branch_id)
    account.status = "active"
    record_audit(db, actor.id, "account.reactivated", "account", account.id, {"reason": payload.reason.strip()})
    db.commit()
    db.refresh(account)
    return account


@router.post("/{account_id}/redeem")
def redeem_investment(account_id: str, payload: InvestmentOperation, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    assert_branch_access(actor, account.branch_id)
    tx = post_investment_redemption(db, actor, account.id, payload.amount_minor, payload.description, payload.idempotency_key)
    return {"transaction_id": tx.id, "transaction_ref": tx.transaction_ref, "amount_minor": tx.amount_minor}
