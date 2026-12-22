"""M-Pesa STK Push initiation, callback and payment status endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.dependencies import assert_branch_access, require_roles
from app.database import get_db
from app.models.account import Account
from app.models.mpesa_payment import MpesaPayment
from app.models.user import User
from app.schemas.operations import MpesaStkRequest, MpesaPaymentOut
from app.services.mpesa import initiate_stk, process_stk_callback

router = APIRouter(prefix="/payments/mpesa", tags=["M-Pesa"])
TELLERS = ("super_admin", "admin", "manager", "branch_manager", "senior_teller", "teller", "accountant")

@router.post("/stk-push", response_model=MpesaPaymentOut, status_code=202)
def stk_push(payload: MpesaStkRequest, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    account = db.get(Account, payload.account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    assert_branch_access(actor, account.branch_id)
    return initiate_stk(db, actor, account, payload.phone_number, payload.amount_minor, payload.idempotency_key)

@router.post("/callback")
def stk_callback(payload: dict, db: Session = Depends(get_db)):
    return process_stk_callback(db, payload)

@router.get("/{payment_id}", response_model=MpesaPaymentOut)
def payment_status(payment_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    payment = db.get(MpesaPayment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="M-Pesa payment not found")
    account = db.get(Account, payment.account_id)
    if account:
        assert_branch_access(actor, account.branch_id)
    return payment
