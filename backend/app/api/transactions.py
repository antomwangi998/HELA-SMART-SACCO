"""Financial transaction endpoints. All amounts are integer minor currency units."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles, assert_branch_access
from app.database import get_db
from app.models.account import Account
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.operations import MoneyCommand, TransferCommand, TransactionOut, ReversalCommand
from app.services.reversals import reverse_transaction
from app.services.ledger import post_deposit, post_withdrawal, post_transfer

router = APIRouter(prefix="/transactions", tags=["transactions"])
TELLERS = ("super_admin", "admin", "manager", "branch_manager", "senior_teller", "teller", "accountant")


def _check_branch(actor: User, account: Account):
    assert_branch_access(actor, account.branch_id)


@router.post("/deposit/{account_id}", response_model=TransactionOut, status_code=201)
def deposit(account_id: str, payload: MoneyCommand, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    _check_branch(actor, account)
    return post_deposit(db, actor, account_id, payload.amount_minor, payload.description, payload.reference_number, payload.idempotency_key)


@router.post("/withdraw/{account_id}", response_model=TransactionOut)
def withdraw(account_id: str, payload: MoneyCommand, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    _check_branch(actor, account)
    return post_withdrawal(db, actor, account_id, payload.amount_minor, payload.description, payload.reference_number, payload.idempotency_key)


@router.post("/transfer/{source_account_id}", response_model=TransactionOut)
def transfer(source_account_id: str, payload: TransferCommand, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    source = db.get(Account, source_account_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source account not found")
    _check_branch(actor, source)
    destination = db.get(Account, payload.destination_account_id)
    if not destination:
        raise HTTPException(status_code=404, detail="Destination account not found")
    _check_branch(actor, destination)
    return post_transfer(db, actor, source_account_id, payload.destination_account_id, payload.amount_minor, payload.description, payload.idempotency_key)


@router.get("/account/{account_id}", response_model=list[TransactionOut])
def account_history(account_id: str, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    _check_branch(actor, account)
    stmt = select(Transaction).where(Transaction.account_id == account_id).order_by(Transaction.posted_date.desc()).offset(offset).limit(limit)
    return db.scalars(stmt).all()


@router.post("/{transaction_id}/reverse", response_model=TransactionOut)
def reverse(transaction_id: str, payload: ReversalCommand, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin", "manager", "branch_manager"))):
    original = db.get(Transaction, transaction_id)
    if not original:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if original.account_id:
        account = db.get(Account, original.account_id)
        if account:
            _check_branch(actor, account)
    if original.transaction_type == "transfer_out":
        counterpart = db.scalar(select(Transaction).where(Transaction.transaction_ref == f"{original.transaction_ref}-C"))
        destination = db.get(Account, counterpart.account_id) if counterpart and counterpart.account_id else None
        if destination:
            _check_branch(actor, destination)
    return reverse_transaction(db, actor, transaction_id, payload.reason)
