"""Member deposit account endpoints."""
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles
from app.database import get_db
from app.models.account import Account
from app.models.member import Member
from app.models.product import Product
from app.models.user import User
from app.schemas.operations import AccountCreate, AccountOut
from app.services.audit import record_audit

router = APIRouter(prefix="/accounts", tags=["accounts"])
STAFF = ("super_admin", "admin", "manager", "branch_manager", "senior_teller", "teller", "accountant")


@router.post("", response_model=AccountOut, status_code=201)
def open_account(payload: AccountCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    member = db.get(Member, payload.member_id)
    if not member or member.deleted_at or not member.is_active:
        raise HTTPException(status_code=404, detail="Active member not found")
    if member.kyc_status != "approved":
        raise HTTPException(status_code=409, detail="Member KYC must be approved before opening an account")
    if payload.product_id:
        product = db.get(Product, payload.product_id)
        if not product or not product.is_active:
            raise HTTPException(status_code=404, detail="Active product not found")
        if product.product_type not in ("savings", "shares", "fixed_deposit"):
            raise HTTPException(status_code=422, detail="Selected product is not a deposit account product")
    account_type = payload.account_type.strip().lower()
    if account_type not in ("savings", "shares", "fixed_deposit"):
        raise HTTPException(status_code=422, detail="Unsupported account type")
    if payload.branch_id and member.branch_id and payload.branch_id != member.branch_id:
        raise HTTPException(status_code=422, detail="Account branch must match the member's registered branch")
    account = Account(
        account_no=f"HL-{uuid4().hex[:12].upper()}",
        member_id=member.id,
        branch_id=payload.branch_id or member.branch_id,
        product_id=payload.product_id,
        account_type=account_type,
        currency="KES",
        status="active",
        balance_minor=0,
        available_balance_minor=0,
        created_by=actor.id,
    )
    db.add(account)
    db.flush()
    record_audit(db, actor.id, "account.opened", "account", account.id, {"account_no": account.account_no, "member_id": member.id})
    db.commit()
    db.refresh(account)
    return account


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.get("/member/{member_id}", response_model=list[AccountOut])
def list_member_accounts(member_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    if not db.get(Member, member_id):
        raise HTTPException(status_code=404, detail="Member not found")
    return db.scalars(select(Account).where(Account.member_id == member_id).order_by(Account.created_at.desc())).all()
