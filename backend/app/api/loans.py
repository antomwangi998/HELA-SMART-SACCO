"""Loan lifecycle API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles
from app.database import get_db
from app.models.loan import Loan
from app.models.user import User
from app.schemas.operations import LoanApply, LoanApproval, LoanReject, LoanDisbursement, LoanRepayment, LoanOut, TransactionOut
from app.services.loans import apply_for_loan, approve_loan, reject_loan, disburse_loan, repay_loan

router = APIRouter(prefix="/loans", tags=["loans"])
APPLICATION_STAFF = ("super_admin", "admin", "manager", "branch_manager", "senior_loans_officer", "loans_officer", "field_officer", "credit_analyst")
APPROVERS = ("super_admin", "admin", "manager", "senior_loans_officer")
TELLERS = ("super_admin", "admin", "manager", "branch_manager", "senior_teller", "teller", "accountant")


@router.post("/applications", response_model=LoanOut, status_code=201)
def apply(payload: LoanApply, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPLICATION_STAFF))):
    return apply_for_loan(db, actor, payload.member_id, payload.product_id, payload.requested_amount_minor, payload.term_months, payload.purpose)


@router.get("", response_model=list[LoanOut])
def list_loans(status_filter: str | None = Query(default=None, alias="status"), member_id: str | None = None, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPLICATION_STAFF, *TELLERS))):
    stmt = select(Loan)
    if status_filter:
        stmt = stmt.where(Loan.status == status_filter)
    if member_id:
        stmt = stmt.where(Loan.member_id == member_id)
    return db.scalars(stmt.order_by(Loan.created_at.desc()).offset(offset).limit(limit)).all()


@router.get("/{loan_id}", response_model=LoanOut)
def get_loan(loan_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPLICATION_STAFF, *TELLERS))):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    return loan


@router.post("/{loan_id}/approve", response_model=LoanOut)
def approve(loan_id: str, payload: LoanApproval, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPROVERS))):
    return approve_loan(db, actor, loan_id, payload.approved_amount_minor)


@router.post("/{loan_id}/reject", response_model=LoanOut)
def reject(loan_id: str, payload: LoanReject, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPROVERS))):
    return reject_loan(db, actor, loan_id, payload.reason)


@router.post("/{loan_id}/disburse", response_model=LoanOut)
def disburse(loan_id: str, payload: LoanDisbursement, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    return disburse_loan(db, actor, loan_id, payload.account_id)


@router.post("/{loan_id}/repay", response_model=TransactionOut)
def repay(loan_id: str, payload: LoanRepayment, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    return repay_loan(db, actor, loan_id, payload.account_id, payload.amount_minor, payload.idempotency_key)
